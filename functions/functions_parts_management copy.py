import os
import io
from datetime import datetime
import pandas as pd
from database.database_helper import run_query, execute_commit

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

# =============================================================================
# ID GENERATORS
# =============================================================================

def generate_po_id() -> str:
    """Generates sequential Purchase Order ID (e.g. BA-PO-0000001)."""
    query = "SELECT MAX(CAST(SUBSTR(purchase_order_id, 7) AS INTEGER)) as max_id FROM purchase_orders WHERE purchase_order_id LIKE 'BA-PO-%';"
    df = run_query(query)
    
    if not df.empty and pd.notna(df.iloc[0]["max_id"]):
        next_num = int(df.iloc[0]["max_id"]) + 1
    else:
        next_num = 1
        
    return f"BA-PO-{next_num:07d}"


def generate_poi_id() -> str:
    """Generates sequential Purchase Order Item ID (e.g. BA-POI-0000001)."""
    query = "SELECT MAX(CAST(SUBSTR(purchase_order_items_id, 8) AS INTEGER)) as max_id FROM purchase_orders WHERE purchase_order_items_id LIKE 'BA-POI-%';"
    df = run_query(query)
    
    if not df.empty and pd.notna(df.iloc[0]["max_id"]):
        next_num = int(df.iloc[0]["max_id"]) + 1
    else:
        next_num = 1
        
    return f"BA-POI-{next_num:07d}"


# =============================================================================
# FETCH & QUEUE FUNCTIONS
# =============================================================================

def get_queued_parts() -> list[dict]:
    """Fetches parts from parts_history that are pending/queued."""
    query = """
        SELECT 
            ph.parts_history_id,
            ph.name,
            ph.brand,
            ph.tier,
            ph.supplier,
            ph.cost_price,
            ph.selling_price,
            ph.type,
            ph.job_id,
            ph.status,
            ph.created_at,
            c.first_name || ' ' || COALESCE(c.last_name, '') AS customer_name,
            v.registration_number,
            v.make || ' ' || v.model AS vehicle_model,
            v.vin
        FROM parts_history ph
        LEFT JOIN job_cards j ON ph.job_id = j.job_id
        LEFT JOIN customers c ON j.customer_id = c.customer_id
        LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
        WHERE UPPER(ph.status) IN ('PENDING', 'QUEUE')
        ORDER BY ph.created_at DESC
    """
    df = run_query(query)
    return df.to_dict(orient="records") if not df.empty else []


def get_active_suppliers() -> list[str]:
    """Fetches list of available supplier names from the suppliers table."""
    query = "SELECT supplier_name FROM suppliers WHERE supplier_name IS NOT NULL ORDER BY supplier_name ASC"
    df = run_query(query)
    if not df.empty:
        return df["supplier_name"].tolist()
    return ["Standard Auto Parts", "OEM Direct", "Global Motors Depot"]


def get_supplier_details(supplier_name: str) -> dict:
    """Fetches full record of a supplier by name."""
    query = "SELECT * FROM suppliers WHERE supplier_name = ? LIMIT 1"
    df = run_query(query, (supplier_name,))
    return df.iloc[0].to_dict() if not df.empty else {}


def update_part_type(parts_history_id: str, part_type: str) -> bool:
    """Updates sourcing type of a part in parts_history."""
    query = "UPDATE parts_history SET type = ? WHERE parts_history_id = ?"
    return execute_commit(query, (part_type, parts_history_id))


def mark_part_as_delivered_direct(parts_history_id: str) -> bool:
    """Directly updates part status in parts_history to 'delivered' and checks job completion."""
    query = "UPDATE parts_history SET status = 'delivered' WHERE parts_history_id = ?"
    res = execute_commit(query, (parts_history_id,))
    
    ph_df = run_query("SELECT job_id FROM parts_history WHERE parts_history_id = ?", (parts_history_id,))
    if not ph_df.empty:
        job_id = ph_df.iloc[0]["job_id"]
        check_and_update_job_stage(job_id)
        
    return res


