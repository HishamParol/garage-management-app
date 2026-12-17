import base64
from datetime import date
import streamlit as st
import streamlit.components.v1 as components

from functions.functions_custom_docs import (
    COLOR_OPTIONS_MAP,
    PAGE_SIZE_MAP,
    generate_letterhead_pdf,
    generate_notice_board_pdf,
)

st.set_page_config(page_title="Document & SOP Studio", layout="wide")

COLOR_BG = "#F9F9F6"
COLOR_TEXT = "#1A1A1A"
COLOR_MUTED = "#5C5C57"
COLOR_ACCENT = "#F05A28"
COLOR_BORDER = "#DCDCD6"

COLOR_CHOICES = list(COLOR_OPTIONS_MAP.keys())

st.markdown(f"""
    <style>
        html, body, [data-testid="stAppViewContainer"], .stApp {{
            background-color: {COLOR_BG} !important;
            color: {COLOR_TEXT} !important;
        }}
        .main-header {{
            font-size: 1.8rem;
            font-weight: 700;
            color: {COLOR_ACCENT};
            margin-bottom: 0.2rem;
        }}
        .sub-text {{
            font-size: 0.95rem;
            color: {COLOR_MUTED};
            margin-bottom: 1.2rem;
        }}
    </style>
""", unsafe_allow_html=True)


def _preview_pdf(pdf_bytes: bytes, key: str, height: int = 620) -> None:
    if hasattr(st, "pdf"):
        st.pdf(pdf_bytes, height=height, key=key)
        return
    b64 = base64.b64encode(pdf_bytes).decode("utf-8")
    components.html(
        f'<iframe src="data:application/pdf;base64,{b64}" width="100%" height="{height}" '
        f'style="border:1px solid {COLOR_BORDER}; border-radius:8px; background:#FFF;"></iframe>',
        height=height + 16,
    )


st.markdown('<div class="main-header">Custom Document & SOP Studio</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-text">Generate branded company letterhead documents or clean printable SOPs & notices for the workshop board.</div>',
    unsafe_allow_html=True,
)

with st.expander("Formatting Guide (Use these symbols in your content)", expanded=False):
    st.markdown(
        """
        - `# Main Heading` | `## Section Heading` | `### Sub-Heading` *(uses Subject Color dropdown)*
        - `**Bold Text**` | `*Italic Text*` *(uses Content Color dropdown)*
        - `- Bullet item` (for bulleted lists) | `1. Numbered step` (for sequential SOP steps)
        - `---` (draws a clean horizontal divider line)
        - Markdown tables:
          ```text
          | Stage | Owner | Responsibility |
          | --- | --- | --- |
          | Inspection | Supervisor | Verify initial vehicle checklist |
          ```
        """
    )

tab_letterhead, tab_notice = st.tabs([
    "1. Official Company Letterhead (Full Header & Footer)",
    "2. Notice Board & SOP Poster (Logo + Tagline Only)",
])

# ==============================================================================
# TAB 1: FULL COMPANY LETTERHEAD DOCUMENT
# ==============================================================================
with tab_letterhead:
    col_in, col_out = st.columns([1.15, 1], gap="large")

    with col_in:
        st.subheader("Letterhead Document Builder")
        c1, c2 = st.columns([2, 1])
        with c1:
            lh_title = st.text_input(
                "Subject / Document Title",
                value="EMPLOYMENT & ROLE AGREEMENT",
                key="lh_doc_title",
            )
        with c2:
            lh_date = st.text_input(
                "Document Date",
                value=date.today().strftime("%d/%m/%Y"),
                key="lh_doc_date",
            )

        clr1, clr2 = st.columns(2)
        with clr1:
            lh_subj_color = st.selectbox(
                "Subject & Headings Color",
                options=COLOR_CHOICES,
                index=0,  # Burkin Orange (#F05A28)
                key="lh_subj_color",
            )
        with clr2:
            lh_cont_color = st.selectbox(
                "Content & Body Color",
                options=COLOR_CHOICES,
                index=1,  # Jet Black (#1A1A1A)
                key="lh_cont_color",
            )

        lh_recipient = st.text_area(
            "Recipient / Employee / Party Details (Optional)",
            value="To:\n**[Full Name]**\nDesignation: [Role Title]\nAddress: [Address]",
            height=90,
            key="lh_recipient",
        )

        default_lh_body = (
            "## 1. Purpose & Role Overview\n"
            "This document confirms the official appointment and operational responsibilities at **Burkin Automotive**, Malappuram.\n\n"
            "## 2. Key Responsibilities\n"
            "- Execute assigned duties across the workshop workflow accurately and on time.\n"
            "- Record all customer details, findings, and approvals inside the garage management system.\n"
            "- Maintain strict confidentiality regarding customer records, supplier pricing, and internal software.\n\n"
            "## 3. Schedule & Terms\n"
            "| Parameter | Details |\n"
            "| --- | --- |\n"
            "| Work Location | Malappuram Workshop / Remote |\n"
            "| Reporting To | Managing Partner |\n"
            "| Notice Period | 30 Days Written Notice |\n"
        )

        lh_content = st.text_area(
            "Document Content (Supports Headings, Bold, Lists & Tables)",
            value=default_lh_body,
            height=270,
            key="lh_content_body",
        )

        s1, s2 = st.columns(2)
        with s1:
            lh_sig_name = st.text_input("Signatory Name (Optional)", value="Managing Partner", key="lh_sig_name")
        with s2:
            lh_sig_title = st.text_input("Signatory Designation (Optional)", value="Burkin Automotive", key="lh_sig_title")

        if st.button("Generate Letterhead PDF", type="primary", use_container_width=True, key="btn_gen_lh"):
            pdf_buf = generate_letterhead_pdf(
                doc_title=lh_title,
                doc_date=lh_date,
                recipient_block=lh_recipient,
                content_text=lh_content,
                signatory_name=lh_sig_name,
                signatory_title=lh_sig_title,
                subject_color=lh_subj_color,
                content_color=lh_cont_color,
            )
            st.session_state["lh_pdf_bytes"] = pdf_buf.getvalue()
            st.session_state["lh_pdf_name"] = f"{lh_title.strip().replace(' ', '_') or 'Burkin_Letterhead'}.pdf"

    with col_out:
        st.subheader("PDF Preview & Download")
        if "lh_pdf_bytes" in st.session_state:
            st.download_button(
                label=f"Download {st.session_state['lh_pdf_name']}",
                data=st.session_state["lh_pdf_bytes"],
                file_name=st.session_state["lh_pdf_name"],
                mime="application/pdf",
                use_container_width=True,
                key="dl_lh_pdf",
            )
            _preview_pdf(st.session_state["lh_pdf_bytes"], key="prev_lh_pdf", height=640)
        else:
            st.info("Fill in your content on the left and click **Generate Letterhead PDF** to preview and download.")

