import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "burkin_auto.db"



def init_database():
    """Creates database tables based on provided schemas."""
    conn = get_connection()
    cursor = conn.cursor()
    
def get_connection():
    """Returns a fresh connection object to the SQLite database with FK enforcement."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

    # =========================================================================
    # 1. CUSTOMERS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        customer_id     TEXT PRIMARY KEY,                        -- Formatted ID (e.g. BA-CT-000001)
        first_name      TEXT NOT NULL,                            -- Mandatory
        last_name       TEXT,                                     -- Optional
        phone           TEXT NOT NULL,                            -- Mandatory (Search Field)
        whatsapp_number TEXT,                                     -- Optional
        email           TEXT,                                     -- Optional
        address         TEXT,                                     -- Optional
        created_date    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,      -- Auto-generated timestamp
        customer_type   TEXT NOT NULL CHECK(                      -- Mandatory Category
                            customer_type IN ('INDIVIDUAL', 'BUSINESS', 'FLEET', 'DEALER', 'GARAGE', 'OTHER')
                        )
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_customers_phone ON customers(phone);
    """)

    # =========================================================================
    # 2. VEHICLES TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS vehicles (
        vehicle_id          TEXT PRIMARY KEY,                   -- Formatted ID (e.g. BA-VH-000001)
        registration_number TEXT NOT NULL UNIQUE,               -- Mandatory (Search Field)
        vin                 TEXT,                               -- Optional
        make                TEXT NOT NULL,                      -- Mandatory
        model               TEXT NOT NULL,                      -- Mandatory
        variant             TEXT,                               -- Optional
        year                INTEGER,                            -- Optional
        fuel_type           TEXT,                               -- Optional
        odometer            INTEGER                             -- Optional
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_vehicles_registration ON vehicles(registration_number);
    """)

    # =========================================================================
    # 3. JOB CARDS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS job_cards (
        job_id                   TEXT PRIMARY KEY,                  -- Formatted ID (e.g. BA-JC-2026-000001)
        customer_id              TEXT NOT NULL,                     -- FK
        vehicle_id               TEXT NOT NULL,                     -- FK
        customer_complaint       TEXT NOT NULL,                     -- Mandatory
        service_category         TEXT NOT NULL,                     -- Mandatory
        when_started             TEXT,                              -- Optional
        customer_notes           TEXT,                              -- Optional
        recorded_by              TEXT DEFAULT 'System',             -- Auto
        recorded_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- Auto
        created_date             TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- Auto
        diagnosis_fees           REAL DEFAULT 0.0,                  -- Optional
        advance_received         REAL DEFAULT 0.0,                  -- Optional
        stage                    TEXT DEFAULT 'PENDING',            -- e.g., PENDING, DIAGNOSIS, IN_PROGRESS, COMPLETED
        status                   TEXT DEFAULT 'OPEN',               -- e.g., OPEN, ON_HOLD, CLOSED, CANCELLED
        technicians              TEXT,                              -- Optional
        additional_work_required TEXT,                              -- Optional
        delivery_date            TEXT,                              -- Optional
        final_invoice_number     TEXT,                              -- Optional
        priority                 TEXT DEFAULT 'NORMAL',             -- LOW, NORMAL, HIGH, URGENT
        payment_status           TEXT DEFAULT 'UNPAID',             -- UNPAID, PARTIAL, PAID
        handover_notes           TEXT,                              -- Optional
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id) ON DELETE RESTRICT,
        FOREIGN KEY (vehicle_id) REFERENCES vehicles (vehicle_id) ON DELETE RESTRICT
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_job_cards_customer ON job_cards(customer_id);
    """)
    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_job_cards_vehicle ON job_cards(vehicle_id);
    """)
    
    # =========================================================================
    # 4. CUSTOMER_VEHICLE JUNCTION TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customer_vehicle (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT NOT NULL,
        vehicle_id  TEXT NOT NULL,
        created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id) ON DELETE CASCADE,
        FOREIGN KEY (vehicle_id) REFERENCES vehicles (vehicle_id) ON DELETE CASCADE,
        UNIQUE (customer_id, vehicle_id)
    );
    """)

    # =========================================================================
    # 5. FINDINGS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS findings (
        finding_id       TEXT PRIMARY KEY,                         -- Formatted ID (e.g. BA-FD-000001)
        job_id           TEXT NOT NULL,                            -- FK
        inspection_notes TEXT,                                     -- Optional
        diagnosis_done   TEXT,                                     -- Optional
        finding          TEXT NOT NULL,                            -- Mandatory
        root_cause       TEXT,                                     -- Optional
        severity         TEXT DEFAULT 'MEDIUM',                    -- LOW, MEDIUM, HIGH, CRITICAL
        recommendation   TEXT,                                     -- Optional
        technician       TEXT NOT NULL,                            -- Mandatory
        inspected_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,      -- Auto
        image_url        TEXT,                                     -- Optional
        version          INTEGER DEFAULT 0,                        -- Initial=0, Additional=1,2,3...
        is_deleted       INTEGER DEFAULT 0,                        -- Soft delete flag (0=Active, 1=Deleted)
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_findings_job_id ON findings(job_id);
    """)

    # =========================================================================
    # 6. ESTIMATES TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS estimates (
        estimate_id              TEXT PRIMARY KEY,                  -- Formatted ID (e.g. BA-EST-000001)
        job_id                   TEXT NOT NULL,                     -- FK
        labour_cost              REAL DEFAULT 0.0,
        consumables_cost         REAL DEFAULT 0.0,
        parts_tier1_total        REAL DEFAULT 0.0,
        parts_tier2_total        REAL DEFAULT 0.0,
        parts_tier3_total        REAL DEFAULT 0.0,
        parts_tier1_total_range  TEXT,                              -- e.g. "100-150"
        parts_tier2_total_range  TEXT,
        parts_tier3_total_range  TEXT,
        tier_1                   TEXT DEFAULT 'Premium',            -- Default: Premium
        tier_2                   TEXT DEFAULT 'Aftermarket',        -- Default: Aftermarket
        tier_3                   TEXT DEFAULT 'Used',               -- Default: Used
        number_of_tiers          INTEGER DEFAULT 3 CHECK(           -- Max 3 tiers
                                     number_of_tiers BETWEEN 1 AND 3
                                 ),
        message_tier1            TEXT,                              -- Note/Message for Tier 1
        message_tier2            TEXT,                              -- Note/Message for Tier 2
        message_tier3            TEXT,                              -- Note/Message for Tier 3
        status                   TEXT DEFAULT 'draft' CHECK(        -- draft, approved, deleted
                                     status IN ('draft', 'approved', 'deleted')
                                 ),
        created_at               TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT,                              -- User/Admin who created estimate
        estimate_sent            TEXT DEFAULT 'not',                -- 'sent' / 'not' (sent to customer)
        approved_by              TEXT,                              -- User/Customer who approved
        version                  INTEGER DEFAULT 0,                 -- Version counter
        estimate_type            TEXT DEFAULT 'standard' CHECK(     -- standard, additional
                                     estimate_type IN ('standard', 'additional')
                                 ),
        is_deleted               INTEGER DEFAULT 0,                 -- Soft delete flag (0=Active, 1=Deleted)
        discount                 REAL DEFAULT 0.0,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_estimates_job_id ON estimates(job_id);
    """)

    # =========================================================================
    # 7. ESTIMATE ITEMS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS estimate_items (
        estimate_items_id        TEXT PRIMARY KEY,                  -- Formatted ID (e.g. BA-ESTI-000001)
        estimate_id              TEXT NOT NULL,                     -- FK
        version                  INTEGER DEFAULT 0,
        item_type                TEXT NOT NULL CHECK(               -- parts, labour, consumables
                                     item_type IN ('parts', 'labour', 'consumables')
                                 ),
        description              TEXT NOT NULL,                     -- Item description/name
        quantity                 REAL DEFAULT 1.0,
        tier1_unit_price         REAL DEFAULT 0.0,
        tier2_unit_price         REAL DEFAULT 0.0,
        tier3_unit_price         REAL DEFAULT 0.0,
        tier1_unit_price_range   TEXT,                              -- e.g. "50-70"
        tier2_unit_price_range   TEXT,
        tier3_unit_price_range   TEXT,
        discount                 REAL DEFAULT 0.0,
        customer_selected        INTEGER DEFAULT 0,                 -- 0=Not selected, 1=Tier 1, 2=Tier 2, 3=Tier 3
        customer_brought         INTEGER DEFAULT 0,                 -- 0=No, 1=Yes
        delivered                INTEGER DEFAULT 0,                 -- 0=No, 1=Yes
        not_used                 INTEGER DEFAULT 0,                 -- 0=No, 1=Yes
        FOREIGN KEY (estimate_id) REFERENCES estimates (estimate_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_estimate_items_estimate_id ON estimate_items(estimate_id);
    """)

    # =========================================================================
    # 8. DISCOUNTS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS discounts (
        discount_id         TEXT PRIMARY KEY,                       -- Formatted ID (e.g. BA-DCT-001)
        promo_name          TEXT NOT NULL,                          -- Mandatory Promo Name
        percentage_discount REAL DEFAULT 0.0,                       -- e.g., 10.0 for 10%
        flat_discount       REAL DEFAULT 0.0,                       -- e.g., 50.0 for $50 off
        start_date          DATE,                                   -- Promo start date
        end_date            DATE,                                   -- Promo end date
        condition           TEXT                                    -- Terms or eligibility condition
    );
    """)

    # =========================================================================
    # 9. PURCHASE ORDERS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS purchase_orders (
        purchase_order_items_id TEXT NOT NULL,                     -- Formatted ID (e.g. BA-POI-0000001)
        purchase_order_id       TEXT NOT NULL,                     -- Formatted ID (e.g. BA-PO-0000001)
        job_id                  TEXT NOT NULL,                     -- FK
        estimate_id             TEXT,                              -- FK
        estimate_items_id       TEXT,                              -- FK
        name                    TEXT NOT NULL,                     -- Item Name
        supplier_name           TEXT NOT NULL,                     -- Supplier Item Name
        brand                   TEXT,                              -- Brand / Manufacturer
        tier                    TEXT,                              -- e.g. Tier 1, Tier 2, Tier 3
        supplier                TEXT,                              -- Supplier Name
        cost_price              REAL DEFAULT 0.0,
        selling_price           REAL DEFAULT 0.0,
        invoice_number          TEXT,                              -- Supplier Invoice #
        created_date            TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        order_made_date         DATE,                              -- Date order was actually placed
        delivery_date           DATE,                              -- Date item was delivered
        status                  TEXT DEFAULT 'created' CHECK(     -- created, send, ordered, delivered, cancelled, in_store
                                    status IN ('created', 'send', 'ordered', 'delivered', 'cancelled', 'in_store')
                                ),
        PRIMARY KEY (purchase_order_items_id, purchase_order_id),
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE,
        FOREIGN KEY (estimate_id) REFERENCES estimates (estimate_id) ON DELETE SET NULL,
        FOREIGN KEY (estimate_items_id) REFERENCES estimate_items (estimate_items_id) ON DELETE SET NULL
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_purchase_orders_job ON purchase_orders(job_id);
    """)
    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_purchase_orders_po ON purchase_orders(purchase_order_id);
    """)

    # =========================================================================
    # 10. SUPPLIERS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS suppliers (
        supplier_id     TEXT PRIMARY KEY,                         -- Formatted ID (e.g. BA-SP-0001)
        supplier_name   TEXT NOT NULL,                            -- Mandatory Supplier Name
        specialist      TEXT,                                     -- e.g. Brakes, Tyres, Electrical, Engine Parts
        type            TEXT,                                     -- e.g. OEM, Wholesale, Local Dealer
        phone_number    TEXT,                                     -- Contact Phone
        whatsapp_number TEXT,                                     -- WhatsApp Contact
        email           TEXT,                                     -- Contact Email
        address         TEXT,                                     -- Physical/Billing Address
        delivery_terms  TEXT,                                     -- e.g. Same-day, 24h, Express
        notes           TEXT                                      -- General Notes / Remarks
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_suppliers_name ON suppliers(supplier_name);
    """)

    # =========================================================================
    # 11. PARTS HISTORY TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS parts_history (
        parts_history_id TEXT PRIMARY KEY,                        -- Formatted ID (e.g. BA-PH-0000001)
        name             TEXT NOT NULL,                           -- Part Name
        brand            TEXT,                                    -- Brand / Manufacturer
        tier             TEXT,                                    -- e.g. Tier 1, Tier 2, Tier 3
        supplier         TEXT,                                    -- Supplier Name
        cost_price       REAL DEFAULT 0.0,
        selling_price    REAL DEFAULT 0.0,
        invoice_number   TEXT,                                    -- Supplier Invoice #
        type             TEXT,                                    -- Part Type / Category
        job_id           TEXT,                                    -- FK (Job Card ID)
        status           TEXT DEFAULT 'Queue' CHECK(              -- Queue, delivered
                             status IN ('Queue', 'delivered')
                         ),
        version,         TEXT
        created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE SET NULL
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_parts_history_job ON parts_history(job_id);
    """)
    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_parts_history_name ON parts_history(name);
    """)

    # =========================================================================
    # 12. ADDITIONAL TRACKERS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS additional_trackers (
        job_id     TEXT PRIMARY KEY,                              -- FK (Job Card ID)
        version    INTEGER DEFAULT 1,                             -- Additional work version tracking (Default: 1)
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)

    # =========================================================================
    # 13. IMAGES TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS images (
        images_id   TEXT PRIMARY KEY,                     -- e.g., BA-IMG-00000001
        primary_id  TEXT NOT NULL,                        -- e.g., vehicle_id, job_id, finding_id
        image_url   TEXT NOT NULL,                        -- file path relative to project
        image_type  TEXT NOT NULL,                        -- e.g., 'VEHICLE_INITIAL', 'FINDING'
        created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    
    # =========================================================================
    # 14. EMPLOYEES TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        employee_id     TEXT PRIMARY KEY,                         -- Formatted ID (e.g. BA-EM-0001)
        first_name      TEXT NOT NULL,                            -- Mandatory First Name
        last_name       TEXT,                                     -- Optional Last Name
        age             INTEGER,                                  -- Age
        role            TEXT NOT NULL,                            -- Mandatory Job Role
        phone           TEXT,                                     -- Contact Phone
        whatsapp_number TEXT,                                     -- WhatsApp Contact
        email           TEXT,                                     -- Contact Email
        type            TEXT,                                     -- e.g. Full-time, Part-time, Contract
        active          INTEGER DEFAULT 1 CHECK(                  -- Active status: 1 = Active, 0 = Inactive
                            active IN (0, 1)
                        )
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_employees_role ON employees(role);
    """)
    
    # =========================================================================
    # 15. JOB TASKS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS job_tasks (
        task_id      TEXT PRIMARY KEY,                         -- Formatted ID with year (e.g. BA-TSK-2026-000001)
        job_id       TEXT NOT NULL,                            -- FK (Job Card ID)
        finding_id   TEXT,                                     -- FK (Finding ID, optional link)
        assigned_to  TEXT,                                     -- Employee ID / Technician Name
        category     TEXT NOT NULL,                            -- Task Category (e.g. Repair, Maintenance, Inspection)
        status       TEXT DEFAULT 'PENDING' CHECK(             -- PENDING, IN_PROGRESS, COMPLETED, CANCELLED
                         status IN ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')
                     ),
        started_at   TIMESTAMP,                                -- Task Start Time
        completed_at TIMESTAMP,                                -- Task Completion Time
        notes        TEXT,                                     -- Additional Notes / Task Description
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE,
        FOREIGN KEY (finding_id) REFERENCES findings (finding_id) ON DELETE SET NULL
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_job_tasks_job_id ON job_tasks(job_id);
    """)
    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_job_tasks_finding_id ON job_tasks(finding_id);
    """)
    
    # =========================================================================
    # 16. JOB PARTS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS job_parts (
        job_part_id      TEXT PRIMARY KEY,                         -- Formatted ID with year (e.g. BA-JP-2026-0000001)
        task_id          TEXT,                                     -- FK (Job Task ID, optional link)
        job_id           TEXT NOT NULL,                            -- FK (Job Card ID)
        estimate_item_id TEXT,                                     -- FK (Estimate Item ID, optional link)
        quantity         REAL DEFAULT 1.0,                         -- Part quantity
        used             INTEGER DEFAULT 0 CHECK(                  -- Usage status: 0 = Not used, 1 = Used
                             used IN (0, 1)
                         ),
        FOREIGN KEY (task_id) REFERENCES job_tasks (task_id) ON DELETE SET NULL,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE,
        FOREIGN KEY (estimate_item_id) REFERENCES estimate_items (estimate_items_id) ON DELETE SET NULL
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_job_parts_job_id ON job_parts(job_id);
    """)
    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_job_parts_task_id ON job_parts(task_id);
    """)
    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_job_parts_estimate_item ON job_parts(estimate_item_id);
    """)
    
    # =========================================================================
    # 17. QUALITY CHECKS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quality_checks (
        qc_id        TEXT PRIMARY KEY,                         -- Formatted ID with year (e.g. BA-QC-2026-000001)
        job_id       TEXT NOT NULL,                            -- FK (Job Card ID)
        checked_by   TEXT NOT NULL,                            -- Inspector / Employee ID
        checked_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,      -- Date and time of QC inspection
        result       TEXT NOT NULL CHECK(                      -- PASS, FAIL, RE-INSPECT
                         result IN ('PASS', 'FAIL', 'RE-INSPECT')
                     ),
        notes        TEXT,                                     -- Detailed QC notes or observations
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_quality_checks_job_id ON quality_checks(job_id);
    """)
    
    # =========================================================================
    # 18. COMMUNICATION PREFERENCE TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS communication_preference (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id       TEXT NOT NULL,
        preference   TEXT NOT NULL CHECK(preference IN ('SMS', 'WhatsApp')),
        created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_comm_pref_job_id ON communication_preference(job_id);
    """)

    conn.commit()
    conn.close()
    
    # =========================================================================
    # 19. INVOICES TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS invoices (
        invoice_id        TEXT PRIMARY KEY,                         -- Formatted ID (e.g. BA-INV-000001)
        job_id            TEXT NOT NULL,                            -- FK (Job Card ID)
        customer_id       TEXT,                                     -- FK (Customer ID)
        vehicle_id        TEXT,                                     -- FK (Vehicle ID)
        invoice_type      TEXT DEFAULT 'draft' CHECK(               -- draft, final
                              invoice_type IN ('draft', 'final')
                          ),
        promo_name        TEXT,                                     -- Selected discount promo name
        discount_type     TEXT DEFAULT 'amount' CHECK(              -- amount, percentage
                              discount_type IN ('amount', 'percentage')
                          ),
        discount_value    REAL DEFAULT 0.0,
        discount_amount   REAL DEFAULT 0.0,
        tax_rate          REAL DEFAULT 0.0,
        tax_amount        REAL DEFAULT 0.0,
        subtotal          REAL DEFAULT 0.0,
        grand_total       REAL DEFAULT 0.0,
        advance_received  REAL DEFAULT 0.0,
        balance_due       REAL DEFAULT 0.0,
        notes             TEXT,
        created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE,
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id) ON DELETE SET NULL,
        FOREIGN KEY (vehicle_id) REFERENCES vehicles (vehicle_id) ON DELETE SET NULL
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_invoices_job_id ON invoices(job_id);
    """)

    # =========================================================================
    # 20. INVOICE ITEMS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS invoice_items (
        invoice_item_id   TEXT PRIMARY KEY,                         -- Formatted ID (e.g. BA-INVI-000001)
        invoice_id        TEXT NOT NULL,                            -- FK (Invoice ID)
        job_id            TEXT NOT NULL,                            -- FK (Job Card ID)
        item_type         TEXT NOT NULL,                            -- part, labour, consumables
        description       TEXT NOT NULL,
        part_type         TEXT,                                     -- supplier, in_stock, customer_brought, service
        invoice_number    TEXT,                                     -- Supplier bill / invoice number if applicable
        cost_price        REAL DEFAULT 0.0,
        selling_price     REAL DEFAULT 0.0,
        line_total        REAL DEFAULT 0.0,
        FOREIGN KEY (invoice_id) REFERENCES invoices (invoice_id) ON DELETE CASCADE,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_invoice_items_invoice_id ON invoice_items(invoice_id);
    """)
    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_invoice_items_job_id ON invoice_items(job_id);
    """)


if __name__ == "__main__":
    init_database()
    print("Database schema initialized with Customers, Vehicles, Job Cards, Findings, Estimates, Estimate Items, Discounts, Purchase Orders, Suppliers, Parts History, Additional Trackers, and Images tables!")