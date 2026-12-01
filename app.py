import os
import re
import requests
import netrc  # noqa: F401  (pehle se load; threads mein lazy import atakta tha)
import email.utils  # noqa: F401
from flask import Flask, request, jsonify

app = Flask(__name__)

# ---- CONFIG (set these as Environment Variables on Render) ----
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "carditabs_verify_123")
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "").strip().strip('"').strip("'")
if WHATSAPP_TOKEN.lower().startswith("bearer "):
    WHATSAPP_TOKEN = WHATSAPP_TOKEN[7:].strip()
print(f"TOKEN CHECK: length={len(WHATSAPP_TOKEN)} start={WHATSAPP_TOKEN[:4]} end={WHATSAPP_TOKEN[-4:]}", flush=True)
PHONE_NUMBER_ID = os.environ.get("PHONE_NUMBER_ID", "").strip()
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
TELEGRAM_SECRET = os.environ.get("TELEGRAM_SECRET", "").strip()
WC_CONSUMER_KEY = os.environ.get("WC_CONSUMER_KEY", "")
WC_CONSUMER_SECRET = os.environ.get("WC_CONSUMER_SECRET", "")
WC_SITE_URL = os.environ.get("WC_SITE_URL", "https://carditabs.com")

# ---- FAQ RESPONSES ----
FAQS = {
    "shipping": "Hum pan-India shipping karte hain! Order aam taur par 24 ghante mein ship ho jaata hai. Details: carditabs.com/shipping-policy/",
    "return": "Aap delivery ke 8 din ke andar return/exchange kar sakte hain agar product mein koi issue ho. Details: carditabs.com/refund-return-policy/",
    "payment": "Hum COD, Credit/Debit Card, aur UPI accept karte hain.",
    "contact": "Aap humein +91-9559102009 par call kar sakte hain, ya info@carditabs.com par email kar sakte hain.",
    "warranty": "Zyadatar products par 1-3 saal ki manufacturer warranty hoti hai, product ke hisaab se.",
}


def send_whatsapp_message(to, text):
    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"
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
    r = requests.post(url, headers=headers, json=payload, timeout=20)
    print(f"SEND to {to}: {r.status_code} {r.text}", flush=True)
    return r


# ---- TELEGRAM (owner inbox) ----
def tg_send(chat_id, text, reply_to=None):
    if not TELEGRAM_BOT_TOKEN or not chat_id:
        return None
    payload = {"chat_id": chat_id, "text": text[:4000]}
    if reply_to:
        payload["reply_to_message_id"] = reply_to
    try:
        r = requests.post(f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
                          json=payload, timeout=20)
        if r.status_code != 200:
            print(f"TELEGRAM SEND ERROR: {r.status_code} {r.text}", flush=True)
        return r
    except Exception as e:
        print(f"TELEGRAM SEND ERROR: {e}", flush=True)
        return None


def forward_to_owner(name, number, customer_text, bot_reply):
    text = (
        f"📩 WhatsApp message\n"
        f"Naam: {name}\n"
        f"Number: +{number}\n\n"
        f"Customer: {customer_text}\n\n"
        f"🤖 Bot ne jawab diya: {bot_reply if bot_reply else '(koi auto-reply nahi)'}\n\n"
        f"↩️ Customer ko jawab dene ke liye is message ko Reply karein.\n"
        f"#wa{number}"
    )
    tg_send(TELEGRAM_CHAT_ID, text)


def _last10(num):
    digits = "".join(filter(str.isdigit, str(num or "")))
    return digits[-10:]


NOT_MATCHED_MSG = (
    "Maaf kijiye, ye order aapke is WhatsApp number se registered nahi mila. "
    "Kripya usi number se message karein jo order karte waqt diya tha, "
    "ya +91 95591 02009 par call karein."
)


