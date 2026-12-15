"""The world: protagonist, contacts (key + background), channels, windows.

Everything here is deterministic given the seed. Per-day randomness elsewhere is seeded by
(seed, date, kind) so a day's content is identical regardless of which window is generated.
"""
from __future__ import annotations

import hashlib
import random
from datetime import date, datetime, timedelta

SEED = 7
ASKED_AT = "2026-11-08T20:00"
WINDOWS = {
    "1w": {"dense": ("2026-11-02", "2026-11-08"), "sparse": None},
    "1m": {"dense": ("2026-08-01", "2026-11-08"), "sparse": None},   # world v4: dense history (far facts buried in noise)
}
PERSISTENT_SINCE = "2026-08-01"  # contact cards / standing calendar series exist before any window

ME = {"key": "me", "name": "Alex Rivera", "first": "Alex", "phone": "+1-510-555-0100",
      "email": "alex.rivera@lumen.example", "personal_email": "alexr.oak@webmail.example", "slack": "arivera",
      "bio": "backend engineer on payments infra at Lumen; lives in Oakland; "
             "texts in lowercase, short, mostly practical, occasional dry joke"}


def rng_for(*parts) -> random.Random:
    return random.Random(hashlib.sha1(":".join(map(str, (SEED,) + parts)).encode()).hexdigest())


def stable_id(prefix: str, *parts) -> str:
    return f"{prefix}-{hashlib.sha1(':'.join(map(str, parts)).encode()).hexdigest()[:8]}"


def days(start: str, end: str):
    d, e = date.fromisoformat(start), date.fromisoformat(end)
    while d <= e:
        yield d
        d += timedelta(days=1)


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M")


