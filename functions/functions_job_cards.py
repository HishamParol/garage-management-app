import os
import uuid
from pathlib import Path
from database.database_helper import (
    run_query,
    execute_commit,
    generate_customer_id,
    generate_vehicle_id,
    generate_job_card_id,
    generate_image_id
)

PHOTOS_DIR = Path("data/photos")
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)


# --- CUSTOMER FUNCTIONS ---
def search_customers(search_term: str) -> list[dict]:
    """Search existing customers and return formatted dictionary list."""
    query = """
        SELECT customer_id, first_name, last_name, phone, customer_type, email, address
        FROM customers
        WHERE phone LIKE ? OR first_name LIKE ? OR last_name LIKE ?
    """
    param = f"%{search_term}%"
    df = run_query(query, (param, param, param))
    return df.to_dict(orient="records") if not df.empty else []


def create_customer(first_name, last_name, phone, whatsapp, email, address, customer_type):
    """Creates a new customer record."""
    cust_id = generate_customer_id()
    query = """
        INSERT INTO customers (customer_id, first_name, last_name, phone, whatsapp_number, email, address, customer_type)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """
    success = execute_commit(query, (cust_id, first_name, last_name, phone, whatsapp, email, address, customer_type))
    return cust_id if success else None


# --- VEHICLE FUNCTIONS ---
def get_customer_vehicles(customer_id: str) -> list[dict]:
    """Fetch vehicles registered to a customer as a dictionary list."""
    query = """
        SELECT v.vehicle_id, v.registration_number, v.make, v.model, v.year, v.vin, v.fuel_type
        FROM vehicles v
        JOIN customer_vehicle cv ON v.vehicle_id = cv.vehicle_id
        WHERE cv.customer_id = ?
    """
    df = run_query(query, (customer_id,))
    return df.to_dict(orient="records") if not df.empty else []


def create_vehicle_and_link(customer_id: str, reg_num: str, make: str, model: str, vin: str = None, variant: str = None, year: int = None, fuel_type: str = None, odometer: int = None):
    """Creates a vehicle and links it to the customer in customer_vehicle."""
    veh_id = generate_vehicle_id()
    
    query_veh = """
        INSERT INTO vehicles (vehicle_id, registration_number, vin, make, model, variant, year, fuel_type, odometer)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    ok_veh = execute_commit(query_veh, (veh_id, reg_num, vin, make, model, variant, year, fuel_type, odometer))
    if not ok_veh:
        return None

    query_link = "INSERT INTO customer_vehicle (customer_id, vehicle_id) VALUES (?, ?)"
    ok_link = execute_commit(query_link, (customer_id, veh_id))

    return veh_id if ok_link else None


# --- PHOTO FUNCTIONS ---
def save_uploaded_photos(uploaded_files, primary_id: str, image_type: str = "VEHICLE_INITIAL"):
    """Saves uploaded files and records relative paths in the images table."""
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
        if execute_commit(query, (img_id, primary_id, rel_path, image_type)):
            saved_paths.append(rel_path)

    return saved_paths


# --- JOB CARD FUNCTIONS ---
def create_job_card(customer_id, vehicle_id, complaint, category, when_started, notes, recorded_by, diag_fees=0.0, advance=0.0, priority="NORMAL", comm_preference="WhatsApp"):
    """Inserts a new job card record into the database, initializes additional_trackers entry, and saves communication preference."""
    job_id = generate_job_card_id()
    query_job = """
        INSERT INTO job_cards (
            job_id, customer_id, vehicle_id, customer_complaint, service_category,
            when_started, customer_notes, recorded_by, diagnosis_fees, advance_received, priority
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    params = (job_id, customer_id, vehicle_id, complaint, category, when_started, notes, recorded_by, diag_fees, advance, priority)
    
    success = execute_commit(query_job, params)
    if success:
        # Initialize initial tracker version in additional_trackers table
        query_tracker = """
            INSERT INTO additional_trackers (job_id, version)
            VALUES (?, 1)
        """
        execute_commit(query_tracker, (job_id,))
        
        # Save communication preference
        query_comm = """
            INSERT INTO communication_preference (job_id, preference)
            VALUES (?, ?)
        """
        execute_commit(query_comm, (job_id, comm_preference))

        return job_id
        
    return None