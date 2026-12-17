from datetime import datetime
import math
from pathlib import Path
import re
import pandas as pd
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

from database.database_helper import (
    execute_commit,
    generate_invoice_id,
    generate_invoice_item_id,
    run_query,
)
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

# Folder outside project root: <parent_of_project>/Files/Invoice/{Draft|Final}
PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXTERNAL_INVOICE_BASE_DIR = PROJECT_ROOT.parent / "Files" / "Invoice"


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


def format_vehicle_full(row: dict) -> str:
    """Formats vehicle details as 'Make, Model, Variant, Year', omitting blank/N/A values."""
    parts = []
    for key in ("make", "model", "variant", "year"):
        cleaned = _clean_text(row.get(key))
        if cleaned:
            parts.append(cleaned)
    if parts:
        return ", ".join(parts)
    fallback = _clean_text(row.get("vehicle_name"))
    return fallback if fallback else "N/A"


def format_part_source_label(part_type: str | None) -> str:
    """Returns a business-friendly label for how a part was sourced."""
    key = _clean_text(part_type).lower()
    mapping = {
        "in stock": "In Stock",
        "in_stock": "In Stock",
        "stock": "In Stock",
        "supplier": "Supplier Order",
        "customer_brought": "Customer Supplied",
        "customer supplied": "Customer Supplied",
        "used": "Used Part",
    }
    if key in mapping:
        return mapping[key]
    return key.replace("_", " ").title() if key else "Standard"


def _get_table_columns(table_name: str) -> set[str]:
    """Returns lowercase column names for a SQLite table."""
    df = run_query(f"PRAGMA table_info({table_name});")
    if df.empty or "name" not in df.columns:
        return set()
    return {str(col).lower() for col in df["name"].tolist()}


def _ensure_invoice_and_payment_tables() -> None:
    """Ensures invoices extra columns and payment_tracking table exist."""
    cols = _get_table_columns("invoices")
    if cols:
        if "version" not in cols:
            execute_commit("ALTER TABLE invoices ADD COLUMN version INTEGER DEFAULT 1;")
        if "payment_status" not in cols:
            execute_commit("ALTER TABLE invoices ADD COLUMN payment_status TEXT DEFAULT 'UNPAID';")

    execute_commit("""
        CREATE TABLE IF NOT EXISTS payment_tracking (
            payment_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id          TEXT NOT NULL,
            invoice_id      TEXT NOT NULL,
            date            TEXT NOT NULL,
            payment_amount  REAL NOT NULL DEFAULT 0.0,
            balance         REAL NOT NULL DEFAULT 0.0,
            status          TEXT NOT NULL DEFAULT 'UNPAID',
            method          TEXT NOT NULL,
            reference       TEXT,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE,
            FOREIGN KEY (invoice_id) REFERENCES invoices (invoice_id) ON DELETE CASCADE
        );
    """)
    execute_commit("CREATE INDEX IF NOT EXISTS idx_payment_tracking_job_id ON payment_tracking(job_id);")
    execute_commit("CREATE INDEX IF NOT EXISTS idx_payment_tracking_invoice_id ON payment_tracking(invoice_id);")


def get_job_invoices(job_id: str) -> list[dict]:
    """Returns all invoices (drafts and final) for a job_id."""
    _ensure_invoice_and_payment_tables()
    query = """
        SELECT
            invoice_id,
            job_id,
            invoice_type,
            COALESCE(version, 1) AS version,
            COALESCE(payment_status, 'UNPAID') AS payment_status,
            subtotal,
            discount_amount,
            tax_rate,
            tax_amount,
            grand_total,
            advance_received,
            balance_due,
            notes,
            created_at,
            updated_at
        FROM invoices
        WHERE job_id = ?
        ORDER BY
            CASE WHEN LOWER(invoice_type) = 'final' THEN 0 ELSE 1 END,
            COALESCE(version, 1) DESC,
            created_at DESC
    """
    df = run_query(query, (job_id,))
    if df.empty:
        return []
    return df.to_dict(orient="records")


def get_invoice_payment_history(invoice_id: str) -> list[dict]:
    """Returns recorded payments for an invoice_id."""
    _ensure_invoice_and_payment_tables()
    df = run_query(
        """
        SELECT
            payment_id,
            job_id,
            invoice_id,
            date,
            payment_amount,
            balance,
            status,
            method,
            reference,
            created_at
        FROM payment_tracking
        WHERE invoice_id = ?
        ORDER BY payment_id DESC
        """,
        (invoice_id,),
    )
    if df.empty:
        return []
    return df.to_dict(orient="records")