# =============================================================================
# PURCHASE ORDER WORKFLOW
# =============================================================================

def add_items_to_po(items_to_order: list[dict], target_po_id: str, supplier_name: str) -> bool:
    """Inserts item rows into a new purchase order."""
    for item in items_to_order:
        part_id = item["parts_history_id"]
        custom_supplier_item_name = item.get("supplier_part_name")

        ph_query = "SELECT * FROM parts_history WHERE parts_history_id = ?"
        ph_df = run_query(ph_query, (part_id,))
        if ph_df.empty:
            continue
            
        part_row = ph_df.iloc[0].to_dict()
        job_id = part_row.get("job_id")
        final_supplier_item_name = custom_supplier_item_name.strip() if custom_supplier_item_name and custom_supplier_item_name.strip() else part_row.get("name")

        est_query = """
            SELECT e.estimate_id, ei.estimate_items_id 
            FROM estimates e
            LEFT JOIN estimate_items ei ON e.estimate_id = ei.estimate_id AND ei.description = ?
            WHERE e.job_id = ? AND e.is_deleted = 0 
            ORDER BY e.version DESC LIMIT 1
        """
        est_df = run_query(est_query, (part_row.get("name"), job_id))
        
        estimate_id = est_df.iloc[0]["estimate_id"] if not est_df.empty and pd.notna(est_df.iloc[0]["estimate_id"]) else None
        estimate_items_id = est_df.iloc[0]["estimate_items_id"] if not est_df.empty and pd.notna(est_df.iloc[0]["estimate_items_id"]) else None

        poi_id = generate_poi_id()

        insert_po = """
            INSERT INTO purchase_orders (
                purchase_order_items_id,
                purchase_order_id,
                job_id,
                estimate_id,
                estimate_items_id,
                name,
                supplier_name,
                brand,
                tier,
                supplier,
                cost_price,
                selling_price,
                order_made_date,
                status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_DATE, 'created')
        """
        execute_commit(insert_po, (
            poi_id,
            target_po_id,
            job_id,
            estimate_id,
            estimate_items_id,
            part_row.get("name"),
            final_supplier_item_name,
            part_row.get("brand"),
            part_row.get("tier"),
            supplier_name,
            part_row.get("cost_price", 0.0),
            part_row.get("selling_price", 0.0)
        ))

        update_ph = "UPDATE parts_history SET supplier = ?, status = 'ordered', type = 'supplier' WHERE parts_history_id = ?"
        execute_commit(update_ph, (supplier_name, part_id))

    return True


def create_purchase_order(items_to_order: list[dict], supplier_name: str) -> str | None:
    """Creates a new Purchase Order batch for selected items."""
    if not items_to_order or not supplier_name:
        return None

    po_id = generate_po_id()
    if add_items_to_po(items_to_order, po_id, supplier_name):
        return po_id
    return None


def get_purchase_orders_by_status(status_list: list[str]) -> list[dict]:
    """Fetches list of Purchase Orders filtered by specific statuses."""
    placeholders = ",".join(["?"] * len(status_list))
    query = f"""
        SELECT 
            po.purchase_order_id,
            po.supplier,
            po.status,
            MIN(po.created_date) as created_date,
            MIN(po.order_made_date) as order_made_date,
            MIN(po.delivery_date) as delivery_date,
            COUNT(po.purchase_order_items_id) as total_items,
            SUM(po.cost_price * COALESCE(ei.quantity, 1)) as total_cost,
            SUM(po.selling_price * COALESCE(ei.quantity, 1)) as total_selling,
            GROUP_CONCAT(DISTINCT po.job_id) as job_ids
        FROM purchase_orders po
        LEFT JOIN estimate_items ei ON (
            (po.estimate_items_id IS NOT NULL AND po.estimate_items_id = ei.estimate_items_id)
            OR (po.estimate_id = ei.estimate_id AND po.name = ei.description)
        )
        WHERE LOWER(po.status) IN ({placeholders})
        GROUP BY po.purchase_order_id
        ORDER BY po.created_date DESC
    """
    df = run_query(query, tuple([s.lower() for s in status_list]))
    return df.to_dict(orient="records") if not df.empty else []


