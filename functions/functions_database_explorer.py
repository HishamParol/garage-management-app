import sqlite3
import pandas as pd
from database.database_schema import get_connection


def get_all_tables() -> list[str]:
    """Retrieves a list of all user-defined tables in the database."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
        )
        tables = [row[0] for row in cursor.fetchall()]
        return sorted(tables)
    finally:
        conn.close()


def get_table_schema(table_name: str) -> pd.DataFrame:
    """Returns metadata about columns for the given table."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        # PRAGMA table_info returns: (cid, name, type, notnull, dflt_value, pk)
        return pd.DataFrame(
            columns,
            columns=["cid", "Column Name", "Data Type", "Not Null", "Default Value", "Is PK"],
        )
    finally:
        conn.close()


def get_table_data(table_name: str) -> pd.DataFrame:
    """Fetches all rows from the specified table."""
    conn = get_connection()
    try:
        return pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
    finally:
        conn.close()


def delete_record(table_name: str, pk_column: str, pk_value: str) -> tuple[bool, str]:
    """Deletes a single record based on its primary key value."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"DELETE FROM {table_name} WHERE {pk_column} = ?;", (pk_value,))
        conn.commit()
        return True, f"Record '{pk_value}' successfully deleted from '{table_name}'."
    except sqlite3.Error as e:
        return False, f"Failed to delete record: {e}"
    finally:
        conn.close()


def execute_custom_query(query: str) -> tuple[bool, pd.DataFrame | str]:
    """Executes a custom SQL query for exploration purposes."""
    conn = get_connection()
    try:
        if query.strip().upper().startswith("SELECT"):
            df = pd.read_sql_query(query, conn)
            return True, df
        else:
            cursor = conn.cursor()
            cursor.execute(query)
            conn.commit()
            return True, f"Query executed successfully. Rows affected: {cursor.rowcount}"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()