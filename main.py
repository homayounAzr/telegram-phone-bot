# main.py
import os
import re
import requests
from flask import Flask, request, jsonify
import logging

# --- CONFIG ---
BOT_TOKEN = "8239275225:AAEUjC4TPvXfCb0w8hh5yV_aZANzRQOoHcI"  # 🔴 REPLACE THIS!
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# Helper: send message back to user
def send_message(chat_id, text):
    url = f"{TELEGRAM_API}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown"
    }
    requests.post(url, json=payload)

# Telegram webhook endpoint
@app.route(f"/{BOT_TOKEN}", methods=["POST"])
def telegram_webhook():
    update = request.get_json()
    app.logger.info(f"Update: {update}")

    if "message" not in update:
        return jsonify({"ok": True})

    message = update["message"]
    chat_id = message["chat"]["id"]
    text = message.get("text", "").strip()

    if text == "/start":
        reply = (
            "👋 Hi! Send me a webpage URL (e.g. `https://example.com`),\n"
            "and I’ll try to find phone numbers on it!"
        )
        send_message(chat_id, reply)
        return jsonify({"ok": True})

    if text.startswith(("http://", "https://")):
        try:
            # Fetch the webpage
            response = requests.get(text, timeout=10)
            response.raise_for_status()

            # Extract visible text (basic)
            page_text = response.text

            # Find possible phone numbers (simple regex)
            phone_pattern = r'[\+\(]?[1-9][0-9 .\-\(\)]{7,}[0-9]'
            phones = re.findall(phone_pattern, page_text)

            # Clean and deduplicate
            cleaned = []
            for p in phones:
                clean = re.sub(r'[^\d\+]', '', p)
                if len(clean) >= 7 and clean not in cleaned:
                    cleaned.append(clean)

            if cleaned:
                result = "📞 Found phone number(s):\n" + "\n".join(f"`{p}`" for p in cleaned[:5])
            else:
                result = "❌ No phone numbers found on that page."

        except Exception as e:
            result = f"⚠️ Error: {str(e)[:120]}"

        send_message(chat_id, result)
    else:
        send_message(chat_id, "Please send a valid URL starting with `http://` or `https://`.")

    return jsonify({"ok": True})

# Health check (required by Render)
@app.route("/health")
def health():
    return "OK", 200

if __name__ == "__main__":
    app.run(port=5000)