def record_invoice_payment(
    job_id: str,
    invoice_id: str,
    payment_entries: list[dict],
    payment_date: str | None = None,
    reference: str = "",
) -> tuple[bool, dict | str]:
    """
    Records one or more payment legs (QR Code, Card Payment, Cash, or split/part payment)
    into `payment_tracking`, updates `invoices.payment_status` and `invoices.balance_due`,
    and if fully paid updates `job_cards` to stage='DELIVERY', status='READY FOR DELIVERY',
    final_invoice_number=invoice_id, and payment_status='PAID'.
    """
    _ensure_invoice_and_payment_tables()
    clean_job_id = _clean_text(job_id)
    clean_inv_id = _clean_text(invoice_id)
    clean_ref = _clean_text(reference)
    tx_date = _clean_text(payment_date) or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if not clean_job_id or not clean_inv_id:
        return False, "Missing Job ID or Invoice ID for payment recording."

    inv_df = run_query(
        """
        SELECT
            invoice_id,
            job_id,
            COALESCE(grand_total, 0.0) AS grand_total,
            COALESCE(advance_received, 0.0) AS advance_received,
            COALESCE(balance_due, 0.0) AS balance_due
        FROM invoices
        WHERE invoice_id = ?;
        """,
        (clean_inv_id,),
    )
    if inv_df.empty:
        return False, f"Invoice {clean_inv_id} not found."

    inv_row = inv_df.iloc[0]
    grand_total = float(inv_row["grand_total"] or 0.0)
    advance_received = float(inv_row["advance_received"] or 0.0)

    # Total payable after advance already received on the job
    target_payable = max(0.0, round(grand_total - advance_received, 2))

    # Sum previously tracked payments for this invoice
    prev_df = run_query(
        "SELECT COALESCE(SUM(COALESCE(payment_amount, 0.0)), 0.0) AS total_paid FROM payment_tracking WHERE invoice_id = ?;",
        (clean_inv_id,),
    )
    previously_paid = float(prev_df.iloc[0]["total_paid"] or 0.0) if not prev_df.empty else 0.0

    valid_entries = [
        {
            "method": _clean_text(e.get("method"), "Cash"),
            "amount": round(float(e.get("amount") or 0.0), 2),
        }
        for e in payment_entries
        if float(e.get("amount") or 0.0) > 0.0
    ]
    if not valid_entries:
        return False, "Enter a payment amount greater than ₹0.00."

    running_paid = previously_paid
    for entry in valid_entries:
        running_paid = round(running_paid + entry["amount"], 2)
        remaining_bal = round(max(0.0, target_payable - running_paid), 2)
        row_status = "PAID" if remaining_bal <= 0.01 else "PARTIAL"

        ok = execute_commit(
            """
            INSERT INTO payment_tracking (
                job_id,
                invoice_id,
                date,
                payment_amount,
                balance,
                status,
                method,
                reference,
                created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
            """,
            (
                clean_job_id,
                clean_inv_id,
                tx_date,
                entry["amount"],
                remaining_bal,
                row_status,
                entry["method"],
                clean_ref,
            ),
        )
        if not ok:
            return False, "Failed to save payment entry in payment_tracking."

    final_balance = round(max(0.0, target_payable - running_paid), 2)
    is_fully_paid = final_balance <= 0.01
    if is_fully_paid:
        final_balance = 0.0
        new_payment_status = "PAID"
    else:
        new_payment_status = "PARTIAL"

    execute_commit(
        """
        UPDATE invoices
        SET payment_status = ?, balance_due = ?, updated_at = CURRENT_TIMESTAMP
        WHERE invoice_id = ?;
        """,
        (new_payment_status, final_balance, clean_inv_id),
    )

    if is_fully_paid:
        execute_commit(
            """
            UPDATE job_cards
            SET
                stage = 'DELIVERY',
                status = 'READY FOR DELIVERY',
                final_invoice_number = ?,
                payment_status = 'PAID'
            WHERE job_id = ?;
            """,
            (clean_inv_id, clean_job_id),
        )
    else:
        execute_commit(
            """
            UPDATE job_cards
            SET payment_status = 'PARTIAL'
            WHERE job_id = ?;
            """,
            (clean_job_id,),
        )

    return True, {
        "invoice_id": clean_inv_id,
        "job_id": clean_job_id,
        "total_paid": running_paid,
        "balance": final_balance,
        "payment_status": new_payment_status,
        "moved_to_delivery": is_fully_paid,
    }


