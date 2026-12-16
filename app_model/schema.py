"""
schema.py - create the three tables. Safe to call every time the app starts.
"""


def create_user_table(conn):
    """Accounts. The password is never stored, only its bcrypt hash."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role          TEXT NOT NULL DEFAULT 'user',
            created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()


def create_dialogue_table(conn):
    """One row per travel-booking conversation from the Frames data set."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS dialogues (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            dialogue_id      TEXT NOT NULL UNIQUE,
            origin           TEXT,
            destination      TEXT NOT NULL,
            start_date       TEXT,
            budget           REAL,
            n_adults         INTEGER,
            n_turns          INTEGER,
            n_frames         INTEGER,
            n_offers         INTEGER,
            n_no_result      INTEGER,
            booked           INTEGER CHECK (booked IN (0, 1)),
            last_offer_price REAL,
            duration_min     REAL,
            user_rating      REAL,
            task_success     INTEGER
        )
    """)
    conn.commit()


def create_activity_table(conn):
    """A simple audit trail: who did what, and when."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT,
            action     TEXT NOT NULL,
            detail     TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()


def create_all_tables(conn):
    create_user_table(conn)
    create_dialogue_table(conn)
    create_activity_table(conn)
