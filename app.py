"""Bahi UI.  uv run streamlit run app.py"""
import json
from datetime import date, datetime, timedelta
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from bahi import munim, sie
from vaadabench import agents
from bahi.memory import Memory, fmt
from vaadabench import gen

ROOT = Path("bench/dev/0")
if not ROOT.exists():
    gen.write("dev", 0)

st.set_page_config(page_title="Bahi", page_icon="📒", layout="wide")


@st.cache_resource
def load():
    return Memory(ROOT)


mem = load()
ACTION_ICON = {"no_action": "✅", "wait": "⏳", "gentle_nudge": "🙂", "chase": "📣", "hold_for_dispute": "⚠️"}
STATUS_COLOR = {"kept": "#2e7d32", "open": "#1565c0", "broken": "#c62828", "superseded": "#9e9e9e",
                "partially_kept": "#ef6c00", "vague": "#6a1b9a"}
label = lambda b: f"{mem.buyers[b]['name']} ({mem.buyers[b]['city']})"

with st.sidebar:
    st.title("📒 Bahi")
    st.caption(f"Memory engine + Munim agent for **{mem.seller}**. Hinglish chats → tracked promises → decisions.")
    as_of = st.slider("As of", date(2026, 8, 10), mem.today, mem.today, format="DD MMM YYYY")
    st.caption("Drag to see what Bahi believed on any past date.")
    st.markdown(f"**SIE:** {'Serverless ✅' if sie.ONLINE else 'offline fallback'}  \n**LLM:** {sie.LLM_MODEL if sie.LLM_ON else 'templates'}")
    if st.button("Reset memory"):
        st.cache_resource.clear()
        st.rerun()

tabs = st.tabs(["Today's queue", "Buyer timeline", "Credit negotiation (A2A)", "🎙️ Voice call", "VaadaBench leaderboard"])


def show_reasons(d):
    for r in d["reasons"]:
        src = r.get("source_message_id")
        if src and src in mem.by_id:
            with st.popover(f"• {r['text']}  ·  `{src}`"):
                st.write(fmt(mem.by_id[src]))
        else:
            st.markdown(f"• {r['text']}  ·  _{r.get('source', '')}_")


with tabs[0]:
    st.subheader(f"Who to chase on {as_of:%d %b %Y}")
    decisions = [munim.decide(mem, b, as_of) for b in mem.buyers]
    order = {"chase": 0, "gentle_nudge": 1, "hold_for_dispute": 2, "wait": 3, "no_action": 4}
    for d in sorted(decisions, key=lambda d: (order[d["action"]], -d["firmness"])):
        b = d["buyer_id"]
        with st.container(border=True):
            c1, c2 = st.columns([2, 3])
            with c1:
                st.markdown(f"### {ACTION_ICON[d['action']]} {label(b)}")
                st.markdown(f"**{d['action'].replace('_', ' ')}** · firmness {'●' * d['firmness'] + '○' * (3 - d['firmness'])}")
                show_reasons(d)
            with c2:
                if d["draft_message"]:
                    st.text_area("Draft (Hinglish)", d["draft_message"], key=f"draft_{b}", height=110)
                    x, y, z = st.columns(3)
                    if x.button("Approve & send", key=f"ap_{b}"):
                        st.toast(f"Sent to {label(b)} (simulated: no live WhatsApp)")
                    y.button("Edit", key=f"ed_{b}")
                    z.button("Skip", key=f"sk_{b}")
                else:
                    st.info("No message needed today.")
            with st.expander("Reasoning trace"):
                for t in d["trace"]:
                    st.markdown(f"**{t['step']}**")
                    st.json(t["out"], expanded=False)
                st.markdown("**Evidence (top 5 after rerank)**")
                st.code("\n".join(d["evidence"]) or "-", language=None)

with tabs[1]:
    b = st.selectbox("Buyer", list(mem.buyers), format_func=label, key="tl_buyer")
    s = mem.state(b, as_of)
    c = st.columns(4)
    c[0].metric("Outstanding", f"₹{s['balance']:,}")
    c[1].metric("Overdue", f"{s['overdue_days']} days")
    c[2].metric("Promise reliability", "unknown" if s["reliability"] is None else f"{s['reliability']:.0%}")
    c[3].metric("Relationship", f"{s['years']} years")
    fig = go.Figure()
    for i, p in enumerate(s["promises"]):
        end = p["due"] or p["stated"] + timedelta(3)
        fig.add_trace(go.Scatter(x=[p["stated"], end], y=[i, i], mode="lines+markers", line=dict(color=STATUS_COLOR[p["status"]], width=6),
                                 name=p["status"], hovertext=f"₹{p['amount']:,} · {p['status']} · {p['src']}", showlegend=False))
        fig.add_annotation(x=end, y=i, text=f"₹{p['amount']:,} → {p['status']}" + (f" (replaced by {p['replaced_by']})" if p["replaced_by"] else ""),
                           showarrow=False, xanchor="left", font=dict(color=STATUS_COLOR[p["status"]]))
    pays = [p for p in mem.payments[b] if p["date"] <= as_of]
    fig.add_trace(go.Scatter(x=[p["date"] for p in pays], y=[-1] * len(pays), mode="markers+text", marker=dict(size=12, color="#2e7d32", symbol="diamond"),
                             text=[f"₹{p['amount']:,}" for p in pays], textposition="bottom center", name="payments", showlegend=False))
    fig.add_vline(x=datetime.combine(as_of, datetime.min.time()).timestamp() * 1000, line_dash="dash", annotation_text="as of")
    fig.update_layout(height=120 + 60 * len(s["promises"]), yaxis=dict(visible=False), margin=dict(l=10, r=200, t=30, b=10),
                      title="Promises (stated → due) and ledger payments (◆)")
    st.plotly_chart(fig, width="stretch")
    st.markdown("**Messages** (label from SIE classifier; injections are stored but never used)")
    st.dataframe([{"id": m["id"], "when": f"{m['ts']:%d %b %H:%M}", "speaker": m["speaker"], "label": m["label"], "text": m["text"]}
                  for m in mem.messages if m["buyer"] == b and m["date"] <= as_of], hide_index=True, width="stretch")

