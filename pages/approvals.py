import os
import json
import pandas as pd
import streamlit as st
from functions.functions_approvals import (
    approve_estimate_and_job,
    delete_estimate_and_job,
    disapprove_estimate_and_job,
    generate_estimate_pdf,
    get_estimate_items,
    get_finding_for_job_version,
    get_finding_images,
    get_quotation_created_jobs,
    send_whatsapp_quote_dummy,
    update_advance_received,
    update_part_item_tier_selection,
)

st.set_page_config(page_title="Burkin Auto - Approvals", layout="wide")

# ==============================================================================
# 🎨 GLOBAL CONFIGURATION & BRANDING VARIABLES
# ==============================================================================
FONT_FAMILY = "Montserrat"
COLOR_BG = "#F9F9F6"
COLOR_TEXT = "#1A1A1A"
COLOR_MUTED = "#666666"
COLOR_ACCENT = "#F05A28"
COLOR_CARD_BG = "#FFFFFF"
COLOR_CARD_ALT = "#F4F4F0"
COLOR_BORDER = "#DCDCD6"
# ==============================================================================

# Modern Light Creme Theme CSS Setup
st.markdown(
    f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        
        /* Global Background & Typography */
        html, body, [data-testid="stAppViewContainer"], .stApp {{
            background-color: {COLOR_BG} !important;
            color: {COLOR_TEXT} !important;
            font-family: 'Inter', sans-serif;
        }}

        [data-testid="stHeader"] {{
            background-color: {COLOR_BG} !important;
            color: {COLOR_TEXT} !important;
        }}

        /* Headers & Subtitles */
        .main-title {{
            font-family: '{FONT_FAMILY}', sans-serif;
            font-size: 1.8rem !important;
            font-weight: 700;
            color: {COLOR_ACCENT} !important;
            margin-bottom: 0.2rem;
            letter-spacing: -0.02em;
        }}
        .sub-title {{
            font-size: 0.95rem;
            color: {COLOR_MUTED} !important;
            margin-bottom: 1.5rem;
        }}

        /* High Contrast Labels */
        label, .stWidgetLabel, [data-testid="stWidgetLabel"] p, .stMarkdown p {{
            color: {COLOR_TEXT} !important;
            font-weight: 600 !important;
            font-size: 0.95rem !important;
        }}

        /* Text Inputs & Textareas */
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

        /* Summary Card Box */
        .summary-card {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-left: 6px solid {COLOR_ACCENT};
            border-radius: 10px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 0.8rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
        }}

        /* Badges */
        .badge-inspection {{
            background-color: {COLOR_CARD_ALT};
            color: {COLOR_ACCENT};
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            padding: 0.35rem 0.8rem;
            border-radius: 20px;
            border: 1px solid {COLOR_BORDER};
            display: inline-block;
            margin-bottom: 0.8rem;
        }}
        .badge-stage {{
            background-color: {COLOR_CARD_ALT};
            color: #10B981;
            font-size: 0.8rem;
            font-weight: 600;
            padding: 0.2rem 0.6rem;
            border-radius: 6px;
            border: 1px solid #10B981;
            display: inline-block;
        }}
        .badge-code {{
            background-color: {COLOR_CARD_ALT};
            color: {COLOR_TEXT};
            font-family: monospace;
            font-size: 0.85rem;
            padding: 0.2rem 0.5rem;
            border-radius: 6px;
            border: 1px solid {COLOR_BORDER};
            display: inline-block;
        }}

        /* Internal Panels & Sub-cards */
        .subsection-panel {{
            background-color: {COLOR_CARD_ALT};
            border: 1px solid {COLOR_BORDER};
            border-radius: 10px;
            padding: 1.25rem;
            margin-top: 1rem;
            margin-bottom: 1rem;
        }}
        .section-title {{
            font-size: 1rem;
            font-weight: 700;
            color: {COLOR_TEXT} !important;
            margin-bottom: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }}

        .item-subcard {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-left: 4px solid {COLOR_ACCENT};
            border-radius: 8px;
            padding: 1rem;
            margin-bottom: 0.75rem;
        }}
        
        .detail-card {{
            background-color: {COLOR_CARD_ALT};
            border-radius: 8px;
            padding: 1.2rem;
            border: 1px solid {COLOR_BORDER};
            height: 100%;
        }}

        .card-divider {{
            margin: 1rem 0;
            border: none;
            border-top: 1px solid {COLOR_BORDER};
        }}

        /* Streamlit Expander Dark Override */
        [data-testid="stExpander"] {{
            background-color: {COLOR_CARD_BG} !important;
            border: 1px solid {COLOR_BORDER} !important;
            border-radius: 8px !important;
            margin-bottom: 2rem !important;
        }}
        [data-testid="stExpander"] details summary span p {{
            color: {COLOR_ACCENT} !important;
            font-weight: 700 !important;
            font-size: 1rem !important;
        }}

        /* Buttons Styling */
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
            background-color: #D94E20 !important;
            color: #FFFFFF !important;
        }}

        /* Download Button Styling Override */
        [data-testid="stDownloadButton"] > button {{
            background-color: {COLOR_TEXT} !important;
            color: #FFFFFF !important;
            border: 1px solid {COLOR_TEXT} !important;
            font-weight: 600 !important;
        }}
        [data-testid="stDownloadButton"] > button * {{
            color: #FFFFFF !important;
        }}
        [data-testid="stDownloadButton"] > button:hover {{
            border-color: {COLOR_ACCENT} !important;
            background-color: {COLOR_ACCENT} !important;
            color: #FFFFFF !important;
        }}
    </style>
