from io import BytesIO
import os
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, A4, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from functions.functions_generate_pdf import (
    BRAND_NAME_FONT,
    BRAND_TAGLINE_FONT,
    COLOR_LIGHT_GREY,
    COLOR_ORANGE,
    LOGO_PATH,
    PDF_LEFT_MARGIN,
    PDF_RIGHT_MARGIN,
    build_branded_pdf,
    get_pdf_styles,
)

# ==============================================================================
# 📐 SOP / NOTICE BOARD HEADER PROPORTIONS (GLOBAL CONFIG VARIABLES)
# ==============================================================================
SOP_LOGO_WIDTH = 78.0
SOP_LOGO_HEIGHT = 60.0
SOP_LOGO_TO_TEXT_GAP = 14.0

SOP_BRAND_NAME_SIZE = 20.0
SOP_BRAND_NAME_LEADING = 25.0
SOP_TAGLINE_SIZE = 10.0
SOP_TAGLINE_LEADING = 14.0

SOP_NAME_TO_TAGLINE_SPACE = 3.0
SOP_TAGLINE_TO_LINE_SPACE = 10.0
SOP_DIVIDER_THICKNESS = 2.0
SOP_DIVIDER_SPACE_BEFORE = 2.0
SOP_DIVIDER_SPACE_AFTER = 12.0

PAGE_SIZE_MAP = {
    "A4 (Standard Office / Notice - 210 × 297 mm)": A4,
    "A3 (Large Notice Board Poster - 297 × 420 mm)": A3,
    "Letter (8.5 × 11 in)": letter,
}

# Dropdown color choices -> Hex codes
COLOR_OPTIONS_MAP = {
    "Burkin Orange (#F05A28)": "#F05A28",
    "Jet Black (#1A1A1A)": "#1A1A1A",
    "Pure Black (#000000)": "#000000",
    "Charcoal Slate (#374151)": "#374151",
    "Navy Blue (#1E3A5F)": "#1E3A5F",
    "Royal Blue (#1D4ED8)": "#1D4ED8",
    "Forest Green (#166534)": "#166534",
    "Crimson Red (#B91C1C)": "#B91C1C",
    "Deep Purple (#6D28D9)": "#6D28D9",
}


def _resolve_hex(color_label_or_hex: str | None, fallback_hex: str) -> str:
    if not color_label_or_hex:
        return fallback_hex
    if color_label_or_hex in COLOR_OPTIONS_MAP:
        return COLOR_OPTIONS_MAP[color_label_or_hex]
    cleaned = color_label_or_hex.strip()
    if re.fullmatch(r"#[0-9A-Fa-f]{6}", cleaned):
        return cleaned
    return fallback_hex


def _format_inline_markup(text: str) -> str:
    """Converts **bold**, *italic*, `code`, and [color:#HEX]text[/color] into ReportLab tags."""
    safe = escape(text)
    safe = re.sub(
        r"\[color:(#[0-9A-Fa-f]{6})\](.+?)\[/color\]",
        r"<font color='\1'>\2</font>",
        safe,
    )
    safe = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", safe)
    safe = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", safe)
    safe = re.sub(r"`(.+?)`", r"<font name='Courier'>\1</font>", safe)
    return safe


def _build_styled_table(
    table_lines: list[str],
    printable_width: float,
    styles: dict,
    scale: float = 1.0,
    header_bg_hex: str = "#1A1A1A",
    content_hex: str = "#1A1A1A",
) -> Table | None:
    """Converts Markdown pipe-table lines into a branded ReportLab Table."""
    rows_raw = [
        ln.strip()
        for ln in table_lines
        if ln.strip().startswith("|") and ln.strip().endswith("|")
    ]
    if len(rows_raw) < 2:
        return None

    def _split(row_str: str) -> list[str]:
        return [c.strip() for c in row_str.strip("|").split("|")]

    headers = _split(rows_raw[0])
    col_count = len(headers)
    if col_count == 0:
        return None

    hdr_style = ParagraphStyle(
        "CustomTblHdr",
        parent=styles["table_header"],
        fontSize=9 * scale,
        leading=12 * scale,
        textColor=colors.white,
    )
    body_style = ParagraphStyle(
        "CustomTblBody",
        parent=styles["table_body"],
        fontSize=8.5 * scale,
        leading=11.5 * scale,
        textColor=colors.HexColor(content_hex),
    )

    table_data = [[Paragraph(_format_inline_markup(h), hdr_style) for h in headers]]

    for raw_r in rows_raw[2:]:
        cells = _split(raw_r)
        if not cells or all(re.fullmatch(r"[:\-\s]+", c or "") for c in cells):
            continue
        padded = [cells[i] if i < len(cells) else "" for i in range(col_count)]
        table_data.append([Paragraph(_format_inline_markup(c), body_style) for c in padded])

    if len(table_data) < 2:
        return None

    col_w = printable_width / col_count
    tbl = Table(table_data, colWidths=[col_w] * col_count, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_bg_hex)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_LIGHT_GREY]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5 * scale),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5 * scale),
                ("LEFTPADDING", (0, 0), (-1, -1), 6 * scale),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6 * scale),
            ]
        )
    )
    return tbl


