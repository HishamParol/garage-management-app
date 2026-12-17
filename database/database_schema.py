import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "burkin_auto.db"


def get_connection():
    """Returns a fresh connection object to the SQLite database with FK enforcement."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _ensure_column(cursor: sqlite3.Cursor, table_name: str, column_name: str, column_def: str) -> None:
    """Safely adds a missing column to an existing SQLite table."""
    existing = {row[1].lower() for row in cursor.execute(f"PRAGMA table_info({table_name});").fetchall()}
    if column_name.lower() not in existing:
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def};")


def init_database():
    """Creates database tables based on provided schemas."""
    conn = get_connection()
    cursor = conn.cursor()

    # =========================================================================
    # 1. CUSTOMERS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        customer_id     TEXT PRIMARY KEY,
        first_name      TEXT NOT NULL,
        last_name       TEXT,
        phone           TEXT NOT NULL,
        whatsapp_number TEXT,
        email           TEXT,
        address         TEXT,
        created_date    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        customer_type   TEXT NOT NULL CHECK(
                            customer_type IN ('INDIVIDUAL', 'BUSINESS', 'FLEET', 'DEALER', 'GARAGE', 'OTHER')
                        )
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_customers_phone ON customers(phone);")

    # =========================================================================
    # 2. VEHICLES TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS vehicles (
        vehicle_id          TEXT PRIMARY KEY,
        registration_number TEXT NOT NULL UNIQUE,
        vin                 TEXT,
        make                TEXT NOT NULL,
        model               TEXT NOT NULL,
        variant             TEXT,
        year                INTEGER,
        fuel_type           TEXT,
        odometer            INTEGER
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_vehicles_registration ON vehicles(registration_number);")

    # =========================================================================
    # 3. JOB CARDS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS job_cards (
        job_id                   TEXT PRIMARY KEY,
        customer_id              TEXT NOT NULL,
        vehicle_id               TEXT NOT NULL,
        customer_complaint       TEXT NOT NULL,
        service_category         TEXT NOT NULL,
        when_started             TEXT,
        customer_notes           TEXT,
        recorded_by              TEXT DEFAULT 'System',
        recorded_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        created_date             TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        diagnosis_fees           REAL DEFAULT 0.0,
        advance_received         REAL DEFAULT 0.0,
        stage                    TEXT DEFAULT 'PENDING',
        status                   TEXT DEFAULT 'OPEN',
        technicians              TEXT,
        additional_work_required TEXT,
        delivery_date            TEXT,
        final_invoice_number     TEXT,
        priority                 TEXT DEFAULT 'NORMAL',
        payment_status           TEXT DEFAULT 'UNPAID',
        handover_notes           TEXT,
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id) ON DELETE RESTRICT,
        FOREIGN KEY (vehicle_id) REFERENCES vehicles (vehicle_id) ON DELETE RESTRICT
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_job_cards_customer ON job_cards(customer_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_job_cards_vehicle ON job_cards(vehicle_id);")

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
        finding_id       TEXT PRIMARY KEY,
        job_id           TEXT NOT NULL,
        inspection_notes TEXT,
        diagnosis_done   TEXT,
        finding          TEXT NOT NULL,
        root_cause       TEXT,
        severity         TEXT DEFAULT 'MEDIUM',
        recommendation   TEXT,
        technician       TEXT NOT NULL,
        inspected_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        image_url        TEXT,
        version          INTEGER DEFAULT 0,
        is_deleted       INTEGER DEFAULT 0,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_findings_job_id ON findings(job_id);")

    # =========================================================================
    # 6. ESTIMATES TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS estimates (
        estimate_id              TEXT PRIMARY KEY,
        job_id                   TEXT NOT NULL,
        labour_cost              REAL DEFAULT 0.0,
        consumables_cost         REAL DEFAULT 0.0,
        parts_tier1_total        REAL DEFAULT 0.0,
        parts_tier2_total        REAL DEFAULT 0.0,
        parts_tier3_total        REAL DEFAULT 0.0,
        parts_tier1_total_range  TEXT,
        parts_tier2_total_range  TEXT,
        parts_tier3_total_range  TEXT,
        tier_1                   TEXT DEFAULT 'Premium',
        tier_2                   TEXT DEFAULT 'Aftermarket',
        tier_3                   TEXT DEFAULT 'Used',
        number_of_tiers          INTEGER DEFAULT 3 CHECK(number_of_tiers BETWEEN 1 AND 3),
        message_tier1            TEXT,
        message_tier2            TEXT,
        message_tier3            TEXT,
        status                   TEXT DEFAULT 'draft' CHECK(status IN ('draft', 'approved', 'deleted')),
        created_at               TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT,
        estimate_sent            TEXT DEFAULT 'not',
        approved_by              TEXT,
        version                  INTEGER DEFAULT 0,
        estimate_type            TEXT DEFAULT 'standard' CHECK(estimate_type IN ('standard', 'additional')),
        is_deleted               INTEGER DEFAULT 0,
        discount                 REAL DEFAULT 0.0,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_estimates_job_id ON estimates(job_id);")

    # =========================================================================
    # 7. ESTIMATE ITEMS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS estimate_items (
        estimate_items_id        TEXT PRIMARY KEY,
        estimate_id              TEXT NOT NULL,
        version                  INTEGER DEFAULT 0,
        item_type                TEXT NOT NULL CHECK(item_type IN ('parts', 'labour', 'consumables')),
        description              TEXT NOT NULL,
        quantity                 REAL DEFAULT 1.0,
        tier1_unit_price         REAL DEFAULT 0.0,
        tier2_unit_price         REAL DEFAULT 0.0,
        tier3_unit_price         REAL DEFAULT 0.0,
        tier1_unit_price_range   TEXT,
        tier2_unit_price_range   TEXT,
        tier3_unit_price_range   TEXT,
        discount                 REAL DEFAULT 0.0,
        customer_selected        INTEGER DEFAULT 0,
        customer_brought         INTEGER DEFAULT 0,
        delivered                INTEGER DEFAULT 0,
        not_used                 INTEGER DEFAULT 0,
        FOREIGN KEY (estimate_id) REFERENCES estimates (estimate_id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_estimate_items_estimate_id ON estimate_items(estimate_id);")

    # =========================================================================
    # 8. DISCOUNTS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS discounts (
        discount_id         TEXT PRIMARY KEY,
        promo_name          TEXT NOT NULL,
        percentage_discount REAL DEFAULT 0.0,
        flat_discount       REAL DEFAULT 0.0,
        start_date          DATE,
        end_date            DATE,
        condition           TEXT
    );
    """)

    # =========================================================================
    # 9. PURCHASE ORDERS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS purchase_orders (
        purchase_order_items_id TEXT NOT NULL,
        purchase_order_id       TEXT NOT NULL,
        job_id                  TEXT NOT NULL,
        estimate_id             TEXT,
        estimate_items_id       TEXT,
        name                    TEXT NOT NULL,
        supplier_name           TEXT NOT NULL,
        brand                   TEXT,
        tier                    TEXT,
        supplier                TEXT,
        cost_price              REAL DEFAULT 0.0,
        selling_price           REAL DEFAULT 0.0,
        invoice_number          TEXT,
        created_date            TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        order_made_date         DATE,
        delivery_date           DATE,
        status                  TEXT DEFAULT 'created' CHECK(
                                    status IN ('created', 'send', 'ordered', 'delivered', 'cancelled', 'in_store')
                                ),
        PRIMARY KEY (purchase_order_items_id, purchase_order_id),
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE,
        FOREIGN KEY (estimate_id) REFERENCES estimates (estimate_id) ON DELETE SET NULL,
        FOREIGN KEY (estimate_items_id) REFERENCES estimate_items (estimate_items_id) ON DELETE SET NULL
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_purchase_orders_job ON purchase_orders(job_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_purchase_orders_po ON purchase_orders(purchase_order_id);")

    # =========================================================================
    # 10. SUPPLIERS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS suppliers (
        supplier_id     TEXT PRIMARY KEY,
        supplier_name   TEXT NOT NULL,
        specialist      TEXT,
        type            TEXT,
        phone_number    TEXT,
        whatsapp_number TEXT,
        email           TEXT,
        address         TEXT,
        delivery_terms  TEXT,
        notes           TEXT
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_suppliers_name ON suppliers(supplier_name);")

    # =========================================================================
    # 11. PARTS HISTORY TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS parts_history (
        parts_history_id TEXT PRIMARY KEY,
        name             TEXT NOT NULL,
        brand            TEXT,
        tier             TEXT,
        supplier         TEXT,
        cost_price       REAL DEFAULT 0.0,
        selling_price    REAL DEFAULT 0.0,
        invoice_number   TEXT,
        type             TEXT,
        job_id           TEXT,
        status           TEXT DEFAULT 'Queue' CHECK(status IN ('Queue', 'delivered')),
        version          TEXT,
        created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE SET NULL
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_parts_history_job ON parts_history(job_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_parts_history_name ON parts_history(name);")

    # =========================================================================
    # 12. ADDITIONAL TRACKERS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS additional_trackers (
        job_id     TEXT PRIMARY KEY,
        version    INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)

    # =========================================================================
    # 13. IMAGES TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS images (
        images_id   TEXT PRIMARY KEY,
        primary_id  TEXT NOT NULL,
        image_url   TEXT NOT NULL,
        image_type  TEXT NOT NULL,
        created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # =========================================================================
    # 14. EMPLOYEES TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        employee_id     TEXT PRIMARY KEY,
        first_name      TEXT NOT NULL,
        last_name       TEXT,
        age             INTEGER,
        role            TEXT NOT NULL,
        phone           TEXT,
        whatsapp_number TEXT,
        email           TEXT,
        type            TEXT,
        active          INTEGER DEFAULT 1 CHECK(active IN (0, 1))
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_employees_role ON employees(role);")

    # =========================================================================
    # 15. JOB TASKS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS job_tasks (
        task_id      TEXT PRIMARY KEY,
        job_id       TEXT NOT NULL,
        finding_id   TEXT,
        assigned_to  TEXT,
        category     TEXT NOT NULL,
        status       TEXT DEFAULT 'PENDING' CHECK(
                         status IN ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')
                     ),
        started_at   TIMESTAMP,
        completed_at TIMESTAMP,
        notes        TEXT,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE,
        FOREIGN KEY (finding_id) REFERENCES findings (finding_id) ON DELETE SET NULL
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_job_tasks_job_id ON job_tasks(job_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_job_tasks_finding_id ON job_tasks(finding_id);")

    # =========================================================================
    # 16. JOB PARTS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS job_parts (
        job_part_id      TEXT PRIMARY KEY,
        task_id          TEXT,
        job_id           TEXT NOT NULL,
        estimate_item_id TEXT,
        quantity         REAL DEFAULT 1.0,
        used             INTEGER DEFAULT 0 CHECK(used IN (0, 1)),
        FOREIGN KEY (task_id) REFERENCES job_tasks (task_id) ON DELETE SET NULL,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE,
        FOREIGN KEY (estimate_item_id) REFERENCES estimate_items (estimate_items_id) ON DELETE SET NULL
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_job_parts_job_id ON job_parts(job_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_job_parts_task_id ON job_parts(task_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_job_parts_estimate_item ON job_parts(estimate_item_id);")

    # =========================================================================
    # 17. QUALITY CHECKS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quality_checks (
        qc_id        TEXT PRIMARY KEY,
        job_id       TEXT NOT NULL,
        checked_by   TEXT NOT NULL,
        checked_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        result       TEXT NOT NULL CHECK(result IN ('PASS', 'FAIL', 'RE-INSPECT')),
        notes        TEXT,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_quality_checks_job_id ON quality_checks(job_id);")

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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_comm_pref_job_id ON communication_preference(job_id);")

    # =========================================================================
    # 19. INVOICES TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS invoices (
        invoice_id        TEXT PRIMARY KEY,
        job_id            TEXT NOT NULL,
        customer_id       TEXT,
        vehicle_id        TEXT,
        invoice_type      TEXT DEFAULT 'draft' CHECK(invoice_type IN ('draft', 'final')),
        version           INTEGER DEFAULT 1,
        payment_status    TEXT DEFAULT 'UNPAID' CHECK(payment_status IN ('UNPAID', 'PARTIAL', 'PAID')),
        promo_name        TEXT,
        discount_type     TEXT DEFAULT 'amount' CHECK(discount_type IN ('amount', 'percentage')),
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
    _ensure_column(cursor, "invoices", "version", "INTEGER DEFAULT 1")
    _ensure_column(cursor, "invoices", "payment_status", "TEXT DEFAULT 'UNPAID'")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoices_job_id ON invoices(job_id);")

    # =========================================================================
    # 20. INVOICE ITEMS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS invoice_items (
        invoice_item_id   TEXT PRIMARY KEY,
        invoice_id        TEXT NOT NULL,
        job_id            TEXT NOT NULL,
        item_type         TEXT NOT NULL,
        description       TEXT NOT NULL,
        part_type         TEXT,
        invoice_number    TEXT,
        cost_price        REAL DEFAULT 0.0,
        selling_price     REAL DEFAULT 0.0,
        line_total        REAL DEFAULT 0.0,
        FOREIGN KEY (invoice_id) REFERENCES invoices (invoice_id) ON DELETE CASCADE,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoice_items_invoice_id ON invoice_items(invoice_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoice_items_job_id ON invoice_items(job_id);")

    # =========================================================================
    # 21. PAYMENT TRACKING TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS payment_tracking (
        payment_id      INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id          TEXT NOT NULL,
        invoice_id      TEXT NOT NULL,
        date            TEXT NOT NULL,
        payment_amount  REAL NOT NULL DEFAULT 0.0,
        balance         REAL NOT NULL DEFAULT 0.0,
        status          TEXT NOT NULL DEFAULT 'UNPAID',
        method          TEXT NOT NULL,
        reference       TEXT,
        created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id) REFERENCES job_cards (job_id) ON DELETE CASCADE,
        FOREIGN KEY (invoice_id) REFERENCES invoices (invoice_id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_payment_tracking_job_id ON payment_tracking(job_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_payment_tracking_invoice_id ON payment_tracking(invoice_id);")

    # =========================================================================
    # 22. CAMPAIGNS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS campaigns (
        campaign_id      TEXT PRIMARY KEY,
        campaign_name    TEXT NOT NULL,
        services_included TEXT,
        terms            TEXT,
        valid_from       DATE,
        valid_until      DATE,
        labour_cost      REAL DEFAULT 0.0,
        consumables_cost REAL DEFAULT 0.0,
        discount_type    TEXT DEFAULT 'amount' CHECK(discount_type IN ('amount', 'percentage')),
        discount_value   REAL DEFAULT 0.0,
        is_deleted       INTEGER DEFAULT 0 CHECK(is_deleted IN (0, 1)),
        created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_campaigns_name ON campaigns(campaign_name);")

    # =========================================================================
    # 23. CAMPAIGN PARTS TABLE
    # =========================================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS campaign_parts (
        campaign_part_id TEXT PRIMARY KEY,
        campaign_id      TEXT NOT NULL,
        part_name        TEXT NOT NULL,
        quantity         REAL DEFAULT 1.0,
        unit_price       REAL DEFAULT 0.0,
        notes            TEXT,
        FOREIGN KEY (campaign_id) REFERENCES campaigns (campaign_id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_campaign_parts_campaign_id ON campaign_parts(campaign_id);")
    
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_database()
    print("Database schema initialized successfully!")