"""
load_data.py - put DATA/dialogues.csv into the SQLite database. Safe to run again.

Run it:  python load_data.py
"""

from pathlib import Path

import pandas as pd

from app_model.db import connect_database
from app_model.records import RecordStore
from app_model.schema import create_all_tables

CSV_PATH = Path(__file__).parent / "DATA" / "dialogues.csv"


if __name__ == "__main__":
    if not CSV_PATH.exists():
        print("DATA/dialogues.csv not found - run fetch_data.py first.")
    else:
        conn = connect_database()
        create_all_tables(conn)
        store = RecordStore(conn)
        loaded = store.replace_all(pd.read_csv(CSV_PATH))
        print(f"Loaded {loaded} rows. The dialogues table now has {store.count()} rows.")
        conn.close()