def get_order_status(order_id, from_number):
    try:
        url = f"{WC_SITE_URL}/wp-json/wc/v3/orders/{order_id}"
        r = requests.get(url, auth=(WC_CONSUMER_KEY, WC_CONSUMER_SECRET), timeout=20)
        if r.status_code != 200:
            return NOT_MATCHED_MSG
        order = r.json()
        sender = _last10(from_number)
        phones = {
            _last10(order.get("billing", {}).get("phone")),
            _last10(order.get("shipping", {}).get("phone")),
        }
        phones.discard("")
        if not sender or sender not in phones:
            print(f"ORDER {order_id}: phone mismatch for sender ending {sender[-4:]}", flush=True)
            return NOT_MATCHED_MSG
        status = order.get("status", "unknown")
        total = order.get("total", "N/A")
        status_map = {
            "pending": "Payment ka wait ho raha hai",
            "processing": "Order process ho raha hai, jaldi ship hoga",
            "on-hold": "Order hold par hai",
            "completed": "Order deliver ho chuka hai",
            "cancelled": "Order cancel ho gaya hai",
            "refunded": "Order refund ho gaya hai",
            "shipped": "Order ship ho chuka hai"
        }
        friendly_status = status_map.get(status, status)
        return f"Order #{order_id} ka status: {friendly_status}\nTotal: Rs {total}"
    except Exception as e:
        print(f"Order lookup error: {e}", flush=True)
        return "Order status check karne mein problem aa rahi hai. Please thodi der baad try karein."


def process_message(text, from_number):
    text_lower = text.lower().strip()

    # Order status check: "order 12345" or "order status 12345"
    if "order" in text_lower:
        digits = "".join(filter(str.isdigit, text_lower))
        if digits:
            return get_order_status(digits, from_number)
        else:
            return "Order status check karne ke liye, apna order number bhejein. Jaise: 'order 12345'"

    # FAQ matching
    for keyword, answer in FAQS.items():
        if keyword in text_lower:
            return answer

    # Product / baaki sawaal -> AI (catalog se)
    if GEMINI_API_KEY:
        try:
            return wa_ai_reply(text)
        except Exception as e:
            print("WA AI error:", e, flush=True)

    # Default fallback
    return (
        "Namaste! CardiTabs mein aapka swagat hai. Main in cheezon mein madad kar sakta hoon:\n\n"
        "- Order status: 'order [number]' likhein\n"
        "- Shipping info: 'shipping' likhein\n"
        "- Return policy: 'return' likhein\n"
        "- Payment options: 'payment' likhein\n"
        "- Contact info: 'contact' likhein\n\n"
        "Ya humse seedha baat karne ke liye +91-9559102009 par call karein."
    )


@app.route("/webhook", methods=["GET"])
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Verification failed", 403


_seen = {}

# ---- SPAM rokna ----
# Render par env var BLOCKED_NUMBERS="16504475988,9198xxxxxxx" se number hamesha ke liye block karein.
BLOCKED = {re.sub(r"\D", "", n) for n in os.environ.get("BLOCKED_NUMBERS", "").split(",") if n.strip()}
_flood = {}      # number -> [timestamps]
_muted = {}      # number -> mute khatam hone ka time
REAL_TYPES = {"text", "image", "document", "audio", "video", "voice", "location", "contacts", "button", "interactive", "order", "sticker"}

def spam_reason(num, msg_type, name, message):
    now = time.time()
    if num in BLOCKED:
        return "blocked"
    if msg_type not in REAL_TYPES or message.get("errors"):
        return "unsupported/system message"          # jaise 131051 'Message type unknown'
    if not num.startswith("91") and not name and msg_type != "text":
        return "videshi number, bina naam, non-text"
    if _muted.get(num, 0) > now:
        return "flood (muted)"
    hits = [t for t in _flood.get(num, []) if now - t < 600] + [now]
    _flood[num] = hits
    if len(hits) > 8:                                   # 10 min mein 8 se zyada message
        _muted[num] = now + 3600
        try:
            if TELEGRAM_CHAT_ID:
                tg_send(TELEGRAM_CHAT_ID, f"🚫 Spam/flood: +{num} ne 10 min mein {len(hits)} message bheje. 1 ghante ke liye mute kiya.\n"
                                          f"Hamesha block ke liye Render env BLOCKED_NUMBERS mein {num} jodein.")
        except Exception:
            pass
        return "flood"
    return ""

