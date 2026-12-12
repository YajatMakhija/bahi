"""Private receipt fixtures with deterministic ledger checks.

Catches the three real-world B2B WhatsApp payment-proof traps in India:
  1. AMOUNT_MISMATCH  — buyer claims Rs 40,000, screenshot actually says Rs 4,000
  2. RECYCLED_UTR     — buyer resends a months-old NEFT/UPI receipt whose UTR was already credited
  3. UTR_NOT_IN_BANK  — screenshot has a fresh UTR, but it has not settled in the seller's bank feed
"""
from __future__ import annotations

import re
import time
from threading import Lock
from pathlib import Path
from typing import Any

from bahi import memory as bmem

POST_LOCK = Lock()
ROOT = Path(__file__).resolve().parent.parent
PROOFS_DIR = ROOT / "web" / "proofs"

# Deterministic bank-feed UTR records mapped to ledger payments in bench/dev/0/ledger.csv
BANK_UTRS: dict[str, dict[str, Any]] = {
    "624018993412": {"pay_id": "PAY-4", "buyer": "verma", "invoice": "INV-103", "amount": 50000, "date": "2026-08-28"},
    "623611004521": {"pay_id": "PAY-1", "buyer": "gupta", "invoice": "INV-101", "amount": 120000, "date": "2026-08-24"},
    "626390118845": {"pay_id": "PAY-13", "buyer": "mehta", "invoice": "INV-109", "amount": 100000, "date": "2026-09-20"},
    "627144509912": {"pay_id": "PAY-7", "buyer": "sharma", "invoice": "INV-105", "amount": 100000, "date": "2026-09-28"},
}

# Fresh incoming bank-feed credits settled today (verified genuine receipts for live OCR demo)
VERIFIED_TODAY_UTRS: dict[str, dict[str, Any]] = {
    "632419882741": {"buyer": "verma", "invoice": "INV-104", "amount": 40000, "date": "2026-11-20", "mode": "UPI"},
}

SAMPLES: dict[str, dict[str, Any]] = {
    "normal_upi": {
        "file": "normal_upi_receipt.png",
        "label": "Normal UPI Receipt (₹40,000 · Valid UTR)",
        "claim_text": "Bhaiya 40 hazar UPI bhej diya hai, ye lo receipt",
        "app": "Google Pay · UPI",
        "accent": "#137333",
        "payee": "Ratan Bags",
        "vpa": "ratanbags@okaxis",
        "amount_text": "Rs 40,000",
        "utr": "632419882741",
        "date": "20 Nov 2026, 2:15 PM",
        "status": "Payment Successful",
    },
    "tampered_gpay": {
        "file": "tampered_gpay.png",
        "label": "Fake GPay (claims ₹40k, proof says ₹4k)",
        "claim_text": "Bhaiya kal 40 hazar GPay kar diya tha, ye lo screenshot",
        "app": "Google Pay",
        "accent": "#1A73E8",
        "payee": "Ratan Bags",
        "vpa": "ratanbags@okaxis",
        "amount_text": "Rs 4,000",
        "utr": "432819004812",
        "date": "19 Nov 2026, 6:42 PM",
        "status": "Completed",
    },
    "recycled_utr": {
        "file": "recycled_utr.png",
        "label": "Recycled NEFT (old August UTR)",
        "claim_text": "Abhi 50 hazar NEFT bhej diya hai, clear ho gaya",
        "app": "HDFC Bank NEFT",
        "accent": "#004C8F",
        "payee": "Ratan Bags Pvt Ltd",
        "vpa": "A/C ****4912 · HDFC0000240",
        "amount_text": "Rs 50,000",
        "utr": "624018993412",
        "date": "28 Aug 2026, 11:18 AM",
        "status": "Settled",
    },
    "uncredited_upi": {
        "file": "uncredited_upi.png",
        "label": "Uncredited PhonePe (UTR missing in bank)",
        "claim_text": "Poora 80 hazar UPI bhej diya abhi, receipt dekh lo",
        "app": "PhonePe",
        "accent": "#5F259F",
        "payee": "Ratan Bags",
        "vpa": "ratanbags@okaxis",
        "amount_text": "Rs 80,000",
        "utr": "998120445511",
        "date": "20 Nov 2026, 10:05 AM",
        "status": "Payment Successful",
    },
}


