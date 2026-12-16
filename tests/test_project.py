"""
tests/test_project.py - automatic checks. No internet and no API key are needed.

Run them from the project folder:  python -m pytest -v
Each database test gets its own empty database in a temporary folder (tmp_path),
so the real data is never changed. The two page tests at the end only read it.
"""

import gzip
import json

import pandas as pd
import pytest

from app_model.ai import ask_ai, build_data_summary
from app_model.analytics import TripAnalytics
from app_model.db import connect_database
from app_model.dialogue import Dialogue, parse_number
from app_model.frames_loader import FramesLoader
from app_model.records import RecordStore
from app_model.schema import create_all_tables
from app_model.startup import prepare_database
from app_model.users import get_user, is_locked_out, login_user, register_user


# ---- helpers -----------------------------------------------------------------------

def make_db(tmp_path):
    conn = connect_database(tmp_path / "test.db")
    create_all_tables(conn)
    return conn


def sample_trips():
    return pd.DataFrame({
        "dialogue_id": ["a", "b", "c"],
        "origin": ["Paris", "Rome", "Oslo"],
        "destination": ["Kyoto", "Kyoto", "Lima"],
        "budget": [1000.0, 4000.0, None],
        "n_adults": [2, 1, 3],
        "n_turns": [10, 20, 30],
        "n_no_result": [0, 1, 2],
        "booked": [1, 0, 1],
        "user_rating": [5.0, 3.0, 4.0],
    })


def make_store(tmp_path):
    store = RecordStore(make_db(tmp_path))
    store.replace_all(sample_trips())
    return store


def raw_dialogue(dialogue_id="d1", budget="1700.0", adults="two", book=True):
    """A tiny conversation in the same nested shape as frames.json."""
    info = {"dst_city": [{"val": "Atlantis", "negated": False}],
            "or_city": [{"val": "Caprica", "negated": False}],
            "budget": [{"val": budget, "negated": False}],
            "n_adults": [{"val": adults, "negated": False}]}
    wizard_args = [{"key": "action", "val": "book"}] if book else [{"key": "price", "val": "$1,234.50"}]
    return {
        "id": dialogue_id, "user_id": "U1", "wizard_id": "W1",
        "labels": {"userSurveyRating": 4.0, "wizardSurveyTaskSuccessful": True},
        "turns": [
            {"author": "user", "timestamp": 0, "text": "hi",
             "labels": {"acts": [], "frames": [{"frame_id": 1, "info": info}]}},
            {"author": "wizard", "timestamp": 120000, "text": "ok",
             "labels": {"acts": [{"name": "offer", "args": wizard_args}], "frames": []}},
        ],
    }


# ---- 1-5: register and log in ----------------------------------------------------------

def test_register_then_login(tmp_path):
    conn = make_db(tmp_path)
    assert register_user(conn, "anna", "longenough1")[0] is True
    assert login_user(conn, "anna", "longenough1")[0] is True


def test_wrong_password_is_refused(tmp_path):
    conn = make_db(tmp_path)
    register_user(conn, "anna", "longenough1")
    ok, message = login_user(conn, "anna", "not-the-password1")
    assert ok is False and message == "Wrong username or password."


def test_duplicate_username_is_refused_whatever_the_case(tmp_path):
    conn = make_db(tmp_path)
    register_user(conn, "anna", "longenough1")
    assert register_user(conn, "ANNA", "longenough1") == (False, "That username is already taken.")


def test_password_is_stored_as_a_salted_bcrypt_hash(tmp_path):
    conn = make_db(tmp_path)
    register_user(conn, "anna", "longenough1")
    register_user(conn, "ben", "longenough1")          # same password, different user
    hash_a, hash_b = get_user(conn, "anna")[2], get_user(conn, "ben")[2]
    assert "longenough1" not in hash_a
    assert hash_a.startswith("$2b$")                    # bcrypt marker
    assert hash_a != hash_b                             # different salts -> different hashes


