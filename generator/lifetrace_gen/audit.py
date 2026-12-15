"""Deterministic checks on a built world (no LLM): structure, slot coverage, regex leakage of hidden facts, calendar
collisions, and whether format alone tells planted records from background. Writes <build>/audit.md and audit.json.

Every planted chat message was already checked by an LLM during rendering (render.Renderer._verify).
"""
from __future__ import annotations

import json
import math
import re
import statistics as st
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

from .build import active_tasks, load_specs
from .plots import FORBIDDEN, SESSIONS
from .world import ASKED_AT

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def structural(recs, ann):
    out = {"by_app": dict(Counter(r["app"] for r in recs)), "future_records": [r["id"] for r in recs if r["observed_at"] > ASKED_AT]}
    out["future_untagged"] = [i for i in out["future_records"] if "_task" not in ann.get(i, {})]
    lens = defaultdict(list)
    for r in recs:
        if r["app"] in ("messages", "slack"):
            lens[r["app"]].append(len(r["text"].split(": ", 1)[-1].split()))
    out["words_per_msg"] = {a: {"median": st.median(v), "p90": sorted(v)[int(.9 * len(v))], "max": max(v)} for a, v in lens.items()}
    sess = defaultdict(list)
    for r in recs:
        if r["app"] in ("messages", "slack") and ann.get(r["id"], {}).get("_session"):
            sess[ann[r["id"]]["_session"]].append(datetime.fromisoformat(r["observed_at"]))
    gaps = [(b - a).total_seconds() for ts in sess.values() for a, b in zip(sorted(ts), sorted(ts)[1:])]
    out["reply_gap_s"] = {"median": st.median(gaps), "p90": sorted(gaps)[int(.9 * len(gaps))]} if gaps else {}
    return out


def leakage(recs, ann):
    return [{"id": r["id"], "pattern": pat, "text": r["text"][:160]} for r in recs if not ann.get(r["id"], {}).get("_task")
            for pat in FORBIDDEN if re.search(pat, r["text"].lower())]


def calendar_collisions(recs, ann, tasks):
    named = {}
    for t in tasks:
        text = " ".join([t["question"]] + [f["claim"] for f in t.get("facts", [])])
        for mon, day in re.findall(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2})\b", text):
            named.setdefault(f"{2027 if mon == 'Jan' else 2026}-{MONTHS[mon.lower()]:02d}-{int(day):02d}", set()).add(t["id"])
    return [{"id": r["id"], "start": r["meta"].get("start"), "title": r["meta"].get("title"), "tasks": sorted(named[day])}
            for r in recs if r["app"] == "calendar" and not ann.get(r["id"], {}).get("_task") and not r["meta"].get("rrule")
            and (day := (r["meta"].get("start") or "")[:10]) in named]


def format_probe(recs, ann, folds=5):
    """Logistic regression on format features (timestamp, length, line breaks); AUC near 0.5 means format is no tell."""
    pl_apps = Counter(r["app"] for r in recs if ann.get(r["id"], {}).get("_task"))
    apps = sorted(a for a, n in pl_apps.items() if n >= 5)
    recs = [r for r in recs if r["app"] in apps]
    X, y = [], []
    for r in recs:
        at, t = r["observed_at"], r["text"]
        X.append([float(v) for v in (at.endswith(":00"), len(at) == 16, math.log1p(len(t)), math.log1p(len(t.split())),
                                     "|" in t.split("\n")[0], t.count("\n") / 10, int(at[11:13]) / 24, any(c.isdigit() for c in t[:80]))])
        y.append(1.0 if ann.get(r["id"], {}).get("_task") else 0.0)
    X, y = np.array(X), np.array(y)
    X = np.hstack([(X - X.mean(0)) / (X.std(0) + 1e-9), np.ones((len(X), 1))])
    idx = np.random.default_rng(0).permutation(len(X))
    scores = np.zeros(len(X))
    with np.errstate(all="ignore"):   # some BLAS builds warn spuriously on these small matmuls
        return _probe(X, y, idx, scores, folds)


