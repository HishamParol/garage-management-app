from datetime import datetime
import math
import pandas as pd

from database.database_helper import (
    execute_commit,
    generate_estimate_id,
    generate_estimate_item_id,
    generate_finding_id,
    run_query,
)


def _clean_text(val, default: str = "") -> str:
    if val is None:
        return default
    try:
        if pd.isna(val):
            return default
    except (TypeError, ValueError):
        pass
    if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
        return default
    text = str(val).strip()
    if text.lower() in ("", "nan", "none", "null", "n/a"):
        return default
    return text


def _clean_float(val, default: float = 0.0, min_val: float | None = None) -> float:
    """Converts any value safely to a finite float, replacing None/NaN/inf with default."""
    if val is None:
        result = float(default)
    else:
        try:
            if pd.isna(val):
                result = float(default)
            else:
                parsed = float(val)
                result = float(default) if (math.isnan(parsed) or math.isinf(parsed)) else parsed
        except (TypeError, ValueError):
            result = float(default)

    if min_val is not None and result < min_val:
        result = float(min_val)
    return round(result, 2)


def _get_table_columns(table_name: str) -> set[str]:
    df = run_query(f"PRAGMA table_info({table_name});")
    if df.empty or "name" not in df.columns:
        return set()
    return {str(col).lower() for col in df["name"].tolist()}


def _get_job_active_version(job_id: str) -> int:
    try:
        df = run_query("SELECT MAX(version) AS max_v FROM additional_trackers WHERE job_id = ?;", (job_id,))
        if not df.empty and df.iloc[0]["max_v"] is not None and not pd.isna(df.iloc[0]["max_v"]):
            return max(1, int(df.iloc[0]["max_v"]))
    except Exception:
        pass
    return 1


def _sanitize_parts(parts: list[dict] | None) -> list[dict]:
    """Validates and normalizes campaign part rows so no NaN/None numbers enter the DB."""
    cleaned: list[dict] = []
    for p in parts or []:
        if not isinstance(p, dict):
            continue
        p_name = _clean_text(p.get("part_name"))
        if not p_name:
            continue
        qty = _clean_float(p.get("quantity"), default=1.0, min_val=0.1)
        unit_price = _clean_float(p.get("unit_price"), default=0.0, min_val=0.0)
        cleaned.append(
            {
                "part_name": p_name,
                "quantity": qty,
                "unit_price": unit_price,
                "line_total": round(qty * unit_price, 2),
                "notes": _clean_text(p.get("notes")),
            }
        )
    return cleaned


def _compute_campaign_discount(
    disc_type: str,
    disc_val: float,
    parts_tier1_total: float,
    labour_cost: float,
    consumables_cost: float,
) -> float:
    base_for_disc = (
        _clean_float(parts_tier1_total, 0.0, 0.0)
        + _clean_float(labour_cost, 0.0, 0.0)
        + _clean_float(consumables_cost, 0.0, 0.0)
    )
    if _clean_text(disc_type).lower() == "percentage":
        return round(base_for_disc * (_clean_float(disc_val, 0.0, 0.0) / 100.0), 2)
    return _clean_float(disc_val, 0.0, 0.0)


