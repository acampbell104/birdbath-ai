# birdbath-ai (full package v10)

**Pi user:** `jadal`  
**GitHub:** `acampbell104` / **repo:** `birdbath-ai`

Features:
- PIR-gated motion capture (PiCam + PIR) → `captures/` (burst + cooldown)
- Web UI (Flask) with **OpenAI-first** prediction (Canberra/ACT context) + local model comparison
- Label via autocomplete (your `labelled/` species first, then Canberra list ~100)
- Retrain MobileNet v2 on labels
- Telegram alerts (OpenAI-first suggestions, two-way "yes / no <species>") + daily summary
- Test harness + PIR watcher
- Systemd services + timers

---
## 0) Laptop → GitHub
```bash
git init
git add .
git commit -m "birdbath-ai v10"
git branch -M main
git remote add origin https://github.com/acampbell104/birdbath-ai.git
git push -u origin main
```

## 1) On the Pi (user: jadal)
```bash
sudo apt update
sudo apt install -y python3-pip python3-venv python3-picamera2 git
cd ~
git clone https://github.com/acampbell104/birdbath-ai.git
cd birdbath-ai
python3 -m venv venv && source venv/bin/activate
pip install --upgrade pip && pip install -r requirements.txt
mkdir -p captures labelled models logs
```

### Configure
Edit `config.yaml` for camera pin and Telegram (optional).

### First run (no birds needed)
Terminal A (simulate):
```bash
python simulate_capture.py
```
Terminal B (start server):
```bash
python bird_server.py
# open http://<pi-ip>:8000
```

Label some images → retrain:
```bash
python retrain.py
```

## 2) Autostart (systemd)
```bash
cd systemd
for f in *.service *.timer; do sudo cp "$f" /etc/systemd/system/; done
sudo systemctl daemon-reload
sudo systemctl enable birdbath-server@jadal.service --now
sudo systemctl enable birdbath-motion@jadal.service --now
# timers
sudo systemctl enable birdbath-retrain@jadal.timer --now
sudo systemctl enable birdbath-summary@jadal.timer --now
```

## 3) Telegram (optional)
Edit `config.yaml` (enable + token + chat_id), then:
```bash
sudo systemctl enable birdbath-telegram@jadal.service --now
```

## 4) OpenAI (required for suggestions)
**Shell (manual runs):**
```bash
echo 'export OPENAI_API_KEY="<YOUR_OPENAI_API_KEY>"' >> ~/.bashrc
source ~/.bashrc
```

**systemd services (recommended):**
```bash
sudo systemctl edit birdbath-telegram@jadal.service
```
Paste:
```
[Service]
Environment=OPENAI_API_KEY=<YOUR_OPENAI_API_KEY>
```
Then:
```bash
sudo systemctl daemon-reload
sudo systemctl restart birdbath-telegram@jadal.service
```

> Note: ~/.bashrc env vars are not inherited by systemd — use the drop-in above.

## 5) Motion tuning (no code edits)
Create an override to set burst/cooldown:
```bash
sudo systemctl edit birdbath-motion@jadal.service
```
Paste:
```
[Service]
Environment=BURST_MAX_SEC=8
Environment=SETTLE_SEC=1.0
Environment=COOLDOWN_SEC=5
Environment=SHOT_INTERVAL=0.8
```
Restart:
```bash
sudo systemctl daemon-reload
sudo systemctl restart birdbath-motion@jadal.service
```

## 6) Utilities
- `pir_watch.py` — quick sensor check
- `simulate_capture.py` — feed test images
- `logs/sightings.csv` — confident predictions log

---
### Notes
- Classes are subfolders in `labelled/`; saved to `models/classes.json`.
- Model weights: `models/model.pth`.
- The web UI shows AI suggestion + local model; it does not auto-label — you keep control.

---
## 7) Housekeeping (auto-prune + disk alerts)
The cleanup job deletes files in `captures/` older than **10 days** (configurable) and sends a Telegram alert if disk usage ≥ **85%**.

Configure in `config.yaml`:
```yaml
housekeeping:
  retention_days: 10        # delete captures older than this
  disk_alert_threshold: 85  # % used; Telegram alert if >= threshold
  run_hour: 3               # when to run daily cleanup
  run_minute: 15
```

Enable the timer:
```bash
sudo systemctl enable birdbath-cleanup@jadal.timer --now
```

Run once immediately (optional):
```bash
sudo systemctl start birdbath-cleanup@jadal.service
```
