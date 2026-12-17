import os
import sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "burkin_auto.db")

def get_connection():
    return sqlite3.connect(DB_PATH)

def get_jobs_by_status():
    """Fetches all active job cards along with customer, vehicle, and finding details."""
    conn = get_connection()
    try:
        df = pd.read_sql("""
            SELECT 
                j.job_id, 
                j.customer_id, 
                j.vehicle_id, 
                j.customer_complaint, 
                j.service_category, 
                j.stage, 
                j.status, 
                j.priority,
                j.created_date,
                j.customer_notes,
                c.first_name,
                c.last_name,
                c.phone,
                c.email,
                v.registration_number,
                v.make,
                v.model,
                v.vin,
                v.odometer
            FROM job_cards j
            LEFT JOIN customers c ON j.customer_id = c.customer_id
            LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
            WHERE j.status != 'CLOSED' AND j.stage != 'DELIVERED'
        """, conn)
    except Exception:
        df = pd.DataFrame()
    conn.close()
    return df

def get_job_findings(job_id):
    """Fetches inspection findings and diagnosis for a specific job card."""
    conn = get_connection()
    try:
        df = pd.read_sql("""
            SELECT finding, root_cause, severity, recommendation, technician, inspection_notes, diagnosis_done
            FROM findings 
            WHERE job_id = ? AND is_deleted = 0
        """, conn, params=(job_id,))
    except Exception:
        df = pd.DataFrame()
    conn.close()
    return df