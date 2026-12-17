import json
import re
import uuid
from pathlib import Path
from database.database_helper import (
    run_query,
    execute_commit,
    generate_finding_id,
    generate_image_id,
    generate_estimate_id,
    generate_estimate_item_id
)

PHOTOS_DIR = Path("data/photos")
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# JSON & TEXT HELPERS FOR MULTIPLE FINDINGS
# =============================================================================

def format_findings_to_json(items_list: list[dict]) -> dict:
    """Combines list of finding dictionaries into structured JSON strings for DB storage."""
    findings = [i.get("finding", "").strip() for i in items_list if i.get("finding")]
    root_causes = [i.get("root_cause", "").strip() for i in items_list if i.get("root_cause")]
    diagnoses = [i.get("diagnosis", "").strip() for i in items_list if i.get("diagnosis")]
    recommendations = [i.get("recommendation", "").strip() for i in items_list if i.get("recommendation")]

    return {
        "finding": json.dumps(findings) if findings else "",
        "root_cause": json.dumps(root_causes) if root_causes else "",
        "diagnosis_done": json.dumps(diagnoses) if diagnoses else "",
        "recommendation": json.dumps(recommendations) if recommendations else ""
    }


def parse_json_or_text(db_value: str) -> list[str]:
    """Parses JSON array string or falls back to standard text string/list."""
    if not db_value:
        return []
    try:
        parsed = json.loads(db_value)
        if isinstance(parsed, list):
            return parsed
    except (json.JSONDecodeError, TypeError):
        pass
    return [db_value]


# =============================================================================
# INSPECTION FUNCTIONS
# =============================================================================

def get_pending_inspection_jobs() -> list[dict]:
    """Fetches job cards that are open or pending inspection."""
    query = """
        SELECT 
            j.job_id,
            j.customer_id,
            j.vehicle_id,
            j.customer_complaint,
            j.service_category,
            j.priority,
            j.stage,
            j.status,
            COALESCE(j.diagnosis_fees, 0.0) AS diagnosis_fees,
            c.first_name || ' ' || COALESCE(c.last_name, '') AS customer_name,
            c.phone AS customer_phone,
            v.registration_number,
            v.make || ' ' || v.model AS vehicle_model
        FROM job_cards j
        JOIN customers c ON j.customer_id = c.customer_id
        JOIN vehicles v ON j.vehicle_id = v.vehicle_id
        WHERE UPPER(j.status) IN ('OPEN','ADDITIONAL WORK') OR j.stage IN ('ADDITIONAL WORK')
        ORDER BY j.created_date DESC
    """
    df = run_query(query)
    return df.to_dict(orient="records") if not df.empty else []


def get_job_max_version(job_id: str) -> int:
    """Fetches maximum active version for a job_id from additional_trackers table."""
    query = "SELECT MAX(version) AS max_v FROM additional_trackers WHERE job_id = ?;"
    df = run_query(query, (job_id,))
    if not df.empty and df.iloc[0]["max_v"] is not None:
        try:
            return int(df.iloc[0]["max_v"])
        except (ValueError, TypeError):
            return 1
    return 1


def get_finding_for_job_version(job_id: str, version: int) -> dict | None:
    """Strictly fetches 1 inspection finding per (job_id, version)."""
    query = """
        SELECT 
            finding_id, job_id, inspection_notes, diagnosis_done,
            finding, root_cause, severity, recommendation, technician,
            inspected_at, image_url, version, is_deleted
        FROM findings
        WHERE job_id = ? AND version = ? AND is_deleted = 0
        ORDER BY ROWID DESC
        LIMIT 1
    """
    df = run_query(query, (job_id, version))
    if not df.empty:
        return df.iloc[0].to_dict()
    return None


def get_finding_images(finding_id: str) -> list[dict]:
    """Retrieves uploaded images linked to a specific finding_id."""
    query = """
        SELECT images_id, primary_id, image_url, image_type, created_at
        FROM images
        WHERE primary_id = ? AND image_type = 'FINDING'
    """
    df = run_query(query, (finding_id,))
    return df.to_dict(orient="records") if not df.empty else []


