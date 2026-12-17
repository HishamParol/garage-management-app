from datetime import datetime
import streamlit as st
from functions.functions_delivery import (
    confirm_job_delivery,
    generate_paid_invoice_pdf,
    generate_thank_you_handover_pdf,
    get_delivery_eligible_jobs,
    get_job_invoice_and_items,
    get_latest_payment_summary_for_job,
    save_delivery_pdf_to_external_folder,
    send_delivery_whatsapp_dummy,
)
from functions.functions_invoice import format_vehicle_full

st.set_page_config(page_title="Burkin Auto - Vehicle Delivery", layout="wide")

# ==============================================================================
# 🎨 GLOBAL CONFIGURATION & BRANDING VARIABLES
# ==============================================================================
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
            margin-bottom: 1.25rem;
        }}
        .info-box {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-left: 5px solid {COLOR_ACCENT};
            border-radius: 8px;
            padding: 1rem 1.25rem;
            margin-bottom: 1rem;
        }}
        .summary-tile {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-radius: 8px;
            padding: 0.8rem 0.95rem;
        }}
        .summary-tile-label {{
            font-size: 0.78rem;
            color: {COLOR_MUTED};
            font-weight: 600;
            text-transform: uppercase;
            margin-bottom: 0.2rem;
        }}
        .summary-tile-value {{
            font-size: 1.15rem;
            font-weight: 700;
            color: {COLOR_TEXT};
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }}
        .summary-tile-highlight {{
            border-left: 4px solid {COLOR_ACCENT};
        }}
        label, .stWidgetLabel, [data-testid="stWidgetLabel"] p, .stMarkdown p {{
            color: {COLOR_TEXT} !important;
            font-weight: 600 !important;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="main-title">🚗 Burkin Automotive — Vehicle Delivery</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Review jobs ready for delivery or at the invoice stage, verify payment settlement, record handover notes, and generate handover & PAID invoice PDFs.</div>',
    unsafe_allow_html=True,
)

jobs = get_delivery_eligible_jobs()
if not jobs:
    st.info("No jobs found with stage = DELIVERY  or stage = INVOICE.")
    st.stop()

job_options = {}
for j in jobs:
    veh_full = j.get("vehicle_full") or format_vehicle_full(j)
    reg_no = j.get("registration_number") or "No Reg"
    cust_name = (j.get("customer_name") or "").strip() or "Customer"
    stage_lbl = j.get("stage") or ""
    status_lbl = j.get("status") or ""
    label = f"{j['job_id']} — {veh_full} ({reg_no}) • {cust_name} [{stage_lbl} / {status_lbl}]"
    job_options[label] = j

selected_label = st.selectbox("Select Job for Delivery:", list(job_options.keys()))
job = job_options[selected_label]
job_id = job["job_id"]
vehicle_full_display = job.get("vehicle_full") or format_vehicle_full(job)

inv_record = get_job_invoice_and_items(job_id)
latest_pt = get_latest_payment_summary_for_job(job_id)

if latest_pt is not None:
    pay_status = str(latest_pt.get("status") or "UNPAID").strip().upper()
    balance_due = float(latest_pt.get("balance") or 0.0)
    inv_id = str(latest_pt.get("invoice_id") or "").strip() or (
        inv_record["invoice_id"] if inv_record else (job.get("final_invoice_number") or "N/A")
    )
else:
    pay_status = str((inv_record.get("payment_status") if inv_record else None) or "UNPAID").strip().upper()
    balance_due = float(inv_record.get("balance_due") if inv_record else 0.0)
    inv_id = inv_record["invoice_id"] if inv_record else (job.get("final_invoice_number") or "N/A")

is_paid = (pay_status == "PAID") and (balance_due <= 0.01)
grand_total = float(inv_record.get("grand_total") if inv_record else 0.0)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(
        f'<div class="summary-tile"><div class="summary-tile-label">Job / Stage</div>'
        f'<div class="summary-tile-value" style="font-size:1rem;">{job_id} ({job.get("stage")})</div></div>',
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f'<div class="summary-tile"><div class="summary-tile-label">Invoice Amount</div>'
        f'<div class="summary-tile-value">₹{grand_total:,.2f}</div></div>',
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        f'<div class="summary-tile summary-tile-highlight"><div class="summary-tile-label">Payment Status</div>'
        f'<div class="summary-tile-value">{pay_status}</div></div>',
        unsafe_allow_html=True,
    )
with c4:
    st.markdown(
        f'<div class="summary-tile"><div class="summary-tile-label">Lowest Balance Due</div>'
        f'<div class="summary-tile-value">₹{balance_due:,.2f}</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("<br/>", unsafe_allow_html=True)

col_cust, col_veh = st.columns(2)
with col_cust:
    st.markdown(
        f"""
        <div class="info-box">
            <div style="color:{COLOR_ACCENT}; font-weight:700; margin-bottom:0.4rem;">👤 CUSTOMER & JOB SUMMARY</div>
            <div><b>Customer:</b> {(job.get('customer_name') or '').strip() or 'N/A'}</div>
            <div><b>Phone:</b> {job.get('customer_phone') or 'N/A'}</div>
            <div><b>Complaint:</b> {job.get('customer_complaint') or 'N/A'}</div>
            <div><b>Invoice ID:</b> {inv_id}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_veh:
    st.markdown(
        f"""
        <div class="info-box">
            <div style="color:{COLOR_ACCENT}; font-weight:700; margin-bottom:0.4rem;">🚘 VEHICLE DETAILS</div>
            <div><b>Vehicle:</b> {vehicle_full_display}</div>
            <div><b>Reg No:</b> {job.get('registration_number') or 'N/A'}</div>
            <div><b>VIN:</b> {job.get('vin') or 'N/A'}</div>
            <div><b>Current Status:</b> {job.get('status') or 'N/A'}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("---")

if not is_paid:
    st.error(
        f"⚠️ Invoice for **{job_id}** is currently **{pay_status}** (Lowest Balance Due: **₹{balance_due:,.2f}**). "
        "Please complete full payment on the Invoices page before confirming delivery."
    )

st.markdown("### 📝 Handover Details & Confirm Delivery")
handover_notes = st.text_area(
    "Handover Notes (Required for Delivery):",
    value=job.get("handover_notes") or "",
    placeholder="e.g., Keys, service book, and spare wheel handed over; test drive completed; no warning lights.",
    key=f"deliv_notes_{job_id}",
)
extra_details = st.text_input(
    "Additional Handover Details (Optional for Thank You PDF):",
    placeholder="e.g., Next service due at 15,000 km, wash & vacuum completed, tyre pressure set to 33 PSI",
    key=f"deliv_extra_{job_id}",
)

delivery_state_key = f"confirmed_delivery_{job_id}"

if st.button(
    "✅ Confirm Delivery",
    type="primary",
    disabled=not is_paid,
    key=f"btn_confirm_delivery_{job_id}",
):
    saved_ok, saved_msg = confirm_job_delivery(
        job_id=job_id,
        handover_notes=handover_notes,
        delivery_date=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    if not saved_ok:
        st.error(saved_msg)
    else:
        combined_inv_payload = {
            **(inv_record or {}),
            "invoice_id": inv_id,
            "job_id": job_id,
            "payment_status": "PAID",
            "balance_due": 0.0,
            "customer_name": job.get("customer_name"),
            "customer_phone": job.get("customer_phone"),
            "customer_email": job.get("customer_email"),
            "customer_address": job.get("customer_address"),
            "vehicle_full": vehicle_full_display,
            "registration_number": job.get("registration_number"),
            "vin": job.get("vin"),
        }
        handover_payload = {
            **combined_inv_payload,
            "delivery_date": saved_msg,
            "handover_notes": handover_notes,
            "extra_details": extra_details,
            "odometer": job.get("odometer"),
        }
        st.session_state[delivery_state_key] = {
            "handover": handover_payload,
            "paid_invoice": combined_inv_payload,
        }
        st.success(
            f"Delivery confirmed for **{job_id}** on **{saved_msg}**. "
            "Job card updated to **DELIVERY / DELIVERED**."
        )

delivery_bundle = st.session_state.get(delivery_state_key)
if delivery_bundle:
    h_payload = delivery_bundle["handover"]
    p_payload = delivery_bundle["paid_invoice"]

    handover_pdf_bytes = generate_thank_you_handover_pdf(h_payload)
    paid_inv_pdf_bytes = generate_paid_invoice_pdf(p_payload)

    ver_num = int(p_payload.get("version") or 1)
    safe_inv = p_payload.get("invoice_id") or job_id
    handover_filename = f"ThankYou_Handover_{job_id}.pdf"
    paid_inv_filename = f"Paid_Invoice_{safe_inv}_{job_id}_v{ver_num}.pdf"

    st.markdown("---")
    st.markdown("### 📄 Generated Documents Preview")

    prev1, prev2 = st.columns(2)
    with prev1:
        st.markdown("**1. Thank You & Handover Note PDF**")
        if hasattr(st, "pdf"):
            st.pdf(handover_pdf_bytes, height=520)
        else:
            st.info("Inline PDF viewer (`streamlit-pdf`) not installed. Use Download below.")

        dl_h = st.download_button(
            label="📥 Download Thank You PDF",
            data=handover_pdf_bytes,
            file_name=handover_filename,
            mime="application/pdf",
            key=f"dl_handover_{job_id}",
            use_container_width=True,
        )
        if dl_h:
            saved_h = save_delivery_pdf_to_external_folder("handover", handover_filename, handover_pdf_bytes)
            st.success(f"Saved to folder: `{saved_h}`")

    with prev2:
        st.markdown("**2. PAID Invoice PDF**")
        if hasattr(st, "pdf"):
            st.pdf(paid_inv_pdf_bytes, height=520)
        else:
            st.info("Inline PDF viewer (`streamlit-pdf`) not installed. Use Download below.")

        dl_p = st.download_button(
            label="📥 Download PAID Invoice PDF",
            data=paid_inv_pdf_bytes,
            file_name=paid_inv_filename,
            mime="application/pdf",
            key=f"dl_paid_inv_{job_id}",
            use_container_width=True,
        )
        if dl_p:
            saved_p = save_delivery_pdf_to_external_folder("paid_invoice", paid_inv_filename, paid_inv_pdf_bytes)
            st.success(f"Saved to folder: `{saved_p}`")

    st.markdown("<br/>", unsafe_allow_html=True)
    if st.button("💬 Send via WhatsApp", key=f"wa_delivery_dummy_{job_id}", use_container_width=True):
        wa_res = send_delivery_whatsapp_dummy(
            phone=h_payload.get("customer_whatsapp") or h_payload.get("customer_phone") or "",
            customer_name=h_payload.get("customer_name") or "",
            job_id=job_id,
            invoice_id=safe_inv,
            grand_total=h_payload.get("grand_total") or 0.0,
            handover_notes=h_payload.get("handover_notes") or "",
        )
        st.info(
            f"[Dummy WhatsApp] Sent handover & PAID invoice (**{wa_res['invoice_id']}**) "
            f"notification to **{wa_res['customer_name']}** ({wa_res['to']}) for job **{wa_res['job_id']}**."
        )