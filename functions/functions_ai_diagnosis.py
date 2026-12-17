from datetime import datetime
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from fpdf import FPDF

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_FALLBACK_PATH = PROJECT_ROOT / "database" / "burkin_auto.db"
AI_REPORTS_DIR = PROJECT_ROOT / "data" / "AI Report"
AI_ML_REPORTS_DIR = AI_REPORTS_DIR / "Malayalam"

MALAYALAM_CATEGORIES = [
    "Key Summaries and Flags",
    "Likely Root Causes",
    "Bay Diagnosis and Test Checklist",
    "Repair Safety and Final QC Checklist",
]

MALAYALAM_FONT_CANDIDATES = [
    PROJECT_ROOT / "assets" / "fonts" / "NotoSansMalayalam-Regular.ttf",
    PROJECT_ROOT / "fonts" / "NotoSansMalayalam-Regular.ttf",
    Path(r"C:\Windows\Fonts\Nirmala.ttf"),
    Path(r"C:\Windows\Fonts\NirmalaUI.ttf"),
    Path(r"C:\Windows\Fonts\Kartika.ttf"),
]


def _find_unicode_font() -> Path | None:
    for candidate in MALAYALAM_FONT_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def _get_db_connection() -> sqlite3.Connection:
    try:
        from database.database_schema import get_connection  # type: ignore
        return get_connection()
    except (ImportError, AttributeError):
        conn = sqlite3.connect(DB_FALLBACK_PATH, check_same_thread=False)
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn


def _has_value(val: Any) -> bool:
    if val is None:
        return False
    if isinstance(val, str) and not val.strip():
        return False
    return True


def _normalize_text(val: Any, allow_unicode: bool = True) -> str:
    if val is None:
        return ""
    text = str(val)
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u2026": "...",
        "\u2192": "->",
        "\u2705": "[OK]",
        "\u26a0": "[!]",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    if allow_unicode:
        return text
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _clean_pdf_line(text: str) -> str:
    cleaned = str(text)
    cleaned = re.sub(r"\$\^?\{?|\}\$", "", cleaned)
    cleaned = cleaned.replace("**", "").replace("__", "").replace("`", "")
    cleaned = re.sub(r"(?<!\w)\*(?!\*)|(?<!\*)\*(?!\w)", "", cleaned)
    if set(cleaned.strip().replace("|", "").replace("-", "").replace(":", "").replace(" ", "")) == set():
        return ""
    if "|" in cleaned:
        parts = [p.strip() for p in cleaned.strip("|").split("|") if p.strip()]
        cleaned = "  |  ".join(parts)
    return re.sub(r"\s+", " ", cleaned).strip()


def _shorten(text: str, max_len: int = 220) -> str:
    s = _clean_pdf_line(text)
    if len(s) <= max_len:
        return s
    return s[: max_len - 3].rsplit(" ", 1)[0] + "..."


