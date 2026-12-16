"""
ui.py - the look of the app: one stylesheet and a few small building blocks.

Every page calls these instead of repeating HTML, so the whole app looks the same.
Only presentation lives here; no data or SQL.
"""

import streamlit as st

APP_NAME = "Frames Travel Insights"
NAVY = "#0b1f3a"
ACCENT = "#2a6f97"
CORAL = "#e07a5f"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"], .stMarkdown, .stText, input, textarea, button, label {
    font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
}
/* page background and width */
[data-testid="stAppViewContainer"] { background: #f4f6fa; }
[data-testid="stMainBlockContainer"], .block-container { padding-top: 2.2rem; max-width: 1280px; }

/* hide Streamlit's developer chrome */
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], .stDeployButton { visibility: hidden; display: none; }
[data-testid="stHeader"] { background: transparent; height: 0; }

/* sidebar */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #0b1f3a 0%, #12305a 100%); }
[data-testid="stSidebar"] * { color: #dbe5f1; }
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] { border-radius: 8px; margin: 2px 0; }
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover { background: rgba(255,255,255,0.08); }
[data-testid="stSidebar"] [aria-current="page"] { background: rgba(255,255,255,0.14) !important; }
[data-testid="stSidebar"] [aria-current="page"] span { color: #ffffff !important; font-weight: 600; }
[data-testid="stSidebar"] input, [data-testid="stSidebar"] [data-baseweb="select"] * { color: #1d2a35 !important; }
[data-testid="stSidebar"] [data-baseweb="tag"] { background: #2a6f97 !important; }
[data-testid="stSidebar"] [data-baseweb="tag"] * { color: #ffffff !important; }
[data-testid="stSidebar"] .stButton button { background: transparent; border: 1px solid rgba(255,255,255,0.35); color: #ffffff; width: 100%; }
[data-testid="stSidebar"] .stButton button:hover { border-color: #ffffff; background: rgba(255,255,255,0.08); }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,0.15); }

/* metric cards */
[data-testid="stMetric"] {
    background: #ffffff; border: 1px solid #e4e9f0; border-radius: 14px;
    padding: 18px 20px; box-shadow: 0 1px 3px rgba(16,24,40,0.06);
}
[data-testid="stMetricLabel"] p { color: #5b6b7f; font-size: 0.82rem; font-weight: 600;
    text-transform: uppercase; letter-spacing: 0.04em; }
[data-testid="stMetricValue"] { color: #0b1f3a; font-weight: 700; }

/* bordered containers become white cards */
[data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stVerticalBlock"] > div[style*="border"] {
    background: #ffffff; border-radius: 14px !important; border-color: #e4e9f0 !important;
    box-shadow: 0 1px 3px rgba(16,24,40,0.05);
}

/* buttons */
.stButton button, .stFormSubmitButton button, .stDownloadButton button {
    border-radius: 10px; font-weight: 600; padding: 0.5rem 1.1rem;
}
.stFormSubmitButton button[kind="secondaryFormSubmit"], .stFormSubmitButton button {
    background: #2a6f97; color: #ffffff; border: none;
}
.stFormSubmitButton button:hover { background: #1f5677; color: #ffffff; }

/* tabs */
.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid #e4e9f0; }
.stTabs [data-baseweb="tab"] { padding: 8px 16px; border-radius: 8px 8px 0 0; font-weight: 600; }

/* inputs */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] { border-radius: 10px !important; }
[data-testid="stForm"] { background: #ffffff; border: 1px solid #e4e9f0; border-radius: 14px; padding: 1.4rem; }

/* custom blocks */
.fti-brand { display:flex; align-items:center; gap:10px; padding: 4px 0 14px 0; }
.fti-brand .logo { width:38px; height:38px; border-radius:10px; background:#2a6f97;
    display:flex; align-items:center; justify-content:center; font-size:20px; }
.fti-brand .name { font-weight:700; font-size:1.02rem; color:#ffffff !important; line-height:1.15; }
.fti-brand .sub { font-size:0.72rem; color:#9fb3cc !important; letter-spacing:0.05em; text-transform:uppercase; }
.fti-user { background: rgba(255,255,255,0.07); border-radius: 10px; padding: 10px 12px; margin: 6px 0 10px 0; }
.fti-user .who { font-weight:600; color:#ffffff !important; }
.fti-user .role { display:inline-block; margin-top:4px; font-size:0.7rem; font-weight:700; letter-spacing:0.05em;
    text-transform:uppercase; padding:2px 8px; border-radius:20px; background:#e07a5f; color:#ffffff !important; }

.fti-header { margin-bottom: 1.2rem; }
.fti-crumb { font-size:0.78rem; color:#7a8aa0; font-weight:600; letter-spacing:0.05em; text-transform:uppercase; }
.fti-title { display:flex; align-items:center; gap:12px; margin-top:4px; }
.fti-title .chip { width:44px; height:44px; border-radius:12px; background:#e3eef6;
    display:flex; align-items:center; justify-content:center; font-size:22px; }
.fti-title h1 { font-size:1.85rem; font-weight:700; color:#0b1f3a; margin:0; padding:0; }
.fti-sub { color:#5b6b7f; margin-top:6px; font-size:0.97rem; }

.fti-card-title { font-weight:700; color:#0b1f3a; font-size:1.02rem; margin-bottom:2px; }
.fti-card-sub { color:#7a8aa0; font-size:0.84rem; margin-bottom:6px; }

.fti-hero { background: linear-gradient(135deg, #0b1f3a 0%, #1c4b7a 60%, #2a6f97 100%);
    border-radius: 18px; padding: 38px 36px; color:#ffffff; min-height: 470px; }
.fti-hero h1 { color:#ffffff; font-size:2.1rem; font-weight:700; line-height:1.15; margin:14px 0 10px 0; }
.fti-hero p { color:#cfdcec; font-size:1rem; line-height:1.55; }
.fti-hero .badge { display:inline-block; background:rgba(255,255,255,0.14); color:#ffffff; font-size:0.75rem;
    font-weight:700; letter-spacing:0.06em; text-transform:uppercase; padding:5px 12px; border-radius:20px; }
.fti-stats { display:flex; gap:14px; margin-top:28px; flex-wrap:wrap; }
.fti-stat { background:rgba(255,255,255,0.10); border:1px solid rgba(255,255,255,0.18); border-radius:12px;
    padding:14px 16px; min-width:120px; }
.fti-stat .v { font-size:1.45rem; font-weight:700; color:#ffffff; }
.fti-stat .l { font-size:0.75rem; color:#b9cce2; text-transform:uppercase; letter-spacing:0.05em; }
.fti-feature { color:#dbe5f1; font-size:0.92rem; margin-top:8px; }

.fti-locked { background:#ffffff; border:1px solid #e4e9f0; border-radius:16px; padding:40px; text-align:center;
    max-width:560px; margin:60px auto 0 auto; box-shadow:0 1px 3px rgba(16,24,40,0.06); }
.fti-locked .icon { font-size:42px; }
.fti-locked h2 { color:#0b1f3a; margin:10px 0 6px 0; }
.fti-locked p { color:#5b6b7f; }
.fti-footer { color:#9aa8b8; font-size:0.78rem; text-align:center; margin-top:2.5rem; }
</style>
"""


def apply_style():
    """Inject the stylesheet. Called once per run from main.py (and by pages run on their own)."""
    st.markdown(CSS, unsafe_allow_html=True)


def sidebar_brand():
    st.sidebar.markdown(
        f"""<div class="fti-brand"><div class="logo">✈️</div>
        <div><div class="name">{APP_NAME}</div><div class="sub">CST1510 · Analytics</div></div></div>""",
        unsafe_allow_html=True,
    )


def sidebar_user(username, role):
    st.sidebar.markdown(
        f"""<div class="fti-user"><div class="who">👤 {username}</div>
        <span class="role">{role}</span></div>""",
        unsafe_allow_html=True,
    )


def page_header(icon, title, subtitle):
    """The heading at the top of every page: breadcrumb, icon chip, title and one line of help."""
    st.markdown(
        f"""<div class="fti-header"><div class="fti-crumb">{APP_NAME} &nbsp;/&nbsp; {title}</div>
        <div class="fti-title"><div class="chip">{icon}</div><h1>{title}</h1></div>
        <div class="fti-sub">{subtitle}</div></div>""",
        unsafe_allow_html=True,
    )


def card_title(title, subtitle=""):
    """Title line inside a st.container(border=True) card."""
    sub = f'<div class="fti-card-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(f'<div class="fti-card-title">{title}</div>{sub}', unsafe_allow_html=True)


def locked_message():
    st.markdown(
        """<div class="fti-locked"><div class="icon">🔒</div><h2>Sign in required</h2>
        <p>This page shows protected data. Please sign in from the Sign in page to continue.</p></div>""",
        unsafe_allow_html=True,
    )


def footer():
    st.markdown(
        f'<div class="fti-footer">{APP_NAME} · Data: Microsoft Research Frames · Built with Streamlit for CST1510</div>',
        unsafe_allow_html=True,
    )
