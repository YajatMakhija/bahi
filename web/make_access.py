"""Record the "Bahi for everyone" demo: an owner who can't see talks to Bahi, and an owner who can't speak taps replies
that Munim says for them. The owner's voice goes through the real path (Whisper on SIE -> bahi.owner.command), and every
Bahi answer is built by bahi.owner from Munim's real decisions in data.json and call.json.
SARVAM_API_KEY in .env, then:  PYTHONPATH=. uv run --with sarvamai python web/make_access.py
-> web/access/*.mp3 and web/access.json. Existing clips are kept; delete web/access/ to record again."""
import base64
import json
import os
from pathlib import Path

from sarvamai import SarvamAI

from bahi import owner, sie

WEB = Path(__file__).parent
OUT = WEB / "access"
VOICE = {"owner": "manan_hi_conversational", "bahi": "simran_enhi_customer", "munim": "simran_enhi_customer"}  # Bahi and Munim are one voice
# what the owner who can't speak can tap during the call, besides Munim's own closing line (Munim only states facts)
TAPS = {
    "promise": ("Theek hai Verma ji, Monday ka likh liya. Bas is baar pakka kijiyega. Thank you!",
                "ठीक है वर्मा जी, मंडे का लिख लिया। बस इस बार पक्का कीजिएगा। थैंक यू!"),
    "partial_payment": ("Theek hai ji. Baaki ₹50,000, 30 November tak zaroor bhej dijiye. Thank you!",
                        "ठीक है जी। बाकी पचास हज़ार, तीस नवंबर तक ज़रूर भेज दीजिए। थैंक यू!"),
    "dispute": ("Achha ji. Kharab piece ki photo WhatsApp pe bhej dijiye, Ratan ji khud dekhenge.",
                "अच्छा जी। ख़राब पीस की फ़ोटो व्हाट्सऐप पे भेज दीजिए, रतन जी ख़ुद देखेंगे।"),
}


def line(client, who, roman, dev, stem):
    have = sorted(OUT.glob(stem + ".*"))
    if not have:
        r = client.text_to_speech.convert(text=dev, language_code="hi-IN", model="bulbul:v4-flash", output_audio_codec="mp3",
                                          enable_preprocessing=True, speaker=VOICE[who])
        (OUT / f"{stem}.mp3").write_bytes(b"".join(base64.b64decode(a) for a in r.audios))
        have = [OUT / f"{stem}.mp3"]
    return {"who": who, "roman": roman, "dev": dev, "audio": f"access/{have[0].name}"}


def hear(l, buyers):
    """The owner's spoken line through the app's voice path: Whisper on SIE, then the command parser."""
    l["whisper"] = heard = sie.transcribe((WEB / l["audio"]).read_bytes(), Path(l["audio"]).name)
    l["command"] = owner.command(heard, buyers)
    print(l["audio"], "->", heard, "->", l["command"])
    return l


def main():
    client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
    D = json.loads((WEB / "data.json").read_text(encoding="utf-8"))
    CALL = json.loads((WEB / "call.json").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    B = D["buyers"]

    q1 = hear(line(client, "owner", "Munim, aaj kisko phone karna hai?", "मुनीम, आज किसको फ़ोन करना है?", "ask0"), B)
    assert q1["command"][0] == "today", q1
    ro, dv, first = owner.today(D["snapshots"][D["today"]], B)
    a1 = line(client, "bahi", ro, dv, "today")
    q2 = hear(line(client, "owner", "Haan, Verma ko call karo.", "हाँ, वर्मा को कॉल करो।", "ask1"), B)
    assert q2["command"] == ("call", first), q2
    who = owner._ji(B[first]["name"])
    a2 = line(client, "bahi", f"Theek hai, {who} ko call kar rahi hoon.", f"ठीक है, {owner.NAMES_DEV['Verma']} जी को कॉल कर रही हूँ।", "calling")

    report, taps = {}, {}
    for k, ls in CALL["outcomes"].items():
        reply = next(l for l in ls if l.get("reply"))
        r, d = owner.report(B[first]["name"], reply["bahi"]["label"], reply["whisper"], reply["bahi"]["promises"])
        report[k] = line(client, "bahi", r, d, f"report_{k}")
        taps[k] = [line(client, "munim", *TAPS[k], f"tap_{k}")]

    # round trip: does the voice say the numbers right? Whisper hears Bahi's own answer
    print("today, as heard:", sie.transcribe((WEB / a1["audio"]).read_bytes(), "today.mp3"))
    (WEB / "access.json").write_text(json.dumps({"ask": [q1, a1, q2, a2], "report": report, "taps": taps}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote web/access.json")


if __name__ == "__main__":
    main()
