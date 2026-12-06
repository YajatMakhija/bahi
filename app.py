"""Bahi UI.  uv run streamlit run app.py"""
import json
from datetime import date, datetime, timedelta
from html import escape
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

st.set_page_config(page_title="Bahi · trade-credit memory", page_icon="📒", layout="wide")

INK, PAPER, RED, SAFFRON, MUTED, LINE = "#161B2E", "#F6F1E7", "#A8281E", "#E8A33D", "#6B6F7B", "#DED3BD"
ACTIONS = {  # label, colour, icon
    "chase": ("Chase", RED, "📣"),
    "gentle_nudge": ("Gentle nudge", SAFFRON, "🙂"),
    "hold_for_dispute": ("Hold: dispute", "#7B4FA0", "⚠️"),
    "wait": ("Wait", "#3B6EA8", "⏳"),
    "no_action": ("No action", "#2E7D32", "✅"),
}
STATUS_COLOR = {"kept": "#2e7d32", "open": "#3B6EA8", "broken": RED, "superseded": "#9e9e9e",
                "partially_kept": "#ef6c00", "vague": "#7B4FA0"}

st.html(f"""<style>
.block-container {{ padding-top: 1.6rem; max-width: 1320px; }}
h1, h2, h3 {{ letter-spacing: -0.01em; }}
.hero {{ display:flex; justify-content:space-between; align-items:flex-end; margin-bottom: 18px; }}
.hero .eyebrow {{ color:{RED}; font-weight:600; font-size:12px; letter-spacing:.14em; text-transform:uppercase; }}
.hero h1 {{ font-family:'Space Grotesk',sans-serif; font-size:40px; margin:2px 0 0; padding:0; color:{INK}; }}
.hero .sub {{ color:{MUTED}; font-size:15px; }}
.hero .date {{ text-align:right; font-family:'Space Grotesk',sans-serif; color:{INK}; font-size:20px; font-weight:600; }}
.hero .date span {{ display:block; color:{MUTED}; font-size:12px; font-weight:500; letter-spacing:.1em; text-transform:uppercase; }}
.kpis {{ display:grid; grid-template-columns:repeat(5,1fr); gap:14px; margin: 4px 0 22px; }}
.kpi {{ background:#FFFDF8; border:1px solid {LINE}; border-radius:14px; padding:14px 18px; }}
.kpi .v {{ font-family:'Space Grotesk',sans-serif; font-size:28px; font-weight:600; color:{INK}; line-height:1.15; }}
.kpi .l {{ font-size:11.5px; letter-spacing:.09em; text-transform:uppercase; color:{MUTED}; font-weight:600; }}
.kpi .s {{ font-size:12.5px; color:{MUTED}; }}
.kpi.alert .v {{ color:{RED}; }}
.pill {{ display:inline-block; padding:3px 11px; border-radius:999px; font-size:12.5px; font-weight:600; color:#fff; }}
.buyer {{ font-family:'Space Grotesk',sans-serif; font-size:22px; font-weight:600; color:{INK}; margin:6px 0 2px; }}
.buyer small {{ color:{MUTED}; font-weight:500; font-size:15px; }}
.facts {{ color:{MUTED}; font-size:13.5px; margin: 2px 0 10px; }}
.facts b {{ color:{INK}; }}
.dots {{ letter-spacing:2px; }}
.reason {{ font-size:14px; color:{INK}; margin: 5px 0; line-height:1.45; }}
.src {{ font-family:'JetBrains Mono',monospace; font-size:11px; background:#EDE4D1; color:#6B4E16; border-radius:6px; padding:1px 6px; margin-left:4px; white-space:nowrap; }}
.msg {{ background:#FFFDF8; border:1px solid {LINE}; border-left:3px solid {SAFFRON}; border-radius:8px; padding:8px 12px; margin:6px 0; font-size:13.5px; }}
.msg .meta {{ font-family:'JetBrains Mono',monospace; font-size:11px; color:{MUTED}; }}
.section-note {{ color:{MUTED}; font-size:14px; margin-top:-6px; margin-bottom:12px; }}
[class*="st-key-card_"] {{ background:#FFFDF8; border-radius:14px; }}
""" + "".join(f'[class*="st-key-card_{a}_"] {{ border-left: 6px solid {c} !important; }}\n' for a, (_, c, _) in ACTIONS.items()) + f"""
section[data-testid="stSidebar"] .brand {{ font-family:'Space Grotesk',sans-serif; font-size:30px; font-weight:700; color:{PAPER}; }}
section[data-testid="stSidebar"] .tag {{ color:#B9BCC8; font-size:13.5px; line-height:1.5; }}
section[data-testid="stSidebar"] .stat {{ display:flex; justify-content:space-between; font-size:13px; padding:6px 0; border-bottom:1px solid #2E3654; color:#D9DBE3; }}
section[data-testid="stSidebar"] .ok {{ color:#7BD389; font-weight:600; }}
section[data-testid="stSidebar"] .off {{ color:{SAFFRON}; font-weight:600; }}
</style>""")


