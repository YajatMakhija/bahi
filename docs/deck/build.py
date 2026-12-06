"""Rebuild docs/Bahi_Pitch_Deck.html and .pdf from the slide sources.  python docs/deck/build.py"""
import json
import subprocess
from pathlib import Path

D = Path(__file__).parent
deck = json.loads((D / "deck.json").read_text(encoding="utf-8"))
links = "".join(f'<link rel="stylesheet" href="{f["href"]}">' for f in deck["faces"].values())
extra = """@page{size:1920px 1080px;margin:0}html,body{margin:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}
section{width:1920px;height:1080px;box-sizing:border-box;position:relative;overflow:hidden;break-after:page}
x-shape{display:block}aside{display:none}.in,.in2,.in3{animation:none!important}"""
extra += f':root{{--n:"{len(deck["order"]):02d}"}}'
body = "".join((D / "slides" / f"{i}.html").read_text(encoding="utf-8") for i in deck["order"])
html = D.parent / "Bahi_Pitch_Deck.html"
html.write_text(f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{deck["title"]}</title>{links}'
                f'<style>{(D / "deck.css").read_text(encoding="utf-8")}\n{extra}</style></head><body>{body}</body></html>', encoding="utf-8")
subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                "--virtual-time-budget=15000", f"--print-to-pdf={D.parent / 'Bahi_Pitch_Deck.pdf'}", html.resolve().as_uri()], check=True)