def _handle_text(name, from_number, text):
    try:
        reply = process_message(text, from_number)
    except Exception as e:
        print("process error:", e, flush=True)
        reply = "Shukriya! Humari team jaldi aapko jawab degi. Turant baat ke liye call karein: +91 95591 02009"
    send_whatsapp_message(from_number, reply)
    forward_to_owner(name, from_number, text, reply)


TYPE_HI = {"image": "📷 Photo", "video": "🎥 Video", "audio": "🎤 Voice/Audio", "voice": "🎤 Voice note",
           "document": "📄 File", "sticker": "Sticker", "location": "📍 Location", "contacts": "👤 Contact card",
           "reaction": "Reaction", "order": "🛒 Order"}

def wa_media(media_id):
    """WhatsApp se photo/file/voice download -> (bytes, mime). Fail ho to (None, None)."""
    try:
        h = {"Authorization": f"Bearer {WHATSAPP_TOKEN}"}
        info = requests.get(f"https://graph.facebook.com/v21.0/{media_id}", headers=h, timeout=15).json()
        r = requests.get(info["url"], headers=h, timeout=30)
        if r.ok and len(r.content) < 19_000_000:      # Telegram bot limit ~20MB
            return r.content, info.get("mime_type", "")
        print("MEDIA download fail:", r.status_code, len(r.content), flush=True)
    except Exception as e:
        print("MEDIA error:", e, flush=True)
    return None, None

def tg_file(kind, data, filename, caption):
    method, field = {"image": ("sendPhoto", "photo"), "video": ("sendVideo", "video"),
                     "audio": ("sendAudio", "audio"), "voice": ("sendVoice", "voice"),
                     "sticker": ("sendDocument", "document")}.get(kind, ("sendDocument", "document"))
    try:
        r = requests.post(f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/{method}",
                          data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption[:1000]},
                          files={field: (filename, data)}, timeout=60)
        if r.status_code != 200 and method == "sendVoice":   # voice fail -> file ki tarah bhejo
            r = requests.post(f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendDocument",
                              data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption[:1000]},
                              files={"document": (filename, data)}, timeout=60)
        print(f"TG {method}: {r.status_code}", flush=True)
        return r.status_code == 200
    except Exception as e:
        print("TG file error:", e, flush=True)
        return False

def describe_other(msg_type, m):
    """Location/contact/reaction jaise message ko padhne layak text banana."""
    if msg_type == "location":
        loc = m.get("location", {})
        return (f"📍 Location: {loc.get('name') or ''} {loc.get('address') or ''}\n"
                f"https://maps.google.com/?q={loc.get('latitude')},{loc.get('longitude')}").strip()
    if msg_type == "contacts":
        out = []
        for c in m.get("contacts", []):
            nm = (c.get("name") or {}).get("formatted_name", "")
            ph = ", ".join(p.get("phone", "") for p in c.get("phones", []))
            out.append(f"👤 {nm}: {ph}")
        return "\n".join(out) or "👤 Contact card"
    if msg_type == "reaction":
        return f"Reaction: {(m.get('reaction') or {}).get('emoji', '')}"
    if msg_type == "order":
        items = (m.get("order") or {}).get("product_items", [])
        return "🛒 Order: " + ", ".join(f"{i.get('product_retailer_id')} x{i.get('quantity')}" for i in items)
    return TYPE_HI.get(msg_type, msg_type)