@pytest.mark.parametrize("password", ["short1", "allletters", "12345678"])
def test_weak_passwords_are_refused(tmp_path, password):
    conn = make_db(tmp_path)
    assert register_user(conn, "anna", password)[0] is False


def test_first_user_is_admin_the_rest_are_users(tmp_path):
    conn = make_db(tmp_path)
    register_user(conn, "boss", "longenough1")
    register_user(conn, "anna", "longenough1")
    assert get_user(conn, "boss")[3] == "admin"
    assert get_user(conn, "anna")[3] == "user"


def test_lockout_after_five_failed_logins():
    now = 1000.0
    assert is_locked_out([now - 1] * 4, now) is False      # 4 fails: still allowed
    assert is_locked_out([now - 1] * 5, now) is True       # 5 fails: locked
    assert is_locked_out([now - 120] * 5, now) is False    # old fails are forgotten


# ---- 8-12: database CRUD and SQL injection -------------------------------------------------

def test_create_read_update_delete(tmp_path):
    store = make_store(tmp_path)
    new_id = store.add({"destination": "Rome", "budget": 2000, "booked": 0})
    assert store.count() == 4
    assert store.get(new_id)["destination"] == "Rome"
    assert store.update(new_id, "budget", 2500) == 1
    assert store.get(new_id)["budget"] == 2500
    assert store.delete(new_id) == 1
    assert store.count() == 3


def test_update_changes_only_the_row_in_the_where(tmp_path):
    store = make_store(tmp_path)
    store.update(1, "destination", "Changed")
    names = store.all()["destination"].tolist()
    assert names == ["Changed", "Kyoto", "Lima"]


def test_update_or_delete_of_missing_id_changes_nothing(tmp_path):
    store = make_store(tmp_path)
    assert store.update(999, "budget", 1) == 0
    assert store.delete(999) == 0
    assert store.count() == 3


def test_injection_in_a_column_name_is_blocked(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ValueError):
        store.search("destination; DROP TABLE dialogues", "x")
    assert store.count() == 3


def test_injection_in_a_value_is_stored_as_plain_text(tmp_path):
    store = make_store(tmp_path)
    attack = "x'; DROP TABLE dialogues; --"
    new_id = store.add({"destination": attack})
    assert store.get(new_id)["destination"] == attack     # saved as text, not run as SQL
    assert store.count() == 4                            # the table is still there


@pytest.mark.parametrize("column, value", [("user_rating", 9), ("booked", 2), ("budget", -5), ("budget", "abc")])
def test_bad_values_are_refused(tmp_path, column, value):
    store = make_store(tmp_path)
    with pytest.raises(ValueError):
        store.update(1, column, value)


# ---- 14-18: data loading and cleaning --------------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("1700.0", 1700.0), ("$2,816.73", 2816.73), ("two", 2.0), ("-1", None), ("cheaper", None), (None, None),
])
def test_parse_number_handles_messy_text(text, expected):
    assert parse_number(text) == expected


def test_dialogue_turns_nested_json_into_one_row():
    row = Dialogue(raw_dialogue()).to_row()
    assert row["destination"] == "Atlantis"
    assert row["budget"] == 1700.0
    assert row["n_adults"] == 2
    assert row["booked"] == 1
    assert row["duration_min"] == 2.0


def test_broken_dialogue_raises_value_error():
    with pytest.raises(ValueError):
        Dialogue({"id": "no-turns", "turns": []})


def test_loader_skips_broken_entries_and_cleans(tmp_path):
    good = raw_dialogue("d1")
    bad_budget = raw_dialogue("d2", budget="0.0042", adults="12339", book=False)
    data = [good, good, bad_budget, {"oops": True}]       # duplicate + broken entry
    path = tmp_path / "frames.json.gz"
    with gzip.open(path, "wt", encoding="utf-8") as file:
        json.dump(data, file)

    loader = FramesLoader(path)
    df = loader.run()
    assert len(df) == 2
    assert loader.report["skipped_broken"] == 1
    assert loader.report["duplicates_removed"] == 1
    d2 = df[df["dialogue_id"] == "d2"].iloc[0]
    assert pd.isna(d2["budget"]) and pd.isna(d2["n_adults"])   # out of range -> missing
    assert d2["last_offer_price"] == 1234.5


