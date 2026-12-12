"""Owner voice mode: Bahi for shop owners who can't see the screen, can't read, or can't speak.

The owner talks (Whisper on SIE turns it into text), plain code picks the command, and Bahi answers in a sentence
meant to be heard, built only from Munim's decisions. No LLM here: the facts and the wording are both code.
Each answer comes in two scripts: Roman Hinglish for captions, Devanagari for the voice (Sarvam reads it best).
"""
import re
from datetime import date

ORDER = ["chase", "gentle_nudge", "hold_for_dispute", "wait", "no_action"]
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MONTHS_DEV = ["", "जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAYS_DEV = ["मंडे", "ट्यूज़डे", "वेडनेसडे", "थर्सडे", "फ़्राइडे", "सैटरडे", "संडे"]
# names as the voice should say them; anything missing is read from the Roman name
NAMES_DEV = {"Verma Traders": "वर्मा ट्रेडर्स", "Mehta Retail": "मेहता रिटेल", "Khan Wholesale": "ख़ान होलसेल",
             "Rajesh": "राजेश", "Gupta ji": "गुप्ता जी", "Sharma & Sons": "शर्मा एंड संस", "Verma": "वर्मा"}


def inr(n):
    s = str(int(n)); h, t = s[:-3], s[-3:]
    while len(h) > 2:
        t, h = h[-2:] + "," + t, h[:-2]
    return "₹" + (h + "," + t if h else t)


def _date(d, dev=False):
    d = date.fromisoformat(str(d))
    return f"{d.day} {(MONTHS_DEV if dev else MONTHS)[d.month]}"


def _ji(name):
    first = name.split()[0]
    return first if first.endswith("ji") else first + " ji"


def command(text, buyers):
    """What the owner asked for: ('call', buyer_id), ('today', None) or ('unknown', None).
    'Munim, aaj kisko phone karna hai?' -> today; 'Haan, Verma ko call karo' -> call verma."""
    t = text.lower()
    if re.search(r"\b(call|phone|fon|kol)\b", t):
        matches = [b for b, party in buyers.items() if re.search(
            rf"\b{re.escape(party['name'].split()[0].lower())}\b", t)]
        if len(matches) > 1:
            matches = [b for b in matches if buyers[b]["city"].lower() in t]
        return ("call", matches[0]) if len(matches) == 1 else ("unknown", None)
    if re.search(r"\b(kis|kisko|kisse|kaun|aaj|list)\b", t):
        return "today", None
    return "unknown", None


def today(S, buyers):
    """Today's list, spoken: who to remind (most urgent first) and who to leave alone. Returns (roman, dev, first_id)."""
    due = sorted((b for b in S if S[b]["action"] in ("chase", "gentle_nudge")),
                 key=lambda b: (ORDER.index(S[b]["action"]), -S[b]["firmness"], -S[b]["overdue_days"]))
    waits = [b for b in S if S[b]["action"] == "wait"]
    ro, dv = [f"Aaj {len(due)} logon ko yaad dilana hai."], [f"आज {len(due)} लोगों को याद दिलाना है।"]
    for i, b in enumerate(due):
        s, name = S[b], buyers[b]["name"]
        p = s["promises"][-1] if s["promises"] else None
        lead_r, lead_d = ("Sabse pehle", "सबसे पहले") if i == 0 else ("Phir", "फिर")
        r = f"{lead_r} {name}: {inr(s['balance'])}, {s['overdue_days']} din se baaki"
        d = f"{lead_d} {NAMES_DEV.get(name, name)}, {inr(s['balance'])}, {s['overdue_days']} दिन से बाकी"
        if p and p["status"] == "broken" and p["due"]:
            r += f", {_date(p['due'])} ka promise toot gaya"; d += f", {_date(p['due'], True)} का प्रॉमिस टूट गया"
        elif p and p["status"] == "vague":
            r += ", promise mein koi date nahi"; d += ", प्रॉमिस में कोई डेट नहीं"
        if s["action"] == "gentle_nudge":
            r += ", bas halka sa yaad dilana hai"; d += ", बस हल्का सा याद दिलाना है"
        ro.append(r + "."); dv.append(d + "।")
    for b in waits:
        p, name = S[b]["promises"][-1], buyers[b]["name"]
        ro.append(f"{name} ka promise {_date(p['due'])} ka hai, unhe abhi call nahi karna.")
        dv.append(f"{NAMES_DEV.get(name, name)} का प्रॉमिस {_date(p['due'], True)} का है, उन्हें अभी कॉल नहीं करना।")
    if due:
        first = _ji(buyers[due[0]]["name"])
        ro.append(f"Pehle {first} ko call karun?"); dv.append(f"पहले {NAMES_DEV.get(first.split()[0], first.split()[0])} जी को कॉल करूँ?")
    return " ".join(ro), " ".join(dv), (due[0] if due else None)


def report(name, label, heard, promises):
    """After the call, what Bahi tells the owner, from what Whisper heard and what Bahi filed. Returns (roman, dev)."""
    who, who_d = _ji(name), NAMES_DEV.get(name.split()[0], name.split()[0]) + " जी"
    nums = re.findall(r"\d[\d,]*", heard)
    if label == "promise":
        p = [p for p in promises if p["status"] == "open"][-1]
        dd = date.fromisoformat(str(p["due"]))
        return (f"{who} ne {inr(p['amount'])} {DAYS[dd.weekday()]}, {_date(dd)} tak bhejne ka promise kiya hai. Maine likh liya hai, us din ledger check karungi.",
                f"{who_d} ने {inr(p['amount'])} {DAYS_DEV[dd.weekday()]}, {_date(dd, True)} तक भेजने का प्रॉमिस किया है। मैंने लिख लिया है, उस दिन लेजर चेक करूँगी।")
    if label == "partial_payment":
        paid = inr(nums[0].replace(",", "")) if nums else "kuch paisa"
        return (f"{who} kehte hain {paid} bhej diye hain, par ledger mein abhi nahi aaye. Unse UTR maanga hai, paisa aate hi bataungi.",
                f"{who_d} कहते हैं {paid} भेज दिए हैं, पर लेजर में अभी नहीं आए। उनसे यू टी आर माँगा है, पैसा आते ही बताऊँगी।")
    if label == "dispute":
        n = re.search(r"(\d+)\s*piece", heard)
        what, what_d = (f"{n[1]} piece kharab nikle", f"{n[1]} पीस ख़राब निकले") if n else ("maal mein dikkat hai", "माल में दिक्कत है")
        return (f"{who} ne shikayat ki hai: {what}. Maine payment ke call rok diye hain. Aap ek baar unse baat kar lijiye.",
                f"{who_d} ने शिकायत की है: {what_d}। मैंने पेमेंट के कॉल रोक दिए हैं। आप एक बार उनसे बात कर लीजिए।")
    return (f"{who} ki baat samajh nahi aayi. Aap ek baar sun lijiye.", f"{who_d} की बात समझ नहीं आई। आप एक बार सुन लीजिए।")


if __name__ == "__main__":  # self-check on the demo data
    import json
    D = json.load(open("web/data.json", encoding="utf-8"))
    assert command("Munim, aaj kisko phone karna hai?", D["buyers"]) == ("today", None)
    assert command("Haan, Verma ko call karo.", D["buyers"]) == ("call", "verma")
    assert command("Namaste", D["buyers"])[0] == "unknown"
    r, d, first = today(D["snapshots"][D["today"]], D["buyers"])
    assert first == "verma" and r.index("Verma") < r.index("Mehta") < r.index("Khan") < r.index("Rajesh") and "Gupta ji" in r, r
    assert "₹80,000" in r and "82 din" in r and "15 November ka promise toot gaya" in r, r
    ps = [{"status": "open", "amount": 80000, "due": "2026-11-23"}]
    assert "₹80,000 Monday, 23 November" in report("Verma Traders", "promise", "", ps)[0]
    assert "₹30,000" in report("Verma Traders", "partial_payment", "aaj 30,000 bhej diya, baaki 50,000", ps)[0]
    assert "20 piece" in report("Verma Traders", "dispute", "20 piece kharab nikle", ps)[0]
    print(r); print(d); print("ok")
