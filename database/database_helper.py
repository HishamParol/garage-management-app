import datetime
import sqlite3
import pandas as pd
from database.database_schema import get_connection

# =============================================================================
# ⚙ CENTRAL ID FORMAT CONFIGURATION
# =============================================================================
ID_CONFIG = {
    "customers":            {"prefix": "BA-CT",   "digits": 6, "col": "customer_id",             "include_year": False},
    "vehicles":             {"prefix": "BA-VH",   "digits": 6, "col": "vehicle_id",              "include_year": False},
    "job_cards":            {"prefix": "BA-JC",   "digits": 6, "col": "job_id",                  "include_year": True},
    "findings":             {"prefix": "BA-FD",   "digits": 6, "col": "finding_id",              "include_year": False},
    "estimates":            {"prefix": "BA-EST",  "digits": 6, "col": "estimate_id",             "include_year": False},
    "estimate_items":       {"prefix": "BA-ESTI", "digits": 6, "col": "estimate_items_id",       "include_year": False},
    "discounts":            {"prefix": "BA-DCT",  "digits": 3, "col": "discount_id",             "include_year": False},
    "purchase_orders":      {"prefix": "BA-PO",   "digits": 7, "col": "purchase_order_id",       "include_year": False},
    "purchase_order_items": {"prefix": "BA-POI",  "digits": 7, "col": "purchase_order_items_id", "include_year": False},
    "suppliers":            {"prefix": "BA-SP",   "digits": 4, "col": "supplier_id",             "include_year": False},
    "employees":            {"prefix": "BA-EM",   "digits": 4, "col": "employee_id",             "include_year": False},
    "job_tasks":            {"prefix": "BA-TSK",  "digits": 6, "col": "task_id",                 "include_year": True},
    "job_parts":            {"prefix": "BA-JP",   "digits": 7, "col": "job_part_id",             "include_year": True},
    "quality_checks":       {"prefix": "BA-QC",   "digits": 6, "col": "qc_id",                   "include_year": True},
    "parts_history":        {"prefix": "BA-PH",   "digits": 7, "col": "parts_history_id",        "include_year": False},
    "images":               {"prefix": "BA-IMG",  "digits": 8, "col": "images_id",               "include_year": False},
    "invoices":             {"prefix": "BA-INV",  "digits": 6, "col": "invoice_id",              "include_year": False},
    "invoice_items":        {"prefix": "BA-INVI", "digits": 6, "col": "invoice_item_id",         "include_year": False}
}
# =============================================================================


# =============================================================================
# 🗄️ GENERAL DATABASE EXECUTORS
# =============================================================================

def run_query(query: str, params: tuple = ()) -> pd.DataFrame:
    """Executes a SELECT query and returns the result as a pandas DataFrame."""
    conn = get_connection()
    try:
        return pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()


def execute_commit(query: str, params: tuple = ()) -> bool:
    """Executes an INSERT, UPDATE, or DELETE query and commits changes."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Database Error: {e}")
        return False
    finally:
        conn.close()


# =============================================================================
# 🆔 DYNAMIC ID GENERATOR LOGIC
# =============================================================================

def generate_next_id(table_key: str) -> str:
    """Generates sequential formatted IDs (handles yearly prefixes if configured)."""
    if table_key not in ID_CONFIG:
        raise ValueError(f"Table key '{table_key}' is not defined in ID_CONFIG.")

    config = ID_CONFIG[table_key]
    prefix = config["prefix"]
    digits = config["digits"]
    col_name = config["col"]
    include_year = config.get("include_year", False)

    current_year = datetime.datetime.now().year
    full_prefix = f"{prefix}-{current_year}" if include_year else prefix

    # Map table_key to actual database table name if needed
    db_table_name = "purchase_orders" if table_key == "purchase_order_items" else table_key

    query = f"SELECT {col_name} FROM {db_table_name} WHERE {col_name} LIKE ? ORDER BY ROWID DESC LIMIT 1;"
    
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (f"{full_prefix}-%",))
        row = cursor.fetchone()
        
        if not row or not row[0]:
            next_num = 1
        else:
            last_id = str(row[0])
            last_num = int(last_id.split("-")[-1])
            next_num = last_num + 1

        return f"{full_prefix}-{next_num:0{digits}d}"
    
    except (ValueError, IndexError):
        return f"{full_prefix}-{'1':0>{digits}}"
    finally:
        conn.close()


# =============================================================================
# 🆔 SPECIFIC ID GENERATORS
# =============================================================================

def generate_customer_id() -> str:
    """Generates next customer ID (e.g. BA-CT-000001)."""
    return generate_next_id("customers")


def generate_vehicle_id() -> str:
    """Generates next vehicle ID (e.g. BA-VH-000001)."""
    return generate_next_id("vehicles")


def generate_job_card_id() -> str:
    """Generates next job card ID with year (e.g. BA-JC-2026-000001)."""
    return generate_next_id("job_cards")


def generate_finding_id() -> str:
    """Generates next finding ID (e.g. BA-FD-000001)."""
    return generate_next_id("findings")


def generate_estimate_id() -> str:
    """Generates next estimate ID (e.g. BA-EST-000001)."""
    return generate_next_id("estimates")


def generate_estimate_item_id() -> str:
    """Generates next estimate item ID (e.g. BA-ESTI-000001)."""
    return generate_next_id("estimate_items")


def generate_discount_id() -> str:
    """Generates next discount ID (e.g. BA-DCT-001)."""
    return generate_next_id("discounts")


def generate_purchase_order_id() -> str:
    """Generates next purchase order ID (e.g. BA-PO-0000001)."""
    return generate_next_id("purchase_orders")


def generate_purchase_order_item_id() -> str:
    """Generates next purchase order item ID (e.g. BA-POI-0000001)."""
    return generate_next_id("purchase_order_items")


def generate_supplier_id() -> str:
    """Generates next supplier ID (e.g. BA-SP-0001)."""
    return generate_next_id("suppliers")


def generate_parts_history_id() -> str:
    """Generates next parts history ID (e.g. BA-PH-0000001)."""
    return generate_next_id("parts_history")


def generate_image_id() -> str:
    """Generates next image ID (e.g. BA-IMG-00000001)."""
    return generate_next_id("images")

def generate_employee_id() -> str:
    """Generates next employee ID (e.g. BA-EM-0001)."""
    return generate_next_id("employees")

def generate_job_task_id() -> str:
    """Generates next job task ID with year (e.g. BA-TSK-2026-000001)."""
    return generate_next_id("job_tasks")

def generate_job_part_id() -> str:
    """Generates next job part ID with year (e.g. BA-JP-2026-0000001)."""
    return generate_next_id("job_parts")

def generate_qc_id() -> str:
    """Generates next quality check ID with year (e.g. BA-QC-2026-000001)."""
    return generate_next_id("quality_checks")

# At the bottom with the other ID generators:
def generate_invoice_id() -> str:
    """Generates next invoice ID (e.g. BA-INV-000001)."""
    return generate_next_id("invoices")


def generate_invoice_item_id() -> str:
    """Generates next invoice item ID (e.g. BA-INVI-000001)."""
    return generate_next_id("invoice_items")