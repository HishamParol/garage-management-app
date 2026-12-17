import os
import sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "burkin_auto.db")

def get_connection():
    """Returns a connection object to the SQLite database with FK enforcement[cite: 5, 10]."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def get_all_jobs():
    """Fetches a list of all jobs for the selector dropdown[cite: 10]."""
    conn = get_connection()
    try:
        df = pd.read_sql("""
            SELECT job_id, customer_id, vehicle_id, customer_complaint, status, stage, created_date 
            FROM job_cards 
            ORDER BY created_date DESC
        """, conn)
    except Exception:
        df = pd.DataFrame()
    conn.close()
    return df

def get_job_full_details(job_id):
    """Fetches full comprehensive information for a selected job card across all related tables[cite: 5, 10]."""
    conn = get_connection()
    data = {}
    try:
        # 1. Job, Customer, and Vehicle Info[cite: 5, 10]
        job_df = pd.read_sql("""
            SELECT j.*, 
                   c.first_name, c.last_name, c.phone, c.email, c.address, c.customer_type,
                   v.registration_number, v.vin, v.make, v.model, v.variant, v.year, v.fuel_type, v.odometer
            FROM job_cards j
            LEFT JOIN customers c ON j.customer_id = c.customer_id
            LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
            WHERE j.job_id = ?
        """, conn, params=(job_id,))
        data['job_info'] = job_df.iloc[0].to_dict() if not job_df.empty else {}

        # 2. Findings / Inspections (Initial & Additional versions)[cite: 5, 10]
        data['findings'] = pd.read_sql("SELECT * FROM findings WHERE job_id = ? AND is_deleted = 0", conn, params=(job_id,))

        # 3. Estimates[cite: 5, 10]
        data['estimates'] = pd.read_sql("SELECT * FROM estimates WHERE job_id = ? AND is_deleted = 0", conn, params=(job_id,))

        # 4. Estimate Items[cite: 5, 10]
        if not data['estimates'].empty:
            est_ids = tuple(data['estimates']['estimate_id'].tolist())
            if len(est_ids) == 1:
                data['estimate_items'] = pd.read_sql("SELECT * FROM estimate_items WHERE estimate_id = ?", conn, params=(est_ids[0],))
            else:
                placeholders = ','.join(['?'] * len(est_ids))
                data['estimate_items'] = pd.read_sql(f"SELECT * FROM estimate_items WHERE estimate_id IN ({placeholders})", conn, params=est_ids)
        else:
            data['estimate_items'] = pd.DataFrame()

        # 5. Purchase Orders (connected via job_id)[cite: 5, 10]
        data['purchase_orders'] = pd.read_sql("SELECT * FROM purchase_orders WHERE job_id = ?", conn, params=(job_id,))

        # 6. Job Tasks[cite: 5, 10]
        data['job_tasks'] = pd.read_sql("SELECT * FROM job_tasks WHERE job_id = ?", conn, params=(job_id,))

        # 7. Job Parts[cite: 5, 10]
        data['job_parts'] = pd.read_sql("SELECT * FROM job_parts WHERE job_id = ?", conn, params=(job_id,))

        # 8. Images (VEHICLE_INITIAL linked by job_id, FINDING linked via findings table finding_id)[cite: 5, 10]
        data['images'] = pd.read_sql("""
            SELECT i.* FROM images i
            WHERE (i.image_type = 'VEHICLE_INITIAL' AND i.primary_id = ?)
               OR (i.image_type = 'FINDING' AND i.primary_id IN (
                   SELECT f.finding_id FROM findings f WHERE f.job_id = ?
               ))
        """, conn, params=(job_id, job_id))

        # 9. Quality Checks[cite: 5, 10]
        data['quality_checks'] = pd.read_sql("SELECT * FROM quality_checks WHERE job_id = ?", conn, params=(job_id,))

    except Exception as e:
        print(f"Error fetching full job details: {e}")
    
    conn.close()
    return data