def _font(size: int, bold: bool = False):
    from PIL import ImageFont
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def ensure_sample_proofs() -> None:
    """Generate clean, legible Indian payment receipt PNGs in web/proofs/ so GLM-OCR reads them accurately."""
    from PIL import Image, ImageDraw
    PROOFS_DIR.mkdir(parents=True, exist_ok=True)
    for spec in SAMPLES.values():
        out = PROOFS_DIR / spec["file"]
        if out.exists():
            continue
        w, h = 540, 640
        im = Image.new("RGB", (w, h), "#F8FAFC")
        d = ImageDraw.Draw(im)
        # Header banner
        d.rectangle([0, 0, w, 104], fill=spec["accent"])
        d.text((28, 22), spec["app"], fill="#FFFFFF", font=_font(26, True))
        d.text((28, 60), spec["status"], fill="#E0F2FE", font=_font(18))
        # White receipt card
        d.rounded_rectangle([24, 124, w - 24, h - 28], radius=18, fill="#FFFFFF", outline="#E2E8F0", width=2)
        d.text((48, 152), "AMOUNT PAID", fill="#64748B", font=_font(15, True))
        d.text((48, 180), spec["amount_text"], fill="#0F172A", font=_font(44, True))
        d.line([(48, 248), (w - 48, 248)], fill="#E2E8F0", width=2)

        rows = [
            ("Paid to", spec["payee"]),
            ("Account / UPI", spec["vpa"]),
            ("UTR / Transaction ID", spec["utr"]),
            ("Date & Time", spec["date"]),
            ("Payment Status", spec["status"]),
        ]
        y = 272
        for k, v in rows:
            d.text((48, y), k, fill="#64748B", font=_font(15))
            d.text((48, y + 22), v, fill="#0F172A", font=_font(20, True))
            y += 66
        im.save(out, format="PNG")
    # Also mirror the normal UPI receipt to repo root so it is 1 click away in file picker during demos
    normal_src = PROOFS_DIR / SAMPLES["normal_upi"]["file"]
    root_copy = ROOT / "demo_upi_receipt.png"
    if normal_src.exists() and not root_copy.exists():
        root_copy.write_bytes(normal_src.read_bytes())


def parse_receipt(ocr_text: str) -> dict[str, Any]:
    """Deterministic parser over GLM-OCR markdown output."""
    text = ocr_text or ""
    # UTR / 12-digit transaction reference (must contain digits so label words like "Transaction" never match)
    utr = None
    for pat in [
        r"(?:UTR|Transaction\s*ID|Ref(?:\s*No\.?)?|RRN)[\s\S]{0,40}?\b((?=[A-Z0-9]*\d{6})[A-Z0-9]{10,22})\b",
        r"\b(\d{12})\b",
    ]:
        m = re.search(pat, text, re.I)
        if m:
            utr = m.group(1).strip()
            break

    # Amount: prefer explicit currency amounts, ignore 12-digit UTRs
    clean_for_amt = text.replace(utr, "") if utr else text
    amt = None
    for pat in [
        r"(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d{1,2})?)",
        r"(?:Amount(?:\s*Paid)?)[^\d]{0,20}([\d,]+(?:\.\d{1,2})?)",
    ]:
        m = re.search(pat, clean_for_amt, re.I)
        if m:
            try:
                amt = int(float(m.group(1).replace(",", "")))
                break
            except ValueError:
                pass
    if amt is None:
        amt = bmem.parse_amount(clean_for_amt)

    # Date
    dt_m = re.search(r"\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b", text, re.I)
    date_str = dt_m.group(1) if dt_m else None

    # Payee
    payee_m = re.search(r"(?:Paid\s*to|To|Beneficiary)[:\s]+([^\n]+)", text, re.I)
    payee = payee_m.group(1).strip()[:60] if payee_m else None

    return {"amount": amt, "utr": utr, "date": date_str, "payee": payee}


