#!/usr/bin/env python3
import os, csv, json, yaml
from datetime import datetime
from flask import Flask, render_template, request, redirect, send_from_directory, url_for, flash
from PIL import Image
import torch
from torchvision import transforms, models
from openai_helper import guess_common_name

APP_ROOT = os.path.dirname(os.path.abspath(__file__))
CAPTURE_DIR = os.path.join(APP_ROOT, "captures")
LABELLED_DIR = os.path.join(APP_ROOT, "labelled")
MODELS_DIR = os.path.join(APP_ROOT, "models")
LOGS_DIR = os.path.join(APP_ROOT, "logs")
os.makedirs(LOGS_DIR, exist_ok=True)

with open(os.path.join(APP_ROOT,"config.yaml")) as f:
    CFG = yaml.safe_load(f)

CLASSES_JSON = os.path.join(MODELS_DIR, "classes.json")
MODEL_PATH = os.path.join(MODELS_DIR, "model.pth")

app = Flask(__name__)
app.secret_key = CFG.get("flask",{}).get("secret","dev")

def list_classes():
    items = [d for d in os.listdir(LABELLED_DIR) if os.path.isdir(os.path.join(LABELLED_DIR, d))]
    items.sort()
    return items

def load_canberra_species():
    path = os.path.join(APP_ROOT, "canberra_species.txt")
    species = []
    try:
        with open(path) as f:
            for line in f:
                name = line.strip().lower()
                if name:
                    species.append(name)
    except Exception:
        pass
    return species

def list_species_options():
    base = set(load_canberra_species())
    lbl = set(list_classes())
    lbl_norm = {c.replace("_", " ") for c in lbl}
    remaining = sorted(s for s in base if s not in lbl_norm)
    labelled_sorted = sorted(lbl_norm)
    opts = labelled_sorted + remaining
    return opts

def load_model(classes):
    model = models.mobilenet_v2(weights=None)
    model.classifier[1] = torch.nn.Linear(model.last_channel, max(1,len(classes)))
    if os.path.exists(MODEL_PATH) and classes:
        state = torch.load(MODEL_PATH, map_location="cpu")
        model.load_state_dict(state, strict=False)
    model.eval()
    return model

def preprocess():
    return transforms.Compose([transforms.Resize((224,224)), transforms.ToTensor()])

classes = list_classes()
with open(CLASSES_JSON,"w") as f: json.dump(classes, f, indent=2)
model = load_model(classes)
transform = preprocess()

def log_sighting(filename, prediction, confidence):
    path = os.path.join(LOGS_DIR, "sightings.csv")
    exists = os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if not exists: w.writerow(["timestamp","filename","prediction","confidence"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), filename, prediction, f"{confidence:.4f}"])

@app.route("/")
def index():
    images = sorted([f for f in os.listdir(CAPTURE_DIR) if f.lower().endswith((".jpg",".jpeg",".png"))])
    return render_template("index.html", images=images, classes=classes, species_options=list_species_options())

@app.route("/captures/<path:filename>")
def serve_capture(filename):
    return send_from_directory(CAPTURE_DIR, filename)

@app.route("/label", methods=["POST"])
def label_image():
    fname = request.form["fname"].strip()
    label = request.form["label"].strip().lower().replace(" ", "_")
    src = os.path.join(CAPTURE_DIR, fname)
    if not os.path.exists(src):
        flash("Image not found."); return redirect(url_for("index"))
    dstdir = os.path.join(LABELLED_DIR, label)
    os.makedirs(dstdir, exist_ok=True)
    os.replace(src, os.path.join(dstdir, fname))
    flash(f"Labeled {fname} → {label}")
    return redirect(url_for("index"))

@app.route("/predict", methods=["POST"])
def predict():
    fname = request.form["fname"]
    path = os.path.join(CAPTURE_DIR, fname)
    if not os.path.exists(path):
        flash("Image not found."); return redirect(url_for("index"))
    # OpenAI-first
    ai_name = guess_common_name(path) or "unknown"
    # Local model comparison
    img = Image.open(path).convert("RGB")
    tensor = transform(img).unsqueeze(0)
    with torch.no_grad():
        logits = model(tensor)
    probs = torch.nn.functional.softmax(logits, dim=1)[0].tolist()
    top_idx = int(torch.argmax(logits, dim=1))
    local_class = classes[top_idx] if classes else "unknown"
    local_conf = float(probs[top_idx]) if classes else 0.0
    return render_template("predict.html", filename=fname, ai_prediction=ai_name, local_prediction=local_class, local_confidence=f"{local_conf:.2%}")

@app.route("/retrain", methods=["POST"])
def retrain():
    rc = os.system("python3 retrain.py")
    if rc == 0:
        global classes, model
        with open(CLASSES_JSON) as f: classes = json.load(f)
        model = load_model(classes)
        flash("Retrain complete. Model reloaded.")
    else:
        flash("Retrain failed. Check logs.")
    return redirect(url_for("index"))

if __name__ == "__main__":
    host = CFG.get("flask",{}).get("host","0.0.0.0")
    port = int(CFG.get("flask",{}).get("port",8000))
    app.run(host=host, port=port)