def parse_rich_content_to_flowables(
    raw_text: str,
    printable_width: float,
    scale: float = 1.0,
    subject_color: str = "Burkin Orange (#F05A28)",
    content_color: str = "Jet Black (#1A1A1A)",
) -> list:
    """
    Parses structured text into ReportLab Platypus flowables using selected
    subject (heading) and content (body/list/table) colors.
    """
    styles = get_pdf_styles()
    subj_hex = _resolve_hex(subject_color, "#F05A28")
    cont_hex = _resolve_hex(content_color, "#1A1A1A")

    subj_rl_color = colors.HexColor(subj_hex)
    cont_rl_color = colors.HexColor(cont_hex)

    h1_style = ParagraphStyle(
        "CustomH1",
        parent=styles["title"],
        fontSize=15 * scale,
        leading=19 * scale,
        textColor=subj_rl_color,
        spaceBefore=6 * scale,
        spaceAfter=4 * scale,
    )
    h2_style = ParagraphStyle(
        "CustomH2",
        parent=styles["section_hdr"],
        fontSize=11.5 * scale,
        leading=15 * scale,
        textColor=subj_rl_color,
        spaceBefore=6 * scale,
        spaceAfter=3 * scale,
    )
    h3_style = ParagraphStyle(
        "CustomH3",
        parent=styles["section_hdr"],
        fontSize=10 * scale,
        leading=13.5 * scale,
        textColor=subj_rl_color,
        spaceBefore=4 * scale,
        spaceAfter=2 * scale,
    )
    body_style = ParagraphStyle(
        "CustomBody",
        parent=styles["normal"],
        fontSize=9.5 * scale,
        leading=13.5 * scale,
        textColor=cont_rl_color,
        spaceAfter=4 * scale,
    )
    bullet_style = ParagraphStyle(
        "CustomBullet",
        parent=body_style,
        leftIndent=14 * scale,
        firstLineIndent=-10 * scale,
        spaceAfter=3 * scale,
    )

    elements: list = []
    lines = (raw_text or "").replace("\r\n", "\n").split("\n")
    idx = 0

    while idx < len(lines):
        line = lines[idx]
        stripped = line.strip()

        if not stripped:
            elements.append(Spacer(1, 4 * scale))
            idx += 1
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            tbl_lines = []
            while idx < len(lines) and lines[idx].strip().startswith("|") and lines[idx].strip().endswith("|"):
                tbl_lines.append(lines[idx])
                idx += 1
            tbl = _build_styled_table(
                tbl_lines,
                printable_width,
                styles,
                scale=scale,
                header_bg_hex=subj_hex,
                content_hex=cont_hex,
            )
            if tbl:
                elements.append(Spacer(1, 3 * scale))
                elements.append(tbl)
                elements.append(Spacer(1, 5 * scale))
            continue

        if stripped in ("---", "***", "___"):
            elements.append(
                HRFlowable(
                    width="100%",
                    thickness=1,
                    color=colors.HexColor("#D0D0CC"),
                    spaceBefore=4 * scale,
                    spaceAfter=4 * scale,
                )
            )
            idx += 1
            continue

        if stripped.startswith("### "):
            elements.append(Paragraph(_format_inline_markup(stripped[4:].strip()), h3_style))
            idx += 1
            continue
        if stripped.startswith("## "):
            elements.append(Paragraph(_format_inline_markup(stripped[3:].strip()), h2_style))
            idx += 1
            continue
        if stripped.startswith("# "):
            elements.append(Paragraph(_format_inline_markup(stripped[2:].strip()), h1_style))
            idx += 1
            continue

        bullet_match = re.match(r"^[-*•]\s+(.+)$", stripped)
        if bullet_match:
            item_html = (
                f"<font color='{escape(subj_hex)}'><b>•</b></font>  "
                f"{_format_inline_markup(bullet_match.group(1))}"
            )
            elements.append(Paragraph(item_html, bullet_style))
            idx += 1
            continue

        num_match = re.match(r"^(\d+[\.\)])\s+(.+)$", stripped)
        if num_match:
            num_lbl = escape(num_match.group(1))
            item_html = (
                f"<font color='{escape(subj_hex)}'><b>{num_lbl}</b></font>  "
                f"{_format_inline_markup(num_match.group(2))}"
            )
            elements.append(Paragraph(item_html, bullet_style))
            idx += 1
            continue

        elements.append(Paragraph(_format_inline_markup(stripped), body_style))
        idx += 1

    return elements


