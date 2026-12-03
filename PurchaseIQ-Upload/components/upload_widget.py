import streamlit as st
from core.session_manager import clear_upload_data

def upload_widget():
    uploaded = st.file_uploader("Upload purchase workbook", type=["xlsx"], key="workbook_uploader")
    if uploaded is not None:
        if st.session_state.uploaded_name != uploaded.name:
            clear_upload_data()
            st.session_state.uploaded_name = uploaded.name
            st.session_state.uploaded_bytes = uploaded.getvalue()
            st.session_state["_uploaded_object"] = uploaded
    return uploaded
