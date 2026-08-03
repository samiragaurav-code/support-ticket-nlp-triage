"""
Triage analyst console for the Enterprise Customer Support Ticket NLP Triage
Engine.

Lets a support analyst (or, in this course, a student) paste a raw,
uncleaned ticket -- HTML and all -- straight from an email client or web
form, and see instantly which queue the model would route it to, how
confident it is, and the full probability distribution across every triage
category.
"""

from __future__ import annotations

import os

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

BACKEND_BASE_URL = os.environ.get("BACKEND_BASE_URL", "http://localhost:8000")

ACCENT_COLOR = "#2a78d6"
MUTED_COLOR = "#c3c2b7"

SAMPLE_TICKETS = {
    "Fraud Alert (HTML + shouting)": (
        "<div>URGENT!! Someone logged into my account from a location I dont recognize. "
        "There is a charge of $349.00 from CloudStore that I NEVER approved.</div>"
        "<br><br>Sent from my iPhone"
    ),
    "Billing Dispute (typos)": (
        "I was charged the wrong ammount on my last invocie. My statement shows $129.99 but "
        "I was quoted $79.99 when I upgraded to the Pro Dashboard. Please issue a refund.<br>"
    ),
    "Account Lockout (multilingual)": (
        "I cant log in to my account no matter what I try. Two factor authentication is asking "
        "for a code but I switched phones. Por favor ayuda lo antes posible, es urgente."
    ),
}

st.set_page_config(
    page_title="Support Ticket NLP Triage Engine",
    page_icon=":memo:",
    layout="wide",
)


@st.cache_data(ttl=30)
def fetch_health() -> dict:
    resp = requests.get(f"{BACKEND_BASE_URL}/health", timeout=5)
    resp.raise_for_status()
    return resp.json()


def call_classify(raw_text: str) -> dict:
    resp = requests.post(f"{BACKEND_BASE_URL}/classify", json={"raw_text": raw_text}, timeout=30)
    if resp.status_code != 200:
        raise RuntimeError(f"{resp.status_code}: {resp.text}")
    return resp.json()


st.title("Enterprise Customer Support Ticket NLP Triage Engine")
st.caption(
    "Paste a raw, uncleaned ticket exactly as a customer submitted it -- HTML tags, typos, "
    "boilerplate signatures and all. The model cleans it with the same pipeline used in "
    "training, then classifies it in real time."
)

with st.sidebar:
    st.header("Service Status")
    try:
        health = fetch_health()
        backend_ok = True
    except Exception as exc:  # noqa: BLE001
        st.error(f"Cannot reach backend at {BACKEND_BASE_URL}: {exc}")
        health = {"status": "unreachable", "model_loaded": False}
        backend_ok = False

    st.caption(f"Backend status: **{health.get('status', 'unknown')}**")
    st.caption(f"Champion model loaded: **{health.get('model_loaded', False)}**")

    st.divider()
    st.subheader("Try a Sample Ticket")
    sample_choice = st.selectbox("Sample", ["-- none --"] + list(SAMPLE_TICKETS.keys()))

if "ticket_text" not in st.session_state:
    st.session_state.ticket_text = ""
if sample_choice != "-- none --":
    st.session_state.ticket_text = SAMPLE_TICKETS[sample_choice]

raw_text = st.text_area(
    "Raw ticket text",
    key="ticket_text",
    height=220,
    placeholder="Paste or type a raw customer support ticket here...",
)

classify_clicked = st.button("Classify Ticket", type="primary", disabled=not backend_ok)

if classify_clicked:
    if not raw_text.strip():
        st.warning("Enter some ticket text before classifying.")
        st.stop()

    try:
        with st.spinner("Cleaning text and requesting classification..."):
            result = call_classify(raw_text)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Classification request failed: {exc}")
        st.stop()

    col1, col2, col3 = st.columns(3)
    col1.metric("Predicted Category", result["predicted_category"])
    col2.metric("Confidence", f"{result['confidence'] * 100:.1f}%")
    col3.metric("Model", f"{result['model_family']} (v{result['model_version']})")

    probs_df = pd.DataFrame(result["probabilities"]).sort_values("probability", ascending=True)
    bar_colors = [
        ACCENT_COLOR if cat == result["predicted_category"] else MUTED_COLOR
        for cat in probs_df["category"]
    ]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=probs_df["probability"],
        y=probs_df["category"],
        orientation="h",
        marker_color=bar_colors,
        text=[f"{p * 100:.1f}%" for p in probs_df["probability"]],
        textposition="outside",
        cliponaxis=False,
    ))
    fig.update_layout(
        title="Classification Confidence by Category",
        xaxis_title="Probability",
        xaxis=dict(range=[0, 1], tickformat=".0%"),
        yaxis_title=None,
        template="plotly_white",
        height=360,
        margin=dict(l=10, r=60, t=60, b=40),
    )
    st.plotly_chart(fig, use_container_width=True)

    with st.expander("What the cleaning pipeline saw (post HTML-strip / typo-normalize / tokenize)"):
        st.code(result["cleaned_text"], language=None)

    with st.expander("Raw API response"):
        st.json(result)
else:
    st.info("Paste a ticket above (or choose a sample from the sidebar) and click **Classify Ticket**.")

st.divider()
st.caption(
    "Data lineage: raw ticket text -> shared HTML/boilerplate/typo cleaning pipeline -> "
    "TF-IDF + classifier trained with MLflow tracking -> champion model served here."
)
