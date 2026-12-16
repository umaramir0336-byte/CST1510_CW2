"""
analytics.py - the TripAnalytics class: turns the trips table into numbers for the dashboard.

The pages never do the maths themselves; they create a TripAnalytics object and ask it.
That keeps the charts simple and lets the tests check the numbers without Streamlit.
"""

import pandas as pd

BUDGET_EDGES = [0, 1500, 3000, 5000, float("inf")]
BUDGET_LABELS = ["Under 1,500", "1,500-3,000", "3,000-5,000", "5,000+"]
BAND_ORDER = BUDGET_LABELS + ["Not given"]


class TripAnalytics:
    """Answers questions about a table of trips (one row per conversation)."""

    def __init__(self, df):
        self.df = self.add_labels(df)

    @staticmethod
    def add_labels(df):
        """Add two readable columns: budget_band and outcome. Returns a new table."""
        df = df.copy()
        budget = pd.to_numeric(df["budget"], errors="coerce")
        band = pd.cut(budget, BUDGET_EDGES, labels=BUDGET_LABELS, right=False)
        df["budget_band"] = band.cat.add_categories("Not given").fillna("Not given").astype(str)
        df["outcome"] = df["booked"].map({1: "Booked", 0: "Not booked"}).fillna("Unknown")
        return df

    def filtered(self, destinations=None, bands=None):
        """A new TripAnalytics object holding only the chosen rows."""
        df = self.df
        if destinations:
            df = df[df["destination"].isin(destinations)]
        if bands:
            df = df[df["budget_band"].isin(bands)]
        return TripAnalytics(df.drop(columns=["budget_band", "outcome"]))

    # ---- headline numbers -------------------------------------------------------------

    def headline(self):
        """The four numbers shown at the top of the dashboard."""
        df = self.df
        if df.empty:
            return {"trips": 0, "booking_rate": 0.0, "avg_rating": None, "avg_turns": None}
        rating = df["user_rating"].mean()
        return {
            "trips": len(df),
            "booking_rate": round(100 * df["booked"].mean(), 1),
            "avg_rating": None if pd.isna(rating) else round(rating, 2),
            "avg_turns": round(df["n_turns"].mean(), 1),
        }

    # ---- tables for the charts -----------------------------------------------------------

    def top_destinations(self, n=10):
        """The n most requested destinations, with how many trips and how many were booked."""
        table = (
            self.df.groupby("destination")
            .agg(trips=("booked", "size"), booked=("booked", "sum"))
            .sort_values(["trips", "booked"], ascending=False)
            .head(n)
            .reset_index()
        )
        return table

    def booking_rate_by_band(self):
        """Percent of trips booked in each budget band, in a sensible order."""
        table = self.df.groupby("budget_band")["booked"].agg(["count", "mean"]).reset_index()
        table["booking_rate"] = (table["mean"] * 100).round(1)
        table["budget_band"] = pd.Categorical(table["budget_band"], BAND_ORDER, ordered=True)
        return table.sort_values("budget_band")[["budget_band", "count", "booking_rate"]]

    def rating_by_outcome(self):
        """Average customer rating for booked vs not booked trips."""
        return self.df.groupby("outcome")["user_rating"].mean().round(2).reset_index()

    def booking_rate_by_no_result(self):
        """Percent booked by how many times the agent said "no results" (3 or more grouped)."""
        replies = self.df["n_no_result"].clip(upper=3).map({0: "0", 1: "1", 2: "2", 3: "3+"})
        table = self.df.groupby(replies)["booked"].agg(["count", "mean"]).reset_index()
        table.columns = ["no_result_replies", "count", "mean"]
        table["booking_rate"] = (table["mean"] * 100).round(1)
        return table[["no_result_replies", "count", "booking_rate"]]

    def summary_text(self):
        """A short plain-text summary, used as context for the AI assistant."""
        h = self.headline()
        top = self.top_destinations(5)
        bands = self.booking_rate_by_band()
        lines = [
            f"Trips (conversations): {h['trips']}",
            f"Booking rate: {h['booking_rate']}%",
            f"Average customer rating (1-5): {h['avg_rating']}",
            f"Average turns per conversation: {h['avg_turns']}",
            "Top destinations (trips, booked): "
            + ", ".join(f"{r.destination} ({r.trips}, {r.booked})" for r in top.itertuples()),
            "Booking rate by budget band: "
            + ", ".join(f"{r.budget_band}: {r.booking_rate}% of {r.count}" for r in bands.itertuples()),
            "Booking rate by number of 'no result' replies from the agent: "
            + ", ".join(f"{r.no_result_replies}: {r.booking_rate}% of {r.count}"
                        for r in self.booking_rate_by_no_result().itertuples()),
        ]
        return "\n".join(lines)
