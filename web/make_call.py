"""Record the demo call with Sarvam AI's Bulbul voices, then run each of Verma's recorded answers through the app's real
voice path (Whisper on SIE -> Roman Hinglish -> Bahi memory -> Munim's decision).
SARVAM_API_KEY in .env, then:  uv run --with sarvamai python web/make_call.py
-> web/call/*.wav (or .mp3); audio, whisper and bahi fields written into web/call.json. Existing clips are kept;
delete web/call/ to record again."""
import base64
import json
import os
from pathlib import Path

from sarvamai import SarvamAI

from bahi import munim, sie
from bahi.memory import Memory

WEB = Path(__file__).parent
CALLER, DATA = "verma", Path("bench/dev/0")
MODEL = "bulbul:v4-flash"
VOICE = {"munim": dict(speaker="simran_enhi_customer"), "buyer": dict(speaker="rahul_hi_conversational")}  # Hinglish female / Hindi male


def record(client, line, stem):
    r = client.text_to_speech.convert(text=line["dev"], language_code="hi-IN", model=MODEL, output_audio_codec="mp3",
                                      enable_preprocessing=True, **VOICE[line["who"]])
    audio = b"".join(base64.b64decode(a) for a in r.audios)
    path = f"call/{stem}{'.wav' if audio[:4] == b'RIFF' else '.mp3'}"
    (WEB / path).write_bytes(audio)
    return path


def main():
    client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
    call = json.loads((WEB / "call.json").read_text(encoding="utf-8"))
    (WEB / "call").mkdir(exist_ok=True)
    lines = [(f"open{i}", l) for i, l in enumerate(call["opening"])]
    lines += [(f"{k}{i}", l) for k, ls in call["outcomes"].items() for i, l in enumerate(ls)]
    for stem, line in lines:
        have = sorted((WEB / "call").glob(stem + ".*"))
        line["audio"] = f"call/{have[0].name}" if have else record(client, line, stem)
        if line.get("reply"):  # the buyer's answer takes the app's voice path: speech-to-text on SIE, then memory
            line["whisper"] = heard = sie.transcribe((WEB / line["audio"]).read_bytes(), Path(line["audio"]).name)
            mem = Memory(DATA)  # fresh memory per answer: add_message changes it
            msg = mem.add_message(CALLER, f"(voice call) {heard}")
            d = munim.decide(mem, CALLER)
            line["bahi"] = {"label": msg["label"], "action": d["action"], "firmness": d["firmness"], "draft": d["draft_message"],
                            "promises": [{k: str(p[k]) if p[k] is not None else None for k in ("stated", "due", "status", "src")} | {"amount": p["amount"]}
                                         for p in mem.state(CALLER)["promises"]]}
            print(line["audio"], "->", heard, "->", msg["label"], d["action"], d["firmness"])
    (WEB / "call.json").write_text(json.dumps(call, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"recorded {len(lines)} lines")


if __name__ == "__main__":
    main()
