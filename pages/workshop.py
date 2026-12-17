import streamlit as st
from functions.functions_workshop import (
    assign_job_to_technicians,
    execute_job_action,
    execute_testing_action,
    get_active_employees,
    get_additional_work_jobs,
    get_current_tracker_version,
    get_delivered_parts,
    get_job_findings,
    get_ready_to_work_jobs,
    get_testing_jobs,
    get_work_in_progress_jobs,
    save_job_parts_usage,
)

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

CUSTOM_CSS = f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap');
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    /* Global Creme Theme Settings */
    html, body, [data-testid="stAppViewContainer"], .stApp {{
        background-color: {COLOR_BG} !important;
        color: {COLOR_TEXT} !important;
        font-family: 'Inter', sans-serif;
    }}

    [data-testid="stHeader"] {{
        background-color: {COLOR_BG} !important;
        color: {COLOR_TEXT} !important;
    }}

    /* High-Contrast Inputs & Labels */
    label, .stWidgetLabel, [data-testid="stWidgetLabel"] p, .stMarkdown p {{
        color: {COLOR_TEXT} !important;
        font-weight: 600 !important;
    }}
    input, textarea, select, [data-baseweb="input"] input, [data-baseweb="textarea"] textarea {{
        background-color: {COLOR_CARD_BG} !important;
        color: {COLOR_TEXT} !important;
        border: 1px solid {COLOR_BORDER} !important;
        border-radius: 6px !important;
    }}

    /* Summary Card Box Styling */
    .summary-card {{
        background-color: {COLOR_CARD_BG};
        border: 1px solid {COLOR_BORDER};
        border-left: 6px solid {COLOR_ACCENT};
        border-radius: 10px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 0.6rem;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
    }}

    /* Main Page Titles & Subtitles */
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

    /* Internal Panels & Detail Cards */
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
    .finding-card {{ 
        background-color: {COLOR_CARD_ALT}; 
        border: 1px solid {COLOR_BORDER}; 
        border-left: 4px solid {COLOR_ACCENT}; 
        padding: 0.8rem 1rem; 
        border-radius: 6px; 
        margin-bottom: 0.6rem; 
        font-size: 0.9rem; 
        color: {COLOR_TEXT} !important;
    }}
    
    /* Chips & Badges */
    .part-chip {{ 
        display: inline-block; 
        background-color: {COLOR_CARD_ALT}; 
        color: {COLOR_ACCENT}; 
        padding: 4px 10px; 
        border-radius: 12px; 
        font-size: 0.8rem; 
        font-weight: 600; 
        margin-right: 6px; 
        margin-bottom: 6px; 
        border: 1px solid {COLOR_BORDER}; 
    }}
    .severity-badge {{ 
        font-size: 0.75rem; 
        padding: 2px 6px; 
        border-radius: 4px; 
        font-weight: bold; 
        color: white; 
    }}
    .sev-CRITICAL {{ background-color: #E53E3E; }}
    .sev-HIGH {{ background-color: #DD6B20; }}
    .sev-MEDIUM {{ background-color: #D69E2E; }}
    .sev-LOW {{ background-color: #38A169; }}

    /* Streamlit Expander Override */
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

    /* Button Styling */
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

    /* Modal Form Containers */
    [data-testid="stForm"] {{
        border: 1px solid {COLOR_BORDER} !important;
        background-color: {COLOR_CARD_BG} !important;
        border-radius: 8px !important;
        padding: 1.2rem !important;
    }}
</style>
"""


def render_workshop_page():
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="main-title">🛠️ Workshop Dispatch Board</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="sub-title">Manage approved jobs, dispatch technicians, track parts usage, and control work progress.</div>',
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "📋 Ready for Assignment",
            "⚙️ Work In Progress",
            "⚠️ Additional Work",
            "🧪 Testing & Quality Control",
        ]
    )

    employees_df = get_active_employees()
    employee_options = (
        [
            f"{row['first_name']} {row['last_name']} ({row['role']})"
            for _, row in employees_df.iterrows()
        ]
        if not employees_df.empty
        else []
    )

    # =========================================================================
    # TAB 1: READY FOR ASSIGNMENT
    # =========================================================================
    with tab1:
        ready_jobs_df = get_ready_to_work_jobs()
        if ready_jobs_df.empty:
            st.info("🎉 No jobs currently pending workshop assignment.")
        else:
            for _, job in ready_jobs_df.iterrows():
                job_id = job["job_id"]
                version = get_current_tracker_version(job_id)
                job_heading = (
                    "Standard Job" if version == 1 else "Additional Job"
                )

                # Summary Card View
                st.markdown(
                    f"""
                    <div class="summary-card">
                        <span class="badge-inspection">{job_heading}</span>
                        <div style="display: flex; flex-wrap: wrap; justify-content: space-between; row-gap: 0.8rem;">
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Job Card</span>
                                <span class="badge-code">{job_id}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-weight: 600;">Priority: {job['priority']}</div>
                            </div>
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Vehicle Info</span>
                                <span class="badge-code">{job['registration_number']}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-weight: 600;">🏎️ {job['make']} {job['model']} ({job['year']})</div>
                            </div>
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Category & Version</span>
                                <span class="badge-stage">Version {version}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-size: 0.9rem;">🛠️ {job['service_category']}</div>
                            </div>
                        </div>
                    </div>
                """,
                    unsafe_allow_html=True,
                )

                # Expandable Details & Actions
                with st.expander("📂 Expand Job Details & Assignment Actions"):
                    st.markdown(f"**Customer Complaint:** _{job['customer_complaint']}_")
                    st.divider()

                    findings_df = get_job_findings(job_id, version)
                    st.markdown("##### 🔍 Technical Findings")
                    finding_options = {}
                    if not findings_df.empty:
                        for _, f in findings_df.iterrows():
                            sev = f["severity"] if f["severity"] else "MEDIUM"
                            finding_options[f["finding"]] = f["finding_id"]
                            st.markdown(
                                f"""
                                <div class="finding-card">
                                    <span class="severity-badge sev-{sev}">{sev}</span>
                                    <b style="margin-left: 0.4rem; color: {COLOR_TEXT};">{f['finding']}</b>
                                    <div style="margin-top: 4px; color: {COLOR_MUTED}; font-size: 0.85rem;">
                                        {f'<b>Root Cause:</b> {f["root_cause"]} | ' if f.get("root_cause") else ''}
                                        {f'<b>Recommendation:</b> {f["recommendation"]} | ' if f.get("recommendation") else ''}
                                        <b>Tech:</b> {f['technician']}
                                    </div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                    else:
                        st.caption("No findings recorded for this version.")

                    st.markdown("##### 📦 Parts Delivered")
                    parts_df = get_delivered_parts(job_id, version)
                    if not parts_df.empty:
                        parts_html = "".join(
                            [
                                f'<span class="part-chip">🛠️ {p["name"]} ({p.get("brand","")})</span>'
                                for _, p in parts_df.iterrows()
                            ]
                        )
                        st.markdown(
                            f'<div style="margin-bottom: 12px;">{parts_html}</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.caption("No delivered parts recorded for this version.")

                    st.divider()

                    if st.button("🚀 Pick Work / Assign Job", key=f"btn_pick_{job_id}", type="primary"):
                        st.session_state[f"show_assign_modal_{job_id}"] = True

                    if st.session_state.get(f"show_assign_modal_{job_id}", False):
                        with st.form(key=f"form_assign_{job_id}"):
                            st.markdown(f"### Assign Job: {job_id}")
                            selected_techs = st.multiselect(
                                "Select Technician(s)*", options=employee_options
                            )
                            selected_finding_name = st.selectbox(
                                "Link Specific Finding (Optional)",
                                options=["None"] + list(finding_options.keys()),
                            )
                            category = st.selectbox(
                                "Task Category*",
                                options=[
                                    "Repair",
                                    "Maintenance",
                                    "Inspection",
                                    "Diagnosis",
                                    "Replacement",
                                ],
                            )
                            notes = st.text_area("Task Notes / Instructions")

                            col_sub, col_can = st.columns(2)
                            with col_sub:
                                if st.form_submit_button(
                                    "Confirm Assignment", type="primary"
                                ):
                                    if not selected_techs:
                                        st.error(
                                            "Please select at least one technician."
                                        )
                                    else:
                                        f_id = (
                                            finding_options.get(
                                                selected_finding_name
                                            )
                                            if selected_finding_name != "None"
                                            else None
                                        )
                                        if assign_job_to_technicians(
                                            job_id,
                                            selected_techs,
                                            category,
                                            notes,
                                            f_id,
                                        ):
                                            st.success("Job assigned successfully!")
                                            st.session_state[
                                                f"show_assign_modal_{job_id}"
                                            ] = False
                                            st.rerun()
                            with col_can:
                                if st.form_submit_button("Cancel"):
                                    st.session_state[
                                        f"show_assign_modal_{job_id}"
                                    ] = False
                                    st.rerun()

    # =========================================================================
    # TAB 2: WORK IN PROGRESS
    # =========================================================================
    with tab2:
        wip_jobs_df = get_work_in_progress_jobs()
        if wip_jobs_df.empty:
            st.info("ℹ️ No active jobs currently in progress.")
        else:
            for _, job in wip_jobs_df.iterrows():
                job_id = job["job_id"]
                version = get_current_tracker_version(job_id)
                job_heading = (
                    "Standard Job" if version == 1 else "Additional Job"
                )

                st.markdown(
                    f"""
                    <div class="summary-card">
                        <span class="badge-inspection">{job_heading}</span>
                        <div style="display: flex; flex-wrap: wrap; justify-content: space-between; row-gap: 0.8rem;">
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Job Card</span>
                                <span class="badge-code">{job_id}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-weight: 600;">Status: {job['status']}</div>
                            </div>
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Vehicle Info</span>
                                <span class="badge-code">{job['registration_number']}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-weight: 600;">🏎️ {job['make']} {job['model']} ({job['year']})</div>
                            </div>
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Stage & Technicians</span>
                                <span class="badge-stage">{job['stage']}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-size: 0.9rem;">👨‍🔧 {job['technicians'] or 'Unassigned'}</div>
                            </div>
                        </div>
                    </div>
                """,
                    unsafe_allow_html=True,
                )

                with st.expander("📂 Expand Parts Checklist & Progress Actions"):
                    st.markdown("##### 📦 Delivered Parts Usage Checklist")
                    parts_df = get_delivered_parts(job_id, version)
                    parts_usage_data = []

                    if not parts_df.empty:
                        for idx, part in parts_df.iterrows():
                            unique_chk_key = f"chk_part_{job_id}_v{version}_{part['parts_history_id']}_{idx}"
                            is_used = st.checkbox(
                                f"**{part['name']}** ({part['brand'] or 'Generic'}) — *v{version}*",
                                value=True,
                                key=unique_chk_key,
                            )
                            parts_usage_data.append(
                                {
                                    "parts_history_id": part["parts_history_id"],
                                    "estimate_item_id": part.get(
                                        "estimate_items_id"
                                    ),
                                    "used": is_used,
                                    "quantity": 1.0,
                                }
                            )
                    else:
                        st.caption(
                            f"No delivered parts linked to Version {version} of this job."
                        )

                    st.divider()

                    if st.button(
                        "✔ Confirm Parts & Select Action",
                        key=f"btn_parts_ok_{job_id}_v{version}",
                        type="primary"
                    ):
                        save_job_parts_usage(job_id, parts_usage_data)
                        st.session_state[f"show_action_options_{job_id}"] = True

                    if st.session_state.get(f"show_action_options_{job_id}", False):
                        st.info(
                            "Parts usage saved! Choose the next action for this job:"
                        )

                        c1, c2, c3, c4 = st.columns(4)
                        with c1:
                            if st.button(
                                "⚠️ Additional Work", key=f"btn_act_add_{job_id}"
                            ):
                                execute_job_action(
                                    job_id, action="ADDITIONAL_WORK"
                                )
                                st.session_state[
                                    f"show_action_options_{job_id}"
                                ] = False
                                st.rerun()

                        with c2:
                            if st.button(
                                "⏸️ Put on Hold", key=f"btn_act_hold_{job_id}"
                            ):
                                execute_job_action(job_id, action="HOLD")
                                st.session_state[
                                    f"show_action_options_{job_id}"
                                ] = False
                                st.rerun()

                        with c3:
                            if st.button(
                                "🔄 Next Work", key=f"btn_act_next_{job_id}"
                            ):
                                st.session_state[f"show_next_work_form_{job_id}"] = (
                                    True
                                )

                        with c4:
                            if st.button(
                                "✅ Work Completed",
                                type="primary",
                                key=f"btn_act_comp_{job_id}",
                            ):
                                execute_job_action(job_id, action="COMPLETED")
                                st.session_state[
                                    f"show_action_options_{job_id}"
                                ] = False
                                st.rerun()

                        if st.session_state.get(
                            f"show_next_work_form_{job_id}", False
                        ):
                            with st.form(key=f"form_next_work_{job_id}"):
                                st.markdown("### Setup Next Work Task")
                                next_techs = st.multiselect(
                                    "Select Technician(s)*", options=employee_options
                                )
                                next_cat = st.selectbox(
                                    "Task Category*",
                                    options=[
                                        "Repair",
                                        "Maintenance",
                                        "Inspection",
                                        "Diagnosis",
                                        "Replacement",
                                    ],
                                )
                                next_notes = st.text_area(
                                    "Task Notes / Instructions"
                                )

                                col_nw_sub, col_nw_can = st.columns(2)
                                with col_nw_sub:
                                    if st.form_submit_button(
                                        "Start Next Task", type="primary"
                                    ):
                                        if not next_techs:
                                            st.error(
                                                "Please select at least one technician."
                                            )
                                        else:
                                            execute_job_action(
                                                job_id,
                                                action="NEXT_WORK",
                                                next_techs=next_techs,
                                                next_category=next_cat,
                                                next_notes=next_notes,
                                            )
                                            st.session_state[
                                                f"show_next_work_form_{job_id}"
                                            ] = False
                                            st.session_state[
                                                f"show_action_options_{job_id}"
                                            ] = False
                                            st.rerun()
                                with col_nw_can:
                                    if st.form_submit_button("Cancel"):
                                        st.session_state[
                                            f"show_next_work_form_{job_id}"
                                        ] = False
                                        st.rerun()

    # =========================================================================
    # TAB 3: ADDITIONAL WORK
    # =========================================================================
    with tab3:
        add_jobs_df = get_additional_work_jobs()
        if add_jobs_df.empty:
            st.info("ℹ️ No jobs currently flagged under 'ADDITIONAL WORK'.")
        else:
            for _, job in add_jobs_df.iterrows():
                job_id = job["job_id"]
                version = get_current_tracker_version(job_id)

                st.markdown(
                    f"""
                    <div class="summary-card">
                        <span class="badge-inspection">Additional Job</span>
                        <div style="display: flex; flex-wrap: wrap; justify-content: space-between; row-gap: 0.8rem;">
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Job Card</span>
                                <span class="badge-code">{job_id}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-weight: 600;">Status: {job['status']}</div>
                            </div>
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Vehicle Info</span>
                                <span class="badge-code">{job['registration_number']}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-weight: 600;">🏎️ {job['make']} {job['model']} ({job['year']})</div>
                            </div>
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Version & Techs</span>
                                <span class="badge-stage">Version {version}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-size: 0.9rem;">👨‍🔧 {job['technicians'] or 'Unassigned'}</div>
                            </div>
                        </div>
                    </div>
                """,
                    unsafe_allow_html=True,
                )

                with st.expander("📂 Expand Technical Findings & Details"):
                    st.markdown(f"**Complaint:** _{job['customer_complaint']}_")
                    st.divider()

                    st.markdown("##### 🔍 Findings for this Version")
                    findings_df = get_job_findings(job_id, version)
                    if not findings_df.empty:
                        for _, f in findings_df.iterrows():
                            sev = f["severity"] if f["severity"] else "MEDIUM"
                            st.markdown(
                                f"""
                                <div class="finding-card">
                                    <span class="severity-badge sev-{sev}">{sev}</span>
                                    <b style="margin-left: 0.4rem; color: {COLOR_TEXT};">{f['finding']}</b>
                                    <div style="margin-top: 4px; color: {COLOR_MUTED}; font-size: 0.85rem;">
                                        {f'<b>Root Cause:</b> {f["root_cause"]} | ' if f.get("root_cause") else ''}
                                        {f'<b>Recommendation:</b> {f["recommendation"]}' if f.get("recommendation") else ''}
                                    </div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                    else:
                        st.caption("No findings recorded for this version yet.")

    # =========================================================================
    # TAB 4: TESTING & QUALITY CONTROL
    # =========================================================================
    with tab4:
        testing_jobs_df = get_testing_jobs()
        if testing_jobs_df.empty:
            st.info("ℹ️ No jobs currently ready for testing/road check.")
        else:
            for _, job in testing_jobs_df.iterrows():
                job_id = job["job_id"]
                version = get_current_tracker_version(job_id)

                st.markdown(
                    f"""
                    <div class="summary-card">
                        <span class="badge-inspection">Testing & Road Check</span>
                        <div style="display: flex; flex-wrap: wrap; justify-content: space-between; row-gap: 0.8rem;">
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Job Card</span>
                                <span class="badge-code">{job_id}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-weight: 600;">Category: {job['service_category']}</div>
                            </div>
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Vehicle Info</span>
                                <span class="badge-code">{job['registration_number']}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-weight: 600;">🏎️ {job['make']} {job['model']} ({job['year']})</div>
                            </div>
                            <div style="min-width: 200px;">
                                <span style="color: {COLOR_MUTED}; font-size: 0.85rem; display: block;">Stage & Techs</span>
                                <span class="badge-stage">{job['stage']}</span>
                                <div style="margin-top: 0.4rem; color: {COLOR_TEXT}; font-size: 0.9rem;">👨‍🔧 {job['technicians'] or 'Unassigned'}</div>
                            </div>
                        </div>
                    </div>
                """,
                    unsafe_allow_html=True,
                )

                with st.expander("📂 Expand Quality Control Findings & Actions"):
                    st.markdown(f"**Complaint:** _{job['customer_complaint']}_")
                    st.divider()

                    findings_df = get_job_findings(job_id, version)
                    if not findings_df.empty:
                        st.markdown("##### 🔍 Findings Summary")
                        for _, f in findings_df.iterrows():
                            sev = f["severity"] if f["severity"] else "MEDIUM"
                            st.markdown(
                                f"""
                                <div class="finding-card">
                                    <span class="severity-badge sev-{sev}">{sev}</span>
                                    <b style="margin-left: 0.4rem; color: {COLOR_TEXT};">{f['finding']}</b>
                                    <div style="margin-top: 4px; color: {COLOR_MUTED}; font-size: 0.85rem;">
                                        {f'<b>Recommendation:</b> {f["recommendation"]}' if f.get("recommendation") else ''}
                                    </div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

                    st.divider()

                    if st.button("🔍 Pick & Inspect Job", key=f"btn_pick_test_{job_id}", type="primary"):
                        st.session_state[f"show_testing_actions_{job_id}"] = True

                    if st.session_state.get(f"show_testing_actions_{job_id}", False):
                        st.info("Select the Quality Control outcome for this vehicle:")

                        t_col1, t_col2, t_col3 = st.columns(3)
                        with t_col1:
                            if st.button(
                                "✅ Test Success Ready for Delivery",
                                type="primary",
                                key=f"btn_test_succ_{job_id}",
                                use_container_width=True,
                            ):
                                execute_testing_action(job_id, action="SUCCESS")
                                st.session_state[
                                    f"show_testing_actions_{job_id}"
                                ] = False
                                st.success(
                                    "Job approved! Stage moved to INVOICE (NEW)."
                                )
                                st.rerun()

                        with t_col2:
                            if st.button(
                                "🔄 Rework",
                                key=f"btn_test_rew_{job_id}",
                                use_container_width=True,
                            ):
                                st.session_state[f"show_rework_form_{job_id}"] = True

                        with t_col3:
                            if st.button(
                                "⏸️ On Hold",
                                key=f"btn_test_hold_{job_id}",
                                use_container_width=True,
                            ):
                                execute_testing_action(job_id, action="HOLD")
                                st.session_state[
                                    f"show_testing_actions_{job_id}"
                                ] = False
                                st.warning("Job moved back to WORKSHOP (ON HOLD).")
                                st.rerun()

                        # Rework Sub-Form Modal
                        if st.session_state.get(f"show_rework_form_{job_id}", False):
                            with st.form(key=f"form_rework_{job_id}"):
                                st.markdown("### Setup Rework Task")
                                rework_techs = st.multiselect(
                                    "Select Technician(s) for Rework*",
                                    options=employee_options,
                                )
                                rework_cat = st.selectbox(
                                    "Task Category*",
                                    options=[
                                        "Rework",
                                        "Repair",
                                        "Maintenance",
                                        "Inspection",
                                        "Adjustment",
                                    ],
                                )
                                rework_notes = st.text_area(
                                    "Rework Instructions / Inspection Failure Notes*"
                                )

                                col_rw_sub, col_rw_can = st.columns(2)
                                with col_rw_sub:
                                    if st.form_submit_button(
                                        "Confirm Rework", type="primary"
                                    ):
                                        if not rework_techs:
                                            st.error(
                                                "Please select at least one technician."
                                            )
                                        elif not rework_notes:
                                            st.error(
                                                "Please provide rework notes or instructions."
                                            )
                                        else:
                                            execute_testing_action(
                                                job_id,
                                                action="REWORK",
                                                rework_techs=rework_techs,
                                                rework_category=rework_cat,
                                                rework_notes=rework_notes,
                                            )
                                            st.session_state[
                                                f"show_rework_form_{job_id}"
                                            ] = False
                                            st.session_state[
                                                f"show_testing_actions_{job_id}"
                                            ] = False
                                            st.rerun()
                                with col_rw_can:
                                    if st.form_submit_button("Cancel"):
                                        st.session_state[
                                            f"show_rework_form_{job_id}"
                                        ] = False
                                        st.rerun()


if __name__ == "__main__":
    st.set_page_config(page_title="Workshop Management", layout="wide")
    render_workshop_page()