def get_po_items(purchase_order_id: str) -> list[dict]:
    """Fetches items belonging to a specific Purchase Order including unit price and selected tier."""
    query = """
        SELECT 
            po.purchase_order_items_id,
            po.purchase_order_id,
            po.job_id,
            po.estimate_id,
            po.estimate_items_id,
            po.name,
            COALESCE(po.supplier_name, po.name) AS supplier_name,
            COALESCE(ei.quantity, 1) AS quantity,
            COALESCE(
                CASE ei.customer_selected
                    WHEN 1 THEN ei.tier1_unit_price
                    WHEN 2 THEN ei.tier2_unit_price
                    WHEN 3 THEN ei.tier3_unit_price
                    ELSE NULL
                END,
                po.cost_price
            ) AS unit_price,
            COALESCE(ph.tier, po.tier, 'N/A') AS tier,
            po.brand,
            po.supplier,
            po.cost_price,
            po.selling_price,
            po.invoice_number,
            po.created_date,
            po.order_made_date,
            po.delivery_date,
            po.status,
            v.registration_number,
            v.make || ' ' || v.model AS vehicle_model,
            v.vin
        FROM purchase_orders po
        LEFT JOIN estimate_items ei ON (
            (po.estimate_items_id IS NOT NULL AND po.estimate_items_id = ei.estimate_items_id)
            OR (po.estimate_id = ei.estimate_id AND po.name = ei.description)
        )
        LEFT JOIN parts_history ph ON po.job_id = ph.job_id AND po.name = ph.name
        LEFT JOIN job_cards j ON po.job_id = j.job_id
        LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
        WHERE po.purchase_order_id = ?
        GROUP BY po.purchase_order_items_id
    """
    df = run_query(query, (purchase_order_id,))
    return df.to_dict(orient="records") if not df.empty else []


def check_conflicting_approved_pos(purchase_order_id: str) -> list[str]:
    """Checks if any item in this PO was already approved in another PO for the same Job."""
    items = get_po_items(purchase_order_id)
    if not items:
        return []

    item_names = [it["name"] for it in items]
    job_ids = list(set([it["job_id"] for it in items if it.get("job_id")]))

    if not item_names or not job_ids:
        return []

    job_placeholders = ",".join(["?"] * len(job_ids))
    name_placeholders = ",".join(["?"] * len(item_names))

    query = f"""
        SELECT DISTINCT purchase_order_id 
        FROM purchase_orders 
        WHERE job_id IN ({job_placeholders})
          AND purchase_order_id != ? 
          AND status IN ('ordered', 'delivered') 
          AND name IN ({name_placeholders})
    """
    params = job_ids + [purchase_order_id] + item_names
    df = run_query(query, tuple(params))
    return df["purchase_order_id"].tolist() if not df.empty else []


def batch_save_po_items(items_data: list[dict], supplier_name: str) -> tuple[bool, str]:
    """Saves updated details for all items in a PO."""
    for item in items_data:
        poi_id = item["purchase_order_items_id"]
        brand = item.get("brand", "")
        cost_price = float(item.get("cost_price", 0.0))
        selling_price = float(item.get("selling_price", 0.0))
        invoice_number = item.get("invoice_number", "N/A")

        po_update = """
            UPDATE purchase_orders 
            SET brand = ?, supplier = ?, cost_price = ?, selling_price = ?, invoice_number = ?
            WHERE purchase_order_items_id = ?
        """
        execute_commit(po_update, (brand, supplier_name, cost_price, selling_price, invoice_number, poi_id))
    return True, "Item details saved successfully"

