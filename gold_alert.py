#!/usr/bin/env python3
"""Gold price alert: sends a Telegram message when 24K gold falls below a threshold.

Uses only the Python standard library (no pip install needed).

Setup (one time):
  1. In Telegram, talk to @BotFather -> /newbot -> copy the bot token.
  2. Send any message to your new bot, then open
     https://api.telegram.org/bot<TOKEN>/getUpdates
     and copy the number under "chat": {"id": ...}.
  3. Set environment variables:
       TELEGRAM_BOT_TOKEN   your bot token
       TELEGRAM_CHAT_ID     your chat id
     Optional:
       THRESHOLD_INR_PER_GRAM   default 12000
       CALIBRATION_FACTOR       default 1.0 (see note below)

Run:
  python gold_alert.py          # check once, alert if below threshold
  python gold_alert.py --test   # send a test Telegram message

IMPORTANT - calibration:
  The free APIs give the *international* gold price. Indian rates (MCX, Groww,
  jewellers) are higher because of import duty and other charges. Run the script
  once, compare the printed "calculated" price with the 24K rate per gram shown
  in your gold app, then set CALIBRATION_FACTOR = app_rate / calculated_rate.
  Example: calculated 10500, app shows 12400 -> CALIBRATION_FACTOR=1.181
"""

import json
import os
import sys
import urllib.parse
import urllib.request

THRESHOLD = float(os.getenv("THRESHOLD_INR_PER_GRAM", "12000"))
CALIBRATION = float(os.getenv("CALIBRATION_FACTOR", "1.0"))
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

GRAMS_PER_TROY_OUNCE = 31.1034768

GOLD_URL = "https://api.gold-api.com/price/XAU"  # USD per troy ounce
FX_URL = "https://open.er-api.com/v6/latest/USD"  # USD -> INR


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "gold-alert/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_inr_per_gram_24k():
    usd_per_oz = float(fetch_json(GOLD_URL)["price"])
    usd_inr = float(fetch_json(FX_URL)["rates"]["INR"])
    raw = usd_per_oz * usd_inr / GRAMS_PER_TROY_OUNCE
    return raw, raw * CALIBRATION


def send_telegram(text):
    if not BOT_TOKEN or not CHAT_ID:
        print("Telegram not configured (set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID).")
        return False
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": text}).encode()
    with urllib.request.urlopen(url, data=data, timeout=20) as resp:
        return resp.status == 200


def main():
    if "--test" in sys.argv:
        ok = send_telegram("Gold alert test: your bot is working.")
        print("Test message sent." if ok else "Test message failed.")
        return 0 if ok else 1

    try:
        raw, price = get_inr_per_gram_24k()
    except Exception as exc:  # network or API problem
        print(f"Could not fetch price: {exc}")
        return 1

    print(f"Calculated: {raw:,.0f} INR/g | After calibration: {price:,.0f} INR/g "
          f"| Threshold: {THRESHOLD:,.0f}")

    if price < THRESHOLD:
        msg = (f"Gold alert: 24K is about Rs {price:,.0f}/gram, "
               f"below your Rs {THRESHOLD:,.0f} target.")
        print(msg)
        send_telegram(msg)
    else:
        print("Above threshold, no alert.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
