"""
main.py - the entry point: sets up the app, the navigation menu, and the Sign in and Overview pages.

Run it:  streamlit run main.py

Streamlit runs this file on every click. It decides which pages exist for this user:
logged out -> only "Sign in" is shown in the menu; logged in -> the full workspace.
"""

import time
from pathlib import Path

import streamlit as st

from app_model.activity import log_event
from app_model.analytics import TripAnalytics
from app_model.records import RecordStore
from app_model.session import init_session, log_in, require_login
from app_model.startup import open_app_database
from app_model.ui import APP_NAME, apply_style, card_title, footer, page_header
from app_model.users import LOCK_SECONDS, get_user, is_locked_out, login_user, register_user

ASSETS = Path(__file__).parent / "assets"

st.set_page_config(page_title=APP_NAME, page_icon=str(ASSETS / "icon.png"), layout="wide",
                   initial_sidebar_state="expanded")
init_session()
apply_style()
st.logo(str(ASSETS / "logo.png"), size="large", icon_image=str(ASSETS / "icon.png"))
conn = open_app_database()          # creates the tables and loads the data on first run


# ---- Sign in page (register and log in) ------------------------------------------------

def sign_in_page():
    if st.session_state["logged_in"]:              # already signed in: go to the overview
        st.switch_page(overview)

    stats = TripAnalytics(RecordStore(conn).all()).headline()
    hero, form = st.columns([1.15, 1], gap="large")

    with hero:
        st.markdown(f"""
        <div class="fti-hero">
          <span class="badge">Travel booking analytics</span>
          <h1>Understand why chats<br>turn into bookings.</h1>
          <p>{APP_NAME} analyses real conversations between customers and travel agents
          from the Microsoft Research Frames data set, so trainers can see what helps an agent close a booking.</p>
          <div class="fti-stats">
            <div class="fti-stat"><div class="v">{stats['trips']:,}</div><div class="l">Conversations</div></div>
            <div class="fti-stat"><div class="v">{stats['booking_rate']}%</div><div class="l">Booked</div></div>
            <div class="fti-stat"><div class="v">{stats['avg_rating']}</div><div class="l">Avg rating</div></div>
          </div>
          <div class="fti-feature" style="margin-top:26px">🔐 Passwords protected with salted bcrypt hashes</div>
          <div class="fti-feature">🗄️ SQLite storage with parameterised queries</div>
          <div class="fti-feature">🤖 AI assistant that answers from the data</div>
        </div>""", unsafe_allow_html=True)

    with form:
        st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
        st.markdown("### Welcome back")
        st.caption("Sign in to open the dashboard, or create an account. The first account becomes the admin.")
        login_tab, register_tab = st.tabs(["Sign in", "Create account"])

        with login_tab:
            locked = is_locked_out(st.session_state["failed_logins"])
            if locked:
                st.error(f"Too many failed attempts. Please wait {LOCK_SECONDS} seconds and try again.")
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="e.g. admin1")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign in", disabled=locked, use_container_width=True)
            if submitted and not locked:
                ok, message = login_user(conn, username, password)
                if ok:
                    user = get_user(conn, username.strip())
                    log_in(user[1], user[3])                     # username and role from the database
                    log_event(conn, user[1], "login", "success")
                    st.rerun()                                   # draw again, now signed in
                else:
                    st.session_state["failed_logins"].append(time.time())
                    log_event(conn, username.strip(), "login", "failed")
                    st.error(message)

        with register_tab:
            with st.form("register_form", clear_on_submit=True):
                new_name = st.text_input("Choose a username", placeholder="3-30 letters or numbers")
                new_password = st.text_input("Choose a password", type="password",
                                             help="At least 8 characters, with a letter and a number.")
                confirm = st.text_input("Confirm password", type="password")
                registered = st.form_submit_button("Create account", use_container_width=True)
            if registered:
                if new_password != confirm:
                    st.error("The two passwords do not match.")
                else:
                    ok, message = register_user(conn, new_name, new_password)
                    if ok:
                        log_event(conn, new_name.strip(), "register")
                        st.success(message)
                    else:
                        st.error(message)
    footer()


# ---- Overview page (after signing in) -------------------------------------------------------

def overview_page():
    require_login()
    page_header("🏠", "Overview", f"Welcome, {st.session_state['username']}. Here is the data set at a glance.")
    trips = TripAnalytics(RecordStore(conn).all())
    h = trips.headline()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Conversations", f"{h['trips']:,}")
    c2.metric("Booking rate", f"{h['booking_rate']}%")
    c3.metric("Average rating", h["avg_rating"])
    c4.metric("Your role", st.session_state["role"].title())

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    left, right = st.columns([1.4, 1], gap="medium")
    with left:
        with st.container(border=True):
            card_title("Go to", "Everything in the workspace")
            a, b = st.columns(2)
            a.page_link(data_page, label="Data Explorer — search and sort", icon=":material/table_view:")
            a.page_link(dashboard_page, label="Dashboard — metrics and charts", icon=":material/monitoring:")
            b.page_link(manage_page, label="Manage Trips — add, edit, delete", icon=":material/edit_note:")
            b.page_link(ai_page, label="AI Assistant — ask about the data", icon=":material/smart_toy:")
    with right:
        with st.container(border=True):
            card_title("Top destinations", "Most requested in the conversations")
            top = trips.top_destinations(5)
            st.dataframe(top, hide_index=True, use_container_width=True,
                         column_config={"destination": "Destination", "trips": "Chats", "booked": "Booked"})
    footer()


# ---- the menu ------------------------------------------------------------------------------

sign_in = st.Page(sign_in_page, title="Sign in", icon=":material/login:", url_path="sign-in",
                  default=not st.session_state["logged_in"])
overview = st.Page(overview_page, title="Overview", icon=":material/home:", url_path="overview",
                   default=st.session_state["logged_in"])
data_page = st.Page("views/1_Data.py", title="Data Explorer", icon=":material/table_view:", url_path="data")
dashboard_page = st.Page("views/2_Dashboard.py", title="Dashboard", icon=":material/monitoring:", url_path="dashboard")
manage_page = st.Page("views/3_Manage.py", title="Manage Trips", icon=":material/edit_note:", url_path="manage")
ai_page = st.Page("views/4_Ask_AI.py", title="AI Assistant", icon=":material/smart_toy:", url_path="ask-ai")
st.session_state["sign_in_page"] = sign_in        # so a page can link back here after logging out

if st.session_state["logged_in"]:
    sign_in_hidden = st.Page(sign_in_page, title="Sign in", url_path="sign-in", visibility="hidden")
    navigation = st.navigation({
        "Workspace": [overview, data_page, dashboard_page, sign_in_hidden],
        "Tools": [manage_page, ai_page],
    })
else:
    # Logged out: the menu is hidden. The other pages still exist, so typing their address
    # reaches require_login(), which blocks them.
    navigation = st.navigation([sign_in, data_page, dashboard_page, manage_page, ai_page], position="hidden")

navigation.run()
conn.close()
