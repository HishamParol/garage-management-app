import streamlit as st
from datetime import datetime
import json

from database.database_schema import init_database
from functions.functions_auth import init_cred_table, verify_credentials
from config_loader import config

# ==============================================================================
# 🛠️ GLOBAL CONFIGURATION & BRANDING SETTINGS
# ==============================================================================
GARAGE_NAME = config["garage_name"]
APP_SUBTITLE = config["app_name"]
APP_ICON = config["app_icon"]
PAGE_LAYOUT = config["page_layout"]
INITIAL_SIDEBAR_STATE = config["initial_sidebar_state"]
GARAGE_TITLE_PART1 = config["garage_name_first"]
GARAGE_TITLE_PART2 = config["garage_name_last"]
GARAGE_SLOGAN = config["garage_tagline"]

LOGO_PATH = config["logo_path"]
LOGO_WIDTH = config["logo_width"]
FONT_FAMILY = config["font_family"]
COLOR_BG = "#F9F9F6"
COLOR_TEXT = "#1A1A1A"
COLOR_ACCENT = "#F05A28"
COLOR_SIDEBAR_BG = "#EFEFEB"
COLOR_CARD_BG = "#FFFFFF"
COLOR_BORDER = "#DCDCD6"

# ==============================================================================

# Page Configuration Setup
st.set_page_config(
    page_title=f"{GARAGE_NAME} - {APP_SUBTITLE}",
    page_icon=APP_ICON,
    layout=PAGE_LAYOUT,
    initial_sidebar_state=INITIAL_SIDEBAR_STATE
)

# Initialize Database & Cred Table
init_cred_table()

# Session State for Authentication
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""

# Global Light Theme & Conditional Styling CSS
if not st.session_state.logged_in:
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

            h1, h2, h3 {{
                color: {COLOR_TEXT} !important;
            }}

            /* HIDE SIDEBAR ON LOGIN PAGE */
            [data-testid="stSidebar"] {{
                display: none !important;
            }}

            .welcome-title {{
                font-family: '{FONT_FAMILY}', sans-serif;
                font-size: 2.75rem !important;
                font-weight: 800;
                color: {COLOR_ACCENT} !important;
                text-align: center;
                margin-top: 1rem;
                margin-bottom: 0.5rem;
                letter-spacing: -0.5px;
            }}

            .welcome-subtitle {{
                font-size: 1.15rem;
                color: #555555 !important;
                text-align: center;
                margin-bottom: 2.5rem;
            }}

            /* Elegant Form Card Styling */
            [data-testid="stForm"] {{
                background-color: {COLOR_CARD_BG} !important;
                border: 2px solid {COLOR_ACCENT} !important;
                border-radius: 14px !important;
                padding: 2.5rem !important;
                box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08) !important;
            }}

            [data-testid="stForm"] label, [data-testid="stForm"] p, [data-testid="stForm"] span {{
                color: {COLOR_TEXT} !important;
            }}

            /* Fixed Button Styles */
            div.stButton > button, [data-testid="stForm"] button {{
                background-color: {COLOR_TEXT} !important;
                color: #FFFFFF !important;
                border: 1px solid {COLOR_TEXT} !important;
                border-radius: 8px !important;
                font-weight: 600 !important;
                width: 100% !important;
            }}
            div.stButton > button:hover, [data-testid="stForm"] button:hover {{
                background-color: {COLOR_ACCENT} !important;
                border-color: {COLOR_ACCENT} !important;
                color: #FFFFFF !important;
            }}
        </style>
    """, unsafe_allow_html=True)
else:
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

            h1, h2, h3, [data-testid="stAppViewContainer"] h1, [data-testid="stAppViewContainer"] h2 {{
                color: {COLOR_TEXT} !important;
            }}

            p, span, label, div {{
                color: #2C2C2C;
            }}

            /* Force Main Content Headers and Text to Black */
            [data-testid="stAppViewContainer"] p, 
            [data-testid="stAppViewContainer"] span, 
            [data-testid="stAppViewContainer"] h1, 
            [data-testid="stAppViewContainer"] h2, 
            [data-testid="stAppViewContainer"] h3 {{
                color: {COLOR_TEXT} !important;
            }}

            /* Sidebar Styling */
            [data-testid="stSidebar"] {{
                background-color: {COLOR_SIDEBAR_BG} !important;
                border-right: 1px solid {COLOR_BORDER} !important;
            }}

            [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
            [data-testid="stSidebar"] h1, 
            [data-testid="stSidebar"] h2, 
            [data-testid="stSidebar"] h3, 
            [data-testid="stSidebar"] span {{
                color: {COLOR_TEXT} !important;
            }}

            /* Fix Version caption text color */
            [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
                color: {COLOR_TEXT} !important;
                font-weight: 500 !important;
            }}

            [data-testid="stSidebarNav"] a {{
                background-color: transparent !important;
                color: #2C2C2C !important;
                border-radius: 6px !important;
                margin-bottom: 2px !important;
                font-weight: 500 !important;
            }}

            [data-testid="stSidebarNav"] a:hover {{
                background-color: #E4E4DF !important;
                color: {COLOR_ACCENT} !important;
            }}

            [data-testid="stSidebarNav"] a[aria-current="page"] {{
                background-color: {COLOR_ACCENT} !important;
                color: #FFFFFF !important;
                font-weight: 700 !important;
            }}

            [data-testid="stSidebarNav"] div span {{
                color: #333333 !important;
                font-size: 0.8rem !important;
                text-transform: uppercase !important;
                letter-spacing: 0.05em !important;
                font-weight: 700 !important;
            }}

            /* Logout Button: Black background, explicit white text, orange hover */
            [data-testid="stSidebar"] div.stButton > button {{
                background-color: {COLOR_TEXT} !important;
                color: #FFFFFF !important;
                border: 1px solid {COLOR_TEXT} !important;
                border-radius: 8px !important;
                font-weight: 600 !important;
                width: 100% !important;
            }}
            [data-testid="stSidebar"] div.stButton > button * {{
                color: #FFFFFF !important;
            }}
            [data-testid="stSidebar"] div.stButton > button:hover {{
                background-color: {COLOR_ACCENT} !important;
                border-color: {COLOR_ACCENT} !important;
                color: #FFFFFF !important;
            }}
            [data-testid="stSidebar"] div.stButton > button:hover * {{
                color: #FFFFFF !important;
            }}

            /* Explicitly color the divider line #F05A28 */
            [data-testid="stSidebar"] hr {{
                border-color: {COLOR_ACCENT} !important;
                border-width: 1.5px !important;
            }}
        </style>
    """, unsafe_allow_html=True)

