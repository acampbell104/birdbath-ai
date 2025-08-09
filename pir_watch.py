#!/usr/bin/env python3
import time, yaml, RPi.GPIO as GPIO
PIR = 4
try:
    with open("config.yaml") as f:
        cfg = yaml.safe_load(f) or {}
        PIR = int(cfg.get("camera", {}).get("pir_pin", PIR))
except Exception:
    pass

GPIO.setmode(GPIO.BCM)
GPIO.setup(PIR, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
print(f"[pir_watch] Watching PIR on BCM {PIR}. Ctrl+C to exit.")
last=None
try:
    while True:
        s=GPIO.input(PIR)
        if s!=last:
            print("[pir_watch]", "HIGH (motion)" if s else "LOW (idle)")
            last=s
        time.sleep(0.02)
except KeyboardInterrupt:
    print("\n[pir_watch] Bye.")
finally:
    GPIO.cleanup()