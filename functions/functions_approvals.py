import json
from datetime import datetime
from io import BytesIO

from database.database_helper import execute_commit, run_query
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

from functions.functions_generate_pdf import (
    COLOR_CHARCOAL,
    COLOR_GRAPHITE,
    COLOR_LIGHT_GREY,
    COLOR_WHITE,
    PRINTABLE_WIDTH,
    build_branded_pdf,
    format_currency_pdf,
    get_pdf_styles,
)


# =============================================================================
# HELPER FUNCTIONS & SCHEMA CHECK
# =============================================================================

def format_pdf_field(raw_data) -> str:
    """
    Parses JSON array strings or plain strings and converts them
    into a clean, comma-separated human-readable string for PDF generation.
    """
    if not raw_data:
        return "N/A"

    parsed = []
    if isinstance(raw_data, list):
        parsed = raw_data
    elif isinstance(raw_data, str):
        try:
            val = json.loads(raw_data)
            if isinstance(val, list):
                parsed = val
            else:
                parsed = [str(val)]
        except Exception:
            parsed = [item.strip() for item in raw_data.split("\n") if item.strip()]

    if not parsed:
        return "N/A"

    return ", ".join(parsed)


def ensure_parts_history_table():
    """Ensures the parts_history table exists in the database."""
    query = """
    CREATE TABLE IF NOT EXISTS parts_history (
        parts_history_id TEXT PRIMARY KEY,
        name             TEXT NOT NULL,
        brand            TEXT,
        tier             TEXT,
        supplier         TEXT,
        cost_price       REAL DEFAULT 0.0,
        selling_price    REAL DEFAULT 0.0,
        invoice_number   TEXT,
        type             TEXT,
        job_id           TEXT,
        status           TEXT DEFAULT 'Pending',
        created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE SET NULL
    );
    """
    execute_commit(query)


def generate_parts_history_id() -> str:
    """Generates a sequential formatted ID for parts_history (e.g. BA-PH-0000001)."""
    ensure_parts_history_table()
    query = "SELECT MAX(CAST(SUBSTR(parts_history_id, 7) AS INTEGER)) as max_id FROM parts_history WHERE parts_history_id LIKE 'BA-PH-%';"
    df = run_query(query)

    if not df.empty and df.iloc[0]["max_id"] is not None:
        next_num = int(df.iloc[0]["max_id"]) + 1
    else:
        next_num = 1

    return f"BA-PH-{next_num:07d}"


# =============================================================================
# DATA FETCHING FUNCTIONS
# =============================================================================

def get_quotation_created_jobs() -> list[dict]:
    """Fetches jobs with Stage containing 'QUOTATION CREATED' or status 'QUOTE CREATED'."""
    query = """
        WITH latest_estimates AS (
    SELECT
        e.*,
        ROW_NUMBER() OVER (
            PARTITION BY e.job_id
            ORDER BY e.version DESC, e.estimate_id DESC
        ) AS rn
    FROM estimates e
    WHERE e.is_deleted = 0
)
SELECT
    j.job_id,
    j.customer_id,
    j.vehicle_id,
    j.customer_complaint,
    j.service_category,
    j.priority,
    j.stage,
    j.status,
    COALESCE(j.advance_received, 0.0) AS advance_received,

    c.first_name || ' ' || COALESCE(c.last_name, '') AS customer_name,
    c.phone AS customer_phone,

    v.registration_number,
    v.make || ' ' || v.model AS vehicle_model,
    v.vin,
    v.variant,
    v.year,

    e.estimate_id,
    e.version,
    e.number_of_tiers,
    e.tier_1,
    e.tier_2,
    e.tier_3,
    e.labour_cost,
    e.consumables_cost,
    e.discount,
    e.parts_tier1_total,
    e.parts_tier2_total,
    e.parts_tier3_total,
    e.parts_tier1_total_range,
    e.parts_tier2_total_range,
    e.parts_tier3_total_range,
    e.message_tier1,
    e.message_tier2,
    e.message_tier3

FROM job_cards j
JOIN customers c
    ON j.customer_id = c.customer_id
JOIN vehicles v
    ON j.vehicle_id = v.vehicle_id
JOIN latest_estimates e
    ON j.job_id = e.job_id
   AND e.rn = 1

WHERE UPPER(j.stage) LIKE '%QUOTATION CREATED%'

ORDER BY j.created_date DESC;
    """
    df = run_query(query)
    return df.to_dict(orient="records") if not df.empty else []