def ensure_campaign_tables() -> None:
    execute_commit("""
        CREATE TABLE IF NOT EXISTS campaigns (
            campaign_id       TEXT PRIMARY KEY,
            campaign_name     TEXT NOT NULL,
            services_included TEXT,
            terms             TEXT,
            valid_from        DATE,
            valid_until       DATE,
            labour_cost       REAL DEFAULT 0.0,
            consumables_cost  REAL DEFAULT 0.0,
            discount_type     TEXT DEFAULT 'amount' CHECK(discount_type IN ('amount', 'percentage')),
            discount_value    REAL DEFAULT 0.0,
            is_deleted        INTEGER DEFAULT 0 CHECK(is_deleted IN (0, 1)),
            created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    execute_commit("CREATE INDEX IF NOT EXISTS idx_campaigns_name ON campaigns(campaign_name);")

    execute_commit("""
        CREATE TABLE IF NOT EXISTS campaign_parts (
            campaign_part_id TEXT PRIMARY KEY,
            campaign_id      TEXT NOT NULL,
            part_name        TEXT NOT NULL,
            quantity         REAL DEFAULT 1.0,
            unit_price       REAL DEFAULT 0.0,
            notes            TEXT,
            FOREIGN KEY (campaign_id) REFERENCES campaigns (campaign_id) ON DELETE CASCADE
        );
    """)
    execute_commit("CREATE INDEX IF NOT EXISTS idx_campaign_parts_campaign_id ON campaign_parts(campaign_id);")


def get_technicians_list() -> list[str]:
    """Fetches active technician/staff names from employees if available."""
    emp_cols = _get_table_columns("employees")
    if not emp_cols or "first_name" not in emp_cols:
        return []
    active_filter = "WHERE COALESCE(active, 1) = 1" if "active" in emp_cols else ""
    try:
        df = run_query(
            f"""
            SELECT TRIM(COALESCE(first_name, '') || ' ' || COALESCE(last_name, '')) AS full_name
            FROM employees
            {active_filter}
            ORDER BY full_name ASC;
            """
        )
    except Exception:
        return []
    if df.empty:
        return []
    names = [_clean_text(n) for n in df["full_name"].tolist()]
    return [n for n in names if n]


def get_campaigns(include_deleted: bool = False) -> list[dict]:
    ensure_campaign_tables()
    where_clause = "" if include_deleted else "WHERE COALESCE(is_deleted, 0) = 0"
    df = run_query(
        f"""
        SELECT
            campaign_id,
            campaign_name,
            COALESCE(services_included, '') AS services_included,
            COALESCE(terms, '') AS terms,
            valid_from,
            valid_until,
            COALESCE(labour_cost, 0.0) AS labour_cost,
            COALESCE(consumables_cost, 0.0) AS consumables_cost,
            COALESCE(discount_type, 'amount') AS discount_type,
            COALESCE(discount_value, 0.0) AS discount_value,
            COALESCE(is_deleted, 0) AS is_deleted,
            created_at,
            updated_at
        FROM campaigns
        {where_clause}
        ORDER BY created_at DESC, campaign_id DESC;
        """
    )
    if df.empty:
        return []
    records = df.to_dict(orient="records")
    for r in records:
        r["campaign_name"] = _clean_text(r.get("campaign_name"), "Unnamed Campaign")
        r["services_included"] = _clean_text(r.get("services_included"))
        r["terms"] = _clean_text(r.get("terms"))
        r["valid_from"] = _clean_text(r.get("valid_from")) or None
        r["valid_until"] = _clean_text(r.get("valid_until")) or None
        r["labour_cost"] = _clean_float(r.get("labour_cost"), 0.0, 0.0)
        r["consumables_cost"] = _clean_float(r.get("consumables_cost"), 0.0, 0.0)
        r["discount_type"] = "percentage" if _clean_text(r.get("discount_type")) == "percentage" else "amount"
        r["discount_value"] = _clean_float(r.get("discount_value"), 0.0, 0.0)
        r["is_deleted"] = 1 if int(_clean_float(r.get("is_deleted"), 0.0)) == 1 else 0
    return records


def get_campaign_parts(campaign_id: str) -> list[dict]:
    ensure_campaign_tables()
    clean_id = _clean_text(campaign_id)
    if not clean_id:
        return []
    df = run_query(
        """
        SELECT
            campaign_part_id,
            campaign_id,
            part_name,
            COALESCE(quantity, 1.0) AS quantity,
            COALESCE(unit_price, 0.0) AS unit_price,
            COALESCE(quantity, 1.0) * COALESCE(unit_price, 0.0) AS line_total,
            COALESCE(notes, '') AS notes
        FROM campaign_parts
        WHERE campaign_id = ?
        ORDER BY ROWID ASC;
        """,
        (clean_id,),
    )
    if df.empty:
        return []
    records = df.to_dict(orient="records")
    for r in records:
        r["part_name"] = _clean_text(r.get("part_name"), "Part")
        r["quantity"] = _clean_float(r.get("quantity"), 1.0, 0.1)
        r["unit_price"] = _clean_float(r.get("unit_price"), 0.0, 0.0)
        r["line_total"] = round(r["quantity"] * r["unit_price"], 2)
        r["notes"] = _clean_text(r.get("notes"))
    return records


def _insert_campaign_parts(campaign_id: str, stamp: str, parts: list[dict]) -> None:
    sanitized = _sanitize_parts(parts)
    for idx, p in enumerate(sanitized):
        part_id = f"BA-CPT-{stamp[-10:]}-{idx + 1}"
        execute_commit(
            """
            INSERT INTO campaign_parts (
                campaign_part_id,
                campaign_id,
                part_name,
                quantity,
                unit_price,
                notes
            ) VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                part_id,
                campaign_id,
                p["part_name"],
                p["quantity"],
                p["unit_price"],
                p["notes"],
            ),
        )


