# Telegram setup for birdbath-ai

## 1) Create a bot
- In Telegram, talk to **@BotFather**
- Send `/newbot` and follow the prompts (name + username)
- Copy the **HTTP API token**

## 2) Get your chat ID
Option A — @userinfobot (easy):
- Start a chat with **@userinfobot**
- It replies with your numeric **ID** (your chat ID)

Option B — via your bot:
- Send any message to your bot first
- On your Pi:
  ```bash
  curl -s "https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates" | python3 -c "import sys, json; print(json.dumps(json.load(sys.stdin), indent=2))"
  ```
- Find `message.chat.id` in the JSON

## 3) Put details into config.yaml
```yaml
telegram:
  enabled: true
  bot_token: "<PASTE_YOUR_TOKEN>"
  chat_id: "<PASTE_YOUR_CHAT_ID>"
  send_image_preview: true
  rare_species: ["gang_gang_cockatoo", "glossy_black_cockatoo"]
```

## 4) Start the Telegram service
```bash
sudo systemctl enable birdbath-telegram@jadal.service --now
sudo journalctl -u birdbath-telegram@jadal -f
```