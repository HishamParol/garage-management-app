import pandas as pd
import streamlit as st
from pathlib import Path
import json
from functions.functions_job_cards import (
    search_customers,
    create_customer,
    get_customer_vehicles,
    create_vehicle_and_link,
    save_uploaded_photos,
    create_job_card
)

from config_loader import config
    
st.set_page_config(page_title="Create Job Card", layout=config["page_layout"])

# ==============================================================================
# 🎨 GLOBAL CONFIGURATION & BRANDING VARIABLES
# ==============================================================================
FONT_FAMILY = config["font_family"]
COLOR_BG = "#F9F9F6"
COLOR_TEXT = "#1A1A1A"
COLOR_MUTED = "#666666"
COLOR_ACCENT = "#F05A28"
COLOR_CARD_BG = "#FFFFFF"
COLOR_CARD_ALT = "#F4F4F0"
COLOR_BORDER = "#DCDCD6"
# ==============================================================================

# Modern Light Creme Theme CSS Setup
st.markdown(f"""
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

        /* High Contrast Input Labels */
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

        ::placeholder, input::placeholder, textarea::placeholder {{
            color: {COLOR_MUTED} !important;
            opacity: 1 !important;
        }}

        /* Dropdown Select Boxes */
        div[data-baseweb="select"] > div {{
            background-color: {COLOR_CARD_BG} !important;
            color: {COLOR_TEXT} !important;
            border: 1px solid {COLOR_BORDER} !important;
            border-radius: 6px !important;
        }}
        div[data-baseweb="select"] span {{
            color: {COLOR_TEXT} !important;
        }}

        /* File Uploader Container & Inner Browse Button */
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

        /* Buttons Styling (Black background, white text, orange hover) */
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

        /* Metric Price & Text Visibility */
        [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{
            color: {COLOR_ACCENT} !important;
            font-size: 1.2rem !important;
            font-weight: 700 !important;
            opacity: 1 !important;
            word-break: break-word !important;
        }}
        [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {{
            color: {COLOR_TEXT} !important;
            font-weight: 600 !important;
        }}

        /* Custom Information Card Styling */
        .info-card {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-top: 4px solid {COLOR_ACCENT};
            border-radius: 8px;
            padding: 1.2rem;
            margin-top: 0.5rem;
            margin-bottom: 1.2rem;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.04);
        }}
        .card-title {{
            font-size: 1.15rem;
            font-weight: 700;
            color: {COLOR_TEXT} !important;
            margin-bottom: 0.8rem;
        }}

        /* Form Container Overrides */
        [data-testid="stForm"] {{
            border: 1px solid {COLOR_BORDER} !important;
            background-color: {COLOR_CARD_BG} !important;
            border-radius: 8px !important;
            padding: 1.2rem !important;
        }}

        /* Progress Bar Styling */
        div[role="progressbar"] > div {{
            background-color: {COLOR_ACCENT} !important;
        }}

        /* Multiselect Tags */
        [data-baseweb="tag"] {{
            background-color: {COLOR_ACCENT} !important;
            color: #FFFFFF !important;
        }}
    </style>
""", unsafe_allow_html=True)

# Compact Header
st.markdown('<div class="main-header">📋 Create New Job Card</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-text">Follow the steps below to register customer, vehicle, and preliminary job details.</div>', unsafe_allow_html=True)

# Session State Initializations
if "selected_customer" not in st.session_state:
    st.session_state.selected_customer = None
if "selected_vehicle" not in st.session_state:
    st.session_state.selected_vehicle = None
if "created_job_id" not in st.session_state:
    st.session_state.created_job_id = None
if "preferred_communication" not in st.session_state:
    st.session_state.preferred_communication = "WhatsApp"

# Reset Function to start a new job card
def reset_job_card_flow():
    st.session_state.selected_customer = None
    st.session_state.selected_vehicle = None
    st.session_state.created_job_id = None
    st.session_state.preferred_communication = "WhatsApp"

