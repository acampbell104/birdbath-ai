#!/usr/bin/env python3
import os, json, time, re, yaml
from datetime import date
from PIL import Image
import torch
from torchvision import models, transforms
from telegram import Bot, Update
from telegram.ext import Updater, MessageHandler, Filters, CallbackContext
from openai_helper import guess_common_name

APP = os.path.dirname(os.path.abspath(__file__))
CAP = os.path.join(APP,"captures"); LAB = os.path.join(APP,"labelled"); MOD = os.path.join(APP,"models")
with open(os.path.join(APP,"config.yaml")) as f: CFG = yaml.safe_load(f)
BOT_TOKEN = CFG["telegram"]["bot_token"]; CHAT_ID = CFG["telegram"]["chat_id"]; SEND_IMAGE = CFG["telegram"]["send_image_preview"]

CLASSES_JSON = os.path.join(MOD,"classes.json"); MODEL_PATH = os.path.join(MOD,"model.pth")
classes = json.load(open(CLASSES_JSON)) if os.path.exists(CLASSES_JSON) else []
model = models.mobilenet_v2(weights=None); model.classifier[1] = torch.nn.Linear(model.last_channel, max(1,len(classes)))
if classes and os.path.exists(MODEL_PATH): model.load_state_dict(torch.load(MODEL_PATH, map_location="cpu"))
model.eval()
tfm = transforms.Compose([transforms.Resize((224,224)), transforms.ToTensor()])

def predict_image(path):
    if not classes: return ("unknown",0.0)
    x = tfm(Image.open(path).convert("RGB")).unsqueeze(0)
    with torch.no_grad(): logits = model(x)
    probs = torch.nn.functional.softmax(logits, dim=1)[0].tolist()
    i = int(torch.argmax(logits, dim=1)); return (classes[i], float(probs[i]))

notified = {}
def is_new_today(spec):
    d = date.today().isoformat(); notified.setdefault(d,set())
    if spec in notified[d]: return False
    notified[d].add(spec); return True

def label_image(src, label):
    os.makedirs(os.path.join(LAB,label), exist_ok=True)
    os.replace(src, os.path.join(LAB,label, os.path.basename(src)))

def watch(bot: Bot):
    seen=set()
    while True:
        for f in sorted(os.listdir(CAP)):
            if not f.lower().endswith((".jpg",".jpeg",".png")): continue
            p=os.path.join(CAP,f); key=(f, os.path.getmtime(p))
            if key in seen: continue
            seen.add(key)
            # OpenAI FIRST with Canberra/ACT hint
            ai_guess = (guess_common_name(p) or "unknown").strip()
            if ai_guess and ai_guess != "unknown":
                sp = ai_guess.replace(" ", "_"); conf = 0.75
            else:
                sp, conf = predict_image(p)
            if conf>=0.5 and is_new_today(sp):
                txt = f"Suggestion: *{sp.replace('_',' ')}* ({conf:.0%}).\nReply 'yes' to confirm, or 'no <species>' to correct."
                if SEND_IMAGE: bot.send_photo(chat_id=CHAT_ID, photo=open(p,"rb"), caption=txt, parse_mode="Markdown")
                else: bot.send_message(chat_id=CHAT_ID, text=txt, parse_mode="Markdown")
        time.sleep(3)

def on_msg(upd: Update, ctx: CallbackContext):
    txt=(upd.message.text or "").strip()
    files=sorted([f for f in os.listdir(CAP) if f.lower().endswith(('.jpg','.jpeg','.png'))])
    if not files: upd.message.reply_text("No images yet."); return
    latest=os.path.join(CAP, files[-1])
    if re.fullmatch(r"(?i)yes", txt):
        ai = (guess_common_name(latest) or "unknown").strip()
        if ai and ai != "unknown":
            sp = ai.replace(' ', '_')
        else:
            sp,_=predict_image(latest)
        label_image(latest, sp); upd.message.reply_text(f"Labeled {sp}.")
    elif txt.lower().startswith("no "):
        lab=txt[3:].strip().lower().replace(" ","_")
        if not lab: upd.message.reply_text("Usage: no <species>"); return
        label_image(latest, lab); upd.message.reply_text(f"Updated to {lab}.")
    else:
        upd.message.reply_text("Reply 'yes' to confirm, or 'no <species>' to correct.")

def main():
    up=Updater(BOT_TOKEN, use_context=True)
    up.dispatcher.add_handler(MessageHandler(Filters.text & (~Filters.command), on_msg))
    up.start_polling(); bot=up.bot
    import threading; threading.Thread(target=watch, args=(bot,), daemon=True).start()
    up.idle()

if __name__=="__main__": main()