# ---------------------------------------------------------------- key people (task-bearing)
# layer: core / close / acquaintance / periphery / work / service
KEY = [
    dict(key="maya_chen", name="Maya Chen", display="Maya C", layer="core", rel="close friend from college, lives in Seattle",
         phone="+1-206-555-0131", email="maya.chen.sea@webmail.example", aliases=["Maya"],
         style="warm, chatty, lots of exclamation marks, sends several short messages in a row"),
    dict(key="maya_patel", name="Maya Patel", display="Maya Patel", layer="work", rel="coworker on the payments team",
         phone="+1-415-555-0177", email="maya.patel@lumen.example", slack="mpatel", aliases=["Maya"],
         style="brisk, professional, uses 'ty' and 'np'"),
    dict(key="ben", name="Ben Okafor", display="Ben Okafor", layer="work", rel="teammate, shares the on-call rotation",
         phone="+1-510-555-0188", email="ben.okafor@lumen.example", slack="bokafor", aliases=["Ben"],
         style="laid back, lowercase, emoji reactions like :+1:"),
    dict(key="dev", name="Dev Raman", display="Dev Raman", layer="work", rel="tech lead on payments",
         email="dev.raman@lumen.example", slack="draman", aliases=["Dev"], style="terse, precise"),
    dict(key="lin", name="Lin Zhao", display="Lin Zhao", layer="work", rel="product manager for payments",
         email="lin.zhao@lumen.example", slack="lzhao", aliases=["Lin"], style="friendly, organized, bullet points"),
    dict(key="hana", name="Hana Suzuki", display="Hana Suzuki", layer="work", rel="Alex's manager",
         email="hana.suzuki@lumen.example", slack="hsuzuki", aliases=["Hana"], style="clear, supportive, full sentences"),
    dict(key="priya_nair", name="Priya Nair", display="Priya", layer="close", rel="friend from climbing gym",
         phone="+1-510-555-0145", email="priya.nair@webmail.example", aliases=["Priya"],
         style="enthusiastic, food emojis, makes plans"),
    dict(key="priya_shah", name="Priya Shah", display="Priya Shah (Talent)", layer="periphery", rel="tech recruiter at Corvid Labs",
         email="priya.shah@corvidlabs.example", aliases=["Priya"], style="polished recruiter tone"),
    dict(key="sam_lee", name="Sam Lee", display="Sam (3B)", layer="acquaintance", rel="neighbor in apt 3B",
         phone="+1-510-555-0163", aliases=["Sam"], card="neighbor, apt 3B; has spare key", style="polite, brief"),
    dict(key="sam_ortiz", name="Sam Ortiz", display="Sam Ortiz", layer="close", rel="college roommate, lives in Denver",
         phone="+1-720-555-0119", email="sam.ortiz@webmail.example", aliases=["Sam"], card="college roommate, lives in Denver",
         style="jokey, sarcastic, gifs"),
    dict(key="jordan", name="Jordan Kim", display="Jordan", layer="core", rel="close friend in Oakland, cat person",
         phone="+1-510-555-0150", email="jordan.kim@webmail.example", aliases=["Jordan", "Jo"],
         style="casual, typos, 'lol'"),
    dict(key="mom", name="Elena Rivera", display="Mom", layer="core", rel="Alex's mother, lives in Sacramento",
         phone="+1-916-555-0102", email="elena.rivera@webmail.example", aliases=["Mom"],
         style="full sentences, signs off with love, occasional voice-to-text errors"),
    dict(key="luz", name="Luz Rivera", display="Luz", layer="core", rel="Alex's younger sister",
         phone="+1-916-555-0124", aliases=["Luz"], style="teasing, memes"),
    # added for the episode families (own_stream: excluded from the original background picks so earlier days
    # render identically; Kai gets a separate partner stream)
    dict(key="kai", name="Kai Nakamura", display="Kai ❤️", layer="core", rel="Alex's partner, lives with Alex in Oakland",
         phone="+1-510-555-0107", aliases=["Kai"], card="partner", own_stream=True,
         style="affectionate, short texts, lowercase, lots of 'babe' and 'lol'"),
    dict(key="marcus", name="Marcus Bell", display="Marcus Bell", layer="close", rel="college friend, part of the extended college crowd, often in LA for work",
         phone="+1-323-555-0178", email="marcus.bell.ca@webmail.example", aliases=["Marcus"], card="college", own_stream=True,
         style="loud, joking, a bit cutting, all caps sometimes"),
    dict(key="landlord", name="Greg Walsh", display="Greg Walsh (Maple Leasing)", layer="service",
         rel="leasing agent for the new apartment on Grand Ave", email="greg@mapleleasing.example", phone="+1-510-555-0199",
         style="formal, a bit slow to reply"),
]

# ---------------------------------------------------------------- background people
FIRST = ["Aisha", "Marco", "Nina", "Theo", "Rosa", "Kenji", "Leah", "Omar", "Iris", "Felix", "Tara", "Diego", "Wen",
         "Hugo", "Mara", "Raj", "Elise", "Caleb", "Noor", "Pablo", "Grace", "Ivan", "Zoe", "Kofi", "Lena", "Arjun",
         "Bea", "Tomas", "Yara", "Quinn", "Ruth", "Simone", "Abel", "Mina", "Owen", "Hector"]
LAST = ["Park", "Rossi", "Haddad", "Becker", "Morales", "Sato", "Klein", "Mensah", "Novak", "Duarte", "Iyer", "Lund",
        "Costa", "Weber", "Farah", "Ng", "Brooks", "Silva", "Petrov", "Abara", "Ortega", "Kaur", "Holm", "Reyes"]
STYLES = ["lowercase, minimal punctuation", "proper grammar, longer messages", "lots of emojis", "one-word replies, terse",
          "rambly, run-on sentences", "dry humor", "asks many questions", "replies hours later, apologizes for delay", "voice-to-text feel, few commas",
          "abbreviations (u, rn, tmrw)"]
BG_LAYERS = [("close", 6, "friend"), ("acquaintance", 12, "acquaintance"), ("work", 12, "coworker at Lumen"),
             ("periphery", 6, "")]