# Authentication Gate Logic
if not st.session_state.logged_in:
    st.markdown('<div class="welcome-title">Welcome to Burkin Automotive</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="welcome-subtitle">{APP_SUBTITLE} - Secure Portal</div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 1.1, 1])
    with col2:
        with st.form("login_form"):
            st.markdown(f"<h2 style='text-align: center; color: {COLOR_ACCENT}; margin-bottom: 1.5rem;'>🔒 Executive Login</h2>", unsafe_allow_html=True)
            
            username_input = st.text_input("Username", placeholder="Enter your username")
            password_input = st.text_input("Password", type="password", placeholder="Enter your password")
            
            st.markdown("<br>", unsafe_allow_html=True)
            submit_btn = st.form_submit_button("Login", use_container_width=True)
            
            if submit_btn:
                if verify_credentials(username_input.strip(), password_input.strip()):
                    st.session_state.logged_in = True
                    st.session_state.username = username_input.strip()
                    st.rerun()
                else:
                    st.error("Invalid username or password. Please try again.")
else:
    # 1. Display Current Date, Time, and Logged-in User on Top Right
    current_time_str = datetime.now().strftime("%A, %B %d, %Y - %I:%M %p")
    st.markdown(f"""
        <div style="display: flex; justify-content: flex-end; align-items: center; gap: 20px; font-size: 0.85rem; color: {COLOR_TEXT}; padding: 0.5rem 1rem; border-bottom: 1.5px solid {COLOR_ACCENT}; margin-bottom: 0.5rem; font-weight: 500;">
            <span>📅 <b>{current_time_str}</b></span>
            <span>👤 Logged in as: <b style="color: {COLOR_ACCENT};">{st.session_state.username}</b></span>
        </div>
    """, unsafe_allow_html=True)

    # 2. Database Initialization & Custom Branded Header
    init_database()

    # Logo + Title Layout
    col_logo, col_text = st.columns([0.10, 0.92], vertical_alignment="center")
    with col_logo:
        try:
            st.image(LOGO_PATH, width=LOGO_WIDTH)
        except Exception:
            st.markdown("🔧")
    with col_text:
        st.markdown(f"""
            <div style="font-family: '{FONT_FAMILY}', sans-serif; line-height: 1.1;min-height: 50px; margin-bottom: 0.3rem;">
                <span style="font-size: 1.8rem; font-weight: 800; color: {COLOR_TEXT};">{GARAGE_TITLE_PART1}</span><span style="font-size: 1.8rem; font-weight: 800; color: {COLOR_ACCENT};">{GARAGE_TITLE_PART2}</span>
                <div style="font-size: 0.82rem; font-weight: 700; color: {COLOR_TEXT}; letter-spacing: 2.5px; margin-top: 3px; text-transform: uppercase;">{GARAGE_SLOGAN}</div>
            </div>
        """, unsafe_allow_html=True)
    st.markdown(f"<hr style='border: none; height: 2px; background-color: {COLOR_ACCENT}; margin: 0.5rem 0 1.5rem 0;'>", unsafe_allow_html=True)

    # 3. Define Page Routes
    dashboard_page     = st.Page("pages/dashboard.py", title="Dashboard", icon="📊")
    job_card_page      = st.Page("pages/job_cards.py", title="Create Job Card", icon="📋")
    inspection_page    = st.Page("pages/inspection.py", title="Inspection & Quotes", icon="🔍")
    campaign_page      = st.Page("pages/campaign.py", title="Campaigns", icon="📣")
    ai_diagnosis_page  = st.Page("pages/ai_diagnosis.py", title="AI Diagnosis", icon="🤖")
    approvals_page     = st.Page("pages/approvals.py", title="Customer Approvals", icon="✅")
    parts_page         = st.Page("pages/parts_management.py", title="Parts Management", icon="📦")
    workshop_page      = st.Page("pages/workshop.py", title="Workshop Floor", icon="🛠️")
    kanban_page        = st.Page("pages/kanban.py", title="Kanban Board", icon="📌")
    job_overview       = st.Page("pages/jobs_overview.py", title="Jobs Overview", icon="🔍")
    invoice_page       = st.Page("pages/invoice.py", title="Invoices & Billing", icon="🧾")
    delivery_page       = st.Page("pages/delivery.py", title="Delivery", icon="🚗")
    data_mgmt_page     = st.Page("pages/data_management.py", title="Manage Records", icon="📝")
    db_explorer_page   = st.Page("pages/database_explorer.py", title="Explore Database", icon="🗄️")
    settings_page      = st.Page("pages/settings.py", title="Settings", icon="⚙️")
    finance_page      = st.Page("pages/finance.py", title="Finance", icon="📊")
    whatsapp_page      = st.Page("pages/whatsapp_test.py", title="Whatsapp", icon="🧪")
    malayalam_voice_page = st.Page("pages/pdf_malayalam_reader.py", title="Malayalam Voice", icon="🎧")
    document_studio_page = st.Page("pages/document_studio.py", title="Document Studio", icon="🎧")
    custom_inspections_page = st.Page("pages/custom_inspections.py", title="Custom Inspections", icon="🎧")
        
    # 4. Build Sidebar Navigation Groups
    pg = st.navigation(
        {
            "Overview": [dashboard_page],
            "Service Operations": [job_card_page, inspection_page,custom_inspections_page,campaign_page, ai_diagnosis_page, approvals_page, workshop_page],
            "Inventory & Billing": [parts_page, invoice_page,delivery_page],
            "Analytics": [job_overview,kanban_page,finance_page],
            "Administration": [data_mgmt_page, db_explorer_page, settings_page, whatsapp_page, malayalam_voice_page,document_studio_page],
        }
    )

    # 5. Sidebar Custom Branding Block & Logout Button
    with st.sidebar:
        st.markdown(f"### **{GARAGE_NAME}**")
        st.caption("Version 1.0.0")
        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.rerun()

    # 6. Run Active Page Component
    pg.run()