def generate_letterhead_pdf(
    doc_title: str,
    doc_date: str,
    recipient_block: str,
    content_text: str,
    signatory_name: str = "",
    signatory_title: str = "",
    subject_color: str = "Burkin Orange (#F05A28)",
    content_color: str = "Jet Black (#1A1A1A)",
) -> BytesIO:
    """
    Generates an official Burkin Automotive letterhead PDF with subject/heading
    and content color styling, full header, and numbered brand footer.
    """
    styles = get_pdf_styles()
    usable_w = letter[0] - PDF_LEFT_MARGIN - PDF_RIGHT_MARGIN
    subj_hex = _resolve_hex(subject_color, "#F05A28")
    cont_hex = _resolve_hex(content_color, "#1A1A1A")

    body: list = []

    if doc_title.strip() or doc_date.strip():
        title_style = ParagraphStyle(
            "LhDocTitleColored",
            parent=styles["title"],
            textColor=colors.HexColor(subj_hex),
        )
        meta_left = Paragraph(
            f"<b>{escape(doc_title.strip())}</b>" if doc_title.strip() else "",
            title_style,
        )
        meta_right = Paragraph(
            f"<b>Date:</b> {escape(doc_date.strip())}" if doc_date.strip() else "",
            ParagraphStyle(
                "RightDate",
                parent=styles["meta"],
                alignment=2,
                textColor=colors.HexColor(cont_hex),
            ),
        )
        hdr_tbl = Table([[meta_left, meta_right]], colWidths=[usable_w * 0.7, usable_w * 0.3])
        hdr_tbl.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        body.append(hdr_tbl)

    if recipient_block.strip():
        rec_style = ParagraphStyle(
            "LhRecipientColored",
            parent=styles["meta"],
            textColor=colors.HexColor(cont_hex),
        )
        rec_lines = "<br/>".join(_format_inline_markup(ln) for ln in recipient_block.strip().splitlines())
        body.append(Paragraph(rec_lines, rec_style))
        body.append(Spacer(1, 8))

    body.extend(
        parse_rich_content_to_flowables(
            content_text,
            printable_width=usable_w,
            scale=1.0,
            subject_color=subject_color,
            content_color=content_color,
        )
    )

    if signatory_name.strip() or signatory_title.strip():
        sig_style = ParagraphStyle(
            "LhSigColored",
            parent=styles["normal"],
            textColor=colors.HexColor(cont_hex),
        )
        body.append(Spacer(1, 20))
        sig_html = "<b>For BURKIN AUTOMOTIVE</b><br/><br/><br/>"
        if signatory_name.strip():
            sig_html += f"<b>{escape(signatory_name.strip())}</b><br/>"
        if signatory_title.strip():
            sig_html += f"{escape(signatory_title.strip())}"
        body.append(Paragraph(sig_html, sig_style))

    return build_branded_pdf(body, include_header=True, include_footer=True)


