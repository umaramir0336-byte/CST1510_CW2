"""
ai.py - ask an AI model (Google Gemini, free tier) questions about the trips data.

Gemini, Groq and OpenAI all accept the same `openai` library, so only the settings change.
We send a SUMMARY of the data, not the whole table: it is cheaper, faster,
and keeps the individual records private.
"""

from openai import OpenAI, OpenAIError

from app_model.analytics import TripAnalytics

AI_PROVIDER = "gemini"          # "gemini", "groq" or "openai"
AI_SETTINGS = {
    "gemini": {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
               "model": "gemini-flash-lite-latest"},
    "groq":   {"base_url": "https://api.groq.com/openai/v1", "model": "llama-3.3-70b-versatile"},
    "openai": {"base_url": None, "model": "gpt-4o-mini"},
}
# Model names change over time. If you get "model not found", paste a current name from
# the provider's model list into "model" above.

SYSTEM_PROMPT = (
    "You are a careful data assistant inside a travel-booking analytics app. "
    "You are given a summary of the app's data: conversations between customers and "
    "travel agents from the Microsoft Frames data set. Answer using only that summary. "
    "If the summary does not contain the answer, say so instead of guessing. Keep answers short."
)


def build_data_summary(df, sample_rows=5):
    """The text the AI reads: headline numbers plus a few example rows."""
    analytics = TripAnalytics(df)
    columns = ["destination", "origin", "budget", "n_adults", "outcome", "user_rating"]
    sample = analytics.df[columns].head(sample_rows).to_string(index=False)
    return f"{analytics.summary_text()}\n\nExample rows:\n{sample}"


def make_client(api_key):
    settings = AI_SETTINGS[AI_PROVIDER]
    # max_retries: try again automatically if the service is briefly busy (HTTP 503)
    return OpenAI(api_key=api_key, base_url=settings["base_url"], timeout=60, max_retries=3)


def ask_ai(question, df, api_key=None, history=None, client=None):
    """Ask one question about the data. Returns the answer as text, never raises.

    history: the earlier chat, a list of {"role": ..., "content": ...} dictionaries.
    client:  can be passed in by a test, so no real network call is made.
    """
    if not question or not question.strip():
        return "Please type a question."
    if client is None:
        if not api_key:
            return "No API key found. See the Ask AI page for how to add one."
        client = make_client(api_key)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": build_data_summary(df)},
    ]
    messages += (history or [])[-10:]            # only the last 10 messages, to keep it small
    messages.append({"role": "user", "content": question.strip()})

    try:
        response = client.chat.completions.create(
            model=AI_SETTINGS[AI_PROVIDER]["model"],
            messages=messages,
            temperature=0.2,
        )
    except OpenAIError as error:
        return f"The AI service returned an error: {error}"
    return response.choices[0].message.content