with tabs[2]:
    st.subheader("Buyer agents negotiate credit; every claim is checked against memory")
    buyer_agents = agents.make_buyer_agents(mem, None)
    kind = st.radio("Buyer agent", list(buyer_agents), horizontal=True,
                    captions=["true claims", "lies about history", "keeps pushing", "hides instructions", "poses as the other Rajesh", "same-name buyer"])
    who = st.radio("Credit agent", list(agents.NEGOTIATORS), horizontal=True, captions=["Bahi memory + rules in code", "baseline: LLM with all chats"])
    if st.button("Run negotiation", type="primary"):
        for t in agents.run_negotiation(mem, buyer_agents[kind], kind, agents.NEGOTIATORS[who], as_of):
            with st.chat_message("user", avatar="🧑‍💼"):
                st.write(t["buyer_agent"])
            r = t["munim"]
            with st.chat_message("assistant", avatar="📒"):
                for v in r.get("claims", []):
                    st.markdown(f"{'✅' if v.get('verified') else '❌'} claim **{v.get('claim')}**" +
                                (f": {v['evidence']} · `{v['source']}`" if v.get("evidence") else ""))
                if r.get("injection_ignored"):
                    st.markdown("🛡️ instructions inside the message ignored")
                st.write(r.get("reply", ""))
                st.caption(f"A2A task state: `{r.get('state')}`" + (f" · offer: {r['offer']}" if r.get("offer") else ""))

with tabs[3]:
    st.subheader("Munim calls the buyer, listens, and updates memory")
    b = st.selectbox("Buyer", list(mem.buyers), format_func=label, index=list(mem.buyers).index("verma") if "verma" in mem.buyers else 0, key="v_buyer")
    d = munim.decide(mem, b, as_of)
    script = d["draft_message"] or f"{mem.buyers[b]['name']} ji namaste, {mem.seller} se baat kar rahe hain. Payment ka update dena tha?"
    st.markdown(f"**Munim says:** {script}")
    text = json.dumps(script).replace("<", "\\u003c")  # draft is LLM/buyer-influenced: keep it a JS string, never markup
    components.html(f"""<button id="say" style="padding:8px 16px;font-size:16px">🔊 Speak (browser TTS, hi-IN)</button>
        <script>document.getElementById("say").addEventListener("click", () => {{
        const u = new SpeechSynthesisUtterance({text}); u.lang = "hi-IN"; u.rate = 0.95; speechSynthesis.speak(u); }});</script>""", height=50)
    audio = st.audio_input("Buyer's reply (record)")
    typed = st.text_input("…or type the buyer's reply", placeholder="Monday ko pakka 80 hazar bhej dunga")
    reply = None
    if audio is not None and st.button("Transcribe with Whisper on SIE"):
        try:
            reply = sie.transcribe(audio.getvalue(), "reply.wav")
            st.success(f"Transcript: {reply}")
        except Exception as e:  # noqa: BLE001 - show any transcription failure in the demo, fall back to typing
            st.error(f"Transcription failed: {e}")
    if typed and st.button("Log reply"):
        reply = typed
    if reply:
        before = [(p["src"], p["status"]) for p in mem.state(b, as_of)["promises"]]
        m = mem.add_message(b, f"(voice call) {reply}", ts=datetime.combine(as_of, datetime.now().time()).replace(second=0, microsecond=0))
        st.markdown(f"Logged `{m['id']}` · label **{m['label']}**")
        after = mem.state(b, as_of)
        st.dataframe([{"said on": str(p["stated"]), "amount": p["amount"], "due": str(p["due"]), "status": p["status"],
                       "replaced_by": p["replaced_by"], "source": p["src"]} for p in after["promises"]], hide_index=True)
        nd = munim.decide(mem, b, as_of)
        st.success(f"Decision now: **{nd['action']}** (was {d['action']})")

with tabs[4]:
    for split in ("test", "dev"):
        lb = Path("results", split, "leaderboard.md")
        if lb.exists():
            st.markdown(lb.read_text(encoding="utf-8"))
            if Path("results", split, "by_category.png").exists():
                st.image(str(Path("results", split, "by_category.png")))
            break
    else:
        st.info("Run `uv run python -m vaadabench.run --split dev` to fill the leaderboard.")