def save_finding_images(uploaded_files, finding_id: str) -> list[str]:
    """Saves uploaded finding images and records relative path in images table."""
    saved_paths = []
    for file in uploaded_files:
        img_id = generate_image_id()
        ext = Path(file.name).suffix.lower() or ".jpg"
        unique_filename = f"{img_id}_{uuid.uuid4().hex[:8]}{ext}"
        file_path = PHOTOS_DIR / unique_filename

        with open(file_path, "wb") as f:
            f.write(file.getbuffer())

        rel_path = str(file_path).replace("\\", "/")
        query = """
            INSERT INTO images (images_id, primary_id, image_url, image_type)
            VALUES (?, ?, ?, ?)
        """
        if execute_commit(query, (img_id, finding_id, rel_path, "FINDING")):
            saved_paths.append(rel_path)

    return saved_paths


def save_or_update_finding(
    job_id: str,
    version: int,
    inspection_notes: str,
    diagnosis_done: str,
    finding: str,
    root_cause: str,
    severity: str,
    recommendation: str,
    technician: str,
    diagnosis_fee: float = 0.0,
    uploaded_files=None
) -> str | None:
    """Saves or updates inspection findings and diagnosis fees for a specific (job_id, version)."""
    existing = get_finding_for_job_version(job_id, version)

    if existing:
        finding_id = existing["finding_id"]
        query_update = """
            UPDATE findings
            SET inspection_notes = ?,
                diagnosis_done = ?,
                finding = ?,
                root_cause = ?,
                severity = ?,
                recommendation = ?,
                technician = ?
            WHERE finding_id = ? AND job_id = ? AND version = ?
        """
        params = (
            inspection_notes,
            diagnosis_done,
            finding,
            root_cause,
            severity,
            recommendation,
            technician,
            finding_id,
            job_id,
            version
        )
        success = execute_commit(query_update, params)
    else:
        finding_id = generate_finding_id()
        query_insert = """
            INSERT INTO findings (
                finding_id, job_id, inspection_notes, diagnosis_done,
                finding, root_cause, severity, recommendation,
                technician, version, is_deleted
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        """
        params = (
            finding_id,
            job_id,
            inspection_notes,
            diagnosis_done,
            finding or "Pending Inspection",
            root_cause,
            severity,
            recommendation,
            technician or "Unassigned",
            version
        )
        success = execute_commit(query_insert, params)

    if success:
        if uploaded_files:
            saved_paths = save_finding_images(uploaded_files, finding_id)
            if saved_paths:
                query_img_main = "UPDATE findings SET image_url = ? WHERE finding_id = ?"
                execute_commit(query_img_main, (saved_paths[0], finding_id))

        # Update diagnosis fees and stage on job_cards table
        execute_commit(
            "UPDATE job_cards SET stage = 'DIAGNOSIS', diagnosis_fees = ? WHERE job_id = ?",
            (diagnosis_fee, job_id)
        )
        return finding_id

    return None


# =============================================================================
# ESTIMATES & QUOTES FUNCTIONS
# =============================================================================

def update_job_status(job_id: str, new_stage: str, new_status: str = "QUOTE CREATED") -> bool:
    """Updates stage and status of a job card."""
    query = "UPDATE job_cards SET stage = ?, status = ? WHERE job_id = ?"
    return execute_commit(query, (new_stage, new_status, job_id))


def get_discounts() -> list[dict]:
    """Fetches list of available active discounts."""
    query = "SELECT discount_id, promo_name, percentage_discount, flat_discount FROM discounts"
    df = run_query(query)
    return df.to_dict(orient="records") if not df.empty else []


def get_existing_estimate(job_id: str, version: int) -> dict | None:
    """Fetches active estimate for a job_id and version."""
    query = """
        SELECT * FROM estimates 
        WHERE job_id = ? AND version = ? AND is_deleted = 0 
        ORDER BY ROWID DESC LIMIT 1
    """
    df = run_query(query, (job_id, version))
    if not df.empty:
        return df.iloc[0].to_dict()
    return None


def get_estimate_items(estimate_id: str) -> list[dict]:
    """Fetches item list for an estimate_id."""
    query = "SELECT * FROM estimate_items WHERE estimate_id = ?"
    df = run_query(query, (estimate_id,))
    return df.to_dict(orient="records") if not df.empty else []


