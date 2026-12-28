"""Private Telegram Bot API transport. Never log a URL containing the bot token."""
import base64
import json
import secrets
from urllib.request import Request, urlopen

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


class TelegramError(RuntimeError):
    pass


def seal(token):
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
               info=b"BeyondSyntax/private-review/v1").derive(token.encode())
    return Fernet(base64.urlsafe_b64encode(key))


class Bot:
    def __init__(self, token):
        if not token or ":" not in token:
            raise ValueError("Configure TELEGRAM_BOT_TOKEN")
        self.token = token

    def call(self, method, files=None, **params):
        if files:
            boundary = secrets.token_hex(20)
            body = bytearray()
            for field, value in params.items():
                text = json.dumps(value, ensure_ascii=False) if not isinstance(value,str) else value
                body.extend((f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"'
                             f'\r\n\r\n{text}\r\n').encode())
            for name, path in files.items():
                body.extend((f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; '
                             f'filename="{name}.jpg"\r\nContent-Type: image/jpeg\r\n\r\n').encode())
                body.extend(path.read_bytes())
                body.extend(b"\r\n")
            body.extend(f'--{boundary}--\r\n'.encode())
            mime = "multipart/form-data; boundary=" + boundary
        else:
            body = json.dumps(params).encode()
            mime = "application/json"
        try:
            req = Request(f"https://api.telegram.org/bot{self.token}/{method}",
                          data=bytes(body), headers={"Content-Type": mime})
            with urlopen(req, timeout=45) as response:
                result = json.load(response)
            if result["ok"]:
                return result["result"]
        except Exception:
            pass
        raise TelegramError(f"Telegram {method} failed. Check token, chat access and polling setup.")

    def updates(self, offset):
        return self.call("getUpdates", offset=offset, timeout=0, limit=100,
                         allowed_updates=["callback_query", "message"])

    def message(self, chat, text, **kwargs):
        return self.call("sendMessage", chat_id=chat, text=text, **kwargs)

    def album(self, chat, paths):
        files = {f"image{i}": p for i,p in enumerate(paths)}
        media = [{"type":"photo","media":"attach://"+name} for name in files]
        return self.call("sendMediaGroup", files=files, chat_id=chat, media=media)

    def acknowledge(self, callback_id):
        try:
            self.call("answerCallbackQuery", callback_query_id=callback_id)
        except TelegramError:
            # Polling can outlive the callback. A normal message confirms the decision.
            pass
