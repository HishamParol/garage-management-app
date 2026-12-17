import streamlit as st
import pandas as pd
from functions.functions_database_explorer import (
    get_all_tables,
    get_table_schema,
    get_table_data,
    delete_record,
    execute_custom_query,
)
from database.database_helper import (
    execute_commit,
    generate_customer_id,
    generate_job_card_id,
    generate_vehicle_id,
    run_query,
)
st.title("🗄️ Database Explorer")
st.caption("Inspect, modify, and manage table records across the system.")

# 1. Fetch available database tables
tables = get_all_tables()

if not tables:
    st.warning("No tables found in the database. Ensure database schema is initialized.")
    st.stop()

# 2. Table Selection Header
col_select, col_info = st.columns([2, 2])
with col_select:
    selected_table = st.selectbox("📂 Select Database Table", options=tables, index=0)

df_data = get_table_data(selected_table)
df_schema = get_table_schema(selected_table)

with col_info:
    st.write("")
    st.write("")
    st.metric("Total Rows", len(df_data))

st.divider()

# 3. Explorer Feature Tabs
tab_view, tab_add, tab_edit_delete, tab_schema, tab_sql = st.tabs([
    "📊 View Data",
    "➕ Add Record",
    "✏️ Edit / Delete",
    "📐 Table Schema",
    "💻 Custom SQL"
])

# -----------------------------------------------------------------------------
# TAB 1: VIEW DATA
# -----------------------------------------------------------------------------
with tab_view:
    st.subheader(f"Data Records: `{selected_table}`")
    
    # Search filter
    search = st.text_input("🔍 Quick Search Filter", placeholder="Type to filter table rows...")
    if search and not df_data.empty:
        # Filter rows where any cell contains the search string
        mask = df_data.astype(str).apply(lambda row: row.str.contains(search, case=False).any(), axis=1)
        df_filtered = df_data[mask]
    else:
        df_filtered = df_data

    st.dataframe(df_filtered, use_container_width=True, hide_index=True)

# -----------------------------------------------------------------------------
# TAB 2: ADD RECORD
# -----------------------------------------------------------------------------
# Import the new ID generator at the top of pages/database_explorer.py:
# from database.database_helper import generate_customer_id, generate_vehicle_id, execute_commit

