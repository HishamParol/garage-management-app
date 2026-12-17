from datetime import datetime
from io import BytesIO
import json
import re
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas as pdf_canvas

    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


st.set_page_config(page_title="Burkin Auto — WhatsApp & PDF Test", layout="wide")


def _normalize_wa_phone(raw_phone: str, default_country_code: str = "44") -> str:
    """Strips non-digits and formats UK/international numbers into digits-only format."""
    digits = re.sub(r"\D+", "", str(raw_phone or ""))
    if not digits:
        return ""
    cc = re.sub(r"\D+", "", str(default_country_code or ""))
    if cc == "44" and digits.startswith("0") and len(digits) == 11:
        return f"44{digits[1:]}"
    if cc and len(digits) == 10 and not digits.startswith(cc):
        return f"{cc}{digits}"
    return digits


def _build_sample_pdf(
    customer_name: str,
    job_id: str,
    doc_id: str,
    vehicle_info: str,
    total_text: str,
    notes: str,
) -> tuple[bytes, str]:
    """Generates a clean test PDF in memory using reportlab if available, else a minimal valid PDF."""
    if HAS_REPORTLAB:
        buf = BytesIO()
        c = pdf_canvas.Canvas(buf, pagesize=A4)
        _, height = A4

        y = height - 60
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, y, "BURKIN AUTOMOTIVE — TEST DOCUMENT")

        y -= 28
        c.setFont("Helvetica", 11)
        lines = [
            f"Generated At: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Customer Name: {customer_name or 'Customer'}",
            f"Job ID: {job_id or 'N/A'}",
            f"Document ID: {doc_id or 'N/A'}",
            f"Vehicle: {vehicle_info or 'N/A'}",
            f"Estimated Total: {total_text or 'N/A'}",
            "",
            "Notes / Message Summary:",
        ]
        for line in lines:
            c.drawString(50, y, line)
            y -= 18

        for raw_line in (notes or "").splitlines() or ["Test attachment generated from Streamlit."]:
            c.drawString(60, y, raw_line[:95])
            y -= 16
            if y < 60:
                c.showPage()
                c.setFont("Helvetica", 11)
                y = height - 60

        c.save()
        return buf.getvalue(), "reportlab"

    safe_summary = (
        f"Burkin Automotive Test PDF | Customer: {customer_name} | "
        f"Job: {job_id} | Doc: {doc_id} | Total: {total_text}"
    ).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    stream_content = f"BT /F1 12 Tf 50 750 Td ({safe_summary[:110]}) Tj ET".encode("latin-1", errors="replace")
    pdf_parts = [
        b"%PDF-1.4\n",
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream_content)} >> stream\n".encode("ascii")
        + stream_content
        + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        b"xref\n0 6\n0000000000 65535 f \n",
    ]
    body = b"".join(pdf_parts)
    xref_start = len(body)
    offsets = [
        0,
        body.find(b"1 0 obj"),
        body.find(b"2 0 obj"),
        body.find(b"3 0 obj"),
        body.find(b"4 0 obj"),
        body.find(b"5 0 obj"),
    ]
    xref_lines = [b"xref\n0 6\n0000000000 65535 f \n"] + [
        f"{off:010d} 00000 n \n".encode("ascii") for off in offsets[1:]
    ]
    trailer = (
        b"".join(xref_lines)
        + f"trailer << /Size 6 /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF\n".encode("ascii")
    )
    return body + trailer, "minimal_fallback"


st.title("🧪 WhatsApp Message & PDF Test Page")
st.caption("Test custom editable messages, generate or upload a PDF, copy text with one click, and reuse/open WhatsApp Web.")

left_col, right_col = st.columns([1.15, 1.0], gap="large")

