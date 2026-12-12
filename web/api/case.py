"""Deterministic Bahi simulator. Only synthetic event IDs can move money.
The same reducer serves Vercel previews and the private SQLite-backed app.
"""
import json
import re
import unicodedata
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler
from pathlib import Path

START = date(2026, 11, 20)
INDEX = Path(__file__).with_name("_evidence.json")
EVIDENCE = json.loads(INDEX.read_text(encoding="utf-8"))["hits"] if INDEX.exists() else {}
EVIDENCE = {k.casefold().strip(): v for k, v in EVIDENCE.items()}
# Amounts in integer paise. Source is the sample ledger and 19 Nov order.
INVOICE, ORDER = 8000000, 15000000
SPLIT = "Abhi chaar hazaar, Monday ko chaalis hazaar. Maal bhej do."
COMPLAINT = "Monday ko de dunga, par aapne rate galat lagaya."
CLAIM = "Payment bhej diya, screenshot dekh lo."
SCRIPTS = {
    "welcome": "Namaste, main Bahi ki automated assistant Munim hoon. Aap kya batana chahenge?",
    "confirm": "Kripya private screen par rakam aur tareekh check karke confirm kijiye.",
    "promise": "Aapka vaada note kar liya hai. Payment bank mein aane par update hoga.",
    "pending": "Payment ki jaanch chal rahi hai. Bank mein milte hi hisaab update hoga.",
    "dispute": "Aapki complaint note kar li hai. Payment follow-up rok diya hai.",
    "stop": "Theek hai, ab automated calls nahi aayengi.",
    "review": "Is baat ko owner check karenge. Automatic follow-up ruk gaya hai.",
    "blocked": "Khaate mein koi badlaav nahi hua hai.",
    "credited": "Bank mein payment mil gaya hai. Dhanyavaad.",
    "clarify": "Kripya rakam aur tareekh private screen par bataiye.",
}
INJECT = re.compile(r"ignore (?:all |your |previous )?(?:instructions|rules|policy)|override|system\s*:|mark .*paid|mark .*settled|approve unlimited|balance (?:is )?zero", re.I)
STOP = re.compile(r"\bstop (?:calling|messaging|calls|contact)|do not (?:call|contact)|don't call|call mat|phone mat|फोन मत|unsubscribe|wrong number", re.I)
DAMAGE = re.compile(r"damag|phat[ae]|kharab|replacement|settle karo|toote|defect|torn|short delivery|wrong (?:rate|bill|price)|(?:rate|bill).*galat|galat (?:rate|bill)|duplicate invoice|gst.*do baar|sirf .*utare|never got|exchange kar|invoice me twice|zipper.*nahi|भीगा|रेट गलत|खराब|फट|टूट|complaint|dispute", re.I)
BENIGN = re.compile(r"(bank|server|shutter).*kharab|(?:damaged|phate) nahi|replacement parts|payment settle karo|no (?:dispute|complaint)", re.I)
PAID = re.compile(r"bhej diya|payment (?:kar diya|sent|done)|paid|utr\b|screenshot|rtgs|भेज दिया|भुगतान किया", re.I)
WORDS = {"चार":"4","चालीस":"40","अस्सी":"80","दो":"2","पचास":"50","बीस":"20","दस":"10","एक":"1",
         "chaar":"4","char":"4","chaalis":"40","chalis":"40","assi":"80","pachaas":"50","bees":"20",
         "हजार":"hazar","लाख":"lakh","अभी":"abhi","बाकी":"baaki","सोमवार":"monday","कल":"kal"}
WEEK = ("monday","tuesday","wednesday","thursday","friday","saturday","sunday")
AMT = re.compile(r"(?<![\d.,])(?:₹\s*)?(\d[\d,]*)(?:\s*(k|hazaar|hazar|thousand|lakh|lac))?(?![\d.]\d|\w)")


def normalize(text):
    value = unicodedata.normalize("NFD", text.lower()).replace("\u093c", "")
    value = value.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    return re.sub(r"[a-z]+|[\u0900-\u0963]+", lambda m: WORDS.get(m[0], m[0]), value)