def create_campaign(
    campaign_name: str,
    services_included: str,
    terms: str,
    valid_from: str | None,
    valid_until: str | None,
    labour_cost: float,
    consumables_cost: float,
    discount_type: str,
    discount_value: float,
    parts: list[dict],
    is_deleted: int = 0,
) -> tuple[bool, str]:
    """Validates and creates a new campaign in `campaigns` and its parts in `campaign_parts`."""
    ensure_campaign_tables()
    clean_name = _clean_text(campaign_name)
    if not clean_name:
        return False, "Campaign name is required."

    norm_disc_type = "percentage" if _clean_text(discount_type).lower() == "percentage" else "amount"
    clean_labour = _clean_float(labour_cost, default=0.0, min_val=0.0)
    clean_cons = _clean_float(consumables_cost, default=0.0, min_val=0.0)
    clean_disc_val = _clean_float(discount_value, default=0.0, min_val=0.0)
    if norm_disc_type == "percentage" and clean_disc_val > 100.0:
        return False, "Percentage discount cannot exceed 100%."

    clean_deleted = 1 if int(_clean_float(is_deleted, 0.0)) == 1 else 0
    stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    campaign_id = f"BA-CMP-{stamp[-12:]}"

    ok = execute_commit(
        """
        INSERT INTO campaigns (
            campaign_id,
            campaign_name,
            services_included,
            terms,
            valid_from,
            valid_until,
            labour_cost,
            consumables_cost,
            discount_type,
            discount_value,
            is_deleted,
            created_at,
            updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """,
        (
            campaign_id,
            clean_name,
            _clean_text(services_included),
            _clean_text(terms),
            _clean_text(valid_from) or None,
            _clean_text(valid_until) or None,
            clean_labour,
            clean_cons,
            norm_disc_type,
            clean_disc_val,
            clean_deleted,
        ),
    )
    if not ok:
        return False, "Failed to save campaign."

    _insert_campaign_parts(campaign_id, stamp, parts)
    return True, campaign_id


def update_campaign(
    campaign_id: str,
    campaign_name: str,
    services_included: str,
    terms: str,
    valid_from: str | None,
    valid_until: str | None,
    labour_cost: float,
    consumables_cost: float,
    discount_type: str,
    discount_value: float,
    parts: list[dict],
    is_deleted: int = 0,
) -> tuple[bool, str]:
    """Updates an existing campaign and replaces its `campaign_parts` rows cleanly."""
    ensure_campaign_tables()
    clean_id = _clean_text(campaign_id)
    clean_name = _clean_text(campaign_name)
    if not clean_id:
        return False, "Invalid campaign ID."
    if not clean_name:
        return False, "Campaign name is required."

    norm_disc_type = "percentage" if _clean_text(discount_type).lower() == "percentage" else "amount"
    clean_labour = _clean_float(labour_cost, default=0.0, min_val=0.0)
    clean_cons = _clean_float(consumables_cost, default=0.0, min_val=0.0)
    clean_disc_val = _clean_float(discount_value, default=0.0, min_val=0.0)
    if norm_disc_type == "percentage" and clean_disc_val > 100.0:
        return False, "Percentage discount cannot exceed 100%."

    clean_deleted = 1 if int(_clean_float(is_deleted, 0.0)) == 1 else 0

    ok = execute_commit(
        """
        UPDATE campaigns
        SET campaign_name = ?,
            services_included = ?,
            terms = ?,
            valid_from = ?,
            valid_until = ?,
            labour_cost = ?,
            consumables_cost = ?,
            discount_type = ?,
            discount_value = ?,
            is_deleted = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE campaign_id = ?;
        """,
        (
            clean_name,
            _clean_text(services_included),
            _clean_text(terms),
            _clean_text(valid_from) or None,
            _clean_text(valid_until) or None,
            clean_labour,
            clean_cons,
            norm_disc_type,
            clean_disc_val,
            clean_deleted,
            clean_id,
        ),
    )
    if not ok:
        return False, "Failed to update campaign."

    execute_commit("DELETE FROM campaign_parts WHERE campaign_id = ?;", (clean_id,))
    stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    _insert_campaign_parts(clean_id, stamp, parts)
    return True, f"Updated campaign '{clean_name}' ({clean_id})."


