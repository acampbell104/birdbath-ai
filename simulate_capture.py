#!/usr/bin/env python3
import os, time, shutil
from glob import glob
CAPTURE_DIR = "captures"; TEST_DIR = "test_images"; INTERVAL = 5
os.makedirs(CAPTURE_DIR, exist_ok=True)
imgs = sorted([p for p in glob(TEST_DIR+'/*') if p.lower().endswith(('.jpg','.jpeg','.png'))])
if not imgs: raise SystemExit("No images in test_images/")
i=0
print(f"[simulate] {len(imgs)} images → {CAPTURE_DIR} every {INTERVAL}s (Ctrl+C to stop)")
try:
    while True:
        src = imgs[i % len(imgs)]; base = os.path.basename(src)
        dst = os.path.join(CAPTURE_DIR, f"test_{int(time.time())}_{base}")
        shutil.copy2(src,dst); print("[simulate] ->", dst); i+=1; time.sleep(INTERVAL)
except KeyboardInterrupt:
    pass