def generate_notice_board_pdf(
    board_title: str,
    subtitle: str,
    content_text: str,
    page_size_label: str = "A4 (Standard Office / Notice - 210 × 297 mm)",
    subject_color: str = "Jet Black (#1A1A1A)",
    content_color: str = "Jet Black (#1A1A1A)",
    sop_logo_width: float = SOP_LOGO_WIDTH,
    sop_logo_height: float = SOP_LOGO_HEIGHT,
    sop_name_size: float = SOP_BRAND_NAME_SIZE,
    sop_tagline_size: float = SOP_TAGLINE_SIZE,
    sop_logo_to_text_gap: float = SOP_LOGO_TO_TEXT_GAP,
    sop_name_to_tagline_space: float = SOP_NAME_TO_TAGLINE_SPACE,
    sop_tagline_to_line_space: float = SOP_TAGLINE_TO_LINE_SPACE,
) -> BytesIO:
    """
    Generates a Notice Board / SOP PDF with ONLY Logo, Company Name (BURKIN AUTOMOTIVE),
    and Tagline (DRIVEN BY TRUST) at the top, using SOP-specific global sizes
    and spacing (no services line, address/contact/GSTIN block, or footer).
    """
    page_size = PAGE_SIZE_MAP.get(page_size_label, A4)
    scale = 1.28 if page_size == A3 else 1.0
    subj_hex = _resolve_hex(subject_color, "#1A1A1A")

    margin_x = 36 * scale
    margin_y = 32 * scale
    usable_w = page_size[0] - (2 * margin_x)

    buffer = BytesIO()
    styles = get_pdf_styles()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=page_size,
        leftMargin=margin_x,
        rightMargin=margin_x,
        topMargin=margin_y,
        bottomMargin=margin_y,
    )

    story: list = []

    logo_w = sop_logo_width * scale
    logo_h = sop_logo_height * scale
    name_sz = sop_name_size * scale
    name_lead = SOP_BRAND_NAME_LEADING * scale
    tag_sz = sop_tagline_size * scale
    tag_lead = SOP_TAGLINE_LEADING * scale
    col_gap = sop_logo_to_text_gap * scale
    sp_name_tag = sop_name_to_tagline_space * scale
    sp_tag_line = sop_tagline_to_line_space * scale

    name_para = Paragraph(
        f"<font face='{BRAND_NAME_FONT}' size='{name_sz}' color='#000000'>BURKIN</font>"
        f"<font face='{BRAND_NAME_FONT}' size='{name_sz}' color='#F05A28'> AUTOMOTIVE</font>",
        ParagraphStyle(
            "SopBrandName",
            parent=styles["normal"],
            fontSize=name_sz,
            leading=name_lead,
            spaceAfter=sp_name_tag,
        ),
    )
    tagline_para = Paragraph(
        f"<font face='{BRAND_TAGLINE_FONT}' size='{tag_sz}' color='#000000'>DRIVEN BY TRUST</font>",
        ParagraphStyle(
            "SopBrandTagline",
            parent=styles["normal"],
            fontSize=tag_sz,
            leading=tag_lead,
            spaceAfter=0,
        ),
    )

    text_stack = Table(
        [[name_para], [tagline_para]],
        colWidths=[usable_w - min(logo_w + col_gap, usable_w * 0.35)],
    )
    text_stack.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )

    logo_cell = (
        Image(LOGO_PATH, width=logo_w, height=logo_h)
        if os.path.exists(LOGO_PATH)
        else Paragraph("", styles["normal"])
    )

    left_col_w = min(logo_w + col_gap, usable_w * 0.35)
    top_header_table = Table(
        [[logo_cell, text_stack]],
        colWidths=[left_col_w, usable_w - left_col_w],
    )
    top_header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), sp_tag_line),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(top_header_table)
    story.append(
        HRFlowable(
            width="100%",
            thickness=SOP_DIVIDER_THICKNESS * scale,
            color=COLOR_ORANGE,
            spaceBefore=SOP_DIVIDER_SPACE_BEFORE * scale,
            spaceAfter=SOP_DIVIDER_SPACE_AFTER * scale,
        )
    )

    if board_title.strip():
        banner_style = ParagraphStyle(
            "BoardBanner",
            parent=styles["title"],
            fontSize=17 * scale,
            leading=22 * scale,
            textColor=colors.HexColor(subj_hex),
            spaceAfter=3 * scale,
        )
        story.append(Paragraph(escape(board_title.strip().upper()), banner_style))

    if subtitle.strip():
        sub_style = ParagraphStyle(
            "BoardSub",
            parent=styles["meta"],
            fontSize=10 * scale,
            leading=14 * scale,
            textColor=COLOR_ORANGE,
            spaceAfter=8 * scale,
        )
        story.append(Paragraph(f"<b>{escape(subtitle.strip())}</b>", sub_style))

    story.extend(
        parse_rich_content_to_flowables(
            content_text,
            printable_width=usable_w,
            scale=scale,
            subject_color=subject_color,
            content_color=content_color,
        )
    )

    doc.build(story)
    buffer.seek(0)
    return buffer