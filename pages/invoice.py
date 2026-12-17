from datetime import datetime
import streamlit as st
from functions.functions_invoice import (
    format_part_source_label,
    format_vehicle_full,
    generate_invoice_pdf,
    get_available_discounts,
    get_delivered_parts_for_job,
    get_estimate_charges_for_job,
    get_invoice_payment_history,
    get_invoice_ready_jobs,
    get_job_invoices,
    record_invoice_payment,
    save_invoice_pdf_to_external_folder,
    save_invoice_record,
    send_invoice_to_customer_dummy,
)

st.set_page_config(page_title="Burkin Auto - Invoices", layout="wide")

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
        .part-row-card {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-radius: 8px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.7rem;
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

st.markdown('<div class="main-title">🧾 Burkin Automotive — Invoices</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Select a job ready for billing, review delivered parts and approved service charges, apply discounts and tax, and prepare a draft or final invoice.</div>',
    unsafe_allow_html=True,
)

jobs = get_invoice_ready_jobs()

if not jobs:
    st.info("No jobs are currently waiting for a new invoice.")
    st.stop()

job_options = {}
for j in jobs:
    veh_full = j.get("vehicle_full") or format_vehicle_full(j)
    reg_no = j.get("registration_number") or "No Reg"
    cust_name = (j.get("customer_name") or "").strip() or "Customer"
    label = f"{j['job_id']} — {veh_full} ({reg_no}) • {cust_name}"
    job_options[label] = j

selected_label = st.selectbox("Select Job for Invoicing:", list(job_options.keys()))
job = job_options[selected_label]
job_id = job["job_id"]
vehicle_full_display = job.get("vehicle_full") or format_vehicle_full(job)

existing_invoices = get_job_invoices(job_id)
existing_final = next((inv for inv in existing_invoices if str(inv.get("invoice_type")).lower() == "final"), None)
draft_count = sum(1 for inv in existing_invoices if str(inv.get("invoice_type")).lower() == "draft")

col_cust, col_veh, col_adv = st.columns(3)
with col_cust:
    st.markdown(
        f"""
        <div class="info-box">
            <div style="color:{COLOR_ACCENT}; font-weight:700; margin-bottom:0.4rem;">👤 CUSTOMER DETAILS</div>
            <div><b>Name:</b> {(job.get('customer_name') or '').strip() or 'N/A'}</div>
            <div><b>Phone:</b> {job.get('customer_phone') or 'N/A'}</div>
            <div><b>Email:</b> {job.get('customer_email') or 'N/A'}</div>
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
        </div>
        """,
        unsafe_allow_html=True,
    )

advance_received = float(job.get("advance_received") or 0.0)
with col_adv:
    inv_status_line = (
        f"Final: {existing_final['invoice_id']} (Editable • {existing_final.get('payment_status', 'UNPAID')})"
        if existing_final
        else f"{draft_count} Draft(s) Issued"
    )
    st.markdown(
        f"""
        <div class="info-box">
            <div style="color:{COLOR_ACCENT}; font-weight:700; margin-bottom:0.4rem;">💵 JOB & ADVANCE SUMMARY</div>
            <div><b>Job ID:</b> {job_id}</div>
            <div><b>Service Category:</b> {job.get('service_category') or 'N/A'}</div>
            <div><b>Advance Received:</b> ₹{advance_received:,.2f}</div>
            <div><b>Invoices:</b> {inv_status_line}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

if existing_invoices:
    with st.expander(f"📋 Saved Invoices for {job_id} ({len(existing_invoices)})", expanded=False):
        history_rows = [
            {
                "Invoice ID": inv["invoice_id"],
                "Type": str(inv["invoice_type"]).title(),
                "Version": f"v{inv.get('version', 1)}",
                "Payment Status": inv.get("payment_status", "UNPAID"),
                "Grand Total": f"₹{float(inv.get('grand_total') or 0.0):,.2f}",
                "Balance Due": f"₹{float(inv.get('balance_due') or 0.0):,.2f}",
                "Updated At": inv.get("updated_at") or inv.get("created_at", ""),
            }
            for inv in existing_invoices
        ]
        st.dataframe(history_rows, use_container_width=True, hide_index=True)

delivered_parts = get_delivered_parts_for_job(job_id)
est_charges = get_estimate_charges_for_job(job_id)

st.markdown("### 🔧 Delivered Parts")
line_items = []

if not delivered_parts:
    st.caption("No delivered parts recorded for this job.")
else:
    for idx, part in enumerate(delivered_parts):
        default_sell = float(part.get("selling_price") or 0.0)
        default_cost = float(part.get("cost_price") or 0.0)
        p_type = str(part.get("type") or "supplier")
        source_label = part.get("source_label") or format_part_source_label(p_type)
        inv_num = (part.get("invoice_number") or "").strip()

        st.markdown('<div class="part-row-card">', unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns([3.8, 1.8, 1.2, 1.2])
        with c1:
            meta_bits = [source_label]
            if inv_num:
                meta_bits.append(f"Ref #{inv_num}")
            include_part = st.checkbox(
                f"{part['name']}  •  {' | '.join(meta_bits)}",
                value=(p_type.lower() != "customer_brought"),
                key=f"inv_inc_{job_id}_{part['parts_history_id']}_{idx}",
            )
            st.caption(f"Internal Cost: ₹{default_cost:,.2f}")
        with c2:
            bill_price = st.number_input(
                "Invoice Amount (₹)",
                min_value=0.0,
                value=default_sell,
                step=50.0,
                key=f"inv_price_{job_id}_{part['parts_history_id']}_{idx}",
            )
        with c3:
            st.markdown(
                f'<div class="summary-tile"><div class="summary-tile-label">Cost</div>'
                f'<div class="summary-tile-value" style="font-size:0.98rem;">₹{default_cost:,.2f}</div></div>',
                unsafe_allow_html=True,
            )
        with c4:
            st.markdown(
                f'<div class="summary-tile"><div class="summary-tile-label">Quoted</div>'
                f'<div class="summary-tile-value" style="font-size:0.98rem;">₹{default_sell:,.2f}</div></div>',
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

        if include_part:
            line_items.append(
                {
                    "item_type": "part",
                    "description": part["name"],
                    "part_type": p_type,
                    "invoice_number": inv_num,
                    "cost_price": default_cost,
                    "selling_price": default_sell,
                    "line_total": float(bill_price),
                }
            )

st.markdown("### 🛠️ Approved Estimate Charges")
ec1, ec2 = st.columns(2)
with ec1:
    labour_total = st.number_input(
        "Labour Charges (₹)",
        min_value=0.0,
        value=float(est_charges["total_labour_cost"]),
        step=100.0,
        key=f"inv_labour_{job_id}",
    )
with ec2:
    consumables_total = st.number_input(
        "Consumables Charges (₹)",
        min_value=0.0,
        value=float(est_charges["total_consumables_cost"]),
        step=50.0,
        key=f"inv_cons_{job_id}",
    )

if labour_total > 0:
    line_items.append(
        {
            "item_type": "labour",
            "description": "Labour Charges",
            "part_type": "service",
            "invoice_number": "",
            "cost_price": 0.0,
            "selling_price": labour_total,
            "line_total": labour_total,
        }
    )

if consumables_total > 0:
    line_items.append(
        {
            "item_type": "consumables",
            "description": "Consumables Charges",
            "part_type": "service",
            "invoice_number": "",
            "cost_price": 0.0,
            "selling_price": consumables_total,
            "line_total": consumables_total,
        }
    )

st.markdown("### 💰 Invoice Options, Discounts & Tax")
opts_col1, opts_col2, opts_col3 = st.columns(3)

with opts_col1:
    invoice_mode_label = st.radio(
        "Invoice Type:",
        options=["Draft Invoice", "Final Invoice"],
        horizontal=True,
        key=f"inv_mode_{job_id}",
    )
    invoice_type = "final" if invoice_mode_label == "Final Invoice" else "draft"

    discounts = get_available_discounts()
    promo_names = ["None (Custom)"] + [d["promo_name"] for d in discounts]
    selected_promo = st.selectbox(
        "Discount Promotion:",
        options=promo_names,
        key=f"inv_promo_{job_id}",
    )

with opts_col2:
    matched_discount = next((d for d in discounts if d["promo_name"] == selected_promo), None)
    default_disc_type = matched_discount["discount_type"] if matched_discount else "amount"
    default_disc_val = float(matched_discount["discount_value"]) if matched_discount else 0.0

    discount_type_label = st.selectbox(
        "Discount Format:",
        options=["Fixed Amount (₹)", "Percentage (%)"],
        index=0 if default_disc_type == "amount" else 1,
        key=f"inv_disc_type_{job_id}_{selected_promo}",
    )
    discount_type = "percentage" if "Percentage" in discount_type_label else "amount"

    discount_value = st.number_input(
        "Discount Value (₹ or %):",
        min_value=0.0,
        value=default_disc_val,
        step=50.0 if discount_type == "amount" else 1.0,
        key=f"inv_disc_val_{job_id}_{selected_promo}",
    )

with opts_col3:
    tax_rate = st.number_input(
        "Tax Rate (%):",
        min_value=0.0,
        max_value=100.0,
        value=18.0,
        step=0.5,
        key=f"inv_tax_{job_id}",
    )
    notes = st.text_input(
        "Invoice Notes (Optional):",
        placeholder="Warranty details, payment mode, or remarks",
        key=f"inv_notes_{job_id}",
    )

subtotal = sum(float(i["line_total"]) for i in line_items)
if discount_type == "percentage":
    discount_amount = round(subtotal * (float(discount_value) / 100.0), 2)
else:
    discount_amount = round(min(subtotal, float(discount_value)), 2)

taxable_amount = max(0.0, subtotal - discount_amount)
has_tax = float(tax_rate) > 0.0
tax_amount = round(taxable_amount * (float(tax_rate) / 100.0), 2) if has_tax else 0.0
grand_total = round(taxable_amount + tax_amount, 2)
balance_due = round(grand_total - advance_received, 2)

st.markdown("<br/>", unsafe_allow_html=True)

summary_cards = [
    ("Subtotal", f"₹{subtotal:,.2f}", False),
    ("Discount", f"-₹{discount_amount:,.2f}", False),
]
if has_tax:
    summary_cards.append((f"Tax ({tax_rate:.1f}%)", f"+₹{tax_amount:,.2f}", False))
summary_cards.extend(
    [
        ("Grand Total", f"₹{grand_total:,.2f}", True),
        ("Balance Due", f"₹{balance_due:,.2f}", True),
    ]
)

summary_cols = st.columns(len(summary_cards))
for col, (title, val_str, highlight) in zip(summary_cols, summary_cards):
    with col:
        extra_cls = " summary-tile-highlight" if highlight else ""
        st.markdown(
            f'<div class="summary-tile{extra_cls}">'
            f'<div class="summary-tile-label">{title}</div>'
            f'<div class="summary-tile-value">{val_str}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

st.markdown("---")

if invoice_type == "final" and existing_final:
    st.info(
        f"Final Invoice **{existing_final['invoice_id']}** already exists for **{job_id}**. "
        "Clicking **OK — Generate Invoice** will overwrite and update that final invoice."
    )

state_key = f"active_invoice_{job_id}"
if st.button("✅ OK — Generate Invoice", type="primary", key=f"btn_ok_inv_{job_id}"):
    promo_val = None if selected_promo == "None (Custom)" else selected_promo
    saved, result_info = save_invoice_record(
        job=job,
        invoice_type=invoice_type,
        line_items=line_items,
        promo_name=promo_val,
        discount_type=discount_type,
        discount_value=discount_value,
        discount_amount=discount_amount,
        tax_rate=tax_rate if has_tax else 0.0,
        tax_amount=tax_amount,
        subtotal=subtotal,
        grand_total=grand_total,
        advance_received=advance_received,
        balance_due=balance_due,
        notes=notes,
        payment_status="UNPAID",
    )
    if saved and isinstance(result_info, dict):
        payload = {
            "invoice_id": result_info["invoice_id"],
            "invoice_type": invoice_type,
            "version": result_info["version"],
            "payment_status": result_info["payment_status"],
            "job_id": job_id,
            "customer_name": job.get("customer_name"),
            "customer_phone": job.get("customer_phone"),
            "customer_email": job.get("customer_email"),
            "customer_address": job.get("customer_address"),
            "vehicle_full": vehicle_full_display,
            "registration_number": job.get("registration_number"),
            "vin": job.get("vin"),
            "items": line_items,
            "promo_name": promo_val,
            "discount_amount": discount_amount,
            "tax_rate": tax_rate if has_tax else 0.0,
            "tax_amount": tax_amount,
            "subtotal": subtotal,
            "grand_total": grand_total,
            "advance_received": advance_received,
            "balance_due": balance_due,
            "notes": notes,
        }
        st.session_state[state_key] = payload
        action_word = "overwritten & updated" if result_info.get("overwritten") else "saved to database"
        st.success(
            f"{invoice_mode_label} **{result_info['invoice_id']}** (v{result_info['version']} • "
            f"{result_info['payment_status']}) {action_word}."
        )
    else:
        st.error(str(result_info))

active_payload = st.session_state.get(state_key)
if active_payload:
    st.markdown("### 📄 Invoice Preview")
    pdf_bytes = generate_invoice_pdf(active_payload)
    ver_num = int(active_payload.get("version") or 1)
    file_prefix = "DraftInvoice" if active_payload["invoice_type"] == "draft" else "Invoice"
    download_filename = f"{file_prefix}_{active_payload['invoice_id']}_{job_id}_v{ver_num}.pdf"

    if hasattr(st, "pdf"):
        st.pdf(pdf_bytes, height=580)
    else:
        st.info("Inline PDF viewer (`streamlit-pdf`) is not installed. Use **Download Invoice PDF** below to open the PDF.")

    act1, act2 = st.columns(2)
    with act1:
        downloaded = st.download_button(
            label="📥 Download Invoice PDF",
            data=pdf_bytes,
            file_name=download_filename,
            mime="application/pdf",
            key=f"dl_inv_pdf_{job_id}_{active_payload['invoice_id']}_v{ver_num}",
            use_container_width=True,
        )
        if downloaded:
            saved_path = save_invoice_pdf_to_external_folder(active_payload, pdf_bytes)
            st.success(f"Saved to folder: `{saved_path}`")

    with act2:
        if st.button("📤 Send to Customer", key=f"send_cust_dummy_{job_id}", use_container_width=True):
            dummy_res = send_invoice_to_customer_dummy(
                phone=active_payload.get("customer_phone") or "",
                email=active_payload.get("customer_email") or "",
                customer_name=active_payload.get("customer_name") or "",
                invoice_id=active_payload["invoice_id"],
                job_id=job_id,
                invoice_type=active_payload["invoice_type"],
                grand_total=active_payload["grand_total"],
            )
            st.info(
                f"[Dummy] Sent {dummy_res['invoice_type']} invoice **{dummy_res['invoice_id']}** "
                f"to **{dummy_res['customer_name']}** (Phone: {dummy_res['phone']}, "
                f"Email: {dummy_res['email']}) — Total: ₹{dummy_res['grand_total']:,.2f}."
            )

    # ==========================================================================
    # 💳 PAYMENT RECORDING SECTION (BELOW DOWNLOAD & SEND TO CUSTOMER)
    # ==========================================================================
    st.markdown("---")
    st.markdown("### 💳 Payment & Settlement")

    target_inv_id = active_payload["invoice_id"]
    current_balance = float(active_payload.get("balance_due") or 0.0)

    customer_paid = st.checkbox(
        "Has the customer paid?",
        value=False,
        key=f"cust_paid_chk_{job_id}_{target_inv_id}",
    )

    if customer_paid:
        pay_mode = st.selectbox(
            "Payment Method:",
            options=["QR Code", "Card Payment", "Cash", "Split / Part Payment"],
            key=f"pay_method_{job_id}_{target_inv_id}",
        )
        payment_ref = st.text_input(
            "Payment Reference:",
            placeholder="UPI/QR txn ID, card auth code, or receipt ref",
            key=f"pay_ref_{job_id}_{target_inv_id}",
        )

        entries_to_save: list[dict] = []
        if pay_mode == "Split / Part Payment":
            st.caption("Enter amounts for each payment leg used (leave unused legs at ₹0.00):")
            sp1, sp2, sp3 = st.columns(3)
            with sp1:
                amt_qr = st.number_input("QR Code (₹)", min_value=0.0, value=0.0, step=100.0, key=f"sp_qr_{job_id}_{target_inv_id}")
            with sp2:
                amt_card = st.number_input("Card Payment (₹)", min_value=0.0, value=0.0, step=100.0, key=f"sp_card_{job_id}_{target_inv_id}")
            with sp3:
                amt_cash = st.number_input("Cash (₹)", min_value=0.0, value=0.0, step=100.0, key=f"sp_cash_{job_id}_{target_inv_id}")

            if amt_qr > 0:
                entries_to_save.append({"method": "QR Code", "amount": float(amt_qr)})
            if amt_card > 0:
                entries_to_save.append({"method": "Card Payment", "amount": float(amt_card)})
            if amt_cash > 0:
                entries_to_save.append({"method": "Cash", "amount": float(amt_cash)})
        else:
            default_pay_amt = max(0.0, current_balance)
            single_amt = st.number_input(
                "Payment Amount (₹):",
                min_value=0.0,
                value=default_pay_amt,
                step=100.0,
                key=f"single_pay_amt_{job_id}_{target_inv_id}_{pay_mode}",
            )
            if single_amt > 0:
                entries_to_save.append({"method": pay_mode, "amount": float(single_amt)})

        if st.button("💾 Record Payment", type="primary", key=f"btn_rec_pay_{job_id}_{target_inv_id}"):
            ok_pay, pay_result = record_invoice_payment(
                job_id=job_id,
                invoice_id=target_inv_id,
                payment_entries=entries_to_save,
                payment_date=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                reference=payment_ref,
            )
            if ok_pay and isinstance(pay_result, dict):
                active_payload["payment_status"] = pay_result["payment_status"]
                active_payload["balance_due"] = pay_result["balance"]
                st.session_state[state_key] = active_payload

                if pay_result["moved_to_delivery"]:
                    st.success(
                        f"Invoice **{target_inv_id}** is now **PAID** (Balance: ₹0.00). "
                        f"Job **{job_id}** updated to stage **DELIVERY**, status **READY FOR DELIVERY**, "
                        f"and **final_invoice_number = {target_inv_id}**."
                    )
                else:
                    st.warning(
                        f"Recorded **PARTIAL** payment of **₹{sum(e['amount'] for e in entries_to_save):,.2f}** "
                        f"for **{target_inv_id}**. Remaining balance: **₹{pay_result['balance']:,.2f}**."
                    )
                st.rerun()
            else:
                st.error(str(pay_result))

    pay_history = get_invoice_payment_history(target_inv_id)
    if pay_history:
        st.markdown("**Payment Tracking History**")
        st.dataframe(
            [
                {
                    "Date": p["date"],
                    "Invoice ID": p["invoice_id"],
                    "Method": p["method"],
                    "Reference": p.get("reference") or "-",
                    "Paid (₹)": f"₹{float(p.get('payment_amount') or 0.0):,.2f}",
                    "Balance (₹)": f"₹{float(p.get('balance') or 0.0):,.2f}",
                    "Status": p["status"],
                }
                for p in pay_history
            ],
            use_container_width=True,
            hide_index=True,
        )