def get_invoice_ready_jobs() -> list[dict]:
    """Fetches jobs from job_cards where stage = 'INVOICE' and status = 'NEW'."""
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
            TRIM(COALESCE(v.make, '') || ' ' || COALESCE(v.model, '')) AS vehicle_name
        FROM job_cards j
        LEFT JOIN customers c ON j.customer_id = c.customer_id
        LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
        WHERE UPPER(TRIM(COALESCE(j.stage, ''))) = 'INVOICE'
          AND UPPER(TRIM(COALESCE(j.status, ''))) = 'NEW'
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
                c.first_name || ' ' || COALESCE(c.last_name, '') AS customer_name,
                c.phone AS customer_phone,
                v.registration_number,
                v.make,
                v.model,
                v.variant,
                v.year,
                v.vin,
                TRIM(COALESCE(v.make, '') || ' ' || COALESCE(v.model, '')) AS vehicle_name
            FROM job_cards j
            LEFT JOIN customers c ON j.customer_id = c.customer_id
            LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
            WHERE UPPER(TRIM(COALESCE(j.stage, ''))) = 'INVOICE'
              AND UPPER(TRIM(COALESCE(j.status, ''))) = 'NEW'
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


def get_delivered_parts_for_job(job_id: str) -> list[dict]:
    """Fetches delivered parts from parts_history for a job_id."""
    query = """
        SELECT
            parts_history_id,
            job_id,
            name,
            COALESCE(cost_price, 0.0) AS cost_price,
            COALESCE(selling_price, 0.0) AS selling_price,
            invoice_number,
            COALESCE(type, 'supplier') AS type,
            status
        FROM parts_history
        WHERE job_id = ?
          AND LOWER(TRIM(COALESCE(status, ''))) = 'delivered'
        ORDER BY ROWID ASC
    """
    df = run_query(query, (job_id,))
    if df.empty:
        return []
    records = df.to_dict(orient="records")
    for rec in records:
        rec["name"] = _clean_text(rec.get("name"), "Unnamed Part")
        rec["invoice_number"] = _clean_text(rec.get("invoice_number"))
        rec["type"] = _clean_text(rec.get("type"), "supplier")
        rec["source_label"] = format_part_source_label(rec["type"])
    return records


def get_estimate_charges_for_job(job_id: str) -> dict:
    """Sums labour_cost and consumables_cost from approved estimates for a given job_id."""
    query = """
        SELECT
            COALESCE(SUM(COALESCE(labour_cost, 0.0)), 0.0) AS total_labour_cost,
            COALESCE(SUM(COALESCE(consumables_cost, 0.0)), 0.0) AS total_consumables_cost,
            COUNT(*) AS estimate_count
        FROM estimates
        WHERE job_id = ?
          AND COALESCE(is_deleted, 0) = 0
          AND LOWER(TRIM(COALESCE(status, ''))) = 'approved'
    """
    df = run_query(query, (job_id,))
    if df.empty:
        return {
            "total_labour_cost": 0.0,
            "total_consumables_cost": 0.0,
            "estimate_count": 0,
        }
    row = df.iloc[0].to_dict()
    return {
        "total_labour_cost": float(row.get("total_labour_cost") or 0.0),
        "total_consumables_cost": float(row.get("total_consumables_cost") or 0.0),
        "estimate_count": int(row.get("estimate_count") or 0),
    }


