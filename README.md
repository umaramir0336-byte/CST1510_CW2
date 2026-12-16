<div align="center">

# ✈️ Frames Travel Insights

**A secure Streamlit dashboard that shows what makes a travel-booking conversation end in a booking, for travel-agency analysts and trainers.**

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b.svg)](https://streamlit.io/)
[![Tests](https://img.shields.io/badge/tests-38%20passing-brightgreen.svg)](#running-the-tests)

[Live App](https://frames-travel-insights.streamlit.app) · [Demo Video](https://link-to-video)

<img src="docs/screenshot-dashboard.png" alt="Dashboard screenshot" width="800">

</div>

---

## About

Travel agents spend a lot of time in chat with customers, and many of those chats end without a booking. This app loads 1,369 real customer–agent conversations from the **Microsoft Research Frames** data set, turns each one into a single row (where the customer wanted to go, their budget, how many times the agent found nothing, whether it ended in a booking, and the customer's rating), stores them in SQLite, and shows the patterns on a password-protected dashboard. A logged-in user can also add, edit and delete trips and ask an AI assistant questions about the data.

## Features

- **Secure login** – registration and sign-in with bcrypt-hashed, salted passwords; password and username rules; lock-out after 5 failed attempts in 60 seconds
- **Roles** – the first account registered becomes `admin`; only admins can delete trips or see the activity log
- **SQLite database** – three tables (`users`, `dialogues`, `activity_log`) and full CRUD, every query parameterised
- **Professional interface** – branded navigation menu that only appears after sign-in, card-style metrics and charts, one shared stylesheet (`app_model/ui.py`)
- **Data Explorer** – search any column, sort, formatted columns (budgets, ratings, booked) and CSV download
- **Dashboard** – four headline metrics and four charts, with budget-band and destination filters
- **Activity log** – every register, login, add, edit and delete is recorded
- **AI Assistant** – ask questions about the data using **Google Gemini** (gemini-flash-lite-latest)
- **External data** – the nested Frames JSON is parsed by the `Dialogue` and `FramesLoader` classes and cleaned automatically
- **38 automatic tests** – no internet or API key needed

## Tech Stack

| Area | Tools |
|---|---|
| Language | Python 3.11+ |
| Web app | Streamlit, Altair |
| Database | SQLite (`sqlite3`) |
| Security | bcrypt, Streamlit secrets |
| Data | pandas, requests, re (regex) |
| AI | Google Gemini API through the `openai` library |
| Testing | pytest, Streamlit AppTest |

## Getting Started

**Prerequisites:** Python 3.11+ and Git.

```bash
git clone https://github.com/umaramir0336-byte/CST1510_CW2.git
cd CST1510_CW2
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python fetch_data.py               # DATA/frames.json -> DATA/dialogues.csv (optional, see below)
python load_data.py                # DATA/dialogues.csv  -> DATA/app.db
streamlit run main.py
```

The app opens at http://localhost:8501. The two data steps are optional: if `DATA/app.db` does not exist, the app creates it from `DATA/dialogues.csv` (included) the first time it starts.

**Raw data:** the Microsoft licence does not allow the original `frames.json` to be shared, so it is not in this repository. To rebuild `dialogues.csv` yourself, download Frames from [Microsoft Research](https://www.microsoft.com/en-us/research/project/frames-dataset/), put `frames.json` in `DATA/`, then run `python fetch_data.py`.

### Configuration

Only the **Ask AI** page needs a key; everything else works without one.

1. Get a free key at [Google AI Studio](https://aistudio.google.com/apikey).
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.
3. Put your key in it. **Never commit this file** (it is in `.gitignore`).

```toml
AI_API_KEY = "your-key-here"
```

## Usage

1. On the **Sign in** page open **Create account** (the first account is the admin), then **Sign in**.
2. **Overview** – headline numbers and shortcuts to every page.
3. **Data Explorer** – search, sort and download the 1,340 cleaned conversations.
4. **Dashboard** – filter by budget band or destination and read the metrics and charts.
5. **Manage Trips** – add a trip, edit one value, or (admin) delete a trip and view the activity log.
6. **AI Assistant** – ask, for example, *"Which budget band books most often?"*

<img src="docs/screenshot-login.png" alt="Sign in page" width="400"> <img src="docs/screenshot-home.png" alt="Overview page" width="400">

## Project Structure

```text
CST1510_CW2/
├── main.py                  # entry point: navigation menu, Sign in and Overview pages
├── views/
│   ├── 1_Data.py            # Data Explorer: search, sort, download
│   ├── 2_Dashboard.py       # Dashboard: metrics and charts
│   ├── 3_Manage.py          # Manage Trips: add / edit / delete, activity log
│   └── 4_Ask_AI.py          # AI Assistant: chat about the data
├── assets/                  # logo and icon
├── app_model/
│   ├── dialogue.py          # class Dialogue: one conversation -> one clean row
│   ├── frames_loader.py     # class FramesLoader: JSON file -> clean table
│   ├── records.py           # class RecordStore: CRUD on the dialogues table
│   ├── analytics.py         # class TripAnalytics: numbers for the dashboard
│   ├── users.py             # bcrypt, register, login, lock-out
│   ├── session.py           # st.session_state login helpers, page protection
│   ├── ui.py                # shared styling: stylesheet, page headers, cards
│   ├── activity.py          # activity_log table
│   ├── ai.py                # Gemini AI assistant
│   ├── schema.py            # CREATE TABLE statements
│   ├── startup.py           # builds the database on first run
│   └── db.py                # SQLite connection
├── DATA/
│   ├── frames.json          # raw data: download it yourself (not committed)
│   └── dialogues.csv        # cleaned, derived data (app.db is created from this)
├── tests/test_project.py    # 38 pytest checks
├── docs/                    # screenshots
├── fetch_data.py            # raw JSON -> dialogues.csv
├── load_data.py             # dialogues.csv -> SQLite
├── .streamlit/
│   ├── config.toml          # theme
│   └── secrets.toml.example # template for the API key
├── requirements.txt
├── .gitignore
└── README.md
```

## Running the Tests

```bash
python -m pytest -v
```

The tests cover registration and login, password hashing and salting, the lock-out rule, every CRUD operation, SQL-injection attempts, data cleaning on messy values, the download path (with a fake `requests.get`), the dashboard numbers, the AI call (with a fake client) and page protection (with Streamlit's `AppTest`). They use a temporary database, so your data is never changed.

## Security

- Passwords are hashed and salted with **bcrypt**; plain-text passwords are never stored.
- All SQL values use **? placeholders**; column names are checked against the real table columns.
- API keys are kept in `.streamlit/secrets.toml`, which is listed in `.gitignore`.
- Protected pages call `require_login()`, which stops the page with `st.stop()` for logged-out users.
- Repeated failed logins lock the form for 60 seconds; deleting needs the admin role.

## Deployment

The app runs on **Streamlit Community Cloud**:

1. Push the repository to GitHub.
2. Create a new app at [share.streamlit.io](https://share.streamlit.io) and select `main.py`.
3. Under *App settings → Secrets*, paste `AI_API_KEY = "your-key"`.

`app.db` is not in the repository, so the cloud app builds a fresh database from `DATA/dialogues.csv` on first start. Accounts made on the cloud app are separate from local ones and may be reset when the app restarts.

## Author

**[umaramir0336-byte](https://github.com/umaramir0336-byte)** · Student ID: _add your ID_
Built for **CST1510**, Middlesex University.

## Acknowledgements

- **Data:** Microsoft Research Frames data set (El Asri et al., 2017), [microsoft.com/en-us/research/project/frames-dataset](https://www.microsoft.com/en-us/research/project/frames-dataset/), used for non-commercial teaching purposes under the Microsoft Data License Agreement. Only derived numbers are included here; the original data is not redistributed.
- **Libraries:** [requests](https://docs.python-requests.org/en/latest/index.html), [Streamlit](https://docs.streamlit.io/), [bcrypt](https://pypi.org/project/bcrypt/), [pandas](https://pandas.pydata.org/), [Altair](https://altair-viz.github.io/), [openai](https://pypi.org/project/openai/)
- **Generative AI:** *state what you used it for, or "Not used"*