@st.cache_resource
def load():
    return Memory(ROOT)


mem = load()
label = lambda b: f"{mem.buyers[b]['name']} ({mem.buyers[b]['city']})"


def inr(n):
    """₹ with Indian digit grouping: 150000 -> ₹1,50,000."""
    s = str(int(abs(n)))
    head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        tail = head[-2:] + "," + tail
        head = head[:-2]
    return ("-" if n < 0 else "") + "₹" + (head + "," + tail if head else tail)


def pill(action):
    name, color, icon = ACTIONS[action]
    return f'<span class="pill" style="background:{color}">{icon} {name}</span>'


with st.sidebar:
    st.html(f'<div class="brand">📒 Bahi</div><div class="tag">Trade-credit memory and the <b>Munim</b> agent for '
            f'<b>{escape(mem.seller)}</b>. Hinglish WhatsApp chats become tracked promises, then decisions with sources.</div>')
    as_of = st.slider("As of", date(2026, 8, 10), mem.today, mem.today, format="DD MMM YYYY")
    st.caption("Drag back in time to see what Bahi believed on any date.")
    st.html(f'<div class="stat"><span>SIE</span><span class="{"ok" if sie.ONLINE else "off"}">{"Serverless · live" if sie.ONLINE else "offline fallback"}</span></div>'
            f'<div class="stat"><span>LLM</span><span class="{"ok" if sie.LLM_ON else "off"}">{escape(sie.LLM_MODEL.split("/")[-1]) if sie.LLM_ON else "templates"}</span></div>'
            f'<div class="stat"><span>Buyers</span><span>{len(mem.buyers)}</span></div>'
            f'<div class="stat"><span>Messages read</span><span>{sum(m["date"] <= as_of for m in mem.messages)}</span></div>')
    st.write("")
    if st.button("Reset memory", icon=":material/restart_alt:", width="stretch"):
        st.cache_resource.clear()
        st.rerun()

decisions = [munim.decide(mem, b, as_of) for b in mem.buyers]
states = {b: mem.state(b, as_of) for b in mem.buyers}
outstanding = sum(s["balance"] for s in states.values())
overdue = [s for s in states.values() if s["overdue_days"] > 0 and s["balance"] > 0]
open_p = sum(p["status"] == "open" for s in states.values() for p in s["promises"])
broken_p = sum(p["status"] == "broken" for s in states.values() for p in s["promises"])
to_act = sum(d["action"] in ("chase", "gentle_nudge") for d in decisions)

st.html(f"""<div class="hero"><div><div class="eyebrow">Bahi · bahi-khata for the WhatsApp age</div>
<h1>Who to chase, and why</h1><div class="sub">Every decision is computed from the chats and the ledger, and every reason cites its message.</div></div>
<div class="date"><span>As of</span>{as_of:%d %b %Y}</div></div>
<div class="kpis">
<div class="kpi"><div class="l">Outstanding</div><div class="v">{inr(outstanding)}</div><div class="s">across {len(mem.buyers)} buyers</div></div>
<div class="kpi alert"><div class="l">Overdue buyers</div><div class="v">{len(overdue)}</div><div class="s">{inr(sum(s['balance'] for s in overdue))} at risk</div></div>
<div class="kpi alert"><div class="l">Need a message</div><div class="v">{to_act}</div><div class="s">chase or nudge today</div></div>
<div class="kpi"><div class="l">Open promises</div><div class="v">{open_p}</div><div class="s">tracked from chat</div></div>
<div class="kpi"><div class="l">Broken promises</div><div class="v">{broken_p}</div><div class="s">payment never came</div></div>
</div>""")

