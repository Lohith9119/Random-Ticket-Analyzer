#!/usr/bin/env python3
"""
realtime_watcher.py
A simple file-watcher that polls `test_data/inbox.csv` for new tickets and processes them in real-time.
It uses the MockNLU by default; edit to use WatsonNLUClient for live calls when .env is populated.
"""
import time, csv, os, sys
from code_files import MockNLU, WatsonNLUClient, urgency_logic
from dotenv import load_dotenv
load_dotenv()

USE_WATSON = False  # change to True when you have .env filled and want real calls
INBOX = "test_data/inbox.csv"
PROCESSED = "test_data/processed_ids.txt"
OUTPUT_CSV = "output/output.csv"
ALERTS = "output/alerts.log"
POLL_INTERVAL = 3.0

os.makedirs("test_data", exist_ok=True)
os.makedirs("output", exist_ok=True)
open(INBOX, "a").close()
open(PROCESSED, "a").close()
if not os.path.exists(OUTPUT_CSV):
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        f.write("ticket_id,message,sentiment,dominant_emotion,urgency,keywords\n")

def read_processed():
    with open(PROCESSED, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f if line.strip())

def mark(id):
    with open(PROCESSED, "a", encoding="utf-8") as f:
        f.write(f"{id}\n")

print("Realtime watcher started. Append tickets to test_data/inbox.csv to simulate live input.")
try:
    while True:
        processed = read_processed()
        rows = []
        with open(INBOX, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                tid = str(r.get("ticket_id","")).strip()
                if not tid or tid in processed:
                    continue
                rows.append(r)
        if rows:
            # choose client
            client = WatsonNLUClient(os.getenv("WATSON_NLU_APIKEY") or "", os.getenv("WATSON_NLU_URL") or "") if USE_WATSON else MockNLU()
            for r in rows:
                tid = r["ticket_id"]
                msg = r["customer_message"]
                analysis = client.analyze(msg)
                sentiment = analysis["sentiment"]
                dominant = analysis["dominant"]
                keywords = ";".join(analysis.get("keywords",[]))
                urgency = urgency_logic(sentiment, analysis["emotions"])
                with open(OUTPUT_CSV, "a", newline="", encoding="utf-8") as out:
                    out.write(f'{tid},"{msg}",{sentiment},{dominant},{urgency},{keywords}\n')
                if urgency == "urgent":
                    with open(ALERTS, "a", encoding="utf-8") as a:
                        a.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} | URGENT | {tid} | {dominant} | {msg[:200]}\n")
                print(f"Processed {tid} -> {urgency} ({dominant})")
                mark(tid)
        time.sleep(POLL_INTERVAL)
except KeyboardInterrupt:
    print("Watcher stopped.")