def _sanitize_job_id(job_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", job_id.strip())


def ensure_ai_reports_dir() -> Path:
    AI_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    return AI_REPORTS_DIR


def ensure_ai_ml_reports_dir() -> Path:
    AI_ML_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    return AI_ML_REPORTS_DIR


def get_active_diagnosis_jobs() -> list[dict[str, Any]]:
    query = """
        SELECT
            jc.job_id,
            jc.stage,
            jc.status,
            jc.service_category,
            jc.customer_complaint,
            v.registration_number,
            v.make,
            v.model,
            v.year,
            c.first_name,
            c.last_name
        FROM job_cards jc
        LEFT JOIN vehicles v ON jc.vehicle_id = v.vehicle_id
        LEFT JOIN customers c ON jc.customer_id = c.customer_id
        WHERE UPPER(COALESCE(jc.stage, '')) NOT IN ('INVOICE', 'DELIVERY')
          AND UPPER(COALESCE(jc.status, '')) != 'CANCELLED'
        ORDER BY jc.created_date DESC, jc.job_id DESC
    """
    conn = _get_db_connection()
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(query).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_job_diagnostic_data(job_id: str) -> dict[str, Any]:
    job_query = """
        SELECT
            jc.job_id,
            jc.stage,
            jc.status,
            jc.service_category,
            jc.customer_complaint,
            jc.customer_notes,
            jc.priority,
            v.vehicle_id,
            v.registration_number,
            v.make,
            v.model,
            v.variant,
            v.year,
            v.odometer,
            v.vin,
            v.fuel_type
        FROM job_cards jc
        LEFT JOIN vehicles v ON jc.vehicle_id = v.vehicle_id
        WHERE jc.job_id = ?
    """
    findings_query = """
        SELECT
            finding_id,
            version,
            inspection_notes,
            diagnosis_done,
            finding,
            technician,
            severity,
            inspected_at
        FROM findings
        WHERE job_id = ?
          AND COALESCE(is_deleted, 0) = 0
        ORDER BY version ASC, inspected_at ASC
    """
    conn = _get_db_connection()
    conn.row_factory = sqlite3.Row
    try:
        job_row = conn.execute(job_query, (job_id,)).fetchone()
        finding_rows = conn.execute(findings_query, (job_id,)).fetchall()
        return {
            "job": dict(job_row) if job_row else {},
            "findings": [dict(r) for r in finding_rows],
        }
    finally:
        conn.close()


def build_ai_diagnosis_prompt(data: dict[str, Any], response_language: str = "English") -> str:
    job = data.get("job", {})
    findings_list = data.get("findings", [])
    lang = (response_language or "English").strip().lower()
    is_malayalam = lang in {"malayalam", "ml", "മലയാളം"}

    vehicle_lines: list[str] = []
    vehicle_fields = [
        ("Make", job.get("make")),
        ("Model", job.get("model")),
        ("Variant", job.get("variant")),
        ("Year", job.get("year")),
        (
            "Odometer",
            f"{job.get('odometer'):,} km/mi"
            if _has_value(job.get("odometer")) and isinstance(job.get("odometer"), (int, float))
            else job.get("odometer"),
        ),
        ("VIN", job.get("vin")),
        ("Fuel Type", job.get("fuel_type")),
    ]
    for label, val in vehicle_fields:
        if _has_value(val):
            vehicle_lines.append(f"- {label}: {str(val).strip()}")

    job_lines: list[str] = []
    job_fields = [
        ("Service Category", job.get("service_category")),
        ("Customer Complaint", job.get("customer_complaint")),
        ("Customer Notes", job.get("customer_notes")),
    ]
    for label, val in job_fields:
        if _has_value(val):
            job_lines.append(f"- {label}: {str(val).strip()}")

    finding_blocks: list[str] = []
    for idx, f in enumerate(findings_list, start=1):
        entry_lines: list[str] = []
        if _has_value(f.get("inspection_notes")):
            entry_lines.append(f"  - Inspection Notes: {str(f['inspection_notes']).strip()}")
        if _has_value(f.get("diagnosis_done")):
            entry_lines.append(f"  - Diagnosis Done: {str(f['diagnosis_done']).strip()}")
        if _has_value(f.get("finding")):
            entry_lines.append(f"  - Finding: {str(f['finding']).strip()}")

        if entry_lines:
            header = f"Finding #{idx}" + (f" ({f['finding_id']})" if _has_value(f.get("finding_id")) else "")
            finding_blocks.append(header + "\n" + "\n".join(entry_lines))

    if is_malayalam:
        language_instruction = (
            "Write your entire diagnostic analysis response in clear, natural Malayalam (മലയാളം) "
            "suitable for a Malayalam-speaking automotive floor technician. "
            "Keep technical terms, DTC codes, part names, and measurement units/readings (such as V, A, Ohm, psi, bar) "
            "clear and unambiguous alongside Malayalam explanations."
        )
    else:
        language_instruction = (
            "Write your entire diagnostic analysis response in clear, concise English."
        )

    sections: list[str] = [
        "You are a senior master automotive diagnostic technician and workshop advisor.",
        "Analyze the vehicle details, customer complaint, and workshop inspection records below, and present the diagnostic analysis in a clear, well-organized, easy-to-scan format for floor technicians.",
        language_instruction,
        "Use concise bullet points, bold key terms, and markdown tables where helpful so a technician can read it quickly in the bay without walls of text. Only state facts supported by the provided records or standard automotive principles; explicitly flag any conflicting notes, missing details, or unverified assumptions.",
    ]

    if vehicle_lines:
        sections.append("### Vehicle Information\n" + "\n".join(vehicle_lines))

    if job_lines:
        sections.append("### Job Card Details\n" + "\n".join(job_lines))

    if finding_blocks:
        sections.append("### Inspection & Findings Records\n" + "\n\n".join(finding_blocks))

    if is_malayalam:
        sections.append(
            "### Required Output Structure\n"
            "Write the response in Malayalam using these 5 structured headings:\n\n"
            "## 1. Quick Diagnostic Summary (ചുരുക്ക സംഗ്രഹം)\n"
            "- **പ്രധാന പ്രശ്നവും ബാധിക്കപ്പെട്ട സിസ്റ്റങ്ങളും:** ...\n"
            "- **വൈരുദ്ധ്യങ്ങൾ / പരിശോധിക്കേണ്ട വിവരങ്ങൾ:** ...\n"
            "- **മുൻഗണനയും അപകടസാധ്യതയും (Low / Medium / High / Critical):** ...\n\n"
            "## 2. Ranked Root Causes & Symptom Mapping (സാധ്യമായ കാരണങ്ങൾ)\n"
            "Present a markdown table with columns: `Rank`, `Likely Root Cause`, `Likelihood`, `How It Matches Complaint & Findings`, and `What Worsens If Ignored` (table cell content in Malayalam, ordered from most likely to least likely).\n\n"
            "## 3. Step-by-Step Diagnostic Workflow (പരിശോധനാ ഘട്ടങ്ങൾ - Bay Order)\n"
            "Number the steps in logical order from least invasive to deeper testing (വിഷ്വൽ/സുരക്ഷാ പരിശോധന -> സ്കാൻ ടൂൾ/DTC -> പവർ/ഗ്രൗണ്ട് ടെസ്റ്റ് -> കമ്പോണന്റ് ഐസൊലേഷൻ).\n\n"
            "## 4. Required Tests & Pass/Fail Benchmarks (ടെസ്റ്റുകളും മാനദണ്ഡങ്ങളും)\n"
            "Present a markdown table with columns: `Test / Check`, `How / Where to Test`, `Expected / Good Reading`, and `Fault / Abnormal Reading` (content in Malayalam with clear units/values).\n\n"
            "## 5. Recommended Repair & Post-Repair Verification (റിപ്പയർ, സുരക്ഷ & QC)\n"
            "- **ചെയ്യേണ്ട റിപ്പയർ ജോലികൾ:** ...\n"
            "- **സുരക്ഷാ മുൻകരുതലുകൾ:** ...\n"
            "- **റിപ്പയറിന് ശേഷമുള്ള പരിശോധനകൾ (QC):** ..."
        )
    else:
        sections.append(
            "### Required Output Structure\n"
            "Structure your response using these exact sections:\n\n"
            "## 1. Quick Diagnostic Summary\n"
            "- **Core Issue & Affected System(s):** Brief summary of the fault and system(s) involved.\n"
            "- **Data Conflicts / Notes to Verify:** Call out any mismatch between customer notes, inspection findings, or vehicle data (or state \"None noted\").\n"
            "- **Priority & Risk Level:** Low / Medium / High / Critical, with a one-line reason.\n\n"
            "## 2. Ranked Root Causes & Symptom Mapping\n"
            "Present a markdown table with columns: `Rank`, `Likely Root Cause`, `Likelihood`, `How It Matches Complaint & Findings`, and `What Worsens If Ignored`. Order from most likely to least likely.\n\n"
            "## 3. Step-by-Step Diagnostic Workflow (Bay Order)\n"
            "Number the steps in logical order from least invasive to deeper testing (e.g., visual/safety check -> scan tool/live data & DTCs -> power/ground/pinpoint tests -> component isolation). Keep each step action-oriented so a technician can follow it directly.\n\n"
            "## 4. Required Tests & Pass/Fail Benchmarks\n"
            "Present a markdown table with columns: `Test / Check`, `How / Where to Test`, `Expected / Good Reading`, and `Fault / Abnormal Reading`. Include relevant electrical, mechanical, fluid/pressure, or scan-tool checks.\n\n"
            "## 5. Recommended Repair & Post-Repair Verification\n"
            "- **Actionable Repairs:** Clear steps once root cause is confirmed.\n"
            "- **Safety Precautions:** Key workshop/electrical/lifting/fluid safety reminders.\n"
            "- **Post-Repair Checks (QC):** Exact functional checks and re-tests required before releasing the vehicle."
        )

    return "\n\n".join(sections)


def _extract_four_categories(ai_response_text: str) -> dict[str, list[str]]:
    buckets: dict[str, list[str]] = {cat: [] for cat in MALAYALAM_CATEGORIES}
    current_cat = "Key Summaries and Flags"

    for raw_line in (ai_response_text or "").replace("\r\n", "\n").split("\n"):
        cleaned = _clean_pdf_line(raw_line)
        if not cleaned:
            continue
        lower = cleaned.lower()

        if "quick diagnostic summary" in lower or "ചുരുക്ക സംഗ്രഹം" in lower or "key summary" in lower:
            current_cat = "Key Summaries and Flags"
            continue
        if "root cause" in lower or "സാധ്യമായ കാരണങ്ങൾ" in lower or "symptom mapping" in lower:
            current_cat = "Likely Root Causes"
            continue
        if (
            "workflow" in lower
            or "test" in lower
            or "benchmark" in lower
            or "പരിശോധനാ ഘട്ടങ്ങൾ" in lower
            or "ടെസ്റ്റുകളും മാനദണ്ഡങ്ങളും" in lower
        ):
            current_cat = "Bay Diagnosis and Test Checklist"
            continue
        if (
            "repair" in lower
            or "verification" in lower
            or "safety" in lower
            or "qc" in lower
            or "റിപ്പയർ" in lower
            or "സുരക്ഷ" in lower
        ):
            current_cat = "Repair Safety and Final QC Checklist"
            continue

        if lower.startswith("rank  |") or lower.startswith("test / check  |"):
            continue

        item = re.sub(r"^(\d+[\).\]]|[-*•])\s*", "", cleaned).strip()
        if item:
            buckets[current_cat].append(item)

    return buckets


def get_next_malayalam_report_version(job_id: str) -> int:
    ml_dir = ensure_ai_ml_reports_dir()
    safe_id = _sanitize_job_id(job_id)
    pattern = re.compile(rf"^{re.escape(safe_id)}_v(\d+)_ml\.txt$", re.IGNORECASE)

    versions: list[int] = []
    for file_path in ml_dir.iterdir():
        if file_path.is_file():
            match = pattern.match(file_path.name)
            if match:
                versions.append(int(match.group(1)))

    return (max(versions) + 1) if versions else 1


def save_malayalam_diagnosis_report_txt(
    job_id: str,
    diagnostic_data: dict[str, Any],
    ai_response_text: str,
    created_by: str = "",
) -> dict[str, Any]:
    """Save Malayalam AI response as a structured versioned .txt file with 4 categories."""
    ml_dir = ensure_ai_ml_reports_dir()
    version = get_next_malayalam_report_version(job_id)
    safe_id = _sanitize_job_id(job_id)
    txt_path = ml_dir / f"{safe_id}_v{version}_ml.txt"

    categories = _extract_four_categories(ai_response_text)
    job = diagnostic_data.get("job", {})
    updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    payload = {
        "job_id": job_id,
        "version": version,
        "updated_at": updated_at,
        "created_by": created_by or "",
        "vehicle": {
            "registration_number": job.get("registration_number") or "",
            "make": job.get("make") or "",
            "model": job.get("model") or "",
            "year": job.get("year") or "",
            "customer_complaint": job.get("customer_complaint") or "",
        },
        "categories": categories,
    }

    lines: list[str] = [
        f"JOB_ID: {job_id}",
        f"VERSION: v{version}",
        f"UPDATED_AT: {updated_at}",
        f"CREATED_BY: {created_by or ''}",
        "---STRUCTURED_JSON_START---",
        json.dumps(payload, ensure_ascii=False, indent=2),
        "---STRUCTURED_JSON_END---",
        "",
    ]

    for cat in MALAYALAM_CATEGORIES:
        lines.append(f"[{cat}]")
        items = categories.get(cat, [])
        if items:
            for item in items:
                lines.append(f"- {item}")
        else:
            lines.append("- (No items recorded)")
        lines.append("")

    txt_path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")

    return {
        "job_id": job_id,
        "version": version,
        "filename": txt_path.name,
        "path": str(txt_path),
        "updated_at": updated_at,
        "categories": categories,
    }


def parse_malayalam_report_file(file_path: Path) -> dict[str, Any]:
    raw = file_path.read_text(encoding="utf-8")
    json_match = re.search(
        r"---STRUCTURED_JSON_START---\s*(.*?)\s*---STRUCTURED_JSON_END---",
        raw,
        flags=re.DOTALL,
    )
    if json_match:
        try:
            parsed = json.loads(json_match.group(1))
            cats = parsed.get("categories", {})
            normalized_cats = {
                cat: [str(x).strip() for x in cats.get(cat, []) if str(x).strip()]
                for cat in MALAYALAM_CATEGORIES
            }
            return {
                "job_id": parsed.get("job_id", ""),
                "version": int(parsed.get("version", 1)),
                "updated_at": parsed.get("updated_at")
                or datetime.fromtimestamp(file_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "created_by": parsed.get("created_by", ""),
                "categories": normalized_cats,
                "raw_text": raw,
            }
        except Exception:
            pass

    cats_fallback: dict[str, list[str]] = {cat: [] for cat in MALAYALAM_CATEGORIES}
    current: str | None = None
    for line in raw.splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            header_name = s[1:-1].strip()
            current = header_name if header_name in cats_fallback else None
            continue
        if current and s.startswith("- "):
            item = s[2:].strip()
            if item and item != "(No items recorded)":
                cats_fallback[current].append(item)

    ver_match = re.search(r"_v(\d+)_ml\.txt$", file_path.name, flags=re.IGNORECASE)
    version = int(ver_match.group(1)) if ver_match else 1
    return {
        "job_id": "",
        "version": version,
        "updated_at": datetime.fromtimestamp(file_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        "created_by": "",
        "categories": cats_fallback,
        "raw_text": raw,
    }


def list_job_malayalam_reports(job_id: str) -> list[dict[str, Any]]:
    ml_dir = ensure_ai_ml_reports_dir()
    safe_id = _sanitize_job_id(job_id)
    pattern = re.compile(rf"^{re.escape(safe_id)}_v(\d+)_ml\.txt$", re.IGNORECASE)

    reports: list[dict[str, Any]] = []
    for file_path in ml_dir.iterdir():
        if file_path.is_file():
            match = pattern.match(file_path.name)
            if match:
                ver = int(match.group(1))
                stat = file_path.stat()
                parsed = parse_malayalam_report_file(file_path)
                reports.append(
                    {
                        "job_id": job_id,
                        "version": ver,
                        "filename": file_path.name,
                        "path": str(file_path),
                        "size_kb": round(stat.st_size / 1024, 1),
                        "updated_at": parsed.get("updated_at")
                        or datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                        "categories": parsed.get("categories", {}),
                    }
                )

    reports.sort(key=lambda r: r["version"], reverse=True)
    return reports


def get_latest_malayalam_report(job_id: str) -> dict[str, Any] | None:
    reports = list_job_malayalam_reports(job_id)
    return reports[0] if reports else None


def get_next_report_version(job_id: str) -> int:
    reports_dir = ensure_ai_reports_dir()
    safe_id = _sanitize_job_id(job_id)
    pattern = re.compile(rf"^{re.escape(safe_id)}_v(\d+)\.pdf$", re.IGNORECASE)

    versions: list[int] = []
    for file_path in reports_dir.iterdir():
        if file_path.is_file():
            match = pattern.match(file_path.name)
            if match:
                versions.append(int(match.group(1)))

    return (max(versions) + 1) if versions else 1


def list_job_ai_reports(job_id: str) -> list[dict[str, Any]]:
    reports_dir = ensure_ai_reports_dir()
    safe_id = _sanitize_job_id(job_id)
    pattern = re.compile(rf"^{re.escape(safe_id)}_v(\d+)\.pdf$", re.IGNORECASE)

    reports: list[dict[str, Any]] = []
    for file_path in reports_dir.iterdir():
        if file_path.is_file():
            match = pattern.match(file_path.name)
            if match:
                ver = int(match.group(1))
                stat = file_path.stat()
                reports.append(
                    {
                        "job_id": job_id,
                        "version": ver,
                        "filename": file_path.name,
                        "path": str(file_path),
                        "size_kb": round(stat.st_size / 1024, 1),
                        "updated_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                    }
                )

    reports.sort(key=lambda r: r["version"], reverse=True)
    return reports


class _DiagnosisPDF(FPDF):
    def __init__(self, job_id: str, version: int, vehicle_summary: str):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.unicode_font_path = _find_unicode_font()
        self.has_unicode = self.unicode_font_path is not None

        if self.has_unicode and self.unicode_font_path is not None:
            font_str = str(self.unicode_font_path)
            self.add_font("UniFont", "", font_str)
            self.add_font("UniFont", "B", font_str)
            self.add_font("UniFont", "I", font_str)
            self.base_family = "UniFont"
            if hasattr(self, "set_text_shaping"):
                try:
                    self.set_text_shaping(True)
                except Exception:
                    pass
        else:
            self.base_family = "Helvetica"

        self.job_id = _normalize_text(job_id, self.has_unicode)
        self.version = version
        self.vehicle_summary = _normalize_text(vehicle_summary, self.has_unicode)
        self.set_margins(14, 16, 14)
        self.set_auto_page_break(auto=True, margin=14)

    def _txt(self, val: Any) -> str:
        return _normalize_text(val, allow_unicode=self.has_unicode)

    def header(self) -> None:
        self.set_font(self.base_family, "B", 12)
        self.set_text_color(240, 90, 40)
        self.cell(0, 6, self._txt("BURKIN AUTOMOTIVE - BAY DIAGNOSIS SHEET"), ln=True)

        self.set_font(self.base_family, "", 8.5)
        self.set_text_color(70, 70, 70)
        meta = f"Job: {self.job_id}  |  v{self.version}"
        if self.vehicle_summary:
            meta += f"  |  {self.vehicle_summary}"
        self.cell(0, 5, self._txt(meta), ln=True)

        self.set_draw_color(240, 90, 40)
        self.set_line_width(0.5)
        self.line(14, self.get_y() + 1, 196, self.get_y() + 1)
        self.ln(4)

    def footer(self) -> None:
        self.set_y(-11)
        self.set_font(self.base_family, "I", 8)
        self.set_text_color(110, 110, 110)
        self.cell(
            0,
            6,
            self._txt(f"Job {self.job_id} (v{self.version})  -  Page {self.page_no()}/{{nb}}"),
            align="C",
        )

    def section_bar(self, title: str) -> None:
        self.ln(2.5)
        self.set_font(self.base_family, "B", 10)
        self.set_text_color(26, 26, 26)
        self.set_fill_color(239, 239, 235)
        self.cell(0, 6.5, self._txt(f" {title}"), ln=True, fill=True)
        self.ln(1.5)

    def kv_row(self, label: str, value: Any) -> None:
        if not _has_value(value):
            return
        self.set_x(self.l_margin + 1)
        self.set_font(self.base_family, "B", 9)
        self.set_text_color(40, 40, 40)
        lbl = self._txt(f"{label}: ")
        lbl_w = self.get_string_width(lbl) + 1
        self.cell(lbl_w, 4.8, lbl)

        self.set_font(self.base_family, "", 9)
        self.set_text_color(25, 25, 25)
        avail = self.w - self.r_margin - self.get_x()
        self.multi_cell(max(avail, 20), 4.8, self._txt(_shorten(str(value), 220)))

    def checklist_item(self, text: str) -> None:
        cleaned = _shorten(text, 240)
        if not cleaned:
            return
        self.set_x(self.l_margin + 2)
        y_top = self.get_y() + 0.8
        self.set_draw_color(50, 50, 50)
        self.set_line_width(0.35)
        self.rect(self.get_x(), y_top, 3.6, 3.6)

        self.set_x(self.l_margin + 8)
        self.set_font(self.base_family, "", 9)
        self.set_text_color(25, 25, 25)
        avail = self.w - self.r_margin - self.get_x()
        self.multi_cell(max(avail, 20), 5.2, self._txt(cleaned))
        self.ln(0.8)


def save_ai_diagnosis_report_pdf(
    job_id: str,
    diagnostic_data: dict[str, Any],
    ai_response_text: str,
    created_by: str = "",
) -> dict[str, Any]:
    reports_dir = ensure_ai_reports_dir()
    version = get_next_report_version(job_id)
    safe_id = _sanitize_job_id(job_id)
    pdf_path = reports_dir / f"{safe_id}_v{version}.pdf"

    job = diagnostic_data.get("job", {})
    findings = diagnostic_data.get("findings", [])

    veh_bits = [
        str(x).strip()
        for x in [job.get("year"), job.get("make"), job.get("model"), job.get("variant")]
        if _has_value(x)
    ]
    veh_summary = " ".join(veh_bits)
    if _has_value(job.get("registration_number")):
        veh_summary = f"{veh_summary} ({str(job.get('registration_number')).strip()})".strip()

    pdf = _DiagnosisPDF(job_id=job_id, version=version, vehicle_summary=veh_summary)
    pdf.alias_nb_pages()
    pdf.add_page()

    pdf.section_bar("1. Job & Vehicle Snapshot")
    pdf.kv_row("Vehicle", veh_summary)
    pdf.kv_row(
        "Odometer / Fuel",
        " / ".join(str(x).strip() for x in [job.get("odometer"), job.get("fuel_type")] if _has_value(x)),
    )
    pdf.kv_row("VIN", job.get("vin"))
    pdf.kv_row("Complaint", job.get("customer_complaint"))
    pdf.kv_row(
        "Service / Stage",
        " / ".join(str(x).strip() for x in [job.get("service_category"), job.get("stage")] if _has_value(x)),
    )

    finding_summaries = []
    for f in findings:
        for key in ("finding", "diagnosis_done", "inspection_notes"):
            if _has_value(f.get(key)):
                finding_summaries.append(_clean_pdf_line(str(f[key])))
    if finding_summaries:
        pdf.kv_row("Recorded Notes", " ; ".join(finding_summaries[:4]))

    meta_footer = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    if _has_value(created_by):
        meta_footer += f"  |  Tech/User: {created_by.strip()}"
    pdf.kv_row("Report Info", meta_footer)

    sections: dict[str, list[str]] = {
        "summary": [],
        "causes": [],
        "checks": [],
        "actions": [],
    }
    current_bucket = "summary"

    for raw_line in ai_response_text.replace("\r\n", "\n").split("\n"):
        line = _clean_pdf_line(raw_line)
        if not line:
            continue
        lower = line.lower()

        if "root cause" in lower or "likelihood" in lower or "symptom mapping" in lower:
            current_bucket = "causes"
            continue
        if (
            "workflow" in lower
            or "test" in lower
            or "benchmark" in lower
            or ("diagnostic" in lower and ("step" in lower or "required" in lower))
        ):
            current_bucket = "checks"
            continue
        if "repair" in lower or "verification" in lower or "safety" in lower or "qc" in lower:
            current_bucket = "actions"
            continue
        if "quick diagnostic summary" in lower or "required output structure" in lower:
            current_bucket = "summary"
            continue

        if lower.startswith("rank  |") or lower.startswith("test / check  |"):
            continue

        item = re.sub(r"^(\d+[\).\]]|[-*•])\s*", "", line).strip()
        if item:
            sections[current_bucket].append(item)

    if sections["summary"]:
        pdf.section_bar("2. Key Summary & Flags")
        for item in sections["summary"][:5]:
            pdf.checklist_item(item)

    if sections["causes"]:
        pdf.section_bar("3. Likely Root Causes (Check in Order)")
        for item in sections["causes"][:6]:
            pdf.checklist_item(item)

    if sections["checks"]:
        pdf.section_bar("4. Bay Diagnostic & Test Checklist")
        for item in sections["checks"][:10]:
            pdf.checklist_item(item)

    if sections["actions"]:
        pdf.section_bar("5. Repair, Safety & Final QC Checklist")
        for item in sections["actions"][:8]:
            pdf.checklist_item(item)

    pdf.output(str(pdf_path))

    return {
        "job_id": job_id,
        "version": version,
        "filename": pdf_path.name,
        "path": str(pdf_path),
    }