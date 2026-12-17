import base64
import html
import json
import os
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from functions.functions_inspection import (
    get_pending_inspection_jobs,
    get_job_max_version,
    get_finding_for_job_version,
    get_finding_images,
    save_or_update_finding,
    get_discounts,
    get_existing_estimate,
    get_estimate_items,
    calculate_tier_totals,
    save_full_estimate,
    compute_tier_status_message,
    format_findings_to_json,
    parse_json_or_text,
)
from functions.functions_quote_ai import (
    build_quotation_ai_prompt,
    get_job_full_quote_context,
    list_saved_quotation_ai_reports,
    load_saved_quotation_ai_report,
    parse_quotation_ai_response,
    save_quotation_ai_result_pdf,
)

st.set_page_config(page_title="Inspection & Estimates", layout="wide")

# ==============================================================================
# GLOBAL CONFIGURATION & BRANDING VARIABLES
# ==============================================================================
FONT_FAMILY = "Montserrat"
COLOR_BG = "#F9F9F6"
COLOR_TEXT = "#1A1A1A"
COLOR_MUTED = "#5C5C57"
COLOR_ACCENT = "#F05A28"
COLOR_ACCENT_HOVER = "#D64A1B"
COLOR_CARD_BG = "#FFFFFF"
COLOR_CARD_ALT = "#F4F4F0"
COLOR_BORDER = "#DCDCD6"
COLOR_AI_SURFACE = "#DCDCD6"       # Slight dark surface for AI capability block
COLOR_AI_SURFACE_ALT = "#DCDCD6"   # Slightly lighter dark surface for inner AI panels
COLOR_AI_TEXT = "#F5F5F2"          # High-contrast light text on dark AI block
COLOR_AI_MUTED = "#C7C7C0"         # Muted light text on dark AI block
COLOR_AI_BORDER = "#3E3E38"        # Border for dark AI block
# ==============================================================================

