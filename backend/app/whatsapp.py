import os
import httpx


def send(phone: str, text: str):
    token, pid = os.getenv("WHATSAPP_TOKEN"), os.getenv("WHATSAPP_PHONE_ID")
    if not token or not pid:
        return
    httpx.post(
        f"https://graph.facebook.com/v20.0/{pid}/messages",
        headers={"Authorization": f"Bearer {token}"},
        json={"messaging_product": "whatsapp", "to": phone, "type": "text", "text": {"body": text}},
        timeout=15,
    )
