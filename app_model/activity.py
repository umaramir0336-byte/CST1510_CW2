"""
activity.py - write to and read from the activity_log table.
"""

import pandas as pd


def log_event(conn, username, action, detail=""):
    """Record one event, e.g. log_event(conn, "anna", "login", "success")."""
    conn.execute(
        "INSERT INTO activity_log (username, action, detail) VALUES (?, ?, ?)",
        (username, action, detail),
    )
    conn.commit()


def recent_events(conn, limit=20):
    """The newest events first."""
    return pd.read_sql(
        "SELECT created_at, username, action, detail FROM activity_log ORDER BY id DESC LIMIT ?",
        conn,
        params=(limit,),
    )
