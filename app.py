from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
import os
import requests
from dotenv import load_dotenv
from openai import OpenAI

# =====================
# LOAD ENV
# =====================
load_dotenv()

# =====================
# CONFIG
# =====================
VERIFY_TOKEN = "zakher_verify_token"

WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=OPENAI_API_KEY)

app = FastAPI()

# =====================
# ROOT
# =====================
@app.get("/")
def root():
    return {"status": "Zakher AI Bot running with AI 🤖"}

# =====================
# WEBHOOK VERIFY
# =====================
@app.get("/webhook")
def verify_webhook(request: Request):
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return PlainTextResponse(content=challenge)

    return PlainTextResponse(content="Verification failed", status_code=403)

# =====================
# SEND WHATSAPP MESSAGE
# =====================
def send_whatsapp_message(to: str, text: str):
    url = f"https://graph.facebook.com/v24.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text}
    }

    response = requests.post(url, headers=headers, json=payload)
    print("SEND RESPONSE:", response.status_code, response.text)

# =====================
# AI RESPONSE
# =====================
def get_ai_reply(user_text: str) -> str:
    try:
        response = client.responses.create(
            model="gpt-4o-mini",
            input=user_text
        )

        reply = response.output_text
        print("AI REPLY:", reply)

        if not reply:
            return "Bağışlayın, cavab yaradıla bilmədi 😕"

        return reply

    except Exception as e:
        print("OPENAI ERROR:", e)
        return "AI hazırda cavab verə bilmir 🤖"


# =====================
# RECEIVE MESSAGE
# =====================
@app.post("/webhook")
async def receive_message(request: Request):
    data = await request.json()
    print("INCOMING MESSAGE:", data)

    try:
        value = data["entry"][0]["changes"][0]["value"]

        # ❗ Status / delivery event-dirsə → cavab vermə
        if "messages" not in value:
            print("No user message, ignoring")
            return {"status": "ignored"}

        message = value["messages"][0]

        # ❗ Yalnız text mesajlara cavab ver
        if message.get("type") != "text":
            print("Not a text message, ignoring")
            return {"status": "ignored"}

        from_number = message["from"]
        text = message["text"]["body"]

        ai_reply = get_ai_reply(text)

        send_whatsapp_message(from_number, ai_reply)

    except Exception as e:
        print("ERROR:", e)

    return {"status": "received"}

