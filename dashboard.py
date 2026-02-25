#!/usr/bin/env python3
"""
dashboard.py - Streamlit dashboard to visualize output/output.csv
Run: streamlit run dashboard.py
"""
import streamlit as st
import pandas as pd
import time, os

st.set_page_config(page_title="Ticket Analyzer Dashboard", layout="wide")
st.title("Real-Time Customer Support Ticket Analyzer")

DATA_FILE = "output/output.csv"

st.sidebar.markdown("### Controls")
refresh = st.sidebar.slider("Auto-refresh interval (s)", 1, 10, 3)
show_urgent_only = st.sidebar.checkbox("Show urgent only", value=False)

def load_data():
    if not os.path.exists(DATA_FILE):
        return pd.DataFrame(columns=["ticket_id","message","sentiment","dominant_emotion","urgency","keywords"])
    df = pd.read_csv(DATA_FILE)
    return df

placeholder = st.empty()
while True:
    df = load_data()
    if show_urgent_only:
        df = df[df["urgency"]=="urgent"]
    with placeholder.container():
        st.subheader("Latest tickets")
        st.dataframe(df.tail(50))
        st.markdown("### Counts")
        counts = df["urgency"].value_counts().to_dict()
        st.write(counts)
        st.markdown("### Sentiment distribution")
        st.bar_chart(df["sentiment"].value_counts())
    time.sleep(refresh)