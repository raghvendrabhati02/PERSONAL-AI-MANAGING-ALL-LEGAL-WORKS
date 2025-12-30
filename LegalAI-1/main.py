import streamlit as st
import webbrowser
# Import views from the views folder
from views import dashboard, document_drafter, chat, insights, settings, summarizer_view

# --- GLOBAL CONFIGURATION ---
st.set_page_config(
    page_title="L.E.X.I.S - Legal Assistant",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

PRIMARY_COLOR = "#F59E0B"
BG_COLOR = "#F8FAFC"

# --- GLOBAL STYLES ---
st.markdown(f"""
    <style>
    .main .block-container {{ padding-top: 2rem; background-color: {BG_COLOR}; }}
    [data-testid="stSidebar"] {{ background-color: #FFFFFF; border-right: 1px solid #E2E8F0; }}
    .brand-header {{ display: flex; align-items: center; padding: 1rem 0; margin-bottom: 2rem; color: {PRIMARY_COLOR}; }}
    .brand-logo {{ font-size: 2.5rem; margin-right: 10px; }}
    .brand-text {{ font-weight: 700; font-size: 1.5rem; color: #0F172A; }}
    .stButton>button {{ border-radius: 8px; }}
    </style>
""", unsafe_allow_html=True)

# --- SIDEBAR NAVIGATION ---
with st.sidebar:
    st.markdown(f"""
        <div class="brand-header">
            <span class="brand-logo">⚖️</span>
            <div>
                <div class="brand-text">L.E.X.I.S</div>
                <small style="color: #64748B;">Personal AI Legal Assistant</small>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # Use session state to track current page
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "Dashboard"
        
    selected_opt = st.radio(
        "Navigation", 
        ["Dashboard", "Upload & Analyze", "Draft Documents", "Ask L.E.X.I.S", "Insights", "Settings"],
        label_visibility="collapsed"
    )

    st.markdown("---")
    st.info("⚠️ **AI Assistant Note:** L.E.X.I.S provides insights, not professional legal advice.")

# --- PAGE ROUTING ---
if selected_opt == "Dashboard":
    dashboard.show()
elif selected_opt == "Upload & Analyze":
    summarizer_view.show()
elif selected_opt == "Draft Documents":
    document_drafter.show() 
elif selected_opt == "Ask L.E.X.I.S":
    try:
        chatbot_url = "https://opal.google/?flow=drive:/1QkZcgxwYy7u2pDJlLeNGu35neUGU2AZ3&shared&mode=app"
        webbrowser.open_new_tab(chatbot_url)
        st.success("Opening L.E.X.I.S chatbot in your browser...")
    except Exception as e:
        st.error(f"Could not open the link: {e}")
        st.markdown(f'[Click here to manually open L.E.X.I.S]({chatbot_url})', unsafe_allow_html=True)
elif selected_opt == "Insights":
    insights.show()
elif selected_opt == "Settings":
    settings.show()