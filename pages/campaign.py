from datetime import datetime, timedelta
import streamlit as st

from functions.functions_campaign import (
    _clean_float,
    _clean_text,
    assign_campaign_to_job,
    create_campaign,
    get_campaign_parts,
    get_campaigns,
    get_eligible_jobs_for_campaign,
    get_technicians_list,
    set_campaign_deleted,
    update_campaign,
)

st.set_page_config(page_title="Burkin Auto - Service Campaigns", layout="wide")

FONT_FAMILY = "Montserrat"
COLOR_BG = "#F9F9F6"
COLOR_TEXT = "#1A1A1A"
COLOR_MUTED = "#666666"
COLOR_ACCENT = "#F05A28"
COLOR_CARD_BG = "#FFFFFF"
COLOR_BORDER = "#DCDCD6"

st.markdown(
    f"""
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
        .main-title {{
            font-family: '{FONT_FAMILY}', sans-serif;
            font-size: 1.8rem !important;
            font-weight: 700;
            color: {COLOR_ACCENT} !important;
            margin-bottom: 0.2rem;
        }}
        .sub-title {{
            font-size: 0.95rem;
            color: {COLOR_MUTED} !important;
            margin-bottom: 1.15rem;
        }}
        .info-box {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-left: 5px solid {COLOR_ACCENT};
            border-radius: 8px;
            padding: 1rem 1.2rem;
            margin-bottom: 1rem;
        }}
        label, .stWidgetLabel, [data-testid="stWidgetLabel"] p {{
            color: {COLOR_TEXT} !important;
            font-weight: 600 !important;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


def _parse_date_safe(date_str: str | None, fallback):
    clean = _clean_text(date_str)
    if not clean:
        return fallback
    try:
        return datetime.strptime(clean[:10], "%Y-%m-%d").date()
    except ValueError:
        return fallback


@st.dialog("✅ Confirm Campaign Assignment")
def confirm_assign_campaign_dialog(job: dict, campaign: dict, technician: str, parts_total: float, msg_key: str):
    labour = _clean_float(campaign.get("labour_cost"), 0.0, 0.0)
    cons = _clean_float(campaign.get("consumables_cost"), 0.0, 0.0)
    clean_parts_total = _clean_float(parts_total, 0.0, 0.0)
    est_total = round(labour + cons + clean_parts_total, 2)
    has_parts = clean_parts_total > 0

    st.write(f"Assign campaign **{campaign.get('campaign_name')}** to **Job {job.get('job_id')}**?")
    st.caption(f"• Vehicle / Customer: {job.get('vehicle_name')} ({job.get('registration_number')}) — {job.get('customer_name')}")
    st.caption(f"• Assigned By: **{technician or 'Not specified'}**")
    st.caption(f"• Labour: ₹{labour:,.2f} | Consumables: ₹{cons:,.2f} | Parts (Tier 1): ₹{clean_parts_total:,.2f}")
    st.caption(f"• Estimated Total: **₹{est_total:,.2f}**")
    st.caption(f"• Post-Approval Route: **{'Parts Ordering' if has_parts else 'Workshop'}**")

    c1, c2 = st.columns(2)
    with c1:
        if st.button("Yes, Assign Campaign", type="primary", key="dlg_confirm_assign_yes", use_container_width=True):
            ok_assign, assign_msg = assign_campaign_to_job(
                job_id=job.get("job_id"),
                campaign=campaign,
                technician=technician,
            )
            st.session_state[msg_key] = ("success" if ok_assign else "warning", assign_msg)
            st.rerun()
    with c2:
        if st.button("Cancel", key="dlg_confirm_assign_cancel", use_container_width=True):
            st.rerun()


st.markdown('<div class="main-title">📣 Burkin Automotive — Service Campaigns</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Build or edit predefined service campaigns and assign active campaigns to open/additional work jobs for customer approval.</div>',
    unsafe_allow_html=True,
)

tab_assign, tab_build = st.tabs(["🚗 Assign Campaign to Job", "🛠️ Build & Edit Campaigns"])

# ==============================================================================
# TAB 1: ASSIGN CAMPAIGN TO JOB (WITH CONFIRMATION POPUP)
# ==============================================================================
with tab_assign:
    jobs = get_eligible_jobs_for_campaign()
    active_campaigns = get_campaigns(include_deleted=False)
    tech_list = get_technicians_list()

    if not jobs:
        st.info("No jobs found with status in ('OPEN', 'ADDITIONAL WORK').")
    elif not active_campaigns:
        st.warning("No active campaigns available. Switch to **Build & Edit Campaigns** to create one first.")
    else:
        job_map = {}
        for j in jobs:
            lbl = (
                f"{j['job_id']} — {j.get('vehicle_name') or 'Vehicle'} "
                f"({j.get('registration_number') or 'No Reg'}) • "
                f"{j.get('customer_name') or 'Customer'} [{j.get('status')}]"
            )
            job_map[lbl] = j

        camp_map = {}
        for c in active_campaigns:
            disc_val = _clean_float(c.get("discount_value"), 0.0, 0.0)
            disc_txt = f"{disc_val:.1f}%" if c.get("discount_type") == "percentage" else f"₹{disc_val:,.2f}"
            c_lbl = (
                f"{c['campaign_name']} ({c['campaign_id']}) • "
                f"Labour: ₹{_clean_float(c.get('labour_cost'), 0.0, 0.0):,.2f} | "
                f"Consumables: ₹{_clean_float(c.get('consumables_cost'), 0.0, 0.0):,.2f} | "
                f"Discount: {disc_txt}"
            )
            camp_map[c_lbl] = c

        col_j, col_c, col_t = st.columns([1.4, 1.4, 1.0])
        with col_j:
            sel_job_lbl = st.selectbox("Select Job (OPEN / ADDITIONAL WORK):", list(job_map.keys()), key="cmp_sel_job")
        with col_c:
            sel_cmp_lbl = st.selectbox("Select Predefined Campaign:", list(camp_map.keys()), key="cmp_sel_camp")
        with col_t:
            if tech_list:
                tech_choice = st.selectbox("Assigned By (Technician):", tech_list + ["Other (Type Name)"], key="cmp_tech_sel")
                if tech_choice == "Other (Type Name)":
                    technician_name = st.text_input("Enter Technician Name:", key="cmp_tech_custom")
                else:
                    technician_name = tech_choice
            else:
                technician_name = st.text_input("Assigned By (Technician):", placeholder="e.g., Rahul / Senior Tech", key="cmp_tech_input")

        selected_job = job_map[sel_job_lbl]
        selected_camp = dict(camp_map[sel_cmp_lbl])
        selected_camp["_job_status"] = selected_job.get("status")
        camp_parts = get_campaign_parts(selected_camp["campaign_id"])
        parts_total = round(sum(p["quantity"] * p["unit_price"] for p in camp_parts), 2)

        st.markdown(
            f"""
            <div class="info-box">
                <div style="color:{COLOR_ACCENT}; font-weight:700; margin-bottom:0.35rem;">📋 CAMPAIGN PREVIEW</div>
                <div><b>Campaign:</b> {selected_camp['campaign_name']} &nbsp;|&nbsp; <b>Valid:</b> {selected_camp.get('valid_from') or 'N/A'} to {selected_camp.get('valid_until') or 'N/A'}</div>
                <div><b>Services Included:</b> {selected_camp.get('services_included') or 'N/A'}</div>
                <div><b>Labour Cost:</b> ₹{_clean_float(selected_camp.get('labour_cost'), 0.0, 0.0):,.2f} &nbsp;|&nbsp;
                     <b>Consumables Cost:</b> ₹{_clean_float(selected_camp.get('consumables_cost'), 0.0, 0.0):,.2f} &nbsp;|&nbsp;
                     <b>Parts Tier 1 Total:</b> {'₹' + format(parts_total, ',.2f') if camp_parts else '₹0.00'}</div>
                <div><b>Post-Approval Route:</b> {'Parts Ordering' if camp_parts else 'Workshop'}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        msg_key = f"cmp_assign_msg_{selected_job['job_id']}_{selected_camp['campaign_id']}"
        if st.button("✅ Assign Campaign to Job", type="primary", key="btn_assign_campaign"):
            confirm_assign_campaign_dialog(
                job=selected_job,
                campaign=selected_camp,
                technician=technician_name,
                parts_total=parts_total,
                msg_key=msg_key,
            )

        if msg_key in st.session_state:
            kind, msg_text = st.session_state[msg_key]
            if kind == "success":
                st.success(msg_text)
            else:
                st.warning(msg_text)

# ==============================================================================
# TAB 2: BUILD NEW CAMPAIGN & EDIT EXISTING CAMPAIGNS
# ==============================================================================
with tab_build:
    mode = st.radio(
        "Campaign Action:",
        ["Create New Campaign", "Edit Existing Campaign"],
        horizontal=True,
        key="cmp_build_edit_mode",
    )

    today = datetime.now().date()
    all_camps_for_edit = get_campaigns(include_deleted=True)

    if mode == "Create New Campaign":
        st.markdown("### Create Predefined Service Campaign")

        b1, b2, b3 = st.columns(3)
        with b1:
            cmp_name = st.text_input("Campaign Name*:", placeholder="e.g., Monsoon AC & Brake Care", key="new_cmp_name")
            valid_from = st.date_input("Valid From:", value=today, key="new_cmp_from")
        with b2:
            labour_cost = st.number_input("Campaign Labour Cost (₹):", min_value=0.0, value=0.0, step=100.0, key="new_cmp_labour")
            valid_until = st.date_input("Valid Until:", value=today + timedelta(days=30), key="new_cmp_until")
        with b3:
            consumables_cost = st.number_input("Consumables Cost (₹):", min_value=0.0, value=0.0, step=50.0, key="new_cmp_cons")
            is_deleted = st.checkbox("Mark as Deleted (`is_deleted = 1`)", value=False, key="new_cmp_deleted")

        d1, d2 = st.columns(2)
        with d1:
            disc_type_label = st.selectbox("Discount Type:", options=["Fixed Amount (₹)", "Percentage (%)"], key="new_cmp_disc_type")
            disc_type = "percentage" if "Percentage" in disc_type_label else "amount"
        with d2:
            disc_value = st.number_input(
                "Discount Value:",
                min_value=0.0,
                max_value=100.0 if disc_type == "percentage" else 10000000.0,
                value=0.0,
                step=50.0 if disc_type == "amount" else 1.0,
                key="new_cmp_disc_val",
            )

        services_included = st.text_area(
            "Services Included:",
            placeholder="List all inspection, servicing, or maintenance tasks included in this campaign...",
            key="new_cmp_services",
        )
        terms = st.text_area(
            "Campaign Terms & Conditions:",
            placeholder="Eligibility, exclusions, validity conditions, etc.",
            key="new_cmp_terms",
        )

        st.markdown("#### Campaign Parts (Optional)")
        num_parts = st.number_input("Number of Parts in Campaign:", min_value=0, max_value=20, value=0, step=1, key="new_cmp_num_parts")
        parts_payload = []
        for i in range(int(num_parts)):
            p_col1, p_col2, p_col3, p_col4 = st.columns([2.5, 1.0, 1.3, 1.7])
            with p_col1:
                p_name = st.text_input(f"Part #{i + 1} Name:", placeholder="e.g., Cabin Air Filter", key=f"cmp_p_name_{i}")
            with p_col2:
                p_qty = st.number_input("Qty:", min_value=0.1, value=1.0, step=1.0, key=f"cmp_p_qty_{i}")
            with p_col3:
                p_price = st.number_input("Unit Price (₹):", min_value=0.0, value=0.0, step=50.0, key=f"cmp_p_price_{i}")
            with p_col4:
                p_notes = st.text_input("Notes:", placeholder="Optional", key=f"cmp_p_notes_{i}")

            if _clean_text(p_name):
                parts_payload.append(
                    {
                        "part_name": _clean_text(p_name),
                        "quantity": _clean_float(p_qty, 1.0, 0.1),
                        "unit_price": _clean_float(p_price, 0.0, 0.0),
                        "notes": _clean_text(p_notes),
                    }
                )

        if st.button("💾 Save New Campaign", type="primary", key="btn_save_new_campaign"):
            ok_save, save_msg = create_campaign(
                campaign_name=cmp_name,
                services_included=services_included,
                terms=terms,
                valid_from=valid_from.strftime("%Y-%m-%d") if valid_from else None,
                valid_until=valid_until.strftime("%Y-%m-%d") if valid_until else None,
                labour_cost=labour_cost,
                consumables_cost=consumables_cost,
                discount_type=disc_type,
                discount_value=disc_value,
                parts=parts_payload,
                is_deleted=1 if is_deleted else 0,
            )
            if ok_save:
                st.success(f"Campaign created successfully with ID: **{save_msg}**.")
                st.rerun()
            else:
                st.error(save_msg)

    else:
        st.markdown("### Edit Existing Campaign")
        if not all_camps_for_edit:
            st.info("No campaigns available to edit yet.")
        else:
            edit_map = {
                f"{c['campaign_name']} ({c['campaign_id']}) {'[DELETED]' if c.get('is_deleted') else ''}": c
                for c in all_camps_for_edit
            }
            sel_edit_lbl = st.selectbox("Select Campaign to Edit:", list(edit_map.keys()), key="edit_cmp_selector")
            target_c = edit_map[sel_edit_lbl]
            cid = target_c["campaign_id"]
            existing_c_parts = get_campaign_parts(cid)

            e1, e2, e3 = st.columns(3)
            with e1:
                ed_name = st.text_input("Campaign Name*:", value=target_c.get("campaign_name") or "", key=f"ed_cmp_name_{cid}")
                ed_from = st.date_input(
                    "Valid From:",
                    value=_parse_date_safe(target_c.get("valid_from"), today),
                    key=f"ed_cmp_from_{cid}",
                )
            with e2:
                ed_labour = st.number_input(
                    "Campaign Labour Cost (₹):",
                    min_value=0.0,
                    value=_clean_float(target_c.get("labour_cost"), 0.0, 0.0),
                    step=100.0,
                    key=f"ed_cmp_labour_{cid}",
                )
                ed_until = st.date_input(
                    "Valid Until:",
                    value=_parse_date_safe(target_c.get("valid_until"), today + timedelta(days=30)),
                    key=f"ed_cmp_until_{cid}",
                )
            with e3:
                ed_cons = st.number_input(
                    "Consumables Cost (₹):",
                    min_value=0.0,
                    value=_clean_float(target_c.get("consumables_cost"), 0.0, 0.0),
                    step=50.0,
                    key=f"ed_cmp_cons_{cid}",
                )
                ed_deleted = st.checkbox(
                    "Mark as Deleted (`is_deleted = 1`)",
                    value=int(target_c.get("is_deleted") or 0) == 1,
                    key=f"ed_cmp_deleted_{cid}",
                )

            ed_d1, ed_d2 = st.columns(2)
            with ed_d1:
                cur_disc_type = target_c.get("discount_type") or "amount"
                ed_disc_type_label = st.selectbox(
                    "Discount Type:",
                    options=["Fixed Amount (₹)", "Percentage (%)"],
                    index=1 if cur_disc_type == "percentage" else 0,
                    key=f"ed_cmp_disc_type_{cid}",
                )
                ed_disc_type = "percentage" if "Percentage" in ed_disc_type_label else "amount"
            with ed_d2:
                ed_disc_val = st.number_input(
                    "Discount Value:",
                    min_value=0.0,
                    max_value=100.0 if ed_disc_type == "percentage" else 10000000.0,
                    value=_clean_float(target_c.get("discount_value"), 0.0, 0.0),
                    step=50.0 if ed_disc_type == "amount" else 1.0,
                    key=f"ed_cmp_disc_val_{cid}",
                )

            ed_services = st.text_area(
                "Services Included:",
                value=target_c.get("services_included") or "",
                key=f"ed_cmp_services_{cid}",
            )
            ed_terms = st.text_area(
                "Campaign Terms & Conditions:",
                value=target_c.get("terms") or "",
                key=f"ed_cmp_terms_{cid}",
            )

            st.markdown("#### Edit Campaign Parts")
            ed_num_parts = st.number_input(
                "Number of Parts in Campaign:",
                min_value=0,
                max_value=20,
                value=len(existing_c_parts),
                step=1,
                key=f"ed_cmp_num_parts_{cid}",
            )
            ed_parts_payload = []
            for i in range(int(ed_num_parts)):
                base_p = existing_c_parts[i] if i < len(existing_c_parts) else {}
                ep1, ep2, ep3, ep4 = st.columns([2.5, 1.0, 1.3, 1.7])
                with ep1:
                    p_name = st.text_input(
                        f"Part #{i + 1} Name:",
                        value=base_p.get("part_name") or "",
                        key=f"ed_cmp_p_name_{cid}_{i}",
                    )
                with ep2:
                    p_qty = st.number_input(
                        "Qty:",
                        min_value=0.1,
                        value=_clean_float(base_p.get("quantity"), 1.0, 0.1),
                        step=1.0,
                        key=f"ed_cmp_p_qty_{cid}_{i}",
                    )
                with ep3:
                    p_price = st.number_input(
                        "Unit Price (₹):",
                        min_value=0.0,
                        value=_clean_float(base_p.get("unit_price"), 0.0, 0.0),
                        step=50.0,
                        key=f"ed_cmp_p_price_{cid}_{i}",
                    )
                with ep4:
                    p_notes = st.text_input(
                        "Notes:",
                        value=base_p.get("notes") or "",
                        key=f"ed_cmp_p_notes_{cid}_{i}",
                    )

                if _clean_text(p_name):
                    ed_parts_payload.append(
                        {
                            "part_name": _clean_text(p_name),
                            "quantity": _clean_float(p_qty, 1.0, 0.1),
                            "unit_price": _clean_float(p_price, 0.0, 0.0),
                            "notes": _clean_text(p_notes),
                        }
                    )

            if st.button("💾 Save Campaign Changes", type="primary", key=f"btn_update_campaign_{cid}"):
                ok_upd, upd_msg = update_campaign(
                    campaign_id=cid,
                    campaign_name=ed_name,
                    services_included=ed_services,
                    terms=ed_terms,
                    valid_from=ed_from.strftime("%Y-%m-%d") if ed_from else None,
                    valid_until=ed_until.strftime("%Y-%m-%d") if ed_until else None,
                    labour_cost=ed_labour,
                    consumables_cost=ed_cons,
                    discount_type=ed_disc_type,
                    discount_value=ed_disc_val,
                    parts=ed_parts_payload,
                    is_deleted=1 if ed_deleted else 0,
                )
                if ok_upd:
                    st.success(upd_msg)
                    st.rerun()
                else:
                    st.error(upd_msg)

    st.markdown("---")
    st.markdown("### Saved Campaigns")
    show_all = st.checkbox("Show deleted campaigns", value=False, key="cmp_show_deleted")
    all_camps = get_campaigns(include_deleted=show_all)
    if not all_camps:
        st.caption("No campaigns saved yet.")
    else:
        st.dataframe(
            [
                {
                    "Campaign ID": c["campaign_id"],
                    "Name": c["campaign_name"],
                    "Labour (₹)": f"₹{_clean_float(c.get('labour_cost'), 0.0, 0.0):,.2f}",
                    "Consumables (₹)": f"₹{_clean_float(c.get('consumables_cost'), 0.0, 0.0):,.2f}",
                    "Discount": (
                        f"{_clean_float(c.get('discount_value'), 0.0, 0.0):.1f}%"
                        if c.get("discount_type") == "percentage"
                        else f"₹{_clean_float(c.get('discount_value'), 0.0, 0.0):,.2f}"
                    ),
                    "Valid From": c.get("valid_from") or "-",
                    "Valid Until": c.get("valid_until") or "-",
                    "Deleted": "Yes" if int(c.get("is_deleted") or 0) == 1 else "No",
                }
                for c in all_camps
            ],
            use_container_width=True,
            hide_index=True,
        )

        toggle_options = {f"{c['campaign_name']} ({c['campaign_id']})": c for c in all_camps}
        sel_toggle_lbl = st.selectbox("Select Campaign to Toggle Deleted Flag:", list(toggle_options.keys()), key="cmp_toggle_sel")
        target_cmp = toggle_options[sel_toggle_lbl]
        currently_deleted = int(target_cmp.get("is_deleted") or 0) == 1
        btn_lbl = "♻️ Restore Campaign (is_deleted = 0)" if currently_deleted else "🗑️ Mark Campaign as Deleted (is_deleted = 1)"
        if st.button(btn_lbl, key="btn_toggle_cmp_deleted"):
            ok_t, msg_t = set_campaign_deleted(target_cmp["campaign_id"], 0 if currently_deleted else 1)
            if ok_t:
                st.success(msg_t)
                st.rerun()
            else:
                st.error(msg_t)