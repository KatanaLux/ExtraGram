#!/usr/bin/env python3
"""ExtraGram login-code bot.

- Users chat with this (real Telegram) bot and get a virtual phone number (+7 or +1).
- They enter that number in the ExtraGram app.
- Teamgram POSTs the login code to /code (docker-internal only); the bot delivers it to the owner of the number.
"""
import hashlib
import hmac
import json
import logging
import os
import random
import re
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import phonenumbers
import requests

TOKEN = os.environ["BOT_TOKEN"]
SECRET = os.environ["BOT_SECRET"]
ALLOWED = {int(x) for x in os.environ.get("ALLOWED_USER_IDS", "").replace(" ", "").split(",") if x}
MAX_PER_USER = int(os.environ.get("MAX_NUMBERS_PER_USER", "5"))
DB_PATH = os.environ.get("DB_PATH", "/data/numbers.db")
HTTP_PORT = int(os.environ.get("HTTP_PORT", "8181"))
OTP_SECRET = os.environ.get("OTP_WEBHOOK_SECRET", "")  # gramsrv OTP webhook v1 signing secret
OTP_MAX_SKEW = 300
API = f"https://api.telegram.org/bot{TOKEN}"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("tgbot")

_db_lock = threading.Lock()
_db = None


def db():
    global _db
    if _db is None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        _db = sqlite3.connect(DB_PATH, check_same_thread=False)
        _db.execute(
            "CREATE TABLE IF NOT EXISTS numbers (digits TEXT PRIMARY KEY, display TEXT NOT NULL,"
            " region TEXT NOT NULL, chat_id INTEGER NOT NULL, created INTEGER NOT NULL)"
        )
        _db.execute("CREATE TABLE IF NOT EXISTS deliveries (id TEXT PRIMARY KEY, created INTEGER NOT NULL)")
        _db.commit()
    return _db


US_AREA = [212, 310, 415, 305, 206, 312, 404, 512, 602, 617, 702, 713, 720, 858, 919, 503, 615, 901, 303, 646]


def _valid(num: str):
    try:
        p = phonenumbers.parse(num, None)
    except phonenumbers.NumberParseException:
        return None
    return p if phonenumbers.is_valid_number(p) else None


def generate_number(region: str):
    """Return (digits, display) for a valid, not yet issued number."""
    for _ in range(500):
        if region == "RU":
            num = "+79" + "".join(random.choices("0123456789", k=9))
        else:
            area = random.choice(US_AREA)
            if _ < 100:  # first choice: reserved fictional range 555-0100..0199 (cannot belong to a real person)
                num = f"+1{area}555{random.randint(100, 199):04d}"
            else:
                num = f"+1{area}{random.randint(2, 9)}{random.randint(0, 99):02d}{random.randint(0, 9999):04d}"
        p = _valid(num)
        if not p:
            continue
        digits = num[1:]
        with _db_lock:
            exists = db().execute("SELECT 1 FROM numbers WHERE digits=?", (digits,)).fetchone()
        if exists:
            continue
        return digits, phonenumbers.format_number(p, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
    raise RuntimeError("could not generate a number")


def tg(method: str, **params):
    try:
        r = requests.post(f"{API}/{method}", json=params, timeout=40)
        data = r.json()
        if not data.get("ok"):
            log.warning("telegram %s failed: %s", method, data.get("description"))
        return data
    except Exception as e:  # noqa: BLE001
        log.warning("telegram %s error: %s", method, type(e).__name__)
        return {"ok": False}


def main_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "🇷🇺 Номер +7", "callback_data": "new:RU"}, {"text": "🇺🇸 Number +1", "callback_data": "new:US"}],
            [{"text": "📋 Мои номера", "callback_data": "list"}],
        ]
    }


def list_numbers(chat_id: int):
    with _db_lock:
        return db().execute(
            "SELECT digits, display FROM numbers WHERE chat_id=? ORDER BY created", (chat_id,)
        ).fetchall()


