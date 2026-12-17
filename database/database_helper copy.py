import datetime
import sqlite3
import pandas as pd
from database.database_schema import get_connection

# =============================================================================
# ⚙️️ CENTRAL ID FORMAT CONFIGURATION
# =============================================================================
ID_CONFIG = {
    "customers": {"prefix": "BA-CT",  "digits": 6, "col": "customer_id", "include_year": False},
    "vehicles":  {"prefix": "BA-VH",  "digits": 6, "col": "vehicle_id",  "include_year": False},
    "job_cards": {"prefix": "BA-JC",  "digits": 6, "col": "job_id",      "include_year": True},
    "images":    {"prefix": "BA-IMG", "digits": 8, "col": "images_id",   "include_year": False},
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

    query = f"SELECT {col_name} FROM {table_key} WHERE {col_name} LIKE ? ORDER BY ROWID DESC LIMIT 1;"
    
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


def generate_image_id() -> str:
    """Generates next image ID (e.g. BA-IMG-00000001)."""
    return generate_next_id("images")