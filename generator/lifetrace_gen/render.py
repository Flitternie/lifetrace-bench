"""Rendering: one LLM call per session -> messages; timestamps and record formatting by code.

Rendered sessions are cached by a hash of the prompt, so re-running or growing the window reuses text.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
from datetime import datetime, timedelta
from pathlib import Path

from .world import BY_KEY, GROUPS, ME, SLACK_CHANNELS, rng_for, stable_id
from .world_facts import AVOID_EXTRA, facts_for

SYSTEM = """You write realistic message logs for a synthetic test world (fictional people). Output JSON only.
Write like real people, not like an assistant: short messages, fragments, no restating of context, inside references,
occasional typos if the style allows, people answer late or partially, threads can end unresolved.
Real logs are full of small concrete logistics (times, places, prices, "tmrw at 6?", links, quick yes/no plans); include
them naturally, but never multi-day travel and never any date between Nov 9 and Nov 23 unless a required slot asks for it.
Vary endings: most threads just stop; avoid polished closing jokes.
Emails look like real email: greeting, some filler or a second topic, signature; facts can be buried mid-paragraph.
Each required slot must be carried by exactly one message, tagged with its slot id; all other messages have slot null.
People never introduce themselves or restate who they are in an existing thread; slot facts should arrive the way people
actually mention them (in passing, mid-conversation), not as announcements."""

KIND_DESC = {"dm": "iMessage 1:1 conversation", "group": "iMessage group chat", "slack_channel": "Slack channel",
             "slack_dm": "Slack direct message", "email": "a single email", "ai_chat": "a chat with an AI assistant app"}
AVOID = ("Seattle, on-call swaps, Alex's cat Miso or cat-sitting, apartments/leases/deposits/pets, gifts for Mom, "
         "design reviews, the team offsite, dentists, Ethiopian food")
VERIFY_VERSION = "v2"
VERIFY_SYS = """You verify synthetic test data. Does the message, read on its own (plus the earlier context if given),
state every part of the required fact? Speaker and addressee are known from app metadata, so the message need not name
them; pronouns, "you", "that weekend" referring to the earlier context are fine. Minor paraphrase is fine; missing content
is not. Also check the phrasing constraint.
Return JSON: {"conveys": true|false, "phrasing_ok": true|false, "note": "<what is missing, if anything>"}"""
GAP = {"dm": (90, 1.3), "group": (70, 1.3), "slack_channel": (150, 1.2), "slack_dm": (120, 1.2), "email": (3000, 1.0),
       "ai_chat": (40, .5)}


def participants(s: dict) -> list[str]:
    if s["participants"]:
        return s["participants"]
    if s["kind"] == "group":
        return ["me"] + GROUPS[s["thread"]]["members"]
    members = SLACK_CHANNELS[s["thread"]]["members"]
    r = rng_for(s["sid"], "speakers")
    must = [sl["speaker"] for sl in s["slots"] if sl["speaker"] != "me"]
    extra = [m for m in r.sample(members, min(len(members), 3)) if m not in must]
    return ["me"] + must + extra[: max(0, 3 - len(must))]


def person_line(k: str) -> str:
    if k == "me":
        return f'- "me": {ME["name"]} (the user) — {ME["bio"]}'
    p = BY_KEY[k]
    return f'- "{k}": {p["name"]} — {p["rel"]}; style: {p["style"]}'


def build_prompt(s: dict) -> str:
    start = datetime.fromisoformat(s["start"])
    where = KIND_DESC[s["kind"]]
    if s["kind"] == "group":
        where += f' named "{GROUPS[s["thread"]]["name"]}"'
    if s["kind"] == "slack_channel":
        where += f' #{s["thread"]} at Lumen (a payments company)'
    lines = [f"Medium: {where}", f"When: {start.strftime('%A %b %-d %Y, around %H:%M')}", "Participants (use these keys as speaker):"]
    lines += [person_line(k) for k in participants(s)]
    if s["kind"] == "ai_chat":
        lines.append('- "assistant": the AI assistant (helpful, structured, but keep answers under 120 words)')
    lines += [f"Topic: {s['topic']}", f"Length: about {s['n_msgs']} messages" if s["kind"] != "email" else "Length: one email, 40-140 words"]
    if s["slots"]:
        lines.append("Required slots (each in exactly one message by that speaker; paraphrase naturally, keep every fact):")
        for sl in s["slots"]:
            lines.append(f'- id "{sl["id"]}", speaker "{sl["speaker"]}": {sl["say"]}' + (f' [{sl["phrasing"]}]' if sl["phrasing"] else ""))
        lines.append("Order the messages so that slots appear in the order listed.")
    if s.get("task"):
        lines.append(f"Never mention (unless a required slot or the topic needs it): {AVOID}.")
    else:   # background: stay consistent with the world's standing facts without bringing them up (world v4)
        lines.append(f"Never mention: {AVOID}, {AVOID_EXTRA}.")
        facts = facts_for(s["start"][:10])
        if facts:
            lines.append("Facts about Alex's life at this time (never contradict them and do not bring them up):")
            lines += [f"- {f}" for f in facts]
    for m in s["must_not"]:
        lines.append(f"Constraint: {m}")
    if s["kind"] == "email":
        lines.append('Output: {"messages":[{"speaker":"<key>","subject":"...","text":"<body, may include greeting/sign-off>","slot":null}]}')
    elif s["kind"] == "ai_chat":
        lines.append('Output: {"title":"<short chat title>","messages":[{"speaker":"me|assistant","text":"...","slot":null}]}')
    else:
        lines.append('Output: {"messages":[{"speaker":"<key>","text":"...","slot":null}]}')
    return "\n".join(lines)


class Renderer:
    def __init__(self, llm, cache_path: Path, concurrency: int = 8):
        self.llm, self.cache_path = llm, cache_path
        self.cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
        self.sem = asyncio.Semaphore(concurrency)
        self.calls = 0

    def save(self):
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self.cache))

    async def render(self, s: dict) -> dict:
        prompt = build_prompt(s)
        key = hashlib.sha1((prompt + VERIFY_VERSION).encode()).hexdigest()
        if key in self.cache:
            return self.cache[key]
        async with self.sem:
            out, feedback, last_err = None, "", None
            for attempt in range(4):
                try:
                    out, _ = await self.llm.json_call(SYSTEM, prompt + feedback, role="data", tag="gen2_render", branch=s["sid"])
                except Exception as ex:   # a failed CLI/API call counts as an invalid attempt
                    out, feedback, last_err = {}, f"\n\nPrevious attempt failed ({str(ex)[:80]}); return valid JSON.", ex
                    continue
                self.calls += 1
                if not self._ok(s, out):
                    feedback = "\n\nPrevious attempt was invalid: every slot id must tag exactly one message."
                    continue
                bad = await self._verify(s, out)
                if not bad:
                    break
                feedback = "\n\nPrevious attempt failed verification; fix these (the tagged message itself must state the whole fact):\n" + \
                           "\n".join(f"- {b}" for b in bad)
            else:
                if not (out or {}).get("messages"):   # every attempt failed outright (bad key, no access, ...): stop the run
                    raise RuntimeError(f"rendering {s['sid']} failed: {last_err!r}")
                out = dict(out, _verify_failed=True)
        self.cache[key] = out
        return out

    async def _verify(self, s, out) -> list[str]:
        """L5 check: each slot message (plus earlier context only for context-dependent slots) states its fact."""
        msgs = out["messages"]
        jobs = []
        for i, m in enumerate(msgs):
            sl = next((x for x in s["slots"] if x["id"] == m.get("slot")), None)
            if not sl:
                continue
            ctx = "\n".join(f"{x['speaker']}: {x['text']}" for x in msgs[:i]) if sl.get("ctx") else "(none)"
            u = (f"Required fact: {sl['say']}\nPhrasing constraint: {sl['phrasing'] or 'none'}\n"
                 f"Earlier context: {ctx}\nMessage by {m['speaker']}: {m.get('subject', '')} {m['text']}")
            jobs.append((sl["id"], u))
        res = await asyncio.gather(*(self.llm.json_call(VERIFY_SYS, u, role="data", tag="gen2_verify", branch=sid) for sid, u in jobs),
                                   return_exceptions=True)
        res = [x if not isinstance(x, BaseException) else ({"conveys": False, "note": "verifier call failed"}, None) for x in res]
        return [f"{sid}: {o.get('note', '')}" for (sid, _), (o, _) in zip(jobs, res)
                if not (o.get("conveys") and o.get("phrasing_ok", True))]

    @staticmethod
    def _ok(s, out) -> bool:
        msgs = out.get("messages") if isinstance(out, dict) else None
        if not msgs:
            return False
        tags = [m.get("slot") for m in msgs if m.get("slot")]
        return sorted(tags) == sorted(sl["id"] for sl in s["slots"])


def _times(s: dict, n: int, slot_idx: dict[int, str]) -> list[datetime]:
    """Place slot messages at their exact `at`; fill others with log-normal gaps (forward/backward) or interpolation."""
    r = rng_for(s["sid"], "times")
    med, sig = GAP[s["kind"]]
    gap = lambda: timedelta(seconds=min(med * math.exp(r.gauss(0, sig)), med * 30))
    fixed = {i: datetime.fromisoformat(at) for i, at in slot_idx.items()}
    t = [None] * n
    for i, v in fixed.items():
        t[i] = v
    if not fixed:
        t[0] = datetime.fromisoformat(s["start"])
    anchors = sorted(i for i in range(n) if t[i])
    for i in range(anchors[0] - 1, -1, -1):
        t[i] = t[i + 1] - gap()
    for a, b in zip(anchors, anchors[1:]):
        for i in range(a + 1, b):
            t[i] = t[a] + (t[b] - t[a]) * (i - a) / (b - a)
    for i in range(anchors[-1] + 1, n):
        t[i] = t[i - 1] + gap()
    return t


def _disp(k):
    return "Me" if k == "me" else BY_KEY[k]["display"]


def to_records(s: dict, out: dict) -> list[dict]:
    msgs = out["messages"]
    parts = set(participants(s)) | {"assistant"}
    for m in msgs:
        if m.get("speaker") not in parts:
            m["speaker"] = next(p for p in participants(s) if p != "me") if s["kind"] != "ai_chat" else "assistant"
    slot_at = {sl["id"]: sl["at"] for sl in s["slots"]}
    idx = {i: slot_at[m["slot"]] for i, m in enumerate(msgs) if m.get("slot") in slot_at}
    times = _times(s, len(msgs), idx)
    base = {"_session": s["sid"]}
    if s.get("task"):
        base["_task"] = s["task"]
    if s.get("cf"):
        base["_cf"] = s["cf"]
    k = s["kind"]
    if k == "ai_chat":
        body = "\n".join(f"{'Me' if m['speaker'] == 'me' else 'Assistant'}: {m['text']}" for m in msgs)
        return [{"id": stable_id("ai", s["sid"]), "app": "ai_chat", "observed_at": times[0].strftime("%Y-%m-%dT%H:%M"),
                 "text": f"AI chat: {out.get('title', s['topic'])}\n\n{body}",
                 "meta": {"title": out.get("title", ""), "conversation": s["sid"]},
                 "_slots": [m["slot"] for m in msgs if m.get("slot")], **base}]
    recs = []
    for i, (m, t) in enumerate(zip(msgs, times)):
        sp = m["speaker"]
        p = ME if sp == "me" else BY_KEY[sp]
        if k == "dm":
            other = BY_KEY[s["thread"]]
            text = f"{_disp(sp)}: {m['text']}"
            meta = {"thread": other["phone"], "from": "me" if sp == "me" else p["phone"],
                    "to": other["phone"] if sp == "me" else "me"}
            app = "messages"
        elif k == "group":
            g = GROUPS[s["thread"]]
            text = f"[{g['name']}] {_disp(sp)}: {m['text']}"
            meta = {"thread": f"group:{s['thread']}", "group": g["name"], "from": "me" if sp == "me" else p["phone"]}
            app = "messages"
        elif k in ("slack_channel", "slack_dm"):
            ch = f"#{s['thread']}" if k == "slack_channel" else f"DM with {BY_KEY[s['thread']]['name']}"
            text = f"{ch} · {p['name']}: {m['text']}"
            meta = {"channel": ch, "from": p["slack"]}
            app = "slack"
        else:  # email
            to = [ME if x == "me" else BY_KEY[x] for x in participants(s) if x != sp]
            addr = lambda q: q["email"] if q is not ME else (ME["email"] if any(x is not ME and x.get("slack") for x in to + [p]) else ME["personal_email"])
            text = (f"From: {p['name']} <{addr(p)}>\nTo: {', '.join(addr(q) for q in to)}\n"
                    f"Subject: {m.get('subject', '')}\n\n{m['text']}")
            meta = {"from": addr(p), "to": [addr(q) for q in to], "subject": m.get("subject", ""), "thread": s["thread"]}
            app = "email"
        rec = {"id": stable_id(app[:3], s["sid"], i), "app": app, "observed_at": t.strftime("%Y-%m-%dT%H:%M:%S"),
               "text": text, "meta": meta, **base}
        if m.get("slot"):
            rec["_slots"] = [m["slot"]]
        recs.append(rec)
    return recs