with left_col:
    st.subheader("1. Sender, Recipient & Custom Message")

    s1, s2 = st.columns(2)
    with s1:
        sender_phone = st.text_input("Sender WhatsApp Number (Logged-in Account)", value="+44 7548433517", key="wa_test_sender")
        default_cc = st.text_input("Default Country Code", value="44", key="wa_test_cc")
    with s2:
        raw_phone = st.text_input("Recipient Phone", value="+44 7523457369", key="wa_test_phone")
        filename = st.text_input("PDF File Name", value="Burkin_Auto_Test_Estimate.pdf", key="wa_test_filename")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        customer_name = st.text_input("Customer Name", value="Customer", key="wa_test_cust_name")
    with c2:
        job_id = st.text_input("Job ID", value="BA-JOB-101", key="wa_test_job_id")
    with c3:
        doc_id = st.text_input("Estimate / Invoice ID", value="BA-EST-205", key="wa_test_doc_id")
    with c4:
        total_text = st.text_input("Total Amount", value="£160.00", key="wa_test_total")

    vehicle_info = st.text_input("Vehicle Info", value="Benz C Class (KL-11-90-BHUI)", key="wa_test_vehicle")

    template_msg = (
        f"Hello {customer_name.strip() or 'Customer'},\n"
        f"Here is your quotation ({doc_id.strip()}) for Job {job_id.strip()} "
        f"[{vehicle_info.strip()}].\n"
        f"Estimated Total: {total_text.strip()}\n"
        f"Please check the attached PDF and share your approval.\n"
        f"— Burkin Automotive"
    )

    if "wa_test_message" not in st.session_state:
        st.session_state["wa_test_message"] = template_msg

    t_col1, t_col2 = st.columns([1, 1])
    with t_col1:
        if st.button("↻ Refresh From Fields", key="wa_test_refresh_btn", use_container_width=True):
            st.session_state["wa_test_message"] = template_msg
            st.rerun()
    with t_col2:
        st.caption("Edit freely below before copying.")

    custom_message = st.text_area(
        "Custom Editable WhatsApp Message",
        key="wa_test_message",
        height=160,
    )

    st.subheader("2. PDF Source (Generated Test PDF or Upload)")
    pdf_mode = st.radio(
        "Choose PDF for testing:",
        ["Generate Sample PDF on This Page", "Upload Custom PDF"],
        horizontal=True,
        key="wa_test_pdf_mode",
    )

    active_pdf_bytes = b""
    pdf_source_note = ""

    if pdf_mode == "Generate Sample PDF on This Page":
        active_pdf_bytes, engine_used = _build_sample_pdf(
            customer_name=customer_name,
            job_id=job_id,
            doc_id=doc_id,
            vehicle_info=vehicle_info,
            total_text=total_text,
            notes=custom_message,
        )
        pdf_source_note = f"Generated in memory ({len(active_pdf_bytes):,} bytes, engine: {engine_used})"
    else:
        uploaded_file = st.file_uploader("Upload a PDF file", type=["pdf"], key="wa_test_uploader")
        if uploaded_file is not None:
            active_pdf_bytes = uploaded_file.getvalue()
            if not filename.strip() or filename == "Burkin_Auto_Test_Estimate.pdf":
                filename = uploaded_file.name
            pdf_source_note = f"Uploaded: {uploaded_file.name} ({len(active_pdf_bytes):,} bytes)"
        else:
            pdf_source_note = "No PDF uploaded yet."

    st.caption(pdf_source_note)

