import os
import streamlit as st
import pandas as pd
from datetime import datetime
from io import BytesIO
from functions.functions_job_overview import get_all_jobs, get_job_full_details

# ReportLab imports for professional PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

st.set_page_config(page_title="Burkin Auto - Job Full Overview", layout="wide")

# ==============================================================================
# 🎨 GLOBAL CONFIGURATION & BRANDING VARIABLES
# ==============================================================================
FONT_FAMILY = "Montserrat"
COLOR_BG = "#F9F9F6"
COLOR_TEXT = "#1A1A1A"
COLOR_MUTED = "#666666"
COLOR_ACCENT = "#F05A28"
COLOR_CARD_BG = "#FFFFFF"
COLOR_CARD_ALT = "#F4F4F0"
COLOR_BORDER = "#DCDCD6"
# ==============================================================================

# Custom UI Styling with Light Creme Theme & Clean Styled Tables/Cards
st.markdown(f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        
        html, body, [data-testid="stAppViewContainer"], .stApp {{
            background-color: {COLOR_BG} !important;
            color: {COLOR_TEXT} !important;
            font-family: 'Inter', sans-serif;
        }}

        [data-testid="stHeader"] {{
            background-color: {COLOR_BG} !important;
            color: {COLOR_TEXT} !important;
        }}

        .main-title {{
            font-family: '{FONT_FAMILY}', sans-serif;
            font-size: 1.85rem !important;
            font-weight: 800;
            color: {COLOR_ACCENT} !important;
            margin-bottom: 0.2rem;
            letter-spacing: -0.5px;
        }}
        .sub-title {{
            font-size: 0.95rem;
            color: {COLOR_MUTED} !important;
            margin-bottom: 1rem;
        }}

        .glow-divider {{
            border: none;
            height: 2px;
            background-color: {COLOR_ACCENT};
            box-shadow: 0 0 10px {COLOR_ACCENT}, 0 0 20px {COLOR_ACCENT};
            margin-bottom: 1.5rem;
        }}

        .section-card {{
            background-color: {COLOR_CARD_BG};
            border-radius: 12px;
            padding: 1.25rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
        }}

        .card-title {{
            font-size: 1.1rem;
            font-weight: 700;
            margin-bottom: 1rem;
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .record-item-card {{
            background-color: {COLOR_CARD_ALT};
            border: 1px solid {COLOR_BORDER};
            border-radius: 8px;
            padding: 0.85rem;
            margin-bottom: 0.75rem;
        }}

        [data-testid="stSelectbox"] label p {{
            color: {COLOR_TEXT} !important;
            font-weight: 600 !important;
        }}

        [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{
            color: {COLOR_ACCENT} !important;
            font-size: 1.5rem !important;
        }}
        [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {{
            color: {COLOR_MUTED} !important;
        }}

        div.stButton > button, [data-testid="stDownloadButton"] > button {{
            background-color: {COLOR_TEXT} !important;
            color: #FFFFFF !important;
            border: 1px solid {COLOR_TEXT} !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            width: 100% !important;
            transition: all 0.2s ease-in-out;
        }}
        div.stButton > button *, [data-testid="stDownloadButton"] > button * {{
            color: #FFFFFF !important;
        }}
        div.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover {{
            background-color: {COLOR_ACCENT} !important;
            border-color: {COLOR_ACCENT} !important;
            color: #FFFFFF !important;
        }}
        div.stButton > button:hover *, [data-testid="stDownloadButton"] > button:hover * {{
            color: #FFFFFF !important;
        }}
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🔍 Comprehensive Job Overview & History</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Select any repair job to inspect full lifecycle data, inspections, estimates, purchase orders, parts, tasks, images, and download official PDF reports.</div>', unsafe_allow_html=True)
st.markdown('<div class="glow-divider"></div>', unsafe_allow_html=True)

df_jobs = get_all_jobs()

if df_jobs.empty:
    st.info("No job cards found in the database.")
else:
    job_options = df_jobs['job_id'].tolist()
    selected_job_id = st.selectbox("📌 Select Job Card ID", job_options)

    if selected_job_id:
        data = get_job_full_details(selected_job_id)
        job_info = data.get('job_info', {})
        
        def clean_val(val):
            if val is None:
                return "N/A"
            val_str = str(val).strip()
            try:
                import ast
                evaluated = ast.literal_eval(val_str)
                if isinstance(evaluated, list):
                    return ", ".join([str(x) for x in evaluated if str(x) != "N/A"])
            except Exception:
                pass
            val_str = val_str.replace("['", "").replace("']", "").replace('["', "").replace('"]', "").replace("'", "").replace('"', "")
            return val_str if val_str else "N/A"

        # --- PDF GENERATOR FUNCTIONS WITH INR, CLEAN BULLETS, HORIZONTAL RULES & IMAGES ---
        def generate_estimate_pdf(j_id, j_info, df_ests, df_items):
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
            story = []
            styles = getSampleStyleSheet()
            
            header_style = ParagraphStyle(
                'LetterheadHeader', parent=styles['Heading1'], fontSize=20, textColor=colors.HexColor(COLOR_ACCENT), spaceAfter=4, alignment=1
            )
            sub_header_style = ParagraphStyle(
                'LetterheadSub', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor(COLOR_MUTED), alignment=1, spaceAfter=15
            )
            section_heading = ParagraphStyle(
                'SectionHeading', parent=styles['Heading2'], fontSize=12, textColor=colors.HexColor(COLOR_TEXT), spaceBefore=10, spaceAfter=4
            )
            
            story.append(Paragraph("<b>BURKIN AUTO GARAGE</b>", header_style))
            story.append(Paragraph("Professional Automotive Services & Repairs<br/><b>Official Estimate Quotation</b>", sub_header_style))
            story.append(Spacer(1, 10))
            
            cust_name = f"{j_info.get('first_name', '')} {j_info.get('last_name', '')}"
            veh_info = f"{j_info.get('make', '')} {j_info.get('model', '')} ({j_info.get('registration_number', '')})"
            
            summary_data = [
                [Paragraph(f"<b>Job ID:</b> {j_id}", styles['Normal']), Paragraph(f"<b>Date:</b> {datetime.now().strftime('%Y-%m-%d')}", styles['Normal'])],
                [Paragraph(f"<b>Customer:</b> {cust_name}", styles['Normal']), Paragraph(f"<b>Vehicle:</b> {veh_info}", styles['Normal'])],
            ]
            t_sum = Table(summary_data, colWidths=[270, 270])
            t_sum.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), colors.HexColor(COLOR_CARD_ALT)),
                ('PADDING', (0,0), (-1,-1), 8),
                ('BOX', (0,0), (-1,-1), 1, colors.HexColor(COLOR_BORDER)),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ]))
            story.append(t_sum)
            story.append(Spacer(1, 10))
            
            story.append(Paragraph("<b>Financial Breakdown Tiers</b>", section_heading))
            if df_ests.empty:
                story.append(Paragraph("No estimates generated.", styles['Normal']))
            else:
                for _, est in df_ests.iterrows():
                    est_summary = [
                        [Paragraph(f"<b>Estimate ID:</b> {est.get('estimate_id')}", styles['Normal']), Paragraph(f"<b>Type:</b> {str(est.get('estimate_type')).upper()}", styles['Normal']), Paragraph(f"<b>Status:</b> {str(est.get('status')).upper()}", styles['Normal'])],
                        [Paragraph(f"<b>Labour Cost:</b> INR {est.get('labour_cost', 0):,.2f}", styles['Normal']), Paragraph(f"<b>Tier 1 Parts Total:</b> INR {est.get('parts_tier1_total', 0):,.2f}", styles['Normal']), Paragraph(f"<b>Discount:</b> INR {est.get('discount', 0):,.2f}", styles['Normal'])]
                    ]
                    t_est = Table(est_summary, colWidths=[180, 180, 180])
                    t_est.setStyle(TableStyle([
                        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor(COLOR_CARD_BG)),
                        ('PADDING', (0,0), (-1,-1), 6),
                        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor(COLOR_BORDER)),
                    ]))
                    story.append(t_est)
                    story.append(Spacer(1, 6))
                    
            if not df_items.empty:
                story.append(Spacer(1, 10))
                story.append(Paragraph("<b>Detailed Line Items</b>", section_heading))
                item_data = [["Type", "Description", "Qty", "Tier 1 Unit Price (INR)"]]
                for _, itm in df_items.iterrows():
                    item_data.append([
                        str(itm.get('item_type')).upper(),
                        str(itm.get('description')),
                        str(itm.get('quantity')),
                        f"INR {itm.get('tier1_unit_price', 0):,.2f}"
                    ])
                t_items = Table(item_data, colWidths=[90, 260, 50, 140])
                t_items.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,0), colors.HexColor(COLOR_TEXT)),
                    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                    ('PADDING', (0,0), (-1,-1), 6),
                    ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor(COLOR_BORDER)),
                ]))
                story.append(t_items)

            doc.build(story)
            buffer.seek(0)
            return buffer.getvalue()

        def generate_full_report_pdf(j_id, j_info, data_dict):
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
            story = []
            styles = getSampleStyleSheet()
            
            header_style = ParagraphStyle(
                'LetterheadHeader', parent=styles['Heading1'], fontSize=20, textColor=colors.HexColor(COLOR_ACCENT), spaceAfter=4, alignment=1
            )
            sub_header_style = ParagraphStyle(
                'LetterheadSub', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor(COLOR_MUTED), alignment=1, spaceAfter=15
            )
            section_heading = ParagraphStyle(
                'SectionHeading', parent=styles['Heading2'], fontSize=12, textColor=colors.HexColor(COLOR_TEXT), spaceBefore=10, spaceAfter=4
            )
            
            story.append(Paragraph("<b>BURKIN AUTO GARAGE</b>", header_style))
            story.append(Paragraph(f"Official Comprehensive Job Report & Lifecycle History<br/>Generated on: {datetime.now().strftime('%Y-%m-%d %I:%M %p')}", sub_header_style))
            story.append(Spacer(1, 10))
            
            cust_name = f"{j_info.get('first_name', '')} {j_info.get('last_name', '')}"
            veh_info = f"{j_info.get('make', '')} {j_info.get('model', '')} ({j_info.get('registration_number', '')})"
            
            summary_data = [
                [Paragraph(f"<b>Job ID:</b> {j_id}", styles['Normal']), Paragraph(f"<b>Status:</b> {j_info.get('status')} | <b>Stage:</b> {j_info.get('stage')}", styles['Normal'])],
                [Paragraph(f"<b>Customer:</b> {cust_name} ({j_info.get('phone', 'N/A')})", styles['Normal']), Paragraph(f"<b>Vehicle:</b> {veh_info}", styles['Normal'])],
            ]
            t_sum = Table(summary_data, colWidths=[270, 270])
            t_sum.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), colors.HexColor(COLOR_CARD_ALT)),
                ('PADDING', (0,0), (-1,-1), 8),
                ('BOX', (0,0), (-1,-1), 1, colors.HexColor(COLOR_BORDER)),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ]))
            story.append(t_sum)
            story.append(Spacer(1, 15))
            
            # 1. Customer Complaint
            story.append(Paragraph("<b>1. Customer Complaint & Notes</b>", section_heading))
            story.append(Paragraph(f"• <b>Complaint:</b> {clean_val(j_info.get('customer_complaint'))}", styles['Normal']))
            if j_info.get('customer_notes'):
                story.append(Paragraph(f"• <b>Notes:</b> {clean_val(j_info.get('customer_notes'))}", styles['Normal']))
            story.append(Spacer(1, 4))
            story.append(Table([['']], colWidths=[540], rowHeights=[1], style=[('LINEABOVE', (0,0), (-1,-1), 1, colors.HexColor(COLOR_BORDER))]))
            
            # 2. Inspection & Findings
            story.append(Paragraph("<b>2. Inspection & Findings Stage</b>", section_heading))
            df_f = data_dict.get('findings', pd.DataFrame())
            if df_f.empty:
                story.append(Paragraph("• No inspection findings recorded.", styles['Normal']))
            else:
                for _, f in df_f.iterrows():
                    v = f.get('version', 0)
                    v_str = "Initial Inspection" if v <= 1 else f"Additional Inspection (v{v})"
                    finding_clean = clean_val(f.get('finding'))
                    diag_clean = clean_val(f.get('diagnosis_done'))
                    root_clean = clean_val(f.get('root_cause'))
                    
                    story.append(Paragraph(f"• <b>{v_str} [Severity: {f.get('severity')}]:</b> {finding_clean}", styles['Normal']))
                    story.append(Paragraph(f"&nbsp;&nbsp;&nbsp;&nbsp;- <b>Diagnosis:</b> {diag_clean} | <b>Root Cause:</b> {root_clean} | <b>Tech:</b> {f.get('technician', 'N/A')}", styles['Normal']))
            story.append(Spacer(1, 4))
            story.append(Table([['']], colWidths=[540], rowHeights=[1], style=[('LINEABOVE', (0,0), (-1,-1), 1, colors.HexColor(COLOR_BORDER))]))
            
            # 3. Estimates
            story.append(Paragraph("<b>3. Estimates & Tiers Stage</b>", section_heading))
            df_est = data_dict.get('estimates', pd.DataFrame())
            if df_est.empty:
                story.append(Paragraph("• No estimates created.", styles['Normal']))
            else:
                for _, e in df_est.iterrows():
                    story.append(Paragraph(f"• <b>Estimate ID:</b> {e.get('estimate_id')} ({e.get('estimate_type')}) - Labour: INR {e.get('labour_cost', 0):,.2f}, Tier 1: INR {e.get('parts_tier1_total', 0):,.2f}", styles['Normal']))
            story.append(Spacer(1, 4))
            story.append(Table([['']], colWidths=[540], rowHeights=[1], style=[('LINEABOVE', (0,0), (-1,-1), 1, colors.HexColor(COLOR_BORDER))]))

            # 4. Tasks & Parts
            story.append(Paragraph("<b>4. Workshop Tasks & Parts Stage</b>", section_heading))
            df_tsk = data_dict.get('job_tasks', pd.DataFrame())
            if df_tsk.empty:
                story.append(Paragraph("• No tasks assigned.", styles['Normal']))
            else:
                for _, t in df_tsk.iterrows():
                    story.append(Paragraph(f"• <b>Task:</b> {t.get('category')} | Status: {t.get('status')} | Assigned to: {t.get('assigned_to', 'N/A')}", styles['Normal']))
            story.append(Spacer(1, 4))
            story.append(Table([['']], colWidths=[540], rowHeights=[1], style=[('LINEABOVE', (0,0), (-1,-1), 1, colors.HexColor(COLOR_BORDER))]))

            # 5. Purchase Orders & QC
            story.append(Paragraph("<b>5. Purchase Orders & Quality Checks (QC)</b>", section_heading))
            df_po = data_dict.get('purchase_orders', pd.DataFrame())
            if df_po.empty:
                story.append(Paragraph("• No purchase orders.", styles['Normal']))
            else:
                for _, po in df_po.iterrows():
                    story.append(Paragraph(f"• <b>PO Part:</b> {po.get('name')} | Supplier: {po.get('supplier_name')} | Cost: INR {po.get('cost_price', 0):,.2f}", styles['Normal']))
            
            df_qc = data_dict.get('quality_checks', pd.DataFrame())
            if not df_qc.empty:
                for _, qc in df_qc.iterrows():
                    story.append(Paragraph(f"• <b>QC Result:</b> {qc.get('result')} by {qc.get('checked_by')} on {qc.get('checked_date')}", styles['Normal']))
            story.append(Spacer(1, 4))
            story.append(Table([['']], colWidths=[540], rowHeights=[1], style=[('LINEABOVE', (0,0), (-1,-1), 1, colors.HexColor(COLOR_BORDER))]))

            # 6. Images in PDF
            story.append(Paragraph("<b>6. Associated Job & Vehicle Images</b>", section_heading))
            df_imgs = data_dict.get('images', pd.DataFrame())
            if df_imgs.empty:
                story.append(Paragraph("• No images attached.", styles['Normal']))
            else:
                img_table_data = []
                row_imgs = []
                for _, img_r in df_imgs.iterrows():
                    img_rel = clean_val(img_r.get('image_url'))
                    full_p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), img_rel)
                    if os.path.exists(full_p):
                        try:
                            rl_img = RLImage(full_p, width=120, height=90)
                            row_imgs.append(rl_img)
                            if len(row_imgs) == 3:
                                img_table_data.append(row_imgs)
                                row_imgs = []
                        except Exception:
                            pass
                if row_imgs:
                    while len(row_imgs) < 3:
                        row_imgs.append('')
                    img_table_data.append(row_imgs)
                
                if img_table_data:
                    t_imgs = Table(img_table_data, colWidths=[180, 180, 180])
                    t_imgs.setStyle(TableStyle([
                        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                        ('PADDING', (0,0), (-1,-1), 6),
                    ]))
                    story.append(t_imgs)

            doc.build(story)
            buffer.seek(0)
            return buffer.getvalue()

        col_h1, col_h2, col_h3 = st.columns([2, 1, 1])
        with col_h1:
            st.markdown(f"### Job ID: <span style='color: {COLOR_ACCENT};'>{selected_job_id}</span>", unsafe_allow_html=True)
        with col_h2:
            pdf_est_bytes = generate_estimate_pdf(selected_job_id, job_info, data.get('estimates', pd.DataFrame()), data.get('estimate_items', pd.DataFrame()))
            st.download_button("📥 Download Estimate PDF", data=pdf_est_bytes, file_name=f"Estimate_{selected_job_id}.pdf", mime="application/pdf", use_container_width=True)
        with col_h3:
            pdf_rep_bytes = generate_full_report_pdf(selected_job_id, job_info, data)
            st.download_button("📄 Download Full Report (PDF)", data=pdf_rep_bytes, file_name=f"Job_Report_{selected_job_id}.pdf", mime="application/pdf", use_container_width=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ==================== 1. CUSTOMER & VEHICLE INFO (Blue Border) ====================
        st.markdown(f"""
            <div class="section-card" style="border: 2px solid #3B82F6; border-left: 6px solid #3B82F6;">
                <div class="card-title" style="color: #3B82F6;">👤 Customer & 🚗 Vehicle Information</div>
        """, unsafe_allow_html=True)
        
        cv1, cv2 = st.columns(2)
        with cv1:
            st.write(f"**Customer Name:** {clean_val(job_info.get('first_name'))} {clean_val(job_info.get('last_name'))}")
            st.write(f"**Phone Number:** {clean_val(job_info.get('phone'))}")
            st.write(f"**Email:** {clean_val(job_info.get('email'))}")
            st.write(f"**Customer Type:** {clean_val(job_info.get('customer_type'))}")
        with cv2:
            st.write(f"**Vehicle:** {clean_val(job_info.get('make'))} {clean_val(job_info.get('model'))} ({clean_val(job_info.get('year'))})")
            st.write(f"**Registration No:** {clean_val(job_info.get('registration_number'))}")
            st.write(f"**VIN:** {clean_val(job_info.get('vin'))}")
            st.write(f"**Odometer:** {clean_val(job_info.get('odometer'))} km")
        
        st.markdown("</div>", unsafe_allow_html=True)

        # ==================== 2. COMPLAINT & JOB STATUS (Orange Border) ====================
        st.markdown(f"""
            <div class="section-card" style="border: 2px solid {COLOR_ACCENT}; border-left: 6px solid {COLOR_ACCENT};">
                <div class="card-title" style="color: {COLOR_ACCENT};">📋 Job Status & Customer Complaint</div>
        """, unsafe_allow_html=True)
        
        js1, js2, js3 = st.columns(3)
        with js1:
            st.metric("Current Status", clean_val(job_info.get('status')))
        with js2:
            st.metric("Current Stage", clean_val(job_info.get('stage')))
        with js3:
            st.metric("Priority", clean_val(job_info.get('priority')))
            
        st.write(f"**Customer Complaint:** {clean_val(job_info.get('customer_complaint'))}")
        if job_info.get('customer_notes'):
            st.write(f"**Customer Notes:** {clean_val(job_info.get('customer_notes'))}")
            
        st.markdown("</div>", unsafe_allow_html=True)

        # ==================== 3. INSPECTION FINDINGS (Green Border) ====================
        st.markdown(f"""
            <div class="section-card" style="border: 2px solid #10B981; border-left: 6px solid #10B981;">
                <div class="card-title" style="color: #10B981;">🔎 Inspections & Findings (Initial & Additional Versions)</div>
        """, unsafe_allow_html=True)
        
        df_findings = data.get('findings', pd.DataFrame())
        if df_findings.empty:
            st.info("No inspection findings recorded for this job.")
        else:
            for _, f_row in df_findings.iterrows():
                version = f_row.get('version', 0)
                if version <= 1:
                    v_label = "Initial Inspection"
                else:
                    v_label = f"Additional Inspection (v{version})"
                    
                severity = clean_val(f_row.get('severity', 'MEDIUM'))
                sev_color = "#EF4444" if severity in ["HIGH", "CRITICAL"] else "#F59E0B"
                
                st.markdown(f"""
                    <div class="record-item-card">
                        <div style="display:flex; justify-content:space-between; font-weight:700;">
                            <span style="color: #38BDF8;">{v_label}</span>
                            <span style="color: {sev_color}; font-size:0.8rem;">Severity: {severity}</span>
                        </div>
                        <div style="margin-top:4px; color: {COLOR_TEXT};"><b>Finding:</b> {clean_val(f_row.get('finding'))}</div>
                        <div style="font-size:0.85rem; color:{COLOR_MUTED}; margin-top:2px;"><b>Root Cause:</b> {clean_val(f_row.get('root_cause'))} &nbsp;|&nbsp; <b>Diagnosis:</b> {clean_val(f_row.get('diagnosis_done'))}</div>
                        <div style="font-size:0.85rem; color:{COLOR_MUTED}; margin-top:2px;"><b>Technician:</b> {clean_val(f_row.get('technician'))}</div>
                    </div>
                """, unsafe_allow_html=True)
                
        st.markdown("</div>", unsafe_allow_html=True)

        # ==================== 4. ESTIMATES & ITEMS (Purple Border - Separated by Parts, Labour, Consumables) ====================
        st.markdown(f"""
            <div class="section-card" style="border: 2px solid #A855F7; border-left: 6px solid #A855F7;">
                <div class="card-title" style="color: #A855F7;">💰 Estimates & Breakdown Tiers</div>
        """, unsafe_allow_html=True)
        
        df_estimates = data.get('estimates', pd.DataFrame())
        df_est_items = data.get('estimate_items', pd.DataFrame())
        
        if df_estimates.empty:
            st.info("No estimates created for this job yet.")
        else:
            for _, e_row in df_estimates.iterrows():
                st.markdown(f"""
                    <div class="record-item-card">
                        <div style="display:flex; justify-content:space-between; font-weight:700;">
                            <span style="color: #A855F7;">Estimate ID: {clean_val(e_row.get('estimate_id'))}</span>
                            <span style="color: #10B981; font-size:0.8rem;">Status: {str(e_row.get('status')).upper()}</span>
                        </div>
                        <div style="display: flex; gap: 20px; font-size: 0.85rem; margin-top: 6px; color: {COLOR_TEXT};">
                            <span><b>Type:</b> {clean_val(e_row.get('estimate_type'))}</span>
                            <span><b>Labour:</b> INR {e_row.get('labour_cost', 0):,.2f}</span>
                            <span><b>Tier 1 Parts:</b> INR {e_row.get('parts_tier1_total', 0):,.2f}</span>
                            <span><b>Discount:</b> INR {e_row.get('discount', 0):,.2f}</span>
                        </div>
                    </div>
                """, unsafe_allow_html=True)
                
            if not df_est_items.empty:
                df_est_items['item_type_lower'] = df_est_items['item_type'].str.lower()
                
                # 1. PARTS SECTION
                df_parts = df_est_items[df_est_items['item_type_lower'] == 'parts']
                if not df_parts.empty:
                    st.markdown("<p style='font-size: 0.95rem; font-weight: 700; color: #38BDF8; margin-top: 1rem;'>📦 Parts</p>", unsafe_allow_html=True)
                    df_p_display = pd.DataFrame({
                        "Description": df_parts['description'],
                        "Quantity": df_parts['quantity'],
                        "Tier 1 Unit Price": df_parts['tier1_unit_price'].apply(lambda x: f"INR {x:,.2f}")
                    })
                    st.dataframe(df_p_display, use_container_width=True, hide_index=True)
                
                # 2. LABOUR SECTION
                df_labour = df_est_items[df_est_items['item_type_lower'] == 'labour']
                if not df_labour.empty:
                    st.markdown("<p style='font-size: 0.95rem; font-weight: 700; color: #F59E0B; margin-top: 1rem;'>🛠️ Labour</p>", unsafe_allow_html=True)
                    df_l_display = pd.DataFrame({
                        "Description": df_labour['description'],
                        "Price": df_labour['tier1_unit_price'].apply(lambda x: f"INR {x:,.2f}")
                    })
                    st.dataframe(df_l_display, use_container_width=True, hide_index=True)

                # 3. CONSUMABLES SECTION
                df_consumables = df_est_items[df_est_items['item_type_lower'] == 'consumables']
                if not df_consumables.empty:
                    st.markdown("<p style='font-size: 0.95rem; font-weight: 700; color: #10B981; margin-top: 1rem;'>🧪 Consumables</p>", unsafe_allow_html=True)
                    df_c_display = pd.DataFrame({
                        "Description": df_consumables['description'],
                        "Price": df_consumables['tier1_unit_price'].apply(lambda x: f"INR {x:,.2f}")
                    })
                    st.dataframe(df_c_display, use_container_width=True, hide_index=True)
                
        st.markdown("</div>", unsafe_allow_html=True)

        # ==================== 5. JOB TASKS & PARTS (Amber Border) ====================
        st.markdown(f"""
            <div class="section-card" style="border: 2px solid #F59E0B; border-left: 6px solid #F59E0B;">
                <div class="card-title" style="color: #F59E0B;">🛠️ Job Tasks & Parts Assigned</div>
        """, unsafe_allow_html=True)
        
        t1, t2 = st.columns(2)
        with t1:
            st.markdown("##### Task Tracking & Duration")
            df_tasks = data.get('job_tasks', pd.DataFrame())
            if df_tasks.empty:
                st.caption("No tasks assigned.")
            else:
                total_minutes = 0
                for _, t_row in df_tasks.iterrows():
                    started = t_row.get('started_at')
                    completed = t_row.get('completed_at')
                    duration_str = "Not recorded"
                    
                    if started and completed:
                        try:
                            fmt = "%Y-%m-%d %H:%M:%S"
                            s_dt = datetime.strptime(str(started).split('.')[0], fmt)
                            c_dt = datetime.strptime(str(completed).split('.')[0], fmt)
                            diff_mins = int((c_dt - s_dt).total_seconds() / 60)
                            if diff_mins >= 0:
                                total_minutes += diff_mins
                                hrs = diff_mins // 60
                                mins = diff_mins % 60
                                duration_str = f"{hrs}h {mins}m" if hrs > 0 else f"{mins} mins"
                        except Exception:
                            duration_str = "In progress / Active"

                    st.markdown(f"""
                        <div class="record-item-card">
                            <span style="color: #38BDF8; font-size:0.75rem;">{clean_val(t_row.get('task_id'))}</span>
                            <div style="font-weight: 600; font-size:0.9rem; color: {COLOR_TEXT};">{clean_val(t_row.get('category'))}</div>
                            <div style="font-size:0.8rem; color: {COLOR_MUTED}; margin-top:2px;">Status: <b>{clean_val(t_row.get('status'))}</b> | Assigned: {clean_val(t_row.get('assigned_to', 'Unassigned'))}</div>
                            <div style="font-size:0.8rem; color: #10B981; margin-top:4px;">⏱️ Time Taken: <b>{duration_str}</b></div>
                        </div>
                    """, unsafe_allow_html=True)
                
                tot_hrs = total_minutes // 60
                tot_mins = total_minutes % 60
                total_formatted = f"{tot_hrs}h {tot_mins}m" if tot_hrs > 0 else f"{tot_mins} mins"
                st.markdown(f"""
                    <div style="background-color: {COLOR_CARD_ALT}; border: 1px solid #F59E0B; border-radius: 8px; padding: 0.6rem; text-align: center; margin-top: 0.5rem;">
                        <span style="font-size: 0.85rem; color: #F59E0B; font-weight: 700;">⌛ Total Time Spent on Tasks: {total_formatted}</span>
                    </div>
                """, unsafe_allow_html=True)

        with t2:
            st.markdown("##### Parts Linked")
            df_parts = data.get('job_parts', pd.DataFrame())
            if df_parts.empty:
                st.caption("No parts linked.")
            else:
                for _, p_row in df_parts.iterrows():
                    st.markdown(f"""
                        <div class="record-item-card">
                            <span style="color: #F59E0B; font-size:0.75rem;">{clean_val(p_row.get('job_part_id'))}</span>
                            <div style="font-size:0.85rem; margin-top:2px; color: {COLOR_TEXT};">Quantity: <b>{clean_val(p_row.get('quantity'))}</b> | Used: {'Yes' if p_row.get('used')==1 else 'No'}</div>
                        </div>
                    """, unsafe_allow_html=True)
                
        st.markdown("</div>", unsafe_allow_html=True)

        # ==================== 6. PURCHASE ORDERS & QUALITY CHECKS (Cyan Border) ====================
        st.markdown(f"""
            <div class="section-card" style="border: 2px solid #06B6D4; border-left: 6px solid #06B6D4;">
                <div class="card-title" style="color: #06B6D4;">🛒 Purchase Orders & Quality Checks</div>
        """, unsafe_allow_html=True)
        
        qc1, qc2 = st.columns(2)
        with qc1:
            st.markdown("##### Purchase Orders")
            df_po = data.get('purchase_orders', pd.DataFrame())
            if df_po.empty:
                st.caption("No purchase orders associated with this job.")
            else:
                for _, po_row in df_po.iterrows():
                    st.markdown(f"""
                        <div class="record-item-card">
                            <div style="font-weight:600; font-size:0.9rem; color: {COLOR_TEXT};">{clean_val(po_row.get('name'))} ({clean_val(po_row.get('supplier_name', 'Supplier'))})</div>
                            <div style="font-size:0.8rem; color: {COLOR_MUTED};">Cost: INR {po_row.get('cost_price', 0):,.2f} | Selling: INR {po_row.get('selling_price', 0):,.2f} | Status: <b>{clean_val(po_row.get('status'))}</b></div>
                        </div>
                    """, unsafe_allow_html=True)
        with qc2:
            st.markdown("##### Quality Checks (QC)")
            df_qc = data.get('quality_checks', pd.DataFrame())
            if df_qc.empty:
                st.caption("No quality checks recorded.")
            else:
                for _, q_row in df_qc.iterrows():
                    res = clean_val(q_row.get('result'))
                    res_color = "#10B981" if res == 'PASS' else "#EF4444"
                    st.markdown(f"""
                        <div class="record-item-card">
                            <div style="display:flex; justify-content:space-between;">
                                <span style="font-weight:600; font-size:0.9rem; color: {COLOR_TEXT};">{clean_val(q_row.get('qc_id'))}</span>
                                <span style="color: {res_color}; font-weight:700; font-size:0.8rem;">{res}</span>
                            </div>
                            <div style="font-size:0.8rem; color: {COLOR_MUTED}; margin-top:2px;">Inspector: {clean_val(q_row.get('checked_by'))} | Date: {clean_val(q_row.get('checked_date'))}</div>
                        </div>
                    """, unsafe_allow_html=True)
                
        st.markdown("</div>", unsafe_allow_html=True)

        # ==================== 7. JOB & VEHICLE IMAGES (Pink Border) ====================
        st.markdown(f"""
            <div class="section-card" style="border: 2px solid #EC4899; border-left: 6px solid #EC4899;">
                <div class="card-title" style="color: #EC4899;">🖼️ Associated Job & Vehicle Images</div>
        """, unsafe_allow_html=True)
        
        df_images = data.get('images', pd.DataFrame())
        if df_images.empty:
            st.caption("No images uploaded or linked to this job/vehicle.")
        else:
            BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            img_cols = st.columns(3)
            for idx, img_row in df_images.iterrows():
                img_path_rel = clean_val(img_row.get('image_url'))
                img_type = clean_val(img_row.get('image_type', 'IMAGE'))
                full_img_path = os.path.join(BASE_DIR, img_path_rel)
                
                with img_cols[idx % 3]:
                    st.markdown(f"<div style='font-size: 0.75rem; color: {COLOR_MUTED}; margin-bottom: 2px;'><b>Type:</b> {img_type}</div>", unsafe_allow_html=True)
                    if os.path.exists(full_img_path):
                        st.image(full_img_path, use_container_width=True)
                    else:
                        st.error(f"Image not found: {img_path_rel}")
                        
        st.markdown("</div>", unsafe_allow_html=True)