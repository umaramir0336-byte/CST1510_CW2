"""
users.py - passwords, accounts, register and log in.

generate_hash / is_valid_hash are the Week 9 bcrypt functions.
register_user / login_user return (True or False, message) so the page can show the message.
"""

import re
import sqlite3
import time

import bcrypt

MIN_LENGTH = 8
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")   # letters, digits, _ . - and 3-30 long
MAX_FAILED = 5          # failed logins allowed ...
LOCK_SECONDS = 60       # ... inside this many seconds before the form is locked


# ---- passwords ---------------------------------------------------------------------

def generate_hash(password):
    """Turn a password into a bcrypt hash (returned as text). A new random salt every time."""
    salt = bcrypt.gensalt()                              # cost 12 by default
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def is_valid_hash(password, hashed):
    """True if the password matches the stored hash.

    checkpw reads the salt and cost back out of the stored hash, hashes the typed
    password the same way, and compares the two results.
    """
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def password_problem(password):
    """Return a message if the password is too weak, or None if it is fine."""
    if len(password) < MIN_LENGTH:
        return f"Password must be at least {MIN_LENGTH} characters."
    if len(password.encode("utf-8")) > 72:
        return "Password is too long (bcrypt only uses the first 72 bytes)."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must contain at least one letter and one number."
    return None


# ---- SQL --------------------------------------------------------------------------

def add_user(conn, username, password_hash, role="user"):
    """INSERT one user. Raises sqlite3.IntegrityError if the username is taken."""
    conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (username, password_hash, role),
    )
    conn.commit()


def get_user(conn, username):
    """SELECT one user: (id, username, password_hash, role, created_at), or None."""
    return conn.execute(
        "SELECT id, username, password_hash, role, created_at FROM users WHERE username = ?",
        (username,),
    ).fetchone()


def count_users(conn):
    return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]


def update_role(conn, username, new_role):
    cur = conn.execute("UPDATE users SET role = ? WHERE username = ?", (new_role, username))
    conn.commit()
    return cur.rowcount


def delete_user(conn, username):
    cur = conn.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.commit()
    return cur.rowcount


# ---- register and log in -------------------------------------------------------------

def register_user(conn, username, password):
    """Check the input, hash the password and store the user. The first account is the admin."""
    username = username.strip()
    if not USERNAME_PATTERN.match(username):
        return False, "Username must be 3-30 letters, numbers, _ . or -"
    problem = password_problem(password)
    if problem:
        return False, problem
    role = "admin" if count_users(conn) == 0 else "user"
    try:
        add_user(conn, username, generate_hash(password), role)
    except sqlite3.IntegrityError:                     # the UNIQUE rule on username
        return False, "That username is already taken."
    return True, f"Registered as {role}. You can log in now."


def login_user(conn, username, password):
    """Check a username and password. Returns (True or False, a message)."""
    user = get_user(conn, username.strip())
    if user is not None and is_valid_hash(password, user[2]):
        return True, "Welcome back!"
    return False, "Wrong username or password."          # same message for both problems


def is_locked_out(failed_times, now=None):
    """True if there were MAX_FAILED or more failed logins in the last LOCK_SECONDS.

    failed_times is a list of time.time() values kept in st.session_state.
    """
    now = time.time() if now is None else now
    recent = [t for t in failed_times if now - t < LOCK_SECONDS]
    return len(recent) >= MAX_FAILED