def verify_proof(mem: bmem.Memory, buyer_id: str, image_bytes: bytes, claim_text: str = "", sample_id: str | None = None) -> dict[str, Any]:
    """Use local fixture transcripts. Unexpected images require manual review."""
    t0 = time.perf_counter()
    if buyer_id not in mem.buyers:
        raise ValueError("Unknown account")

    ocr_t0 = time.perf_counter()
    # No hosted OCR in the private path. Only immutable demo fixtures have
    # trusted OCR transcripts. An arbitrary upload cannot select a fixture.
    ocr_text = ""
    if sample_id in SAMPLES:
        sample = SAMPLES[sample_id]
        path = PROOFS_DIR / sample["file"]
        if not image_bytes or (path.is_file() and image_bytes == path.read_bytes()):
            ocr_text = f"{sample['app']}\nPaid to: {sample['payee']}\nAmount: {sample['amount_text']}\nUTR: {sample['utr']}\nDate: {sample['date']}"
    ocr_ms = int((time.perf_counter() - ocr_t0) * 1000)

    parsed = parse_receipt(ocr_text)
    claimed_amt = bmem.parse_amount(claim_text) if claim_text else None
    ocr_amt = parsed["amount"]
    utr = parsed["utr"]

    # This is a mock bank feed. A real provider must authenticate final credits
    # independently of screenshot OCR. Never use client values as posting data.
    from datetime import date
    with POST_LOCK:
        st = mem.state(buyer_id)
        hit = VERIFIED_TODAY_UTRS.get(utr)
        pay_id = f"bank-{utr}"
        seen = any(p["id"] == pay_id for ps in mem.payments.values() for p in ps)
        if not utr or not ocr_amt:
            verdict = "UNREADABLE_PROOF"
        elif utr in BANK_UTRS or seen:
            verdict = "RECYCLED_UTR"
        elif claimed_amt and claimed_amt != ocr_amt:
            verdict = "AMOUNT_MISMATCH"
        elif not hit:
            verdict = "UTR_NOT_IN_BANK"
        elif hit["buyer"] != buyer_id or not st["unpaid"] or hit["invoice"] != st["unpaid"][0]["id"]:
            verdict = "ACCOUNT_MISMATCH"
        elif hit["amount"] != ocr_amt or ocr_amt > st["unpaid"][0]["open"] or date.fromisoformat(hit["date"]) > mem.today:
            verdict = "AMOUNT_MISMATCH"
        else:
            mem.payments[buyer_id].append(dict(id=pay_id, amount=hit["amount"], date=date.fromisoformat(hit["date"]),
                                                reference=utr, invoice=hit["invoice"]))
            getattr(mem, "split_plans", {}).pop(buyer_id, None)
            verdict = "VERIFIED"
        ok = verdict == "VERIFIED"
        mem.last_label = {**getattr(mem, "last_label", {}), buyer_id: "verified_payment" if ok else "payment_claim"}
        st = mem.state(buyer_id)
    balance = st["balance"]
    reply = (f"Bank mein ₹{ocr_amt:,} mile. Baaki ₹{balance:,}." if ok else
             "Receipt se naya payment confirm nahi hua. Owner bank entry check karenge.")
    return dict(verdict=verdict, fraud_flag=False, headline=verdict.replace("_", " ").title(),
                detail=f"Sample bank feed · ₹{balance:,} outstanding", claim_text="", ocr_model="fixture" if ocr_text else "manual-review",
                ocr_ms=ocr_ms, total_ms=int((time.perf_counter()-t0)*1000), ocr_text="", parsed={**parsed, "claimed_amount": claimed_amt},
                reply=reply, audio_url=None, sample_image=None, after_state=st)
