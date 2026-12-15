"""Score LifeTrace predictions.

A prediction is correct when (1) its decision label is one of the task's accepted labels and (2) every pivotal fact is
backed by a record the prediction cites. A pivotal fact is backed when the prediction cites one of the fact's support
records, or, with --judge, when a judge model confirms that one of the cited records states the fact on its own
(the background sometimes mentions a fact in passing, outside the planted records).

  python eval/score.py predictions.jsonl                 # strict: planted support records only
  python eval/score.py predictions.jsonl --judge claude  # + judge for other cited records (needs ANTHROPIC_API_KEY)
  python eval/score.py predictions.jsonl --root runs/new/lifetrace-bench   # score against a regenerated benchmark

predictions.jsonl, one line per task:
  {"task_id": "H8-E5", "decision_label": "yes_if", "cited": ["mes-8dd7a479", "mes-238094bd"]}
Only ids of records visible at the task's asked_at count as cited.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
JUDGE_SYS = """You check whether records establish a fact. Return JSON {"established": true|false, "record": "<id or null>",
"note": "<short>"}. True only if at least one record, read on its own, states or clearly implies the fact (paraphrase is
fine; a hint that needs other records is not enough)."""


def load_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def load_records(root: Path = HERE) -> dict[str, dict]:
    return {r["id"]: r for f in sorted((root / "data").glob("*.jsonl")) for r in load_jsonl(f)}


def claude_judge(model: str):
    import anthropic
    client = anthropic.Anthropic()

    def judge(claim: str, cited: list[dict]) -> str | None:
        body = "\n".join(f"[{r['id']}] {r['app']} {r['observed_at'][:10]}: {r['text'][:400]}" for r in cited[:25])
        msg = client.messages.create(model=model, max_tokens=300, system=JUDGE_SYS,
                                     messages=[{"role": "user", "content": f"Fact: {claim}\n\nRecords:\n{body}"}])
        text = "".join(b.text for b in msg.content if b.type == "text")
        out, _ = json.JSONDecoder().raw_decode(text[text.index("{"):])
        return out.get("record") if out.get("established") else None
    return judge


def score(pred: dict, task: dict, answer: dict, records: dict, judge=None) -> dict:
    visible = {i for i in pred.get("cited", []) if i in records and records[i]["observed_at"] <= task["asked_at"]}
    label = str(pred.get("decision_label") or "").strip().lower().replace("-", "_")
    facts = {f["key"]: f for f in answer["facts"]}
    hit = {}
    for k in answer["pivotal"]:
        if set(facts[k]["support"]) & visible:
            hit[k] = "planted"
        elif judge and visible:
            rec = judge(facts[k]["claim"], [records[i] for i in sorted(visible)])
            hit[k] = f"judge:{rec}" if rec in visible else None
        else:
            hit[k] = None
    label_ok = label in answer["labels"]
    return {"task_id": task["task_id"], "label": label, "label_ok": label_ok, "pivotal": hit,
            "correct": label_ok and all(hit.values())}


def report(rows: list[dict], tasks: dict, answers: dict) -> dict:
    by = defaultdict(list)
    for r in rows:
        t, a = tasks[r["task_id"]], answers[r["task_id"]]
        by["all " + t["split"]].append(r["correct"])
        if t["split"] == "test":
            by["test " + a["difficulty"]].append(r["correct"])
    return {k: f"{sum(v)}/{len(v)} = {sum(v) / len(v):.0%}" for k, v in sorted(by.items())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("predictions", type=Path)
    ap.add_argument("--judge", choices=["claude"], default=None)
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--out", type=Path, default=None, help="write per-task results as JSONL")
    ap.add_argument("--root", type=Path, default=HERE, help="benchmark directory (default: this repository)")
    a = ap.parse_args()
    records = load_records(a.root)
    tasks = {t["task_id"]: t for t in load_jsonl(a.root / "tasks.jsonl")}
    answers = {x["task_id"]: x for x in load_jsonl(a.root / "answers.jsonl")}
    judge = claude_judge(a.model) if a.judge else None
    rows = [score(p, tasks[p["task_id"]], answers[p["task_id"]], records, judge) for p in load_jsonl(a.predictions)]
    if a.out:
        a.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(json.dumps(report(rows, tasks, answers), indent=1))


if __name__ == "__main__":
    main()