def get_finding_for_job_version(job_id: str, version: int) -> dict | None:
    """Fetches diagnostic finding for specific job_id and version."""
    query = """
        SELECT finding_id, inspection_notes, diagnosis_done, finding, 
               root_cause, severity, recommendation, technician, version
        FROM findings
        WHERE job_id = ? AND version = ? AND is_deleted = 0
        ORDER BY ROWID DESC LIMIT 1
    """
    df = run_query(query, (job_id, version))
    return df.iloc[0].to_dict() if not df.empty else None


def get_all_findings_up_to_version(job_id: str, max_version: int) -> list[dict]:
    """Fetches all findings for a job card up to the specified version."""
    query = """
        SELECT finding_id, inspection_notes, diagnosis_done, finding, 
               root_cause, severity, recommendation, technician, version
        FROM findings
        WHERE job_id = ? AND version <= ? AND is_deleted = 0
        ORDER BY version ASC
    """
    df = run_query(query, (job_id, max_version))
    return df.to_dict(orient="records") if not df.empty else []


def get_finding_images(finding_id: str) -> list[dict]:
    """Retrieves uploaded images linked to a finding_id."""
    query = "SELECT image_url FROM images WHERE primary_id = ? AND image_type = 'FINDING'"
    df = run_query(query, (finding_id,))
    return df.to_dict(orient="records") if not df.empty else []


def get_estimate_items(estimate_id: str) -> list[dict]:
    """Fetches all items attached to an estimate."""
    query = "SELECT * FROM estimate_items WHERE estimate_id = ?"
    df = run_query(query, (estimate_id,))
    return df.to_dict(orient="records") if not df.empty else []


# =============================================================================
# WORKFLOW & ADVANCE PAYMENT ACTIONS
# =============================================================================

def update_advance_received(job_id: str, advance_amount: float) -> bool:
    """Updates the advance_received column in job_cards table."""
    query = "UPDATE job_cards SET advance_received = ? WHERE job_id = ?"
    return execute_commit(query, (advance_amount, job_id))


def send_whatsapp_quote_dummy(phone: str, customer_name: str, estimate_id: str, job_id: str) -> bool:
    """Dummy WhatsApp dispatcher simulating API payload call."""
    print(f"[WHATSAPP SENT] Target: {phone} | Name: {customer_name} | Job: {job_id} | Estimate: {estimate_id}")
    return True


def update_part_item_tier_selection(estimate_items_id: str, selected_tier: int) -> bool:
    """Updates 'customer_selected' column strictly for a single part item."""
    query = "UPDATE estimate_items SET customer_selected = ? WHERE estimate_items_id = ? AND item_type = 'parts'"
    return execute_commit(query, (selected_tier, estimate_items_id))


def approve_estimate_and_job(job_id: str, estimate_id: str) -> bool:
    items = get_estimate_items(estimate_id)
    parts_items = [item for item in items if item.get("item_type") == "parts"]
    has_parts = len(parts_items) > 0

    if has_parts:
        new_stage = "PARTS ORDERING"
        new_status = "APPROVED"
    else:
        new_stage = "READY TO WORK"
        new_status = "WORKSHOP"

    q1 = "UPDATE job_cards SET stage = ?, status = ? WHERE job_id = ?"
    q2 = "UPDATE estimates SET status = 'approved' WHERE estimate_id = ?"

    s1 = execute_commit(q1, (new_stage, new_status, job_id))
    s2 = execute_commit(q2, (estimate_id,))

    if not (s1 and s2):
        return False

    if has_parts:
        ensure_parts_history_table()

        est_query = "SELECT tier_1, tier_2, tier_3 FROM estimates WHERE estimate_id = ?"
        est_df = run_query(est_query, (estimate_id,))

        tier_names = {1: "Tier 1", 2: "Tier 2", 3: "Tier 3"}
        if not est_df.empty:
            tier_names = {
                1: est_df.iloc[0].get("tier_1") or "Tier 1",
                2: est_df.iloc[0].get("tier_2") or "Tier 2",
                3: est_df.iloc[0].get("tier_3") or "Tier 3",
            }

        for part in parts_items:
            part_name = part.get("description", "Unnamed Part")
            selected_tier_num = part.get("customer_selected", 1) or 1
            tier_label = tier_names.get(selected_tier_num, f"Tier {selected_tier_num}")

            ph_id = generate_parts_history_id()

            insert_part_query = """
                INSERT INTO parts_history (
                    parts_history_id,
                    name,
                    tier,
                    job_id,
                    status
                ) VALUES (?, ?, ?, ?, 'Queue')
            """
            execute_commit(insert_part_query, (ph_id, part_name, tier_label, job_id))

    return True