""",
    unsafe_allow_html=True,
)

def render_bullet_list(raw_data, label: str):
    """Parses JSON list strings or plain text into clean, formatted bullet lists."""
    if not raw_data:
        return f"<div style='margin-bottom: 0.6rem;'><strong style='color: {COLOR_TEXT};'>{label}:</strong> <span style='color: {COLOR_MUTED};'>N/A</span></div>"

    parsed = []
    if isinstance(raw_data, list):
        parsed = raw_data
    elif isinstance(raw_data, str):
        try:
            val = json.loads(raw_data)
            if isinstance(val, list):
                parsed = val
            else:
                parsed = [str(val)]
        except Exception:
            parsed = [item.strip() for item in raw_data.split("\n") if item.strip()]

    if not parsed:
        return f"<div style='margin-bottom: 0.6rem;'><strong style='color: {COLOR_TEXT};'>{label}:</strong> <span style='color: {COLOR_MUTED};'>N/A</span></div>"

    if len(parsed) == 1:
        return f"<div style='margin-bottom: 0.6rem;'><strong style='color: {COLOR_TEXT};'>{label}:</strong> <span style='color: {COLOR_TEXT};'>{parsed[0]}</span></div>"

    bullets = "".join([f"<li style='margin-bottom: 0.2rem; color: {COLOR_TEXT};'>{item}</li>" for item in parsed])
    return f"""
        <div style="margin-bottom: 0.8rem;">
            <strong style="color: {COLOR_TEXT};">{label}:</strong>
            <ul style="margin: 0.3rem 0 0 1.2rem; padding: 0;">
                {bullets}
            </ul>
        </div>
    """

st.markdown(
    '<div class="main-title">🏎️ Burkin Automotive — Quotation Approvals</div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="sub-title">Review part choices, manage advance payments, export estimates, and take action for each pending vehicle.</div>',
    unsafe_allow_html=True,
)

jobs = get_quotation_created_jobs()

if not jobs:
    st.info("No job cards currently pending quotation approval.")
else:
    for idx, job in enumerate(jobs):
        job_id = job["job_id"]
        version = job["version"]
        estimate_id = job["estimate_id"]

        inspection_title = (
            "INITIAL INSPECTION"
            if version == 1
            else f"ADDITIONAL INSPECTION (VERSION {version - 1})"
        )

        st.markdown(f"""
            <div class="summary-card">
                <span class="badge-inspection">{inspection_title}</span>
                <div style="display: flex; flex-wrap: wrap; justify-content: space-between; row-gap: 0.8rem;">
                    <div style="min-width: 200px;">
                        <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Job Card</span>
                        <span class="badge-code">{job_id}</span>
                        <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-weight: 600;">👤 {job['customer_name']}</div>
                    </div>
                    <div style="min-width: 200px;">
                        <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Vehicle Info</span>
                        <span class="badge-code">{job['registration_number']}</span>
                        <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-weight: 600;">🚘 {job['vehicle_model']}</div>
                    </div>
                    <div style="min-width: 200px;">
                        <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Category & Stage</span>
                        <span class="badge-stage">{job['stage']}</span>
                        <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-size: 0.9rem;">🛠️ {job['service_category']}</div>
                    </div>
                    <div style="min-width: 180px;">
                        <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Quotation</span>
                        <span class="badge-code">{estimate_id}</span>
                        <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-size: 0.9rem;">Version <strong>{version}</strong></div>
                    </div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        with st.expander("📂 Expand Quotation Details & Approval Actions", expanded=False):
            st.markdown(f'<div class="section-title" style="margin-top: 0.5rem; color: {COLOR_TEXT};">🔍 Detailed Inspection & Diagnosis Findings</div>', unsafe_allow_html=True)
            finding = get_finding_for_job_version(job_id, version)

            dc1, dc2 = st.columns(2)
            with dc1:
                st.markdown('<div class="detail-card">', unsafe_allow_html=True)
                st.markdown(f"**Customer Complaint:**\n\n_{job['customer_complaint']}_")
                st.markdown("<br/>", unsafe_allow_html=True)
                
                if finding:
                    st.markdown(f"**Technician Assigned:** {finding.get('technician', 'N/A')}")
                    st.markdown(f"**Severity Level:** `{finding.get('severity', 'N/A')}`")
                    st.markdown(render_bullet_list(finding.get('finding'), "Primary Findings"), unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)

            with dc2:
                st.markdown('<div class="detail-card">', unsafe_allow_html=True)
                if finding:
                    st.markdown(render_bullet_list(finding.get('diagnosis_done'), "Diagnosis Performed"), unsafe_allow_html=True)
                    st.markdown(render_bullet_list(finding.get('root_cause'), "Root Cause Analysis"), unsafe_allow_html=True)
                    st.markdown(render_bullet_list(finding.get('recommendation'), "Recommendations"), unsafe_allow_html=True)
                else:
                    st.caption("No inspection notes recorded for this version.")
                st.markdown('</div>', unsafe_allow_html=True)

            if finding:
                imgs = get_finding_images(finding["finding_id"])
                if imgs:
                    st.markdown("##### 📷 Inspection Photos")
                    img_cols = st.columns(4)
                    for img_idx, img in enumerate(imgs):
                        col = img_cols[img_idx % 4]
                        if os.path.exists(img["image_url"]):
                            col.image(img["image_url"], use_container_width=True)

            st.markdown('<hr class="card-divider"/>', unsafe_allow_html=True)

            items = get_estimate_items(estimate_id)
            parts_items = [i for i in items if i.get("item_type") == "parts"]
            num_tiers = job["number_of_tiers"]

            st.markdown('<div class="subsection-panel">', unsafe_allow_html=True)
            st.markdown(f'<div class="section-title" style="color: {COLOR_TEXT};">🔩 Part Selection & Tier Configuration</div>', unsafe_allow_html=True)

            if not parts_items:
                st.info("No parts included in this quotation.")
            else:
                for part_idx, part in enumerate(parts_items):
                    item_id = part["estimate_items_id"]
                    current_sel = part.get("customer_selected", 0)

                    st.markdown('<div class="item-subcard">', unsafe_allow_html=True)
                    p_c1, p_c2 = st.columns([2.5, 3.5])

                    with p_c1:
                        st.markdown(f"**Part #{part_idx+1}: {part.get('description')}** (Qty: {part.get('quantity')})")
                        p_t1 = part.get("tier1_unit_price_range") or f"₹{part.get('tier1_unit_price', 0.0):,.2f}"
                        st.caption(f"• **{job['tier_1']}**: {p_t1}")

                        if num_tiers >= 2:
                            p_t2 = part.get("tier2_unit_price_range") or f"₹{part.get('tier2_unit_price', 0.0):,.2f}"
                            st.caption(f"• **{job['tier_2']}**: {p_t2}")

                        if num_tiers >= 3:
                            p_t3 = part.get("tier3_unit_price_range") or f"₹{part.get('tier3_unit_price', 0.0):,.2f}"
                            st.caption(f"• **{job['tier_3']}**: {p_t3}")

                    with p_c2:
                        options_map = {
                            "Not Selected": 0,
                            f"Tier 1 ({job['tier_1']})": 1,
                        }
                        if num_tiers >= 2:
                            options_map[f"Tier 2 ({job['tier_2']})"] = 2
                        if num_tiers >= 3:
                            options_map[f"Tier 3 ({job['tier_3']})"] = 3

                        active_index = 0
                        for opt_idx, val in enumerate(options_map.values()):
                            if val == current_sel:
                                active_index = opt_idx
                                break

                        selected_opt_label = st.radio(
                            f"Choose tier choice for Part #{part_idx+1}:",
                            list(options_map.keys()),
                            index=active_index,
                            key=f"part_tier_{job_id}_v{version}_{item_id}",
                        )

                        chosen_tier_val = options_map[selected_opt_label]
                        if chosen_tier_val != current_sel:
                            update_part_item_tier_selection(item_id, chosen_tier_val)
                            st.toast(f"Updated selection for {part.get('description')}!")
                            st.rerun()

                    st.markdown("</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

            if version == 1:
                st.markdown('<div class="subsection-panel">', unsafe_allow_html=True)
                st.markdown(f'<div class="section-title" style="color: {COLOR_TEXT};">💵 Advance Payment Record</div>', unsafe_allow_html=True)
                adv_col1, adv_col2 = st.columns([3, 2])
                with adv_col1:
                    current_advance = float(job.get("advance_received", 0.0))
                    new_advance = st.number_input(
                        "Advance Amount Received (₹)",
                        min_value=0.0,
                        value=current_advance,
                        step=500.0,
                        key=f"adv_input_{job_id}_v{version}",
                    )
                with adv_col2:
                    st.markdown("<br/>", unsafe_allow_html=True)
                    if st.button("💾 Save Advance Payment", key=f"adv_save_btn_{job_id}_v{version}"):
                        update_advance_received(job_id, new_advance)
                        st.success(f"Advance payment updated to ₹{new_advance:,.2f}!")
                        st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)

            st.markdown('<hr class="card-divider"/>', unsafe_allow_html=True)

            act_col1, act_col2 = st.columns(2)
            with act_col1:
                pdf_bytes = generate_estimate_pdf(job, items)
                st.download_button(
                    label="📄 Download Official Estimate PDF",
                    data=pdf_bytes,
                    file_name=f"BurkinAuto_Estimate_{job_id}_v{version}.pdf",
                    mime="application/pdf",
                    key=f"pdf_btn_{job_id}_v{version}",
                    use_container_width=True,
                )

            with act_col2:
                if st.button("💬 Send Estimate via WhatsApp", key=f"wa_btn_{job_id}_v{version}", use_container_width=True):
                    if send_whatsapp_quote_dummy(job["customer_phone"], job["customer_name"], estimate_id, job_id):
                        st.success(f"Estimate successfully dispatched to {job['customer_phone']}!")

            st.markdown("<br/>", unsafe_allow_html=True)

            @st.dialog("✅ Confirm Estimate Approval")
            def confirm_approval_dialog(j_id, est_id, ver):
                job_items = get_estimate_items(est_id)
                has_parts = any(item.get("item_type") == "parts" for item in job_items)

                expected_stage = "APPROVED" if has_parts else "WORKSHOP"
                expected_status = "PARTS ORDERING" if has_parts else "READY TO WORK"

                st.write(f"Are you sure you want to approve this estimate for **Job ID {j_id}**?")
                st.caption(f"• Target Stage: **{expected_stage}**")
                st.caption(f"• Target Status: **{expected_status}**")
                st.caption("• Estimate Status: **approved**")

                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Yes, Approve", type="primary", key=f"dlg_app_yes_{j_id}_v{ver}", use_container_width=True):
                        approve_estimate_and_job(j_id, est_id)
                        st.success(f"Estimate approved! Moved to stage '{expected_stage}' ({expected_status}).")
                        st.rerun()
                with c2:
                    if st.button("Cancel", key=f"dlg_app_can_{j_id}_v{ver}", use_container_width=True):
                        st.rerun()

            @st.dialog("❌ Confirm Estimate Disapproval")
            def confirm_disapproval_dialog(j_id, est_id, ver):
                st.write(f"Are you sure you want to mark this estimate as **Disapproved** for **Job ID {j_id}**?")
                st.caption("• Stage: DISAPPROVED | Status: OPEN")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Yes, Disapprove", type="primary", key=f"dlg_dis_yes_{j_id}_v{ver}", use_container_width=True):
                        disapprove_estimate_and_job(j_id, est_id)
                        st.warning("Job marked as disapproved.")
                        st.rerun()
                with c2:
                    if st.button("Cancel", key=f"dlg_dis_can_{j_id}_v{ver}", use_container_width=True):
                        st.rerun()

            @st.dialog("🗑️ Confirm Estimate Deletion")
            def confirm_delete_dialog(j_id, est_id, ver):
                st.error(f"Are you sure you want to delete Estimate `{est_id}` for **Job ID {j_id}**?")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Yes, Delete", type="primary", key=f"dlg_del_yes_{j_id}_v{ver}", use_container_width=True):
                        delete_estimate_and_job(j_id, est_id)
                        st.success("Estimate deleted.")
                        st.rerun()
                with c2:
                    if st.button("Cancel", key=f"dlg_del_can_{j_id}_v{ver}", use_container_width=True):
                        st.rerun()

            btn_col1, btn_col2, btn_col3, _ = st.columns([2, 2, 2, 4])

            with btn_col1:
                if st.button("✅ Approve Job", type="primary", key=f"app_btn_{job_id}_v{version}", use_container_width=True):
                    confirm_approval_dialog(job_id, estimate_id, version)

            with btn_col2:
                if st.button("❌ Disapprove Job", key=f"dis_btn_{job_id}_v{version}", use_container_width=True):
                    confirm_disapproval_dialog(job_id, estimate_id, version)

            with btn_col3:
                if st.button("🗑️ Delete Estimate", key=f"del_btn_{job_id}_v{version}", use_container_width=True):
                    confirm_delete_dialog(job_id, estimate_id, version)