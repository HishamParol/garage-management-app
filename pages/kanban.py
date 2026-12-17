import streamlit as st
import pandas as pd
from functions.functions_kanban import get_jobs_by_status, get_job_findings

st.set_page_config(page_title="Burkin Auto - Kanban Board", layout="wide")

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

# Custom UI Styling with Glowing Orange Horizontal Line & Status-Specific Backgrounds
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

        .main-title {{
            font-family: '{FONT_FAMILY}', sans-serif;
            font-size: 1.85rem !important;
            font-weight: 800;
            color: {COLOR_ACCENT} !important;
            margin-bottom: 0.2rem;
            letter-spacing: -0.5px;
        }}
        .sub-title {{
            font-size: 0.95rem;
            color: {COLOR_MUTED} !important;
            margin-bottom: 1rem;
        }}

        /* Horizontal Glow Line */
        .glow-divider {{
            border: none;
            height: 2px;
            background-color: {COLOR_ACCENT};
            box-shadow: 0 0 10px {COLOR_ACCENT}, 0 0 20px {COLOR_ACCENT};
            margin-bottom: 1.5rem;
        }}

        /* Base Kanban Column Styling */
        .kanban-header {{
            font-size: 0.95rem;
            font-weight: 700;
            color: {COLOR_TEXT};
            padding-bottom: 0.5rem;
            margin-bottom: 1rem;
            border-bottom: 2px solid {COLOR_ACCENT};
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .job-card-box {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-left: 4px solid {COLOR_ACCENT};
            border-radius: 8px;
            padding: 0.85rem;
            margin-bottom: 0.85rem;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
        }}
        .job-id-text {{
            font-size: 0.75rem;
            color: {COLOR_ACCENT};
            font-weight: 700;
        }}
        .job-title-text {{
            font-size: 0.9rem;
            font-weight: 700;
            color: {COLOR_TEXT};
            margin-top: 0.2rem;
        }}
        .job-detail-text {{
            font-size: 0.75rem;
            color: {COLOR_MUTED};
            margin-top: 0.2rem;
        }}

        div.stButton > button {{
            background-color: {COLOR_TEXT} !important;
            color: #FFFFFF !important;
            border: 1px solid {COLOR_TEXT} !important;
            border-radius: 6px !important;
            font-size: 0.75rem !important;
            padding: 0.3rem 0.6rem !important;
            width: 100% !important;
        }}
        div.stButton > button * {{
            color: #FFFFFF !important;
        }}
        div.stButton > button:hover {{
            background-color: {COLOR_ACCENT} !important;
            border-color: {COLOR_ACCENT} !important;
            color: #FFFFFF !important;
        }}
        div.stButton > button:hover * {{
            color: #FFFFFF !important;
        }}
    </style>
""", unsafe_allow_html=True)

# Main Heading & Glowing Horizontal Line
st.markdown('<div class="main-title">📋 Workshop Kanban Board</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Real-time visual tracking of active repair jobs across workshop stages. Click "View Details" to open full job report.</div>', unsafe_allow_html=True)
st.markdown('<div class="glow-divider"></div>', unsafe_allow_html=True)

# Fetch jobs
df_jobs = get_jobs_by_status()

# Define Kanban Columns with Unique Status Theme Colors (Background & Border)
columns_config = [
    {"title": "OPEN", "bg_color": "#FFFFFF", "border_color": "#3B82F6"},         # Blue tint
    {"title": "PARTS ORDERING", "bg_color": "#FFFFFF", "border_color": "#F59E0B"}, # Amber tint
    {"title": "WORKSHOP", "bg_color": "#FFFFFF", "border_color": "#10B981"},     # Green tint
    {"title": "ADDITIONAL WORK", "bg_color": "#FFFFFF", "border_color": "#EC4899"},# Pink/Purple tint
    {"title": "INVOICE", "bg_color": "#FFFFFF", "border_color": "#A855F7"}       # Violet tint
]

# Define Pop-up Dialog for Job Details
@st.dialog("🔍 Job Details Summary", width="large")
def show_job_details_modal(row):
    job_id = row['job_id']
    cust_name = f"{row.get('first_name', '')} {row.get('last_name', '')}".strip() or "N/A"
    cust_phone = row.get('phone', 'N/A')
    cust_email = row.get('email', 'N/A')
    make_model = f"{row.get('make', '')} {row.get('model', '')}".strip() or "Vehicle"
    reg_num = row.get('registration_number', 'N/A')
    vin = row.get('vin', 'N/A')
    odometer = row.get('odometer', 'N/A')
    complaint = row.get('customer_complaint', 'N/A')
    notes = row.get('customer_notes', 'None')
    status = row.get('status', 'N/A')
    stage = row.get('stage', 'N/A')

    st.markdown(f"### Job ID: <span style='color: {COLOR_ACCENT};'>{job_id}</span>", unsafe_allow_html=True)
    st.markdown(f"**Current Status:** `{status}` &nbsp;|&nbsp; **Stage:** `{stage}`")
    st.divider()

    col_m1, col_m2 = st.columns(2)
    with col_m1:
        st.markdown("#### 👤 Customer Information")
        st.write(f"**Name:** {cust_name}")
        st.write(f"**Phone:** {cust_phone}")
        st.write(f"**Email:** {cust_email}")
    with col_m2:
        st.markdown("#### 🚗 Vehicle Information")
        st.write(f"**Model:** {make_model}")
        st.write(f"**Registration:** {reg_num}")
        st.write(f"**VIN:** {vin}")
        st.write(f"**Odometer:** {odometer} km")

    st.divider()
    st.markdown("#### ⚠️ Customer Complaint & Notes")
    st.info(complaint)
    if notes and notes != 'None':
        st.write(f"**Notes:** {notes}")

    st.markdown("#### 🛠️ Inspection Findings & Diagnosis")
    df_findings = get_job_findings(job_id)
    if df_findings.empty:
        st.caption("No inspection findings or diagnosis recorded yet.")
    else:
        for _, f_row in df_findings.iterrows():
            finding = f_row.get('finding', 'N/A')
            root_cause = f_row.get('root_cause', 'N/A')
            diagnosis = f_row.get('diagnosis_done', 'N/A')
            severity = f_row.get('severity', 'MEDIUM')
            
            st.markdown(f"- **Finding:** {finding} *(Severity: {severity})*")
            if diagnosis and diagnosis != 'N/A':
                st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;• **Diagnosis:** {diagnosis}")
            if root_cause and root_cause != 'N/A':
                st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;• **Root Cause:** {root_cause}")

cols = st.columns(len(columns_config))

def get_stage_badge(stage_name):
    stage_upper = str(stage_name).upper()
    if "APPROVED" in stage_upper:
        return "#10B981", "#10B98122"
    elif "DIAGNOSIS" in stage_upper:
        return "#38BDF8", "#38BDF822"
    elif "PENDING" in stage_upper:
        return "#EF4444", "#EF444422"
    elif "IN_PROGRESS" in stage_upper or "WORK" in stage_upper:
        return "#F59E0B", "#F59E0B22"
    else:
        return "#A855F7", "#A855F722"

for idx, col_cfg in enumerate(columns_config):
    with cols[idx]:
        status_name = col_cfg["title"]
        bg_col = col_cfg["bg_color"]
        border_col = col_cfg["border_color"]
        
        if not df_jobs.empty:
            col_jobs = df_jobs[df_jobs['status'].str.upper() == status_name]
        else:
            col_jobs = pd.DataFrame()
            
        count = len(col_jobs)
        
        # Render status column container with custom background tint and border color
        st.markdown(f"""
            <div style="background-color: {bg_col}; border: 2px solid {border_col}; border-radius: 12px; padding: 1rem; box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04); margin-bottom: 1rem;">
                <div class="kanban-header" style="border-bottom-color: {border_col}; color: {COLOR_TEXT};">
                    <span style="color: {COLOR_TEXT};">{status_name}</span>
                    <span style="background:{border_col}; color:#FFFFFF; padding:2px 8px; border-radius:10px; font-size:0.75rem;">{count}</span>
                </div>
        """, unsafe_allow_html=True)
        
        if col_jobs.empty:
            st.markdown(f"<div style='color: {COLOR_MUTED}; font-size: 0.8rem; text-align: center; padding: 1.5rem 0;'>No jobs</div>", unsafe_allow_html=True)
        else:
            for _, row in col_jobs.iterrows():
                job_id = row['job_id']
                reg_num = row.get('registration_number', 'N/A')
                make_model = f"{row.get('make', '')} {row.get('model', '')}".strip() or "Vehicle"
                priority = row.get('priority', 'NORMAL')
                stage = row.get('stage', 'PENDING')

                priority_color = "#EF4444" if priority in ["HIGH", "URGENT"] else "#F59E0B" if priority == "NORMAL" else "#10B981"
                stage_fg, stage_bg = get_stage_badge(stage)

                st.markdown(f"""
                    <div class="job-card-box">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                            <span class="job-id-text">{job_id}</span>
                            <span style="font-size:0.65rem; background:{priority_color}22; color:{priority_color}; padding:1px 6px; border-radius:4px; font-weight:700;">{priority}</span>
                        </div>
                        <div class="job-title-text">{make_model}</div>
                        <div class="job-detail-text">Reg: <b>{reg_num}</b></div>
                        <div style="margin-top:8px; display:flex; align-items:center; gap:6px;">
                            <span style="font-size:0.7rem; color:{COLOR_MUTED};">Stage:</span>
                            <span style="font-size:0.7rem; background:{stage_bg}; color:{stage_fg}; padding:2px 6px; border-radius:4px; font-weight:700;">{stage}</span>
                        </div>
                    </div>
                """, unsafe_allow_html=True)
                
                # Button to trigger modal pop-up dialog
                if st.button("🔍 View Details", key=f"btn_modal_{job_id}"):
                    show_job_details_modal(row)

        st.markdown('</div>', unsafe_allow_html=True)
