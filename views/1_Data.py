"""
views/1_Data.py - Data Explorer: browse, search and sort the trips table.
"""

import streamlit as st

from app_model.records import RecordStore
from app_model.session import require_login
from app_model.startup import open_app_database
from app_model.ui import footer, page_header

require_login()
page_header("📋", "Data Explorer", "Every conversation in the database. Search any column, sort, and download the result.")

conn = open_app_database()
store = RecordStore(conn)

if store.count() == 0:
    st.info("The database has no data yet. Run `python fetch_data.py` then `python load_data.py`.")
    st.stop()

# search and sort controls, in one card
with st.container(border=True):
    c1, c2, c3, c4 = st.columns([1.1, 1.8, 1.1, 0.8])
    search_column = c1.selectbox("Search in", store.columns, index=store.columns.index("destination"))
    # the column name is checked by RecordStore; the text goes in a ? placeholder
    search_text = c2.text_input("Contains", placeholder="e.g. Rome")
    df = store.search(search_column, search_text) if search_text else store.all()
    sort_column = c3.selectbox("Sort by", df.columns, index=list(df.columns).index("id"))
    c4.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    largest_first = c4.toggle("Largest first", value=False)

df = df.sort_values(sort_column, ascending=not largest_first, na_position="last")

left, right = st.columns([3, 1])
left.markdown(f"**{len(df):,}** of {store.count():,} conversations · empty cells mean the customer never gave that value")
right.download_button("Download CSV", df.to_csv(index=False), "trips.csv", "text/csv",
                      icon=":material/download:", use_container_width=True)

st.dataframe(
    df,
    hide_index=True,
    use_container_width=True,
    height=520,
    column_config={
        "id": st.column_config.NumberColumn("ID", width="small"),
        "dialogue_id": st.column_config.TextColumn("Dialogue ID", width="medium"),
        "origin": "Origin",
        "destination": "Destination",
        "start_date": "Start date",
        "budget": st.column_config.NumberColumn("Budget", format="$%d"),
        "n_adults": st.column_config.NumberColumn("Adults", width="small"),
        "n_turns": st.column_config.NumberColumn("Turns", width="small"),
        "n_frames": st.column_config.NumberColumn("Trips explored", width="small"),
        "n_offers": st.column_config.NumberColumn("Offers", width="small"),
        "n_no_result": st.column_config.NumberColumn("No results", width="small"),
        "booked": st.column_config.CheckboxColumn("Booked", width="small"),
        "last_offer_price": st.column_config.NumberColumn("Last offer", format="$%d"),
        "duration_min": st.column_config.NumberColumn("Minutes", format="%.1f", width="small"),
        "user_rating": st.column_config.ProgressColumn("Rating", min_value=0, max_value=5, format="%.1f"),
        "task_success": st.column_config.CheckboxColumn("Agent success", width="small"),
    },
)
conn.close()
footer()