def disapprove_estimate_and_job(job_id: str, estimate_id: str) -> bool:
    q1 = "UPDATE job_cards SET stage = 'DISAPPROVED', status = 'OPEN' WHERE job_id = ?"
    q2 = "UPDATE estimates SET status = 'rejected' WHERE estimate_id = ?"
    return execute_commit(q1, (job_id,)) and execute_commit(q2, (estimate_id,))


def delete_estimate_and_job(job_id: str, estimate_id: str) -> bool:
    q1 = "UPDATE job_cards SET stage = 'PENDING', status = 'OPEN' WHERE job_id = ?"
    q2 = "UPDATE estimates SET status = 'deleted', is_deleted = 1 WHERE estimate_id = ?"
    return execute_commit(q1, (job_id,)) and execute_commit(q2, (estimate_id,))


# =============================================================================
# ESTIMATE PDF BODY BUILDER (USES SHARED build_branded_pdf)
# =============================================================================

def generate_estimate_pdf(job_data: dict, items: list[dict]) -> BytesIO:
    styles = get_pdf_styles()
    body = []

    current_date_str = datetime.now().strftime("%d %b %Y")
    version = job_data.get("version", 1)
    job_id = job_data["job_id"]
    doc_title = "OFFICIAL ESTIMATE" if version == 1 else f"ADDITIONAL WORK QUOTATION (V{version})"

    # 1. Document Title & Estimate Meta Block (includes Current Date)
    header_data = [
        [
            Paragraph(f"<b>{doc_title}</b>", styles["title"]),
            Paragraph(
                f"<b>Date:</b> {current_date_str}<br/>"
                f"<b>Estimate ID:</b> {job_data['estimate_id']}<br/>"
                f"<b>Version:</b> {version}<br/>"
                f"<b>Job ID:</b> {job_id}",
                styles["meta"],
            ),
        ]
    ]
    header_table = Table(header_data, colWidths=[330, 210])
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ]
        )
    )
    body.append(header_table)
    body.append(Spacer(1, 10))

    # 2. Customer & Vehicle Info (includes VIN, Variant, Year)
    vin_val = job_data.get("vin") or "N/A"
    variant_val = job_data.get("variant") or "N/A"
    year_val = job_data.get("year") if job_data.get("year") is not None else "N/A"

    cust_info = [
        [
            Paragraph(
                f"<b>CUSTOMER DETAILS:</b><br/>"
                f"Name: {job_data['customer_name']}<br/>"
                f"Phone: {job_data['customer_phone']}",
                styles["meta"],
            ),
            Paragraph(
                f"<b>VEHICLE DETAILS:</b><br/>"
                f"Reg No: {job_data['registration_number']}<br/>"
                f"Model: {job_data['vehicle_model']}<br/>"
                f"Variant: {variant_val}  |  Year: {year_val}<br/>"
                f"VIN: {vin_val}",
                styles["meta"],
            ),
        ]
    ]
    info_table = Table(cust_info, colWidths=[250, 290])
    info_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_LIGHT_GREY),
                ("BOX", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                ("PADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    body.append(info_table)
    body.append(Spacer(1, 10))

    # 3. Technical Diagnostic Findings History (each item and detail on its own line)
    if version == 1:
        finding = get_finding_for_job_version(job_id, 1)
        if finding:
            clean_finding = format_pdf_field(finding.get("finding"))
            clean_root_cause = format_pdf_field(finding.get("root_cause"))
            clean_recommendation = format_pdf_field(finding.get("recommendation"))
            severity = finding.get("severity", "N/A")

            f_text = (
                f"<b>INITIAL DIAGNOSTIC FINDINGS</b><br/>"
                f"• <b>Primary Finding:</b> {clean_finding} (Severity: {severity})<br/>"
                f"• <b>Root Cause:</b> {clean_root_cause}<br/>"
                f"• <b>Recommendation:</b> {clean_recommendation}"
            )
            f_table = Table([[Paragraph(f_text, styles["meta"])]], colWidths=[PRINTABLE_WIDTH])
            f_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), COLOR_WHITE),
                        ("BOX", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                        ("PADDING", (0, 0), (-1, -1), 8),
                    ]
                )
            )
            body.append(f_table)
            body.append(Spacer(1, 10))
    else:
        all_findings = get_all_findings_up_to_version(job_id, version)
        f_rows = [[Paragraph("<b>TECHNICAL DIAGNOSTIC FINDINGS HISTORY</b>", styles["section_hdr"])]]

        for idx_f, f in enumerate(all_findings):
            f_ver = f.get("version", 1)
            lbl = "Initial Inspection" if f_ver == 1 else f"Additional Inspection #{f_ver - 1}"

            clean_f = format_pdf_field(f.get("finding"))
            clean_rc = format_pdf_field(f.get("root_cause"))
            clean_rec = format_pdf_field(f.get("recommendation"))
            sev = f.get("severity", "N/A")

            spacer_prefix = "<br/>" if idx_f > 0 else ""
            f_content = (
                f"{spacer_prefix}<b>{lbl}</b><br/>"
                f"• <b>Finding:</b> {clean_f} <i>(Severity: {sev})</i><br/>"
                f"• <b>Root Cause:</b> {clean_rc}<br/>"
                f"• <b>Recommendation:</b> {clean_rec}"
            )
            f_rows.append([Paragraph(f_content, styles["meta"])])

        f_hist_table = Table(f_rows, colWidths=[PRINTABLE_WIDTH])
        f_hist_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), COLOR_LIGHT_GREY),
                    ("BOX", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                    ("PADDING", (0, 0), (-1, -1), 8),
                    ("LINEBELOW", (0, 0), (-1, -2), 0.5, COLOR_LIGHT_GREY),
                ]
            )
        )
        body.append(f_hist_table)
        body.append(Spacer(1, 10))

    # 4. Estimate Items Table (Full 540 pt printable width)
    num_tiers = max(1, min(3, int(job_data.get("number_of_tiers", 3) or 3)))
    t1_lbl = job_data.get("tier_1", "Tier 1")
    t2_lbl = job_data.get("tier_2", "Tier 2")
    t3_lbl = job_data.get("tier_3", "Tier 3")

    qty_width = 45
    tier_col_width = 95
    tier_cols_total = qty_width + (num_tiers * tier_col_width)
    desc_width = PRINTABLE_WIDTH - tier_cols_total

    col_headers = [
        Paragraph("Item / Description", styles["table_header"]),
        Paragraph("Qty", styles["table_header"]),
        Paragraph(f"{t1_lbl} (Rs.)", styles["table_header"]),
    ]
    col_widths = [desc_width, qty_width, tier_col_width]

    if num_tiers >= 2:
        col_headers.append(Paragraph(f"{t2_lbl} (Rs.)", styles["table_header"]))
        col_widths.append(tier_col_width)
    if num_tiers >= 3:
        col_headers.append(Paragraph(f"{t3_lbl} (Rs.)", styles["table_header"]))
        col_widths.append(tier_col_width)

    table_rows = [col_headers]

    parts_items = [item for item in items if item.get("item_type") == "parts"] if items else []
    for item in parts_items:
        desc = item.get("description", "")
        qty = str(item.get("quantity", 1.0))
        t1 = format_currency_pdf(item.get("tier1_unit_price_range") or item.get("tier1_unit_price", 0.0))
        row = [
            Paragraph(desc, styles["table_body"]),
            Paragraph(qty, styles["table_body"]),
            Paragraph(t1, styles["table_body"]),
        ]

        if num_tiers >= 2:
            t2 = format_currency_pdf(item.get("tier2_unit_price_range") or item.get("tier2_unit_price", 0.0))
            row.append(Paragraph(t2, styles["table_body"]))

        if num_tiers >= 3:
            t3 = format_currency_pdf(item.get("tier3_unit_price_range") or item.get("tier3_unit_price", 0.0))
            row.append(Paragraph(t3, styles["table_body"]))

        table_rows.append(row)

    labour_val = format_currency_pdf(job_data.get("labour_cost", 0.0))
    cons_val = format_currency_pdf(job_data.get("consumables_cost", 0.0))

    l_row = [
        Paragraph("Labour Charges", styles["table_body"]),
        Paragraph("1", styles["table_body"]),
        Paragraph(labour_val, styles["table_body"]),
    ]
    c_row = [
        Paragraph("Consumables Charges", styles["table_body"]),
        Paragraph("1", styles["table_body"]),
        Paragraph(cons_val, styles["table_body"]),
    ]

    if num_tiers >= 2:
        l_row.append(Paragraph(labour_val, styles["table_body"]))
        c_row.append(Paragraph(cons_val, styles["table_body"]))
    if num_tiers >= 3:
        l_row.append(Paragraph(labour_val, styles["table_body"]))
        c_row.append(Paragraph(cons_val, styles["table_body"]))

    table_rows.append(l_row)
    table_rows.append(c_row)

    tot_label = "ESTIMATED TOTAL" if version == 1 else "ADDITIONAL ESTIMATED TOTAL"
    tot_row = [
        Paragraph(f"<b>{tot_label}</b>", styles["table_body"]),
        Paragraph("", styles["table_body"]),
        Paragraph(
            f"<b>{format_currency_pdf(job_data.get('parts_tier1_total_range') or job_data.get('parts_tier1_total'))}</b>",
            styles["table_body"],
        ),
    ]
    if num_tiers >= 2:
        tot_row.append(
            Paragraph(
                f"<b>{format_currency_pdf(job_data.get('parts_tier2_total_range') or job_data.get('parts_tier2_total'))}</b>",
                styles["table_body"],
            )
        )
    if num_tiers >= 3:
        tot_row.append(
            Paragraph(
                f"<b>{format_currency_pdf(job_data.get('parts_tier3_total_range') or job_data.get('parts_tier3_total'))}</b>",
                styles["table_body"],
            )
        )

    table_rows.append(tot_row)

    items_table = Table(table_rows, colWidths=col_widths)
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_CHARCOAL),
                ("TEXTCOLOR", (0, 0), (-1, 0), COLOR_WHITE),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                ("PADDING", (0, 0), (-1, -1), 6),
                ("BACKGROUND", (0, -1), (-1, -1), COLOR_LIGHT_GREY),
            ]
        )
    )

    body.append(items_table)
    body.append(Spacer(1, 10))

    # 5. Advance Received Block (Version 1 only)
    if version == 1:
        adv_val = float(job_data.get("advance_received", 0.0))
        if adv_val > 0:
            adv_data = [
                [
                    Paragraph("<b>Advance Received:</b>", styles["table_body"]),
                    Paragraph(f"<b>Rs. {adv_val:,.2f}</b>", styles["table_body"]),
                ]
            ]
            adv_table = Table(adv_data, colWidths=[400, 140])
            adv_table.setStyle(
                TableStyle(
                    [
                        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                        ("BACKGROUND", (0, 0), (-1, -1), COLOR_LIGHT_GREY),
                        ("PADDING", (0, 0), (-1, -1), 6),
                        ("BOX", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                    ]
                )
            )
            body.append(adv_table)
            body.append(Spacer(1, 10))

    # 6. Terms & Conditions Section
    terms_content = [
        [Paragraph("<b>TERMS & CONDITIONS</b>", styles["terms_title"])],
        [
            Paragraph(
                "1. Customer approval is required before work execution or parts ordering begins.<br/>"
                "2. Applicable GST and any discounts will be additional/applied separately as per final billing.<br/>"
                "3. Estimates are valid for 15 days from the date of issue.<br/>"
                "4. Additional defects found during work execution will be quoted separately before proceeding.<br/>"
                "5. Vehicles will be released only upon full clearance of final invoice balance.<br/>"
                "6. Burkin Auto is not responsible for personal items left inside the vehicle.",
                styles["terms_body"],
            )
        ],
    ]
    terms_table = Table(terms_content, colWidths=[PRINTABLE_WIDTH])
    terms_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_WHITE),
                ("BOX", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    body.append(terms_table)
    body.append(Spacer(1, 10))

    # 7. Customer Approval Section
    approval_content = [
        [Paragraph("<b>CUSTOMER APPROVAL</b>", styles["terms_title"])],
        [
            Paragraph(
                "Decision: &nbsp; ☐ Approve &nbsp;&nbsp;&nbsp;&nbsp; ☐ Disapprove &nbsp;&nbsp;&nbsp;&nbsp; ☐ Changes Needed<br/>"
                "Customer Notes / Requested Changes: ___________________________________________________________<br/><br/>"
                "Customer Name: ___________________________ &nbsp;&nbsp; Signature & Date: ___________________________",
                styles["terms_body"],
            )
        ],
    ]
    approval_table = Table(approval_content, colWidths=[PRINTABLE_WIDTH])
    approval_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_LIGHT_GREY),
                ("BOX", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    body.append(approval_table)

    return build_branded_pdf(body)