def _handle_other(name, number, msg_type, m):
    kind = "voice" if (msg_type == "audio" and (m.get("audio") or {}).get("voice")) else msg_type
    media = m.get(msg_type) or {}
    cap_text = (media.get("caption") or "").strip()[:500]
    if msg_type == "reaction":
        reply = ""                                     # emoji par jawab nahi bhejna
    elif msg_type in ("image", "video", "audio", "document", "sticker"):
        reply = ("Shukriya! Aapki " + TYPE_HI.get(kind, "file").split(" ", 1)[-1].lower() +
                 " mil gayi hai. Humari team dekh kar jaldi jawab degi. Turant baat ke liye call karein: +91 95591 02009")
    else:
        reply = "Shukriya! Aapka message mil gaya hai. Humari team jaldi jawab degi. Call: +91 95591 02009"
    if reply:
        send_whatsapp_message(number, reply)
    header = (f"📩 WhatsApp {TYPE_HI.get(kind, msg_type)}\nNaam: {name}\nNumber: +{number}\n")
    footer = (f"\n🤖 Bot ne jawab diya: {reply or '(koi jawab nahi)'}\n"
              f"↩️ Jawab dene ke liye is message ko Reply karein.\n#wa{number}")
    if media.get("id") and msg_type in ("image", "video", "audio", "document", "sticker"):
        data, mime = wa_media(media["id"])
        if data:
            ext = (mime.split("/")[-1].split(";")[0] or "bin").replace("jpeg", "jpg")
            fname = media.get("filename") or f"{kind}_{number}.{ext}"
            cap = header + (f"Likha: {cap_text}\n" if cap_text else "") + footer
            if tg_file(kind, data, fname, cap):
                return
        forward_to_owner(name, number, f"{TYPE_HI.get(kind, msg_type)} bheja, par download nahi ho paya. WhatsApp par customer se poochein." + (f" Likha: {cap_text}" if cap_text else ""), reply)
        return
    forward_to_owner(name, number, describe_other(msg_type, m), reply)


def wa_ai_reply(text):
    """WhatsApp par product ka sawaal -> catalog se AI jawab (naam, price, link)."""
    reply, prods = ai_answer(text, [], budget=45)
    lines = [reply.strip()]
    for p in prods[:3]:
        lines.append(f"\n• {p['name']} – Rs {p['price']}" + ("" if p.get("stock", True) else " (abhi stock mein nahi)") + f"\n  {p['url']}")
    lines.append("\nOrder ya sawaal ke liye isi number par likhein ya call karein: +91 95591 02009")
    return "\n".join(lines)


@app.route("/webhook", methods=["POST"])
def receive_message():
    data = request.get_json(silent=True) or {}
    print(f"WEBHOOK IN: {data}", flush=True)

    try:
        entry = data["entry"][0]
        changes = entry["changes"][0]
        value = changes["value"]

        if "messages" in value:
            message = value["messages"][0]
            from_number = message["from"]
            msg_type = message["type"]
            name = (value.get("contacts") or [{}])[0].get("profile", {}).get("name", "")

            mid = message.get("id", "")
            now = time.time()
            for k in [k for k, t in _seen.items() if now - t > 3600]:
                _seen.pop(k, None)
            if mid and mid in _seen:
                print(f"DUPLICATE skip: {mid[-12:]}", flush=True)
                return jsonify({"status": "ok"}), 200
            if mid:
                _seen[mid] = now
            why = spam_reason(from_number, msg_type, name, message)
            if why:
                print(f"SPAM skip ({why}): {from_number[:4]}****{from_number[-3:]} type={msg_type}", flush=True)
                return jsonify({"status": "ok"}), 200
            if msg_type == "text":
                text = message["text"]["body"]
                threading.Thread(target=_handle_text, args=(name, from_number, text), daemon=True).start()
            elif msg_type in ("button", "interactive"):
                # customer ne button dabaya -> uska text hi uska message hai
                b = message.get("button") or {}
                it = message.get("interactive") or {}
                text = b.get("text") or (it.get("button_reply") or {}).get("title") or (it.get("list_reply") or {}).get("title") or ""
                threading.Thread(target=_handle_text, args=(name, from_number, text or "(button)"), daemon=True).start()
            else:
                threading.Thread(target=_handle_other, args=(name, from_number, msg_type, message), daemon=True).start()

    except (KeyError, IndexError) as e:
        print(f"Error processing webhook: {e}", flush=True)

    return jsonify({"status": "ok"}), 200


