import datetime
import sqlite3
from database.database_helper import (
    execute_commit,
    generate_job_part_id,
    generate_job_task_id,
    run_query,
)


def get_ready_to_work_jobs():
    """Fetches job cards ready for workshop assignment (READY TO WORK or OPEN, APPROVED stage)."""
    query = """
    SELECT 
        j.job_id, j.customer_id, j.vehicle_id, j.customer_complaint, 
        j.service_category, j.priority, j.stage, j.status,
        v.registration_number, v.make, v.model, v.year, v.fuel_type
    FROM job_cards j
    JOIN vehicles v ON j.vehicle_id = v.vehicle_id
    WHERE (j.stage = 'READY TO WORK' OR j.stage = 'ON HOLD') 
      AND j.status = 'WORKSHOP'
    ORDER BY j.recorded_at DESC;
    """
    return run_query(query)


def get_work_in_progress_jobs():
    """Fetches job cards currently in progress in the workshop."""
    query = """
    SELECT 
        j.job_id, j.customer_id, j.vehicle_id, j.customer_complaint, 
        j.service_category, j.priority, j.stage, j.status, j.technicians,
        v.registration_number, v.make, v.model, v.year, v.fuel_type
    FROM job_cards j
    JOIN vehicles v ON j.vehicle_id = v.vehicle_id
    WHERE j.status = 'WORKSHOP' AND j.stage = 'WORK IN PROGRESS'
    ORDER BY j.recorded_at DESC;
    """
    return run_query(query)


def get_additional_work_jobs():
    """Fetches job cards whose STAGE is 'ADDITIONAL WORK'."""
    query = """
    SELECT 
        j.job_id, j.customer_id, j.vehicle_id, j.customer_complaint, 
        j.service_category, j.priority, j.stage, j.status, j.technicians,
        v.registration_number, v.make, v.model, v.year, v.fuel_type
    FROM job_cards j
    JOIN vehicles v ON j.vehicle_id = v.vehicle_id
    WHERE j.stage = 'ADDITIONAL WORK'
    ORDER BY j.recorded_at DESC;
    """
    return run_query(query)


def get_testing_jobs():
    """Fetches job cards in the TESTING stage with status 'READY FOR TEST'."""
    query = """
    SELECT 
        j.job_id, j.customer_id, j.vehicle_id, j.customer_complaint, 
        j.service_category, j.priority, j.stage, j.status, j.technicians,
        v.registration_number, v.make, v.model, v.year, v.fuel_type
    FROM job_cards j
    JOIN vehicles v ON j.vehicle_id = v.vehicle_id
    WHERE j.stage = 'READY FOR TEST' AND j.status = 'WORKSHOP'
    ORDER BY j.recorded_at DESC;
    """
    return run_query(query)


def get_current_tracker_version(job_id: str) -> int:
    query = "SELECT version FROM additional_trackers WHERE job_id = ?;"
    df = run_query(query, (job_id,))
    if not df.empty and df.iloc[0]["version"] is not None:
        return int(df.iloc[0]["version"])
    return 1


def get_job_findings(job_id: str, version: int):
    query = """
    SELECT finding_id, finding, inspection_notes, diagnosis_done, root_cause, severity, recommendation, technician, inspected_at
    FROM findings
    WHERE job_id = ? AND version = ? AND is_deleted = 0;
    """
    return run_query(query, (job_id, version))


def get_delivered_parts(job_id: str, version: int = 1):
    """Fetches delivered parts strictly filtered by both job_id AND version."""
    query = """
    SELECT p.parts_history_id, p.name, p.brand, p.tier, p.supplier, p.version,
           po.estimate_items_id
    FROM parts_history p
    LEFT JOIN purchase_orders po ON p.job_id = po.job_id AND p.name = po.name
    WHERE p.job_id = ? AND p.version = ? AND p.status = 'delivered';
    """
    return run_query(query, (job_id, version))


def get_active_employees():
    query = "SELECT employee_id, first_name, last_name, role FROM employees WHERE active = 1 ORDER BY first_name ASC;"
    return run_query(query)


def assign_job_to_technicians(
    job_id: str,
    selected_employees: list,
    task_category: str,
    task_notes: str,
    finding_id: str = None,
) -> bool:
    technicians_str = ", ".join(selected_employees)
    task_id = generate_job_task_id()
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    update_job_sql = """
    UPDATE job_cards
    SET status = 'WORKSHOP',
        stage = 'WORK IN PROGRESS',
        technicians = ?
    WHERE job_id = ?;
    """
    if not execute_commit(update_job_sql, (technicians_str, job_id)):
        return False

    insert_task_sql = """
    INSERT INTO job_tasks (
        task_id, job_id, finding_id, assigned_to, category, status, started_at, notes
    ) VALUES (?, ?, ?, ?, ?, 'IN_PROGRESS', ?, ?);
    """
    return execute_commit(
        insert_task_sql,
        (
            task_id,
            job_id,
            finding_id,
            technicians_str,
            task_category,
            now_str,
            task_notes,
        ),
    )


