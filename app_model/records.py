"""
records.py - the RecordStore class: create, read, update and delete trips.

Every value goes into the SQL through a ? placeholder. A placeholder cannot protect
a column NAME, so names are checked against the real list of columns first.
"""

import uuid

import pandas as pd

# Columns a user may type into on the Manage page (id and dialogue_id are not editable).
EDITABLE = [
    "origin", "destination", "start_date", "budget", "n_adults",
    "booked", "last_offer_price", "user_rating",
]
NUMBER_COLUMNS = {"budget", "n_adults", "booked", "last_offer_price", "user_rating",
                  "n_turns", "n_frames", "n_offers", "n_no_result", "duration_min", "task_success"}


class RecordStore:
    """All the SQL for one table, kept in one place.

    The connection and the table name are stored once in the object (self), so
    the methods do not need them passed in every time.
    """

    def __init__(self, conn, table="dialogues"):
        self.conn = conn
        self.table = table
        self._columns = None

    # ---- safety checks -------------------------------------------------------------

    @property
    def columns(self):
        """The real column names, read once from the database and then remembered."""
        if self._columns is None:
            info = self.conn.execute(f"PRAGMA table_info({self.table})").fetchall()
            self._columns = [row[1] for row in info]
        return self._columns

    def check_column(self, column):
        if column not in self.columns:
            raise ValueError(f"Unknown column: {column}")

    @staticmethod
    def check_value(column, value):
        """Reject values that make no sense before they reach the database."""
        if column in NUMBER_COLUMNS and value not in (None, ""):
            value = float(value)                     # raises ValueError for "abc"
            if value < 0:
                raise ValueError(f"{column} cannot be negative.")
        if column == "user_rating" and value not in (None, "") and not 1 <= value <= 5:
            raise ValueError("user_rating must be between 1 and 5.")
        if column == "booked" and value not in (None, "") and value not in (0, 1):
            raise ValueError("booked must be 0 or 1.")
        if column == "destination" and not str(value).strip():
            raise ValueError("destination cannot be empty.")
        return value

    # ---- create ----------------------------------------------------------------------

    def add(self, values):
        """INSERT one row from a {column: value} dictionary. Returns the new id."""
        values = dict(values)
        values.setdefault("dialogue_id", f"manual-{uuid.uuid4().hex[:12]}")
        for column, value in values.items():
            self.check_column(column)
            values[column] = self.check_value(column, value)
        names = ", ".join(values)
        marks = ", ".join("?" for _ in values)
        cur = self.conn.execute(
            f"INSERT INTO {self.table} ({names}) VALUES ({marks})", tuple(values.values())
        )
        self.conn.commit()
        return cur.lastrowid

    def replace_all(self, df):
        """Empty the table and insert every row of a DataFrame (used by load_data.py)."""
        keep = [c for c in df.columns if c in self.columns and c != "id"]
        rows = df[keep].astype(object).where(df[keep].notna(), None).values.tolist()
        marks = ", ".join("?" for _ in keep)
        self.conn.execute(f"DELETE FROM {self.table}")
        self.conn.executemany(
            f"INSERT INTO {self.table} ({', '.join(keep)}) VALUES ({marks})", rows
        )
        self.conn.commit()
        return len(rows)

    # ---- read ------------------------------------------------------------------------

    def all(self):
        return pd.read_sql(f"SELECT * FROM {self.table}", self.conn)

    def count(self):
        return self.conn.execute(f"SELECT COUNT(*) FROM {self.table}").fetchone()[0]

    def get(self, row_id):
        """One row as a dictionary, or None if the id does not exist."""
        df = pd.read_sql(f"SELECT * FROM {self.table} WHERE id = ?", self.conn, params=(row_id,))
        return None if df.empty else df.iloc[0].to_dict()

    def search(self, column, text):
        """Rows where a column contains some text (case does not matter)."""
        self.check_column(column)
        sql = f"SELECT * FROM {self.table} WHERE CAST({column} AS TEXT) LIKE ?"
        return pd.read_sql(sql, self.conn, params=(f"%{text}%",))

    # ---- update ------------------------------------------------------------------------

    def update(self, row_id, column, value):
        """UPDATE one value in one row. Returns how many rows changed (0 = no such id)."""
        self.check_column(column)
        if column not in EDITABLE:
            raise ValueError(f"{column} cannot be edited.")
        value = self.check_value(column, value)
        cur = self.conn.execute(
            f"UPDATE {self.table} SET {column} = ? WHERE id = ?", (value, row_id)
        )
        self.conn.commit()
        return cur.rowcount

    # ---- delete ------------------------------------------------------------------------

    def delete(self, row_id):
        """DELETE one row. Without WHERE every row in the table would go."""
        cur = self.conn.execute(f"DELETE FROM {self.table} WHERE id = ?", (row_id,))
        self.conn.commit()
        return cur.rowcount
