from datetime import datetime
import json
from pathlib import Path
import re
from typing import Any

from fpdf import FPDF

from database.database_helper import run_query

PROJECT_ROOT = Path(__file__).resolve().parent.parent
QUOTE_AI_REPORTS_DIR = PROJECT_ROOT / "data" / "Quotation AI Reports"

FONT_CANDIDATES = [
    PROJECT_ROOT / "assets" / "fonts" / "NotoSansMalayalam-Regular.ttf",
    PROJECT_ROOT / "fonts" / "NotoSansMalayalam-Regular.ttf",
    Path(r"C:\Windows\Fonts\Nirmala.ttf"),
    Path(r"C:\Windows\Fonts\NirmalaUI.ttf"),
]


def ensure_quote_ai_reports_dir() -> Path:
    QUOTE_AI_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    return QUOTE_AI_REPORTS_DIR


def _has_val(val: Any) -> bool:
    if val is None:
        return False
    if isinstance(val, (list, dict)) and len(val) == 0:
        return False
    if isinstance(val, str) and not val.strip():
        return False
    return True


def _clean_text(text: str) -> str:
    s = str(text or "")
    s = s.replace("**", "").replace("__", "").replace("`", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _sanitize_id(val: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", (val or "").strip()) or "JOB"


def _find_ttf_font() -> Path | None:
    for p in FONT_CANDIDATES:
        if p.is_file():
            return p
    return None


def get_job_full_quote_context(job_id: str, version: int | None = None) -> dict[str, Any]:
    """Fetches current job, customer, vehicle, prior vehicle visits from job_cards, and findings."""
    job_df = run_query(
        """
        SELECT
            j.*,
            c.first_name,
            c.last_name,
            c.phone AS customer_phone,
            c.whatsapp_number AS customer_whatsapp,
            c.address AS customer_address,
            c.customer_type,
            v.registration_number,
            v.vin,
            v.make,
            v.model,
            v.variant,
            v.year,
            v.fuel_type,
            v.odometer AS vehicle_odometer
        FROM job_cards j
        LEFT JOIN customers c ON j.customer_id = c.customer_id
        LEFT JOIN vehicles v ON j.vehicle_id = v.vehicle_id
        WHERE j.job_id = ?
        LIMIT 1
        """,
        (job_id,),
    )
    job_record = job_df.iloc[0].to_dict() if not job_df.empty else {}

    vehicle_id = job_record.get("vehicle_id")
    previous_visits: list[dict[str, Any]] = []
    if _has_val(vehicle_id):
        hist_df = run_query(
            """
            SELECT
                job_id,
                created_date,
                delivery_date,
                service_category,
                customer_complaint,
                customer_notes,
                stage,
                status,
                diagnosis_fees,
                final_invoice_number,
                handover_notes
            FROM job_cards
            WHERE vehicle_id = ?
              AND job_id != ?
            ORDER BY created_date DESC, ROWID DESC
            """,
            (vehicle_id, job_id),
        )
        if not hist_df.empty:
            previous_visits = hist_df.to_dict(orient="records")

    if version is not None:
        findings_df = run_query(
            """
            SELECT
                finding_id,
                version,
                inspection_notes,
                diagnosis_done,
                finding,
                root_cause,
                severity,
                recommendation,
                technician,
                inspected_at
            FROM findings
            WHERE job_id = ?
              AND COALESCE(is_deleted, 0) = 0
            ORDER BY CASE WHEN version = ? THEN 0 ELSE 1 END, version DESC, inspected_at DESC
            """,
            (job_id, int(version)),
        )
    else:
        findings_df = run_query(
            """
            SELECT
                finding_id,
                version,
                inspection_notes,
                diagnosis_done,
                finding,
                root_cause,
                severity,
                recommendation,
                technician,
                inspected_at
            FROM findings
            WHERE job_id = ?
              AND COALESCE(is_deleted, 0) = 0
            ORDER BY version DESC, inspected_at DESC
            """,
            (job_id,),
        )

    findings_list = findings_df.to_dict(orient="records") if not findings_df.empty else []

    return {
        "job": job_record,
        "vehicle_id": vehicle_id,
        "has_visited_before": len(previous_visits) > 0,
        "previous_visits": previous_visits,
        "findings": findings_list,
    }


def build_quotation_ai_prompt(
    context: dict[str, Any],
    version: int = 1,
    extra_instructions: str = "",
) -> str:
    """Builds a focused prompt using inspection root_cause & recommendation for Malappuram parts/labour/time."""
    job = context.get("job", {})
    prev_visits = context.get("previous_visits", [])
    findings = context.get("findings", [])

    vehicle_lines: list[str] = []
    for label, val in [
        ("Registration Number", job.get("registration_number")),
        ("Make", job.get("make")),
        ("Model", job.get("model")),
        ("Variant", job.get("variant")),
        ("Year", job.get("year")),
        ("Fuel Type", job.get("fuel_type")),
        ("Odometer", f"{job.get('vehicle_odometer')} km" if _has_val(job.get("vehicle_odometer")) else None),
        ("VIN", job.get("vin")),
    ]:
        if _has_val(val):
            vehicle_lines.append(f"- {label}: {str(val).strip()}")

    job_lines: list[str] = []
    for label, val in [
        ("Job ID", job.get("job_id")),
        ("Estimate Version", f"v{version}"),
        ("Service Category", job.get("service_category")),
        ("Customer Complaint", job.get("customer_complaint")),
        ("Customer Notes", job.get("customer_notes")),
    ]:
        if _has_val(val):
            job_lines.append(f"- {label}: {str(val).strip()}")

    if prev_visits:
        hist_items = [
            f"{v.get('job_id')} ({v.get('created_date') or 'N/A'}): {v.get('customer_complaint') or ''}".strip(" :")
            for v in prev_visits[:5]
        ]
        history_block = f"- Visited Before: YES ({len(prev_visits)} prior job(s)) -> " + " ; ".join(hist_items)
    else:
        history_block = "- Visited Before: NO prior job cards found for this vehicle."

    rc_rec_blocks: list[str] = []
    for idx, f in enumerate(findings, start=1):
        fid = f.get("finding_id") or f"#{idx}"
        f_ver = f.get("version", "")
        rc_val = f.get("root_cause")
        rec_val = f.get("recommendation")
        find_val = f.get("finding")
        diag_val = f.get("diagnosis_done")

        lines = []
        if _has_val(rc_val):
            lines.append(f"  - Root Cause: {str(rc_val).strip()}")
        if _has_val(rec_val):
            lines.append(f"  - Recommended Action: {str(rec_val).strip()}")
        if _has_val(find_val):
            lines.append(f"  - Finding (context): {str(find_val).strip()}")
        if _has_val(diag_val):
            lines.append(f"  - Diagnosis Done (context): {str(diag_val).strip()}")

        if lines:
            rc_rec_blocks.append(f"Inspection Finding {fid} (v{f_ver}):\n" + "\n".join(lines))

    findings_block = "\n\n".join(rc_rec_blocks) if rc_rec_blocks else "- No root cause or recommendation recorded yet."

    prompt_parts = [
        "You are an automotive estimator for **Burkin Automotive** in **Malappuram, Kerala, India**.",
        "Focus primarily on the **Root Cause** and **Recommended Action** from the inspection findings below, supported by the vehicle details, customer complaint, and prior visit history.",
        "Estimate realistic **Malappuram, Kerala** market prices in **INR (₹)**.",
        "STRICT OUTPUT RULE: Output ONLY the two sections below. Do NOT include any introduction, summary, history commentary, strategy tips, or closing remarks.",
    ]

    if vehicle_lines:
        prompt_parts.append("### Vehicle Information\n" + "\n".join(vehicle_lines))
    if job_lines:
        prompt_parts.append("### Job Card Context\n" + "\n".join(job_lines))
    prompt_parts.append("### Prior Visit History\n" + history_block)
    prompt_parts.append("### Inspection Root Causes & Recommended Actions\n" + findings_block)

    if _has_val(extra_instructions):
        prompt_parts.append(f"### Additional Notes\n{extra_instructions.strip()}")

    prompt_parts.append(
        "### Output ONLY These Two Sections\n\n"
        "## Parts Required\n"
        "| Part Required | Brand | Estimated Cost (INR) | Justification |\n"
        "| --- | --- | --- | --- |\n"
        "| <part name & qty> | <preferred OEM / OES / aftermarket brand> | <₹ range or ₹ amount> | <why needed based on root cause & recommended action> |\n\n"
        "## Suggested Labour Cost & Estimated Time\n"
        "| Work Item | Suggested Labour Cost (INR) | Estimated Time |\n"
        "| --- | --- | --- |\n"
        "| <labour task> | <₹ range or ₹ amount> | <e.g., 1.5 - 2.5 hrs> |\n"
        "| **Total Suggested Labour** | **<total ₹ range>** | **<total estimated time>** |"
    )

    return "\n\n".join(prompt_parts)


def _parse_markdown_table(lines: list[str]) -> list[dict[str, str]]:
    table_lines = [ln.strip() for ln in lines if ln.strip().startswith("|") and ln.strip().endswith("|")]
    if len(table_lines) < 2:
        return []

    def _split_row(row_str: str) -> list[str]:
        return [cell.strip() for cell in row_str.strip("|").split("|")]

    headers = _split_row(table_lines[0])
    rows: list[dict[str, str]] = []
    for raw_row in table_lines[2:]:
        cells = _split_row(raw_row)
        if not cells or all(re.fullmatch(r"[:\-\s]+", c or "") for c in cells):
            continue
        row_dict: dict[str, str] = {}
        for i, h in enumerate(headers):
            key = h or f"Col {i + 1}"
            row_dict[key] = _clean_text(cells[i] if i < len(cells) else "")
        rows.append(row_dict)
    return rows


def parse_quotation_ai_response(raw_response: str) -> dict[str, Any]:
    """Parses AI response into Parts Required and Suggested Labour Cost & Estimated Time."""
    text = (raw_response or "").replace("\r\n", "\n").strip()
    if not text:
        return {
            "parts_rows": [],
            "labour_rows": [],
            "parts_bullets": [],
            "labour_bullets": [],
            "raw_text": "",
        }

    parts_lines: list[str] = []
    labour_lines: list[str] = []
    current: str | None = None

    for line in text.split("\n"):
        stripped = line.strip()
        lower = stripped.lower()

        if stripped.startswith("#"):
            if "part" in lower:
                current = "parts"
                continue
            if "labour" in lower or "labor" in lower or "time" in lower:
                current = "labour"
                continue
            current = None
            continue

        if current == "parts":
            parts_lines.append(line)
        elif current == "labour":
            labour_lines.append(line)

    parts_rows = _parse_markdown_table(parts_lines)
    labour_rows = _parse_markdown_table(labour_lines)

    def _bullets(lines: list[str]) -> list[str]:
        out: list[str] = []
        for ln in lines:
            s = ln.strip()
            if not s or s.startswith("|"):
                continue
            s = re.sub(r"^(\d+[\).\]]|[-*•])\s*", "", s)
            cleaned = _clean_text(s)
            if cleaned:
                out.append(cleaned)
        return out

    return {
        "parts_rows": parts_rows,
        "labour_rows": labour_rows,
        "parts_bullets": _bullets(parts_lines) if not parts_rows else [],
        "labour_bullets": _bullets(labour_lines) if not labour_rows else [],
        "raw_text": text,
    }


def _draw_pdf_table(
    pdf: FPDF,
    rows: list[dict[str, str]],
    family: str,
    safe_fn,
    header_fill: tuple[int, int, int] = (240, 238, 232),
    border_color: tuple[int, int, int] = (180, 178, 172),
    accent_color: tuple[int, int, int] = (240, 90, 40),
) -> None:
    """Draws a wrapped, multi-column table in FPDF from parsed table rows."""
    if not rows:
        return

    headers: list[str] = []
    for r in rows:
        for k in r.keys():
            if k not in headers:
                headers.append(k)
    if not headers:
        return

    usable_w = pdf.w - pdf.l_margin - pdf.r_margin
    col_count = len(headers)

    weights: list[float] = []
    for h in headers:
        hl = h.lower()
        if "justif" in hl or "desc" in hl:
            weights.append(1.45)
        elif "part" in hl or "work" in hl or "item" in hl:
            weights.append(1.2)
        elif "brand" in hl:
            weights.append(0.95)
        elif "time" in hl:
            weights.append(0.85)
        elif "cost" in hl or "price" in hl or "inr" in hl:
            weights.append(0.95)
        else:
            weights.append(1.0)

    total_w = sum(weights) or float(col_count)
    col_widths = [(w / total_w) * usable_w for w in weights]

    line_h = 4.4
    pad_y = 1.6

    def _cell_lines(text: str, width: float) -> list[str]:
        clean = safe_fn(text or "")
        if not clean:
            return [""]
        inner_w = max(width - 2.0, 4.0)
        lines = pdf.multi_cell(inner_w, line_h, clean, split_only=True)
        return lines if lines else [""]

    def _render_row(cells_text: list[str], is_header: bool = False, is_total: bool = False) -> None:
        prepared = [_cell_lines(cells_text[i] if i < len(cells_text) else "", col_widths[i]) for i in range(col_count)]
        max_lines = max(len(pl) for pl in prepared)
        row_h = max(max_lines * line_h + (pad_y * 2), 6.5)

        if pdf.get_y() + row_h > pdf.page_break_trigger:
            pdf.add_page()
            if not is_header:
                _render_row(headers, is_header=True)

        x_start = pdf.get_x()
        y_start = pdf.get_y()

        pdf.set_draw_color(*border_color)
        pdf.set_line_width(0.25)

        for i in range(col_count):
            cx = x_start + sum(col_widths[:i])
            cw = col_widths[i]

            if is_header:
                pdf.set_fill_color(*header_fill)
                pdf.set_text_color(26, 26, 26)
                pdf.set_font(family, "B", 8.3)
            elif is_total:
                pdf.set_fill_color(250, 248, 244)
                pdf.set_text_color(*accent_color)
                pdf.set_font(family, "B", 8.3)
            else:
                pdf.set_fill_color(255, 255, 255)
                pdf.set_text_color(25, 25, 25)
                pdf.set_font(family, "", 8.2)

            pdf.rect(cx, y_start, cw, row_h, style="DF")

            cell_content = "\n".join(prepared[i])
            pdf.set_xy(cx + 1.0, y_start + pad_y)
            pdf.multi_cell(cw - 2.0, line_h, cell_content, border=0)

        pdf.set_xy(x_start, y_start + row_h)

    _render_row(headers, is_header=True)

    for r in rows:
        vals = [r.get(h, "") for h in headers]
        joined_lower = " ".join(vals).lower()
        is_total_row = "total suggested labour" in joined_lower or "total labour" in joined_lower
        _render_row(vals, is_header=False, is_total=is_total_row)


def save_quotation_ai_result_pdf(
    job_id: str,
    version: int,
    parsed_result: dict[str, Any],
    vehicle_label: str = "",
    created_by: str = "",
) -> dict[str, Any]:
    """Saves processed Parts Required and Suggested Labour tables to a PDF."""
    out_dir = ensure_quote_ai_reports_dir()
    safe_job = _sanitize_id(job_id)

    existing_nums: list[int] = []
    pattern = re.compile(rf"^{re.escape(safe_job)}_v{int(version)}_quote_ai_(\d+)\.pdf$", re.IGNORECASE)
    for f in out_dir.iterdir():
        if f.is_file():
            m = pattern.match(f.name)
            if m:
                existing_nums.append(int(m.group(1)))
    next_seq = (max(existing_nums) + 1) if existing_nums else 1

    filename = f"{safe_job}_v{int(version)}_quote_ai_{next_seq:02d}.pdf"
    pdf_path = out_dir / filename

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(12, 14, 12)
    pdf.set_auto_page_break(auto=True, margin=14)

    font_path = _find_ttf_font()
    use_ttf = font_path is not None
    if use_ttf and font_path is not None:
        f_str = str(font_path)
        pdf.add_font("QuoteFont", "", f_str)
        pdf.add_font("QuoteFont", "B", f_str)
        family = "QuoteFont"
        if hasattr(pdf, "set_text_shaping"):
            try:
                pdf.set_text_shaping(True)
            except Exception:
                pass
    else:
        family = "Helvetica"

    def _safe(val: Any) -> str:
        txt = str(val or "").replace("₹", "Rs. ")
        if use_ttf:
            return txt
        return txt.encode("latin-1", errors="replace").decode("latin-1")

    pdf.add_page()
    pdf.set_font(family, "B", 13)
    pdf.set_text_color(240, 90, 40)
    pdf.cell(0, 7, _safe("BURKIN AUTOMOTIVE - PARTS & LABOUR ESTIMATE (MALAPPURAM)"), ln=True)

    pdf.set_font(family, "", 9)
    pdf.set_text_color(75, 75, 75)
    meta = f"Job: {job_id} | Est. v{version} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    if _has_val(vehicle_label):
        meta += f" | Vehicle: {vehicle_label}"
    if _has_val(created_by):
        meta += f" | By: {created_by}"
    pdf.cell(0, 5, _safe(meta), ln=True)
    pdf.ln(3)

    pdf.set_font(family, "B", 10.5)
    pdf.set_text_color(26, 26, 26)
    pdf.set_fill_color(240, 238, 232)
    pdf.cell(0, 6.5, _safe(" Parts Required"), ln=True, fill=True)
    pdf.ln(1.5)

    parts_rows = parsed_result.get("parts_rows", [])
    if parts_rows:
        _draw_pdf_table(pdf, parts_rows, family, _safe)
    elif parsed_result.get("parts_bullets"):
        pdf.set_font(family, "", 8.8)
        pdf.set_text_color(25, 25, 25)
        for b in parsed_result["parts_bullets"]:
            pdf.multi_cell(0, 5, _safe(f"• {b}"))
            pdf.ln(0.5)
    pdf.ln(3)

    pdf.set_font(family, "B", 10.5)
    pdf.set_text_color(26, 26, 26)
    pdf.set_fill_color(240, 238, 232)
    pdf.cell(0, 6.5, _safe(" Suggested Labour Cost & Estimated Time"), ln=True, fill=True)
    pdf.ln(1.5)

    labour_rows = parsed_result.get("labour_rows", [])
    if labour_rows:
        _draw_pdf_table(pdf, labour_rows, family, _safe)
    elif parsed_result.get("labour_bullets"):
        pdf.set_font(family, "", 8.8)
        pdf.set_text_color(25, 25, 25)
        for b in parsed_result["labour_bullets"]:
            pdf.multi_cell(0, 5, _safe(f"• {b}"))
            pdf.ln(0.5)

    payload = {
        "job_id": job_id,
        "version": int(version),
        "vehicle_label": vehicle_label,
        "created_by": created_by,
        "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "parsed_result": parsed_result,
    }
    pdf.set_font(family, "", 6)
    pdf.set_text_color(255, 255, 255)
    pdf.multi_cell(
        0,
        2.5,
        _safe(f"BURKIN_QUOTE_AI_META:{json.dumps(payload, ensure_ascii=False)}"),
    )

    pdf.output(str(pdf_path))

    return {
        "filename": filename,
        "path": str(pdf_path),
        "job_id": job_id,
        "version": int(version),
        "saved_at": payload["saved_at"],
        "parsed_result": parsed_result,
    }


def list_saved_quotation_ai_reports(job_id: str | None = None) -> list[dict[str, Any]]:
    """Lists saved Quotation AI PDFs, optionally filtered by job_id (newest first)."""
    out_dir = ensure_quote_ai_reports_dir()
    items: list[dict[str, Any]] = []
    safe_job = _sanitize_id(job_id) if job_id else None

    for file_path in out_dir.iterdir():
        if not file_path.is_file() or file_path.suffix.lower() != ".pdf":
            continue
        if safe_job and not file_path.name.lower().startswith(f"{safe_job.lower()}_"):
            continue

        stat = file_path.stat()
        items.append(
            {
                "filename": file_path.name,
                "path": str(file_path),
                "size_kb": round(stat.st_size / 1024, 1),
                "updated_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    items.sort(key=lambda x: x["updated_at"], reverse=True)
    return items


def load_saved_quotation_ai_report(pdf_path_str: str) -> dict[str, Any]:
    """Loads a saved Quotation AI PDF and extracts structured parsed_result if embedded."""
    p = Path(pdf_path_str)
    pdf_bytes = p.read_bytes()
    raw_latin = pdf_bytes.decode("latin-1", errors="ignore")

    marker = "BURKIN_QUOTE_AI_META:"
    if marker in raw_latin:
        after = raw_latin.split(marker, 1)[1]
        end_idx = after.rfind("}")
        if end_idx != -1:
            json_str = after[: end_idx + 1]
            try:
                meta = json.loads(json_str)
                if isinstance(meta, dict) and isinstance(meta.get("parsed_result"), dict):
                    return {
                        "filename": p.name,
                        "path": str(p),
                        "pdf_bytes": pdf_bytes,
                        "meta": meta,
                        "parsed_result": meta["parsed_result"],
                    }
            except Exception:
                pass

    return {
        "filename": p.name,
        "path": str(p),
        "pdf_bytes": pdf_bytes,
        "meta": {"saved_at": datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")},
        "parsed_result": parse_quotation_ai_response(""),
    }