def get_current_in_progress_task(job_id: str):
    query = "SELECT task_id, finding_id FROM job_tasks WHERE job_id = ? AND status = 'IN_PROGRESS' ORDER BY started_at DESC LIMIT 1;"
    return run_query(query, (job_id,))


def save_job_parts_usage(job_id: str, parts_usage: list) -> bool:
    """Deletes existing entries for this task_id in job_parts, then inserts new usage values including estimate_item_id."""
    task_df = get_current_in_progress_task(job_id)
    if task_df.empty:
        return False

    task_id = task_df.iloc[0]["task_id"]

    delete_sql = "DELETE FROM job_parts WHERE task_id = ?;"
    execute_commit(delete_sql, (task_id,))

    for part in parts_usage:
        job_part_id = generate_job_part_id()
        query = """
        INSERT INTO job_parts (job_part_id, task_id, job_id, estimate_item_id, quantity, used)
        VALUES (?, ?, ?, ?, ?, ?);
        """
        execute_commit(
            query,
            (
                job_part_id,
                task_id,
                job_id,
                part.get("estimate_item_id"),
                part.get("quantity", 1.0),
                1 if part["used"] else 0,
            ),
        )
    return True


def execute_job_action(
    job_id: str,
    action: str,
    next_techs: list = None,
    next_category: str = None,
    next_notes: str = None,
) -> bool:
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    complete_current_task_sql = """
    UPDATE job_tasks 
    SET status = 'COMPLETED', completed_at = ? 
    WHERE job_id = ? AND status = 'IN_PROGRESS';
    """
    execute_commit(complete_current_task_sql, (now_str, job_id))

    if action == "COMPLETED":
        update_job_sql = "UPDATE job_cards SET stage = 'READY FOR TEST', status = 'WORKSHOP' WHERE job_id = ?;"
        return execute_commit(update_job_sql, (job_id,))

    elif action == "ADDITIONAL_WORK":
        curr_ver = get_current_tracker_version(job_id)
        new_ver = curr_ver + 1

        tracker_sql = """
        INSERT INTO additional_trackers (job_id, version) VALUES (?, ?)
        ON CONFLICT(job_id) DO UPDATE SET version = ?;
        """
        execute_commit(tracker_sql, (job_id, new_ver, new_ver))

        update_job_sql = "UPDATE job_cards SET stage = 'ADDITIONAL WORK', status = 'ADDITIONAL WORK' WHERE job_id = ?;"
        return execute_commit(update_job_sql, (job_id,))

    elif action == "HOLD":
        update_job_sql = "UPDATE job_cards SET status = 'WORKSHOP', stage = 'ON HOLD' WHERE job_id = ?;"
        return execute_commit(update_job_sql, (job_id,))

    elif action == "NEXT_WORK":
        if not next_techs:
            return False

        techs_str = ", ".join(next_techs)
        new_task_id = generate_job_task_id()

        insert_task_sql = """
        INSERT INTO job_tasks (
            task_id, job_id, assigned_to, category, stage, started_at, notes
        ) VALUES (?, ?, ?, ?, 'IN_PROGRESS', ?, ?);
        """
        task_created = execute_commit(
            insert_task_sql,
            (new_task_id, job_id, techs_str, next_category, now_str, next_notes),
        )

        update_techs_sql = (
            "UPDATE job_cards SET technicians = ? WHERE job_id = ?;"
        )
        execute_commit(update_techs_sql, (techs_str, job_id))

        return task_created

    return False


def execute_testing_action(
    job_id: str,
    action: str,
    rework_techs: list = None,
    rework_category: str = None,
    rework_notes: str = None,
) -> bool:
    """Executes state transitions for testing quality control actions."""
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if action == "SUCCESS":
        # Test Success ready for delivery -> stage = 'INVOICE', status = 'NEW'
        update_job_sql = "UPDATE job_cards SET stage = 'INVOICE', status = 'NEW' WHERE job_id = ?;"
        return execute_commit(update_job_sql, (job_id,))

    elif action == "REWORK":
        # Rework -> stage = 'WORKSHOP', status = 'WORK IN PROGRESS', create new task
        if not rework_techs:
            return False

        techs_str = ", ".join(rework_techs)
        new_task_id = generate_job_task_id()

        update_job_sql = """
        UPDATE job_cards 
        SET stage = 'WORK IN PROGRESS', status = 'WORKSHOP', technicians = ? 
        WHERE job_id = ?;
        """
        if not execute_commit(update_job_sql, (techs_str, job_id)):
            return False

        insert_task_sql = """
        INSERT INTO job_tasks (
            task_id, job_id, assigned_to, category, status, started_at, notes
        ) VALUES (?, ?, ?, ?, 'IN_PROGRESS', ?, ?);
        """
        return execute_commit(
            insert_task_sql,
            (
                new_task_id,
                job_id,
                techs_str,
                rework_category or "Rework",
                now_str,
                rework_notes,
            ),
        )

    elif action == "HOLD":
        # On Hold -> stage = 'WORKSHOP', status = 'ON HOLD'
        update_job_sql = "UPDATE job_cards SET stage = 'ON HOLD', status = 'WORKSHOP' WHERE job_id = ?;"
        return execute_commit(update_job_sql, (job_id,))

    return False