st.markdown(f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        html, body, [data-testid="stAppViewContainer"], .stApp {{
            background-color: {COLOR_BG} !important;
            color: {COLOR_TEXT} !important;
            font-family: 'Inter', sans-serif;
        }}

        [data-testid="stHeader"] {{
            background-color: {COLOR_BG} !important;
            color: {COLOR_TEXT} !important;
        }}

        .main-header {{
            font-family: '{FONT_FAMILY}', sans-serif;
            font-size: 1.8rem !important;
            font-weight: 700;
            color: {COLOR_ACCENT} !important;
            margin-bottom: 0.2rem;
        }}
        .sub-text {{
            font-size: 0.95rem;
            color: {COLOR_MUTED} !important;
            margin-bottom: 1.2rem;
        }}

        label, .stWidgetLabel, [data-testid="stWidgetLabel"] p, .stMarkdown p {{
            color: {COLOR_TEXT} !important;
            font-weight: 600 !important;
            font-size: 0.92rem !important;
        }}

        input, textarea, select, [data-baseweb="input"] input, [data-baseweb="textarea"] textarea {{
            background-color: {COLOR_CARD_BG} !important;
            color: {COLOR_TEXT} !important;
            border: 1px solid {COLOR_BORDER} !important;
            border-radius: 6px !important;
        }}
        input:focus, textarea:focus {{
            border-color: {COLOR_ACCENT} !important;
            box-shadow: 0 0 0 1px {COLOR_ACCENT} !important;
        }}

        ::placeholder, input::placeholder, textarea::placeholder {{
            color: {COLOR_MUTED} !important;
            opacity: 1 !important;
        }}

        div[data-baseweb="select"] > div {{
            background-color: {COLOR_CARD_BG} !important;
            color: {COLOR_TEXT} !important;
            border: 1px solid {COLOR_BORDER} !important;
            border-radius: 6px !important;
        }}
        div[data-baseweb="select"] span {{
            color: {COLOR_TEXT} !important;
        }}

        button[data-baseweb="tab"], [data-baseweb="tab"] p, [data-baseweb="tab"] div {{
            color: {COLOR_TEXT} !important;
            font-weight: 600 !important;
            font-size: 1rem !important;
            opacity: 1 !important;
        }}
        button[data-baseweb="tab"]:hover, button[data-baseweb="tab"]:hover p {{
            color: {COLOR_ACCENT} !important;
        }}
        button[aria-selected="true"], button[aria-selected="true"] p {{
            border-bottom: 3px solid {COLOR_ACCENT} !important;
            color: {COLOR_ACCENT} !important;
            font-weight: 700 !important;
        }}

        [data-testid="stFileUploader"] {{
            background-color: {COLOR_CARD_BG} !important;
            border: 1px dashed {COLOR_BORDER} !important;
            border-radius: 8px !important;
            padding: 0.8rem !important;
        }}
        [data-testid="stFileUploader"] section {{
            background-color: {COLOR_CARD_BG} !important;
        }}
        [data-testid="stFileUploader"] section > div {{
            color: {COLOR_TEXT} !important;
        }}
        [data-testid="stFileUploader"] small, [data-testid="stFileUploader"] span {{
            color: {COLOR_MUTED} !important;
        }}
        [data-testid="stFileUploader"] button {{
            background-color: {COLOR_TEXT} !important;
            color: #FFFFFF !important;
            border: 1px solid {COLOR_ACCENT} !important;
            font-weight: 600 !important;
        }}
        [data-testid="stFileUploader"] button * {{
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }}
        [data-testid="stFileUploader"] button:hover {{
            background-color: {COLOR_ACCENT} !important;
            color: #FFFFFF !important;
        }}
        [data-testid="stFileUploader"] button:hover * {{
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }}

        .stButton > button {{
            background-color: {COLOR_TEXT} !important;
            color: #FFFFFF !important;
            border: 1px solid {COLOR_TEXT} !important;
            font-weight: 600 !important;
            border-radius: 6px !important;
        }}
        .stButton > button * {{
            color: #FFFFFF !important;
        }}
        .stButton > button:hover {{
            border-color: {COLOR_ACCENT} !important;
            background-color: {COLOR_ACCENT} !important;
            color: #FFFFFF !important;
        }}
        .stButton > button:hover * {{
            color: #FFFFFF !important;
        }}

        .stButton > button[kind="primary"] {{
            background-color: {COLOR_ACCENT} !important;
            color: #FFFFFF !important;
            border: none !important;
            font-weight: 700 !important;
        }}
        .stButton > button[kind="primary"] * {{
            color: #FFFFFF !important;
        }}
        .stButton > button[kind="primary"]:hover {{
            background-color: {COLOR_ACCENT_HOVER} !important;
            color: #FFFFFF !important;
        }}

        /* Sized so text values like 'Malappuram' fit cleanly without clipping */
        [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{
            color: {COLOR_ACCENT} !important;
            font-size: 1.18rem !important;
            line-height: 1.25 !important;
            font-weight: 700 !important;
            opacity: 1 !important;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}
        [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {{
            color: {COLOR_MUTED} !important;
            font-size: 0.72rem !important;
            font-weight: 700 !important;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }}

        [data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {COLOR_CARD_BG} !important;
            border: 1px solid {COLOR_BORDER} !important;
            border-top: 4px solid {COLOR_ACCENT} !important;
            border-radius: 8px !important;
            padding: 1rem 1.15rem !important;
            margin-bottom: 1rem !important;
        }}

        /* Dark AI capability block using COLOR_AI_SURFACE */
        .ai-dark-shell {{
            background-color: {COLOR_AI_SURFACE} !important;
            color: {COLOR_AI_TEXT} !important;
            border: 1px solid {COLOR_AI_BORDER} !important;
            border-top: 4px solid {COLOR_ACCENT} !important;
            border-radius: 10px;
            padding: 1rem 1.15rem 1.15rem 1.15rem;
            margin-bottom: 1.25rem;
        }}
        .ai-dark-shell .ai-dark-title {{
            font-family: '{FONT_FAMILY}', sans-serif;
            font-size: 1.12rem;
            font-weight: 700;
            color: {COLOR_AI_TEXT} !important;
            margin: 0.25rem 0 0.2rem 0;
        }}
        .ai-dark-shell .ai-dark-sub {{
            font-size: 0.84rem;
            color: {COLOR_AI_MUTED} !important;
            margin-bottom: 0.85rem;
        }}
        .ai-dark-shell label,
        .ai-dark-shell .stWidgetLabel,
        .ai-dark-shell [data-testid="stWidgetLabel"] p,
        .ai-dark-shell .stMarkdown p,
        .ai-dark-shell .stMarkdown li,
        .ai-dark-shell .stCaption,
        .ai-dark-shell [data-testid="stCaptionContainer"] * {{
            color: {COLOR_AI_TEXT} !important;
        }}
        .ai-dark-shell [data-testid="stMetricLabel"],
        .ai-dark-shell [data-testid="stMetricLabel"] * {{
            color: {COLOR_AI_MUTED} !important;
        }}
        .ai-dark-shell input,
        .ai-dark-shell textarea,
        .ai-dark-shell [data-baseweb="input"] input,
        .ai-dark-shell [data-baseweb="textarea"] textarea {{
            background-color: {COLOR_AI_SURFACE_ALT} !important;
            color: {COLOR_AI_TEXT} !important;
            border: 1px solid {COLOR_AI_BORDER} !important;
            font-size: 0.88rem !important;
        }}
        .ai-dark-shell ::placeholder,
        .ai-dark-shell input::placeholder,
        .ai-dark-shell textarea::placeholder {{
            color: {COLOR_AI_MUTED} !important;
        }}
        .ai-dark-shell div[data-baseweb="select"] > div {{
            background-color: {COLOR_AI_SURFACE_ALT} !important;
            color: {COLOR_AI_TEXT} !important;
            border: 1px solid {COLOR_AI_BORDER} !important;
        }}
        .ai-dark-shell div[data-baseweb="select"] span {{
            color: {COLOR_AI_TEXT} !important;
        }}
        .ai-dark-shell [data-testid="stExpander"] details,
        .ai-dark-shell [data-testid="stExpander"] summary {{
            background-color: {COLOR_AI_SURFACE_ALT} !important;
            color: {COLOR_AI_TEXT} !important;
            border-color: {COLOR_AI_BORDER} !important;
        }}

        .ai-bot-pill {{
            display: inline-block;
            background-color: {COLOR_ACCENT};
            color: #FFFFFF !important;
            font-size: 0.72rem;
            font-weight: 700;
            padding: 2px 9px;
            border-radius: 999px;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}

        .ai-step-box {{
            background-color: {COLOR_AI_SURFACE_ALT};
            border: 1px solid {COLOR_AI_BORDER};
            border-radius: 8px;
            padding: 0.85rem 1rem;
        }}
        .ai-step-heading {{
            font-family: '{FONT_FAMILY}', sans-serif;
            font-size: 0.96rem;
            font-weight: 700;
            color: {COLOR_AI_TEXT} !important;
            margin-bottom: 0.55rem;
            padding-bottom: 0.35rem;
            border-bottom: 1px solid {COLOR_AI_BORDER};
        }}

        .quote-section-shell {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-top: 4px solid {COLOR_ACCENT};
            border-radius: 10px;
            padding: 1.15rem 1.25rem;
            margin-top: 0.5rem;
        }}

        .info-card {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-top: 4px solid {COLOR_ACCENT};
            border-radius: 8px;
            padding: 1.2rem;
            margin-bottom: 1.2rem;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.04);
        }}
        .card-title {{
            font-size: 1.15rem;
            font-weight: 700;
            color: {COLOR_TEXT} !important;
            margin-bottom: 0.8rem;
        }}

        .metric-card {{
            background: {COLOR_CARD_ALT};
            border: 1px solid {COLOR_BORDER};
            border-radius: 6px;
            padding: 0.8rem;
        }}
        .metric-label {{
            font-size: 0.75rem;
            text-transform: uppercase;
            color: {COLOR_MUTED};
            font-weight: 600;
        }}
        .metric-value {{
            font-size: 1rem;
            font-weight: 700;
            color: {COLOR_ACCENT};
        }}

        [data-testid="stForm"] {{
            border: 1px solid {COLOR_BORDER} !important;
            background-color: {COLOR_CARD_BG} !important;
            border-radius: 8px !important;
            padding: 1.2rem !important;
        }}
    </style>