def show_list(chat_id: int):
    rows = list_numbers(chat_id)
    if not rows:
        tg("sendMessage", chat_id=chat_id, text="У тебя пока нет номеров. Выбери:", reply_markup=main_keyboard())
        return
    buttons = [[{"text": f"🗑 Удалить {d}", "callback_data": f"del:{dg}"}] for dg, d in rows]
    text = "Твои номера:\n" + "\n".join(f"• <code>{d}</code>" for _, d in rows)
    tg("sendMessage", chat_id=chat_id, text=text, parse_mode="HTML",
       reply_markup={"inline_keyboard": buttons + main_keyboard()["inline_keyboard"]})


def issue_number(chat_id: int, region: str):
    if len(list_numbers(chat_id)) >= MAX_PER_USER:
        tg("sendMessage", chat_id=chat_id,
           text=f"Лимит {MAX_PER_USER} номеров. Удали ненужный в «Мои номера».")
        return
    digits, display = generate_number(region)
    with _db_lock:
        db().execute("INSERT INTO numbers VALUES (?,?,?,?,?)", (digits, display, region, chat_id, int(time.time())))
        db().commit()
    tg("sendMessage", chat_id=chat_id, parse_mode="HTML",
       text=f"Твой номер:\n<code>{display}</code>\n\nВведи его в приложении ExtraGram. "
            f"Код для входа придёт сюда, в этот чат.")


def delete_number(chat_id: int, digits: str):
    with _db_lock:
        db().execute("DELETE FROM numbers WHERE digits=? AND chat_id=?", (digits, chat_id))
        db().commit()


def allowed(user_id: int) -> bool:
    return not ALLOWED or user_id in ALLOWED


def handle_update(u: dict):
    if "message" in u:
        m = u["message"]
        uid, chat_id = m["from"]["id"], m["chat"]["id"]
        if m["chat"].get("type") != "private":
            return
        if not allowed(uid):
            tg("sendMessage", chat_id=chat_id, text="Нет доступа.")
            return
        text = (m.get("text") or "").strip()
        if text.startswith("/mynumbers"):
            show_list(chat_id)
        else:
            tg("sendMessage", chat_id=chat_id, reply_markup=main_keyboard(),
               text="Привет! Я выдаю номер для входа в ExtraGram и присылаю коды подтверждения.\nВыбери номер:")
    elif "callback_query" in u:
        cq = u["callback_query"]
        uid, chat_id = cq["from"]["id"], cq["message"]["chat"]["id"]
        tg("answerCallbackQuery", callback_query_id=cq["id"])
        if not allowed(uid):
            return
        data = cq.get("data", "")
        if data.startswith("new:") and data[4:] in ("RU", "US"):
            issue_number(chat_id, data[4:])
        elif data == "list":
            show_list(chat_id)
        elif data.startswith("del:"):
            delete_number(chat_id, re.sub(r"\D", "", data[4:]))
            show_list(chat_id)


def poll_loop():
    offset = 0
    while True:
        data = tg("getUpdates", offset=offset, timeout=30, allowed_updates=["message", "callback_query"])
        if not data.get("ok"):
            time.sleep(5)
            continue
        for u in data["result"]:
            offset = u["update_id"] + 1
            try:
                handle_update(u)
            except Exception:  # noqa: BLE001
                log.exception("update handling failed")


