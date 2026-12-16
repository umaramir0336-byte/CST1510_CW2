"""
session.py - remember who is logged in, and guard the protected pages.

Streamlit runs the whole script again on every click, so normal variables are lost.
st.session_state is a dictionary that survives those reruns (for one browser session).
"""

import streamlit as st

from app_model.ui import locked_message, sidebar_user


def init_session():
    """Make sure the login values exist before anything reads them."""
    defaults = {"logged_in": False, "username": "", "role": "", "failed_logins": []}
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def log_in(username, role):
    st.session_state["logged_in"] = True
    st.session_state["username"] = username
    st.session_state["role"] = role
    st.session_state["failed_logins"] = []


def log_out():
    for key in ["logged_in", "username", "role", "chat"]:
        st.session_state.pop(key, None)
    init_session()


def require_login():
    """Put this at the top of every protected page. Logged out? The page stops here."""
    init_session()
    if not st.session_state["logged_in"]:
        locked_message()
        sign_in = st.session_state.get("sign_in_page")
        if sign_in is not None:
            _, middle, _ = st.columns([1.3, 1, 1.3])
            middle.page_link(sign_in, label="Go to Sign in", icon=":material/login:")
        st.stop()                      # nothing below this line runs
    sidebar_user(st.session_state["username"], st.session_state["role"])
    if st.sidebar.button("Log out", icon=":material/logout:"):
        log_out()
        sign_in = st.session_state.get("sign_in_page")
        if sign_in is not None:
            st.switch_page(sign_in)
        st.rerun()


def is_admin():
    return st.session_state.get("role") == "admin"