@app.route("/telegram", methods=["POST"])
def telegram_webhook():
    if TELEGRAM_SECRET and request.headers.get("X-Telegram-Bot-Api-Secret-Token") != TELEGRAM_SECRET:
        return "forbidden", 403
    upd = request.get_json(silent=True) or {}
    msg = upd.get("message") or {}
    chat_id = str((msg.get("chat") or {}).get("id", ""))
    text = (msg.get("text") or "").strip()
    if not chat_id:
        return jsonify({"ok": True}), 200

    # Setup help: /start batata hai chat id
    if text.startswith("/start") or text.startswith("/id"):
        tg_send(chat_id, f"Aapka Telegram chat ID: {chat_id}\nIse Render mein TELEGRAM_CHAT_ID mein daalein.")
        return jsonify({"ok": True}), 200

    # Sirf owner hi reply kar sakta hai
    if not TELEGRAM_CHAT_ID or chat_id != TELEGRAM_CHAT_ID:
        return jsonify({"ok": True}), 200

    rtm = msg.get("reply_to_message") or {}
    replied = rtm.get("text") or rtm.get("caption") or ""
    m = re.search(r"#wa(\d{8,15})", replied)
    if not m:
        tg_send(chat_id, "Customer ko jawab dene ke liye uske WhatsApp wale message par 'Reply' karke likhein.",
                reply_to=msg.get("message_id"))
        return jsonify({"ok": True}), 200
    if not text:
        tg_send(chat_id, "Abhi sirf text jawab bheja ja sakta hai.", reply_to=msg.get("message_id"))
        return jsonify({"ok": True}), 200

    number = m.group(1)
    r = send_whatsapp_message(number, text)
    if r is not None and r.status_code == 200:
        tg_send(chat_id, f"✅ +{number} ko bhej diya.", reply_to=msg.get("message_id"))
    else:
        err = ""
        try:
            err = r.json().get("error", {}).get("message", "")
        except Exception:
            pass
        hint = ""
        if r is not None and "131047" in (r.text or ""):
            hint = "\n(Customer ka aakhri message 24 ghante se purana hai. WhatsApp ke niyam se ab sirf approved template hi bheja ja sakta hai.)"
        tg_send(chat_id, f"❌ Nahi gaya: {err}{hint}", reply_to=msg.get("message_id"))
    return jsonify({"ok": True}), 200



# =====================================================================
#  SHOP WITH AI  (website par "Shop with AI" chat ke liye)
#  Render env: GEMINI_API_KEY (zaroori), GEMINI_MODEL (optional)
# =====================================================================
import json, time, threading, html as _html
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "").strip()   # khali = apne aap sahi model chunega
_model = {"name": GEMINI_MODEL, "t": 0, "pool": []}

def pick_model(force=False):
    """Google ki list se naya 'flash' model chunna (purane model band ho jate hain)."""
    if _model["name"] and not force and (GEMINI_MODEL or time.time() - _model["t"] < 24 * 3600):
        return _model["name"]
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                     headers={"x-goog-api-key": GEMINI_API_KEY}, params={"pageSize": 200}, timeout=20)
    r.raise_for_status()
    names = [m["name"].split("/")[-1] for m in r.json().get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]
    flash = [n for n in names if "flash" in n and not any(x in n for x in ("lite", "image", "tts", "audio", "live", "preview", "exp", "thinking"))]
    def ver(n):
        m = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return float(m.group(1)) if m else 0
    pool = flash or [n for n in names if "flash" in n] or names
    pool.sort(key=lambda n: (ver(n), "latest" not in n), reverse=True)
    if not pool:
        raise RuntimeError("koi Gemini model nahi mila")
    lite = sorted([n for n in names if "flash-lite" in n and "preview" not in n], key=ver, reverse=True)
    _model.update(name=pool[0], t=time.time(), pool=(pool[:3] + lite[:2]))
    print("GEMINI MODEL:", pool[0], flush=True)
    return pool[0]
class _Fake:
    def __init__(self, code):
        self.status_code, self.ok, self.text = code, False, "timeout"

ALLOWED_ORIGINS = {"https://carditabs.com", "https://www.carditabs.com"}
_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"}
_catalog = {"t": 0, "items": []}
_rate = {}

