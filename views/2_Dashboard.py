"""
views/2_Dashboard.py - headline numbers and charts, worked out by TripAnalytics.
"""

import altair as alt
import streamlit as st

from app_model.analytics import BAND_ORDER, TripAnalytics
from app_model.records import RecordStore
from app_model.session import require_login
from app_model.startup import open_app_database
from app_model.ui import ACCENT, CORAL, card_title, footer, page_header

require_login()
page_header("📊", "Dashboard", "What makes a conversation end in a booking? Use the filters on the left to focus.")

conn = open_app_database()
df = RecordStore(conn).all()
conn.close()

if df.empty:
    st.info("The database is empty. Run `python load_data.py` first.")
    st.stop()

all_trips = TripAnalytics(df)

# ---- filters in the sidebar -------------------------------------------------------
st.sidebar.markdown("#### Filters")
bands = st.sidebar.multiselect("Budget band", BAND_ORDER, default=BAND_ORDER)
top_names = all_trips.top_destinations(30)["destination"].tolist()
destinations = st.sidebar.multiselect("Destination", sorted(top_names), placeholder="All destinations")
trips = all_trips.filtered(destinations=destinations, bands=bands)

if trips.df.empty:
    st.warning("No conversations match these filters.")
    st.stop()


def style(chart, height=320):
    """One look for every chart: same font, light grid, no outer border."""
    return (chart.properties(height=height)
            .configure(font="Inter")
            .configure_view(strokeWidth=0)
            .configure_axis(gridColor="#eef1f5", domainColor="#d5dce5", labelColor="#5b6b7f",
                            titleColor="#5b6b7f", titleFontWeight=600)
            .configure_legend(labelColor="#5b6b7f", titleColor="#5b6b7f", orient="top"))


# ---- headline numbers -----------------------------------------------------------
h = trips.headline()
overall = all_trips.headline()
filtered = len(trips.df) != len(all_trips.df)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Conversations", f"{h['trips']:,}")
c2.metric("Booking rate", f"{h['booking_rate']}%",
          delta=f"{h['booking_rate'] - overall['booking_rate']:+.1f} pts vs all" if filtered else None)
c3.metric("Average rating", h["avg_rating"] if h["avg_rating"] is not None else "-")
c4.metric("Average turns", h["avg_turns"])

st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

# ---- charts ---------------------------------------------------------------------------
left, right = st.columns(2, gap="medium")

with left, st.container(border=True):
    card_title("Booking rate by budget band", "Does stating a budget make a booking more likely?")
    chart = alt.Chart(trips.booking_rate_by_band()).mark_bar(color=ACCENT, cornerRadiusTopLeft=6,
                                                             cornerRadiusTopRight=6).encode(
        x=alt.X("budget_band:N", sort=BAND_ORDER, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("booking_rate:Q", title="% booked", scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip("budget_band", title="Band"), alt.Tooltip("count", title="Chats"),
                 alt.Tooltip("booking_rate", title="% booked")],
    )
    st.altair_chart(style(chart), use_container_width=True)

with right, st.container(border=True):
    card_title("Most requested destinations", "Pale bar: all chats · dark bar: ended in a booking")
    top = trips.top_destinations(10)
    chart = alt.Chart(top).transform_fold(["trips", "booked"], as_=["measure", "count"]).mark_bar(
        cornerRadiusTopRight=4, cornerRadiusBottomRight=4).encode(
        y=alt.Y("destination:N", sort="-x", title=None, axis=alt.Axis(labelOverlap=False, labelLimit=140)),
        x=alt.X("count:Q", title="Conversations", stack=None),
        color=alt.Color("measure:N", scale=alt.Scale(domain=["trips", "booked"], range=["#bcd3e4", ACCENT]),
                        title=None),
        tooltip=["destination", "trips", "booked"],
    )
    st.altair_chart(style(chart), use_container_width=True)

left, right = st.columns(2, gap="medium")
with left, st.container(border=True):
    card_title("Customer rating: booked vs not booked", "Average survey rating out of 5")
    chart = alt.Chart(trips.rating_by_outcome()).mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6,
                                                          size=90).encode(
        x=alt.X("outcome:N", title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("user_rating:Q", title="Average rating", scale=alt.Scale(domain=[0, 5])),
        color=alt.Color("outcome:N", scale=alt.Scale(domain=["Booked", "Not booked"], range=[ACCENT, CORAL]),
                        legend=None),
        tooltip=["outcome", "user_rating"],
    )
    st.altair_chart(style(chart), use_container_width=True)

with right, st.container(border=True):
    card_title("Booking rate vs 'no results' replies", "Each failed search makes a booking less likely")
    chart = alt.Chart(trips.booking_rate_by_no_result()).mark_bar(color=CORAL, cornerRadiusTopLeft=6,
                                                                   cornerRadiusTopRight=6).encode(
        x=alt.X("no_result_replies:N", title="Times the agent said 'no results'", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("booking_rate:Q", title="% booked", scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip("no_result_replies", title="Replies"), alt.Tooltip("count", title="Chats"),
                 alt.Tooltip("booking_rate", title="% booked")],
    )
    st.altair_chart(style(chart), use_container_width=True)

footer()
