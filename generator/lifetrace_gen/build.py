"""Build the world and the task cases (base + counterfactual) with gold.

Writes into <out>/build/: world/{records.jsonl,annotations.json}, query/<case>.json, gold/<case>.json, splits.json,
build_report.json. Annotations (slots, sessions, task tags) are for evaluation only and never reach the released data.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

import yaml

from . import plots
from .background import background_day, partner_day, personal_calendar, standing_calendar
from .llm import Replay
from .plots import SESSIONS, SUPPORTS, TEMPLATED, bg_drop
from .render import VERIFY_VERSION, Renderer, build_prompt, to_records
from .world import ASKED_AT, WINDOWS, contact_cards, days, stable_id

ROOT = Path(__file__).resolve().parents[1]
WINDOW = "1m"
OPTIONS = {"W1-trip": {"destination": "Seattle", "options": {
    "A": {"start": "2026-11-13T07:00", "end": "2026-11-15T21:00", "label": "Nov 13-15"},
    "B": {"start": "2026-11-20T07:00", "end": "2026-11-22T21:00", "label": "Nov 20-22"}}}}


def load_specs():
    return yaml.safe_load((ROOT / "specs" / "tasks.yaml").read_text())


def active_tasks(specs):
    return [t for t in specs["tasks"] if t["min_window"] in ("1w", WINDOW)]


def superseded_ids(t, facts, removed_facts):
    """Records of facts that a later fact replaced (only while the superseding fact is present in the variant)."""
    sup = {old: new for old, new in (t.get("superseded") or {}).items() if new not in removed_facts}
    keep = {y for k, v in facts.items() if k not in sup for y in v["support"]}
    return [x for old in sup for x in facts[old]["support"] if x not in keep]


MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def task_dates(tasks) -> set[str]:
    """Dates (YYYY-MM-DD) that any task question or fact names; background personal events must not land on them."""
    out = set()
    for t in tasks:
        text = " ".join([t["question"]] + [f["claim"] for f in t.get("facts", [])])
        for mon, day in re.findall(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2})\b", text):
            out.add(f"{2027 if mon == 'Jan' else 2026}-{MONTHS[mon.lower()]:02d}-{int(day):02d}")
        # ranges like "Nov 25 - Sun Nov 29" or "Nov 25-29": block every day in between
        for m1, d1, m2, d2 in re.findall(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (\d{1,2})\s*[-–]\s*(?:[A-Z][a-z]{2} )?"
                                         r"(?:(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* )?(\d{1,2})\b", text):
            if (m2 or m1) == m1 and int(d1) < int(d2) <= 31:
                for d in range(int(d1), int(d2) + 1):
                    out.add(f"{2027 if m1 == 'Jan' else 2026}-{MONTHS[m1.lower()]:02d}-{d:02d}")
    return out


SUNSET_HOUR = {8: 20, 9: 19, 10: 18, 11: 17, 12: 17}


def night_drive_fix(r: dict):
    """World fact: Alex does not drive after dark from Aug 3 (H3). Background maps trips by car after sunset become transit;
    late parking receipts are dropped. Returns the (possibly edited) record, or None to drop it."""
    if r.get("_task") or r["observed_at"] < "2026-08-03":
        return r
    hour, month = int(r["observed_at"][11:13]), int(r["observed_at"][5:7])
    after_dark = hour >= SUNSET_HOUR.get(month, 18) or hour < 6
    if r["app"] == "maps" and after_dark and "Mode: drive" in r["text"]:
        return {**r, "text": r["text"].replace("Mode: drive", "Mode: transit"),
                "meta": {**r.get("meta", {}), **({"mode": "transit"} if "mode" in r.get("meta", {}) else {})}}
    if r["app"] == "email" and after_dark and "CityParking" in r["text"]:
        return None
    return r


def clean(records: list[dict], blocked_days: set[str] = frozenset()) -> list[dict]:
    """Drop background that contradicts the storylines or leaks them, de-duplicate repeated machine email, and give every
    record a seconds-resolution timestamp (so planted records are not the only ones at :00)."""
    out, last_body = [], {}
    for r in sorted(records, key=lambda r: (r["observed_at"], r["id"])):
        if bg_drop(r):
            continue
        if r["app"] == "calendar" and not r.get("_task") and not r.get("meta", {}).get("rrule") and \
                (r.get("meta", {}).get("start") or "")[:10] in blocked_days:
            continue
        if r["app"] == "email" and r.get("meta", {}).get("kind") == "machine" and not r.get("_task") and not r.get("_slot"):
            body = r["text"].split("\n\n", 1)[-1]
            prev = last_body.get(body)
            if prev and (datetime.fromisoformat(r["observed_at"][:16]) - prev).days < 7:
                continue
            last_body[body] = datetime.fromisoformat(r["observed_at"][:16])
        if night_drive_fix(r) is None:
            continue
        r = night_drive_fix(r)
        at = r["observed_at"]
        if len(at) == 16 or at.endswith(":00"):
            sec = int(hashlib.sha1(r["id"].encode()).hexdigest(), 16) % 60
            r = {**r, "observed_at": f"{at[:16]}:{sec:02d}"}
        out.append(r)
    return out


def in_window(at: str) -> bool:
    lo, hi = WINDOWS[WINDOW]["dense"]
    return lo <= at[:10] <= hi


def plan():
    """Everything the world will contain before rendering: LLM sessions and code-templated records."""
    tasks = active_tasks(load_specs())
    task_ids = {t["id"] for t in tasks}
    sessions = [s for s in SESSIONS if s["task"] in task_ids]
    templated = [r for r in TEMPLATED if r.get("_slot", "").split(".")[0] in task_ids]
    lo, hi = WINDOWS[WINDOW]["dense"]
    for d in days(lo, hi):
        ss, rs = background_day(d, 1.0)
        sessions += ss + partner_day(d, 1.0)
        templated += rs + personal_calendar(d, 1.0)
    templated += standing_calendar() + contact_cards()
    return tasks, sessions, templated


def cache_misses(sessions, cache_path: Path) -> int:
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    return sum(hashlib.sha1((build_prompt(s) + VERIFY_VERSION).encode()).hexdigest() not in cache for s in sessions)


async def build(out: Path, llm, cache_path: Path, drops: set[str] = frozenset()) -> dict:
    plots.BG_DROP_RECORDS.clear()
    plots.BG_DROP_RECORDS.update(drops)
    tasks, sessions, templated = plan()
    if isinstance(llm, Replay):
        miss = cache_misses(sessions, cache_path)
        if miss:
            raise SystemExit(f"replay: {miss} of {len(sessions)} sessions are not in {cache_path}; use an LLM backend")

    renderer = Renderer(llm, cache_path)
    outs = await asyncio.gather(*(renderer.render(s) for s in sessions))
    renderer.save()
    records, failed = [], []
    for s, o in zip(sessions, outs):
        try:
            records += to_records(s, o)
        except Exception as ex:   # keep going; the report lists these
            failed.append({"sid": s["sid"], "error": repr(ex)})
    for r in templated:
        r = dict(r)
        if "_slot" in r:
            r["_slots"] = [r.pop("_slot")]
            r["_task"] = r["_slots"][0].split(".")[0]
        records.append(r)
    records = clean(records, task_dates(tasks))

    # keep the window, persistent state, and planted post-question records (outcomes and leak tests)
    keep = [r for r in records if r.get("_persistent") or (in_window(r["observed_at"]) and r["observed_at"] <= ASKED_AT)
            or (r["observed_at"] > ASKED_AT and r.get("_task"))]
    keep.sort(key=lambda r: (r["observed_at"], r["id"]))
    ids = [r["id"] for r in keep]
    assert len(ids) == len(set(ids)), "duplicate record ids"

    slot_to_rec = {}
    for r in keep:
        for sl in r.get("_slots", []):
            slot_to_rec.setdefault(sl, []).append(r["id"])
    slot_to_rec["contact:sam_lee"] = [stable_id("con", "sam_lee")]
    slot_to_rec["contact:sam_ortiz"] = [stable_id("con", "sam_ortiz")]
    kept = {r["id"] for r in keep}
    for supp in SUPPORTS.values():   # "rec:<id>": a background record that turned out to bear on a task
        for x in supp:
            if x.startswith("rec:") and x[4:] in kept:
                slot_to_rec[x] = [x[4:]]

    def public(r):
        return {k: v for k, v in r.items() if not k.startswith("_")}

    for sub in ("world", "query", "gold"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    base_world = [r for r in keep if not str(r.get("_cf", "")).endswith("+")]
    (out / "world" / "records.jsonl").write_text("".join(json.dumps(public(r)) + "\n" for r in base_world))
    (out / "world" / "annotations.json").write_text(json.dumps(
        {r["id"]: {k: v for k, v in r.items() if k.startswith("_")} for r in keep if any(k.startswith("_") for k in r)}, indent=1))
    # counterfactual-only records (added by a cf variant) are kept aside; a cf case = base world - removed + added
    (out / "world" / "cf_records.jsonl").write_text("".join(json.dumps(public(r)) + "\n" for r in keep if str(r.get("_cf", "")).endswith("+")))

    splits = {"base": [], "cf": []}
    for t in tasks:
        tid = t["id"]
        facts = {}
        for f in t.get("facts", []):
            sid = f"{tid}.{f['id']}"
            supp = SUPPORTS.get(sid, [sid])
            facts[f["id"]] = {"claim": f["claim"], "app": f["app"], "support": [x for s in supp for x in slot_to_rec.get(s, [])],
                              "missing_slots": [s for s in supp if s not in slot_to_rec]}
        tagged = lambda pref: [x for sl, recs in slot_to_rec.items() if sl.startswith(f"{tid}.{pref}") for x in recs]
        # distractor slots are named d<digit>; a fact slot like 'delivery' or 'd1' of a hidden factor family is not a distractor
        distractors = [x for sl, recs in slot_to_rec.items() if re.match(rf"^{re.escape(tid)}\.d\d", sl)
                       and sl.split(".", 1)[1] not in {f["id"] for f in t.get("facts", [])} for x in recs]
        distractors = [x for x in distractors if not any(x in f["support"] for f in facts.values())]
        for variant in ("base", "cf"):
            if variant == "cf" and "counterfactual" not in t:
                continue
            case = f"{tid}-{variant}"
            q = {"question": t["question"], "asked_at": str(t.get("asked_at", ASKED_AT)), "task_id": tid, "case_id": case, **OPTIONS.get(tid, {})}
            (out / "query" / f"{case}.json").write_text(json.dumps(q, indent=2))
            g = {"case_id": case, "task_id": tid, "variant": variant, "types": t["types"],
                 "family": t.get("family"), "episode": t.get("episode"), "asked_at": str(t.get("asked_at", ASKED_AT)),
                 "knobs": t.get("knobs", {}), "facts": facts, "distractors": distractors, "future": tagged("future"),
                 "removed": [r["id"] for r in keep if r.get("_cf") == tid] if variant == "cf" else [],
                 "added": [r["id"] for r in keep if r.get("_cf") == tid + "+"] if variant == "cf" else [], "unknowns": t.get("unknowns", []),
                 "labels": (t["counterfactual"].get("labels") if variant == "cf" else t["gold"].get("labels")),
                 "pivotal": (t["counterfactual"].get("pivotal") if variant == "cf" else t["gold"].get("pivotal")),
                 "superseded": superseded_ids(t, facts, removed_facts=t["counterfactual"].get("remove", []) if variant == "cf" else []),
                 **({"gold": t["gold"]} if variant == "base" else
                    {"gold": {**t["gold"], **{k: v for k, v in t["counterfactual"].items() if k in ("milestones", "minefields", "must_check", "labels", "pivotal")},
                              "decision": t["counterfactual"]["gold_decision"]}, "base_gold": t["gold"]})}
            (out / "gold" / f"{case}.json").write_text(json.dumps(g, indent=2))
            splits[variant].append(case)
    (out / "splits.json").write_text(json.dumps(splits, indent=2))
    report = {"records": len(base_world), "sessions": len(sessions), "new_llm_calls": renderer.calls,
              "render_failures": failed, "dropped_background": sorted(drops), "llm": llm.summary()}
    (out / "build_report.json").write_text(json.dumps(report, indent=2))
    print(f"[build] {len(base_world)} records, {len(sessions)} sessions, {renderer.calls} new LLM calls, {len(failed)} failures")
    return report