""", unsafe_allow_html=True)


def _render_copy_button(text_to_copy: str, btn_id: str = "copy-quote-prompt-btn") -> None:
    payload = json.dumps(text_to_copy)
    safe_id = html.escape(btn_id)
    comp_html = f"""
    <div style="display: flex; align-items: center; gap: 10px; margin: 0.25rem 0 0.2rem 0;">
        <button
            id="{safe_id}"
            onclick="copyQuotePrompt_{safe_id.replace('-', '_')}()"
            style="
                background-color: #F05A28;
                color: #FFFFFF;
                border: none;
                border-radius: 6px;
                padding: 0.45rem 0.9rem;
                font-family: 'Inter', sans-serif;
                font-size: 0.86rem;
                font-weight: 600;
                cursor: pointer;
            "
        >
            Copy Prompt for Gemini
        </button>
        <span id="{safe_id}_status" style="font-family: 'Inter', sans-serif; font-size: 0.82rem; color: #F5F5F2; font-weight: 600;"></span>
    </div>
    <script>
        function copyQuotePrompt_{safe_id.replace('-', '_')}() {{
            const txt = {payload};
            const statusEl = document.getElementById("{safe_id}_status");
            if (navigator.clipboard && window.isSecureContext) {{
                navigator.clipboard.writeText(txt).then(
                    () => {{ statusEl.innerText = "Copied!"; }},
                    () => {{ statusEl.innerText = "Select & copy manually."; }}
                );
            }} else {{
                const ta = document.createElement("textarea");
                ta.value = txt;
                document.body.appendChild(ta);
                ta.select();
                try {{
                    document.execCommand("copy");
                    statusEl.innerText = "Copied!";
                }} catch (e) {{
                    statusEl.innerText = "Select & copy manually.";
                }}
                document.body.removeChild(ta);
            }}
        }}
    </script>
    """
    components.html(comp_html, height=42)


def _render_focused_quotation_output(parsed: dict) -> None:
    parts_rows = parsed.get("parts_rows", [])
    labour_rows = parsed.get("labour_rows", [])

    st.markdown("**Parts Required**")
    if parts_rows:
        st.dataframe(pd.DataFrame(parts_rows), use_container_width=True, hide_index=True)
    elif parsed.get("parts_bullets"):
        for b in parsed["parts_bullets"]:
            st.markdown(f"- {b}")
    else:
        st.caption("No structured parts table found.")

    st.markdown("**Suggested Labour Cost & Estimated Time**")
    if labour_rows:
        st.dataframe(pd.DataFrame(labour_rows), use_container_width=True, hide_index=True)
    elif parsed.get("labour_bullets"):
        for b in parsed["labour_bullets"]:
            st.markdown(f"- {b}")
    else:
        st.caption("No structured labour & time table found.")


def _render_pdf_viewer(pdf_bytes: bytes, filename: str, height: int = 520) -> None:
    """Renders an inline PDF viewer when supported by Streamlit, with a clean fallback."""
    if hasattr(st, "pdf"):
        st.pdf(pdf_bytes, height=height, key=f"pdf_view_{filename}")
        return

    b64_pdf = base64.b64encode(pdf_bytes).decode("utf-8")
    viewer_html = f"""
    <iframe
        src="data:application/pdf;base64,{b64_pdf}"
        width="100%"
        height="{height}"
        style="border: 1px solid {COLOR_AI_BORDER}; border-radius: 8px; background: #FFFFFF;"
        type="application/pdf"
    ></iframe>
    """
    components.html(viewer_html, height=height + 16)


st.markdown('<div class="main-header">Vehicle Inspection & Estimates</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-text">Perform diagnosis, record findings, and build multi-tiered cost estimates for customer approvals.</div>', unsafe_allow_html=True)

jobs = get_pending_inspection_jobs()

if not jobs:
    st.info("No open or pending jobs currently found.")
else:
    job_options = {
        f"{j['job_id']} | {j['registration_number']} ({j['vehicle_model']}) - Customer: {j['customer_name']}": j
        for j in jobs
    }

    selected_job_label = st.selectbox("Select Job Card:", list(job_options.keys()))
    selected_job = job_options[selected_job_label]
    job_id = selected_job["job_id"]

    with st.container():
        st.markdown('<div class="info-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="card-title">Job Details — {job_id}</div>', unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Customer</div><div class="metric-value">{selected_job["customer_name"]}</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Vehicle Reg</div><div class="metric-value">{selected_job["registration_number"]}</div></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Category</div><div class="metric-value">{selected_job["service_category"]}</div></div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Stage / Status</div><div class="metric-value">{selected_job.get("stage", "NEW")} / {selected_job.get("status", "OPEN")}</div></div>', unsafe_allow_html=True)

        st.markdown(f'<div style="margin-top: 0.8rem; font-size: 0.9rem; color: {COLOR_TEXT};"><b>Reported Complaint:</b> {selected_job["customer_complaint"]}</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    max_version = get_job_max_version(job_id)
    version_list = list(range(1, max_version + 1))

    v_col1, _ = st.columns([2, 3])
    with v_col1:
        selected_version = st.selectbox(
            "Select Version:",
            version_list,
            index=len(version_list) - 1,
            key=f"version_select_{job_id}"
        )

    tab_inspect, tab_estimate = st.tabs(["Inspection & Diagnosis", "Estimates & Quotes"])

    existing_finding = get_finding_for_job_version(job_id, selected_version)

    insp_edit_key = f"edit_mode_insp_{job_id}_v{selected_version}"
    est_edit_key = f"edit_mode_est_{job_id}_v{selected_version}"

    if insp_edit_key not in st.session_state:
        st.session_state[insp_edit_key] = False if existing_finding else True

    # =========================================================================
    # TAB 1: INSPECTION & DIAGNOSIS
    # =========================================================================
    with tab_inspect:
        def_notes = existing_finding.get("inspection_notes", "") if existing_finding else ""
        def_diag = existing_finding.get("diagnosis_done", "") if existing_finding else ""
        def_finding = existing_finding.get("finding", "") if existing_finding else ""
        def_root = existing_finding.get("root_cause", "") if existing_finding else ""
        def_severity = existing_finding.get("severity", "MEDIUM") if existing_finding else "MEDIUM"
        def_rec = existing_finding.get("recommendation", "") if existing_finding else ""
        def_tech = existing_finding.get("technician", "") if existing_finding else ""
        def_diag_fee = float(selected_job.get("diagnosis_fees", 0.0))

        inspection_title = (
            "Initial Inspection"
            if selected_version == 1
            else f"Additional Inspection ({selected_version - 1})"
        )
        st.subheader(f"Inspection & Diagnosis — {inspection_title}")

        if existing_finding and not st.session_state[insp_edit_key]:
            parsed_f = parse_json_or_text(def_finding)
            parsed_diag = parse_json_or_text(def_diag)
            parsed_root = parse_json_or_text(def_root)
            parsed_rec = parse_json_or_text(def_rec)

            st.markdown('<div class="info-card">', unsafe_allow_html=True)
            dc1, dc2 = st.columns(2)
            with dc1:
                st.markdown(f"**Technician:** {def_tech or 'Unassigned'}")
                st.markdown(f"**Severity Level:** `{def_severity}`")
                st.markdown(f"**Diagnosis Fee:** ₹{def_diag_fee:,.2f}")

                st.markdown("**Primary Findings / Defects:**")
                for i, item in enumerate(parsed_f, 1):
                    st.markdown(f"{i}. {item}")

                st.markdown("**Diagnosis Actions Completed:**")
                for i, item in enumerate(parsed_diag, 1):
                    st.markdown(f"{i}. {item}")

            with dc2:
                st.markdown("**Root Cause Analysis:**")
                for i, item in enumerate(parsed_root, 1):
                    st.markdown(f"{i}. {item}")

                st.markdown("**Recommendations / Action Plans:**")
                for i, item in enumerate(parsed_rec, 1):
                    st.markdown(f"{i}. {item}")

                st.markdown(f"**General Notes:**\n{def_notes or 'N/A'}")
            st.markdown('</div>', unsafe_allow_html=True)

            if st.button("Edit Inspection", key=f"btn_edit_insp_{job_id}_v{selected_version}"):
                st.session_state[insp_edit_key] = True
                st.rerun()

        else:
            parsed_f = parse_json_or_text(def_finding)
            parsed_diag = parse_json_or_text(def_diag)
            parsed_root = parse_json_or_text(def_root)
            parsed_rec = parse_json_or_text(def_rec)

            max_items = max(len(parsed_f), len(parsed_root), len(parsed_diag), len(parsed_rec), 1)

            finding_count_key = f"finding_count_{job_id}_v{selected_version}"
            if finding_count_key not in st.session_state:
                st.session_state[finding_count_key] = max_items

            f_btn_col1, f_btn_col2 = st.columns([1, 4])
            with f_btn_col1:
                if st.button("Add Finding Item", key=f"add_f_{job_id}_v{selected_version}"):
                    st.session_state[finding_count_key] += 1
                    st.rerun()
            with f_btn_col2:
                if st.session_state[finding_count_key] > 1:
                    if st.button("Remove Last Finding", key=f"rem_f_{job_id}_v{selected_version}"):
                        st.session_state[finding_count_key] -= 1
                        st.rerun()

            st.divider()

            with st.form(key=f"form_inspection_{job_id}_v{selected_version}"):
                top1, top2, top3 = st.columns(3)
                with top1:
                    tech = st.text_input("Technician Name", value=def_tech, placeholder="e.g. Alex Miller")
                with top2:
                    severity_opts = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
                    sev_idx = severity_opts.index(def_severity) if def_severity in severity_opts else 1
                    severity = st.selectbox("Severity Level", severity_opts, index=sev_idx)
                with top3:
                    diag_fee = st.number_input("Diagnosis Fee (₹)", min_value=0.0, value=def_diag_fee, step=100.0)

                findings_list_data = []

                for idx in range(st.session_state[finding_count_key]):
                    with st.container(border=True):
                        st.markdown(f"#### Finding Block #{idx + 1}")

                        cur_f = parsed_f[idx] if idx < len(parsed_f) else ""
                        cur_diag = parsed_diag[idx] if idx < len(parsed_diag) else ""
                        cur_root = parsed_root[idx] if idx < len(parsed_root) else ""
                        cur_rec = parsed_rec[idx] if idx < len(parsed_rec) else ""

                        fc1, fc2 = st.columns(2)
                        with fc1:
                            f_text = st.text_input(f"Primary Finding / Defect #{idx + 1} *", value=cur_f, placeholder="e.g. Worn front brake pads")
                            diag_text = st.text_area(f"Diagnosis Action Completed #{idx + 1}", value=cur_diag, placeholder="e.g. Visual Inspection & caliper check", height=80)
                        with fc2:
                            root_text = st.text_area(f"Root Cause Analysis #{idx + 1}", value=cur_root, placeholder="e.g. Excessive friction and heat wear", height=80)
                            rec_text = st.text_area(f"Recommendations / Action Plan #{idx + 1}", value=cur_rec, placeholder="e.g. Replace brake pads and resurface rotors", height=80)

                        findings_list_data.append({
                            "finding": f_text,
                            "diagnosis": diag_text,
                            "root_cause": root_text,
                            "recommendation": rec_text
                        })

                insp_notes = st.text_area("General Inspection Notes", value=def_notes, placeholder="Additional remarks...", height=100)

                uploaded_images = st.file_uploader(
                    "Upload New Inspection Photos",
                    type=["jpg", "jpeg", "png"],
                    accept_multiple_files=True,
                    key=f"file_uploader_{job_id}_v{selected_version}"
                )

                btn_save = st.form_submit_button(f"Save Inspection (Version {selected_version})", type="primary")

                if btn_save:
                    formatted_payload = format_findings_to_json(findings_list_data)

                    fid = save_or_update_finding(
                        job_id=job_id,
                        version=selected_version,
                        inspection_notes=insp_notes,
                        diagnosis_done=formatted_payload["diagnosis_done"],
                        finding=formatted_payload["finding"],
                        root_cause=formatted_payload["root_cause"],
                        severity=severity,
                        recommendation=formatted_payload["recommendation"],
                        technician=tech,
                        diagnosis_fee=diag_fee,
                        uploaded_files=uploaded_images
                    )
                    if fid:
                        st.session_state[insp_edit_key] = False
                        st.toast(f"Inspection details saved successfully for Version {selected_version}!")
                        st.success(f"Inspection record saved successfully! Finding ID: **{fid}**")
                        st.rerun()
                    else:
                        st.error("Failed to save inspection record.")

        if existing_finding:
            fid = existing_finding["finding_id"]
            imgs = get_finding_images(fid)
            if imgs:
                st.divider()
                st.subheader(f"Attached Photos (Version {selected_version})")
                img_cols = st.columns(4)
                for idx, img in enumerate(imgs):
                    col = img_cols[idx % 4]
                    img_path = img["image_url"]
                    if os.path.exists(img_path):
                        col.image(img_path, use_container_width=True, caption=f"Photo #{idx+1}")
                    else:
                        col.warning(f"File not found: {img_path}")

    # =========================================================================
    # TAB 2: ESTIMATES & QUOTES (COLLAPSIBLE DARK AI BLOCK + SEPARATE QUOTE BLOCK)
    # =========================================================================
    with tab_estimate:
        ai_open_key = f"qai_block_open_{job_id}_v{selected_version}"
        if ai_open_key not in st.session_state:
            st.session_state[ai_open_key] = True

        st.markdown('<div class="ai-dark-shell">', unsafe_allow_html=True)
        hdr_l, hdr_r = st.columns([4, 1.2])
        with hdr_l:
            st.markdown('<span class="ai-bot-pill">AI Quotation Assistant • Malappuram, KL</span>', unsafe_allow_html=True)
            st.markdown('<div class="ai-dark-title">Parts, Brand, Cost & Labour Time Assistant</div>', unsafe_allow_html=True)
            st.markdown('<div class="ai-dark-sub">Uses inspection root causes & recommended actions to generate Parts Required and Suggested Labour Cost & Estimated Time.</div>', unsafe_allow_html=True)
        with hdr_r:
            toggle_label = "Close AI Block" if st.session_state[ai_open_key] else "Open AI Block"
            if st.button(toggle_label, key=f"qai_toggle_btn_{job_id}_v{selected_version}", use_container_width=True):
                st.session_state[ai_open_key] = not st.session_state[ai_open_key]
                st.rerun()

        if st.session_state[ai_open_key]:
            quote_ctx = get_job_full_quote_context(job_id=job_id, version=selected_version)
            prev_visits = quote_ctx.get("previous_visits", [])
            ctx_findings = quote_ctx.get("findings", [])

            top_ai_left, top_ai_right = st.columns([1.05, 1.2], gap="large")

            with top_ai_left:
                st.markdown('<div class="ai-step-box">', unsafe_allow_html=True)
                st.markdown('<div class="ai-step-heading">1. Prompt from Root Cause & Recommendation</div>', unsafe_allow_html=True)

                m1, m2, m3 = st.columns([0.8, 0.8, 1.4])
                m1.metric("Past Visits", len(prev_visits))
                m2.metric("Findings", len(ctx_findings))
                m3.metric("City", "Malappuram")

                if prev_visits:
                    with st.expander(f"Previous Visits ({len(prev_visits)})", expanded=False):
                        for pv in prev_visits[:5]:
                            st.markdown(f"- **{pv.get('job_id')}** ({pv.get('created_date') or 'N/A'}): {pv.get('customer_complaint') or ''}")

                extra_notes = st.text_input(
                    "Optional note (e.g., OEM only, urgent bay slot)",
                    value="",
                    key=f"qai_extra_notes_{job_id}_v{selected_version}",
                )

                fresh_prompt = build_quotation_ai_prompt(
                    context=quote_ctx,
                    version=selected_version,
                    extra_instructions=extra_notes,
                )
                q_prompt_key = f"qai_prompt_state_{job_id}_v{selected_version}"
                q_prompt_ta_key = f"qai_prompt_ta_{job_id}_v{selected_version}"
                if q_prompt_key not in st.session_state:
                    st.session_state[q_prompt_key] = fresh_prompt

                act_c1, act_c2 = st.columns([1, 1.3])
                with act_c1:
                    if st.button("Rebuild Prompt", key=f"qai_rebuild_{job_id}_v{selected_version}", use_container_width=True):
                        st.session_state[q_prompt_key] = fresh_prompt
                        st.session_state[q_prompt_ta_key] = fresh_prompt
                        st.rerun()
                with act_c2:
                    _render_copy_button(st.session_state[q_prompt_key], btn_id=f"copy_qai_{job_id}_v{selected_version}")

                edited_q_prompt = st.text_area(
                    "Prompt for Gemini",
                    value=st.session_state[q_prompt_key],
                    height=165,
                    key=q_prompt_ta_key,
                )
                st.session_state[q_prompt_key] = edited_q_prompt
                st.markdown("</div>", unsafe_allow_html=True)

            with top_ai_right:
                st.markdown('<div class="ai-step-box">', unsafe_allow_html=True)
                st.markdown('<div class="ai-step-heading">2. Gemini Output or Saved Report</div>', unsafe_allow_html=True)

                resp_key = f"qai_gemini_raw_{job_id}_v{selected_version}"
                parsed_key = f"qai_parsed_result_{job_id}_v{selected_version}"

                view_mode = st.radio(
                    "Source",
                    ["Paste & Process Gemini Result", "Pick Saved PDF Report"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key=f"qai_view_mode_{job_id}_v{selected_version}",
                )

                if view_mode == "Paste & Process Gemini Result":
                    pasted_gemini = st.text_area(
                        "Paste Gemini response here",
                        value=st.session_state.get(resp_key, ""),
                        height=135,
                        placeholder="Paste Gemini output here...",
                        key=f"qai_resp_ta_{job_id}_v{selected_version}",
                    )
                    st.session_state[resp_key] = pasted_gemini

                    b1, b2 = st.columns(2)
                    with b1:
                        if st.button("Show Result", type="primary", key=f"qai_parse_btn_{job_id}_v{selected_version}", use_container_width=True):
                            if not pasted_gemini.strip():
                                st.warning("Paste Gemini's response first.")
                            else:
                                st.session_state[parsed_key] = parse_quotation_ai_response(pasted_gemini)
                                st.rerun()
                    with b2:
                        if st.button("Save as PDF", key=f"qai_save_pdf_btn_{job_id}_v{selected_version}", use_container_width=True):
                            active_parsed = st.session_state.get(parsed_key)
                            if not active_parsed and pasted_gemini.strip():
                                active_parsed = parse_quotation_ai_response(pasted_gemini)
                                st.session_state[parsed_key] = active_parsed

                            if not active_parsed or not active_parsed.get("raw_text"):
                                st.warning("Paste a Gemini response first.")
                            else:
                                saved_pdf = save_quotation_ai_result_pdf(
                                    job_id=job_id,
                                    version=selected_version,
                                    parsed_result=active_parsed,
                                    vehicle_label=f"{selected_job.get('registration_number', '')} ({selected_job.get('vehicle_model', '')})",
                                    created_by=st.session_state.get("username", "Estimator"),
                                )
                                st.success(f"Saved **{saved_pdf['filename']}**")

                    active_parsed = st.session_state.get(parsed_key)
                    if active_parsed and active_parsed.get("raw_text"):
                        st.divider()
                        _render_focused_quotation_output(active_parsed)

                else:
                    saved_list = list_saved_quotation_ai_reports(job_id=None)
                    if not saved_list:
                        st.info("No saved Quotation AI PDFs yet.")
                    else:
                        report_map = {
                            f"{r['filename']} ({r['updated_at']})": r["path"]
                            for r in saved_list
                        }
                        chosen_saved = st.selectbox(
                            "Select Saved Report",
                            options=list(report_map.keys()),
                            key=f"qai_saved_select_{job_id}_v{selected_version}",
                        )
                        loaded = load_saved_quotation_ai_report(report_map[chosen_saved])
                        st.download_button(
                            label=f"Download {loaded['filename']}",
                            data=loaded["pdf_bytes"],
                            file_name=loaded["filename"],
                            mime="application/pdf",
                            key=f"qai_dl_saved_{job_id}_v{selected_version}",
                        )
                        _render_pdf_viewer(loaded["pdf_bytes"], loaded["filename"], height=520)

                st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

        # SEPARATE QUOTATION SECTION: SINGLE TIER FIRST, MULTI-TIER SECOND
        st.markdown('<div class="quote-section-shell">', unsafe_allow_html=True)
        estimate_title = (
            "Initial Estimate"
            if selected_version == 1
            else f"Additional Estimate ({selected_version - 1})"
        )

        st.subheader(f"Quotation Section — {estimate_title}")

        existing_est = get_existing_estimate(job_id, selected_version)
        existing_items = get_estimate_items(existing_est["estimate_id"]) if existing_est else []

        if est_edit_key not in st.session_state:
            st.session_state[est_edit_key] = False if existing_est else True

        if existing_est and not st.session_state[est_edit_key]:
            st.markdown('<div class="info-card">', unsafe_allow_html=True)
            st.markdown(f"### Estimate Overview ({existing_est.get('estimate_id')})")

            e_col1, e_col2, e_col3 = st.columns(3)
            with e_col1:
                n_tiers = int(existing_est.get("number_of_tiers", 1))
                st.markdown(f"**Number of Tiers:** {n_tiers}")

                t_labels = [existing_est.get("tier_1")]
                if n_tiers >= 2 and existing_est.get("tier_2"):
                    t_labels.append(existing_est.get("tier_2"))
                if n_tiers >= 3 and existing_est.get("tier_3"):
                    t_labels.append(existing_est.get("tier_3"))

                st.markdown(f"**Tier Labels:** {' / '.join(filter(None, t_labels))}")

            with e_col2:
                st.markdown(f"**Labour Total:** ₹{existing_est.get('labour_cost', 0.0):,.2f}")
                st.markdown(f"**Consumables:** ₹{existing_est.get('consumables_cost', 0.0):,.2f}")
            with e_col3:
                st.markdown(f"**Discount Applied:** ₹{existing_est.get('discount', 0.0):,.2f}")
                st.markdown(f"**Prepared By:** {existing_est.get('created_by')}")

            st.markdown("---")
            st.markdown("##### Included Parts")
            disp_parts = [i for i in existing_items if i.get("item_type") == "parts"]
            if disp_parts:
                part_df = pd.DataFrame(disp_parts)[["description", "quantity", "tier1_unit_price", "tier2_unit_price", "tier3_unit_price"]]
                st.dataframe(part_df, use_container_width=True)
            else:
                st.info("No parts items included in this estimate.")

            st.markdown("##### Included Labour Items")
            disp_labour = [i for i in existing_items if i.get("item_type") == "labour"]
            if disp_labour:
                labour_df = pd.DataFrame(disp_labour)[["description", "tier1_unit_price"]]
                labour_df.columns = ["Labour Description", "Cost (₹)"]
                st.dataframe(labour_df, use_container_width=True)

            st.markdown('</div>', unsafe_allow_html=True)

            if st.button("Edit Estimate", key=f"btn_edit_est_{job_id}_v{selected_version}"):
                st.session_state[est_edit_key] = True
                st.rerun()

        else:
            default_quote_mode_idx = 0
            if existing_est and int(existing_est.get("number_of_tiers", 1)) > 1:
                default_quote_mode_idx = 1

            with st.container(border=True):
                quote_mode = st.radio(
                    "Select Quote Building Method:",
                    ["Single Tier Selection per Item", "Multi-Tier Comparison Matrix"],
                    index=default_quote_mode_idx,
                    horizontal=True,
                    key=f"quote_mode_{job_id}_v{selected_version}"
                )

            if quote_mode == "Single Tier Selection per Item":
                num_tiers = 1
                t1_name = "Standard Quote"
                t2_name, t3_name = "", ""
                def_consumables = float(existing_est.get("consumables_cost", 0.0)) if existing_est else 0.0

                st.markdown("##### Part Items (Single Tier Selection per Part)")

                part_key = f"part_count_{job_id}_v{selected_version}"
                existing_parts = [i for i in existing_items if i.get("item_type") == "parts"]
                if part_key not in st.session_state:
                    st.session_state[part_key] = len(existing_parts)

                p_btn_col1, p_btn_col2 = st.columns([1, 4])
                with p_btn_col1:
                    if st.button("Add Part Item", key=f"add_p_single_{job_id}_v{selected_version}"):
                        st.session_state[part_key] += 1
                        st.rerun()
                with p_btn_col2:
                    if st.session_state[part_key] > 0:
                        if st.button("Remove Last Item", key=f"rem_p_single_{job_id}_v{selected_version}"):
                            st.session_state[part_key] -= 1
                            st.rerun()

                parts_data = []

                for idx in range(st.session_state[part_key]):
                    p_item = existing_parts[idx] if idx < len(existing_parts) else {}

                    with st.container(border=True):
                        st.markdown(f"**Part #{idx + 1}**")

                        pc1, pc2, pc3, pc4 = st.columns([3, 1, 2, 2])
                        with pc1:
                            p_desc = st.text_input("Part Description", value=p_item.get("description", ""), key=f"pdesc_s_{idx}_{job_id}_v{selected_version}")
                        with pc2:
                            p_qty = st.number_input("Qty", min_value=0.1, value=float(p_item.get("quantity", 1.0)), step=1.0, key=f"pqty_s_{idx}_{job_id}_v{selected_version}")
                        with pc3:
                            p_tier_choice = st.selectbox(
                                "Select Tier Type",
                                ["Standard", "Aftermarket", "Used", "Custom"],
                                key=f"ptier_choice_{idx}_{job_id}_v{selected_version}"
                            )
                            if p_tier_choice == "Custom":
                                custom_tier_label = st.text_input("Custom Tier Name", value="Custom", key=f"cust_tlabel_{idx}_{job_id}_v{selected_version}")
                                p_desc = f"{p_desc} [{custom_tier_label}]" if p_desc else custom_tier_label
                            else:
                                p_desc = f"{p_desc} [{p_tier_choice}]" if p_desc else p_tier_choice

                        with pc4:
                            has_range_data = bool(p_item.get("tier1_unit_price_range"))
                            default_mode = "Price Range" if has_range_data else "Fixed Price"
                            p_price_type = st.radio(
                                "Pricing Mode",
                                ["Fixed Price", "Price Range"],
                                index=0 if default_mode == "Fixed Price" else 1,
                                horizontal=True,
                                key=f"ptype_s_{idx}_{job_id}_v{selected_version}"
                            )

                        sc1, _ = st.columns([2, 2])
                        with sc1:
                            if p_price_type == "Fixed Price":
                                s_val = st.number_input("Unit Price (₹)", min_value=0.0, value=float(p_item.get("tier1_unit_price", 0.0)), step=100.0, key=f"spval_{idx}_{job_id}_v{selected_version}")
                                s_rng = ""
                            else:
                                s_val = 0.0
                                s_rng = st.text_input("Price Range (₹)", value=p_item.get("tier1_unit_price_range", ""), placeholder="e.g. 100-150", key=f"srng_{idx}_{job_id}_v{selected_version}")

                        parts_data.append({
                            "description": p_desc,
                            "quantity": p_qty,
                            "pricing_type": p_price_type,
                            "tier1_price": s_val, "tier1_range": s_rng,
                            "tier2_price": 0.0, "tier2_range": "",
                            "tier3_price": 0.0, "tier3_range": "",
                        })

            else:
                def_num_tiers = int(existing_est.get("number_of_tiers", 3)) if existing_est and int(existing_est.get("number_of_tiers", 3)) > 1 else 2
                def_t1 = existing_est.get("tier_1", "Premium") if existing_est else "Premium"
                def_t2 = existing_est.get("tier_2", "Aftermarket") if existing_est else "Aftermarket"
                def_t3 = existing_est.get("tier_3", "Used") if existing_est else "Used"
                def_consumables = float(existing_est.get("consumables_cost", 0.0)) if existing_est else 0.0

                with st.container(border=True):
                    ec1, ec2, ec3, ec4 = st.columns(4)
                    with ec1:
                        num_tiers = st.number_input("Number of Tiers", min_value=1, max_value=3, value=def_num_tiers, key=f"nt_{job_id}_v{selected_version}")
                    with ec2:
                        t1_name = st.text_input("Tier 1 Label", value=def_t1, key=f"t1_{job_id}_v{selected_version}")
                    with ec3:
                        t2_name = st.text_input("Tier 2 Label", value=def_t2, disabled=(num_tiers < 2), key=f"t2_{job_id}_v{selected_version}")
                    with ec4:
                        t3_name = st.text_input("Tier 3 Label", value=def_t3, disabled=(num_tiers < 3), key=f"t3_{job_id}_v{selected_version}")

                st.markdown("##### Part Items & Pricing (Multi-Tier)")

                part_key = f"part_count_{job_id}_v{selected_version}"
                existing_parts = [i for i in existing_items if i.get("item_type") == "parts"]
                if part_key not in st.session_state:
                    st.session_state[part_key] = len(existing_parts)

                p_btn_col1, p_btn_col2 = st.columns([1, 4])
                with p_btn_col1:
                    if st.button("Add Part Item", key=f"add_p_{job_id}_v{selected_version}"):
                        st.session_state[part_key] += 1
                        st.rerun()
                with p_btn_col2:
                    if st.session_state[part_key] > 0:
                        if st.button("Remove Last Item", key=f"rem_p_{job_id}_v{selected_version}"):
                            st.session_state[part_key] -= 1
                            st.rerun()

                parts_data = []

                for idx in range(st.session_state[part_key]):
                    p_item = existing_parts[idx] if idx < len(existing_parts) else {}

                    with st.container(border=True):
                        st.markdown(f"**Part #{idx + 1}**")

                        pcol1, pcol2, pcol3 = st.columns([3, 1, 2])
                        with pcol1:
                            p_desc = st.text_input("Part Description", value=p_item.get("description", ""), key=f"pdesc_{idx}_{job_id}_v{selected_version}")
                        with pcol2:
                            p_qty = st.number_input("Qty", min_value=0.1, value=float(p_item.get("quantity", 1.0)), step=1.0, key=f"pqty_{idx}_{job_id}_v{selected_version}")
                        with pcol3:
                            has_range_data = bool(p_item.get("tier1_unit_price_range") or p_item.get("tier2_unit_price_range") or p_item.get("tier3_unit_price_range"))
                            default_mode = "Price Range" if has_range_data else "Fixed Price"
                            p_price_type = st.radio(
                                "Pricing Mode",
                                ["Fixed Price", "Price Range"],
                                index=0 if default_mode == "Fixed Price" else 1,
                                horizontal=True,
                                key=f"ptype_{idx}_{job_id}_v{selected_version}"
                            )

                        tcol1, tcol2, tcol3 = st.columns(3)

                        with tcol1:
                            if p_price_type == "Fixed Price":
                                t1_val = st.number_input(f"{t1_name} Unit Price (₹)", min_value=0.0, value=float(p_item.get("tier1_unit_price", 0.0)), step=100.0, key=f"t1p_{idx}_{job_id}_v{selected_version}")
                                t1_rng = ""
                            else:
                                t1_val = 0.0
                                t1_rng = st.text_input(f"{t1_name} Price Range (₹)", value=p_item.get("tier1_unit_price_range", ""), placeholder="e.g. 100-150", key=f"t1r_{idx}_{job_id}_v{selected_version}")

                        with tcol2:
                            if num_tiers >= 2:
                                if p_price_type == "Fixed Price":
                                    t2_val = st.number_input(f"{t2_name} Unit Price (₹)", min_value=0.0, value=float(p_item.get("tier2_unit_price", 0.0)), step=100.0, key=f"t2p_{idx}_{job_id}_v{selected_version}")
                                    t2_rng = ""
                                else:
                                    t2_val = 0.0
                                    t2_rng = st.text_input(f"{t2_name} Price Range (₹)", value=p_item.get("tier2_unit_price_range", ""), placeholder="e.g. 80-120", key=f"t2r_{idx}_{job_id}_v{selected_version}")
                            else:
                                t2_val, t2_rng = 0.0, ""

                        with tcol3:
                            if num_tiers >= 3:
                                if p_price_type == "Fixed Price":
                                    t3_val = st.number_input(f"{t3_name} Unit Price (₹)", min_value=0.0, value=float(p_item.get("tier3_unit_price", 0.0)), step=100.0, key=f"t3p_{idx}_{job_id}_v{selected_version}")
                                    t3_rng = ""
                                else:
                                    t3_val = 0.0
                                    t3_rng = st.text_input(f"{t3_name} Price Range (₹)", value=p_item.get("tier3_unit_price_range", ""), placeholder="e.g. 50-70", key=f"t3r_{idx}_{job_id}_v{selected_version}")
                            else:
                                t3_val, t3_rng = 0.0, ""

                        parts_data.append({
                            "description": p_desc,
                            "quantity": p_qty,
                            "pricing_type": p_price_type,
                            "tier1_price": t1_val, "tier1_range": t1_rng,
                            "tier2_price": t2_val, "tier2_range": t2_rng,
                            "tier3_price": t3_val, "tier3_range": t3_rng,
                        })

            st.markdown("##### Labour Types & Costs")
            labour_key = f"labour_count_{job_id}_v{selected_version}"
            existing_labour = [i for i in existing_items if i.get("item_type") == "labour"]

            if labour_key not in st.session_state:
                st.session_state[labour_key] = max(len(existing_labour), 1)

            l_btn_col1, l_btn_col2 = st.columns([1, 4])
            with l_btn_col1:
                if st.button("Add Labour Type", key=f"add_l_{job_id}_v{selected_version}"):
                    st.session_state[labour_key] += 1
                    st.rerun()
            with l_btn_col2:
                if st.session_state[labour_key] > 1:
                    if st.button("Remove Labour Type", key=f"rem_l_{job_id}_v{selected_version}"):
                        st.session_state[labour_key] -= 1
                        st.rerun()

            labour_items_data = []
            labour_options = ["General Labour", "Mechanical Repair", "Electrical Diagnosis", "Body Work & Paint", "Wheel Alignment & Balancing", "Custom"]

            for l_idx in range(st.session_state[labour_key]):
                l_item = existing_labour[l_idx] if l_idx < len(existing_labour) else {}

                with st.container(border=True):
                    l_col1, l_col2 = st.columns(2)

                    with l_col1:
                        l_type = st.selectbox(f"Labour Type #{l_idx+1}", labour_options, key=f"ltype_{l_idx}_{job_id}_v{selected_version}")
                        if l_type == "Custom":
                            l_desc = st.text_input(f"Custom Labour Description #{l_idx+1}", value=l_item.get("description", ""), key=f"ldesc_{l_idx}_{job_id}_v{selected_version}")
                        else:
                            l_desc = l_type
                    with l_col2:
                        l_cost = st.number_input(f"Labour Charge (₹) #{l_idx+1}", min_value=0.0, value=float(l_item.get("tier1_unit_price", 100.0)), step=100.0, key=f"lcost_{l_idx}_{job_id}_v{selected_version}")

                    labour_items_data.append({"description": l_desc, "cost": l_cost})

            total_labour_cost = sum(i["cost"] for i in labour_items_data)

            st.markdown("##### Consumables & Promo Discounts")
            with st.container(border=True):
                lc1, lc2 = st.columns(2)
                with lc1:
                    consumables = st.number_input("Consumables Cost (₹)", min_value=0.0, value=def_consumables, step=100.0, key=f"cons_{job_id}_v{selected_version}")
                with lc2:
                    available_discounts = get_discounts()
                    disc_options = {"None (₹0)": 0.0}
                    for d in available_discounts:
                        label = f"{d['promo_name']} ({d['percentage_discount']}% / ₹{d['flat_discount']})"
                        disc_options[label] = d["flat_discount"] if d["flat_discount"] > 0 else d["percentage_discount"]

                    selected_disc_label = st.selectbox("Apply Promo Discount", list(disc_options.keys()), key=f"disc_{job_id}_v{selected_version}")
                    discount_val = disc_options[selected_disc_label]

                created_by = st.text_input("Estimate Prepared By", value="Front Desk Admin", key=f"prep_{job_id}_v{selected_version}")

            st.markdown("##### Live Cost Calculations")
            with st.container(border=True):
                calc_col1, calc_col2, calc_col3 = st.columns(3)

                t1_totals = calculate_tier_totals(parts_data, 1, total_labour_cost, consumables, discount_val)
                t1_msg = compute_tier_status_message(num_tiers, 1, parts_data)

                t2_totals = calculate_tier_totals(parts_data, 2, total_labour_cost, consumables, discount_val) if num_tiers >= 2 else None
                t2_msg = compute_tier_status_message(num_tiers, 2, parts_data) if num_tiers >= 2 else ""

                t3_totals = calculate_tier_totals(parts_data, 3, total_labour_cost, consumables, discount_val) if num_tiers >= 3 else None
                t3_msg = compute_tier_status_message(num_tiers, 3, parts_data) if num_tiers >= 3 else ""

                with calc_col1:
                    st.metric(f"Total {t1_name}", t1_totals["formatted"])
                    st.caption(f":orange[{t1_msg}]" if "excludes" in t1_msg or "No parts" in t1_msg else f":green[{t1_msg}]")

                with calc_col2:
                    if num_tiers >= 2 and t2_totals:
                        st.metric(f"Total {t2_name}", t2_totals["formatted"])
                        st.caption(f":orange[{t2_msg}]" if "excludes" in t2_msg or "No parts" in t2_msg else f":green[{t2_msg}]")

                with calc_col3:
                    if num_tiers >= 3 and t3_totals:
                        st.metric(f"Total {t3_name}", t3_totals["formatted"])
                        st.caption(f":orange[{t3_msg}]" if "excludes" in t3_msg or "No parts" in t3_msg else f":green[{t3_msg}]")

            @st.dialog("Missing Inspection Record")
            def confirm_save_without_inspection():
                st.warning("No inspection findings or diagnostic data have been recorded for this job card version.")
                st.write("Are you sure you want to proceed and save this quotation without an inspection?")

                d_col1, d_col2 = st.columns(2)
                with d_col1:
                    if st.button("Yes, Save Quotation", type="primary", use_container_width=True):
                        n_status = "OPEN" if selected_version == 1 else "ADDITIONAL WORK"
                        est_id = save_full_estimate(
                            job_id=job_id,
                            version=selected_version,
                            num_tiers=num_tiers,
                            tier1_name=t1_name,
                            tier2_name=t2_name,
                            tier3_name=t3_name,
                            labour_cost=total_labour_cost,
                            labour_items=labour_items_data,
                            consumables_cost=consumables,
                            discount_val=discount_val,
                            created_by=created_by,
                            parts_list=parts_data,
                            new_stage="QUOTATION CREATED",
                            new_status=n_status
                        )
                        if est_id:
                            st.session_state[est_edit_key] = False
                            st.toast("Estimate saved successfully!")
                            st.success(f"Quotation saved successfully! Estimate ID: **{est_id}**")
                            st.rerun()
                with d_col2:
                    if st.button("Cancel", use_container_width=True):
                        st.rerun()

            if st.button("Save & Generate Quotation", type="primary", key=f"save_est_{job_id}_v{selected_version}"):
                if not existing_finding or not existing_finding.get("finding"):
                    confirm_save_without_inspection()
                else:
                    n_status = "OPEN" if selected_version == 1 else "ADDITIONAL WORK"
                    est_id = save_full_estimate(
                        job_id=job_id,
                        version=selected_version,
                        num_tiers=num_tiers,
                        tier1_name=t1_name,
                        tier2_name=t2_name,
                        tier3_name=t3_name,
                        labour_cost=total_labour_cost,
                        labour_items=labour_items_data,
                        consumables_cost=consumables,
                        discount_val=discount_val,
                        created_by=created_by,
                        parts_list=parts_data,
                        new_stage="QUOTATION CREATED",
                        new_status=n_status
                    )
                    if est_id:
                        st.session_state[est_edit_key] = False
                        st.toast("Estimate saved successfully!")
                        st.success(f"Quotation saved successfully! Estimate ID: **{est_id}**")
                        st.rerun()
                    else:
                        st.error("Failed to save estimate.")

        st.markdown("</div>", unsafe_allow_html=True)