PERIPHERY_RELS = ["climbing gym regular", "friend of Jordan's", "former coworker", "barber", "college classmate",
                  "dog-park acquaintance"]
WORK_TEAMS = ["payments", "payments", "platform", "data", "mobile", "security"]


def build_people() -> list[dict]:
    r = rng_for("people")
    people = [dict(p) for p in KEY]
    used = {p["name"] for p in people}
    for layer, n, rel in BG_LAYERS:
        for i in range(n):
            while True:
                name = f"{r.choice(FIRST)} {r.choice(LAST)}"
                if name not in used:
                    used.add(name)
                    break
            first, last = name.split()
            p = dict(key=f"bg_{first.lower()}_{last.lower()}", name=name, display=name if r.random() < .6 else first,
                     layer=layer, aliases=[first], style=r.choice(STYLES), background=True)
            if layer == "work":
                team = WORK_TEAMS[i % len(WORK_TEAMS)]
                p.update(rel=f"coworker on the {team} team", team=team, email=f"{first.lower()}.{last.lower()}@lumen.example",
                         slack=f"{first[0].lower()}{last.lower()}")
            else:
                p.update(rel=rel or r.choice(PERIPHERY_RELS),
                         phone=f"+1-510-555-{r.randint(200, 999):04d}",
                         email=f"{first.lower()}{r.randint(1, 99)}@webmail.example" if r.random() < .5 else None)
            people.append(p)
    return people


PEOPLE = build_people()
BY_KEY = {p["key"]: p for p in PEOPLE}


def bg(layer: str) -> list[dict]:
    return [p for p in PEOPLE if p.get("background") and p["layer"] == layer]


# ---------------------------------------------------------------- channels
_close, _acq, _work = bg("close"), bg("acquaintance"), bg("work")
GROUPS = {
    "college_crew": dict(name="college crew", app="messages",
                         members=["maya_chen", "sam_ortiz", "jordan", _close[0]["key"], _close[1]["key"]],
                         topic="old college friends; banter, plans, life updates"),
    "building": dict(name="Grand Ave 3rd floor", app="messages",
                     members=["sam_lee", _acq[0]["key"], _acq[1]["key"], _acq[2]["key"]],
                     topic="neighbors: packages, noise, building maintenance, lending things"),
    "family": dict(name="Rivera fam", app="messages", members=["mom", "luz"],
                   topic="family logistics, photos, check-ins"),
}
SLACK_CHANNELS = {
    "payments": dict(members=["dev", "lin", "ben", "maya_patel", "hana"] + [p["key"] for p in _work if p.get("team") == "payments"],
                     topic="payments infra team: incidents, PR reviews, design questions, planning"),
    "eng-announce": dict(members=["hana"] + [p["key"] for p in _work[:3]], topic="engineering announcements and policy"),
    "oncall": dict(members=["ben", "dev", "maya_patel"] + [p["key"] for p in _work[:4]],
                   topic="on-call handoffs, alerts, pages"),
    "random": dict(members=[p["key"] for p in _work] + ["lin", "ben"], topic="lunch, pets, weekend plans, links"),
}


def contact_cards() -> list[dict]:
    """One contacts record per person with phone or personal email (work-only people live in Slack/directory)."""
    out = []
    for p in PEOPLE:
        if not p.get("phone"):
            continue
        meta = {"name": p["name"], "display": p["display"], "handle": p["phone"], "phones": [p["phone"]],
                "emails": [e for e in [p.get("email")] if e], "aliases": p.get("aliases", []),
                "note": p.get("card", "")}
        lines = [f"Contact: {p['display']}", f"Full name: {p['name']}", f"Phone: {p['phone']}"]
        if p.get("email"):
            lines.append(f"Email: {p['email']}")
        if p.get("card"):
            lines.append(f"Notes: {p['card']}")
        out.append({"id": stable_id("con", p["key"]), "app": "contacts", "observed_at": PERSISTENT_SINCE + "T00:00",
                    "text": "\n".join(lines), "meta": meta, "_persistent": True})
    return out