with right_col:
    st.subheader("3. Mini Window Preview, Copy & Actions")

    wa_sender = _normalize_wa_phone(sender_phone, default_country_code=default_cc)
    wa_phone = _normalize_wa_phone(raw_phone, default_country_code=default_cc)
    st.caption(f"**From:** `{wa_sender or 'Not set'}` • **To:** `{wa_phone or 'Invalid / Empty'}`")

    # WhatsApp Web URL opens chat if logged in, or shows QR login if not logged in
    wa_web_url = (
        f"https://web.whatsapp.com/send?phone={wa_phone}&text={quote(custom_message)}"
        if wa_phone
        else "https://web.whatsapp.com/"
    )
    js_url = json.dumps(wa_web_url)

    mini_window_html = f"""
    <div style="
        font-family: Inter, system-ui, -apple-system, sans-serif;
        background: #EFEAE2;
        border: 1px solid #D1C7BC;
        border-radius: 10px;
        padding: 12px;
        color: #111B21;
    ">
        <div style="
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
            background: #075E54;
            color: #FFFFFF;
            padding: 8px 12px;
            border-radius: 8px 8px 0 0;
            margin: -12px -12px 10px -12px;
            font-size: 13px;
            font-weight: 600;
        ">
            <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                WhatsApp → {wa_phone or customer_name or 'Customer'}
            </span>
            <div style="display: flex; gap: 6px; flex-shrink: 0;">
                <button
                    type="button"
                    onclick="navigator.clipboard.writeText(document.getElementById('wa_test_bubble').innerText).then(() => {{
                        this.innerText = 'Copied!';
                        setTimeout(() => this.innerText = 'Copy Message', 1500);
                    }})"
                    style="
                        background: #25D366;
                        color: #072E25;
                        border: none;
                        border-radius: 5px;
                        padding: 4px 10px;
                        font-size: 12px;
                        font-weight: 700;
                        cursor: pointer;
                    "
                >Copy Message</button>
                <button
                    type="button"
                    onclick="
                        const targetUrl = {js_url};
                        const existing = window.open('', 'burkin_wa_window');
                        if (existing && !existing.closed) {{
                            existing.location.href = targetUrl;
                            existing.focus();
                        }} else {{
                            const opened = window.open(targetUrl, 'burkin_wa_window');
                            if (!opened) {{
                                document.getElementById('wa_status_hint').innerText =
                                    'Popup blocked — allow popups for localhost or open https://web.whatsapp.com manually.';
                            }} else {{
                                opened.focus();
                            }}
                        }}
                    "
                    style="
                        background: #FFFFFF;
                        color: #075E54;
                        border: none;
                        border-radius: 5px;
                        padding: 4px 10px;
                        font-size: 12px;
                        font-weight: 700;
                        cursor: pointer;
                    "
                >Open WhatsApp</button>
            </div>
        </div>
        <div id="wa_test_bubble" style="
            background: #DCF8C6;
            padding: 10px 12px;
            border-radius: 8px;
            white-space: pre-wrap;
            font-size: 13px;
            line-height: 1.45;
            box-shadow: 0 1px 1px rgba(0,0,0,0.08);
        ">{custom_message}</div>
        <div id="wa_status_hint" style="
            font-size: 11px;
            color: #4A4A4A;
            margin-top: 6px;
        ">Reuses the <b>burkin_wa_window</b> tab if already open; otherwise opens WhatsApp Web (log in if prompted).</div>
    </div>
    """
    components.html(mini_window_html, height=255, scrolling=False)

    clean_pdf_name = (filename or "Document.pdf").strip()
    if not clean_pdf_name.lower().endswith(".pdf"):
        clean_pdf_name = f"{clean_pdf_name}.pdf"

    if active_pdf_bytes:
        st.download_button(
            label=f"📄 Download {clean_pdf_name}",
            data=active_pdf_bytes,
            file_name=clean_pdf_name,
            mime="application/pdf",
            key="wa_test_download_pdf",
            use_container_width=True,
        )
    else:
        st.button("📄 No PDF Ready", disabled=True, key="wa_test_no_pdf", use_container_width=True)

    st.info(
        f"**Fastest Send Workflow (from {sender_phone} to +{wa_phone or 'recipient'}):**\n"
        "1. Click **Copy Message** in the mini window.\n"
        "2. Click **Download ...pdf**.\n"
        "3. Click **Open WhatsApp** (reuses the open window or opens WhatsApp Web to log in).\n"
        "4. Paste (`Ctrl+V`) the message and **drag the downloaded PDF** from Chrome's download bar/shelf straight into the chat."
    )