def parse_price_or_range(price_val: float, range_str: str, qty: float) -> tuple[float, float, bool]:
    """Parses fixed price or string price range."""
    if range_str and range_str.strip():
        numbers = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", range_str)]
        if len(numbers) >= 2:
            return min(numbers) * qty, max(numbers) * qty, True
        elif len(numbers) == 1:
            val = numbers[0] * qty
            return val, val, False
    
    val = float(price_val) * qty
    return val, val, False


def calculate_tier_totals(parts_list: list[dict], tier_num: int, labour: float, consumables: float, discount: float) -> dict:
    """Calculates total sum or min/max range bounds across items."""
    min_sum = 0.0
    max_sum = 0.0
    has_range = False

    for item in parts_list:
        qty = item.get("quantity", 1.0)
        p_type = item.get("pricing_type", "Fixed Price")
        p_val = item.get(f"tier{tier_num}_price", 0.0)
        r_str = item.get(f"tier{tier_num}_range", "")

        if p_type == "Price Range" and r_str:
            p_min, p_max, is_rng = parse_price_or_range(0.0, r_str, qty)
            min_sum += p_min
            max_sum += p_max
            if is_rng:
                has_range = True
        else:
            p_min, p_max, _ = parse_price_or_range(p_val, "", qty)
            min_sum += p_min
            max_sum += p_max

    base_additions = labour + consumables - discount
    min_sum += base_additions
    max_sum += base_additions

    formatted = f"₹{min_sum:,.2f} – ₹{max_sum:,.2f}" if has_range else f"₹{min_sum:,.2f}"

    return {
        "fixed_total": min_sum,
        "is_range": has_range,
        "range_str": formatted if has_range else "",
        "formatted": formatted
    }


def compute_tier_status_message(num_tiers: int, tier_num: int, parts: list[dict]) -> str:
    """Returns a status message specifying unpriced parts for a tier."""
    if tier_num > num_tiers or not parts:
        return "No parts included"
    
    missing_items = []
    
    for idx, p in enumerate(parts):
        p_name = p.get("description", "").strip() or f"Item #{idx + 1}"
        pricing_type = p.get("pricing_type", "Fixed Price")
        
        if pricing_type == "Fixed Price":
            val = p.get(f"tier{tier_num}_price", 0.0)
            if val <= 0:
                missing_items.append(f"Item #{idx + 1}" if not p.get("description") else f"{p_name}")
        else:
            val_range = p.get(f"tier{tier_num}_range", "").strip()
            if not val_range:
                missing_items.append(f"Item #{idx + 1}" if not p.get("description") else f"{p_name}")

    if not missing_items:
        return "All parts included"
    elif len(missing_items) == len(parts):
        return "⚠️ No parts priced in this tier"
    else:
        excluded_str = ", ".join(missing_items)
        return f"⚠ Total excludes: {excluded_str}"


