from datetime import datetime, timedelta
import math
import pandas as pd

from database.database_helper import execute_commit, run_query


def _clean_text(val, default: str = "") -> str:
    """Converts None, NaN, or literal 'nan'/'none'/'null' into clean text."""
    if val is None:
        return default
    if isinstance(val, float) and math.isnan(val):
        return default
    text = str(val).strip()
    if text.lower() in ("", "nan", "none", "null", "n/a"):
        return default
    return text


def _get_table_columns(table_name: str) -> set[str]:
    """Returns lowercase column names for a SQLite table."""
    df = run_query(f"PRAGMA table_info({table_name});")
    if df.empty or "name" not in df.columns:
        return set()
    return {str(col).lower() for col in df["name"].tolist()}


def ensure_finance_tables() -> None:
    """Ensures optional expenses table exists for tracking garage overheads."""
    execute_commit("""
        CREATE TABLE IF NOT EXISTS expenses (
            expense_id      TEXT PRIMARY KEY,
            date            TEXT NOT NULL,
            category        TEXT NOT NULL,
            description     TEXT NOT NULL,
            amount          REAL NOT NULL DEFAULT 0.0,
            payment_method  TEXT DEFAULT 'Cash',
            reference       TEXT,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    execute_commit("CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(date);")


def add_garage_expense(
    expense_date: str,
    category: str,
    description: str,
    amount: float,
    payment_method: str = "Cash",
    reference: str = "",
) -> tuple[bool, str]:
    """Logs a garage overhead/operating expenditure row into expenses."""
    ensure_finance_tables()
    clean_desc = _clean_text(description)
    if not clean_desc:
        return False, "Please enter an expense description."
    if float(amount) <= 0:
        return False, "Expense amount must be greater than ₹0.00."

    exp_id = f"BA-EXP-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    ok = execute_commit(
        """
        INSERT INTO expenses (
            expense_id, date, category, description, amount, payment_method, reference, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
        """,
        (
            exp_id,
            _clean_text(expense_date, datetime.now().strftime("%Y-%m-%d")),
            _clean_text(category, "General Overhead"),
            clean_desc,
            round(float(amount), 2),
            _clean_text(payment_method, "Cash"),
            _clean_text(reference),
        ),
    )
    if not ok:
        return False, "Could not save expense entry."
    return True, exp_id


def get_incoming_final_invoices_summary(start_date: str, end_date: str) -> dict:
    """
    Captures Final Invoices (invoice_type = 'final') filtered by DATE(updated_at):
      - Separates subtotal, tax_amount, discount_amount, grand_total, advance_received
      - Aggregates by invoice_id and checks payment_status (PAID vs PARTIAL/UNPAID)
      - Returns KPI totals + DataFrame of pending/unpaid final invoices with job details
    """
    inv_cols = _get_table_columns("invoices")
    if not inv_cols:
        return {
            "total_final_invoices": 0,
            "subtotal": 0.0,
            "discount_amount": 0.0,
            "tax_amount": 0.0,
            "grand_total": 0.0,
            "advance_received": 0.0,
            "paid_invoice_total": 0.0,
            "paid_invoice_count": 0,
            "pending_invoice_total": 0.0,
            "pending_balance_total": 0.0,
            "pending_invoice_count": 0,
            "invoices_df": pd.DataFrame(),
            "pending_df": pd.DataFrame(),
        }

    pay_col = "COALESCE(i.payment_status, 'UNPAID')" if "payment_status" in inv_cols else "'UNPAID'"
    upd_col = "COALESCE(i.updated_at, i.created_at)" if "updated_at" in inv_cols else "i.created_at"

    query = f"""
        SELECT
            i.invoice_id,
            i.job_id,
            LOWER(TRIM(COALESCE(i.invoice_type, 'draft'))) AS invoice_type,
            UPPER(TRIM({pay_col})) AS payment_status,
            COALESCE(i.subtotal, 0.0) AS subtotal,
            COALESCE(i.discount_amount, 0.0) AS discount_amount,
            COALESCE(i.tax_amount, 0.0) AS tax_amount,
            COALESCE(i.grand_total, 0.0) AS grand_total,
            COALESCE(i.advance_received, 0.0) AS advance_received,
            COALESCE(i.balance_due, 0.0) AS balance_due,
            {upd_col} AS updated_at,
            i.created_at,
            TRIM(COALESCE(c.first_name, '') || ' ' || COALESCE(c.last_name, '')) AS customer_name,
            c.phone AS customer_phone,
            v.registration_number,
            TRIM(COALESCE(v.make, '') || ' ' || COALESCE(v.model, '')) AS vehicle_name
        FROM invoices i
        LEFT JOIN job_cards j ON i.job_id = j.job_id
        LEFT JOIN customers c ON COALESCE(i.customer_id, j.customer_id) = c.customer_id
        LEFT JOIN vehicles v ON COALESCE(i.vehicle_id, j.vehicle_id) = v.vehicle_id
        WHERE LOWER(TRIM(COALESCE(i.invoice_type, ''))) = 'final'
          AND DATE({upd_col}) BETWEEN DATE(?) AND DATE(?)
        ORDER BY {upd_col} DESC, i.invoice_id DESC;
    """
    df = run_query(query, (start_date, end_date))

    if df.empty:
        return {
            "total_final_invoices": 0,
            "subtotal": 0.0,
            "discount_amount": 0.0,
            "tax_amount": 0.0,
            "grand_total": 0.0,
            "advance_received": 0.0,
            "paid_invoice_total": 0.0,
            "paid_invoice_count": 0,
            "pending_invoice_total": 0.0,
            "pending_balance_total": 0.0,
            "pending_invoice_count": 0,
            "invoices_df": df,
            "pending_df": df,
        }

    # Aggregate by invoice_id to ensure unique invoice rollup
    agg_df = (
        df.groupby("invoice_id", as_index=False)
        .agg(
            job_id=("job_id", "first"),
            customer_name=("customer_name", "first"),
            customer_phone=("customer_phone", "first"),
            registration_number=("registration_number", "first"),
            vehicle_name=("vehicle_name", "first"),
            payment_status=("payment_status", "last"),
            subtotal=("subtotal", "max"),
            discount_amount=("discount_amount", "max"),
            tax_amount=("tax_amount", "max"),
            grand_total=("grand_total", "max"),
            advance_received=("advance_received", "max"),
            balance_due=("balance_due", "min"),
            updated_at=("updated_at", "max"),
        )
    )

    paid_mask = agg_df["payment_status"] == "PAID"
    pending_df = agg_df[~paid_mask].copy()

    return {
        "total_final_invoices": int(len(agg_df)),
        "subtotal": float(agg_df["subtotal"].sum()),
        "discount_amount": float(agg_df["discount_amount"].sum()),
        "tax_amount": float(agg_df["tax_amount"].sum()),
        "grand_total": float(agg_df["grand_total"].sum()),
        "advance_received": float(agg_df["advance_received"].sum()),
        "paid_invoice_total": float(agg_df.loc[paid_mask, "grand_total"].sum()),
        "paid_invoice_count": int(paid_mask.sum()),
        "pending_invoice_total": float(pending_df["grand_total"].sum()),
        "pending_balance_total": float(pending_df["balance_due"].sum()),
        "pending_invoice_count": int(len(pending_df)),
        "invoices_df": agg_df,
        "pending_df": pending_df,
    }


def get_payment_tracking_reconciliation(start_date: str, end_date: str) -> dict:
    """
    Aggregates payment_tracking by invoice_id:
      - Finds lowest balance per invoice_id
      - Takes SUM(payment_amount) = total money received via payment_tracking
      - Compares against billed final invoices (grand_total & advance_received)
      - Breaks down collections by payment method (QR Code, Card Payment, Cash, etc.)
    """
    pt_cols = _get_table_columns("payment_tracking")
    if not pt_cols:
        return {
            "total_money_received": 0.0,
            "lowest_balance_sum": 0.0,
            "by_invoice_df": pd.DataFrame(),
            "by_method_df": pd.DataFrame(),
            "raw_pt_df": pd.DataFrame(),
        }

    ts_col = "COALESCE(pt.created_at, pt.date)" if "created_at" in pt_cols else "pt.date"
    query = f"""
        SELECT
            pt.payment_id,
            pt.job_id,
            pt.invoice_id,
            pt.date,
            {ts_col} AS created_at,
            COALESCE(pt.payment_amount, 0.0) AS payment_amount,
            COALESCE(pt.balance, 0.0) AS balance,
            UPPER(TRIM(COALESCE(pt.status, 'UNPAID'))) AS status,
            COALESCE(pt.method, 'Unknown') AS method,
            COALESCE(pt.reference, '') AS reference,
            COALESCE(i.grand_total, 0.0) AS invoice_grand_total,
            COALESCE(i.advance_received, 0.0) AS invoice_advance_received
        FROM payment_tracking pt
        LEFT JOIN invoices i ON pt.invoice_id = i.invoice_id
        WHERE DATE({ts_col}) BETWEEN DATE(?) AND DATE(?)
        ORDER BY {ts_col} DESC, pt.payment_id DESC;
    """
    raw_df = run_query(query, (start_date, end_date))

    if raw_df.empty:
        return {
            "total_money_received": 0.0,
            "lowest_balance_sum": 0.0,
            "by_invoice_df": pd.DataFrame(),
            "by_method_df": pd.DataFrame(),
            "raw_pt_df": raw_df,
        }

    # Aggregate by invoice_id: lowest balance + sum of payment_amount
    by_invoice_df = (
        raw_df.groupby("invoice_id", as_index=False)
        .agg(
            job_id=("job_id", "first"),
            invoice_grand_total=("invoice_grand_total", "max"),
            invoice_advance_received=("invoice_advance_received", "max"),
            total_paid_tracked=("payment_amount", "sum"),
            lowest_balance=("balance", "min"),
            payment_count=("payment_id", "count"),
            last_payment_at=("created_at", "max"),
        )
    )
    by_invoice_df["derived_status"] = by_invoice_df["lowest_balance"].apply(
        lambda b: "PAID" if float(b) <= 0.01 else "PARTIAL"
    )

    by_method_df = (
        raw_df.groupby("method", as_index=False)
        .agg(
            transactions=("payment_id", "count"),
            total_received=("payment_amount", "sum"),
        )
        .sort_values("total_received", ascending=False)
    )

    return {
        "total_money_received": float(raw_df["payment_amount"].sum()),
        "lowest_balance_sum": float(by_invoice_df["lowest_balance"].sum()),
        "by_invoice_df": by_invoice_df,
        "by_method_df": by_method_df,
        "raw_pt_df": raw_df,
    }


def get_cash_flow_series(start_date: str, end_date: str, freq: str = "Day") -> pd.DataFrame:
    """
    Combines:
      - Actual Cash Inflow from payment_tracking (grouped by created_at)
      - Billed Final Invoices from invoices (grouped by updated_at)
      - Direct Parts Cost Outflow from parts_history (status='delivered', grouped by created_at)
      - Overhead Outflow from expenses (grouped by date)
    Aggregated by 'Day', 'Week', or 'Month'.
    """
    ensure_finance_tables()
    pt_cols = _get_table_columns("payment_tracking")
    inv_cols = _get_table_columns("invoices")

    pt_ts = "COALESCE(created_at, date)" if "created_at" in pt_cols else "date"
    inv_ts = "COALESCE(updated_at, created_at)" if "updated_at" in inv_cols else "created_at"

    pt_df = (
        run_query(
            f"""
            SELECT DATE({pt_ts}) AS dt, COALESCE(payment_amount, 0.0) AS cash_in
            FROM payment_tracking
            WHERE DATE({pt_ts}) BETWEEN DATE(?) AND DATE(?);
            """,
            (start_date, end_date),
        )
        if pt_cols
        else pd.DataFrame(columns=["dt", "cash_in"])
    )

    inv_df = (
        run_query(
            f"""
            SELECT DATE({inv_ts}) AS dt, COALESCE(grand_total, 0.0) AS billed_total
            FROM invoices
            WHERE LOWER(TRIM(COALESCE(invoice_type, ''))) = 'final'
              AND DATE({inv_ts}) BETWEEN DATE(?) AND DATE(?);
            """,
            (start_date, end_date),
        )
        if inv_cols
        else pd.DataFrame(columns=["dt", "billed_total"])
    )

    parts_df = run_query(
        """
        SELECT DATE(created_at) AS dt, COALESCE(cost_price, 0.0) AS parts_cost
        FROM parts_history
        WHERE LOWER(TRIM(COALESCE(status, ''))) = 'delivered'
          AND DATE(created_at) BETWEEN DATE(?) AND DATE(?);
        """,
        (start_date, end_date),
    )

    exp_df = run_query(
        """
        SELECT DATE(date) AS dt, COALESCE(amount, 0.0) AS overhead_cost
        FROM expenses
        WHERE DATE(date) BETWEEN DATE(?) AND DATE(?);
        """,
        (start_date, end_date),
    )

    frames = []
    for df_part, col_name in [
        (pt_df, "cash_in"),
        (inv_df, "billed_total"),
        (parts_df, "parts_cost"),
        (exp_df, "overhead_cost"),
    ]:
        if not df_part.empty:
            tmp = df_part.copy()
            tmp["dt"] = pd.to_datetime(tmp["dt"], errors="coerce")
            tmp = tmp.dropna(subset=["dt"])
            frames.append(tmp[["dt", col_name]])

    if not frames:
        return pd.DataFrame(
            columns=["Period", "Billed Final Invoices", "Actual Cash Received", "Total Outflow", "Net Cash Flow"]
        )

    combined = pd.concat(frames, ignore_index=True).fillna(0.0)

    if freq == "Month":
        combined["Period"] = combined["dt"].dt.to_period("M").astype(str)
    elif freq == "Week":
        combined["Period"] = combined["dt"].dt.to_period("W").apply(lambda p: str(p.start_time.date()))
    else:
        combined["Period"] = combined["dt"].dt.strftime("%Y-%m-%d")

    for col in ["cash_in", "billed_total", "parts_cost", "overhead_cost"]:
        if col not in combined.columns:
            combined[col] = 0.0

    grouped = (
        combined.groupby("Period", as_index=False)
        .agg(
            billed_total=("billed_total", "sum"),
            cash_in=("cash_in", "sum"),
            parts_cost=("parts_cost", "sum"),
            overhead_cost=("overhead_cost", "sum"),
        )
        .sort_values("Period")
    )
    grouped["Total Outflow"] = grouped["parts_cost"] + grouped["overhead_cost"]
    grouped["Net Cash Flow"] = grouped["cash_in"] - grouped["Total Outflow"]
    grouped = grouped.rename(
        columns={
            "billed_total": "Billed Final Invoices",
            "cash_in": "Actual Cash Received",
        }
    )
    return grouped[["Period", "Billed Final Invoices", "Actual Cash Received", "Total Outflow", "Net Cash Flow"]]


def get_parts_and_profitability_breakdown(start_date: str, end_date: str) -> dict:
    """
    Tracks:
      1. parts_history (status = 'delivered'): job_id, cost_price, selling_price, created_at
         -> Supplier Payable = SUM(cost_price)
         -> Parts Billed = SUM(selling_price)
         -> Parts Profit = Parts Billed - Supplier Payable
      2. Labour & Consumables revenue/profit from final invoice_items (or approved estimates fallback)
      3. Overhead expenses from expenses table
      4. Gross Profit & Net / Total Profit
    """
    ensure_finance_tables()

    parts_query = """
        SELECT
            ph.parts_history_id,
            ph.job_id,
            ph.name AS part_name,
            COALESCE(ph.brand, '') AS brand,
            COALESCE(ph.supplier, 'Unspecified Supplier') AS supplier,
            COALESCE(ph.type, 'supplier') AS source_type,
            COALESCE(ph.invoice_number, '') AS supplier_invoice,
            COALESCE(ph.cost_price, 0.0) AS cost_price,
            COALESCE(ph.selling_price, 0.0) AS selling_price,
            (COALESCE(ph.selling_price, 0.0) - COALESCE(ph.cost_price, 0.0)) AS part_profit,
            ph.created_at,
            v.registration_number
        FROM parts_history ph
        LEFT JOIN job_cards j ON ph.job_id = j.job_id
        LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
        WHERE LOWER(TRIM(COALESCE(ph.status, ''))) = 'delivered'
          AND DATE(ph.created_at) BETWEEN DATE(?) AND DATE(?)
        ORDER BY ph.created_at DESC, ph.ROWID DESC;
    """
    parts_df = run_query(parts_query, (start_date, end_date))

    supplier_payable = float(parts_df["cost_price"].sum()) if not parts_df.empty else 0.0
    parts_selling_total = float(parts_df["selling_price"].sum()) if not parts_df.empty else 0.0
    parts_profit = round(parts_selling_total - supplier_payable, 2)

    if not parts_df.empty:
        supplier_summary_df = (
            parts_df.groupby("supplier", as_index=False)
            .agg(
                parts_count=("parts_history_id", "count"),
                payable_cost=("cost_price", "sum"),
                billed_selling=("selling_price", "sum"),
                parts_profit=("part_profit", "sum"),
            )
            .sort_values("payable_cost", ascending=False)
        )
    else:
        supplier_summary_df = pd.DataFrame(
            columns=["supplier", "parts_count", "payable_cost", "billed_selling", "parts_profit"]
        )

    # Labour & Consumables from final invoice_items in period
    inv_cols = _get_table_columns("invoices")
    upd_col = "COALESCE(i.updated_at, i.created_at)" if "updated_at" in inv_cols else "i.created_at"
    items_df = run_query(
        f"""
        SELECT
            LOWER(TRIM(COALESCE(ii.item_type, ''))) AS item_type,
            COALESCE(ii.line_total, 0.0) AS line_total,
            COALESCE(ii.cost_price, 0.0) AS cost_price
        FROM invoice_items ii
        INNER JOIN invoices i ON ii.invoice_id = i.invoice_id
        WHERE LOWER(TRIM(COALESCE(i.invoice_type, ''))) = 'final'
          AND DATE({upd_col}) BETWEEN DATE(?) AND DATE(?);
        """,
        (start_date, end_date),
    )

    if not items_df.empty:
        labour_revenue = float(items_df.loc[items_df["item_type"] == "labour", "line_total"].sum())
        consumables_revenue = float(items_df.loc[items_df["item_type"] == "consumables", "line_total"].sum())
    else:
        # Fallback to approved estimates in date range if no final invoice items exist yet
        est_df = run_query(
            """
            SELECT
                COALESCE(SUM(COALESCE(labour_cost, 0.0)), 0.0) AS labour_cost,
                COALESCE(SUM(COALESCE(consumables_cost, 0.0)), 0.0) AS consumables_cost
            FROM estimates
            WHERE COALESCE(is_deleted, 0) = 0
              AND LOWER(TRIM(COALESCE(status, ''))) = 'approved'
              AND DATE(created_at) BETWEEN DATE(?) AND DATE(?);
            """,
            (start_date, end_date),
        )
        labour_revenue = float(est_df.iloc[0]["labour_cost"] or 0.0) if not est_df.empty else 0.0
        consumables_revenue = float(est_df.iloc[0]["consumables_cost"] or 0.0) if not est_df.empty else 0.0

    # Labour profit (100% direct margin before fixed payroll overhead)
    labour_profit = round(labour_revenue, 2)

    # Discounts given on final invoices in period
    disc_df = run_query(
        f"""
        SELECT COALESCE(SUM(COALESCE(i.discount_amount, 0.0)), 0.0) AS total_discount
        FROM invoices i
        WHERE LOWER(TRIM(COALESCE(i.invoice_type, ''))) = 'final'
          AND DATE({upd_col}) BETWEEN DATE(?) AND DATE(?);
        """,
        (start_date, end_date),
    )
    total_discounts = float(disc_df.iloc[0]["total_discount"] or 0.0) if not disc_df.empty else 0.0

    # Gross Profit = (Parts Profit + Labour Profit + Consumables Revenue) - Discounts
    gross_profit = round((parts_profit + labour_profit + consumables_revenue) - total_discounts, 2)

    # Overhead expenses
    exp_df = run_query(
        """
        SELECT expense_id, date, category, description, COALESCE(amount, 0.0) AS amount, payment_method, reference
        FROM expenses
        WHERE DATE(date) BETWEEN DATE(?) AND DATE(?)
        ORDER BY DATE(date) DESC, created_at DESC;
        """,
        (start_date, end_date),
    )
    overhead_expenses = float(exp_df["amount"].sum()) if not exp_df.empty else 0.0

    # Total (Net) Profit = Gross Profit - Overhead Expenses
    total_net_profit = round(gross_profit - overhead_expenses, 2)

    # Job-level profitability rollup
    job_profit_df = run_query(
        f"""
        SELECT
            j.job_id,
            TRIM(COALESCE(c.first_name, '') || ' ' || COALESCE(c.last_name, '')) AS customer_name,
            v.registration_number,
            COALESCE(i.subtotal, 0.0) AS invoice_subtotal,
            COALESCE(i.discount_amount, 0.0) AS discount,
            COALESCE(i.tax_amount, 0.0) AS tax,
            COALESCE(i.grand_total, 0.0) AS grand_total,
            UPPER(TRIM(COALESCE(i.payment_status, 'UNPAID'))) AS payment_status,
            COALESCE((
                SELECT SUM(COALESCE(ph.cost_price, 0.0))
                FROM parts_history ph
                WHERE ph.job_id = j.job_id
                  AND LOWER(TRIM(COALESCE(ph.status, ''))) = 'delivered'
            ), 0.0) AS parts_cost,
            COALESCE((
                SELECT SUM(COALESCE(ph.selling_price, 0.0))
                FROM parts_history ph
                WHERE ph.job_id = j.job_id
                  AND LOWER(TRIM(COALESCE(ph.status, ''))) = 'delivered'
            ), 0.0) AS parts_billed
        FROM invoices i
        INNER JOIN job_cards j ON i.job_id = j.job_id
        LEFT JOIN customers c ON j.customer_id = c.customer_id
        LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
        WHERE LOWER(TRIM(COALESCE(i.invoice_type, ''))) = 'final'
          AND DATE({upd_col}) BETWEEN DATE(?) AND DATE(?)
        ORDER BY {upd_col} DESC;
        """,
        (start_date, end_date),
    )
    if not job_profit_df.empty:
        job_profit_df["parts_profit"] = job_profit_df["parts_billed"] - job_profit_df["parts_cost"]
        job_profit_df["ex_tax_revenue"] = job_profit_df["grand_total"] - job_profit_df["tax"]
        job_profit_df["job_gross_profit"] = job_profit_df["ex_tax_revenue"] - job_profit_df["parts_cost"]

    return {
        "supplier_payable": supplier_payable,
        "parts_selling_total": parts_selling_total,
        "parts_profit": parts_profit,
        "labour_revenue": labour_revenue,
        "labour_profit": labour_profit,
        "consumables_revenue": consumables_revenue,
        "total_discounts": total_discounts,
        "gross_profit": gross_profit,
        "overhead_expenses": overhead_expenses,
        "total_net_profit": total_net_profit,
        "parts_df": parts_df,
        "supplier_summary_df": supplier_summary_df,
        "expenses_df": exp_df,
        "job_profit_df": job_profit_df,
    }