def test_missing_file_gives_a_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        FramesLoader(tmp_path / "nothing.json").load_raw()


def test_download_is_used_when_the_file_is_missing(tmp_path, monkeypatch):
    """requests.get is replaced by a fake, so no real network call happens."""
    class FakeResponse:
        content = json.dumps([raw_dialogue()]).encode("utf-8")

        def raise_for_status(self):
            pass

    monkeypatch.setattr("app_model.frames_loader.requests.get", lambda url, timeout: FakeResponse())
    loader = FramesLoader(tmp_path / "frames.json", url="https://example.com/frames.json")
    assert len(loader.run()) == 1


def test_startup_loads_csv_only_once(tmp_path):
    csv = tmp_path / "dialogues.csv"
    sample_trips().to_csv(csv, index=False)
    conn = connect_database(tmp_path / "app.db")
    assert prepare_database(conn, csv) == 3
    assert prepare_database(conn, csv) == 0           # second start: data already there
    assert RecordStore(conn).count() == 3


# ---- 21-22: analytics ------------------------------------------------------------------

def test_headline_numbers():
    h = TripAnalytics(sample_trips()).headline()
    assert h == {"trips": 3, "booking_rate": 66.7, "avg_rating": 4.0, "avg_turns": 20.0}


def test_budget_bands_and_filtering():
    trips = TripAnalytics(sample_trips())
    assert trips.df["budget_band"].tolist() == ["Under 1,500", "3,000-5,000", "Not given"]
    kyoto = trips.filtered(destinations=["Kyoto"])
    assert kyoto.headline()["trips"] == 2
    assert trips.top_destinations(1).iloc[0]["destination"] == "Kyoto"


def test_booking_rate_by_no_result_groups_three_or_more():
    df = sample_trips()
    df["n_no_result"] = [0, 5, 3]                    # 5 and 3 both count as "3+"
    table = TripAnalytics(df).booking_rate_by_no_result()
    assert table["no_result_replies"].tolist() == ["0", "3+"]
    assert table["booking_rate"].tolist() == [100.0, 50.0]


# ---- 23-25: AI (a fake client stands in for Groq) ---------------------------------------

class FakeClient:
    """Pretends to be the OpenAI/Groq client and remembers what it was sent."""

    def __init__(self):
        self.sent = None
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        self.sent = kwargs["messages"]
        message = type("Message", (), {"content": "fake answer"})()
        choice = type("Choice", (), {"message": message})()
        return type("Response", (), {"choices": [choice]})()


def test_summary_contains_the_key_numbers():
    text = build_data_summary(sample_trips())
    assert "Trips (conversations): 3" in text and "Kyoto" in text


def test_ask_ai_sends_summary_and_question():
    client = FakeClient()
    answer = ask_ai("How many trips?", sample_trips(), client=client)
    assert answer == "fake answer"
    assert "Booking rate" in client.sent[1]["content"]
    assert client.sent[-1] == {"role": "user", "content": "How many trips?"}


def test_ask_ai_without_a_key_does_not_crash():
    assert "No API key" in ask_ai("hi", sample_trips())


# ---- Streamlit pages (AppTest runs a page without a browser) --------------------------------

def test_protected_page_stops_a_logged_out_user():
    from streamlit.testing.v1 import AppTest
    page = AppTest.from_file("../views/2_Dashboard.py", default_timeout=30).run()
    assert any("Sign in required" in m.value for m in page.markdown)
    assert len(page.metric) == 0                       # st.stop() ran before any chart


def test_protected_page_opens_for_a_logged_in_user():
    from streamlit.testing.v1 import AppTest
    page = AppTest.from_file("../views/2_Dashboard.py", default_timeout=30)
    page.session_state["logged_in"] = True
    page.session_state["username"] = "tester"
    page.session_state["role"] = "user"
    page.run()
    assert len(page.metric) == 4