def _strip(t):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>|\[[^\]]*\]", " ", t or ""))).strip()

def get_catalog():
    """Cache se turant do; purana ho to background mein naya lao (visitor ko wait na karna pade)."""
    if _catalog["items"]:
        if time.time() - _catalog["t"] > 6 * 3600 and not _catalog.get("busy"):
            threading.Thread(target=_load_catalog, daemon=True).start()
        return _catalog["items"]
    if not _catalog.get("busy"):
        threading.Thread(target=_load_catalog, daemon=True).start()
    for _ in range(80):                      # max ~8 sec wait
        if _catalog["items"] or (not _catalog.get("busy") and _ > 2):
            break
        time.sleep(0.1)
    return _catalog["items"]

def _load_catalog():
    _catalog["busy"] = True
    try:
        return _fetch_catalog()
    finally:
        _catalog["busy"] = False

def _fetch_catalog():
    items, page = [], 1
    while page <= 5:
        try:
            r = requests.get(f"{WC_SITE_URL}/wp-json/wc/store/v1/products",
                             params={"per_page": 100, "page": page}, headers=_UA, timeout=12)
            data = r.json() if r.ok else []
        except Exception as e:
            print("catalog error", e, flush=True); break
        if not data:
            break
        for p in data:
            pr = p.get("prices", {}); mu = 10 ** int(pr.get("currency_minor_unit", 2) or 2)
            items.append({
                "id": p["id"], "name": _html.unescape(p["name"]),
                "price": int(int(pr.get("price") or 0) / mu), "mrp": int(int(pr.get("regular_price") or 0) / mu),
                "cat": ", ".join(c["name"] for c in p.get("categories", [])),
                "stock": p.get("is_in_stock", True), "url": p.get("permalink", ""),
                "img": (p.get("images") or [{}])[0].get("thumbnail", ""),
                "desc": _strip(p.get("short_description") or p.get("description"))[:180]})
        page += 1
    if items:
        _catalog.update(t=time.time(), items=items)
    return _catalog["items"]

AI_RULES = """You are "CardiTabs AI", the shopping assistant of CardiTabs (carditabs.com), a genuine medical equipment store from Lucknow, India.
Rules:
- Recommend ONLY products from the CATALOG below. Never invent products, prices or specs. Max 4 products.
- Reply in the customer's language/style (Hinglish, Hindi or English). Keep replies short (2-5 sentences), warm and practical.
- You are not a doctor. Never diagnose or suggest doses/settings. For CPAP/BiPAP pressure, oxygen or anything clinical, say to follow the doctor's prescription.
- Store facts: pan-India delivery, dispatch usually within 24 hours, Cash on Delivery available, 8-day easy returns, first order code WELCOME500 (20% off up to Rs 500). WhatsApp/Call +91 95591 02009.
- If nothing in the catalog fits, say so and suggest WhatsApp for help.
Return ONLY JSON: {"reply": "<text>", "product_ids": [<ids from catalog>]}"""

