#!/usr/bin/env python3
"""Send a Telegram message when new IELTS dates appear on a web page."""
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGE_URL = os.environ["PAGE_URL"]
BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

SEEN_FILE = Path(__file__).with_name("seen_dates.json")

MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
DATE_RE = re.compile(
    rf"\b(?:\d{{1,2}}\s+{MONTH},?\s+20\d\d|{MONTH}\s+\d{{1,2}},?\s+20\d\d|\d{{1,2}}/\d{{1,2}}/20\d\d)\b"
)


def send(text):
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": text}).encode()
    urllib.request.urlopen(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", data, timeout=30
    )


def fetch_dates():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(PAGE_URL, timeout=90_000)
            page.wait_for_timeout(15_000)  # let JavaScript load the dates
            text = "\n".join(f.inner_text("body") for f in page.frames[:1])
        finally:
            browser.close()
    return set(DATE_RE.findall(text))


def check():
    found = fetch_dates()
    print(time.strftime("%F %T"), "found:", sorted(found) or "no dates")
    seen = set(json.loads(SEEN_FILE.read_text())) if SEEN_FILE.exists() else set()
    new = found - seen
    if new:
        send("New IELTS dates:\n" + "\n".join(sorted(new)) + "\n" + PAGE_URL)
        SEEN_FILE.write_text(json.dumps(sorted(seen | found)))


if __name__ == "__main__":
    if os.environ.get("TEST") == "workflow_dispatch":
        send("IELTS watcher works")
    check()