with tab_add:
    st.subheader(f"Add New Entry to `{selected_table}`")

    if selected_table == "customers":
        with st.form("add_customer_explorer_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            
            with col1:
                auto_id = generate_customer_id()
                st.text_input("Customer ID (Auto-Generated)", value=auto_id, disabled=True)
                first_name = st.text_input("First Name *")
                last_name = st.text_input("Last Name")
                phone = st.text_input("Phone Number *")
                whatsapp = st.text_input("WhatsApp Number")

            with col2:
                customer_type = st.selectbox(
                    "Customer Type *",
                    options=["INDIVIDUAL", "BUSINESS", "FLEET", "DEALER", "GARAGE", "OTHER"]
                )
                email = st.text_input("Email Address")
                address = st.text_area("Address", height=108)

            submitted = st.form_submit_button("Save Customer Record", type="primary")

            if submitted:
                if not first_name or not phone:
                    st.error("First Name and Phone Number are required fields.")
                else:
                    query = """
                    INSERT INTO customers (
                        customer_id, first_name, last_name, phone,
                        whatsapp_number, email, address, customer_type
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """
                    success = execute_commit(
                        query,
                        (auto_id, first_name, last_name, phone, whatsapp, email, address, customer_type)
                    )
                    if success:
                        st.success(f"Customer registered successfully with ID: **{auto_id}**")
                        st.rerun()
                    else:
                        st.error("Failed to insert customer record.")

    elif selected_table == "vehicles":
        with st.form("add_vehicle_explorer_form", clear_on_submit=True):
            col1, col2 = st.columns(2)

            with col1:
                auto_vh_id = generate_vehicle_id()
                st.text_input("Vehicle ID (Auto-Generated)", value=auto_vh_id, disabled=True)
                reg_num = st.text_input("Registration Number *", placeholder="e.g. ABC-1234")
                make = st.text_input("Make *", placeholder="e.g. Toyota")
                model = st.text_input("Model *", placeholder="e.g. Corolla")
                variant = st.text_input("Variant", placeholder="e.g. 1.8L Executive")

            with col2:
                vin = st.text_input("VIN", placeholder="17-digit vehicle identification number")
                year = st.number_input("Year", min_value=1900, max_value=2030, value=2022, step=1)
                fuel_type = st.selectbox(
                    "Fuel Type",
                    options=["PETROL", "DIESEL", "HYBRID", "ELECTRIC", "LPG", "OTHER"]
                )
                odometer = st.number_input("Odometer (km/mi)", min_value=0, value=0, step=1000)

            submitted_vh = st.form_submit_button("Save Vehicle Record", type="primary")

            if submitted_vh:
                if not reg_num or not make or not model:
                    st.error("Registration Number, Make, and Model are required fields.")
                else:
                    query = """
                    INSERT INTO vehicles (
                        vehicle_id, registration_number, vin, make,
                        model, variant, year, fuel_type, odometer
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """
                    success = execute_commit(
                        query,
                        (auto_vh_id, reg_num, vin, make, model, variant, year, fuel_type, odometer)
                    )
                    if success:
                        st.success(f"Vehicle registered successfully with ID: **{auto_vh_id}**")
                        st.rerun()
                    else:
                        st.error("Failed to insert vehicle record. Registration number must be unique.")
                        
    elif selected_table == "job_cards":
        df_cust = run_query("SELECT customer_id, first_name || ' ' || COALESCE(last_name, '') AS name, phone FROM customers;")
        df_veh = run_query("SELECT vehicle_id, registration_number, make || ' ' || model AS car FROM vehicles;")

        if df_cust.empty or df_veh.empty:
            st.warning("Please ensure at least one Customer and one Vehicle are registered before creating Job Cards.")
        else:
            with st.form("add_job_card_explorer_form", clear_on_submit=True):
                auto_jc_id = generate_job_card_id()
                st.text_input("Job Card ID (Auto-Generated)", value=auto_jc_id, disabled=True)

                c1, c2 = st.columns(2)
                with c1:
                    cust_options = dict(zip(df_cust["customer_id"], df_cust["customer_id"] + " - " + df_cust["name"] + " (" + df_cust["phone"] + ")"))
                    selected_cust_id = st.selectbox("Select Customer *", options=list(cust_options.keys()), format_func=lambda x: cust_options[x])

                    complaint = st.text_area("Customer Complaint *", placeholder="Describe issues reported by customer...")
                    service_cat = st.selectbox("Service Category *", options=["GENERAL_SERVICE", "REPAIR", "DIAGNOSTICS", "BODYWORK", "ELECTRICAL", "INSPECTION", "OTHER"])
                    when_started = st.text_input("When Issue Started", placeholder="e.g. 2 days ago / On highway")
                    cust_notes = st.text_area("Customer Notes", placeholder="Special requests, budget limits...")

                with c2:
                    veh_options = dict(zip(df_veh["vehicle_id"], df_veh["vehicle_id"] + " - " + df_veh["registration_number"] + " (" + df_veh["car"] + ")"))
                    selected_veh_id = st.selectbox("Select Vehicle *", options=list(veh_options.keys()), format_func=lambda x: veh_options[x])

                    priority = st.selectbox("Priority", options=["NORMAL", "LOW", "HIGH", "URGENT"], index=0)
                    diag_fees = st.number_input("Diagnosis Fees ($)", min_value=0.0, value=0.0, step=10.0)
                    advance_rec = st.number_input("Advance Received ($)", min_value=0.0, value=0.0, step=50.0)
                    technicians = st.text_input("Assigned Technicians", placeholder="e.g. John Doe, Alex")

                submitted_jc = st.form_submit_button("Save Job Card", type="primary")

                if submitted_jc:
                    if not complaint or not service_cat:
                        st.error("Customer Complaint and Service Category are required.")
                    else:
                        query = """
                        INSERT INTO job_cards (
                            job_id, customer_id, vehicle_id, customer_complaint,
                            service_category, when_started, customer_notes,
                            diagnosis_fees, advance_received, priority, technicians
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                        """
                        success = execute_commit(
                            query,
                            (auto_jc_id, selected_cust_id, selected_veh_id, complaint,
                             service_cat, when_started, cust_notes, diag_fees, advance_rec, priority, technicians)
                        )
                        if success:
                            st.success(f"Job Card created successfully with ID: **{auto_jc_id}**")
                            st.rerun()
                        else:
                            st.error("Failed to insert Job Card record.")

    else:
        st.info(f"Form generator for `{selected_table}` will activate once its schema is defined.")

# -----------------------------------------------------------------------------
# TAB 3: EDIT / DELETE RECORD
# -----------------------------------------------------------------------------
with tab_edit_delete:
    st.subheader(f"Manage Existing Rows in `{selected_table}`")

    if df_data.empty:
        st.info("No records available to edit or delete.")
    else:
        # Determine primary key column
        pk_cols = df_schema[df_schema["Is PK"] == 1]["Column Name"].tolist()
        pk_col = pk_cols[0] if pk_cols else df_schema["Column Name"].iloc[0]

        record_to_target = st.selectbox(
            f"Select Record by {pk_col}:",
            options=df_data[pk_col].unique()
        )

        selected_row = df_data[df_data[pk_col] == record_to_target].iloc[0]

        st.markdown("#### Selected Record Details")
        st.json(selected_row.to_dict())

        col_del, _ = st.columns([1, 3])
        with col_del:
            if st.button("🚨 Delete Record", type="primary"):
                success, msg = delete_record(selected_table, pk_col, record_to_target)
                if success:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

# -----------------------------------------------------------------------------
# TAB 4: TABLE SCHEMA
# -----------------------------------------------------------------------------
with tab_schema:
    st.subheader(f"Schema Definition for `{selected_table}`")
    st.table(df_schema)

# -----------------------------------------------------------------------------
# TAB 5: CUSTOM SQL QUERY
# -----------------------------------------------------------------------------
with tab_sql:
    st.subheader("Run Custom SQL Query")
    query_input = st.text_area(
        "SQL Query Console:",
        value=f"SELECT * FROM {selected_table} LIMIT 10;",
        height=100
    )

    if st.button("Execute Query", type="primary"):
        if query_input:
            success, result = execute_custom_query(query_input)
            if success:
                st.success("Query executed successfully!")
                if isinstance(result, pd.DataFrame):
                    st.dataframe(result, use_container_width=True)
                else:
                    st.info(str(result))
            else:
                st.error(f"SQL Error: {result}")