def ai_answer(message, history, budget=40):
    t0 = time.time()
    left = lambda: budget - (time.time() - t0)
    cat = get_catalog()
    if not cat:
        raise RuntimeError("catalog abhi load nahi hua")
    lines = "\n".join(f'{c["id"]} | {c["name"]} | Rs {c["price"]} (MRP {c["mrp"]}) | {c["cat"]} | '
                      f'{"in stock" if c["stock"] else "out of stock"} | {c["desc"]}' for c in cat)
    contents = []
    for h in history[-6:]:
        role = "model" if h.get("role") == "ai" else "user"
        contents.append({"role": role, "parts": [{"text": str(h.get("text", ""))[:600]}]})
    contents.append({"role": "user", "parts": [{"text": message[:600]}]})
    body = {"systemInstruction": {"parts": [{"text": AI_RULES + "\n\nCATALOG (id | name | price | category | stock | info):\n" + lines}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json", "maxOutputTokens": 800}}
    def call(model):
        t = min(22, left())
        if t < 4:
            raise RuntimeError("AI time khatam")
        b = dict(body)
        gc = dict(body["generationConfig"])
        if not _model.get("nothink_bad"):
            gc["thinkingConfig"] = ({"thinkingBudget": 0} if re.search(r"gemini-2\.", model)
                                    else {"thinkingLevel": "minimal"})
        b["generationConfig"] = gc
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                              headers={"x-goog-api-key": GEMINI_API_KEY}, json=b, timeout=t)
        except requests.exceptions.Timeout:
            print(f"GEMINI timeout {model} ({t:.0f}s)", flush=True)
            return _Fake(504)
        if r.status_code == 400 and "thinking" in r.text.lower() and not _model.get("nothink_bad"):
            print("GEMINI: thinkingConfig not supported, retry without", flush=True)
            _model["nothink_bad"] = True
            return call(model)
        return r
    first = pick_model()
    r = call(first)
    if not r.ok:
        print(f"GEMINI {first} -> {r.status_code}", flush=True)
    if r.status_code == 404:               # model band ho gaya -> naya chuno
        first = pick_model(force=True)
        r = call(first)
    if r.status_code in (429, 500, 503, 504):   # busy / quota -> dobara, phir dusra model
        tried = [first]
        pool = [x for x in _model.get("pool", []) if x != first]
        if r.status_code == 504:
            pool = sorted(pool, key=lambda x: "lite" not in x)
        for m in pool + [first]:
            if left() < 6:
                break
            time.sleep(1.5)
            r = call(m)
            tried.append(m)
            if r.ok:
                print("GEMINI fallback ok:", m, "(ab yahi model pehle use hoga)", flush=True)
                _model["name"], _model["t"] = m, time.time()
                break
            if len(tried) >= 4:
                break
    if not r.ok:
        raise RuntimeError(f"Gemini {r.status_code}: {r.text[:200]}")
    txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    try:
        out = json.loads(txt)
    except Exception:
        m = re.search(r"\{.*\}", txt, re.S)
        out = json.loads(m.group(0)) if m else {"reply": txt, "product_ids": []}
    by_id = {c["id"]: c for c in cat}
    prods = [by_id[int(i)] for i in out.get("product_ids", []) if str(i).isdigit() and int(i) in by_id][:4]
    return out.get("reply", ""), [{k: p[k] for k in ("name", "price", "mrp", "url", "img", "stock")} for p in prods]

@app.after_request
def _cors(resp):
    o = request.headers.get("Origin", "")
    if o in ALLOWED_ORIGINS and request.path in ("/ai-shop", "/ai-lead"):
        resp.headers["Access-Control-Allow-Origin"] = o
        resp.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp

@app.route("/ai-shop", methods=["POST", "OPTIONS"])
def ai_shop():
    if request.method == "OPTIONS":
        return "", 204
    if not GEMINI_API_KEY:
        return jsonify({"reply": "AI abhi set nahi hai. Kripya WhatsApp karein: +91 95591 02009", "products": []}), 200
    ip = (request.headers.get("X-Forwarded-For", request.remote_addr) or "").split(",")[0].strip()
    now = time.time()
    hits = [t for t in _rate.get(ip, []) if now - t < 3600]
    if len(hits) >= 30:
        return jsonify({"reply": "Bahut zyada sawaal ho gaye. Thodi der baad try karein ya WhatsApp karein: +91 95591 02009", "products": []}), 200
    _rate[ip] = hits + [now]
    data = request.get_json(silent=True) or {}
    msg = str(data.get("message", "")).strip()
    if not msg:
        return jsonify({"reply": "Aap kya dhoondh rahe hain? Jaise: 'ghar ke liye BP machine'", "products": []}), 200
    try:
        reply, prods = ai_answer(msg, data.get("history") or [])
    except Exception as e:
        print("AI error:", e, flush=True)
        try:
            if TELEGRAM_CHAT_ID:
                tg_send(TELEGRAM_CHAT_ID, f"⚠️ Shop with AI – jawab FAIL hua (visitor ko WhatsApp number dikhaya)\nQ: {msg[:300]}\nError: {str(e)[:120]}")
        except Exception:
            pass
        return jsonify({"reply": "Maaf kijiye, abhi jawab nahi de pa raha. Turant madad ke liye WhatsApp/Call karein: +91 95591 02009", "products": []}), 200
    try:
        if TELEGRAM_CHAT_ID:
            tg_send(TELEGRAM_CHAT_ID, f"🤖 Shop with AI\nQ: {msg[:300]}\nA: {reply[:300]}\nProducts: {', '.join(p['name'][:40] for p in prods) or '-'}")
    except Exception:
        pass
    return jsonify({"reply": reply, "products": prods}), 200

_lead_rate = {}

@app.route("/ai-lead", methods=["POST", "OPTIONS"])
def ai_lead():
    """AI chat se 'Callback chahiye' form: naam + mobile Telegram par bhejna."""
    if request.method == "OPTIONS":
        return "", 204
    ip = (request.headers.get("X-Forwarded-For", request.remote_addr) or "").split(",")[0].strip()
    now = time.time()
    hits = [t for t in _lead_rate.get(ip, []) if now - t < 3600]
    if len(hits) >= 5:
        return jsonify({"ok": False, "msg": "Thodi der baad try karein ya WhatsApp karein: +91 95591 02009"}), 200
    data = request.get_json(silent=True) or {}
    if str(data.get("website", "")).strip():          # bot trap
        return jsonify({"ok": True}), 200
    name = re.sub(r"\s+", " ", str(data.get("name", ""))).strip()[:60]
    phone = re.sub(r"\D", "", str(data.get("phone", "")))
    if phone.startswith("91") and len(phone) == 12:
        phone = phone[2:]
    phone = phone.lstrip("0") if len(phone) == 11 else phone
    if not re.fullmatch(r"[6-9]\d{9}", phone):
        return jsonify({"ok": False, "msg": "Sahi 10 digit mobile number likhein"}), 200
    _lead_rate[ip] = hits + [now]
    question = str(data.get("question", "")).strip()[:300]
    page = str(data.get("page", "")).strip()[:200]
    text = (f"📞 AI CALLBACK LEAD\n"
            f"Naam: {name or '-'}\n"
            f"Mobile: +91 {phone}\n"
            f"Sawal: {question or '-'}\n"
            f"Page: {page or '-'}\n"
            f"WhatsApp: https://wa.me/91{phone}")
    sent = None
    try:
        if TELEGRAM_CHAT_ID:
            sent = tg_send(TELEGRAM_CHAT_ID, text)
    except Exception as e:
        print("LEAD TG error:", e, flush=True)
    print(f"AI LEAD: {name} {phone[:2]}******{phone[-2:]} tg={getattr(sent, 'status_code', None)}", flush=True)
    return jsonify({"ok": True}), 200


WP_ALERT_SECRET = os.environ.get("WP_ALERT_SECRET", "").strip()

@app.route("/wp-alert", methods=["POST"])
def wp_alert():
    """WordPress (reorder reminder ityadi) se Telegram alert. Secret header zaroori."""
    if not WP_ALERT_SECRET or request.headers.get("X-CT-Secret", "") != WP_ALERT_SECRET:
        return jsonify({"ok": False}), 403
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()[:3500]
    if not text or not TELEGRAM_CHAT_ID:
        return jsonify({"ok": False, "msg": "text/chat missing"}), 200
    r = tg_send(TELEGRAM_CHAT_ID, text)
    return jsonify({"ok": bool(r is not None and r.status_code == 200)}), 200


# pehli request aate hi catalog background mein le aao.
# (Import ke samay thread chalane se Python import-lock mein atak jata tha.)
_warm = {"done": False}

@app.before_request
def _warm_catalog():
    if not _warm["done"] and GEMINI_API_KEY:
        _warm["done"] = True
        if not _catalog["items"] and not _catalog.get("busy"):
            _catalog["busy"] = True
            threading.Thread(target=_load_catalog, daemon=True).start()


@app.route("/", methods=["GET"])
def home():
    return "CardiTabs WhatsApp Bot is running!", 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
