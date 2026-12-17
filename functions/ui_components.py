# functions/ui_components.py
import streamlit as st

def load_custom_css():
    """Injects custom CSS for dark theme typography while preserving Streamlit material icons."""
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

            /* Apply Inter font to standard UI text elements */
            html, body, p, h1, h2, h3, h4, h5, h6, label, input, button, select, textarea {
                font-family: 'Inter', sans-serif !important;
            }

            /* Protect Streamlit Material Symbols / Icons from being overwritten */
            [class*="material-symbols"], 
            [class*="st-emotion-cache"] [data-testid="stSidebarCollapseButton"] *,
            .stIcon, 
            i {
                font-family: 'Material Symbols Rounded', 'Material Symbols Outlined', 'Material Icons' !important;
            }
        </style>
        """,
        unsafe_allow_html=True
    )

def render_main_header(app_name: str, subtitle: str):
    """Renders the top branding header banner with forced inline high contrast dark mode styles."""
    load_custom_css()
    st.markdown(
        f"""
        <div style="
            background-color: #FFFFFF !important;
            border: 1px solid #454B52 !important;
            border-left: 6px solid #F05A28 !important;
            border-radius: 8px !important;
            padding: 1.2rem 1.5rem !important;
            margin-bottom: 1.2rem !important;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.4) !important;
        ">
            <h1 style="
                color: #FFFFFF !important;
                font-family: 'Inter', sans-serif !important;
                font-weight: 800 !important;
                font-size: 2.2rem !important;
                margin: 0 !important;
                padding: 0 !important;
                line-height: 1.2 !important;
            ">
                🚗 <span style="color: #F05A28 !important;">{app_name}</span>
            </h1>
            <p style="
                color: #EEF0F2 !important;
                font-family: 'Inter', sans-serif !important;
                font-weight: 500 !important;
                font-size: 1rem !important;
                margin: 0.4rem 0 0 0 !important;
                padding: 0 !important;
                opacity: 0.95 !important;
            ">
                {subtitle}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )