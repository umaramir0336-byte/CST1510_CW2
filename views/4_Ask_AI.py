"""
views/4_Ask_AI.py - AI Assistant: chat with an AI model about the trips data.
"""

import os

import streamlit as st

from app_model.ai import AI_PROVIDER, AI_SETTINGS, ask_ai
from app_model.records import RecordStore
from app_model.session import require_login
from app_model.startup import open_app_database
from app_model.ui import card_title, footer, page_header

require_login()
page_header("🤖", "AI Assistant",
            f"Ask questions about the data in plain English · {AI_PROVIDER.title()} · {AI_SETTINGS[AI_PROVIDER]['model']}")


def find_api_key():
    """Environment variable first, then .streamlit/secrets.toml (or the Cloud Secrets box)."""
    key = os.environ.get("AI_API_KEY")
    if key:
        return key
    try:
        return st.secrets["AI_API_KEY"]
    except Exception:          # no secrets file, or no such key
        return None


api_key = find_api_key()
if not api_key:
    with st.container(border=True):
        card_title("Connect an AI key to start", "Everything else in the app works without one")
        st.markdown(
            "1. Get a free key at **aistudio.google.com/apikey** (Google Gemini).\n"
            "2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.\n"
            "3. Paste the key into it and restart the app.\n\n"
            "The key stays on your computer: `secrets.toml` is listed in `.gitignore`."
        )
    footer()
    st.stop()

conn = open_app_database()
df = RecordStore(conn).all()
conn.close()

if "chat" not in st.session_state:
    st.session_state["chat"] = []

if not st.session_state["chat"]:
    st.caption("The assistant sees a summary of the data, not every row. Try one of these:")
    c1, c2, c3 = st.columns(3)
    examples = ["Which budget band books most often?", "What are the top three destinations?",
                "How do 'no results' replies affect bookings?"]
    for column, example in zip((c1, c2, c3), examples):
        if column.button(example, use_container_width=True):
            st.session_state["pending"] = example
            st.rerun()

for message in st.session_state["chat"]:
    with st.chat_message(message["role"]):
        st.write(message["content"])

question = st.chat_input("Ask a question about the data") or st.session_state.pop("pending", None)
if question:
    with st.chat_message("user"):
        st.write(question)
    with st.spinner("Thinking..."):
        answer = ask_ai(question, df, api_key, st.session_state["chat"])
    with st.chat_message("assistant"):
        st.write(answer)
    st.session_state["chat"] += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]

if st.session_state["chat"] and st.button("Clear chat", icon=":material/delete_sweep:"):
    st.session_state["chat"] = []
    st.rerun()
