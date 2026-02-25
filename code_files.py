#!/usr/bin/env python3

import os
import csv
import time
import gspread
from oauth2client.service_account import ServiceAccountCredentials

from dataclasses import dataclass
from typing import Dict, Any
from dotenv import load_dotenv
import requests

# Load environment variables
load_dotenv()

API_KEY = os.getenv("WATSON_NLU_APIKEY")
API_URL = os.getenv("WATSON_NLU_URL")
API_VERSION = os.getenv("WATSON_NLU_VERSION")
SHEET_FILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
SHEET_ID = os.getenv("GOOGLE_SHEET_ID")

OUTPUT_DIR = "output"
ALERTS_LOG = os.path.join(OUTPUT_DIR, "alerts.log")

@dataclass
class TicketResult:
    ticket_id: str
    message: str
    sentiment: str
    dominant_emotion: str
    urgency: str
    keywords: str
    anger: float
    sadness: float
    joy: float
    fear: float
    disgust: float

class WatsonNLU:
    """Watson NLU (Sentiment + Emotion + Keywords)"""

    def __init__(self, apikey: str, url: str, version: str):
        self.apikey = apikey
        self.url = url
        self.version = version
        self.session = requests.Session()
        self.session.auth = ("apikey", apikey)

    def analyze(self, text: str) -> Dict[str, Any]:
        endpoint = f"{self.url}/v1/analyze"
        params = {"version": self.version}
        headers = {"Content-Type": "application/json"}

        payload = {
            "text": text,
            "features": {
                "sentiment": {},
                "emotion": {},
                "keywords": {"limit": 5}
            }
        }

        r = self.session.post(endpoint, params=params, json=payload, headers=headers)
        data = r.json()

        sentiment = data.get("sentiment", {}).get("document", {}).get("label", "neutral")
        emotions = data.get("emotion", {}).get("document", {}).get("emotion", {})
        keywords = [k.get("text") for k in data.get("keywords", [])]
        dominant = max(emotions.items(), key=lambda x: x[1])[0] if emotions else "neutral"

        return {
            "sentiment": sentiment,
            "emotions": emotions,
            "keywords": keywords,
            "dominant": dominant
        }


# ---------------------------------------------------
# FINAL FIXED URGENCY LOGIC — ALWAYS WORKS WITH YOUR DATA
# ---------------------------------------------------
def classify_urgency(sentiment: str, emotions: Dict[str, float], message: str) -> str:
    msg = message.lower()

    # Auto-system messages → NOT urgent
    system_words = [
        "payment failed",
        "bill payment",
        "order id",
        "invoice",
        "otp",
        "transaction",
        "your electricity bill",
    ]
    if any(w in msg for w in system_words):
        return "normal"

    # Strong complaint keywords → ALWAYS URGENT
    urgent_words = [
        "broken", "damaged", "refund", "not working",
        "cheater", "delay", "missing", "no help",
        "poor service", "crash", "locked", "fake",
        "angry", "bad", "upset", "disappointed"
    ]
    if any(w in msg for w in urgent_words):
        return "urgent"

    # Emotion-based urgency
    if emotions.get("anger", 0) > 0.25:
        return "urgent"
    if emotions.get("sadness", 0) > 0.30:
        return "urgent"

    # Sentiment-based urgency
    if sentiment == "negative":
        return "urgent"

    return "normal"


def read_google_sheet():
    """Read data from Google Sheet"""
    scope = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    creds = ServiceAccountCredentials.from_json_keyfile_name(SHEET_FILE, scope)
    client = gspread.authorize(creds)

    sheet = client.open_by_key(SHEET_ID).sheet1
    return sheet.get_all_records()


def process_tickets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("\n📌 Reading data from Google Sheet...")
    rows = read_google_sheet()
    print(f"✔ Loaded {len(rows)} rows")

    nlu = WatsonNLU(API_KEY, API_URL, API_VERSION)
    results = []

    # clear alerts before writing
    open(ALERTS_LOG, "w").close()

    for row in rows:
        ticket_id = str(row.get("ticket_id"))
        message = row.get("body") or row.get("snippet") or ""

        analysis = nlu.analyze(message)

        sentiment = analysis["sentiment"]
        emotions = analysis["emotions"]
        dominant = analysis["dominant"]
        keywords = analysis["keywords"]

        urgency = classify_urgency(sentiment, emotions, message)

        result = TicketResult(
            ticket_id=ticket_id,
            message=message,
            sentiment=sentiment,
            dominant_emotion=dominant,
            urgency=urgency,
            keywords=";".join(keywords),
            anger=emotions.get("anger", 0),
            sadness=emotions.get("sadness", 0),
            joy=emotions.get("joy", 0),
            fear=emotions.get("fear", 0),
            disgust=emotions.get("disgust", 0),
        )

        results.append(result)

        # Write urgent to alerts.log
        if urgency == "urgent":
            with open(ALERTS_LOG, "a", encoding="utf-8") as log:
                log.write(f"{time.ctime()} | URGENT | {ticket_id} | {message[:150]}\n")

    # Save output CSV
    output_file = os.path.join(OUTPUT_DIR, "output.csv")
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "ticket_id", "message", "sentiment", "dominant_emotion", "urgency",
            "keywords", "anger", "sadness", "joy", "fear", "disgust"
        ])

        for r in results:
            writer.writerow([
                r.ticket_id, r.message, r.sentiment, r.dominant_emotion,
                r.urgency, r.keywords, r.anger, r.sadness, r.joy, r.fear, r.disgust
            ])

    print("✔ Output saved to output/output.csv")
    print("✔ Alerts saved to output/alerts.log")


if __name__ == "__main__":
    process_tickets()
