import base64
from pathlib import Path

import streamlit as st
from core.module_registry import MODULES

def render_sidebar():
    with st.sidebar:
        logo_path = Path(__file__).resolve().parents[1] / "assets" / "rajesh-logo.png"
        logo = ""
        if logo_path.is_file():
            logo_data = base64.b64encode(logo_path.read_bytes()).decode("ascii")
            logo = (
                '<div class="brand-logo"><img '
                f'src="data:image/png;base64,{logo_data}" '
                'alt="Rajesh India Manufacturing logo"></div>'
            )
        st.markdown(
            f'{logo}<div class="brand-name">PURCHASE IQ</div>'
            '<div class="brand-tagline">Intelligent Procurement Workspace</div>'
            '<div class="nav-label">WORKSPACE</div>',
            unsafe_allow_html=True,
        )
        for module in MODULES:
            active = st.session_state.active_module == module["id"]
            if module["status"] == "ACTIVE":
                if st.button(f'{module["icon"]}  {module["title"]}', key=f"nav_{module['id']}", use_container_width=True,
                             type="primary" if active else "secondary"):
                    st.session_state.active_module = module["id"]
                    st.rerun()
        upcoming = [module for module in MODULES if module["status"] != "ACTIVE"]
        st.markdown(
            "".join(
                f'<div class="coming-nav"><span aria-hidden="true">{module["icon"]}</span>'
                f'<span>{module["title"]}</span><small>SOON</small></div>'
                for module in upcoming
            ),
            unsafe_allow_html=True,
        )
