import html
import json
from pathlib import Path
from typing import Any
import streamlit as st
import streamlit.components.v1 as components

from functions.functions_ai_diagnosis import (
    MALAYALAM_CATEGORIES,
    build_ai_diagnosis_prompt,
    get_active_diagnosis_jobs,
    get_job_diagnostic_data,
    list_job_ai_reports,
    list_job_malayalam_reports,
    save_ai_diagnosis_report_pdf,
    save_malayalam_diagnosis_report_txt,
)


def _has_value(val: Any) -> bool:
    if val is None:
        return False
    if isinstance(val, str) and not val.strip():
        return False
    return True


def _render_copy_button(text_to_copy: str, button_label: str = "📋 Copy Prompt to Clipboard") -> None:
    payload = json.dumps(text_to_copy)
    safe_label = html.escape(button_label)
    component_html = f"""
    <div style="display: flex; align-items: center; gap: 10px; margin: 0.25rem 0 0.75rem 0;">
        <button
            id="copy-prompt-btn"
            onclick="copyPromptText()"
            style="
                background-color: #F05A28;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 0.55rem 1.1rem;
                font-family: 'Inter', sans-serif;
                font-size: 0.9rem;
                font-weight: 600;
                cursor: pointer;
            "
        >
            {safe_label}
        </button>
        <span id="copy-status-msg" style="font-family: 'Inter', sans-serif; font-size: 0.85rem; color: #1A1A1A; font-weight: 500;"></span>
    </div>
    <script>
        const PROMPT_TEXT = {payload};
        function fallbackCopy(text) {{
            const ta = document.createElement("textarea");
            ta.value = text;
            ta.style.position = "fixed";
            ta.style.left = "-9999px";
            document.body.appendChild(ta);
            ta.focus();
            ta.select();
            try {{
                document.execCommand("copy");
                document.getElementById("copy-status-msg").innerText = "✅ Copied to clipboard!";
            }} catch (err) {{
                document.getElementById("copy-status-msg").innerText = "⚠️ Could not auto-copy. Select text below and press Ctrl/Cmd+C.";
            }}
            document.body.removeChild(ta);
        }}
        function copyPromptText() {{
            if (navigator.clipboard && window.isSecureContext) {{
                navigator.clipboard.writeText(PROMPT_TEXT).then(
                    () => {{
                        document.getElementById("copy-status-msg").innerText = "✅ Copied to clipboard!";
                    }},
                    () => fallbackCopy(PROMPT_TEXT)
                );
            }} else {{
                fallbackCopy(PROMPT_TEXT);
            }}
        }}
    </script>
    """
    components.html(component_html, height=52)


st.markdown("## 🤖 AI Diagnosis & Reports")
st.caption("Generate AI diagnostic prompts, save English responses as PDFs or Malayalam responses as structured text reports, and view history.")

jobs = get_active_diagnosis_jobs()

if not jobs:
    st.info("No active jobs found outside the **INVOICE** and **DELIVERY** stages.")
    st.stop()

job_options: dict[str, str] = {}
for j in jobs:
    reg = j["registration_number"] if _has_value(j.get("registration_number")) else "No Reg"
    veh = " ".join(str(x) for x in [j.get("make"), j.get("model")] if _has_value(x)).strip()
    stage = j["stage"] if _has_value(j.get("stage")) else "UNKNOWN"
    label = f"{j['job_id']}  |  {reg}" + (f" ({veh})" if veh else "") + f"  |  Stage: {stage}"
    job_options[label] = j["job_id"]

selected_label = st.selectbox(
    "Select Job Card",
    options=list(job_options.keys()),
    index=0,
)
selected_job_id = job_options[selected_label]

data = get_job_diagnostic_data(selected_job_id)
job = data.get("job", {})
findings = data.get("findings", [])

tab_generate, tab_history = st.tabs(["📝 Prompt & Save Report", "📂 Saved Reports"])

