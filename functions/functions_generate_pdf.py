import os
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ==============================================================================
# 🔤 FONT REGISTRATION (Montserrat)
# ==============================================================================
FONT_REGULAR_PATH = os.path.join("static", "fonts", "Montserrat-Regular.ttf")
FONT_BOLD_PATH = os.path.join("static", "fonts", "Montserrat-Bold.ttf")

if os.path.exists(FONT_REGULAR_PATH) and os.path.exists(FONT_BOLD_PATH):
    pdfmetrics.registerFont(TTFont("Montserrat", FONT_REGULAR_PATH))
    pdfmetrics.registerFont(TTFont("Montserrat-Bold", FONT_BOLD_PATH))
    FONT_FAMILY = "Montserrat"
else:
    FONT_FAMILY = "Helvetica"

# ==============================================================================
# 🎛️ HEADER CUSTOMIZATION & POSITIONING CONFIG VARIABLES
# ==============================================================================
LOGO_WIDTH = 80
LOGO_HEIGHT = 65
LOGO_PATH = os.path.join("static", "logo1.png")

BRAND_NAME_SIZE = 22
BRAND_TAGLINE_SIZE = 10
BRAND_SERVICES_SIZE = 8.5

BRAND_NAME_FONT = f"{FONT_FAMILY}-Bold"
BRAND_TAGLINE_FONT = FONT_FAMILY
BRAND_SERVICES_FONT = FONT_FAMILY

HEADER_SPACE_TITLE_TO_TAGLINE = 1
HEADER_SPACE_TAGLINE_TO_SERVICES = 1
HEADER_SPACE_SERVICES_TO_LINE = 10

# ==============================================================================
# 🦶 FOOTER CUSTOMIZATION CONFIG VARIABLES
# ==============================================================================
FOOTER_THANK_YOU = "Thank you for trusting Burkin Automotive with your vehicle!"
FOOTER_GSTIN = "32ABIFB0062G1Z0"
FOOTER_PHONE = "+91 9995992611"
FOOTER_EMAIL = "burkinautomotive@gmail.com"
FOOTER_INSTAGRAM = "@burkinautomotive"
FOOTER_FONT_SIZE = 7.2

# ==============================================================================
# 📐 PAGE MARGINS & SHARED COLOR PALETTE (Printable Width: 540 pts)
# ==============================================================================
PDF_TOP_MARGIN = 36
PDF_BOTTOM_MARGIN = 64
PDF_LEFT_MARGIN = 36
PDF_RIGHT_MARGIN = 36
PRINTABLE_WIDTH = 540

COLOR_BLACK = colors.black
COLOR_ORANGE = colors.HexColor("#F05A28")
COLOR_CHARCOAL = colors.black
COLOR_GRAPHITE = colors.black
COLOR_LIGHT_GREY = colors.HexColor("#EEF0F2")
COLOR_WHITE = colors.HexColor("#FFFFFF")
COLOR_DARK_GREY = colors.black