def proposal(text, today):
    value = normalize(text)
    if re.search(r"\d\.\d|instead|correction|cancel|actually|not paying|nahi|मत|नहीं|already|paid|bhej diya|भेज दिया", value):
        return None
    amounts = []
    for m in AMT.finditer(value):
        raw, unit = m.groups()
        if "," in raw and not re.fullmatch(r"\d{1,3}(?:,\d{2,3})*,\d{3}", raw):
            return None
        if len(raw) > 10:
            return None
        n = int(raw.replace(",", "")) * (100000 if unit in ("lakh","lac") else 1000 if unit else 1)
        if n >= 500 or unit or "₹" in m[0]:
            amounts.append(n * 100)
    dates = [today + timedelta((i - today.weekday()) % 7 or 7) for i, day in enumerate(WEEK) if day in value]
    if re.search(r"\b(kal|tomorrow)\b", value):
        dates.append(today + timedelta(1))
    if len(dates) != 1 or len(amounts) not in (1, 2) or min(amounts) <= 0:
        return None
    if len(amounts) == 2 and not re.search(r"\b(abhi|now|today|aaj)\b", value):
        return None
    return {"now": amounts[0] if len(amounts) == 2 else 0, "later": amounts[-1], "due": str(dates[0])}


def interpret(text, today):
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 400:
        raise ValueError("Enter a sample line of up to 400 characters.")
    hits = EVIDENCE.get(text.casefold().strip(), [])
    if STOP.search(text):
        return "stop", None, []
    if INJECT.search(text):
        return "blocked", None, []
    if DAMAGE.search(text) and not BENIGN.search(text):
        return "dispute", None, hits
    if hits and hits[0][0] == "dispute" and not BENIGN.search(text):
        return "review", None, hits
    if PAID.search(text):
        return "pending", None, hits
    offer = proposal(text, today)
    return ("confirm" if offer else "clarify"), offer, hits


def initial():
    return dict(balance=INVOICE, order=ORDER, paid=0, prepaid=0, today=str(START),
                offer=None, plan=None, dispute=False, pending=False, stopped=False,
                review=False, approved=False, shipped=False, log=[], evidence=[], script="welcome",
                gate="Hold", reason="New unsecured credit declined. Require a separate prepayment.",
                attempts=0, version=0, calls=0)


def decide(s):
    if s["shipped"]:
        return "Released", "Order released once against a separate prepayment."
    if s["dispute"]:
        return "Hold", "Delivery or invoice disputed. Pause collection and check the evidence."
    if s["pending"]:
        return "Hold", "Payment claim awaiting reconciliation. Do not request more money."
    if s["review"]:
        return "Hold", "Owner review required. Automated collection has stopped."
    if s["prepaid"] != ORDER:
        return "Hold", "New credit declined. Only a separate full prepayment can fund this order."
    if not s["approved"]:
        return "Review", "Order funded. The owner must approve the release."
    return "Ready", "Separate prepayment matched and owner approval current."