def set_campaign_deleted(campaign_id: str, is_deleted: int) -> tuple[bool, str]:
    ensure_campaign_tables()
    clean_id = _clean_text(campaign_id)
    if not clean_id:
        return False, "Invalid campaign ID."
    flag = 1 if int(_clean_float(is_deleted, 0.0)) == 1 else 0
    ok = execute_commit(
        "UPDATE campaigns SET is_deleted = ?, updated_at = CURRENT_TIMESTAMP WHERE campaign_id = ?;",
        (flag, clean_id),
    )
    if not ok:
        return False, "Could not update campaign status."
    return True, "Updated campaign."


def get_eligible_jobs_for_campaign() -> list[dict]:
    """Fetches jobs from job_cards where UPPER(j.status) IN ('OPEN', 'ADDITIONAL WORK')."""
    query = """
        SELECT
            j.job_id,
            j.customer_id,
            j.vehicle_id,
            j.customer_complaint,
            j.service_category,
            j.stage,
            j.status,
            TRIM(COALESCE(c.first_name, '') || ' ' || COALESCE(c.last_name, '')) AS customer_name,
            c.phone AS customer_phone,
            v.registration_number,
            TRIM(COALESCE(v.make, '') || ' ' || COALESCE(v.model, '') || ' ' || COALESCE(v.variant, '')) AS vehicle_name
        FROM job_cards j
        LEFT JOIN customers c ON j.customer_id = c.customer_id
        LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
        WHERE UPPER(TRIM(COALESCE(j.status, ''))) IN ('OPEN', 'ADDITIONAL WORK')
        ORDER BY j.created_date DESC, j.job_id DESC;
    """
    try:
        df = run_query(query)
    except Exception:
        df = run_query(
            """
            SELECT
                j.job_id,
                j.customer_id,
                j.vehicle_id,
                j.customer_complaint,
                j.service_category,
                j.stage,
                j.status,
                TRIM(COALESCE(c.first_name, '') || ' ' || COALESCE(c.last_name, '')) AS customer_name,
                c.phone AS customer_phone,
                v.registration_number,
                TRIM(COALESCE(v.make, '') || ' ' || COALESCE(v.model, '')) AS vehicle_name
            FROM job_cards j
            LEFT JOIN customers c ON j.customer_id = c.customer_id
            LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
            WHERE UPPER(TRIM(COALESCE(j.status, ''))) IN ('OPEN', 'ADDITIONAL WORK')
            ORDER BY j.job_id DESC;
            """
        )

    if df.empty:
        return []
    records = df.to_dict(orient="records")
    for r in records:
        r["customer_name"] = _clean_text(r.get("customer_name"), "Customer")
        r["vehicle_name"] = _clean_text(r.get("vehicle_name"), "Vehicle")
    return records


