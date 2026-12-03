import streamlit as st
from pathlib import Path

from config import APP_NAME
from core.session_manager import init_session
from core.module_registry import MODULES
from components.sidebar import render_sidebar
from modules.cost_savings.module import render_cost_savings
from modules.quotation_comparison.module import render_quotation_comparison

st.set_page_config(page_title=f"{APP_NAME} | Procurement Workspace", page_icon="PI", layout="wide")
init_session()

css_path = Path(__file__).parent / "assets" / "styles.css"
if css_path.exists():
    st.html(css_path)

render_sidebar()

if st.session_state.active_module == "cost_savings":
    render_cost_savings()
elif st.session_state.active_module == "quotation_comparison":
    render_quotation_comparison()
else:
    module = next((m for m in MODULES if m["id"] == st.session_state.active_module), None)
    st.markdown('<div class="page-kicker">PROCUREMENT WORKSPACE</div>', unsafe_allow_html=True)
    st.markdown(f'<h1 class="page-title">{module["icon"]} {module["title"]}</h1>', unsafe_allow_html=True)
    st.markdown('<div class="soon-shell"><div class="soon-icon">◷</div><h2>Coming Soon</h2>'
                '<p>This module is part of the Purchase IQ roadmap and is ready for independent activation.</p></div>', unsafe_allow_html=True)
