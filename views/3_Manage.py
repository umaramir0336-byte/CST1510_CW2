"""
views/3_Manage.py - add, edit and delete trips. Deleting and the activity log are admin only.
"""

import streamlit as st

from app_model.activity import log_event, recent_events
from app_model.records import EDITABLE, NUMBER_COLUMNS, RecordStore
from app_model.session import is_admin, require_login
from app_model.startup import open_app_database
from app_model.ui import card_title, footer, page_header

require_login()
page_header("🛠️", "Manage Trips", "Create, update and delete records. Every change is written to the activity log.")

conn = open_app_database()
store = RecordStore(conn)
user = st.session_state["username"]

add_tab, edit_tab, delete_tab, log_tab = st.tabs(
    [":material/add_circle: Add a trip", ":material/edit: Edit a value",
     ":material/delete: Delete a trip", ":material/history: Activity log"])

# ---- CREATE -------------------------------------------------------------------------
with add_tab:
    with st.form("add_form", clear_on_submit=True):
        card_title("New trip", "Fields marked * are required")
        c1, c2, c3 = st.columns(3)
        origin = c1.text_input("Origin city")
        destination = c2.text_input("Destination city *")
        start_date = c3.text_input("Start date", placeholder="August 21")
        c1, c2, c3 = st.columns(3)
        budget = c1.number_input("Budget ($)", min_value=0.0, step=100.0)
        adults = c2.number_input("Adults", min_value=1, max_value=20, step=1)
        rating = c3.slider("Customer rating", 1, 5, 5)
        booked = st.checkbox("Ended in a booking")
        if st.form_submit_button("Add trip", icon=":material/add:"):
            try:
                new_id = store.add({
                    "origin": origin.strip().title() or "Unknown",
                    "destination": destination.strip().title(),
                    "start_date": start_date.strip() or "Unknown",
                    "budget": budget or None,
                    "n_adults": adults,
                    "user_rating": rating,
                    "booked": int(booked),
                    "n_turns": 0, "n_frames": 1, "n_offers": 0, "n_no_result": 0,
                })
            except ValueError as error:                 # e.g. empty destination
                st.error(str(error))
            else:
                log_event(conn, user, "add", f"id {new_id}")
                st.success(f"Trip added with id {new_id}.")

# ---- UPDATE -------------------------------------------------------------------------
with edit_tab:
    with st.container(border=True):
        card_title("Edit one value", "Find the id on the Data Explorer page")
        row_id = st.number_input("id of the trip", min_value=1, step=1, key="edit_id")
        current = store.get(int(row_id))
        if current is None:
            st.warning("No trip has that id.")
        else:
            st.dataframe([{k: current[k] for k in ["id", *EDITABLE]}], hide_index=True, use_container_width=True)
            c1, c2 = st.columns(2)
            column = c1.selectbox("Column to change", EDITABLE, key="edit_col")
            if column in NUMBER_COLUMNS:
                new_value = c2.number_input("New value", value=0.0, key="edit_number")
            else:
                new_value = c2.text_input("New value", key="edit_text")
            if st.button("Save change", type="primary", icon=":material/save:"):
                try:
                    changed = store.update(int(row_id), column, new_value)
                except ValueError as error:
                    st.error(str(error))
                else:
                    log_event(conn, user, "update", f"id {row_id}: {column} = {new_value}")
                    st.success(f"Updated {changed} row.")
                    st.rerun()

# ---- DELETE (admin only) ----------------------------------------------------------------
with delete_tab:
    with st.container(border=True):
        card_title("Delete a trip", "Admins only · this cannot be undone")
        if not is_admin():
            st.info("Only an admin can delete trips.")
        else:
            delete_id = st.number_input("id of the trip to delete", min_value=1, step=1, key="delete_id")
            sure = st.checkbox("Yes, delete it for good")
            if st.button("Delete trip", disabled=not sure, type="primary", icon=":material/delete:"):
                if store.delete(int(delete_id)):
                    log_event(conn, user, "delete", f"id {delete_id}")
                    st.success("Deleted.")
                else:
                    st.error("No trip has that id.")

# ---- activity log (admin only) ----------------------------------------------------------
with log_tab:
    with st.container(border=True):
        card_title("Activity log", "The 30 most recent actions, newest first")
        if not is_admin():
            st.info("Only an admin can see the activity log.")
        else:
            st.dataframe(recent_events(conn, 30), hide_index=True, use_container_width=True,
                         column_config={"created_at": "Time (UTC)", "username": "User",
                                        "action": "Action", "detail": "Detail"})

conn.close()
footer()