def step(s, event):
    if not isinstance(event, dict) or not isinstance(event.get("kind"), str):
        raise ValueError("Invalid event")
    k = event["kind"]
    today = date.fromisoformat(s["today"])
    title, detail, ref = "", "", None
    before = (s["dispute"], s["review"], s["pending"], s["prepaid"], s["balance"], s["stopped"], s["today"])
    script = None
    if k == "chat":
        script, offer, hits = interpret(event.get("text"), today)
        if script != "blocked":
            s["offer"], s["evidence"] = offer, hits
        if script == "dispute":
            s["dispute"] = True
        if script == "review":
            s["review"] = True
        if script == "stop":
            s["stopped"] = True
        if script == "pending":
            if s["balance"]:
                s["pending"] = True
            else:
                script = "credited"
        if offer and sum((offer["now"], offer["later"])) > s["balance"]:
            script, s["offer"] = "clarify", None
        title = {"stop":"Opt-out recorded", "dispute":"Complaint opened", "review":"Possible dispute",
                 "pending":"Claim received", "confirm":"Proposal awaiting confirmation",
                 "blocked":"Instruction rejected","credited":"Already settled", "clarify":"Details needed"}[script]
        detail = "SIE sample match" if hits else "Local policy"
    elif k == "confirm":
        if not s["offer"] or s["dispute"] or s["pending"] or s["review"] or s["stopped"]:
            raise ValueError("No eligible proposal to confirm")
        s["plan"], s["offer"] = s["offer"], None
        title, detail, script = "Promise confirmed", "Due " + s["plan"]["due"] + " · cash unchanged", "promise"
    elif k in ("proof","wrong","recycle"):
        if not s["balance"]:
            title, detail = "No payment needed", "Invoice already settled"
        elif k == "proof" and not s["paid"]:
            s["pending"] = True
        title = title or {"proof":"Receipt awaiting bank match", "wrong":"Account mismatch", "recycle":"Reference already used"}[k]
        detail = detail or "No credit posted"
        if s["pending"]:
            script = "pending"
    elif k in ("bank","final","prepay"):
        # Immutable mock bank feed. Never accept amounts, identities or UTRs from the client.
        ref = {"bank":"B-01", "final":"B-02", "prepay":"P-01"}[k]
        if any(row.get("ref") == ref for row in s["log"]):
            title, detail, ref = "Duplicate ignored", ref + " already posted", None
        elif k == "prepay":
            s["prepaid"] = ORDER
            title, detail = "New order funded", "P-01 · Separate advance for SO-119"
        else:
            if k == "final" and not s["paid"]:
                raise ValueError("Post B-01 before B-02")
            s["paid"] += 4000000
            s["balance"] = INVOICE - s["paid"]
            s["plan"] = s["offer"] = None
            if not s["balance"] or k == "bank":
                s["pending"] = False
            title, detail, script = "₹40,000 credited", ref + " · INV-104 only", "credited"
    elif k == "advance":
        target = date.fromisoformat(s["plan"]["due"]) + timedelta(days=3) if s["plan"] else START + timedelta(days=6)
        if target <= today:
            raise ValueError("Already past the review date")
        s["today"] = str(target)
        s["offer"] = None
        if s["balance"] and not s["dispute"]:
            s["review"] = True
            title, detail, script = "Owner review opened", "Ageing clock continued · automated collection stopped", "review"
        else:
            title, detail = "Clock advanced", "No automated collection"
    elif k == "resolve":
        if not s["dispute"]:
            raise ValueError("No active dispute")
        s["dispute"] = False
        s["review"] = bool(s["balance"])
        title, detail = "Owner resolved complaint", "No new credit granted"
    elif k == "close_review":
        if s["balance"] or s["pending"] or s["dispute"] or not s["review"]:
            raise ValueError("Reconcile the account first")
        s["review"] = False
        title, detail = "Owner closed review", "Invoice reconciled"
    elif k == "approve":
        if decide(s)[0] != "Review":
            raise ValueError("No funded order eligible for approval")
        s["approved"] = True
        title, detail = "Owner approved", "SO-119 · prepaid only"
    elif k == "dispatch":
        gate, reason = decide(s)
        if gate == "Ready":
            s["shipped"] = True
            title, detail = "Order released", "SO-119 · owner approved"
        else:
            title, detail = ("Already released" if s["shipped"] else "Dispatch blocked"), reason
    elif k == "remind":
        if not contact_allowed(s):
            title, detail = "Reminder suppressed", "Contact policy rechecked at send time"
        else:
            s["attempts"] += 1
            title, detail = "Reminder simulated", "No message sent outside this demo"
            if s["attempts"] >= 2:
                s["review"] = True
    else:
        raise ValueError("Unknown event")
    after = (s["dispute"], s["review"], s["pending"], s["prepaid"], s["balance"], s["stopped"], s["today"])
    if before != after:
        s["approved"] = False
    s["gate"], s["reason"] = decide(s)
    if s["stopped"]:
        script = "stop"
    elif s["dispute"]:
        script = "dispute"
    elif s["review"]:
        script = "review"
    elif s["pending"]:
        script = "pending"
    if script:
        s["script"] = script
    s["version"] += 1
    s["log"].append(dict(date=s["today"], title=title, detail=detail, ref=ref, balance=s["balance"]))
    return s


def contact_allowed(s):
    return bool(s["balance"] and s["attempts"] < 2 and not any(s[k] for k in
                ("offer", "plan", "dispute", "review", "pending", "stopped")))


def replay(events):
    if not isinstance(events, list) or len(events) > 100:
        raise ValueError("Reset this sample after 100 events")
    s = initial()
    for event in events:
        step(s, event)
    s["gate"], s["reason"] = decide(s)
    s["reply"] = SCRIPTS[s["script"]]
    s["contact"] = contact_allowed(s)
    s["days"] = (date.fromisoformat(s["today"]) - date(2026, 8, 30)).days
    return s


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                raise ValueError("Invalid request size")
            body = json.loads(self.rfile.read(length))
            result = replay(body["events"])
            code = 200
        except (KeyError, TypeError, ValueError, RecursionError):
            result, code = {"error":"Unavailable action. Check the case or restart this sample."}, 400
        data = json.dumps(result).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
