import streamlit as st
from config import TAGLINE

def render_header(title, subtitle=None):
    st.markdown(f'<div class="page-kicker">PROCUREMENT WORKSPACE</div><h1 class="page-title">{title}</h1>'
                f'<p class="page-subtitle">{subtitle or TAGLINE}</p>', unsafe_allow_html=True)