# If a Job Card was just created, display the success state and a button to create another
if st.session_state.created_job_id:
    st.success(f"✅ Job Card Created Successfully! Assigned Job ID: **{st.session_state.created_job_id}**")
    
    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("➕ Create Another Job Card", type="primary"):
            reset_job_card_flow()
            st.rerun()

else:
    # =============================================================================
    # PROGRESS TRACKER
    # =============================================================================
    step_count = 1
    if st.session_state.selected_customer:
        step_count = 2
    if st.session_state.selected_customer and st.session_state.selected_vehicle:
        step_count = 3

    progress_percent = int((step_count / 3) * 100)
    st.progress(progress_percent)

    p_col1, p_col2, p_col3 = st.columns(3)
    with p_col1:
        st.caption("1️⃣ Customer Details" if step_count == 1 else "✅ 1. Customer Selected")
    with p_col2:
        st.caption("2️⃣ Vehicle Details" if step_count <= 2 else "✅ 2. Vehicle Selected")
    with p_col3:
        st.caption("3️⃣ Photos & Preliminary Card")

    st.divider()

    # =============================================================================
    # STEP 1: CUSTOMER SELECTION OR CREATION
    # =============================================================================
    st.subheader("1. Customer Details")

    cust_mode = st.radio("Customer Mode:", ["Search Existing Customer", "Add New Customer"], horizontal=True, key="cust_mode")

    if cust_mode == "Search Existing Customer":
        search_query = st.text_input("Search Customer by Name or Phone Number", placeholder="e.g. John or 0712345678")
        if search_query:
            raw_cust_results = search_customers(search_query)
            
            # Convert DataFrame to list of dicts if necessary
            if isinstance(raw_cust_results, pd.DataFrame):
                customers_list = raw_cust_results.to_dict(orient="records") if not raw_cust_results.empty else []
            else:
                customers_list = raw_cust_results or []

            if len(customers_list) > 0:
                options = {
                    f"{c.get('first_name', '')} {c.get('last_name', '')} | Phone: {c.get('phone', '')} ({c.get('customer_id', '')})": c 
                    for c in customers_list
                }
                selected_label = st.selectbox("Select Matching Customer:", list(options.keys()))
                selected_cust_data = options[selected_label]

                # Formatted Customer Card Display
                with st.container():
                    st.markdown('<div class="info-card">', unsafe_allow_html=True)
                    st.markdown('<div class="card-title">👤 Selected Customer Profile</div>', unsafe_allow_html=True)
                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Customer ID", str(selected_cust_data.get("customer_id", "N/A")))
                    c2.metric("Full Name", f"{selected_cust_data.get('first_name', '')} {selected_cust_data.get('last_name', '')}")
                    c3.metric("Phone Number", str(selected_cust_data.get("phone", "N/A")))
                    c4.metric("Customer Type", str(selected_cust_data.get("customer_type", "N/A")))
                    st.markdown('</div>', unsafe_allow_html=True)

                if st.button("Confirm Customer Selection", type="primary"):
                    st.session_state.selected_customer = selected_cust_data
                    st.session_state.selected_vehicle = None
                    st.rerun()
            else:
                st.info("No matching customers found.")

    else:  # Add New Customer
        with st.form("new_customer_form"):
            c1, c2 = st.columns(2)
            with c1:
                fn = st.text_input("First Name *")
                ln = st.text_input("Last Name")
                phone = st.text_input("Phone Number (Unique) *")
                
                # WhatsApp Number Shortcut Checkbox
                same_as_phone = st.checkbox("WhatsApp number is same as Phone Number", value=True)
                if same_as_phone:
                    wa = phone
                else:
                    wa = st.text_input("WhatsApp Number")

            with c2:
                email = st.text_input("Email")
                c_type = st.selectbox("Customer Type *", ["INDIVIDUAL", "BUSINESS", "FLEET", "DEALER", "GARAGE", "OTHER"])
                addr = st.text_area("Address", height=100)
            
            # Preferred Communication Channel inside Form
            comm_pref_input = st.radio(
                "Preferred Communication Channel *",
                options=["WhatsApp", "SMS"],
                horizontal=True,
                index=0 if st.session_state.preferred_communication == "WhatsApp" else 1,
                key="comm_pref_form"
            )

            btn_cust = st.form_submit_button("Save Customer Profile", type="primary")
            if btn_cust:
                if not fn or not phone:
                    st.error("First Name and Phone Number are required fields.")
                else:
                    new_cid = create_customer(fn, ln, phone, wa, email, addr, c_type)
                    if new_cid:
                        st.success(f"Customer profile created successfully! ID: {new_cid}")
                        st.session_state.preferred_communication = comm_pref_input
                        st.session_state.selected_customer = {
                            "customer_id": new_cid,
                            "first_name": fn,
                            "last_name": ln,
                            "phone": phone,
                            "customer_type": c_type
                        }
                        st.session_state.selected_vehicle = None
                        st.rerun()
                    else:
                        st.error("Failed to create customer. Ensure the phone number is unique.")

    if st.session_state.selected_customer:
        cust = st.session_state.selected_customer
        st.success(f"Active Customer: **{cust.get('first_name', '')} {cust.get('last_name', '')}** (`{cust.get('customer_id', '')}`) — Phone: **{cust.get('phone', '')}**")

        # Radio selector shown for selected customer when using 'Search Existing Customer'
        if cust_mode == "Search Existing Customer":
            st.session_state.preferred_communication = st.radio(
                "Preferred Communication Channel *",
                options=["WhatsApp", "SMS"],
                horizontal=True,
                index=0 if st.session_state.preferred_communication == "WhatsApp" else 1,
                key="comm_pref_existing"
            )

    st.divider()

    # =============================================================================
    # STEP 2: VEHICLE SELECTION OR CREATION
    # =============================================================================
    if st.session_state.selected_customer:
        st.subheader("2. Vehicle Details")
        
        cust_id = st.session_state.selected_customer["customer_id"]
        raw_veh_results = get_customer_vehicles(cust_id)
        
        if isinstance(raw_veh_results, pd.DataFrame):
            vehicles_list = raw_veh_results.to_dict(orient="records") if not raw_veh_results.empty else []
        else:
            vehicles_list = raw_veh_results or []
        
        veh_mode = st.radio("Vehicle Mode:", ["Select Customer's Vehicle", "Add New Vehicle for Customer"], horizontal=True, key="veh_mode")

        if veh_mode == "Select Customer's Vehicle":
            if len(vehicles_list) > 0:
                veh_options = {
                    f"{v.get('registration_number', '')} — {v.get('make', '')} {v.get('model', '')} ({v.get('year') or 'N/A'})": v 
                    for v in vehicles_list
                }
                selected_v_label = st.selectbox("Select Vehicle:", list(veh_options.keys()))
                selected_v_data = veh_options[selected_v_label]

                # Formatted Vehicle Card Display
                with st.container():
                    st.markdown('<div class="info-card">', unsafe_allow_html=True)
                    st.markdown('<div class="card-title">🚗 Vehicle Profile</div>', unsafe_allow_html=True)
                    v1, v2, v3, v4 = st.columns(4)
                    v1.metric("Vehicle ID", str(selected_v_data.get("vehicle_id", "N/A")))
                    v2.metric("Registration No.", str(selected_v_data.get("registration_number", "N/A")))
                    v3.metric("Make & Model", f"{selected_v_data.get('make', '')} {selected_v_data.get('model', '')}")
                    v4.metric("VIN", str(selected_v_data.get("vin") or "N/A"))
                    st.markdown('</div>', unsafe_allow_html=True)

                if st.button("Confirm Vehicle Selection", type="primary"):
                    st.session_state.selected_vehicle = selected_v_data
                    st.rerun()
            else:
                st.warning("No registered vehicles found for this customer. Switch to 'Add New Vehicle for Customer' below.")

        else:  # Add New Vehicle
            with st.form("new_vehicle_form"):
                v1, v2 = st.columns(2)
                with v1:
                    reg_num = st.text_input("Registration Number *", placeholder="e.g. ABC-1234")
                    make = st.text_input("Make *", placeholder="e.g. Toyota")
                    model = st.text_input("Model *", placeholder="e.g. Corolla")
                    variant = st.text_input("Variant", placeholder="e.g. 1.8L")
                with v2:
                    vin = st.text_input("VIN (Vehicle Identification Number)")
                    year = st.number_input("Year", min_value=1900, max_value=2030, value=2022)
                    fuel = st.selectbox("Fuel Type", ["PETROL", "DIESEL", "HYBRID", "ELECTRIC", "LPG", "OTHER"])
                    odo = st.number_input("Odometer Reading (km)", min_value=0, value=0, step=1000)

                btn_veh = st.form_submit_button("Save & Link Vehicle", type="primary")
                if btn_veh:
                    if not reg_num or not make or not model:
                        st.error("Registration Number, Make, and Model are required.")
                    else:
                        new_vid = create_vehicle_and_link(cust_id, reg_num, make, model, vin, variant, year, fuel, odo)
                        if new_vid:
                            st.success(f"Vehicle registered and linked successfully! ID: {new_vid}")
                            st.session_state.selected_vehicle = {
                                "vehicle_id": new_vid,
                                "registration_number": reg_num,
                                "make": make,
                                "model": model,
                                "vin": vin
                            }
                            st.rerun()
                        else:
                            st.error("Failed to add vehicle. Ensure the Registration Number is unique.")

        if st.session_state.selected_vehicle:
            v = st.session_state.selected_vehicle
            st.success(f"Active Vehicle: **{v.get('registration_number', '')}** — {v.get('make', '')} {v.get('model', '')} (`{v.get('vehicle_id', '')}`)")

    st.divider()

    # =============================================================================
    # STEP 3: PRELIMINARY JOB CARD DETAILS & PHOTOS
    # =============================================================================
    if st.session_state.selected_customer and st.session_state.selected_vehicle:
        st.subheader("3. Job Card Details & Vehicle Photos")

        uploaded_files = st.file_uploader("Upload Inspection / Condition Photos", type=["jpg", "jpeg", "png"], accept_multiple_files=True)

        with st.form("create_job_card_form"):
            j1, j2 = st.columns(2)
            with j1:
                complaint = st.text_area("Customer Complaint / Issue *", placeholder="Describe reported issues in detail...")
                
                # Multiselect for Service Categories
                categories_selected = st.multiselect(
                    "Service Category *", 
                    ["GENERAL_SERVICE", "REPAIR", "DIAGNOSTICS", "BODYWORK", "ELECTRICAL", "INSPECTION","CAMPAIGNS", "OTHER"],
                    default=["GENERAL_SERVICE"]
                )
                
                when_started = st.text_input("When Issue Started", placeholder="e.g. 2 days ago, on highway...")
            
            with j2:
                notes = st.text_area("Customer Notes / Instructions", placeholder="Additional requests or instructions...")
                recorded_by = st.text_input("Recorded By *", value="Front Desk Admin")
                priority = st.selectbox("Priority Level", ["NORMAL", "LOW", "HIGH", "URGENT"])

            btn_submit = st.form_submit_button("Generate Job Card", type="primary")

            if btn_submit:
                if not complaint or not categories_selected or not recorded_by:
                    st.error("Customer Complaint, at least one Service Category, and Recorded By are required.")
                else:
                    # Format multiple categories into a comma-separated string
                    category_str = ", ".join(categories_selected)

                    job_id = create_job_card(
                        customer_id=st.session_state.selected_customer["customer_id"],
                        vehicle_id=st.session_state.selected_vehicle["vehicle_id"],
                        complaint=complaint,
                        category=category_str,
                        when_started=when_started,
                        notes=notes,
                        recorded_by=recorded_by,
                        diag_fees=0.0,
                        advance=0.0,
                        priority=priority,
                        comm_preference=st.session_state.preferred_communication
                    )

                    if job_id:
                        if uploaded_files:
                            saved_files = save_uploaded_photos(uploaded_files, primary_id=job_id, image_type="VEHICLE_INITIAL")
                        
                        st.session_state.created_job_id = job_id
                        st.rerun()
                    else:
                        st.error("An error occurred while creating the Job Card.")
