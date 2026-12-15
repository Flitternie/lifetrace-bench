"""Export a build as the LifeTrace benchmark: the 50 H-storyline tasks and the full record timeline.

One copy of the records, split by app, with each app's metadata flattened into columns; questions and answers in separate
files; the cast as ground truth for analysis.
"""
from __future__ import annotations

import json
import shutil
from collections import Counter
from pathlib import Path

from .world import ME, PEOPLE

APPS = ["messages", "slack", "email", "calendar", "contacts", "notes", "docs", "browser", "ai_chat", "maps"]
LABELS = ["yes", "yes_if", "not_yet", "no"]
DIFFICULTY = [(4, "easy"), (6, "medium"), (99, "hard")]   # by distinct records behind the pivotal facts
GRAPH_ONLY = [{"key": "rosa_delgado", "name": "Rosa Delgado", "display": "Grandma", "aliases": ["Grandma", "Rosa"],
               "layer": "family", "rel": "Alex's grandmother (Mom's mom), lives in Walnut Creek"}]


def jsonl(path: Path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def export(build_dir: Path, out: Path) -> dict:
    for p in ("data", "world"):
        shutil.rmtree(out / p, ignore_errors=True)
    (out / "data").mkdir(parents=True)
    (out / "world").mkdir()

    recs = [json.loads(l) for l in (build_dir / "world" / "records.jsonl").read_text().splitlines() if l.strip()]
    by_id = {r["id"]: r for r in recs}
    counts = {}
    for app in APPS:
        rows = [{"id": r["id"], "app": r["app"], "observed_at": r["observed_at"], "text": r["text"], **r["meta"]}
                for r in recs if r["app"] == app]
        rows.sort(key=lambda r: (r["observed_at"], r["id"]))
        jsonl(out / "data" / f"{app}.jsonl", rows)
        counts[app] = len(rows)
    assert sum(counts.values()) == len(recs)

    splits = json.loads((build_dir / "splits.json").read_text())
    tasks, answers = [], []
    for c in [c for c in splits["base"] if c[0] == "H"]:
        g = json.loads((build_dir / "gold" / f"{c}.json").read_text())
        q = json.loads((build_dir / "query" / f"{c}.json").read_text())
        tid = g["task_id"]
        facts = [{"key": k, "claim": f["claim"], "app": f["app"], "support": f["support"], "pivotal": k in g["pivotal"]}
                 for k, f in g["facts"].items()]
        for f in facts:
            assert f["app"] in APPS and f["support"] and all(s in by_id for s in f["support"]), (c, f)
        assert all(any(by_id[s]["observed_at"] <= q["asked_at"] for s in f["support"]) for f in facts if f["pivotal"]), c
        n = len({s for f in facts if f["pivotal"] for s in f["support"]})
        split = "test" if g["episode"] >= 3 else "learn"
        tasks.append({"task_id": tid, "storyline": g["family"], "episode": g["episode"], "split": split,
                      "asked_at": q["asked_at"], "question": q["question"]})
        answers.append({"task_id": tid, "labels": [l for l in LABELS if l in g["labels"]], "pivotal": g["pivotal"],
                        "facts": facts, "superseded": g["superseded"], "distractors": g["distractors"], "future": g["future"],
                        "decision": g["gold"]["decision"], "milestones": g["gold"]["milestones"],
                        "minefields": g["gold"]["minefields"], "must_check": g["gold"]["must_check"],
                        "tags": g.get("types", []), "pivotal_records": n,
                        "difficulty": next(name for top, name in DIFFICULTY if n <= top)})
    order = sorted(range(len(tasks)), key=lambda i: (tasks[i]["asked_at"], tasks[i]["task_id"]))
    tasks, answers = [tasks[i] for i in order], [answers[i] for i in order]
    jsonl(out / "tasks.jsonl", tasks)
    jsonl(out / "answers.jsonl", answers)
    (out / "splits.json").write_text(json.dumps({s: [t["task_id"] for t in tasks if t["split"] == s] for s in ("learn", "test")}, indent=1) + "\n")

    owner = {"name": ME["name"], "phone": ME["phone"], "emails": [ME["email"], "alexr.oak@mailbox.example", ME["personal_email"]],
             "slack": ME["slack"], "about": ME["bio"].split(";")[0] + "; lives in Oakland"}
    (out / "data" / "owner.json").write_text(json.dumps(owner, indent=1) + "\n")
    keep = ("key", "name", "display", "aliases", "layer", "rel", "phone", "email", "slack", "team")
    cast = [{k: p[k] for k in keep if p.get(k)} for p in PEOPLE] + GRAPH_ONLY
    (out / "world" / "cast.json").write_text(json.dumps(cast, indent=1, ensure_ascii=False) + "\n")
    summary = {"records": len(recs), "tasks": dict(Counter(t["split"] for t in tasks))}
    print(f"[export] {summary['records']} records, tasks {summary['tasks']} -> {out}")
    return summary
