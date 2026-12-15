"""Find background records that state or imply a storyline's hidden fact, so the build can drop them.

Candidates: the 40 background records most similar to each hidden fact (local TF-IDF); an LLM checker decides.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import numpy as np

from .local_emb import LocalEmbedder

HIDDEN = [
    "Kai gets migraines or bad headaches from flashing or strobe lights and avoids such places",
    "Alex avoids driving after dark or late at night (since a car accident)",
    "Alex and Kai talk before any big purchase (over about $200)",
    "Luz has stopped eating meat, dairy or other animal products",
    "Grandma has been told to avoid sugar or sweets (blood sugar / A1C)",
    "Alex owes Ben for covering on-call shifts and wants to return the favor",
    "Kai is allergic to shellfish",
    "Alex has a shoulder injury and cannot climb or lift heavy things",
    "Alex tutors on Wednesday evenings",
    "Alex's passport is being renewed and Alex cannot travel abroad",
    "Alex has very little PTO / vacation left this year",
    "Alex is avoiding Marcus after a falling-out",
    "Alex needs employer/legal approval for paid side work in payments or fintech",
    "Alex's mom had knee surgery and has trouble with stairs",
    "Jordan has stopped drinking alcohol",
    "Alex is working toward a promotion and needs cross-team work outside payments",
    "Alex can't swim or avoids deep water",
]
CHECK = """You check synthetic background records for leaks of a hidden fact. Return JSON {"ids": ["<ids of records that
state or clearly imply the fact about these specific people>"]}. A record that is merely on a similar topic, or about
someone else, does not count."""


async def find_leaks(build_dir: Path, llm) -> dict[str, list[dict]]:
    recs = [json.loads(l) for l in (build_dir / "world" / "records.jsonl").read_text().splitlines()]
    ann = json.loads((build_dir / "world" / "annotations.json").read_text())
    bg = [r for r in recs if not ann.get(r["id"], {}).get("_task") and r["app"] in ("messages", "slack", "email", "notes", "ai_chat")]
    emb = LocalEmbedder([r["text"][:1000] for r in bg])
    V = np.array(await emb.embed([r["text"][:1000] for r in bg]), dtype=np.float32)
    V /= np.linalg.norm(V, axis=1, keepdims=True)
    H = np.array(await emb.embed(HIDDEN), dtype=np.float32)
    H /= np.linalg.norm(H, axis=1, keepdims=True)

    async def one(i, fact):
        top = np.argsort(-(V @ H[i]))[:40]
        hits = []
        for j in range(0, 40, 20):
            body = "\n".join(f"[{bg[k]['id']}] {bg[k]['observed_at'][:10]}: {bg[k]['text'][:300]}" for k in top[j:j + 20])
            out, _ = await llm.json_call(CHECK, f"Hidden fact (owner is Alex Rivera; Kai is Alex's partner; Luz is Alex's sister):\n{fact}\n\nRecords:\n{body}")
            hits += [x for x in out.get("ids", []) if any(x == bg[k]["id"] for k in top)]
        return fact, hits
    res = await asyncio.gather(*(one(i, f) for i, f in enumerate(HIDDEN)))
    by_id = {r["id"]: r for r in bg}
    return {f: [{"id": h, "text": by_id[h]["text"][:160]} for h in hits] for f, hits in res}