def get_current_tracker_version(job_id: str) -> int:
    """Fetches the current version for a given job_id from the additional_trackers table.

    Returns 1 if no tracker record exists for the job card.
    """
    query = "SELECT version FROM additional_trackers WHERE job_id = ?;"
    df = run_query(query, (job_id,))

    if not df.empty and df.iloc[0]["version"] is not None:
        return int(df.iloc[0]["version"])

    return 1



def approve_purchase_order(purchase_order_id: str, items_data: list[dict] = None, supplier_name: str = "") -> tuple[bool, str]:
    """
    Saves item details, updates status to 'delivered' for all items in PO and parts_history.
    """
    
    if items_data:
        batch_save_po_items(items_data, supplier_name)

    items = get_po_items(purchase_order_id)
    invalid_items = [it["name"] for it in items if not it.get("cost_price") or float(it.get("cost_price", 0)) <= 0]
    
    if invalid_items:
        return False, f"Cannot approve PO! Cost price is missing or zero for: {', '.join(invalid_items)}"

    query_po = "UPDATE purchase_orders SET status = 'delivered', order_made_date = CURRENT_DATE, delivery_date = CURRENT_DATE WHERE purchase_order_id = ?"
    execute_commit(query_po, (purchase_order_id,))

    for it in items:
        job_id = it["job_id"]
        item_name = it["name"]
        current_version = get_current_tracker_version(job_id)
        
        ph_update = """
            UPDATE parts_history 
            SET brand = ?, supplier = ?, cost_price = ?, selling_price = ?, invoice_number = ?, status = 'delivered', version = ?
            WHERE job_id = ? AND name = ? AND status != 'delivered'
        """
        execute_commit(ph_update, (
            it.get("brand", ""),
            it.get("supplier", supplier_name),
            it.get("cost_price", 0.0),
            it.get("selling_price", 0.0),
            it.get("invoice_number", "N/A"),
            current_version,
            job_id,
            item_name
        ))

        check_and_update_job_stage(job_id)

    return True, "PO Approved and marked as Delivered!"


def decline_purchase_order(purchase_order_id: str) -> bool:
    """Declines a Purchase Order by setting status = 'cancelled' and reverting parts in parts_history."""
    items = get_po_items(purchase_order_id)
    
    # 1. Update purchase_orders table status to declined
    po_update = "UPDATE purchase_orders SET status = 'cancelled' WHERE purchase_order_id = ?"
    res = execute_commit(po_update, (purchase_order_id,))

    # 2. Revert matching items in parts_history back to QUEUE so they can be re-ordered
    #for it in items:
        #job_id = it.get("job_id")
        #item_name = it.get("name")
        #if job_id and item_name:
         #   ph_revert = "UPDATE parts_history SET status = 'QUEUE' WHERE job_id = ? AND name = ? AND status != 'delivered'"
          #  execute_commit(ph_revert, (job_id, item_name))

    return res


def check_and_update_job_stage(job_id: str):
    """Checks if all items in parts_history for job_id are 'delivered' and updates stage."""
    query = "SELECT COUNT(*) as total, SUM(CASE WHEN status = 'delivered' THEN 1 ELSE 0 END) as delivered FROM parts_history WHERE job_id = ?"
    df = run_query(query, (job_id,))
    if not df.empty:
        total = df.iloc[0]["total"]
        delivered = df.iloc[0]["delivered"] or 0
        if total > 0 and total == delivered:
            update_job = "UPDATE job_cards SET stage = 'READY TO WORK', status = 'WORKSHOP' WHERE job_id = ?"
            execute_commit(update_job, (job_id,))


# =============================================================================
# PDF GENERATOR
# =============================================================================

