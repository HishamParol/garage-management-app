from datetime import datetime
import math
import os
from pathlib import Path
import re
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.platypus import Image, Paragraph, Spacer, Table, TableStyle

from database.database_helper import execute_commit, run_query
from functions.functions_generate_pdf import (
    COLOR_CHARCOAL,
    COLOR_GRAPHITE,
    COLOR_LIGHT_GREY,
    COLOR_ORANGE,
    COLOR_WHITE,
    FONT_FAMILY,
    PRINTABLE_WIDTH,
    build_branded_pdf,
    format_currency_pdf,
    get_pdf_styles,
)
from functions.functions_invoice import (
    format_part_source_label,
    format_vehicle_full,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXTERNAL_FILES_BASE_DIR = PROJECT_ROOT.parent / "Files"
PAID_SEAL_IMAGE_PATH = os.path.join("static", "paid_seal.png")
SIGNATURE_IMAGE_PATH = os.path.join("static", "authorized_sign.png")


def _clean_text(val, default: str = "") -> str:
    """Converts None, NaN, or literal 'nan'/'none'/'null' into clean text."""
    if val is None:
        return default
    if isinstance(val, float) and math.isnan(val):
        return default
    text = str(val).strip()
    if text.lower() in ("", "nan", "none", "null", "n/a"):
        return default
    return text


def _sanitize_filename(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", name.strip())


def _get_table_columns(table_name: str) -> set[str]:
    """Returns lowercase column names for a SQLite table."""
    df = run_query(f"PRAGMA table_info({table_name});")
    if df.empty or "name" not in df.columns:
        return set()
    return {str(col).lower() for col in df["name"].tolist()}


def _ensure_delivery_columns() -> None:
    """Ensures delivery_date and handover_notes exist on job_cards."""
    cols = _get_table_columns("job_cards")
    if cols:
        if "delivery_date" not in cols:
            execute_commit("ALTER TABLE job_cards ADD COLUMN delivery_date TEXT;")
        if "handover_notes" not in cols:
            execute_commit("ALTER TABLE job_cards ADD COLUMN handover_notes TEXT;")


def get_latest_payment_summary_for_job(job_id: str) -> dict | None:
    """
    Aggregates/selects across payment_tracking rows for a job_id by sorting
    by lowest balance first (and highest payment_id on ties).
    """
    clean_job_id = _clean_text(job_id)
    if not clean_job_id:
        return None

    try:
        df = run_query(
            """
            SELECT
                payment_id,
                job_id,
                invoice_id,
                date,
                COALESCE(payment_amount, 0.0) AS payment_amount,
                COALESCE(balance, 0.0) AS balance,
                COALESCE(status, 'UNPAID') AS status,
                method,
                reference
            FROM payment_tracking
            WHERE TRIM(COALESCE(job_id, '')) = ?
            ORDER BY COALESCE(balance, 0.0) ASC, payment_id DESC
            LIMIT 1;
            """,
            (clean_job_id,),
        )
    except Exception:
        return None

    if df.empty:
        return None
    return df.iloc[0].to_dict()


def get_delivery_eligible_jobs() -> list[dict]:
    """
    Fetches jobs where stage is in ('DELIVERY', 'INVOICE').
    """
    _ensure_delivery_columns()
    query = """
        SELECT
            j.job_id,
            j.customer_id,
            j.vehicle_id,
            j.customer_complaint,
            j.service_category,
            j.stage,
            j.status,
            COALESCE(j.advance_received, 0.0) AS advance_received,
            j.final_invoice_number,
            COALESCE(j.payment_status, 'UNPAID') AS job_payment_status,
            j.delivery_date,
            j.handover_notes,
            c.first_name || ' ' || COALESCE(c.last_name, '') AS customer_name,
            c.phone AS customer_phone,
            c.whatsapp_number AS customer_whatsapp,
            c.email AS customer_email,
            c.address AS customer_address,
            v.registration_number,
            v.make,
            v.model,
            v.variant,
            v.year,
            v.vin,
            v.odometer,
            v.fuel_type,
            TRIM(COALESCE(v.make, '') || ' ' || COALESCE(v.model, '')) AS vehicle_name
        FROM job_cards j
        LEFT JOIN customers c ON j.customer_id = c.customer_id
        LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
        WHERE UPPER(TRIM(COALESCE(j.stage, ''))) IN ('DELIVERY', 'INVOICE')
        ORDER BY j.created_date DESC, j.job_id DESC
    """
    try:
        df = run_query(query)
    except Exception:
        fallback_query = """
            SELECT
                j.job_id,
                j.customer_id,
                j.vehicle_id,
                j.customer_complaint,
                j.service_category,
                j.stage,
                j.status,
                COALESCE(j.advance_received, 0.0) AS advance_received,
                j.final_invoice_number,
                COALESCE(j.payment_status, 'UNPAID') AS job_payment_status,
                j.delivery_date,
                j.handover_notes,
                c.first_name || ' ' || COALESCE(c.last_name, '') AS customer_name,
                c.phone AS customer_phone,
                c.email AS customer_email,
                c.address AS customer_address,
                v.registration_number,
                v.make,
                v.model,
                v.variant,
                v.year,
                v.vin,
                v.odometer,
                v.fuel_type,
                TRIM(COALESCE(v.make, '') || ' ' || COALESCE(v.model, '')) AS vehicle_name
            FROM job_cards j
            LEFT JOIN customers c ON j.customer_id = c.customer_id
            LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
            WHERE UPPER(TRIM(COALESCE(j.stage, ''))) IN ('DELIVERY', 'INVOICE')
            ORDER BY j.job_id DESC
        """
        df = run_query(fallback_query)

    if df.empty:
        return []

    records = df.to_dict(orient="records")
    for rec in records:
        rec["customer_name"] = _clean_text(rec.get("customer_name"), "Customer")
        rec["vehicle_full"] = format_vehicle_full(rec)
    return records


def get_job_invoice_and_items(job_id: str) -> dict | None:
    """
    Fetches the final invoice (or latest invoice if no final exists) and its line items
    for a given job_id, along with payment status details.
    """
    inv_cols = _get_table_columns("invoices")
    ver_expr = "COALESCE(version, 1)" if "version" in inv_cols else "1"
    pay_expr = "COALESCE(payment_status, 'UNPAID')" if "payment_status" in inv_cols else "'UNPAID'"

    inv_df = run_query(
        f"""
        SELECT
            invoice_id,
            job_id,
            invoice_type,
            {ver_expr} AS version,
            {pay_expr} AS payment_status,
            promo_name,
            COALESCE(discount_amount, 0.0) AS discount_amount,
            COALESCE(tax_rate, 0.0) AS tax_rate,
            COALESCE(tax_amount, 0.0) AS tax_amount,
            COALESCE(subtotal, 0.0) AS subtotal,
            COALESCE(grand_total, 0.0) AS grand_total,
            COALESCE(advance_received, 0.0) AS advance_received,
            COALESCE(balance_due, 0.0) AS balance_due,
            notes,
            created_at
        FROM invoices
        WHERE job_id = ?
        ORDER BY
            CASE WHEN LOWER(TRIM(COALESCE(invoice_type, ''))) = 'final' THEN 0 ELSE 1 END,
            {ver_expr} DESC,
            created_at DESC
        LIMIT 1;
        """,
        (job_id,),
    )
    if inv_df.empty:
        return None

    inv = inv_df.iloc[0].to_dict()
    items_df = run_query(
        """
        SELECT
            item_type,
            description,
            part_type,
            invoice_number,
            COALESCE(cost_price, 0.0) AS cost_price,
            COALESCE(selling_price, 0.0) AS selling_price,
            COALESCE(line_total, 0.0) AS line_total
        FROM invoice_items
        WHERE invoice_id = ?
        ORDER BY ROWID ASC;
        """,
        (inv["invoice_id"],),
    )
    inv["items"] = items_df.to_dict(orient="records") if not items_df.empty else []
    inv["is_paid"] = str(inv.get("payment_status") or "").strip().upper() == "PAID"
    return inv


def confirm_job_delivery(job_id: str, handover_notes: str, delivery_date: str | None = None) -> tuple[bool, str]:
    """
    Updates job_cards with delivery_date and handover_notes, and marks the job as
    stage='DELIVERY' and status='DELIVERED'.
    """
    _ensure_delivery_columns()
    clean_job_id = _clean_text(job_id)
    if not clean_job_id:
        return False, "Invalid Job ID."

    clean_notes = _clean_text(handover_notes)
    if not clean_notes:
        return False, "Please enter handover notes before confirming delivery."

    dt_str = _clean_text(delivery_date) or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ok = execute_commit(
        """
        UPDATE job_cards
        SET
            stage = 'DELIVERY',
            status = 'DELIVERED',
            delivery_date = ?,
            handover_notes = ?
        WHERE job_id = ?;
        """,
        (dt_str, clean_notes, clean_job_id),
    )
    if not ok:
        return False, "Failed to update job card delivery details."
    return True, dt_str


def save_delivery_pdf_to_external_folder(category: str, filename: str, pdf_bytes: bytes) -> Path:
    """
    Saves delivery PDFs outside the project root under:
      ../Files/Delivery/Handover/  (for category='handover')
      ../Files/Invoice/Paid/       (for category='paid_invoice')
    Creates directories automatically if they do not exist.
    """
    if category == "paid_invoice":
        target_dir = EXTERNAL_FILES_BASE_DIR / "Invoice" / "Paid"
    else:
        target_dir = EXTERNAL_FILES_BASE_DIR / "Delivery" / "Handover"

    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = _sanitize_filename(filename)
    out_path = target_dir / safe_name
    out_path.write_bytes(pdf_bytes)
    return out_path


def send_delivery_whatsapp_dummy(
    phone: str,
    customer_name: str,
    job_id: str,
    invoice_id: str,
    grand_total: float,
    handover_notes: str,
) -> dict:
    """Dummy WhatsApp dispatch for handover / paid invoice notification."""
    payload = {
        "status": "WHATSAPP_SENT_DUMMY",
        "channel": "whatsapp_dummy",
        "to": _clean_text(phone, "N/A"),
        "customer_name": _clean_text(customer_name, "Customer"),
        "job_id": job_id,
        "invoice_id": invoice_id or "N/A",
        "grand_total": round(float(grand_total), 2),
        "handover_notes": _clean_text(handover_notes, ""),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    print(f"[WHATSAPP DELIVERY DUMMY] {payload}")
    return payload


def _build_paid_seal_and_signature_block(styles: dict) -> Table:
    """
    Builds a flowable block showing the PAID seal (from static/paid_seal.png if present,
    otherwise a drawn stamp box) and authorized signature block (from static/authorized_sign.png
    if present).
    """
    if os.path.exists(PAID_SEAL_IMAGE_PATH):
        try:
            seal_cell = Image(PAID_SEAL_IMAGE_PATH, width=120, height=56)
        except Exception:
            seal_cell = Paragraph("<b>PAID IN FULL</b>", styles["section_hdr"])
    else:
        seal_cell = Paragraph(
            "<font color='#1B7A3E'><b>PAID IN FULL</b></font><br/>"
            "<font size='7.5' color='#1B7A3E'>BURKIN AUTOMOTIVE</font>",
            styles["section_hdr"],
        )

    if os.path.exists(SIGNATURE_IMAGE_PATH):
        try:
            sig_img = Image(SIGNATURE_IMAGE_PATH, width=110, height=34)
            sig_cell = Table(
                [
                    [sig_img],
                    [Paragraph("___________________________<br/><b>Authorized Signatory</b>", styles["meta"])],
                ],
                colWidths=[180],
            )
            sig_cell.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "RIGHT")]))
        except Exception:
            sig_cell = Paragraph(
                "<br/>___________________________<br/><b>Authorized Signatory</b>",
                styles["meta"],
            )
    else:
        sig_cell = Paragraph(
            "<br/>___________________________<br/><b>Authorized Signatory</b>",
            styles["meta"],
        )

    block = Table(
        [[seal_cell, sig_cell]],
        colWidths=[220, 320],
    )
    block.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (0, 0), "LEFT"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#1B7A3E")),
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_LIGHT_GREY),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return block


