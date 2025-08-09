#!/usr/bin/env python3
# motion_capture_picamera2.py — PIR-gated capture (burst + cooldown)
import os, time, yaml
from datetime import datetime
import RPi.GPIO as GPIO
try:
    from picamera2 import Picamera2
except ImportError:
    raise SystemExit("picamera2 not installed. Try: sudo apt install -y python3-picamera2")

CFG = {}
try:
    with open("config.yaml") as _f:
        CFG = yaml.safe_load(_f) or {}
except Exception:
    CFG = {}

CAPTURE_DIR = CFG.get("camera", {}).get("capture_dir", "captures")
PIR_PIN      = int(CFG.get("camera", {}).get("pir_pin", 4))

# Tuning via env vars
BURST_MAX_SEC = float(os.environ.get("BURST_MAX_SEC", "8"))
SETTLE_SEC    = float(os.environ.get("SETTLE_SEC", "1.0"))
COOLDOWN_SEC  = float(os.environ.get("COOLDOWN_SEC", "5"))
SHOT_INTERVAL = float(os.environ.get("SHOT_INTERVAL", "0.8"))

os.makedirs(CAPTURE_DIR, exist_ok=True)

picam2 = Picamera2()
config = picam2.create_still_configuration(main={"size": (1280, 720)})
picam2.configure(config)
picam2.start()

GPIO.setmode(GPIO.BCM)
GPIO.setup(PIR_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)

def capture_frame(tag="motion"):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    path = os.path.join(CAPTURE_DIR, f"{tag}_{ts}.jpg")
    picam2.capture_file(path)
    print(f"[capture] {path}")
    return path

print(f"[motion] Ready. PIR on GPIO {PIR_PIN}. Saving to {CAPTURE_DIR}")
last_burst_end = 0.0

try:
    while True:
        if GPIO.input(PIR_PIN) == 1:
            now = time.time()
            if (now - last_burst_end) < COOLDOWN_SEC:
                time.sleep(0.05)
                continue

            print("[motion] PIR HIGH → starting burst")
            burst_start = time.time()
            last_shot   = 0.0

            while GPIO.input(PIR_PIN) == 1 and (time.time() - burst_start) <= BURST_MAX_SEC:
                if (time.time() - last_shot) >= SHOT_INTERVAL:
                    capture_frame("motion")
                    last_shot = time.time()
                time.sleep(0.05)

            settled_start = time.time()
            while True:
                if GPIO.input(PIR_PIN) == 1:
                    print("[motion] PIR re-trigger during settle; resuming burst")
                    break
                if (time.time() - settled_start) >= SETTLE_SEC:
                    last_burst_end = time.time()
                    print(f"[motion] Burst ended. Cooldown {COOLDOWN_SEC}s.")
                    time.sleep(0.1)
                    break
                time.sleep(0.05)
        else:
            time.sleep(0.05)

except KeyboardInterrupt:
    print("\n[motion] Stopped by user.")
finally:
    GPIO.cleanup()
    try:
        picam2.stop()
    except Exception:
        pass