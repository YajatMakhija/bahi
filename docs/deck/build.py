"""Build the Vercel home page and the self-contained GitHub deck from one source."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEB = HERE.parents[1] / "web"
read = lambda path: path.read_text(encoding="utf-8-sig")
html = read(HERE / "pitch.html").replace("{{truck}}", read(WEB / "truck.svg"))
html = html.replace("{{css}}", read(HERE / "deck.css"))
(WEB / "index.html").write_text(html, encoding="utf-8")
# Standalone deck links open the deployed app, even from a downloaded HTML file.
(HERE.parent / "Bahi_Pitch_Deck.html").write_text(
    html.replace('href="dashboard.html', 'href="https://bahi-nu.vercel.app/dashboard.html')
        .replace('href="tech.html', 'href="https://bahi-nu.vercel.app/tech.html'), encoding="utf-8")
