from datetime import datetime, timedelta
import pandas as pd
import streamlit as st

from functions.functions_finance import (
    add_garage_expense,
    get_cash_flow_series,
    get_incoming_final_invoices_summary,
    get_parts_and_profitability_breakdown,
    get_payment_tracking_reconciliation,
)

st.set_page_config(page_title="Burkin Auto - Finance & Profitability", layout="wide")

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
COLOR_GREEN = "#1B7A3E"
COLOR_AMBER = "#B25E09"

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
            font-size: 1.85rem !important;
            font-weight: 700;
            color: {COLOR_ACCENT} !important;
            margin-bottom: 0.2rem;
        }}
        .sub-title {{
            font-size: 0.95rem;
            color: {COLOR_MUTED} !important;
            margin-bottom: 1.1rem;
        }}
        .section-banner {{
            font-family: '{FONT_FAMILY}', sans-serif;
            font-size: 1.15rem;
            font-weight: 700;
            color: {COLOR_TEXT};
            border-left: 5px solid {COLOR_ACCENT};
            padding-left: 0.65rem;
            margin: 1.1rem 0 0.75rem 0;
        }}
        .kpi-card {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-radius: 8px;
            padding: 0.85rem 1rem;
            height: 100%;
        }}
        .kpi-card-accent {{
            border-left: 4px solid {COLOR_ACCENT};
        }}
        .kpi-card-green {{
            border-left: 4px solid {COLOR_GREEN};
        }}
        .kpi-card-amber {{
            border-left: 4px solid {COLOR_AMBER};
        }}
        .kpi-label {{
            font-size: 0.75rem;
            color: {COLOR_MUTED};
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            margin-bottom: 0.25rem;
        }}
        .kpi-value {{
            font-size: 1.25rem;
            font-weight: 700;
            color: {COLOR_TEXT};
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }}
        .kpi-sub {{
            font-size: 0.76rem;
            color: {COLOR_MUTED};
            margin-top: 0.2rem;
        }}
        label, .stWidgetLabel, [data-testid="stWidgetLabel"] p {{
            color: {COLOR_TEXT} !important;
            font-weight: 600 !important;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


def _render_kpi(col, label: str, value_str: str, sub_str: str = "", variant: str = ""):
    cls = f"kpi-card {variant}".strip()
    sub_html = f'<div class="kpi-sub">{sub_str}</div>' if sub_str else ""
    with col:
        st.markdown(
            f'<div class="{cls}">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value_str}</div>'
            f"{sub_html}"
            f"</div>",
            unsafe_allow_html=True,
        )


st.markdown('<div class="main-title">📊 Burkin Automotive - Finance & Profitability</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Complete financial overview: Final Invoice revenue, actual payment collections, daily/monthly cash flow, supplier payables, and parts & labour profitability.</div>',
    unsafe_allow_html=True,
)

# ==============================================================================
# 📅 DATE & PERIOD FILTER BAR
# ==============================================================================
f1, f2, f3, f4 = st.columns([1.4, 1.2, 1.2, 1.2])
with f1:
    preset = st.selectbox(
        "Quick Date Range:",
        options=["This Month", "Last 30 Days", "Last 90 Days", "Year to Date", "Custom Range"],
        index=1,
    )

today = datetime.now().date()
if preset == "This Month":
    default_start = today.replace(day=1)
    default_end = today
elif preset == "Last 30 Days":
    default_start = today - timedelta(days=30)
    default_end = today
elif preset == "Last 90 Days":
    default_start = today - timedelta(days=90)
    default_end = today
elif preset == "Year to Date":
    default_start = today.replace(month=1, day=1)
    default_end = today
else:
    default_start = today - timedelta(days=30)
    default_end = today

with f2:
    start_date_val = st.date_input("From Date:", value=default_start)
with f3:
    end_date_val = st.date_input("To Date:", value=default_end)
with f4:
    cf_granularity = st.selectbox("Cash Flow Grouping:", options=["Day", "Week", "Month"], index=0)

start_str = start_date_val.strftime("%Y-%m-%d")
end_str = end_date_val.strftime("%Y-%m-%d")

# Load aggregated data
inc_data = get_incoming_final_invoices_summary(start_str, end_str)
pt_data = get_payment_tracking_reconciliation(start_str, end_str)
cf_df = get_cash_flow_series(start_str, end_str, freq=cf_granularity)
prof_data = get_parts_and_profitability_breakdown(start_str, end_str)

# ==============================================================================
# 1️⃣ INCOMING SECTION — FINAL INVOICES (SUBTOTAL, TAX, GRAND TOTAL, PAID VS PENDING)
# ==============================================================================
st.markdown('<div class="section-banner">1. Incoming Revenue — Final Invoices</div>', unsafe_allow_html=True)

k1, k2, k3, k4, k5 = st.columns(5)
_render_kpi(
    k1,
    "Final Subtotal (Pre-Tax)",
    f"₹{inc_data['subtotal']:,.2f}",
    f"{inc_data['total_final_invoices']} Final Invoice(s)",
)
_render_kpi(
    k2,
    "Tax Collected / Billed",
    f"₹{inc_data['tax_amount']:,.2f}",
    f"Discounts: -₹{inc_data['discount_amount']:,.2f}",
)
_render_kpi(
    k3,
    "Final Grand Total",
    f"₹{inc_data['grand_total']:,.2f}",
    f"Advances: ₹{inc_data['advance_received']:,.2f}",
    "kpi-card-accent",
)
_render_kpi(
    k4,
    "Paid Invoices (Income)",
    f"₹{inc_data['paid_invoice_total']:,.2f}",
    f"{inc_data['paid_invoice_count']} Paid Invoice(s)",
    "kpi-card-green",
)
_render_kpi(
    k5,
    "Pending Balance Due",
    f"₹{inc_data['pending_balance_total']:,.2f}",
    f"{inc_data['pending_invoice_count']} Pending Invoice(s)",
    "kpi-card-amber",
)

st.markdown("<br/>", unsafe_allow_html=True)

tab_pending, tab_all_final = st.tabs(
    [
        f"⏳ Pending / Unpaid Final Invoices ({inc_data['pending_invoice_count']})",
        f"📑 All Final Invoices ({inc_data['total_final_invoices']})",
    ]
)

with tab_pending:
    pending_df = inc_data["pending_df"]
    if pending_df.empty:
        st.success("All final invoices in this period are fully PAID.")
    else:
        display_pending = pending_df[
            [
                "invoice_id",
                "job_id",
                "customer_name",
                "registration_number",
                "subtotal",
                "tax_amount",
                "grand_total",
                "advance_received",
                "balance_due",
                "payment_status",
                "updated_at",
            ]
        ].rename(
            columns={
                "invoice_id": "Invoice ID",
                "job_id": "Job ID",
                "customer_name": "Customer",
                "registration_number": "Reg No",
                "subtotal": "Subtotal (₹)",
                "tax_amount": "Tax (₹)",
                "grand_total": "Grand Total (₹)",
                "advance_received": "Advance (₹)",
                "balance_due": "Pending Balance (₹)",
                "payment_status": "Status",
                "updated_at": "Updated At",
            }
        )
        st.dataframe(display_pending, use_container_width=True, hide_index=True)

with tab_all_final:
    all_inv_df = inc_data["invoices_df"]
    if all_inv_df.empty:
        st.info("No final invoices recorded in the selected date range.")
    else:
        display_all = all_inv_df[
            [
                "invoice_id",
                "job_id",
                "customer_name",
                "registration_number",
                "subtotal",
                "tax_amount",
                "grand_total",
                "balance_due",
                "payment_status",
                "updated_at",
            ]
        ].rename(
            columns={
                "invoice_id": "Invoice ID",
                "job_id": "Job ID",
                "customer_name": "Customer",
                "registration_number": "Reg No",
                "subtotal": "Subtotal (₹)",
                "tax_amount": "Tax (₹)",
                "grand_total": "Grand Total (₹)",
                "balance_due": "Balance Due (₹)",
                "payment_status": "Status",
                "updated_at": "Updated At",
            }
        )
        st.dataframe(display_all, use_container_width=True, hide_index=True)

# ==============================================================================
# 2️⃣ ACTUAL MONEY RECEIVED VS BILLED RECONCILIATION (PAYMENT_TRACKING)
# ==============================================================================
st.markdown('<div class="section-banner">2. Actual Collections vs. Billed Reconciliation</div>', unsafe_allow_html=True)

total_billed = inc_data["grand_total"]
total_tracked_received = pt_data["total_money_received"]
total_with_advances = round(total_tracked_received + inc_data["advance_received"], 2)
remaining_uncollected = round(max(0.0, total_billed - total_with_advances), 2)

r1, r2, r3, r4 = st.columns(4)
_render_kpi(r1, "Billed Final Invoices", f"₹{total_billed:,.2f}", "Total Grand Total Billed")
_render_kpi(
    r2,
    "Tracked Payments Received",
    f"₹{total_tracked_received:,.2f}",
    "SUM(payment_amount) in payment_tracking",
    "kpi-card-green",
)
_render_kpi(
    r3,
    "Total Cash Collected (Incl. Adv)",
    f"₹{total_with_advances:,.2f}",
    f"Advances: ₹{inc_data['advance_received']:,.2f}",
    "kpi-card-green",
)
_render_kpi(
    r4,
    "Lowest Tracked Balance Sum",
    f"₹{pt_data['lowest_balance_sum']:,.2f}",
    f"Billed vs Cash Gap: ₹{remaining_uncollected:,.2f}",
    "kpi-card-amber",
)

st.markdown("<br/>", unsafe_allow_html=True)

rec_col1, rec_col2 = st.columns([1.1, 1.9])
with rec_col1:
    st.markdown("**Collections by Payment Method**")
    by_method_df = pt_data["by_method_df"]
    if by_method_df.empty:
        st.caption("No payment_tracking transactions in this period.")
    else:
        st.bar_chart(by_method_df.set_index("method")["total_received"], color=COLOR_ACCENT)
        st.dataframe(
            by_method_df.rename(
                columns={
                    "method": "Method",
                    "transactions": "Txns",
                    "total_received": "Total Received (₹)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

with rec_col2:
    st.markdown("**Invoice-Level Payment Aggregation (Lowest Balance & Total Paid)**")
    by_inv_df = pt_data["by_invoice_df"]
    if by_inv_df.empty:
        st.caption("No invoice payment aggregations found for this period.")
    else:
        st.dataframe(
            by_inv_df[
                [
                    "invoice_id",
                    "job_id",
                    "invoice_grand_total",
                    "invoice_advance_received",
                    "total_paid_tracked",
                    "lowest_balance",
                    "derived_status",
                    "payment_count",
                ]
            ].rename(
                columns={
                    "invoice_id": "Invoice ID",
                    "job_id": "Job ID",
                    "invoice_grand_total": "Billed Total (₹)",
                    "invoice_advance_received": "Advance (₹)",
                    "total_paid_tracked": "Tracked Paid (₹)",
                    "lowest_balance": "Lowest Balance (₹)",
                    "derived_status": "Status",
                    "payment_count": "Legs",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

# ==============================================================================
# 3️⃣ CASH FLOW OVER TIME (DAILY / WEEKLY / MONTHLY)
# ==============================================================================
st.markdown(f'<div class="section-banner">3. Cash Flow Analysis ({cf_granularity}ly)</div>', unsafe_allow_html=True)

if cf_df.empty:
    st.info("No cash flow transactions recorded for the selected dates.")
else:
    cf_chart_col, cf_table_col = st.columns([1.45, 1.0])
    with cf_chart_col:
        st.markdown(f"**Billed vs. Actual Cash Received vs. Outflow ({cf_granularity})**")
        chart_data = cf_df.set_index("Period")[["Billed Final Invoices", "Actual Cash Received", "Total Outflow"]]
        st.line_chart(chart_data)
    with cf_table_col:
        st.markdown(f"**{cf_granularity}ly Cash Flow Statement**")
        st.dataframe(cf_df, use_container_width=True, hide_index=True)

# ==============================================================================
# 4️⃣ SUPPLIER PAYABLES, PARTS PROFIT, LABOUR PROFIT & TOTAL PROFITABILITY
# ==============================================================================
st.markdown('<div class="section-banner">4. Expenditure, Supplier Payables & Profit Breakdown</div>', unsafe_allow_html=True)

p1, p2, p3, p4, p5 = st.columns(5)
_render_kpi(
    p1,
    "Supplier Payable (Parts Cost)",
    f"₹{prof_data['supplier_payable']:,.2f}",
    f"Parts Billed: ₹{prof_data['parts_selling_total']:,.2f}",
    "kpi-card-amber",
)
_render_kpi(
    p2,
    "Parts Profit",
    f"₹{prof_data['parts_profit']:,.2f}",
    "Selling Price - Cost Price",
    "kpi-card-green",
)
_render_kpi(
    p3,
    "Labour Profit",
    f"₹{prof_data['labour_profit']:,.2f}",
    f"Consumables: ₹{prof_data['consumables_revenue']:,.2f}",
    "kpi-card-green",
)
_render_kpi(
    p4,
    "Gross Profit",
    f"₹{prof_data['gross_profit']:,.2f}",
    f"After ₹{prof_data['total_discounts']:,.2f} Discounts",
    "kpi-card-accent",
)
_render_kpi(
    p5,
    "Total Net Profit",
    f"₹{prof_data['total_net_profit']:,.2f}",
    f"Overheads: -₹{prof_data['overhead_expenses']:,.2f}",
    "kpi-card-green" if prof_data["total_net_profit"] >= 0 else "kpi-card-amber",
)

st.markdown("<br/>", unsafe_allow_html=True)

# Visual Profit Composition Bar Chart
profit_bridge_df = pd.DataFrame(
    {
        "Category": [
            "Parts Profit",
            "Labour Profit",
            "Consumables",
            "Gross Profit",
            "Overhead Expenses",
            "Total Net Profit",
        ],
        "Amount (₹)": [
            prof_data["parts_profit"],
            prof_data["labour_profit"],
            prof_data["consumables_revenue"],
            prof_data["gross_profit"],
            prof_data["overhead_expenses"],
            prof_data["total_net_profit"],
        ],
    }
)
st.bar_chart(profit_bridge_df.set_index("Category")["Amount (₹)"], color=COLOR_ACCENT)

tab_sup, tab_parts, tab_jobs, tab_exp = st.tabs(
    [
        "🏭 Supplier Payables Summary",
        "🔩 Delivered Parts Ledger",
        "🚘 Job-Level Profit",
        "🧾 Workshop Overheads & Expense Entry",
    ]
)

with tab_sup:
    sup_df = prof_data["supplier_summary_df"]
    if sup_df.empty:
        st.info("No delivered parts found in parts_history for this date range.")
    else:
        st.dataframe(
            sup_df.rename(
                columns={
                    "supplier": "Supplier",
                    "parts_count": "Parts Qty",
                    "payable_cost": "Payable to Supplier (₹)",
                    "billed_selling": "Billed to Customer (₹)",
                    "parts_profit": "Parts Profit (₹)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

with tab_parts:
    parts_df = prof_data["parts_df"]
    if parts_df.empty:
        st.info("No delivered parts recorded in this period.")
    else:
        st.dataframe(
            parts_df[
                [
                    "created_at",
                    "job_id",
                    "registration_number",
                    "part_name",
                    "supplier",
                    "supplier_invoice",
                    "cost_price",
                    "selling_price",
                    "part_profit",
                ]
            ].rename(
                columns={
                    "created_at": "Delivered At",
                    "job_id": "Job ID",
                    "registration_number": "Reg No",
                    "part_name": "Part Name",
                    "supplier": "Supplier",
                    "supplier_invoice": "Supplier Inv #",
                    "cost_price": "Cost Payable (₹)",
                    "selling_price": "Selling Billed (₹)",
                    "part_profit": "Profit (₹)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

with tab_jobs:
    jp_df = prof_data["job_profit_df"]
    if jp_df.empty:
        st.info("No finalized jobs in this period to calculate job-level profitability.")
    else:
        st.dataframe(
            jp_df[
                [
                    "job_id",
                    "customer_name",
                    "registration_number",
                    "ex_tax_revenue",
                    "parts_cost",
                    "parts_profit",
                    "job_gross_profit",
                    "payment_status",
                ]
            ].rename(
                columns={
                    "job_id": "Job ID",
                    "customer_name": "Customer",
                    "registration_number": "Reg No",
                    "ex_tax_revenue": "Revenue Ex-Tax (₹)",
                    "parts_cost": "Parts Cost (₹)",
                    "parts_profit": "Parts Profit (₹)",
                    "job_gross_profit": "Job Gross Profit (₹)",
                    "payment_status": "Payment",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

with tab_exp:
    with st.expander("➕ Log Garage Overhead / Operating Expense", expanded=False):
        e1, e2, e3 = st.columns(3)
        with e1:
            exp_date = st.date_input("Expense Date:", value=today, key="fin_exp_date")
            exp_cat = st.selectbox(
                "Category:",
                options=["Staff Payroll", "Rent & Facility", "Electricity & Utilities", "Tools & Equipment", "Shop Consumables", "Software & Misc"],
                key="fin_exp_cat",
            )
        with e2:
            exp_desc = st.text_input("Description:", placeholder="e.g., Monthly workshop electricity bill", key="fin_exp_desc")
            exp_amt = st.number_input("Amount (₹):", min_value=0.0, value=0.0, step=100.0, key="fin_exp_amt")
        with e3:
            exp_method = st.selectbox("Paid Via:", options=["Cash", "QR Code", "Card Payment", "Bank Transfer"], key="fin_exp_method")
            exp_ref = st.text_input("Reference / Bill #:", placeholder="Optional receipt ref", key="fin_exp_ref")

        if st.button("💾 Save Expense", type="primary", key="btn_save_fin_exp"):
            ok_exp, exp_msg = add_garage_expense(
                expense_date=exp_date.strftime("%Y-%m-%d"),
                category=exp_cat,
                description=exp_desc,
                amount=exp_amt,
                payment_method=exp_method,
                reference=exp_ref,
            )
            if ok_exp:
                st.success(f"Expense **{exp_msg}** saved.")
                st.rerun()
            else:
                st.error(exp_msg)

    exp_df = prof_data["expenses_df"]
    if exp_df.empty:
        st.caption("No workshop overhead expenses logged for this date range.")
    else:
        st.dataframe(
            exp_df.rename(
                columns={
                    "expense_id": "Expense ID",
                    "date": "Date",
                    "category": "Category",
                    "description": "Description",
                    "amount": "Amount (₹)",
                    "payment_method": "Method",
                    "reference": "Reference",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )