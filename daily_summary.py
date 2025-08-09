#!/usr/bin/env python3
import os, csv, yaml
from datetime import date
from telegram import Bot

APP = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(APP, "logs", "sightings.csv")
with open(os.path.join(APP,"config.yaml")) as f: CFG = yaml.safe_load(f)
if not CFG["telegram"]["enabled"]: raise SystemExit("Telegram not enabled")

bot = Bot(CFG["telegram"]["bot_token"]); chat = CFG["telegram"]["chat_id"]
counts = {}
today = date.today().isoformat()
if os.path.exists(LOGS):
    with open(LOGS) as f:
        for r in csv.DictReader(f):
            if r["timestamp"].startswith(today):
                s=r["prediction"]; counts[s]=counts.get(s,0)+1
msg = "*Today's sightings*\n" + "\n".join([f"• {k.replace('_',' ')}: {v}" for k,v in sorted(counts.items())]) if counts else "No sightings logged today."
bot.send_message(chat_id=chat, text=msg, parse_mode="Markdown")