def _probe(X, y, idx, scores, folds):
    for k in range(folds):
        te = idx[k::folds]
        tr = np.setdiff1d(idx, te)
        w, pos = np.zeros(X.shape[1]), y[tr].mean()
        sw = np.where(y[tr] == 1, 0.5 / max(pos, 1e-9), 0.5 / max(1 - pos, 1e-9))
        for _ in range(400):
            p = 1 / (1 + np.exp(-X[tr] @ w))
            w -= 0.5 * (X[tr].T @ ((p - y[tr]) * sw)) / len(tr) + 1e-3 * w
        scores[te] = X[te] @ w
    ranks = np.empty(len(scores))
    ranks[np.argsort(scores)] = np.arange(1, len(scores) + 1)
    n1, n0 = y.sum(), len(y) - y.sum()
    return {"auc": round(float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / max(1, n1 * n0)), 3), "planted": int(n1), "background": int(n0)}


def evidence_timing(build_dir: Path, by_id):
    """Every pivotal fact needs at least one support record visible when the question is asked."""
    bad = []
    for f in sorted((build_dir / "gold").glob("*-base.json")):
        g = json.loads(f.read_text())
        for k in g.get("pivotal") or []:
            if k in g["facts"] and not any(by_id[s]["observed_at"] <= g["asked_at"] for s in g["facts"][k]["support"] if s in by_id):
                bad.append(f"{g['case_id']}.{k}")
    return bad


def audit(build_dir: Path) -> dict:
    recs = [json.loads(l) for l in (build_dir / "world" / "records.jsonl").read_text().splitlines()]
    ann = json.loads((build_dir / "world" / "annotations.json").read_text())
    tasks = active_tasks(load_specs())
    expected = {sl["id"] for s in SESSIONS if s["task"] in {t["id"] for t in tasks} for sl in s["slots"]}
    seen = Counter(sl for a in ann.values() for sl in a.get("_slots", []))
    rep = {"structural": structural(recs, ann), "slots_missing": sorted(expected - set(seen)),
           "slots_duplicated": sorted(s for s, c in seen.items() if c > 1), "leakage": leakage(recs, ann),
           "calendar_collisions": calendar_collisions(recs, ann, tasks), "format_probe": format_probe(recs, ann),
           "pivotal_not_visible": evidence_timing(build_dir, {r["id"]: r for r in recs})}
    (build_dir / "audit.json").write_text(json.dumps(rep, indent=1))
    s = rep["structural"]
    L = ["# Audit", f"Records by app: {s['by_app']}", f"Future records: {len(s['future_records'])} (untagged: {len(s['future_untagged'])})",
         f"Words per message: {s['words_per_msg']}", f"Reply gap (s): {s['reply_gap_s']}",
         f"\n## Slots\nmissing: {rep['slots_missing']}; duplicated: {rep['slots_duplicated']}",
         f"\n## Pivotal facts with no evidence before the question\n{rep['pivotal_not_visible'] or 'none'}",
         f"\n## Regex leakage candidates in background ({len(rep['leakage'])}; review by hand, most are topic overlaps)"]
    L += [f"- `{h['id']}` /{h['pattern']}/ {h['text']!r}" for h in rep["leakage"][:30]]
    L += [f"\n## Calendar same-day collisions ({len(rep['calendar_collisions'])})"]
    L += [f"- `{c['id']}` {c['start']} {c['title']} — tasks {c['tasks']}" for c in rep["calendar_collisions"]]
    fp = rep["format_probe"]
    L += [f"\n## Planted vs background by format\nAUC {fp['auc']} on {fp['planted']} planted / {fp['background']} background (0.5 = no tell)"]
    (build_dir / "audit.md").write_text("\n".join(L) + "\n")
    print(f"[audit] slots missing {len(rep['slots_missing'])}, pivotal not visible {len(rep['pivotal_not_visible'])}, "
          f"format AUC {fp['auc']}; see {build_dir / 'audit.md'}")
    return rep