class CodeHandler(BaseHTTPRequestHandler):
    def _reply(self, status: int, body: dict):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):  # noqa: N802
        self._reply(200, {"ok": True}) if self.path == "/health" else self._reply(404, {"ok": False})

    def _otp_delivery(self):
        """gramsrv OTP webhook v1: signed POST with {delivery_id, channel, recipient, code, purpose}."""
        def reject(status, code, retryable=False):
            return self._reply(status, {"accepted": False, "error_code": code, "retryable": retryable})

        if not OTP_SECRET:
            return reject(503, "NOT_CONFIGURED", True)
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 16384)
            raw = self.rfile.read(length)
            ts = self.headers.get("X-Telesrv-Timestamp", "")
            sig = self.headers.get("X-Telesrv-Signature", "").strip().lower()
            if sig.startswith("sha256="):
                sig = sig[7:]
            if abs(time.time() - int(ts)) > OTP_MAX_SKEW:
                return reject(401, "STALE_TIMESTAMP")
            mac = hmac.new(OTP_SECRET.encode(), ts.encode() + b"." + raw, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(mac, sig):
                return reject(401, "BAD_SIGNATURE")
            body = json.loads(raw)
            delivery_id = str(body["delivery_id"])
            channel = body.get("channel")
            digits = re.sub(r"\D", "", str(body["recipient"]))
            code = re.sub(r"\D", "", str(body["code"]))
            purpose = str(body.get("purpose", "login_sms"))
        except Exception:  # noqa: BLE001
            return reject(400, "BAD_REQUEST")
        if channel != "sms" or not code:
            return reject(422, "CHANNEL_UNSUPPORTED")
        with _db_lock:
            row = db().execute("SELECT chat_id, display FROM numbers WHERE digits=?", (digits,)).fetchone()
            if not row:
                log.info("otp for unknown number ...%s", digits[-4:])
                return reject(422, "RECIPIENT_INVALID")
            cur = db().execute("INSERT OR IGNORE INTO deliveries VALUES (?,?)", (delivery_id, int(time.time())))
            db().commit()
            fresh = cur.rowcount == 1
        if not fresh:  # replay of the same delivery id: acknowledge without sending again
            return self._reply(200, {"accepted": True, "message_id": "duplicate"})
        what = "Подтверждение смены номера" if purpose == "change_phone" else "Код входа ExtraGram"
        res = tg("sendMessage", chat_id=row[0], parse_mode="HTML",
                 text=f"🔐 {what}: <b>{code}</b>\nНомер: <code>{row[1]}</code>\n\nНикому не сообщай этот код.")
        if not res.get("ok"):
            with _db_lock:
                db().execute("DELETE FROM deliveries WHERE id=?", (delivery_id,))
                db().commit()
            return reject(502, "DELIVERY_FAILED", True)
        log.info("otp delivered for number ...%s", digits[-4:])
        return self._reply(200, {"accepted": True, "message_id": f"tg-{res['result']['message_id']}"})

    def do_POST(self):  # noqa: N802
        if self.path == "/v1/otp/deliveries":
            return self._otp_delivery()
        if self.path != "/code":
            return self._reply(404, {"ok": False})
        if not hmac.compare_digest(self.headers.get("X-Secret", ""), SECRET):
            return self._reply(403, {"ok": False})
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 4096)
            body = json.loads(self.rfile.read(length))
            digits = re.sub(r"\D", "", str(body["phone"]))
            code = re.sub(r"\D", "", str(body["code"]))
        except Exception:  # noqa: BLE001
            return self._reply(400, {"ok": False})
        with _db_lock:
            row = db().execute("SELECT chat_id, display FROM numbers WHERE digits=?", (digits,)).fetchone()
        if not row or not code:
            log.info("code request for unknown number ...%s", digits[-4:])
            return self._reply(404, {"ok": False})
        res = tg("sendMessage", chat_id=row[0], parse_mode="HTML",
                 text=f"🔐 Код входа ExtraGram: <b>{code}</b>\nНомер: <code>{row[1]}</code>\n\n"
                      f"Никому не сообщай этот код.")
        if not res.get("ok"):
            return self._reply(502, {"ok": False})
        log.info("code delivered for number ...%s", digits[-4:])
        return self._reply(200, {"ok": True})

    def log_message(self, *_args):  # silence default access log (it would print nothing sensitive, but stay quiet)
        pass


if __name__ == "__main__":
    db()
    threading.Thread(target=poll_loop, daemon=True).start()
    log.info("bot started; code endpoint on :%d", HTTP_PORT)
    ThreadingHTTPServer(("0.0.0.0", HTTP_PORT), CodeHandler).serve_forever()