tabs = st.tabs([":material/inbox: Today's queue", ":material/timeline: Buyer timeline", ":material/handshake: Credit negotiation",
                ":material/call: Voice call", ":material/leaderboard: VaadaBench"])


def reasons_html(d):
    out = []
    for r in d["reasons"]:
        src = r.get("source_message_id")
        tag = src if src and src in mem.by_id else r.get("source", "")
        out.append(f'<div class="reason">• {escape(r["text"])}<span class="src">{escape(str(tag))}</span></div>')
    return "".join(out)


def msg_html(m):
    return f'<div class="msg"><div class="meta">{escape(m["id"])} · {m["ts"]:%d %b %Y %H:%M} · {escape(m["speaker"])}</div>{escape(m["text"])}</div>'


with tabs[0]:
    order = {"chase": 0, "gentle_nudge": 1, "hold_for_dispute": 2, "wait": 3, "no_action": 4}
    counts = {a: sum(d["action"] == a for d in decisions) for a in ACTIONS}
    pick = st.segmented_control("Filter", [a for a in ACTIONS if counts[a]], selection_mode="multi", default=None,
                                format_func=lambda a: f"{ACTIONS[a][2]} {ACTIONS[a][0]} · {counts[a]}", label_visibility="collapsed")
    for d in sorted(decisions, key=lambda d: (order[d["action"]], -d["firmness"])):
        if pick and d["action"] not in pick:
            continue
        b, s = d["buyer_id"], states[d["buyer_id"]]
        with st.container(border=True, key=f"card_{d['action']}_{b}"):
            c1, c2 = st.columns([5, 4], gap="large")
            with c1:
                rel = "unknown" if s["reliability"] is None else f"{s['reliability']:.0%}"
                st.html(f'{pill(d["action"])} <span class="dots" style="color:{ACTIONS[d["action"]][1]}" title="firmness">'
                        f'{"●" * d["firmness"]}{"○" * (3 - d["firmness"])}</span>'
                        f'<div class="buyer">{escape(mem.buyers[b]["name"])} <small>{escape(mem.buyers[b]["city"])}</small></div>'
                        f'<div class="facts"><b>{inr(s["balance"])}</b> outstanding · <b>{s["overdue_days"]}</b> days overdue · '
                        f'promise reliability <b>{rel}</b> · {s["years"]} yrs</div>' + reasons_html(d))
            with c2:
                if d["draft_message"]:
                    st.text_area("Munim's draft (Hinglish)", d["draft_message"], key=f"draft_{b}", height=118)
                    x, y = st.columns([3, 2])
                    if x.button("Approve & send", key=f"ap_{b}", type="primary", icon=":material/send:", width="stretch"):
                        st.toast(f"Sent to {label(b)} (simulated: no live WhatsApp)", icon="✅")
                    y.button("Skip", key=f"sk_{b}", width="stretch")
                else:
                    st.html(f'<div class="facts" style="padding-top:28px">No message needed today.</div>')
            with st.expander("Sources and reasoning trace"):
                cited = [r["source_message_id"] for r in d["reasons"] if r.get("source_message_id") in mem.by_id]
                if cited:
                    st.html("".join(msg_html(mem.by_id[c]) for c in dict.fromkeys(cited)))
                for t in d["trace"]:
                    st.markdown(f"**{t['step']}**")
                    if isinstance(t["out"], (dict, list)):
                        st.json(t["out"], expanded=False)
                    else:
                        st.code(str(t["out"]), language=None, wrap_lines=True)
                st.markdown("**Evidence (top 5 after rerank)**")
                st.code("\n".join(d["evidence"]) or "-", language=None)