with tab_generate:
    st.markdown("### Extracted Job & Vehicle Summary (Non-Empty Fields)")

    col_v, col_j = st.columns(2)
    with col_v:
        st.markdown("**Vehicle Details**")
        v_items = [
            ("Make", job.get("make")),
            ("Model", job.get("model")),
            ("Variant", job.get("variant")),
            ("Year", job.get("year")),
            ("Odometer", job.get("odometer")),
            ("VIN", job.get("vin")),
            ("Fuel Type", job.get("fuel_type")),
        ]
        non_empty_v = [(k, v) for k, v in v_items if _has_value(v)]
        if non_empty_v:
            for k, v in non_empty_v:
                st.markdown(f"- **{k}:** {v}")
        else:
            st.caption("No vehicle details recorded.")

    with col_j:
        st.markdown("**Job Card Details**")
        j_items = [
            ("Service Category", job.get("service_category")),
            ("Customer Complaint", job.get("customer_complaint")),
            ("Customer Notes", job.get("customer_notes")),
        ]
        non_empty_j = [(k, v) for k, v in j_items if _has_value(v)]
        if non_empty_j:
            for k, v in non_empty_j:
                st.markdown(f"- **{k}:** {v}")
        else:
            st.caption("No job card details recorded.")

    st.markdown("**Findings Records**")
    any_finding_shown = False
    for f in findings:
        f_parts = []
        if _has_value(f.get("inspection_notes")):
            f_parts.append(f"**Inspection Notes:** {f['inspection_notes']}")
        if _has_value(f.get("diagnosis_done")):
            f_parts.append(f"**Diagnosis Done:** {f['diagnosis_done']}")
        if _has_value(f.get("finding")):
            f_parts.append(f"**Finding:** {f['finding']}")
        if f_parts:
            any_finding_shown = True
            st.markdown(f"- **{f.get('finding_id', 'Finding')}:** " + " | ".join(f_parts))

    if not any_finding_shown:
        st.caption("No non-empty inspection notes, diagnosis done, or findings recorded for this job.")

    st.markdown("---")
    st.markdown("### 1. Copy AI Prompt")

    lang_key = f"ai_response_lang_{selected_job_id}"
    prompt_key = f"ai_prompt_text_{selected_job_id}"
    ta_key = f"ta_prompt_{selected_job_id}"

    selected_lang = st.radio(
        "AI Response Language",
        options=["English", "Malayalam"],
        horizontal=True,
        key=lang_key,
    )

    generated_prompt = build_ai_diagnosis_prompt(data, response_language=selected_lang)
    if prompt_key not in st.session_state:
        st.session_state[prompt_key] = generated_prompt

    if st.button("🔄 Regenerate Prompt", key=f"regen_{selected_job_id}"):
        st.session_state[prompt_key] = generated_prompt
        st.session_state[ta_key] = generated_prompt
        st.rerun()

    final_prompt = st.text_area(
        "Review or edit your prompt",
        value=st.session_state[prompt_key],
        height=320,
        key=ta_key,
    )
    st.session_state[prompt_key] = final_prompt
    _render_copy_button(final_prompt)

    st.markdown("---")
    is_ml = selected_lang == "Malayalam"
    st.markdown("### 2. Paste AI Response & Save " + ("Structured Malayalam Text" if is_ml else "PDF Report"))

    response_key = f"ai_response_input_{selected_job_id}"
    save_btn_label = (
        "💾 Submit & Save Malayalam Text (4 Categories)"
        if is_ml
        else "💾 Submit & Save PDF Report"
    )

    with st.form(key=f"save_ai_report_form_{selected_job_id}_{selected_lang}"):
        ai_response_text = st.text_area(
            "Paste the AI response here",
            value=st.session_state.get(response_key, ""),
            height=280,
            placeholder="Paste the full AI diagnostic analysis and recommendations here...",
        )
        submit_report = st.form_submit_button(save_btn_label, use_container_width=True)

        if submit_report:
            if not ai_response_text.strip():
                st.error("Please paste the AI response before saving.")
            elif is_ml:
                saved = save_malayalam_diagnosis_report_txt(
                    job_id=selected_job_id,
                    diagnostic_data=data,
                    ai_response_text=ai_response_text,
                    created_by=st.session_state.get("username", ""),
                )
                st.session_state[response_key] = ""
                st.success(
                    f"Saved Malayalam structured text **{saved['filename']}** "
                    f"(Version **v{saved['version']}**) with 4 categories."
                )
            else:
                saved = save_ai_diagnosis_report_pdf(
                    job_id=selected_job_id,
                    diagnostic_data=data,
                    ai_response_text=ai_response_text,
                    created_by=st.session_state.get("username", ""),
                )
                st.session_state[response_key] = ""
                st.success(f"Saved **{saved['filename']}** (Version **v{saved['version']}**) to `data/AI Report`.")

with tab_history:
    st.markdown(f"### Saved English PDF Reports for `{selected_job_id}` (Latest Version First)")
    reports = list_job_ai_reports(selected_job_id)

    if not reports:
        st.info("No English AI PDF reports generated yet for this job.")
    else:
        summary_rows = [
            {
                "Version": f"v{r['version']}",
                "File Name": r["filename"],
                "Last Updated": r["updated_at"],
                "Size (KB)": r["size_kb"],
            }
            for r in reports
        ]
        st.dataframe(summary_rows, use_container_width=True, hide_index=True)

        version_map = {f"v{r['version']} — {r['filename']} ({r['updated_at']})": r for r in reports}
        chosen_version_label = st.selectbox(
            "Select PDF Version to View or Download",
            options=list(version_map.keys()),
            index=0,
            key=f"select_report_ver_{selected_job_id}",
        )
        chosen_report = version_map[chosen_version_label]
        pdf_bytes = Path(chosen_report["path"]).read_bytes()

        st.download_button(
            label=f"⬇️ Download {chosen_report['filename']}",
            data=pdf_bytes,
            file_name=chosen_report["filename"],
            mime="application/pdf",
            key=f"dl_report_{selected_job_id}_v{chosen_report['version']}",
        )

        if hasattr(st, "pdf"):
            st.pdf(pdf_bytes, height=600)
        else:
            st.caption("Use the Download button above to open the saved PDF.")

    st.markdown("---")
    st.markdown(f"### Saved Malayalam Structured Text Reports for `{selected_job_id}`")
    ml_reports = list_job_malayalam_reports(selected_job_id)
    if not ml_reports:
        st.info("No Malayalam structured text reports saved yet for this job.")
    else:
        ml_rows = [
            {
                "Version": f"v{r['version']}",
                "File Name": r["filename"],
                "Last Updated": r["updated_at"],
                "Size (KB)": r["size_kb"],
            }
            for r in ml_reports
        ]
        st.dataframe(ml_rows, use_container_width=True, hide_index=True)
        latest_ml = ml_reports[0]
        for cat in MALAYALAM_CATEGORIES:
            items = latest_ml.get("categories", {}).get(cat, [])
            st.markdown(f"**{cat} (v{latest_ml['version']})**")
            if items:
                for item in items:
                    st.markdown(f"- {item}")
            else:
                st.caption("No items in this category.")