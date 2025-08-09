#!/usr/bin/env python3
import os, time, shutil, yaml, sys
from datetime import datetime, timedelta

APP = os.path.dirname(os.path.abspath(__file__))
CAP = os.path.join(APP, "captures")
LOGS = os.path.join(APP, "logs")
CONF = os.path.join(APP, "config.yaml")

with open(CONF) as f:
    CFG = yaml.safe_load(f) or {}

keep_days = int(CFG.get("housekeeping", {}).get("retention_days", 10))
threshold = int(CFG.get("housekeeping", {}).get("disk_alert_threshold", 85))

# Telegram config (optional)
tg = CFG.get("telegram", {}) or {}
tg_enabled = bool(tg.get("enabled") and tg.get("bot_token") and tg.get("chat_id"))
bot_token = tg.get("bot_token")
chat_id = tg.get("chat_id")

def send_tg(msg: str):
    if not tg_enabled:
        return
    try:
        import requests
        requests.post(f"https://api.telegram.org/bot{bot_token}/sendMessage",
                      data={"chat_id": chat_id, "text": msg})
    except Exception as e:
        print("[cleanup] Telegram send failed:", e)

def prune_folder(path, days):
    if not os.path.isdir(path):
        return (0, 0)
    now = time.time()
    cutoff = now - days*24*3600
    deleted = 0
    freed = 0
    for root, _, files in os.walk(path):
        for fn in files:
            fp = os.path.join(root, fn)
            try:
                st = os.stat(fp)
                if st.st_mtime < cutoff:
                    freed += st.st_size
                    os.remove(fp)
                    deleted += 1
            except FileNotFoundError:
                pass
            except Exception as e:
                print("[cleanup] skip", fp, e)
    return (deleted, freed)

def human_bytes(n):
    for u in ["B","KB","MB","GB","TB"]:
        if n < 1024: return f"{n:.1f}{u}"
        n/=1024
    return f"{n:.1f}PB"

def disk_used_percent(path):
    total, used, free = shutil.disk_usage(path)
    return int(used * 100 / total)

if __name__ == "__main__":
    print(f"[cleanup] Start. Retention {keep_days} days; alert >= {threshold}% used.")
    d, b = prune_folder(CAP, keep_days)
    print(f"[cleanup] Deleted {d} old files from captures/, freed {human_bytes(b)}")

    used = disk_used_percent(APP)
    print(f"[cleanup] Disk used: {used}%")
    if used >= threshold and tg_enabled:
        send_tg(f"birdbath-ai: disk usage at {used}% (threshold {threshold}%). Consider pruning labelled/ or expanding storage.")
    print("[cleanup] Done.")