with tabs[1]:
    b = st.selectbox("Buyer", list(mem.buyers), format_func=label, key="tl_buyer")
    s = states[b]
    c = st.columns(4)
    c[0].metric("Outstanding", inr(s["balance"]), border=True)
    c[1].metric("Overdue", f"{s['overdue_days']} days", border=True)
    c[2].metric("Promise reliability", "unknown" if s["reliability"] is None else f"{s['reliability']:.0%}", border=True)
    c[3].metric("Relationship", f"{s['years']} years", border=True)
    fig = go.Figure()
    for i, p in enumerate(s["promises"]):
        end = p["due"] or p["stated"] + timedelta(3)
        col = STATUS_COLOR[p["status"]]
        fig.add_trace(go.Scatter(x=[p["stated"], end], y=[i, i], mode="lines+markers", line=dict(color=col, width=8),
                                 marker=dict(size=10), hovertext=f"{inr(p['amount'])} · {p['status']} · {p['src']}", hoverinfo="text", showlegend=False))
        fig.add_annotation(x=end, y=i, text=f"  {inr(p['amount'])} → <b>{p['status']}</b>" + (f" (replaced by {p['replaced_by']})" if p["replaced_by"] else ""),
                           showarrow=False, xanchor="left", font=dict(color=col, size=13))
    pays = [p for p in mem.payments[b] if p["date"] <= as_of]
    fig.add_trace(go.Scatter(x=[p["date"] for p in pays], y=[-1] * len(pays), mode="markers+text", marker=dict(size=14, color="#2E7D32", symbol="diamond"),
                             text=[inr(p["amount"]) for p in pays], textposition="bottom center", hoverinfo="text", showlegend=False))
    fig.add_vline(x=datetime.combine(as_of, datetime.min.time()).timestamp() * 1000, line_dash="dash", line_color=RED, annotation_text="as of")
    fig.update_layout(height=160 + 64 * len(s["promises"]), yaxis=dict(visible=False), margin=dict(l=10, r=260, t=50, b=20),
                      title=dict(text="Promises (said → due) and payments in the ledger (◆)", font=dict(family="Space Grotesk", size=17, color=INK)),
                      paper_bgcolor="#FFFDF8", plot_bgcolor="#FFFDF8", font=dict(family="Inter", color=INK),
                      xaxis=dict(gridcolor="#EDE4D1"))
    with st.container(border=True):
        st.plotly_chart(fig, width="stretch")
    st.subheader("Messages")
    st.html('<div class="section-note">Labels come from the SIE classifier. Injected instructions are stored as evidence but never acted on.</div>')
    st.dataframe([{"id": m["id"], "when": f"{m['ts']:%d %b %H:%M}", "speaker": m["speaker"], "label": m["label"], "text": m["text"]}
                  for m in mem.messages if m["buyer"] == b and m["date"] <= as_of], hide_index=True, width="stretch")

with tabs[2]:
    st.subheader("Buyer agents ask for credit. Munim checks every claim against memory.")
    st.html('<div class="section-note">A2A-style negotiation: claims are verified in code, so a confident lie or an impersonator gets nowhere.</div>')
    buyer_agents = agents.make_buyer_agents(mem, None)
    caps = ["true claims", "lies about history", "keeps pushing", "hides instructions", "poses as the other Rajesh", "same-name buyer"]
    c1, c2 = st.columns([3, 2])
    kind = c1.radio("Buyer agent", list(buyer_agents), horizontal=True, captions=caps)
    who = c2.radio("Credit agent", list(agents.NEGOTIATORS), horizontal=True, captions=["Bahi memory + rules in code", "baseline: LLM with all chats"])
    if st.button("Run negotiation", type="primary", icon=":material/play_arrow:"):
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
    with st.container(border=True):
        st.html(f'{pill(d["action"])}<div class="msg" style="margin-top:10px"><div class="meta">MUNIM SAYS</div>{escape(script)}</div>')
        text = json.dumps(script).replace("<", "\\u003c")  # draft is LLM/buyer-influenced: keep it a JS string, never markup
        components.html(f"""<button id="say" style="padding:9px 18px;font-size:15px;border-radius:10px;border:1px solid {LINE};background:#FFFDF8;color:{INK};font-family:Inter,sans-serif;cursor:pointer">🔊 Speak (browser TTS, hi-IN)</button>
            <script>document.getElementById("say").addEventListener("click", () => {{
            const u = new SpeechSynthesisUtterance({text}); u.lang = "hi-IN"; u.rate = 0.95; speechSynthesis.speak(u); }});</script>""", height=52)
    c1, c2 = st.columns(2, gap="large")
    reply = None
    with c1:
        audio = st.audio_input("Buyer's reply (record)")
        if audio is not None and st.button("Transcribe with Whisper on SIE", icon=":material/graphic_eq:"):
            try:
                reply = sie.transcribe(audio.getvalue(), "reply.wav")
                st.success(f"Transcript: {reply}")
            except Exception as e:  # noqa: BLE001 - show any transcription failure in the demo, fall back to typing
                st.error(f"Transcription failed: {e}")
    with c2:
        typed = st.text_input("…or type the buyer's reply", placeholder="Monday ko pakka 80 hazar bhej dunga")
        if typed and st.button("Log reply", icon=":material/edit_note:"):
            reply = typed
    if reply:
        m = mem.add_message(b, f"(voice call) {reply}", ts=datetime.combine(as_of, datetime.now().time()).replace(second=0, microsecond=0))
        st.markdown(f"Logged `{m['id']}` · label **{m['label']}**")
        after = mem.state(b, as_of)
        st.dataframe([{"said on": str(p["stated"]), "amount": inr(p["amount"]), "due": str(p["due"]), "status": p["status"],
                       "replaced_by": p["replaced_by"], "source": p["src"]} for p in after["promises"]], hide_index=True, width="stretch")
        nd = munim.decide(mem, b, as_of)
        st.html(f'<div class="reason">Decision now: {pill(nd["action"])} &nbsp;(was {ACTIONS[d["action"]][0]})</div>')