def generate_po_pdf(purchase_order_id: str) -> bytes:
    """Generates PDF for Purchase Order."""
    items = get_po_items(purchase_order_id)
    if not items:
        return b""

    first_item = items[0]
    supplier_info = get_supplier_details(first_item.get("supplier", ""))

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36
    )
    story = []
    styles = getSampleStyleSheet()

    brand_color = colors.HexColor("#F05A28")
    dark_gray = colors.HexColor("#17191C")

    company_title = ParagraphStyle('CompTitle', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=brand_color)
    company_sub = ParagraphStyle('CompSub', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=12, textColor=colors.HexColor("#555555"))
    po_title = ParagraphStyle('POTitle', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=20, leading=24, textColor=dark_gray, alignment=2)
    meta_text = ParagraphStyle('Meta', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=13, alignment=2)

    header_left = [
        Paragraph("<b>BURKIN AUTO WORKSHOP</b>", company_title),
        Paragraph("123 Workshop Lane, Industrial Estate<br/>Phone: +91 98765 43210 | Email: parts@burkinauto.com", company_sub)
    ]
    header_right = [
        Paragraph("PURCHASE ORDER", po_title),
        Paragraph(f"<b>PO #:</b> {purchase_order_id}<br/><b>Date:</b> {datetime.now().strftime('%d %b %Y')}", meta_text)
    ]

    header_table = Table([[header_left, header_right]], colWidths=[270, 250])
    header_table.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    story.append(header_table)
    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=1.5, color=brand_color, spaceAfter=15))

    sup_addr = f"<b>TO (SUPPLIER):</b><br/><b>{first_item.get('supplier', 'N/A')}</b><br/>"
    if supplier_info:
        sup_addr += f"{supplier_info.get('address') or 'Address N/A'}<br/>Phone: {supplier_info.get('phone_number') or 'N/A'}<br/>Email: {supplier_info.get('email') or 'N/A'}"
    else:
        sup_addr += "Address N/A"

    addr_style = ParagraphStyle('Addr', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=13)
    addr_table = Table([[Paragraph(sup_addr, addr_style)]], colWidths=[520])
    addr_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ('PADDING', (0, 0), (-1, -1), 10),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
    ]))
    story.append(addr_table)
    story.append(Spacer(1, 20))

    table_data = [["#", "Vehicle Model", "VIN", "Part Name", "Selected Tier", "Qty"]]
    cell_style = ParagraphStyle('Cell', parent=styles['Normal'], fontName='Helvetica', fontSize=8.5, leading=11)
    cell_bold = ParagraphStyle('CellB', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8.5, leading=11)
    tier_style = ParagraphStyle('TierCell', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.HexColor("#1E3A8A"))

    for idx, it in enumerate(items, 1):
        supplier_part_name = it.get("supplier_name") or it.get("name", "")
        veh_model = it.get('vehicle_model') or 'N/A'
        selected_tier = str(it.get('tier') or 'N/A').title()
        
        table_data.append([
            Paragraph(str(idx), cell_style),
            Paragraph(veh_model, cell_style),
            Paragraph(it.get("vin") or "N/A", cell_style),
            Paragraph(supplier_part_name, cell_bold),
            Paragraph(selected_tier, tier_style),
            Paragraph(str(it.get("quantity", 1)), cell_style)
        ])

    items_table = Table(table_data, colWidths=[25, 125, 105, 155, 70, 40])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), dark_gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('TOPPADDING', (0, 0), (-1, 0), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 25))

    terms_text = Paragraph(
        "<b>TERMS & CONDITIONS:</b><br/>"
        "1. Please quote Purchase Order Number on all invoices and delivery notes.<br/>"
        "2. Notify immediately if parts cannot be supplied within standard delivery timeframe.<br/>"
        "3. Goods subject to inspection upon delivery.",
        ParagraphStyle('Terms', parent=styles['Normal'], fontName='Helvetica', fontSize=8, leading=11, textColor=colors.HexColor("#64748B"))
    )
    story.append(terms_text)

    doc.build(story)
    return buffer.getvalue()