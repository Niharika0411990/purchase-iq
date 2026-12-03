import streamlit as st

DEFAULTS = {
    "active_module": "cost_savings",
    "uploaded_bytes": None,
    "uploaded_name": None,
    "selected_sheet": None,
    "raw_df": None,
    "validated_df": None,
    "processed_df": None,
    "validation": None,
    "uploaded_fingerprint": None,
}

def init_session():
    for key, value in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value

def clear_upload_data():
    for key in ("uploaded_bytes", "uploaded_name", "selected_sheet", "raw_df", "validated_df", "processed_df", "validation"):
        st.session_state[key] = None
    st.session_state.uploaded_fingerprint = None