def draw_paid_watermark_on_canvas(pdf_canvas: canvas.Canvas, doc) -> None:
    """
    Optional ReportLab page callback that draws a subtle tilted PAID stamp
    across the page if you want a classic watermark stamp in addition to the block.
    """
    pdf_canvas.saveState()
    pdf_canvas.setFont(f"{FONT_FAMILY}-Bold", 42)
    pdf_canvas.setFillColor(colors.Color(0.11, 0.48, 0.24, alpha=0.14))
    pdf_canvas.translate(310, 420)
    pdf_canvas.rotate(28)
    pdf_canvas.drawCentredString(0, 0, "PAID IN FULL")
    pdf_canvas.restoreState()


def generate_thank_you_handover_pdf(delivery_payload: dict) -> bytes:
    """Generates a branded Thank You & Vehicle Handover PDF from Burkin Automotive."""
    styles = get_pdf_styles()
    body = []

    job_id = _clean_text(delivery_payload.get("job_id"), "N/A")
    inv_id = _clean_text(delivery_payload.get("invoice_id"), "N/A")
    delivery_dt = _clean_text(delivery_payload.get("delivery_date"), datetime.now().strftime("%d %b %Y %H:%M"))

    header_table = Table(
        [
            [
                Paragraph("<b>VEHICLE HANDOVER & THANK YOU</b>", styles["title"]),
                Paragraph(
                    f"<b>Job ID:</b> {job_id}<br/>"
                    f"<b>Invoice #:</b> {inv_id}<br/>"
                    f"<b>Handover Date:</b> {delivery_dt}",
                    styles["meta"],
                ),
            ]
        ],
        colWidths=[320, 220],
    )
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

    cust_name = _clean_text(delivery_payload.get("customer_name"), "Valued Customer")
    cust_phone = _clean_text(delivery_payload.get("customer_phone"), "N/A")
    cust_email = _clean_text(delivery_payload.get("customer_email"), "N/A")

    veh_full = _clean_text(delivery_payload.get("vehicle_full")) or format_vehicle_full(delivery_payload)
    veh_reg = _clean_text(delivery_payload.get("registration_number"), "N/A")
    veh_vin = _clean_text(delivery_payload.get("vin"), "N/A")
    veh_odo = _clean_text(delivery_payload.get("odometer"), "N/A")

    info_table = Table(
        [
            [
                Paragraph(
                    f"<b>CUSTOMER DETAILS:</b><br/>"
                    f"Name: {cust_name}<br/>"
                    f"Phone: {cust_phone}<br/>"
                    f"Email: {cust_email}",
                    styles["meta"],
                ),
                Paragraph(
                    f"<b>VEHICLE DETAILS:</b><br/>"
                    f"Vehicle: {veh_full}<br/>"
                    f"Reg No: {veh_reg}<br/>"
                    f"VIN: {veh_vin}<br/>"
                    f"Odometer: {veh_odo}",
                    styles["meta"],
                ),
            ]
        ],
        colWidths=[260, 280],
    )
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
    body.append(Spacer(1, 12))

    thank_you_msg = (
        f"Dear <b>{cust_name}</b>,<br/><br/>"
        f"Thank you for trusting <b>Burkin Automotive</b> with your <b>{veh_full}</b> ({veh_reg}). "
        f"Your vehicle has completed service/inspection and final payment settlement, and is now ready for handover."
    )
    ty_box = Table(
        [[Paragraph(thank_you_msg, styles["table_body"])]],
        colWidths=[PRINTABLE_WIDTH],
    )
    ty_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_WHITE),
                ("BOX", (0, 0), (-1, -1), 0.75, COLOR_ORANGE),
                ("PADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    body.append(ty_box)
    body.append(Spacer(1, 12))

    handover_notes = _clean_text(delivery_payload.get("handover_notes"), "Vehicle handed over in satisfactory condition.")
    extra_details = _clean_text(delivery_payload.get("extra_details"))
    grand_total = float(delivery_payload.get("grand_total") or 0.0)

    detail_lines = [
        f"<b>Handover Notes:</b> {handover_notes}",
        f"<b>Settled Invoice Amount:</b> {format_currency_pdf(grand_total)} (PAID)",
    ]
    if extra_details:
        detail_lines.append(f"<b>Additional Handover Details:</b> {extra_details}")

    notes_table = Table(
        [
            [Paragraph("<b>HANDOVER SUMMARY & NOTES</b>", styles["terms_title"])],
            [Paragraph("<br/>".join(detail_lines), styles["terms_body"])],
        ],
        colWidths=[PRINTABLE_WIDTH],
    )
    notes_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_LIGHT_GREY),
                ("BOX", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    body.append(notes_table)

    pdf_buffer = build_branded_pdf(body)
    return pdf_buffer.getvalue()


def generate_paid_invoice_pdf(invoice_payload: dict) -> bytes:
    """Generates a branded Tax Invoice PDF with a prominent PAID seal, signature block, and small version tag."""
    styles = get_pdf_styles()
    body = []

    version = int(invoice_payload.get("version") or 1)
    inv_id = _clean_text(invoice_payload.get("invoice_id"), "PENDING")
    job_id = _clean_text(invoice_payload.get("job_id"), "N/A")
    date_str = datetime.now().strftime("%d %b %Y")

    header_table = Table(
        [
            [
                Paragraph(
                    f"<b>TAX INVOICE</b> <font size='7' color='#777777'>v{version}</font>",
                    styles["title"],
                ),
                Paragraph(
                    f"<b>Invoice #:</b> {inv_id}<br/>"
                    f"<b>Date:</b> {date_str}<br/>"
                    f"<b>Job ID:</b> {job_id}<br/>"
                    f"<b>Status:</b> <font color='#1B7A3E'><b>PAID</b></font><br/>"
                    f"<font size='7' color='#777777'>ver. {version}</font>",
                    styles["meta"],
                ),
            ]
        ],
        colWidths=[320, 220],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ]
        )
    )
    body.append(header_table)
    body.append(Spacer(1, 6))

    seal_banner = Table(
        [[Paragraph("<b>[ PAID IN FULL — PAYMENT RECEIVED ]</b>", styles["section_hdr"])]],
        colWidths=[PRINTABLE_WIDTH],
    )
    seal_banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_LIGHT_GREY),
                ("BOX", (0, 0), (-1, -1), 1.0, COLOR_CHARCOAL),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    body.append(seal_banner)
    body.append(Spacer(1, 10))

    cust_name = _clean_text(invoice_payload.get("customer_name"), "N/A")
    cust_phone = _clean_text(invoice_payload.get("customer_phone"), "N/A")
    cust_addr = _clean_text(invoice_payload.get("customer_address"))
    cust_block = f"<b>CUSTOMER DETAILS:</b><br/>Name: {cust_name}<br/>Phone: {cust_phone}"
    if cust_addr:
        cust_block += f"<br/>Address: {cust_addr}"

    veh_full = _clean_text(invoice_payload.get("vehicle_full")) or format_vehicle_full(invoice_payload)
    veh_reg = _clean_text(invoice_payload.get("registration_number"), "N/A")
    veh_vin = _clean_text(invoice_payload.get("vin"), "N/A")
    veh_block = (
        f"<b>VEHICLE DETAILS:</b><br/>"
        f"Vehicle: {veh_full}<br/>"
        f"Reg No: {veh_reg}<br/>"
        f"VIN: {veh_vin}"
    )

    info_table = Table(
        [[Paragraph(cust_block, styles["meta"]), Paragraph(veh_block, styles["meta"])]],
        colWidths=[260, 280],
    )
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

    items = invoice_payload.get("items", [])
    rows = [
        [
            Paragraph("#", styles["table_header"]),
            Paragraph("Description", styles["table_header"]),
            Paragraph("Details", styles["table_header"]),
            Paragraph("Amount", styles["table_header"]),
        ]
    ]
    for idx, it in enumerate(items, 1):
        source_text = (
            format_part_source_label(it.get("part_type"))
            if it.get("item_type") == "part"
            else str(it.get("item_type", "")).title()
        )
        inv_num = _clean_text(it.get("invoice_number"))
        ref_parts = [p for p in [source_text, f"Ref #{inv_num}" if inv_num else ""] if p]
        rows.append(
            [
                Paragraph(str(idx), styles["table_body"]),
                Paragraph(str(it.get("description", "")), styles["table_body"]),
                Paragraph(" • ".join(ref_parts), styles["table_body"]),
                Paragraph(format_currency_pdf(it.get("line_total", 0.0)), styles["table_body"]),
            ]
        )

    items_table = Table(rows, colWidths=[30, 270, 130, 110])
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_CHARCOAL),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("ALIGN", (-1, 0), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    body.append(items_table)
    body.append(Spacer(1, 10))

    subtotal = float(invoice_payload.get("subtotal") or 0.0)
    discount_amount = float(invoice_payload.get("discount_amount") or 0.0)
    tax_rate = float(invoice_payload.get("tax_rate") or 0.0)
    tax_amount = float(invoice_payload.get("tax_amount") or 0.0)
    grand_total = float(invoice_payload.get("grand_total") or 0.0)
    advance_received = float(invoice_payload.get("advance_received") or 0.0)
    promo_name = _clean_text(invoice_payload.get("promo_name"))
    show_tax = tax_rate > 0.0 and tax_amount > 0.0

    disc_label = f"Discount ({promo_name})" if promo_name else "Discount"
    summary_rows = [
        [Paragraph("<b>Subtotal</b>", styles["table_body"]), Paragraph(format_currency_pdf(subtotal), styles["table_body"])],
        [Paragraph(f"<b>{disc_label}</b>", styles["table_body"]), Paragraph(f"- {format_currency_pdf(discount_amount)}", styles["table_body"])],
    ]
    if show_tax:
        summary_rows.append(
            [
                Paragraph(f"<b>Tax ({tax_rate:.1f}%)</b>", styles["table_body"]),
                Paragraph(f"+ {format_currency_pdf(tax_amount)}", styles["table_body"]),
            ]
        )
    summary_rows.extend(
        [
            [Paragraph("<b>GRAND TOTAL</b>", styles["table_body"]), Paragraph(f"<b>{format_currency_pdf(grand_total)}</b>", styles["table_body"])],
            [Paragraph("<b>Advance Received</b>", styles["table_body"]), Paragraph(f"- {format_currency_pdf(advance_received)}", styles["table_body"])],
            [Paragraph("<b>PAYMENT STATUS</b>", styles["section_hdr"]), Paragraph("<b>PAID</b>", styles["section_hdr"])],
        ]
    )

    summary_table = Table(summary_rows, colWidths=[380, 160])
    summary_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (0, -1), "RIGHT"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                ("BACKGROUND", (0, -1), (-1, -1), COLOR_LIGHT_GREY),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    body.append(summary_table)
    body.append(Spacer(1, 10))
    body.append(_build_paid_seal_and_signature_block(styles))

    pdf_buffer = build_branded_pdf(body)
    return pdf_buffer.getvalue()