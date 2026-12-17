import streamlit as st
import pandas as pd
from functions.functions_parts_management import (
    get_queued_parts,
    get_active_suppliers,
    update_part_type,
    mark_part_as_delivered_direct,
    create_purchase_order,
    get_purchase_orders_by_status,
    get_po_items,
    check_conflicting_approved_pos,
    approve_purchase_order,
    decline_purchase_order,
    generate_po_pdf
)

st.set_page_config(page_title="Burkin Auto - Parts Management", layout="wide")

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

# Custom UI Styling (Light Creme Theme & Automotive Orange Accents)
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

        /* Streamlit Modal Dialog Theme Override */
        [data-testid="stModal"] {{
            background-color: {COLOR_CARD_BG} !important;
            border: 1px solid {COLOR_BORDER} !important;
            border-radius: 12px !important;
            color: {COLOR_TEXT} !important;
        }}
        [data-testid="stModal"] p, 
        [data-testid="stModal"] span, 
        [data-testid="stModal"] label, 
        [data-testid="stModal"] div,
        [data-testid="stModal"] h1, 
        [data-testid="stModal"] h2, 
        [data-testid="stModal"] h3 {{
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
            margin-bottom: 1.5rem;
        }}
        
        /* Well-Organized Part Card Box */
        .part-card-container {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-left: 6px solid {COLOR_ACCENT};
            border-radius: 12px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
        }}
        .part-header {{
            font-size: 1.15rem;
            font-weight: 700;
            color: {COLOR_TEXT} !important;
        }}
        
        /* Status Color Card Wrappers */
        .po-card-created {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-left: 6px solid #F59E0B;
            border-radius: 10px;
            padding: 1rem 1.2rem;
            margin-bottom: 1rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
        }}
        .po-card-delivered {{
            background-color: {COLOR_CARD_BG};
            border: 1px solid {COLOR_BORDER};
            border-left: 6px solid #10B981;
            border-radius: 10px;
            padding: 1rem 1.2rem;
            margin-bottom: 1rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
        }}

        /* Badges */
        .badge-code {{
            background-color: {COLOR_CARD_ALT};
            color: {COLOR_TEXT};
            font-family: monospace;
            font-size: 0.82rem;
            font-weight: 600;
            padding: 0.2rem 0.5rem;
            border-radius: 6px;
            border: 1px solid {COLOR_BORDER};
        }}
        .badge-status-created {{
            background-color: {COLOR_CARD_ALT};
            color: #D97706;
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.35rem 0.75rem;
            border-radius: 20px;
            border: 1px solid #F59E0B;
            text-transform: uppercase;
        }}
        .badge-status-delivered {{
            background-color: {COLOR_CARD_ALT};
            color: #059669;
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.35rem 0.75rem;
            border-radius: 20px;
            border: 1px solid #10B981;
            text-transform: uppercase;
        }}
        .badge-tier {{
            background-color: {COLOR_CARD_ALT};
            color: {COLOR_ACCENT};
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.2rem 0.55rem;
            border-radius: 6px;
            border: 1px solid {COLOR_BORDER};
        }}

        .supplier-name-text {{
            font-weight: 600;
            font-style: normal;
            font-family: inherit;
            color: {COLOR_MUTED};
        }}

        .item-ref-card {{
            background-color: {COLOR_CARD_ALT};
            border: 1px solid {COLOR_BORDER};
            border-radius: 8px;
            padding: 0.75rem 1rem;
            margin-bottom: 0.75rem;
        }}

        .meta-label {{
            font-size: 0.78rem;
            color: {COLOR_MUTED};
            font-weight: 500;
            margin-bottom: 2px;
        }}
        .meta-value {{
            font-size: 0.92rem;
            font-weight: 600;
            color: {COLOR_TEXT} !important;
        }}

        /* Prominent Checkbox Styling */
        [data-testid="stCheckbox"] {{
            background-color: {COLOR_CARD_ALT} !important;
            border: 2px solid {COLOR_ACCENT} !important;
            border-radius: 8px !important;
            padding: 0.75rem 1rem !important;
            margin-top: 0.5rem !important;
        }}
        [data-testid="stCheckbox"] label p {{
            color: {COLOR_TEXT} !important;
            font-size: 1rem !important;
            font-weight: 700 !important;
        }}
        [data-testid="stCheckbox"] input[type="checkbox"] {{
            transform: scale(1.4);
            accent-color: {COLOR_ACCENT};
        }}

        /* Streamlit Expander Dark Override */
        [data-testid="stExpander"] {{
            background-color: {COLOR_CARD_BG} !important;
            border: 1px solid {COLOR_BORDER} !important;
            border-radius: 8px !important;
            margin-bottom: 1.5rem !important;
        }}
        [data-testid="stExpander"] details summary span p {{
            color: {COLOR_ACCENT} !important;
            font-weight: 700 !important;
            font-size: 1rem !important;
        }}

        /* Buttons Styling */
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

        /* Download Buttons Styling Override */
        [data-testid="stDownloadButton"] > button {{
            background-color: {COLOR_TEXT} !important;
            color: #FFFFFF !important;
            border: 1px solid {COLOR_TEXT} !important;
            font-weight: 600 !important;
            border-radius: 6px !important;
            width: 100% !important;
        }}
        [data-testid="stDownloadButton"] > button p,
        [data-testid="stDownloadButton"] > button span,
        [data-testid="stDownloadButton"] > button * {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        [data-testid="stDownloadButton"] > button:hover {{
            border-color: {COLOR_ACCENT} !important;
            background-color: {COLOR_ACCENT} !important;
            color: #FFFFFF !important;
        }}
        [data-testid="stDownloadButton"] > button:hover p,
        [data-testid="stDownloadButton"] > button:hover span,
        [data-testid="stDownloadButton"] > button:hover * {{
            color: #FFFFFF !important;
        }}

        /* Form Buttons */
        [data-testid="stForm"] button {{
            background-color: {COLOR_TEXT} !important;
            color: #FFFFFF !important;
            border: 1px solid {COLOR_TEXT} !important;
        }}
        [data-testid="stForm"] button:hover {{
            border-color: {COLOR_ACCENT} !important;
            background-color: {COLOR_ACCENT} !important;
        }}
        [data-testid="stForm"] button[kind="primary"] {{
            background-color: {COLOR_ACCENT} !important;
            color: #FFFFFF !important;
            border: none !important;
        }}
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">📦 Parts Management & Procurement</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Process pending parts, create and manage active POs, and view delivered PO summaries.</div>', unsafe_allow_html=True)

# Streamlit Tabs
tab1, tab2, tab3 = st.tabs(["📋 Queued Parts & Procurement", "📑 Pending / Created POs", "✅ Delivered POs"])

# Modal Dialogs
@st.dialog("⚠️ Confirm Purchase Order Creation")
def confirm_po_dialog(items_list: list[dict], supplier_name: str):
    st.write(f"Are you sure you want to generate a new Purchase Order for **{supplier_name}**?")
    st.write(f"Total Items Selected: **{len(items_list)}**")
    st.markdown("---")
    
    col_confirm, col_cancel = st.columns(2)
    with col_confirm:
        if st.button("✅ Yes, Create PO", type="primary", use_container_width=True):
            po_id = create_purchase_order(items_list, supplier_name)
            if po_id:
                st.session_state.selected_po_items = {}
                st.toast(f"Purchase Order {po_id} created successfully!")
                st.session_state.just_created_po = po_id
                st.rerun()
    with col_cancel:
        if st.button("❌ Cancel", use_container_width=True):
            st.rerun()


@st.dialog("🚫 Confirm Decline / Delete PO")
def confirm_decline_po_dialog(po_id: str):
    st.warning(f"Are you sure you want to decline Purchase Order **{po_id}**?")
    st.write("This will set status to **DECLINED** and revert queued parts back for re-ordering.")
    st.markdown("---")
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("❌ Yes, Decline PO", type="primary", key=f"confirm_dec_btn_{po_id}", use_container_width=True):
            decline_purchase_order(po_id)
            st.session_state.po_declined_toast = po_id
            st.rerun()
    with c2:
        if st.button("Cancel", use_container_width=True):
            st.rerun()


# Dynamic callback to recalculate selling price
def update_selling_price_callback(poi_id: str):
    cost_key = f"c_{poi_id}"
    sell_key = f"s_{poi_id}"
    markup = st.session_state.get("global_markup_pct", 25.0)
    current_cost = st.session_state.get(cost_key, 0.0)
    st.session_state[sell_key] = round(current_cost * (1.0 + markup / 100.0), 2)


# =============================================================================
# TAB 1: QUEUED PARTS & PROCUREMENT
# =============================================================================
with tab1:
    queued_parts = get_queued_parts()
    suppliers_list = get_active_suppliers()

    if not queued_parts:
        st.info("No parts currently in queue awaiting procurement or assignment.")
    else:
        if "selected_po_items" not in st.session_state:
            st.session_state.selected_po_items = {}

        st.markdown(f"### 📋 Queued Parts Ready for Action ({len(queued_parts)})")
        
        for part in queued_parts:
            ph_id = part["parts_history_id"]
            current_type = part.get("type") or "supplier"
            part_name = part["name"]
            part_tier = (part.get("tier") or "N/A").title()

            st.markdown('<div class="part-card-container">', unsafe_allow_html=True)
            
            st.markdown(
                f'<div style="display: flex; justify-content: space-between; align-items: center;">'
                f'  <div class="part-header">🔩 {part_name} &nbsp;'
                f'      <span class="badge-code">{ph_id}</span> &nbsp;'
                f'      <span class="badge-tier">Tier: {part_tier}</span>'
                f'  </div>'
                f'  <div><span class="badge-status-created">{part["status"]}</span></div>'
                f'</div>',
                unsafe_allow_html=True
            )
            st.markdown(f"<hr style='margin: 0.6rem 0 1rem 0; border: none; border-top: 1px solid {COLOR_BORDER};'/>", unsafe_allow_html=True)

            col_meta, col_type, col_action = st.columns([3, 3.5, 3.5])

            with col_meta:
                st.markdown(f'<div class="meta-label">Job ID</div><div class="meta-value"><code>{part["job_id"]}</code></div>', unsafe_allow_html=True)
                st.markdown(f'<div class="meta-label" style="margin-top: 6px;">Customer</div><div class="meta-value">{part.get("customer_name") or "N/A"}</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="meta-label" style="margin-top: 6px;">Vehicle</div><div class="meta-value">{part.get("registration_number") or ""} ({part.get("vehicle_model") or "N/A"})</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="meta-label" style="margin-top: 6px;">VIN</div><div class="meta-value">{part.get("vin") or "N/A"}</div>', unsafe_allow_html=True)

            with col_type:
                type_options = {
                    "supplier": "🏭 Supplier Purchase",
                    "customer_brought": "👤 Customer Brought",
                    "In stock": "🏬 In Stock / Store"
                }
                keys_list = list(type_options.keys())
                default_index = keys_list.index(current_type) if current_type in keys_list else 0

                selected_type_label = st.selectbox(
                    "Sourcing Type:",
                    options=list(type_options.values()),
                    index=default_index,
                    key=f"type_select_{ph_id}"
                )
                
                new_type_key = [k for k, v in type_options.items() if v == selected_type_label][0]
                
                if new_type_key != current_type:
                    update_part_type(ph_id, new_type_key)
                    st.toast(f"Updated type to '{new_type_key}'")
                    st.rerun()

                if new_type_key == "supplier":
                    supplier_item_input = st.text_input(
                        "Supplier Part Name:",
                        value=st.session_state.selected_po_items.get(ph_id, {}).get("supplier_part_name", part_name),
                        key=f"sup_name_in_{ph_id}",
                        placeholder=part_name
                    )

            with col_action:
                st.markdown("<br/>", unsafe_allow_html=True)
                if new_type_key == "customer_brought":
                    if st.button("📦 Customer Delivered", key=f"btn_cust_del_{ph_id}", use_container_width=True):
                        mark_part_as_delivered_direct(ph_id)
                        st.success("Marked as Delivered!")
                        st.rerun()

                elif new_type_key == "In stock":
                    if st.button("✅ Available Now", key=f"btn_avail_{ph_id}", use_container_width=True):
                        mark_part_as_delivered_direct(ph_id)
                        st.success("Marked as Delivered (In Stock)!")
                        st.rerun()

                elif new_type_key == "supplier":
                    is_selected = ph_id in st.session_state.selected_po_items
                    chk = st.checkbox("📥 Include in Purchase Order", value=is_selected, key=f"chk_po_{ph_id}")
                    
                    if chk:
                        st.session_state.selected_po_items[ph_id] = {
                            "parts_history_id": ph_id,
                            "supplier_part_name": supplier_item_input or part_name
                        }
                    elif not chk and is_selected:
                        del st.session_state.selected_po_items[ph_id]

            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("🛒 Batch Purchase Order Action")
        
        selected_dict = st.session_state.selected_po_items
        if not selected_dict:
            st.caption("Select items above using 'Include in Purchase Order' to create a Purchase Order.")
        else:
            st.info(f"Selected **{len(selected_dict)}** item(s) for Purchase Order.")
            
            po_c1, po_c2 = st.columns([3, 2])
            with po_c1:
                chosen_supplier = st.selectbox("Select Supplier:", options=suppliers_list, key="po_supplier_select")
            with po_c2:
                st.markdown("<br/>", unsafe_allow_html=True)
                if st.button("📄 Generate New Purchase Order", type="primary", use_container_width=True):
                    items_list = list(selected_dict.values())
                    confirm_po_dialog(items_list, chosen_supplier)


# =============================================================================
# TAB 2: PENDING / CREATED PURCHASE ORDERS
# =============================================================================
with tab2:
    if "just_created_po" in st.session_state and st.session_state.just_created_po:
        st.success(f"🎉 Purchase Order `{st.session_state.just_created_po}` created! You can download PDF or approve it below.")
        del st.session_state.just_created_po

    if "po_declined_toast" in st.session_state:
        st.error(f"❌ Purchase Order `{st.session_state.po_declined_toast}` has been DECLINED.")
        del st.session_state.po_declined_toast

    col_markup, _ = st.columns([3, 7])
    with col_markup:
        markup_pct = st.number_input(
            "Default Selling Price Markup (%):",
            value=25.0,
            step=1.0,
            min_value=0.0,
            key="global_markup_pct",
            help="Default selling price auto-calculates as: Cost Price + Markup %"
        )

    # Only fetch created and ordered POs for this tab
    pending_pos = get_purchase_orders_by_status(["created", "ordered"])

    if not pending_pos:
        st.info("No active pending or created Purchase Orders right now.")
    else:
        st.markdown(f"### 📑 Active / Created Purchase Orders ({len(pending_pos)})")

        for po in pending_pos:
            po_id = po["purchase_order_id"]
            po_status = po["status"].lower()

            st.markdown(
                f'<div class="po-card-created">'
                f'  <div style="display:flex; justify-content:space-between; align-items:center;">'
                f'    <div><span style="font-size:1.15rem; font-weight:700;">📦 {po_id}</span> &nbsp;|&nbsp; <b>Supplier:</b> {po["supplier"]}</div>'
                f'    <div><span class="badge-status-created">{po_status.upper()}</span></div>'
                f'  </div>'
                f'</div>',
                unsafe_allow_html=True
            )

            with st.expander(f"Edit Costs & Approve {po_id}", expanded=True):
                
                m1, m2, m3, m4 = st.columns(4)
                m1.markdown(f"**Status:** <span class='badge-status-created'>{po_status.upper()}</span>", unsafe_allow_html=True)
                m2.markdown(f"**Total Items:** {po['total_items']}")
                m3.markdown(f"**Associated Jobs:** `{po.get('job_ids') or 'N/A'}`")
                m4.markdown(f"**Est. Total Cost:** ₹{(po['total_cost'] or 0.0):.2f}")

                st.markdown("<br/>", unsafe_allow_html=True)
                
                po_items = get_po_items(po_id)
                current_items_payload = []

                st.markdown("#### 🔩 Order Items & Delivery Entry")

                for item in po_items:
                    poi_id = item["purchase_order_items_id"]
                    supplier_item_name = item.get("supplier_name") or item.get("name", "N/A")
                    selected_tier = str(item.get("tier") or "N/A").title()
                    unit_price_val = float(item.get("unit_price") or 0.0)

                    cost_key = f"c_{poi_id}"
                    sell_key = f"s_{poi_id}"

                    db_cost = float(item.get("cost_price") or 0.0)
                    db_selling = float(item.get("selling_price") or 0.0)

                    if cost_key not in st.session_state:
                        st.session_state[cost_key] = db_cost

                    if sell_key not in st.session_state:
                        if db_selling > 0:
                            st.session_state[sell_key] = db_selling
                        else:
                            st.session_state[sell_key] = round(st.session_state[cost_key] * (1.0 + markup_pct / 100.0), 2)

                    st.markdown(
                        f'<div class="item-ref-card">'
                        f'  <div style="display:flex; justify-content:space-between; align-items:center;">'
                        f'    <div>'
                        f'      <b>Part:</b> <span style="font-size:0.95rem; font-weight:700; color: {COLOR_TEXT};">{item["name"]}</span> &nbsp;'
                        f'      <span class="supplier-name-text">(Supplier Name: {supplier_item_name})</span>'
                        f'    </div>'
                        f'    <div>'
                        f'      <span class="badge-tier">Tier: {selected_tier}</span>'
                        f'    </div>'
                        f'  </div>'
                        f'  <div style="font-size:0.83rem; color:{COLOR_MUTED}; margin-top:6px;">'
                        f'    <b>Qty:</b> {item["quantity"]} &nbsp;|&nbsp; '
                        f'    <b>Vehicle Reg:</b> {item.get("registration_number") or "N/A"} ({item.get("vehicle_model") or "N/A"}) &nbsp;|&nbsp; '
                        f'    <b>VIN:</b> {item.get("vin") or "N/A"}'
                        f'  </div>'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                    
                    ic1, ic2, ic3, ic4 = st.columns([2.5, 2.5, 2.5, 2.5])
                    
                    with ic1:
                        brand_val = st.text_input("Brand (Optional)", value=item.get("brand") or "", key=f"b_{poi_id}")
                    with ic2:
                        cost_val = st.number_input(
                            "Cost (₹)", 
                            key=cost_key, 
                            min_value=0.0,
                            step=100.0,
                            on_change=update_selling_price_callback,
                            args=(poi_id,)
                        )
                        # Reference Unit Price placed below Cost input
                        st.markdown(
                            f'<div style="font-size:0.82rem; color:{COLOR_ACCENT}; font-weight:600; margin-top:4px;">'
                            f'  Ref Unit Price ({selected_tier}): ₹{unit_price_val:.2f}'
                            f'</div>',
                            unsafe_allow_html=True
                        )
                    with ic3:
                        sell_val = st.number_input(f"Selling (₹) [{markup_pct:.0f}%]", key=sell_key, min_value=0.0, step=100.0)
                    with ic4:
                        no_inv = st.checkbox("No Invoice", key=f"chk_no_inv_{poi_id}")
                        inv_val = st.text_input(
                            "Invoice # (Optional)", 
                            value="N/A" if no_inv else (item.get("invoice_number") or ""), 
                            key=f"i_{poi_id}", 
                            disabled=no_inv
                        )

                    current_items_payload.append({
                        "purchase_order_items_id": poi_id,
                        "brand": brand_val,
                        "cost_price": cost_val,
                        "selling_price": sell_val,
                        "invoice_number": "N/A" if no_inv else inv_val
                    })

                    st.markdown(f"<hr style='margin: 1rem 0; border-color: {COLOR_BORDER};'/>", unsafe_allow_html=True)

                st.markdown("<br/>", unsafe_allow_html=True)
                
                # Action Buttons Row
                btn_col1, btn_col2, btn_col3 = st.columns([3, 4, 3])
                
                with btn_col1:
                    pdf_data = generate_po_pdf(po_id)
                    st.download_button(
                        label="📥 Download PO PDF",
                        data=pdf_data,
                        file_name=f"{po_id}.pdf",
                        mime="application/pdf",
                        key=f"dl_pdf_{po_id}",
                        use_container_width=True
                    )

                with btn_col2:
                    conflicts = check_conflicting_approved_pos(po_id)
                    if conflicts:
                        st.warning(f"⚠️ Warning: Items in this PO were already approved in another PO: `{', '.join(conflicts)}`")
                    
                    if st.button("👍 Confirm & Approve PO (Move to Delivered)", key=f"btn_app_{po_id}", type="primary", use_container_width=True):
                        success, msg = approve_purchase_order(po_id, current_items_payload, po["supplier"])
                        if success:
                            st.success(f"Purchase Order `{po_id}` approved and moved to Delivered POs!")
                            st.rerun()
                        else:
                            st.error(f"❌ {msg}")

                with btn_col3:
                    if st.button("❌ Decline / Delete PO", key=f"btn_dec_{po_id}", use_container_width=True):
                        confirm_decline_po_dialog(po_id)


# =============================================================================
# TAB 3: DELIVERED PURCHASE ORDERS & SUMMARY
# =============================================================================
with tab3:
    delivered_pos = get_purchase_orders_by_status(["delivered"])

    if not delivered_pos:
        st.info("No delivered Purchase Orders found.")
    else:
        # High Level KPI Summary
        total_delivered_count = len(delivered_pos)
        total_delivered_cost = sum(p["total_cost"] or 0.0 for p in delivered_pos)
        total_delivered_selling = sum(p["total_selling"] or 0.0 for p in delivered_pos)
        total_items_delivered = sum(p["total_items"] or 0 for p in delivered_pos)

        st.markdown("### 📊 Delivered Purchase Orders Summary")
        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        kpi1.metric("Delivered POs", total_delivered_count)
        kpi2.metric("Total Items Delivered", total_items_delivered)
        kpi3.metric("Total Cost Spent", f"₹{total_delivered_cost:,.2f}")
        kpi4.metric("Total Selling Value", f"₹{total_delivered_selling:,.2f}")

        st.markdown("---")
        st.markdown(f"### 📦 Delivered PO List ({total_delivered_count})")

        for po in delivered_pos:
            po_id = po["purchase_order_id"]
            
            st.markdown(
                f'<div class="po-card-delivered">'
                f'  <div style="display:flex; justify-content:space-between; align-items:center;">'
                f'    <div><span style="font-size:1.15rem; font-weight:700; color: {COLOR_TEXT};">📦 {po_id}</span> &nbsp;|&nbsp; <b>Supplier:</b> {po["supplier"]}</div>'
                f'    <div><span class="badge-status-delivered">DELIVERED</span></div>'
                f'  </div>'
                f'</div>',
                unsafe_allow_html=True
            )

            with st.expander(f"View Summary & Item Details for {po_id}", expanded=False):
                d1, d2, d3, d4 = st.columns(4)
                d1.markdown(f"**Delivery Date:** {po.get('delivery_date') or 'N/A'}")
                d2.markdown(f"**Items Delivered:** {po['total_items']}")
                d3.markdown(f"**Total Cost:** ₹{(po['total_cost'] or 0.0):.2f}")
                d4.markdown(f"**Total Selling:** ₹{(po['total_selling'] or 0.0):.2f}")

                po_items = get_po_items(po_id)
                st.markdown("<br/><b>Delivered Items Breakdown:</b>", unsafe_allow_html=True)
                
                item_rows = []
                for idx, it in enumerate(po_items, 1):
                    item_rows.append({
                        "#": idx,
                        "Part Name": it["name"],
                        "Supplier Name": it.get("supplier_name") or it["name"],
                        "Brand": it.get("brand") or "N/A",
                        "Invoice #": it.get("invoice_number") or "N/A",
                        "Qty": it["quantity"],
                        "Cost Price (₹)": f"₹{float(it.get('cost_price') or 0.0):.2f}",
                        "Selling Price (₹)": f"₹{float(it.get('selling_price') or 0.0):.2f}"
                    })

                st.table(pd.DataFrame(item_rows))

                pdf_data = generate_po_pdf(po_id)
                st.download_button(
                    label="📥 Download Delivered PO PDF",
                    data=pdf_data,
                    file_name=f"{po_id}_delivered.pdf",
                    mime="application/pdf",
                    key=f"dl_del_pdf_{po_id}"
                )