def assign_campaign_to_job(
    job_id: str,
    campaign: dict,
    technician: str,
) -> tuple[bool, str]:
    """
    Assigns a campaign to a job using single-tier selection per item (Tier 1, customer_selected = 1).
    Overwrites if the exact same campaign is reassigned to the job; allows multiple distinct campaigns
    on the same job. Sanitizes all numeric fields so None/NaN never enter estimates or estimate_items.
    """
    ensure_campaign_tables()
    clean_job_id = _clean_text(job_id)
    clean_tech = _clean_text(technician)
    if not clean_job_id:
        return False, "Please select a job card."
    if not clean_tech:
        return False, "Please enter or select the technician assigning this campaign."
    if not campaign or not campaign.get("campaign_id"):
        return False, "Please select a valid campaign."

    campaign_id = _clean_text(campaign.get("campaign_id"))
    campaign_name = _clean_text(campaign.get("campaign_name"), "Campaign")
    version = _get_job_active_version(clean_job_id)

    labour_cost = _clean_float(campaign.get("labour_cost"), default=0.0, min_val=0.0)
    consumables_cost = _clean_float(campaign.get("consumables_cost"), default=0.0, min_val=0.0)
    disc_type = "percentage" if _clean_text(campaign.get("discount_type")).lower() == "percentage" else "amount"
    disc_val = _clean_float(campaign.get("discount_value"), default=0.0, min_val=0.0)

    valid_parts = _sanitize_parts(get_campaign_parts(campaign_id))
    has_parts = len(valid_parts) > 0
    parts_tier1_total = (
        round(sum(p["quantity"] * p["unit_price"] for p in valid_parts), 2)
        if has_parts
        else 0.0
    )
    applied_discount = _compute_campaign_discount(
        disc_type=disc_type,
        disc_val=disc_val,
        parts_tier1_total=parts_tier1_total,
        labour_cost=labour_cost,
        consumables_cost=consumables_cost,
    )

    est_cols = _get_table_columns("estimates")
    item_cols = _get_table_columns("estimate_items")

    # 1. Check if this exact same campaign was already assigned to this job & version -> overwrite it
    prev_findings = run_query(
        """
        SELECT finding_id
        FROM findings
        WHERE job_id = ?
          AND version = ?
          AND COALESCE(is_deleted, 0) = 0
          AND LOWER(TRIM(COALESCE(inspection_notes, ''))) = LOWER(?);
        """,
        (clean_job_id, version, campaign_name),
    )
    is_overwrite = not prev_findings.empty

    existing_est = run_query(
        """
        SELECT estimate_id, labour_cost, consumables_cost, parts_tier1_total, discount
        FROM estimates
        WHERE job_id = ? AND version = ? AND COALESCE(is_deleted, 0) = 0
        ORDER BY ROWID DESC
        LIMIT 1;
        """,
        (clean_job_id, version),
    )

    if is_overwrite:
        execute_commit(
            """
            DELETE FROM findings
            WHERE job_id = ?
              AND version = ?
              AND COALESCE(is_deleted, 0) = 0
              AND LOWER(TRIM(COALESCE(inspection_notes, ''))) = LOWER(?);
            """,
            (clean_job_id, version, campaign_name),
        )
        if not existing_est.empty:
            prev_est_id = _clean_text(existing_est.iloc[0].get("estimate_id"))
            prev_part_names = {
                _clean_text(p.get("part_name")).lower()
                for p in valid_parts
                if _clean_text(p.get("part_name"))
            }
            if prev_est_id and prev_part_names:
                cur_items = run_query(
                    "SELECT estimate_items_id, description FROM estimate_items WHERE estimate_id = ? AND item_type = 'parts';",
                    (prev_est_id,),
                )
                if not cur_items.empty:
                    for _, ir in cur_items.iterrows():
                        if _clean_text(ir.get("description")).lower() in prev_part_names:
                            execute_commit(
                                "DELETE FROM estimate_items WHERE estimate_items_id = ?;",
                                (_clean_text(ir.get("estimate_items_id")),),
                            )

    # 2. Insert finding row for the campaign
    finding_id = generate_finding_id()
    services_text = _clean_text(campaign.get("services_included"))
    finding_summary = (
        f"Campaign Applied: {campaign_name}"
        + (f" — {services_text}" if services_text else "")
    )
    ok_finding = execute_commit(
        """
        INSERT INTO findings (
            finding_id,
            job_id,
            inspection_notes,
            diagnosis_done,
            finding,
            root_cause,
            severity,
            recommendation,
            technician,
            inspected_at,
            version,
            is_deleted
        ) VALUES (?, ?, ?, ?, ?, ?, 'MEDIUM', ?, ?, CURRENT_TIMESTAMP, ?, 0);
        """,
        (
            finding_id,
            clean_job_id,
            campaign_name,
            f"Campaign: {campaign_name}",
            finding_summary,
            "Scheduled / Promotional Campaign",
            _clean_text(campaign.get("terms")) or f"Proceed with {campaign_name} quotation.",
            clean_tech,
            version,
        ),
    )
    if not ok_finding:
        return False, "Could not assign campaign: failed to record finding."

    # 3. Create new estimate with exact single-tier values
    estimate_id = generate_estimate_id()
    if is_overwrite and not existing_est.empty:
        old_est_id = _clean_text(existing_est.iloc[0].get("estimate_id"))
        rem_items = run_query(
            """
            SELECT quantity, tier1_unit_price
            FROM estimate_items
            WHERE estimate_id = ? AND item_type = 'parts' AND COALESCE(not_used, 0) = 0;
            """,
            (old_est_id,),
        )
        rem_parts_total = 0.0
        if not rem_items.empty:
            for _, rr in rem_items.iterrows():
                rem_parts_total = round(
                    rem_parts_total
                    + (_clean_float(rr.get("quantity"), 1.0, 0.0) * _clean_float(rr.get("tier1_unit_price"), 0.0, 0.0)),
                    2,
                )
        final_labour = labour_cost
        final_cons = consumables_cost
        final_p1 = round(rem_parts_total + parts_tier1_total, 2)
        final_disc = applied_discount
    elif not existing_est.empty:
        row_est = existing_est.iloc[0]
        final_labour = round(_clean_float(row_est.get("labour_cost"), 0.0, 0.0) + labour_cost, 2)
        final_cons = round(_clean_float(row_est.get("consumables_cost"), 0.0, 0.0) + consumables_cost, 2)
        final_p1 = round(_clean_float(row_est.get("parts_tier1_total"), 0.0, 0.0) + parts_tier1_total, 2)
        final_disc = round(_clean_float(row_est.get("discount"), 0.0, 0.0) + applied_discount, 2)
    else:
        final_labour = labour_cost
        final_cons = consumables_cost
        final_p1 = parts_tier1_total
        final_disc = applied_discount

    insert_cols = [
        "estimate_id",
        "job_id",
        "labour_cost",
        "consumables_cost",
        "parts_tier1_total",
        "parts_tier2_total",
        "parts_tier3_total",
        "number_of_tiers",
        "status",
        "created_by",
        "estimate_sent",
        "approved_by",
        "version",
        "estimate_type",
        "is_deleted",
        "discount",
    ]
    insert_vals = [
        estimate_id,
        clean_job_id,
        final_labour,
        final_cons,
        final_p1,
        0.0,
        0.0,
        1,
        "draft",
        clean_tech,
        "not",
        None,
        version,
        "standard",
        0,
        final_disc,
    ]

    optional_est_fields = [
        ("parts_tier1_total_range", None),
        ("parts_tier2_total_range", None),
        ("parts_tier3_total_range", None),
        ("tier_1", "Premium"),
        ("tier_2", "Aftermarket"),
        ("tier_3", "Used"),
        ("message_tier1", None),
        ("message_tier2", None),
        ("message_tier3", None),
        ("created_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    ]
    for col_name, col_val in optional_est_fields:
        if col_name in est_cols and col_name not in insert_cols:
            insert_cols.append(col_name)
            insert_vals.append(col_val)

    placeholders = ", ".join(["?"] * len(insert_cols))
    ok_est = execute_commit(
        f"INSERT INTO estimates ({', '.join(insert_cols)}) VALUES ({placeholders});",
        tuple(insert_vals),
    )
    if not ok_est:
        return False, "Could not assign campaign: failed to create estimate."

    # 4. Insert campaign parts into estimate_items (single-tier Tier 1, customer_selected = 1)
    for p in valid_parts:
        item_id = generate_estimate_item_id()
        item_insert_cols = [
            "estimate_items_id",
            "estimate_id",
            "version",
            "item_type",
            "description",
            "quantity",
            "tier1_unit_price",
            "tier2_unit_price",
            "tier3_unit_price",
            "discount",
            "customer_selected",
            "customer_brought",
            "delivered",
            "not_used",
        ]
        item_insert_vals = [
            item_id,
            estimate_id,
            version,
            "parts",
            p["part_name"],
            p["quantity"],
            p["unit_price"],
            0.0,
            0.0,
            applied_discount,
            1,
            0,
            0,
            0,
        ]
        optional_item_fields = [
            ("tier1_unit_price_range", None),
            ("tier2_unit_price_range", None),
            ("tier3_unit_price_range", None),
        ]
        for col_name, col_val in optional_item_fields:
            if col_name in item_cols and col_name not in item_insert_cols:
                item_insert_cols.append(col_name)
                item_insert_vals.append(col_val)

        item_placeholders = ", ".join(["?"] * len(item_insert_cols))
        execute_commit(
            f"INSERT INTO estimate_items ({', '.join(item_insert_cols)}) VALUES ({item_placeholders});",
            tuple(item_insert_vals),
        )

    # 5. Update job_cards stage and status for Customer Approvals
    ok_job = execute_commit(
        """
        UPDATE job_cards
        SET stage = 'QUOTATION CREATED', status = 'OPEN'
        WHERE job_id = ?;
        """,
        (clean_job_id,),
    )
    if not ok_job:
        return False, "Estimate created, but failed to update job stage."

    action_word = "overwritten and reassigned" if is_overwrite else "assigned"
    destination = "Parts Ordering (upon approval)" if has_parts else "Workshop (upon approval)"
    return True, (
        f"Campaign '{campaign_name}' {action_word} to Job {clean_job_id} "
        f"(Estimate {estimate_id}) and sent to Customer Approvals -> {destination}."
    )