def get_available_discounts() -> list[dict]:
    """Fetches active discount promotions from the discounts table."""
    cols = _get_table_columns("discounts")
    if not cols or "promo_name" not in cols:
        return []

    pct_col = "percentage_discount" if "percentage_discount" in cols else None
    flat_col = "flat_discount" if "flat_discount" in cols else None
    type_col = next((c for c in ["discount_type", "type"] if c in cols), None)
    val_col = next(
        (c for c in ["discount_value", "value", "amount", "discount_amount", "percentage", "discount_pct"] if c in cols),
        None,
    )

    select_parts = ["promo_name AS promo_name"]
    select_parts.append(f"COALESCE({pct_col}, 0.0) AS percentage_discount" if pct_col else "0.0 AS percentage_discount")
    select_parts.append(f"COALESCE({flat_col}, 0.0) AS flat_discount" if flat_col else "0.0 AS flat_discount")
    select_parts.append(f"{type_col} AS discount_type" if type_col else "NULL AS discount_type")
    select_parts.append(f"COALESCE({val_col}, 0.0) AS discount_value" if val_col else "0.0 AS discount_value")

    where_clause = "WHERE promo_name IS NOT NULL AND TRIM(promo_name) != ''"
    if "start_date" in cols and "end_date" in cols:
        where_clause += (
            " AND (start_date IS NULL OR DATE(start_date) <= DATE('now'))"
            " AND (end_date IS NULL OR DATE(end_date) >= DATE('now'))"
        )

    query = f"SELECT {', '.join(select_parts)} FROM discounts {where_clause} ORDER BY promo_name ASC;"
    try:
        df = run_query(query)
    except Exception:
        return []

    records = []
    for rec in df.to_dict(orient="records"):
        promo = _clean_text(rec.get("promo_name"))
        if not promo:
            continue

        pct_val = float(rec.get("percentage_discount") or 0.0)
        flat_val = float(rec.get("flat_discount") or 0.0)
        raw_type = _clean_text(rec.get("discount_type")).lower()
        explicit_val = float(rec.get("discount_value") or 0.0)

        if pct_val > 0 and flat_val <= 0:
            disc_type, disc_val = "percentage", pct_val
        elif flat_val > 0 and pct_val <= 0:
            disc_type, disc_val = "amount", flat_val
        elif pct_val > 0 and flat_val > 0:
            disc_type, disc_val = "percentage", pct_val
        elif raw_type:
            is_pct = "pct" in raw_type or "percent" in raw_type or "%" in raw_type
            disc_type = "percentage" if is_pct else "amount"
            disc_val = explicit_val
        else:
            disc_type, disc_val = "amount", explicit_val

        records.append(
            {
                "promo_name": promo,
                "discount_type": disc_type,
                "discount_value": disc_val,
            }
        )
    return records


