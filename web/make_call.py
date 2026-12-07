"""Record the demo call: Microsoft neural Hindi voices read web/call.json, then each of Verma's recorded answers goes
through the app's real voice path (Whisper on SIE -> Roman Hinglish -> Bahi memory -> Munim's decision).
uv run --with edge-tts python web/make_call.py   -> web/call/*.mp3; audio, whisper and bahi fields written into call.json
Existing clips are kept; delete web/call/ to record again."""
import asyncio
import json
from pathlib import Path

import edge_tts

from bahi import munim, sie
from bahi.memory import Memory

WEB = Path(__file__).parent
CALLER, DATA = "verma", Path("bench/dev/0")
VOICE = {"munim": ("hi-IN-SwaraNeural", "+0%"), "buyer": ("hi-IN-MadhurNeural", "-4%")}


async def record(path, line):
    voice, rate = VOICE[line["who"]]
    await edge_tts.Communicate(line["dev"], voice, rate=rate).save(str(WEB / path))


def main():
    call = json.loads((WEB / "call.json").read_text(encoding="utf-8"))
    (WEB / "call").mkdir(exist_ok=True)
    lines = [(f"call/open{i}.mp3", l) for i, l in enumerate(call["opening"])]
    lines += [(f"call/{k}{i}.mp3", l) for k, ls in call["outcomes"].items() for i, l in enumerate(ls)]
    for path, line in lines:
        if not (WEB / path).exists():
            asyncio.run(record(path, line))
        line["audio"] = path
        if line.get("reply"):  # the buyer's answer takes the app's voice path: speech-to-text on SIE, then memory
            line["whisper"] = heard = sie.transcribe((WEB / path).read_bytes(), Path(path).name)
            mem = Memory(DATA)  # fresh memory per answer: add_message changes it
            msg = mem.add_message(CALLER, f"(voice call) {heard}")
            d = munim.decide(mem, CALLER)
            line["bahi"] = {"label": msg["label"], "action": d["action"], "firmness": d["firmness"], "draft": d["draft_message"],
                            "promises": [{k: str(p[k]) if p[k] is not None else None for k in ("stated", "due", "status", "src")} | {"amount": p["amount"]}
                                         for p in mem.state(CALLER)["promises"]]}
            print(path, "->", heard, "->", msg["label"], d["action"], d["firmness"])
    (WEB / "call.json").write_text(json.dumps(call, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"recorded {len(lines)} lines")


if __name__ == "__main__":
    main()
