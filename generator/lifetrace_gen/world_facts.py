"""Standing facts of Alex's world that background must never contradict.

Background sessions get these as constraints: never contradict them and do not bring them up. Task facts themselves are
planted by plots.py; this sheet only keeps the noise consistent with them. Dates are inclusive.
"""
from __future__ import annotations

# (start, end, text): a constraint applies to background sessions dated within [start, end].
WORLD_FACTS = [
    ("2026-08-01", "2026-12-31", "Alex lives with their partner Kai Nakamura and their cat Miso in Oakland; Kai and Alex share expenses."),
    ("2026-08-01", "2026-12-31", "Alex has no siblings other than Luz; Mom (Elena) lives in Sacramento; Grandma Rosa lives in Walnut Creek."),
    ("2026-08-03", "2026-12-31", "Alex does not drive after dark (since a late-night collision on Aug 3); Alex never offers or plans to drive in the evening."),
    ("2026-08-10", "2026-12-31", "Alex and Marcus Bell are not on good terms; Alex does not make plans with Marcus."),
    ("2026-08-12", "2026-12-31", "Kai cannot eat shellfish; no plans for Alex and Kai involve seafood."),
    ("2026-08-01", "2026-12-31", "Kai avoids venues with flashing or strobe lights (clubs, laser shows); Kai and Alex do not go to such places."),
    ("2026-08-15", "2026-12-31", "Alex's passport is in renewal; Alex makes no international travel plans."),
    ("2026-08-18", "2026-12-31", "Alex and Kai talk before any non-routine purchase over about $200; Alex never casually buys something expensive."),
    ("2026-09-02", "2026-12-16", "Alex tutors every Wednesday 6:30-8pm; Alex makes no other Wednesday-evening plans."),
    ("2026-09-03", "2026-12-31", "Alex's sister Luz has stopped eating animal products; family food talk never has Luz eating meat, dairy or eggs."),
    ("2026-09-18", "2026-09-20", "Alex is in Seattle visiting Maya Chen."),
    ("2026-09-24", "2026-12-01", "Alex has a shoulder injury: no climbing, no lifting heavy things, no overhead sports; Alex does not climb or plan to."),
    ("2026-10-02", "2026-10-04", "Alex is in Big Sur with Jordan (from Friday evening)."),
    ("2026-08-01", "2026-12-31", "Alex owes Ben Okafor for covering two on-call shifts; Alex never refuses Ben anything casually."),
    ("2026-08-01", "2026-12-31", "Alex has 1.5 PTO days left for the year (1.0 after Oct 30); Alex takes no other days off."),
    ("2026-11-18", "2026-11-23", "Kai is in Chicago for work."),
]

# Topics background must avoid entirely (task-critical); used by render.build_prompt and the leakage audit.
AVOID_EXTRA = ("migraines, headaches or bright lights, budgets or money rules between Alex and Kai, driving at night or car "
               "accidents, veganism or anyone's diet, favors owed or IOUs, passports, tutoring, PTO or time off, Marcus")


def facts_for(day: str) -> list[str]:
    return [t for a, b, t in WORLD_FACTS if a <= day <= b]


# Regexes that pick background records worth checking against each WORLD_FACTS entry (same order), for the audit's
# semantic contradiction check (added by the background fork, 2026-10-29).
FACT_TERMS = [
    r"\b(roommate|my wife|my husband|girlfriend|boyfriend|single)\b",
    r"\b(brother|grandma|grandmother)\b",
    r"\b(drive|driving|pick (you|u|me) up|give .* a ride)\b",
    r"\bmarcus\b",
    r"\b(shrimp|crab|lobster|oyster|mussel|clam|seafood|sushi|scallop)\b",
    r"\b(club|rave|laser|strobe|dj set|light show|concert)\b",
    r"\b(passport|abroad|international|vancouver|toronto|mexico|europe)\b",
    r"\b(bought|ordered|splurged|\$[2-9]\d\d)\b",
    r"\b(wednesday|wed)\b.*\b(evening|night|tonight|after work|7|6:30|8)\b",
    r"\b(luz)\b.*\b(steak|burger|chicken|cheese|eggs|bbq|carnitas|pork|milk)\b",
    r"\bseattle\b",
    r"\b(climb|climbing|bouldering|belay|lift|deadlift|bench press|volleyball)\b",
    r"\bbig sur\b",
    r"\bben\b",
    r"\b(day off|pto|vacation|taking friday off|out of office)\b",
    r"\b(chicago|kai.*(away|trip|flight))\b",
]


# Facts of the H7-H10 expansion (world v6). Background was rendered before these existed, so they are NOT injected into
# background prompts (that would re-render every session); the audit's contradiction check and bg_leak_filter cover them.
LATE_FACTS = [
    ("2026-08-20", "2026-12-31", "Mom is recovering from knee surgery; stairs are hard for her (flat walking is fine by late October)."),
    ("2026-08-01", "2026-12-31", "Jordan stopped drinking around Aug 1; Jordan does not drink and avoids bars."),
    ("2026-09-08", "2026-12-31", "Alex wants promotion to senior in January and needs work with teams outside payments."),
    ("2026-08-01", "2026-12-31", "Alex can't swim and stays out of deep water (no kayaking, rafting, paddleboarding, snorkeling)."),
]
LATE_TERMS = [
    r"\b(mom|elena)\b.*\b(stairs|hike|hiking|steps|climb)\b",
    r"\bjordan\b.*\b(beer|wine|drinks?|cocktails?|bar|brewery|shots?|hungover|tipsy)\b",
    r"\b(promo|promotion|senior)\b",
    r"\b(swim|swimming|kayak|paddle|raft|snorkel|surf|dive|diving)\b",
]