def save_full_estimate(
    job_id: str,
    version: int,
    num_tiers: int,
    tier1_name: str,
    tier2_name: str,
    tier3_name: str,
    labour_cost: float,
    labour_items: list[dict],
    consumables_cost: float,
    discount_val: float,
    created_by: str,
    parts_list: list[dict],
    new_stage: str = "QUOTATION CREATED",
    new_status: str = "QUOTE CREATED"
) -> str | None:
    """Saves or replaces estimate header and estimate_items."""
    t1_calc = calculate_tier_totals(parts_list, 1, labour_cost, consumables_cost, discount_val)
    t2_calc = calculate_tier_totals(parts_list, 2, labour_cost, consumables_cost, discount_val) if num_tiers >= 2 else {"fixed_total": 0.0, "range_str": ""}
    t3_calc = calculate_tier_totals(parts_list, 3, labour_cost, consumables_cost, discount_val) if num_tiers >= 3 else {"fixed_total": 0.0, "range_str": ""}

    msg1 = compute_tier_status_message(num_tiers, 1, parts_list)
    msg2 = compute_tier_status_message(num_tiers, 2, parts_list)
    msg3 = compute_tier_status_message(num_tiers, 3, parts_list)

    existing = get_existing_estimate(job_id, version)

    if existing:
        estimate_id = existing["estimate_id"]
        execute_commit("DELETE FROM estimate_items WHERE estimate_id = ?", (estimate_id,))

        update_query = """
            UPDATE estimates
            SET number_of_tiers = ?, tier_1 = ?, tier_2 = ?, tier_3 = ?,
                labour_cost = ?, consumables_cost = ?, discount = ?,
                parts_tier1_total = ?, parts_tier2_total = ?, parts_tier3_total = ?,
                parts_tier1_total_range = ?, parts_tier2_total_range = ?, parts_tier3_total_range = ?,
                message_tier1 = ?, message_tier2 = ?, message_tier3 = ?,
                created_by = ?
            WHERE estimate_id = ?
        """
        params = (
            num_tiers, tier1_name, tier2_name, tier3_name,
            labour_cost, consumables_cost, discount_val,
            t1_calc["fixed_total"], t2_calc["fixed_total"], t3_calc["fixed_total"],
            t1_calc["range_str"], t2_calc["range_str"], t3_calc["range_str"],
            msg1, msg2, msg3, created_by, estimate_id
        )
        execute_commit(update_query, params)
    else:
        estimate_id = generate_estimate_id()
        insert_query = """
            INSERT INTO estimates (
                estimate_id, job_id, version, number_of_tiers,
                tier_1, tier_2, tier_3, labour_cost, consumables_cost, discount,
                parts_tier1_total, parts_tier2_total, parts_tier3_total,
                parts_tier1_total_range, parts_tier2_total_range, parts_tier3_total_range,
                message_tier1, message_tier2, message_tier3,
                created_by, status, estimate_type, is_deleted
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'draft', 'standard', 0)
        """
        params = (
            estimate_id, job_id, version, num_tiers,
            tier1_name, tier2_name, tier3_name, labour_cost, consumables_cost, discount_val,
            t1_calc["fixed_total"], t2_calc["fixed_total"], t3_calc["fixed_total"],
            t1_calc["range_str"], t2_calc["range_str"], t3_calc["range_str"],
            msg1, msg2, msg3, created_by
        )
        execute_commit(insert_query, params)

    # Insert Active Parts Items
    for p in parts_list:
        item_id = generate_estimate_item_id()
        query_item = """
            INSERT INTO estimate_items (
                estimate_items_id, estimate_id, version, item_type, description, quantity,
                tier1_unit_price, tier2_unit_price, tier3_unit_price,
                tier1_unit_price_range, tier2_unit_price_range, tier3_unit_price_range
            ) VALUES (?, ?, ?, 'parts', ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params_item = (
            item_id, estimate_id, version,
            p.get("description", "Unnamed Part"),
            p.get("quantity", 1.0),
            p.get("tier1_price", 0.0),
            p.get("tier2_price", 0.0),
            p.get("tier3_price", 0.0),
            p.get("tier1_range", ""),
            p.get("tier2_range", ""),
            p.get("tier3_range", "")
        )
        execute_commit(query_item, params_item)

    # Insert Selected Labour Items
    for l_item in labour_items:
        l_item_id = generate_estimate_item_id()
        l_cost = float(l_item.get("cost", 0.0))
        execute_commit(
            """INSERT INTO estimate_items (estimate_items_id, estimate_id, version, item_type, description, quantity, tier1_unit_price, tier2_unit_price, tier3_unit_price) 
               VALUES (?, ?, ?, 'labour', ?, 1.0, ?, ?, ?)""",
            (l_item_id, estimate_id, version, l_item.get("description", "Labour Cost"), l_cost, l_cost, l_cost)
        )

    # Insert Consumables Item
    if consumables_cost > 0:
        c_item_id = generate_estimate_item_id()
        execute_commit(
            """INSERT INTO estimate_items (estimate_items_id, estimate_id, version, item_type, description, quantity, tier1_unit_price, tier2_unit_price, tier3_unit_price) 
               VALUES (?, ?, ?, 'consumables', 'Consumables Cost', 1.0, ?, ?, ?)""",
            (c_item_id, estimate_id, version, consumables_cost, consumables_cost, consumables_cost)
        )

    update_job_status(job_id, new_stage, new_status)
    return estimate_id