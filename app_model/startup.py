"""
startup.py - get the database ready when the app starts.

On a fresh computer (or on Streamlit Community Cloud) there is no app.db yet,
because it is never committed to GitHub. This creates the tables and, if the
trips table is empty, fills it from DATA/dialogues.csv.
"""

from pathlib import Path

import pandas as pd

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.schema import create_all_tables

CSV_PATH = Path(__file__).parent.parent / "DATA" / "dialogues.csv"


def prepare_database(conn, csv_path=CSV_PATH):
    """Create the tables and load the CSV if the trips table is empty. Returns rows loaded."""
    create_all_tables(conn)
    store = RecordStore(conn)
    if store.count() == 0 and Path(csv_path).exists():
        return store.replace_all(pd.read_csv(csv_path))
    return 0


def open_app_database():
    """What every page calls: a connection to a database that is ready to use."""
    conn = connect_database()
    prepare_database(conn)
    return conn