def save_invoice_record(
    job: dict,
    invoice_type: str,
    line_items: list[dict],
    promo_name: str | None,
    discount_type: str,
    discount_value: float,
    discount_amount: float,
    tax_rate: float,
    tax_amount: float,
    subtotal: float,
    grand_total: float,
    advance_received: float,
    balance_due: float,
    notes: str = "",
    payment_status: str = "UNPAID",
) -> tuple[bool, dict | str]:
    """
    - Draft invoices: creates a new version (v1, v2, v3...) each time.
    - Final invoice: only ONE final invoice per job_id; re-generating a final invoice
      overwrites/updates that existing final invoice in place.
    """
    _ensure_invoice_and_payment_tables()
    norm_type = "final" if str(invoice_type).lower() == "final" else "draft"
    job_id = str(job.get("job_id") or "").strip()

    norm_payment = str(payment_status or "UNPAID").upper()
    if norm_payment not in ("UNPAID", "PARTIAL", "PAID"):
        norm_payment = "UNPAID"

    if norm_type == "final":
        existing_final_df = run_query(
            """
            SELECT invoice_id, COALESCE(version, 1) AS version, COALESCE(payment_status, 'UNPAID') AS payment_status
            FROM invoices
            WHERE job_id = ? AND LOWER(TRIM(invoice_type)) = 'final'
            LIMIT 1;
            """,
            (job_id,),
        )
        if not existing_final_df.empty:
            inv_id = str(existing_final_df.iloc[0]["invoice_id"])
            ver_num = int(existing_final_df.iloc[0]["version"] or 1)
            preserved_payment = str(existing_final_df.iloc[0]["payment_status"] or norm_payment).upper()

            update_ok = execute_commit(
                """
                UPDATE invoices
                SET
                    customer_id = ?,
                    vehicle_id = ?,
                    payment_status = ?,
                    promo_name = ?,
                    discount_type = ?,
                    discount_value = ?,
                    discount_amount = ?,
                    tax_rate = ?,
                    tax_amount = ?,
                    subtotal = ?,
                    grand_total = ?,
                    advance_received = ?,
                    balance_due = ?,
                    notes = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE invoice_id = ?;
                """,
                (
                    job.get("customer_id"),
                    job.get("vehicle_id"),
                    preserved_payment,
                    promo_name,
                    discount_type,
                    float(discount_value),
                    float(discount_amount),
                    float(tax_rate),
                    float(tax_amount),
                    float(subtotal),
                    float(grand_total),
                    float(advance_received),
                    float(balance_due),
                    notes,
                    inv_id,
                ),
            )
            if not update_ok:
                return False, "Could not update the final invoice. Please try again."

            execute_commit("DELETE FROM invoice_items WHERE invoice_id = ?;", (inv_id,))
            for item in line_items:
                item_id = generate_invoice_item_id()
                execute_commit(
                    """
                    INSERT INTO invoice_items (
                        invoice_item_id,
                        invoice_id,
                        job_id,
                        item_type,
                        description,
                        part_type,
                        invoice_number,
                        cost_price,
                        selling_price,
                        line_total
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        item_id,
                        inv_id,
                        job_id,
                        item.get("item_type", "part"),
                        item.get("description", ""),
                        item.get("part_type", ""),
                        item.get("invoice_number", ""),
                        float(item.get("cost_price", 0.0)),
                        float(item.get("selling_price", 0.0)),
                        float(item.get("line_total", 0.0)),
                    ),
                )

            execute_commit(
                "UPDATE job_cards SET final_invoice_number = ?, payment_status = ? WHERE job_id = ?;",
                (inv_id, preserved_payment, job_id),
            )
            return True, {
                "invoice_id": inv_id,
                "version": ver_num,
                "payment_status": preserved_payment,
                "overwritten": True,
            }

        next_version = 1
    else:
        ver_df = run_query(
            """
            SELECT COALESCE(MAX(COALESCE(version, 1)), 0) AS max_ver
            FROM invoices
            WHERE job_id = ? AND LOWER(TRIM(invoice_type)) = 'draft';
            """,
            (job_id,),
        )
        next_version = int(ver_df.iloc[0]["max_ver"] or 0) + 1

    inv_id = generate_invoice_id()

    insert_inv = """
        INSERT INTO invoices (
            invoice_id,
            job_id,
            customer_id,
            vehicle_id,
            invoice_type,
            version,
            payment_status,
            promo_name,
            discount_type,
            discount_value,
            discount_amount,
            tax_rate,
            tax_amount,
            subtotal,
            grand_total,
            advance_received,
            balance_due,
            notes,
            created_at,
            updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
    """
    ok = execute_commit(
        insert_inv,
        (
            inv_id,
            job_id,
            job.get("customer_id"),
            job.get("vehicle_id"),
            norm_type,
            next_version,
            norm_payment,
            promo_name,
            discount_type,
            float(discount_value),
            float(discount_amount),
            float(tax_rate),
            float(tax_amount),
            float(subtotal),
            float(grand_total),
            float(advance_received),
            float(balance_due),
            notes,
        ),
    )
    if not ok:
        return False, "Could not save the invoice. Please try again."

    for item in line_items:
        item_id = generate_invoice_item_id()
        execute_commit(
            """
            INSERT INTO invoice_items (
                invoice_item_id,
                invoice_id,
                job_id,
                item_type,
                description,
                part_type,
                invoice_number,
                cost_price,
                selling_price,
                line_total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                item_id,
                inv_id,
                job_id,
                item.get("item_type", "part"),
                item.get("description", ""),
                item.get("part_type", ""),
                item.get("invoice_number", ""),
                float(item.get("cost_price", 0.0)),
                float(item.get("selling_price", 0.0)),
                float(item.get("line_total", 0.0)),
            ),
        )

    if norm_type == "final":
        execute_commit(
            "UPDATE job_cards SET final_invoice_number = ?, payment_status = ? WHERE job_id = ?;",
            (inv_id, norm_payment, job_id),
        )

    return True, {
        "invoice_id": inv_id,
        "version": next_version,
        "payment_status": norm_payment,
        "overwritten": False,
    }


def save_invoice_pdf_to_external_folder(invoice_payload: dict, pdf_bytes: bytes) -> Path:
    """
    Saves the generated invoice PDF to:
    <parent_of_project>/Files/Invoice/Draft/  (for draft invoices)
    <parent_of_project>/Files/Invoice/Final/  (for final invoices)
    """
    inv_type = str(invoice_payload.get("invoice_type", "draft")).lower()
    subfolder = "Final" if inv_type == "final" else "Draft"
    target_dir = EXTERNAL_INVOICE_BASE_DIR / subfolder
    target_dir.mkdir(parents=True, exist_ok=True)

    inv_id = _sanitize_filename(str(invoice_payload.get("invoice_id") or "PENDING"))
    job_id = _sanitize_filename(str(invoice_payload.get("job_id") or "JOB"))
    version = int(invoice_payload.get("version") or 1)
    prefix = "Invoice" if inv_type == "final" else "DraftInvoice"

    filename = f"{prefix}_{inv_id}_{job_id}_v{version}.pdf"
    file_path = target_dir / filename
    file_path.write_bytes(pdf_bytes)
    return file_path


def send_invoice_to_customer_dummy(
    phone: str,
    email: str,
    customer_name: str,
    invoice_id: str,
    job_id: str,
    invoice_type: str,
    grand_total: float,
) -> dict:
    """Dummy handler simulating sending the invoice to the customer."""
    payload = {
        "status": "SENT_DUMMY",
        "channel": "dummy_customer_dispatch",
        "customer_name": _clean_text(customer_name, "Customer"),
        "phone": _clean_text(phone, "N/A"),
        "email": _clean_text(email, "N/A"),
        "invoice_id": invoice_id,
        "job_id": job_id,
        "invoice_type": invoice_type.upper(),
        "grand_total": round(float(grand_total), 2),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    print(f"[DUMMY CUSTOMER INVOICE SEND] {payload}")
    return payload


def generate_invoice_pdf(invoice_payload: dict) -> bytes:
    """Generates a branded Draft or Final Invoice PDF with a subtle version indicator."""
    styles = get_pdf_styles()
    body = []

    inv_type = str(invoice_payload.get("invoice_type", "draft")).lower()
    version = int(invoice_payload.get("version") or 1)
    payment_status = str(invoice_payload.get("payment_status") or "UNPAID").upper()
    doc_title = "DRAFT INVOICE" if inv_type == "draft" else "TAX INVOICE"
    inv_id = invoice_payload.get("invoice_id") or "PENDING"
    job_id = invoice_payload.get("job_id") or "N/A"
    date_str = datetime.now().strftime("%d %b %Y")

    header_table = Table(
        [
            [
                Paragraph(
                    f"<b>{doc_title}</b> "
                    f"<font size='7' color='#777777'>v{version}</font>",
                    styles["title"],
                ),
                Paragraph(
                    f"<b>Invoice #:</b> {inv_id}<br/>"
                    f"<b>Date:</b> {date_str}<br/>"
                    f"<b>Job ID:</b> {job_id}<br/>"
                    f"<b>Type:</b> {inv_type.title()} &nbsp;|&nbsp; "
                    f"<b>Payment:</b> {payment_status}<br/>"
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
        ref_str = " • ".join(ref_parts)
        rows.append(
            [
                Paragraph(str(idx), styles["table_body"]),
                Paragraph(str(it.get("description", "")), styles["table_body"]),
                Paragraph(ref_str, styles["table_body"]),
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

    subtotal = float(invoice_payload.get("subtotal", 0.0))
    discount_amount = float(invoice_payload.get("discount_amount", 0.0))
    tax_rate = float(invoice_payload.get("tax_rate", 0.0))
    tax_amount = float(invoice_payload.get("tax_amount", 0.0))
    grand_total = float(invoice_payload.get("grand_total", 0.0))
    advance_received = float(invoice_payload.get("advance_received", 0.0))
    balance_due = float(invoice_payload.get("balance_due", 0.0))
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
            [Paragraph("<b>BALANCE DUE</b>", styles["section_hdr"]), Paragraph(f"<b>{format_currency_pdf(balance_due)}</b>", styles["section_hdr"])],
        ]
    )

    grand_total_row_idx = 3 if show_tax else 2

    summary_table = Table(summary_rows, colWidths=[380, 160])
    summary_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (0, -1), "RIGHT"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.5, COLOR_GRAPHITE),
                ("BACKGROUND", (0, grand_total_row_idx), (-1, grand_total_row_idx), COLOR_LIGHT_GREY),
                ("BACKGROUND", (0, -1), (-1, -1), COLOR_LIGHT_GREY),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    body.append(summary_table)
    body.append(Spacer(1, 10))

    notes_text = _clean_text(invoice_payload.get("notes"))
    terms_lines = [
        "1. Draft invoices are provisional and subject to final confirmation.",
        "2. Final invoices are payable upon vehicle release unless otherwise agreed.",
    ]
    if notes_text:
        terms_lines.append(f"3. Notes: {notes_text}")

    terms_table = Table(
        [
            [Paragraph("<b>INVOICE NOTES & TERMS</b>", styles["terms_title"])],
            [Paragraph("<br/>".join(terms_lines), styles["terms_body"])],
        ],
        colWidths=[PRINTABLE_WIDTH],
    )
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

    pdf_buffer = build_branded_pdf(body)
    return pdf_buffer.getvalue()