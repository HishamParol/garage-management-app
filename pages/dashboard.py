import streamlit as st
import pandas as pd
import altair as alt
from functions.functions_dashboard import (
    get_workshop_kpis,
    get_procurement_approvals_kpis,
    get_delivered_po_price_comparison,
    get_employee_kpis
)

st.set_page_config(page_title="Burkin Auto - Executive Dashboard", layout="wide")

# Custom UI Styling (Light Creme Theme & Automotive Orange Accents)
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        
        html, body, [data-testid="stAppViewContainer"], .stApp {
            background-color: #F9F9F6 !important;
            color: #1A1A1A !important;
            font-family: 'Inter', sans-serif;
        }

        label, .stWidgetLabel, [data-testid="stWidgetLabel"] p, .stMarkdown p {
            color: #1A1A1A !important;
            font-weight: 600 !important;
        }

        .main-title {
            font-size: 1.85rem !important;
            font-weight: 800;
            color: #F05A28 !important;
            margin-bottom: 0.2rem;
            letter-spacing: -0.5px;
        }
        .sub-title {
            font-size: 0.95rem;
            color: #555555 !important;
            margin-bottom: 1.5rem;
        }

        .section-header {
            font-size: 1.25rem;
            font-weight: 700;
            color: #F05A28;
            margin-top: 1.5rem;
            margin-bottom: 1rem;
            border-bottom: 1px solid #DCDCD6;
            padding-bottom: 0.4rem;
        }

        hr {
            border: none;
            height: 2px;
            background-color: #F05A28 !important;
            box-shadow: 0 0 10px rgba(240, 90, 40, 0.3) !important;
            margin: 1.5rem 0;
        }

        .metric-box {
            background-color: #FFFFFF;
            border: 1px solid #DCDCD6;
            border-radius: 12px;
            padding: 1.1rem 1.25rem;
            height: 135px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            margin-bottom: 1rem;
        }
        .metric-header {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .metric-icon {
            width: 32px;
            height: 32px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.95rem;
        }
        .metric-title {
            font-size: 0.75rem;
            color: #666666;
            font-weight: 700;
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }
        .metric-main-row {
            display: flex;
            align-items: baseline;
            justify-content: space-between;
        }
        .metric-value {
            font-size: 2.1rem;
            font-weight: 800;
            color: #1A1A1A;
            line-height: 1;
        }

        /* Button Styling with Explicit White Text */
        div.stButton > button {
            background-color: #1A1A1A !important;
            color: #FFFFFF !important;
            border: 1px solid #1A1A1A !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-size: 0.85rem !important;
            padding: 0.4rem 0.8rem !important;
            transition: all 0.2s ease-in-out;
            width: 100% !important;
        }
        div.stButton > button * {
            color: #FFFFFF !important;
        }
        div.stButton > button:hover {
            background-color: #F05A28 !important;
            border-color: #F05A28 !important;
            color: #FFFFFF !important;
        }
        div.stButton > button:hover * {
            color: #FFFFFF !important;
        }

        .chart-box-container {
            background-color: #FFFFFF;
            border: 1px solid #DCDCD6;
            border-left: 5px solid #F05A28;
            border-radius: 12px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
        }
        .chart-box-title {
            font-size: 1.15rem;
            font-weight: 700;
            color: #1A1A1A !important;
            margin-bottom: 1.0rem;
        }

        /* Custom Employee Card Rows */
        .custom-card-row {
            background-color: #F4F4F0;
            border: 1px solid #DCDCD6;
            border-radius: 8px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.75rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .card-label-sub {
            font-size: 0.75rem;
            color: #666666;
        }
        .card-val-main {
            font-size: 0.95rem;
            font-weight: 700;
            color: #1A1A1A;
        }

        [data-testid="stExpander"] {
            background-color: #FFFFFF !important;
            border: 1px solid #DCDCD6 !important;
            border-radius: 8px !important;
        }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">📊 Burkin Auto - Executive Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Comprehensive workshop operations, procurement spend, approvals, and employee performance tracking.</div>', unsafe_allow_html=True)

# Fetch Data
wk_kpis = get_workshop_kpis()
proc_kpis = get_procurement_approvals_kpis()
emp_kpis = get_employee_kpis()

# ==================== SECTION 1: WORKSHOP OPERATIONS ====================
st.markdown('<div class="section-header">🔧 Workshop Operations</div>', unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(f"""
        <div class="metric-box" style="border-left: 5px solid #F05A28;">
            <div class="metric-header"><div class="metric-icon" style="background:#F05A2822;color:#F05A28;">🚗</div><div class="metric-title">Active Jobs</div></div>
            <div class="metric-main-row"><div class="metric-value">{wk_kpis['active_jobs']}</div></div>
        </div>
    """, unsafe_allow_html=True)
with col2:
    st.markdown(f"""
        <div class="metric-box" style="border-left: 5px solid #10B981;">
            <div class="metric-header"><div class="metric-icon" style="background:#10B98122;color:#10B981;">🏁</div><div class="metric-title">Cars Delivered</div></div>
            <div class="metric-main-row"><div class="metric-value">{wk_kpis['cars_delivered']}</div></div>
        </div>
    """, unsafe_allow_html=True)
with col3:
    st.markdown(f"""
        <div class="metric-box" style="border-left: 5px solid #0284C7;">
            <div class="metric-header"><div class="metric-icon" style="background:#0284C722;color:#0284C7;">⏱️</div><div class="metric-title">Avg Turnaround Time</div></div>
            <div class="metric-main-row"><div class="metric-value">{wk_kpis['avg_turnaround_hours']} <span style="font-size:1rem;color:#666666;">hrs</span></div></div>
        </div>
    """, unsafe_allow_html=True)

col4, col5, col6 = st.columns(3)
with col4:
    st.markdown(f"""
        <div class="metric-box" style="border-left: 5px solid #D97706;">
            <div class="metric-header"><div class="metric-icon" style="background:#D9770622;color:#D97706;">⚙️</div><div class="metric-title">Work in Progress</div></div>
            <div class="metric-main-row"><div class="metric-value">{wk_kpis['work_in_progress']}</div></div>
        </div>
    """, unsafe_allow_html=True)
with col5:
    st.markdown(f"""
        <div class="metric-box" style="border-left: 5px solid #10B981;">
            <div class="metric-header"><div class="metric-icon" style="background:#10B98122;color:#10B981;">✔️</div><div class="metric-title">Ready to Work</div></div>
            <div class="metric-main-row"><div class="metric-value">{wk_kpis['ready_to_work']}</div></div>
        </div>
    """, unsafe_allow_html=True)
with col6:
    st.markdown(f"""
        <div class="metric-box" style="border-left: 5px solid #9333EA;">
            <div class="metric-header"><div class="metric-icon" style="background:#9333EA22;color:#9333EA;">📄</div><div class="metric-title">Ready for Invoice</div></div>
            <div class="metric-main-row"><div class="metric-value">{wk_kpis['ready_for_invoice']}</div></div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ==================== SECTION 2: APPROVALS & PARTS PROCUREMENT ====================
st.markdown('<div class="section-header">📦 Approvals & Parts Procurement</div>', unsafe_allow_html=True)

p1, p2, p3, p4 = st.columns(4)
with p1:
    st.markdown(f"""
        <div class="metric-box" style="border-left: 5px solid #DC2626;">
            <div class="metric-header"><div class="metric-icon" style="background:#DC262622;color:#DC2626;">✍️</div><div class="metric-title">Pending Approvals</div></div>
            <div class="metric-main-row"><div class="metric-value">{proc_kpis['pending_approvals_count']}</div></div>
        </div>
    """, unsafe_allow_html=True)
    if st.button("Review Approvals", key="nav_appr", use_container_width=True):
        st.switch_page("pages/approvals.py")

with p2:
    st.markdown(f"""
        <div class="metric-box" style="border-left: 5px solid #D97706;">
            <div class="metric-header"><div class="metric-icon" style="background:#D9770622;color:#D97706;">⏳</div><div class="metric-title">Jobs Waiting for Parts</div></div>
            <div class="metric-main-row"><div class="metric-value">{proc_kpis['parts_waiting']}</div></div>
        </div>
    """, unsafe_allow_html=True)
    if st.button("View Parts Queue", key="nav_parts", use_container_width=True):
        st.switch_page("pages/parts_management.py")

with p3:
    st.markdown(f"""
        <div class="metric-box" style="border-left: 5px solid #0284C7;">
            <div class="metric-header"><div class="metric-icon" style="background:#0284C722;color:#0284C7;">🛒</div><div class="metric-title">Purchase Orders Pending</div></div>
            <div class="metric-main-row"><div class="metric-value">{proc_kpis['po_pending']}</div></div>
        </div>
    """, unsafe_allow_html=True)
    if st.button("View Pending POs", key="nav_pos", use_container_width=True):
        st.switch_page("pages/parts_management.py")

with p4:
    st.markdown(f"""
        <div class="metric-box" style="border-left: 5px solid #10B981;">
            <div class="metric-header"><div class="metric-icon" style="background:#10B98122;color:#10B981;">🚚</div><div class="metric-title">Delivered POs ({proc_kpis['delivered_po_count']})</div></div>
            <div class="metric-main-row"><div class="metric-value" style="font-size:1.4rem;">{proc_kpis['delivered_parts_count']} <span style="font-size:0.8rem;color:#666666;">parts</span></div></div>
        </div>
    """, unsafe_allow_html=True)
    if st.button("View Delivered POs", key="nav_del_pos", use_container_width=True):
        st.switch_page("pages/parts_management.py")

# Procurement Financials & Pending Approvals List/Table
c_left, c_right = st.columns(2)
with c_left:
    st.markdown('<div class="chart-box-container">', unsafe_allow_html=True)
    st.markdown('<div class="chart-box-title">💰 Delivered POs: Cost vs Selling Price</div>', unsafe_allow_html=True)
    
    df_po_comp = get_delivered_po_price_comparison()
    if df_po_comp.empty:
        st.info("No delivered purchase order cost/selling data available.")
    else:
        df_melted = df_po_comp.melt('order_date', var_name='Metric', value_name='Amount')
        df_melted['Metric'] = df_melted['Metric'].replace({
            'cost_price': 'Total Cost (₹)',
            'selling_price': 'Total Selling (₹)'
        })
        po_chart = alt.Chart(df_melted).mark_area(interpolate='cardinal', opacity=0.3).encode(
            x=alt.X('order_date:N', title=None, axis=alt.Axis(labelColor='#666666', tickColor='#DCDCD6')),
            y=alt.Y('Amount:Q', title=None, axis=alt.Axis(labelColor='#666666', gridColor='#EFEFEB')),
            color=alt.Color('Metric:N', scale=alt.Scale(domain=['Total Cost (₹)', 'Total Selling (₹)'], range=['#0284C7', '#F05A28']), legend=alt.Legend(orient='top', title=None, labelColor='#1A1A1A'))
        )
        po_lines = alt.Chart(df_melted).mark_line(interpolate='cardinal', strokeWidth=3).encode(
            x='order_date:N', y='Amount:Q', color='Metric:N'
        )
        st.altair_chart((po_chart + po_lines).properties(height=230).configure_view(stroke=None).configure(background='#FFFFFF'), use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with c_right:
    st.markdown('<div class="chart-box-container" style="border-left-color: #0284C7;">', unsafe_allow_html=True)
    st.markdown('<div class="chart-box-title">✍️ Pending Approvals & Estimate Ranges</div>', unsafe_allow_html=True)
    df_appr_table = proc_kpis['pending_approvals_data']
    if df_appr_table.empty:
        st.info("No pending customer approvals found.")
    else:
        for _, row in df_appr_table.iterrows():
            job_id = row.get('job_id', 'N/A')
            complaint = row.get('customer_complaint', 'Standard Service')
            st.markdown(f"""
                <div class="custom-card-row">
                    <div>
                        <div class="card-label-sub">JOB: {job_id}</div>
                        <div class="card-val-main">{complaint}</div>
                    </div>
                    <div style="text-align:right;">
                        <span style="background:#F05A2822; color:#F05A28; padding:3px 8px; border-radius:6px; font-size:0.75rem; font-weight:700;">PENDING APPROVAL</span>
                    </div>
                </div>
            """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown("---")

# ==================== SECTION 3: EMPLOYEE KPIS ====================
st.markdown('<div class="section-header">👷 Employee Performance & Task Tracking</div>', unsafe_allow_html=True)

e1, e2 = st.columns(2)
with e1:
    st.markdown('<div class="chart-box-container">', unsafe_allow_html=True)
    st.markdown('<div class="chart-box-title">🔨 Active Tasks (Who is working on what)</div>', unsafe_allow_html=True)
    df_active_tasks = emp_kpis['active_tasks']
    if df_active_tasks.empty:
        st.info("No tasks currently in progress.")
    else:
        for _, row in df_active_tasks.iterrows():
            technician = row.get('assigned_to', 'Unassigned')
            job = row.get('job_id', 'N/A')
            started = str(row.get('started_at', ''))[:16]
            st.markdown(f"""
                <div class="custom-card-row">
                    <div>
                        <div class="card-label-sub">TECHNICIAN</div>
                        <div class="card-val-main">{technician}</div>
                        <div style="font-size:0.75rem; color:#666666; margin-top:2px;">Job ID: {job}</div>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-size:0.75rem; color:#666666;">STARTED AT</div>
                        <div style="font-size:0.85rem; color:#0284C7; font-weight:600;">{started}</div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with e2:
    st.markdown('<div class="chart-box-container" style="border-left-color: #10B981;">', unsafe_allow_html=True)
    st.markdown('<div class="chart-box-title">✅ Completed Tasks & Average Time</div>', unsafe_allow_html=True)
    df_completed = emp_kpis['completed_tasks']
    if df_completed.empty:
        st.info("No completed task metrics recorded.")
    else:
        for _, row in df_completed.iterrows():
            technician = row.get('assigned_to', 'Unassigned')
            count = row.get('completed_count', 0)
            avg_hrs = round(row.get('avg_hours', 0.0), 1)
            st.markdown(f"""
                <div class="custom-card-row">
                    <div>
                        <div class="card-label-sub">TECHNICIAN</div>
                        <div class="card-val-main">{technician}</div>
                    </div>
                    <div style="display:flex; gap:15px; text-align:right;">
                        <div>
                            <div class="card-label-sub">COMPLETED</div>
                            <div style="color:#10B981; font-weight:800; font-size:0.95rem;">{count} tasks</div>
                        </div>
                        <div>
                            <div class="card-label-sub">AVG TIME</div>
                            <div style="color:#0284C7; font-weight:800; font-size:0.95rem;">{avg_hrs} hrs</div>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

e3, _ = st.columns(2)
with e3:
    st.markdown('<div class="chart-box-container" style="border-left-color: #DC2626;">', unsafe_allow_html=True)
    st.markdown('<div class="chart-box-title">🔄 Reworks Tracking</div>', unsafe_allow_html=True)
    df_reworks = emp_kpis['reworks']
    if df_reworks.empty:
        st.info("No rework tasks recorded.")
    else:
        for _, row in df_reworks.iterrows():
            technician = row.get('assigned_to', 'Unassigned')
            rework_cnt = row.get('rework_count', 0)
            st.markdown(f"""
                <div class="custom-card-row">
                    <div>
                        <div class="card-label-sub">TECHNICIAN</div>
                        <div class="card-val-main">{technician}</div>
                    </div>
                    <div style="text-align:right;">
                        <div class="card-label-sub">REWORK COUNT</div>
                        <div style="color:#DC2626; font-weight:800; font-size:0.95rem;">{rework_cnt}</div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