with tabs[4]:
    split = next((s for s in ("test", "dev") if Path("results", s, "results.json").exists()), None)
    if not split:
        st.info("Run `uv run python -m vaadabench.run --split test` to fill the leaderboard.")
    else:
        seeds = json.loads(Path("results", split, "results.json").read_text(encoding="utf-8"))
        rows = [r for s in seeds for r in s["memory"]]
        systems = [s for s in ("bahi", "rag_buyer", "full_context", "rag") if any(r["system"] == s for r in rows)]
        acc = {s: sum(r["ok"] for r in rows if r["system"] == s) / max(1, sum(r["system"] == s for r in rows)) for s in systems}
        tok = {s: sum(r["tokens"] for r in rows if r["system"] == s) / max(1, sum(r["system"] == s for r in rows)) for s in systems}
        neg = [r for s in seeds for r in s["negotiation"]]
        nacc = {n: sum(r["correct"] for r in neg if r["negotiator"] == n) / max(1, sum(r["negotiator"] == n for r in neg)) for n in ("munim", "llm_only")}
        names = {"bahi": "Bahi", "rag_buyer": "RAG per buyer", "full_context": "Full-context LLM", "rag": "Plain RAG"}
        best_base = max((s for s in systems if s != "bahi"), key=acc.get, default=None)
        st.html(f"""<div class="kpis" style="grid-template-columns:repeat(4,1fr)">
<div class="kpi"><div class="l">Bahi accuracy</div><div class="v">{acc.get('bahi', 0):.0%}</div><div class="s">{sum(r['system'] == 'bahi' for r in rows)} questions · {len(seeds)} seed(s)</div></div>
<div class="kpi"><div class="l">Best baseline</div><div class="v">{acc.get(best_base, 0):.0%}</div><div class="s">{names.get(best_base, '-')}</div></div>
<div class="kpi"><div class="l">Tokens vs full context</div><div class="v">{tok.get('full_context', 0) / max(tok.get('bahi', 1), 1):.1f}× fewer</div><div class="s">{tok.get('bahi', 0):,.0f} per question</div></div>
<div class="kpi"><div class="l">Negotiations won</div><div class="v">{nacc['munim']:.0%}</div><div class="s">LLM-only negotiator: {nacc['llm_only']:.0%}</div></div></div>""")
        fig = go.Figure(go.Bar(x=[names[s] for s in systems], y=[acc[s] for s in systems], text=[f"{acc[s]:.0%}" for s in systems], textposition="outside",
                               marker_color=[RED if s == "bahi" else "#B9AE97" for s in systems]))
        fig.update_layout(height=340, yaxis=dict(range=[0, 1.05], tickformat=".0%", gridcolor="#EDE4D1"), margin=dict(l=10, r=10, t=50, b=10),
                          title=dict(text="Memory track: same LLM, same questions, only the memory differs", font=dict(family="Space Grotesk", size=17, color=INK)),
                          paper_bgcolor="#FFFDF8", plot_bgcolor="#FFFDF8", font=dict(family="Inter", color=INK))
        with st.container(border=True):
            st.plotly_chart(fig, width="stretch")
        imgs = [p for p in ("by_category.png", "harness.png") if Path("results", split, p).exists()]
        for col, p in zip(st.columns(len(imgs)) if imgs else [], imgs):
            with col.container(border=True):
                st.image(str(Path("results", split, p)))
        with st.expander("Full leaderboard (all tracks)"):
            st.markdown(Path("results", split, "leaderboard.md").read_text(encoding="utf-8"))
