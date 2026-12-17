import os
import sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR,"database", "burkin_auto.db")

def get_connection():
    return sqlite3.connect(DB_PATH)

def table_exists(table_name, conn):
    try:
        res = conn.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}';")
        return res.fetchone() is not None
    except Exception:
        return False

def get_workshop_kpis():
    conn = get_connection()
    if not table_exists("job_cards", conn):
        
        conn.close()
        return {"active_jobs": 0, "cars_delivered": 0, "avg_turnaround_hours": 0.0, "work_in_progress": 0, "ready_to_work": 0, "ready_for_invoice": 0}
    
    try:
        active_jobs = pd.read_sql("SELECT COUNT(*) as cnt FROM job_cards WHERE status != 'CLOSED' AND stage != 'DELIVERED'", conn).iloc[0]['cnt']
        cars_delivered = pd.read_sql("SELECT COUNT(*) as cnt FROM job_cards WHERE stage = 'DELIVERED'", conn).iloc[0]['cnt']
        
        turnaround_df = pd.read_sql("""
            SELECT created_date, delivery_date 
            FROM job_cards 
            WHERE stage = 'DELIVERED' AND created_date IS NOT NULL AND delivery_date IS NOT NULL
        """, conn)
        
        avg_turnaround = 0.0
        if not turnaround_df.empty:
            turnaround_df['created_date'] = pd.to_datetime(turnaround_df['created_date'], errors='coerce')
            turnaround_df['delivery_date'] = pd.to_datetime(turnaround_df['delivery_date'], errors='coerce')
            turnaround_df['hours'] = (turnaround_df['delivery_date'] - turnaround_df['created_date']).dt.total_seconds() / 3600.0
            avg_turnaround = round(turnaround_df['hours'].mean(), 1)

        wip = pd.read_sql("SELECT COUNT(*) as cnt FROM job_cards WHERE status = 'WORK IN PROGRESS'", conn).iloc[0]['cnt']
        ready_to_work = pd.read_sql("SELECT COUNT(*) as cnt FROM job_cards WHERE status = 'READY TO WORK'", conn).iloc[0]['cnt']
        ready_for_invoice = pd.read_sql("SELECT COUNT(*) as cnt FROM job_cards WHERE stage = 'INVOICE'", conn).iloc[0]['cnt']
    except Exception:
        active_jobs, cars_delivered, avg_turnaround, wip, ready_to_work, ready_for_invoice = 0, 0, 0.0, 0, 0, 0
    
    conn.close()
    return {
        "active_jobs": active_jobs,
        "cars_delivered": cars_delivered,
        "avg_turnaround_hours": avg_turnaround,
        "work_in_progress": wip,
        "ready_to_work": ready_to_work,
        "ready_for_invoice": ready_for_invoice
    }

def get_procurement_approvals_kpis():
    conn = get_connection()
    pending_approvals_count, parts_waiting, po_pending = 0, 0, 0
    delivered_po_count, delivered_parts_count, total_selling, total_cost = 0, 0, 0.0, 0.0
    pending_approvals_data = pd.DataFrame()

    try:
        if table_exists("job_cards", conn) and table_exists("estimates", conn):
            # Fetch pending approvals with estimated value range across tier 1, 2, 3
            pending_approvals_data = pd.read_sql("""
                SELECT 
                    j.job_id, 
                    j.vehicle_id, 
                    j.customer_complaint, 
                    e.parts_tier1_total, 
                    e.parts_tier2_total, 
                    e.parts_tier3_total,
                    e.parts_tier1_total_range,
                    e.parts_tier2_total_range,
                    e.parts_tier3_total_range
                FROM job_cards j
                LEFT JOIN estimates e ON j.job_id = e.job_id AND e.status = 'draft'
                WHERE j.stage = 'QUOTATION CREATED'
            """, conn)
            pending_approvals_count = len(pending_approvals_data)
        elif table_exists("job_cards", conn):
            pending_approvals_data = pd.read_sql("SELECT job_id, vehicle_id, customer_complaint FROM job_cards WHERE stage = 'QUOTATION CREATED'", conn)
            pending_approvals_count = len(pending_approvals_data)
        
        if table_exists("parts_history", conn):
            parts_waiting = pd.read_sql("SELECT COUNT(*) as cnt FROM parts_history WHERE status = 'Queue'", conn).iloc[0]['cnt']
            
        if table_exists("purchase_orders", conn):
            po_pending = pd.read_sql("SELECT COUNT(*) as cnt FROM purchase_orders WHERE status = 'created'", conn).iloc[0]['cnt']
            
            delivered_metrics = pd.read_sql("""
                SELECT 
                    COUNT(DISTINCT purchase_order_id) as delivered_po_count,
                    COUNT(purchase_order_items_id) as delivered_parts_count,
                    SUM(selling_price) as total_selling,
                    SUM(cost_price) as total_cost
                FROM purchase_orders
                WHERE status = 'delivered'
            """, conn).iloc[0].to_dict()
            
            delivered_po_count = delivered_metrics.get("delivered_po_count", 0) or 0
            delivered_parts_count = delivered_metrics.get("delivered_parts_count", 0) or 0
            total_selling = delivered_metrics.get("total_selling", 0) or 0.0
            total_cost = delivered_metrics.get("total_cost", 0) or 0.0
    except Exception:
        pass
    
    conn.close()
    return {
        "pending_approvals_count": pending_approvals_count,
        "pending_approvals_data": pending_approvals_data,
        "parts_waiting": parts_waiting,
        "po_pending": po_pending,
        "delivered_po_count": delivered_po_count,
        "delivered_parts_count": delivered_parts_count,
        "total_selling": total_selling,
        "total_cost": total_cost
    }

def get_delivered_po_price_comparison():
    conn = get_connection()
    if not table_exists("purchase_orders", conn):
        conn.close()
        return pd.DataFrame()
    try:
        df = pd.read_sql("""
            SELECT 
                order_made_date as order_date,
                SUM(cost_price) as cost_price,
                SUM(selling_price) as selling_price
            FROM purchase_orders
            WHERE status = 'delivered'
            GROUP BY order_made_date
            ORDER BY order_made_date ASC
        """, conn)
    except Exception:
        df = pd.DataFrame()
    conn.close()
    return df

def get_employee_kpis():
    conn = get_connection()
    active_tasks, completed_tasks, reworks = pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    try:
        if table_exists("job_tasks", conn):
            active_tasks = pd.read_sql("SELECT assigned_to, job_id, started_at FROM job_tasks WHERE status = 'IN_PROGRESS'", conn)
            completed_tasks = pd.read_sql("""
                SELECT assigned_to, COUNT(*) as completed_count,
                       AVG((strftime('%s', completed_at) - strftime('%s', started_at)) / 3600.0) as avg_hours
                FROM job_tasks 
                WHERE status = 'COMPLETED' AND started_at IS NOT NULL AND completed_at IS NOT NULL
                GROUP BY assigned_to
            """, conn)
            reworks = pd.read_sql("SELECT assigned_to, COUNT(*) as rework_count FROM job_tasks WHERE category = 'Rework' AND status = 'COMPLETED' GROUP BY assigned_to", conn)
    except Exception:
        pass

    conn.close()
    return {"active_tasks": active_tasks, "completed_tasks": completed_tasks, "reworks": reworks}