# ==============================================================================
# TAB 2: NOTICE BOARD / SOP POSTER (LOGO + NAME + TAGLINE ONLY)
# ==============================================================================
with tab_notice:
    nb_in, nb_out = st.columns([1.15, 1], gap="large")

    with nb_in:
        st.subheader("Workshop Notice Board / SOP Builder")

        p1, p2 = st.columns([1.4, 1])
        with p1:
            nb_title = st.text_input(
                "Subject / Notice / SOP Title",
                value="STANDARD OPERATING PROCEDURE: VEHICLE INSPECTION",
                key="nb_title",
            )
        with p2:
            nb_size = st.selectbox(
                "Print Paper Size",
                options=list(PAGE_SIZE_MAP.keys()),
                index=0,
                key="nb_page_size",
            )

        nb_clr1, nb_clr2 = st.columns(2)
        with nb_clr1:
            nb_subj_color = st.selectbox(
                "Subject & Headings Color",
                options=COLOR_CHOICES,
                index=1,  # Jet Black (#1A1A1A)
                key="nb_subj_color",
            )
        with nb_clr2:
            nb_cont_color = st.selectbox(
                "Content & Body Color",
                options=COLOR_CHOICES,
                index=1,  # Jet Black (#1A1A1A)
                key="nb_cont_color",
            )

        nb_subtitle = st.text_input(
            "Department / Effective Label (Optional)",
            value="ALL WORKSHOP BAYS & TECHNICIANS • MANDATORY COMPLIANCE",
            key="nb_subtitle",
        )

        default_sop_body = (
            "## 1. Pre-Inspection Check\n"
            "1. Verify Job Card number and customer complaint before lifting the vehicle.\n"
            "2. Place fender covers, seat covers, and floor mats before entering the cabin.\n\n"
            "## 2. Inspection & Diagnosis Standards\n"
            "- Complete every item on the multi-point inspection checklist—**no skipped steps**.\n"
            "- Capture clear photos of worn or damaged parts and attach them to the Job Card.\n"
            "- Report root causes to the **Workshop Floor Supervisor** or **Managing Partner** for verification.\n\n"
            "--- \n"
            "## 3. Bay Safety & Cleanliness\n"
            "| Check Area | Requirement |\n"
            "| --- | --- |\n"
            "| Tools & Equipment | Return all tools to the shadow board immediately after use |\n"
            "| Oil & Fluids | Clean spills immediately; dispose waste oil in designated drums |\n"
            "| Quality Sign-Off | No vehicle leaves the bay without Supervisor road-test clearance |\n"
        )

        nb_content = st.text_area(
            "SOP / Notice Content",
            value=default_sop_body,
            height=290,
            key="nb_content_body",
        )

        if st.button("Generate Printable Notice / SOP PDF", type="primary", use_container_width=True, key="btn_gen_nb"):
            nb_buf = generate_notice_board_pdf(
                board_title=nb_title,
                subtitle=nb_subtitle,
                content_text=nb_content,
                page_size_label=nb_size,
                subject_color=nb_subj_color,
                content_color=nb_cont_color,
            )
            st.session_state["nb_pdf_bytes"] = nb_buf.getvalue()
            st.session_state["nb_pdf_name"] = f"{nb_title.strip().replace(' ', '_')[:40] or 'Burkin_SOP'}.pdf"

    with nb_out:
        st.subheader("Print Preview & Download")
        if "nb_pdf_bytes" in st.session_state:
            st.download_button(
                label=f"Download {st.session_state['nb_pdf_name']}",
                data=st.session_state["nb_pdf_bytes"],
                file_name=st.session_state["nb_pdf_name"],
                mime="application/pdf",
                use_container_width=True,
                key="dl_nb_pdf",
            )
            _preview_pdf(st.session_state["nb_pdf_bytes"], key="prev_nb_pdf", height=640)
        else:
            st.info("Write your SOP or notice on the left and click **Generate Printable Notice / SOP PDF**.")