# ==============================================================================
# CUSTOM NUMBERED CANVAS FOR BRANDED FOOTER & PAGE X OF Y
# ==============================================================================
class NumberedCanvas(canvas.Canvas):
    """Draws a branded footer with GSTIN, contact, email, Instagram, and 'Page X of Y'."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_footer(num_pages)
            super().showPage()
        super().save()

    def draw_footer(self, page_count: int):
        page_width, _ = letter
        left_x = PDF_LEFT_MARGIN
        right_x = page_width - PDF_RIGHT_MARGIN
        line_y = 48

        self.saveState()

        self.setStrokeColor(COLOR_ORANGE)
        self.setLineWidth(1)
        self.line(left_x, line_y, right_x, line_y)

        # Left Line 1: Thank-you note
        self.setFont(f"{FONT_FAMILY}-Bold", FOOTER_FONT_SIZE)
        self.setFillColor(COLOR_BLACK)
        self.drawString(left_x, line_y - 11, FOOTER_THANK_YOU)

        # Left Line 2: GSTIN, Phone, Email, Instagram
        contact_line = (
            f"GSTIN: {FOOTER_GSTIN}  |  "
            f"Tel: {FOOTER_PHONE}  |  "
            f"Email: {FOOTER_EMAIL}  |  "
            f"IG: {FOOTER_INSTAGRAM}"
        )
        self.setFont(FONT_FAMILY, FOOTER_FONT_SIZE - 0.3)
        self.setFillColor(COLOR_BLACK)
        self.drawString(left_x, line_y - 22, contact_line)

        # Right Line 1: Page X of Y
        self.setFont(f"{FONT_FAMILY}-Bold", FOOTER_FONT_SIZE)
        self.setFillColor(COLOR_BLACK)
        self.drawRightString(right_x, line_y - 11, f"Page {self._pageNumber} of {page_count}")

        # Right Line 2: Brand Tagline
        self.setFont(FONT_FAMILY, FOOTER_FONT_SIZE - 0.5)
        self.setFillColor(COLOR_BLACK)
        self.drawRightString(right_x, line_y - 22, "BURKIN AUTOMOTIVE • DRIVEN BY TRUST")

        self.restoreState()


# ==============================================================================
# SHARED STYLES & HELPERS FOR ALL DOCUMENT TYPES (ESTIMATES, INVOICES, ETC.)
# ==============================================================================
def get_pdf_styles() -> dict:
    """Returns standardized ParagraphStyles so all documents share consistent branding."""
    base = getSampleStyleSheet()
    return {
        "normal": ParagraphStyle(
            "DocNormal",
            parent=base["Normal"],
            fontName=FONT_FAMILY,
            fontSize=9,
            leading=12,
            textColor=COLOR_BLACK,
        ),
        "title": ParagraphStyle(
            "DocTitle",
            parent=base["Heading1"],
            fontName=f"{FONT_FAMILY}-Bold",
            fontSize=15,
            leading=18,
            textColor=COLOR_ORANGE,
        ),
        "meta": ParagraphStyle(
            "DocMeta",
            parent=base["Normal"],
            fontName=FONT_FAMILY,
            fontSize=9,
            leading=13,
            textColor=COLOR_BLACK,
        ),
        "section_hdr": ParagraphStyle(
            "SectionHdr",
            parent=base["Normal"],
            fontName=f"{FONT_FAMILY}-Bold",
            fontSize=10,
            leading=14,
            textColor=COLOR_BLACK,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            parent=base["Normal"],
            fontName=f"{FONT_FAMILY}-Bold",
            fontSize=9,
            leading=12,
            textColor=COLOR_WHITE,
        ),
        "table_body": ParagraphStyle(
            "TableBody",
            parent=base["Normal"],
            fontName=FONT_FAMILY,
            fontSize=8.5,
            leading=12,
            textColor=COLOR_BLACK,
        ),
        "terms_title": ParagraphStyle(
            "TermsTitle",
            parent=base["Normal"],
            fontName=f"{FONT_FAMILY}-Bold",
            fontSize=9,
            leading=13,
            textColor=COLOR_BLACK,
        ),
        "terms_body": ParagraphStyle(
            "TermsBody",
            parent=base["Normal"],
            fontName=FONT_FAMILY,
            fontSize=7.5,
            leading=11.5,
            textColor=COLOR_BLACK,
        ),
        "header_contact": ParagraphStyle(
            "HeaderContact",
            parent=base["Normal"],
            fontName=FONT_FAMILY,
            fontSize=8,
            leading=13,
            textColor=COLOR_BLACK,
        ),
    }


def format_currency_pdf(val: float | str | None) -> str:
    """Formats numeric or range values cleanly for PDF output."""
    if val is None:
        return "Rs. 0.00"
    if isinstance(val, str):
        return val.replace("₹", "Rs. ")
    return f"Rs. {val:,.2f}"


def _build_company_header(styles: dict) -> list:
    """Builds the reusable Burkin Automotive logo, brand title, divider, and contact block."""
    elements = []

    brand_text_html = (
        f"<font face='{BRAND_NAME_FONT}' size='{BRAND_NAME_SIZE}' color='#000000'>BURKIN</font> "
        f"<font face='{BRAND_NAME_FONT}' size='{BRAND_NAME_SIZE}' color='#F05A28'> AUTOMOTIVE</font><br/>"
        f"<font size='{HEADER_SPACE_TITLE_TO_TAGLINE}'></font><br/>"
        f"<font face='{BRAND_TAGLINE_FONT}' size='{BRAND_TAGLINE_SIZE}' color='#000000'>DRIVEN BY TRUST</font><br/>"
        f"<font size='{HEADER_SPACE_TAGLINE_TO_SERVICES}'></font><br/>"
        f"<font face='{BRAND_SERVICES_FONT}' size='{BRAND_SERVICES_SIZE}' color='#000000'>MECHANICAL &nbsp;•&nbsp; ELECTRICAL &nbsp;•&nbsp; AC &nbsp;•&nbsp; DIAGNOSIS &nbsp;•&nbsp; DENTING &nbsp;•&nbsp; PAINTING</font>"
    )

    header_content_cols = []
    if os.path.exists(LOGO_PATH):
        try:
            header_content_cols.append(Image(LOGO_PATH, width=LOGO_WIDTH, height=LOGO_HEIGHT))
        except Exception:
            header_content_cols.append(Paragraph("", styles["meta"]))
    else:
        header_content_cols.append(Paragraph("", styles["meta"]))

    header_content_cols.append(Paragraph(brand_text_html, styles["normal"]))

    top_header_table = Table(
        [header_content_cols],
        colWidths=[LOGO_WIDTH + 15, PRINTABLE_WIDTH - (LOGO_WIDTH + 15)],
    )
    top_header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), HEADER_SPACE_SERVICES_TO_LINE),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    elements.append(top_header_table)

    elements.append(
        HRFlowable(width="100%", thickness=2, color=COLOR_ORANGE, spaceBefore=2, spaceAfter=6)
    )

    contact_info_text = (
        "📍 Periyambalam, Pulikkal, Malappuram, Kerala - 673637<br/>"
        "📞 Phone: +91 9995992611<br/>"
        "✉️ Email: burkinautomotive@gmail.com<br/>"
        "⚖️ GSTN: 32ABIFB0062G1Z0"
    )
    contact_table = Table(
        [[Paragraph(contact_info_text, styles["header_contact"])]],
        colWidths=[PRINTABLE_WIDTH],
    )
    contact_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    elements.append(contact_table)
    elements.append(Spacer(1, 4))

    return elements


# ==============================================================================
# MAIN REUSABLE PDF BUILDER FUNCTION
# ==============================================================================
def build_branded_pdf(
    body_elements: list,
    include_header: bool = True,
    include_footer: bool = True,
) -> BytesIO:
    """
    Wraps any list of ReportLab Platypus elements (`body_elements`) with the
    Burkin Automotive company header and numbered brand footer, returning a BytesIO buffer.
    """
    buffer = BytesIO()
    styles = get_pdf_styles()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=PDF_RIGHT_MARGIN,
        leftMargin=PDF_LEFT_MARGIN,
        topMargin=PDF_TOP_MARGIN,
        bottomMargin=PDF_BOTTOM_MARGIN if include_footer else PDF_TOP_MARGIN,
    )

    story = []
    if include_header:
        story.extend(_build_company_header(styles))

    story.extend(body_elements)

    if include_footer:
        doc.build(story, canvasmaker=NumberedCanvas)
    else:
        doc.build(story)

    buffer.seek(0)
    return buffer