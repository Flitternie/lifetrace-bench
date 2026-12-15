"""L1/L6 background: rhythm-simulated chat/Slack/email sessions plus templated machine records.

Each day is generated from an RNG seeded by (seed, date, kind), so days are identical across windows.
`density` scales rates (1.0 dense, ~0.12 sparse history).
"""
from __future__ import annotations

import math
from functools import lru_cache
from datetime import date, datetime, timedelta

from .plots import R, cal, machine_email
from .world import BY_KEY, GROUPS, PEOPLE, SLACK_CHANNELS, bg, iso, rng_for, stable_id

WEEKDAY_RATES = {"dm": 3.2, "group": 1.4, "slack_channel": 3.5, "slack_dm": 1.6, "email": 1.0, "ai_chat": 0.9,
                 "machine": 17, "browser": 38, "maps": 2.0, "notes": 0.6}
WEEKEND_RATES = {"dm": 4.0, "group": 1.8, "slack_channel": 0.2, "slack_dm": 0.1, "email": 0.2, "ai_chat": 0.9,
                 "machine": 13, "browser": 45, "maps": 2.5, "notes": 0.6}
# Relative activity by hour (0-23), per channel family.
HOURS = {
    "personal": [1, .5, .2, .1, .1, .1, .3, 1, 2, 2, 2, 2, 3, 2, 2, 2, 2, 3, 4, 5, 6, 6, 5, 3],
    "work": [0, 0, 0, 0, 0, 0, 0, .3, 2, 5, 6, 6, 4, 5, 6, 6, 5, 4, 2, 1, .5, .3, .2, 0],
    "machine": [1, 1, 1, 1, 2, 3, 4, 4, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1],
}
LAYER_W = {"core": 8, "close": 4, "acquaintance": 1.2, "periphery": .4}

TOPICS = {
    "core": ["weekend plans", "a funny thing that happened at work", "a show you're both watching", "a recipe attempt that went wrong",
             "the weather turning cold", "a photo of food", "checking in after a long day", "a museum exhibit worth seeing",
             "a book recommendation", "a rant about traffic on 880", "a mutual friend's breakup", "an old college story",
             "sleep schedules", "a new coffee place", "running into someone from high school", "a sale on winter jackets"],
    "close": ["climbing session this week", "trying a new restaurant", "a podcast episode", "job stuff", "a mutual friend",
              "last night's Warriors game", "borrowing a drill", "a hike idea for a Sunday", "a board game night",
              "a bike tune-up", "a houseplant dying", "fantasy football", "a meme", "a farmers market haul"],
    "acquaintance": ["returning something borrowed", "a quick logistics question", "a local event", "a plumber recommendation",
                     "a parking question", "a lost glove", "splitting a delivery order", "a street-cleaning ticket",
                     "a noise complaint", "a power outage"],
    "periphery": ["catching up briefly", "a referral question", "a link they saw", "a happy-birthday text", "an invite to a meetup"],
    "family": ["Dad's back is better", "Thanksgiving logistics in Sacramento", "a photo of the garden", "Luz's new job",
               "the family group photo", "Grandma's recipe", "car insurance question", "a cousin's baby", "Dad's new phone"],
    "work_dm": ["a PR review request", "a flaky test", "lunch", "a question about the retry queue", "a metrics dashboard",
                "an interview debrief", "a config change", "a Grafana alert threshold", "a migration script", "a code freeze date",
                "a vendor API change", "a bug in the reconciliation job"],
}
# Concrete but task-irrelevant logistics, so task sessions are not the only fact-dense ones. World v4: each detail has ONE
# owner (a background person) and is said on at most two fixed days, in a short 1:1 session of its own.
# Dates avoid Nov 9-23 (task horizon) and do not concern task-bearing people.
DECOYS = [("work", "they're out Friday afternoon for a kid's school thing"), ("work", "a deadline moved from Tuesday to Thursday"),
          ("personal", "they have a reservation for 6:30 next Saturday"), ("personal", "their gym closes at 8 on Sundays"),
          ("personal", "their rent autopay goes out on the 1st"), ("personal", "a package of theirs arrives Tuesday between 2 and 6"),
          ("work", "a meeting got moved to 3:15"), ("personal", "tickets are $42 each and they need to decide by tonight"),
          ("personal", "their plumber can come Monday morning at 9"), ("personal", "their flight lands at 11:40pm on Dec 4"),
          ("personal", "a refund of $18.20 should post to their card in 3-5 days"), ("work", "the code freeze starts Dec 1"),
          ("personal", "the parking garage near them is closed this weekend"), ("personal", "their kid has a recital on Dec 3"),
          ("personal", "their car registration renewal is due Dec 15"), ("personal", "the potluck is at 7 and they're bringing a side"),
          ("personal", "their library books are due on the 30th")]
WINDOW_DAYS = (date(2026, 8, 1), date(2026, 11, 8))


@lru_cache(maxsize=None)
def decoy_schedule() -> dict[str, list[tuple[int, str]]]:
    """day iso -> [(decoy index, owner key)]: one owner per decoy, two fixed days each."""
    r = rng_for("decoy-schedule")
    work = [p["key"] for p in bg("work")]
    personal = [p["key"] for p in bg("close") + bg("acquaintance") + bg("periphery") if p.get("phone")]
    span = (WINDOW_DAYS[1] - WINDOW_DAYS[0]).days
    out: dict[str, list[tuple[int, str]]] = {}
    for i, (kind, _) in enumerate(DECOYS):
        owner = r.choice(work if kind == "work" else personal)
        first = r.randint(0, span - 20)
        for off in (first, first + r.randint(5, 18)):
            d = WINDOW_DAYS[0] + timedelta(days=off)
            if not (date(2026, 11, 9) <= d <= date(2026, 11, 23)):
                out.setdefault(d.isoformat(), []).append((i, owner))
    return out


PT_START = date(2026, 9, 24)


def date_pool(pool: list[str], d: date) -> list[str]:
    """Alex is off climbing from Sep 24 (world_facts): no climbing topics for Alex after that."""
    return [t for t in pool if "climb" not in t.lower()] if d >= PT_START else pool


GROUP_TOPICS = {
    "college_crew": ["a TV finale", "fantasy league trash talk", "someone's new haircut", "throwback photos", "a dumb poll",
                     "who's watching the game", "a viral video", "a reunion idea for next summer"],
    "building": ["packages in the lobby", "a noise from 3C", "the laundry machine broken", "recycling pickup changes",
                 "someone's car alarm", "a lost key fob", "borrowing a ladder"],
    "family": ["a photo from Mom's garden", "Dad's doctor appointment went fine", "Luz's job", "Thanksgiving menu ideas",
               "a cousin's wedding photos", "Grandma's 80th next spring"],
}
FEATS = ["retry backoff", "idempotency keys", "ledger snapshot", "refund webhook", "currency rounding", "batch settle",
         "settlement export", "chargeback states", "FX rate cache", "webhook signing", "dunning schedule", "payout batching"]
# merchant -> plausible card amount range
SHOPS = {"Blue Door Coffee": (4, 9), "Arizmendi Bakery": (5, 25), "Ace Hardware": (8, 60), "Trader Jo's": (25, 140),
         "Walgreens": (6, 40), "Pho 84": (12, 35), "Laurel Book Store": (12, 45), "Grand Lake Theater": (12, 30),
         "Shell": (35, 70), "Rockridge Market Hall": (15, 90)}
WRITERS = ["Kenji Holm", "Petra Lind", "Okon Dey", "Sasha Bloom", "Ines Varga", "Tobi Achebe"]
HEADLINES = ["Markets, a tech acquisition, and a weird animal story.", "Rate cut odds, a stadium vote, and a heist movie review.",
             "Chip export rules, a heat wave in Europe, and the best ramen in Tokyo.", "A bank outage, a new BART map, and a crossword tip.",
             "Housing bills in Sacramento, a comet, and a sourdough debate.", "Streaming price hikes, a marathon record, and owl facts.",
             "An AI lab's new model, port strikes, and a tiny house tour.", "Wildfire season wrap-up, a vinyl comeback, and a chess upset."]
SHOWS = ["Season 3 of Harbor Lights just dropped.", "New: The Long Valley (documentary).", "Coming Friday: Static Bloom, season 2.",
         "Back by request: the Quiet Rooms trilogy.", "New this week: 4 documentaries and a cooking show.", "Last chance: Night Shift leaves Sunday."]
GENRES = ["sci-fi", "mysteries", "history", "climbing memoirs", "cookbooks", "essays", "graphic novels"]


def machine_record(r, d: date, i: int, work: list[dict]):
    """One templated machine email with varied bodies; some senders follow a schedule instead of a daily coin flip."""
    at = iso(_when(r, d, HOURS["machine"]))
    k = r.choices(["pr", "pager", "card", "grocery", "ride", "newsletter", "parking"], [14, 6, 16, 4, 6, 3, 4])[0]
    n = r.randint(1200, 2399)
    if k == "digest":
        return machine_email((d.isoformat(), i), at, "The Daily Skim <digest@dailyskim.example>",
                             f"Your daily skim: {d.strftime('%a %b %-d')}", r.choice(HEADLINES))
    if k == "pr":
        f, who = r.choice(FEATS), r.choice(work)["name"]
        return machine_email((d.isoformat(), i), at, "CodeHub <noreply@codehub.example>", f"[lumen/payments] PR #{n}: {f}",
                             f"{who} requested your review on #{n} ({r.randint(2, 19)} files changed, +{r.randint(10, 400)} −{r.randint(0, 200)}).")
    if k == "pager":
        svc = r.choice(["ledger-api", "auth-gateway", "payout-worker", "webhook-relay", "fx-cache"])
        return machine_email((d.isoformat(), i), at, "PagerBell <alerts@pagerbell.example>", f"[resolved] {r.choice(['p95 latency high', 'error rate elevated', 'queue depth high'])} on {svc}",
                             f"Incident #{n} auto-resolved after {r.randint(2, 25)} min.")
    if k == "card":
        shop = r.choice(list(SHOPS))
        lo, hi = SHOPS[shop]
        amt = f"{r.uniform(lo, hi):.2f}"
        return machine_email((d.isoformat(), i), at, "Bayline Credit Union <alerts@bayline.example>", f"Card purchase ${amt}",
                             f"A purchase of ${amt} at {shop} was made on card ••8812.")
    if k == "grocery":
        items = r.randint(6, 24)
        return machine_email((d.isoformat(), i), at, "FreshCart <orders@freshcart.example>", "Your FreshCart receipt",
                             f"Thanks! {items} items, total ${items * r.uniform(3.2, 6.5):.2f}. Delivered to Oakland.")
    if k == "ride":
        mi = r.uniform(1.2, 9.5)
        part = "morning" if at[11:13] < "12" else "afternoon" if at[11:13] < "17" else "evening"
        return machine_email((d.isoformat(), i), at, "RideLoop <receipts@rideloop.example>", f"Your {d.strftime('%A')} {part} trip",
                             f"Trip total ${6 + mi * 2.1:.2f}. {mi:.1f} mi, {int(mi * 3.5 + 4)} min.")
    if k == "newsletter":
        w = r.choice(WRITERS)
        t = r.choice(["caching", "remote work", "cities", "on-call", "naming things", "slow software", "bike lanes", "estimates"])
        return machine_email((d.isoformat(), i), at, "Inkwell <newsletter@inkwell.example>", f"{w}: notes on {t}", f"New post from {w}.")
    if k == "stream":
        return machine_email((d.isoformat(), i), at, "StreamBox <hello@streambox.example>", "New this week on StreamBox", r.choice(SHOWS))
    if k == "books":
        g = r.choice(GENRES)
        return machine_email((d.isoformat(), i), at, "Bookwise <deals@bookwise.example>", "Picks for you",
                             f"Because you read {g}: {r.randint(3, 9)} new releases.")
    if k == "parking":
        h = r.choice([1, 2, 3])
        return machine_email((d.isoformat(), i), at, "CityParking <noreply@cityparking.example>", "Parking session receipt",
                             f"Zone {r.randint(100, 420)}, {h}h, ${h * r.uniform(2.0, 3.5):.2f}.")
    if k == "it" and d.weekday() == 0 and d >= date(2026, 10, 1):
        return machine_email((d.isoformat(), i), at, "Lumen IT <it@lumen.example>", "Reminder: security training due",
                             "Complete the annual security training by Nov 30.")
    if k == "gym" and d.day >= 27:
        return machine_email((d.isoformat(), i), at, "ClimbHouse Oakland <front@climbhouse.example>", "Your membership renews soon",
                             "Your monthly membership renews on the 1st.")
    return None


BROWSE = [("site", "Hacker News"), ("site", "r/bayarea"), ("doc", "Postgres docs: advisory locks"), ("doc", "Go: context package"),
          ("shop", "running shoes size 10"), ("news", "SF Chronicle: BART changes"), ("video", "YouTube: bouldering technique"),
          ("recipe", "easy weeknight dal"), ("doc", "Kafka consumer lag explained"), ("site", "Weather Oakland"),
          ("shop", "standing desk mat"), ("news", "Warriors score"), ("doc", "API idempotency patterns"), ("site", "Wikipedia: Byzantine fault"),
          ("site", "Google Maps: Lake Merritt"),
          # rich titles like the planted ones (restaurant, company, product, article pages)
          ("page", "Nopalito — Mexican kitchen | Menu & hours"), ("page", "Burma Superstar Oakland | Burmese · Temescal"),
          ("page", "Pizzaiolo | Wood-fired pizza, Telegraph Ave"), ("page", "Commis — Tasting menu | Reservations"),
          ("page", "Cholita Linda — Latin street food | Order online"), ("page", "Stripe | Financial infrastructure for the internet"),
          ("page", "Ramp — Corporate cards & spend management | Pricing"), ("page", "Plaid | Open banking API docs"),
          ("page", "Fellow Stagg EKG kettle — Matte black | Product"), ("page", "REI | Rain shells & waterproof jackets"),
          ("page", "IKEA KALLAX shelf unit, white | Product details"), ("page", "The Verge — A bank outage shows how fragile payments are"),
          ("page", "Oaklandside — City council approves new bike lanes"), ("page", "Eventbrite | Oakland Book Festival — Saturday"),
          ("page", "Airbnb | Cabin in Mendocino · Superhost"), ("page", "Wirecutter — The best rice cookers")]
# planar coordinates in km (rough Oakland/SF layout) for plausible trip times
PLACES = {"ClimbHouse Oakland": (4.2, 3.0), "Blue Door Coffee": (3.0, 4.1), "Trader Jo's": (5.1, 5.6), "Lake Merritt": (4.0, 1.8),
          "Lumen SF office": (-12.0, 0.5), "Arizmendi Bakery": (3.6, 2.6), "Rockridge BART": (5.0, 6.2), "Pho 84": (3.2, 1.2),
          "Ace Hardware": (2.4, 3.4), "Temescal Alley": (3.9, 4.8)}


def trip(r, a: str, b: str) -> tuple[str, int]:
    (x1, y1), (x2, y2) = PLACES[a], PLACES[b]
    km = max(0.4, math.hypot(x1 - x2, y1 - y2) * 1.25)
    modes = ["drive", "transit"] if km > 7 else ["drive", "transit", "walk", "bike"] if km < 3 else ["drive", "transit", "bike"]
    mode = r.choice(modes)
    mins = {"walk": km * 12, "bike": km * 4.2, "transit": km * 3.0 + 9, "drive": km * 2.0 + 5}[mode] * r.uniform(0.9, 1.25)
    return mode, max(3, int(mins))


NOTE_TOPICS = {
    "grocery list": ["eggs", "oat milk", "rice", "lemons", "spinach", "coffee beans", "tofu", "olive oil", "tortillas", "cat litter", "apples"],
    "book list": ["Dune Messiah", "The Overstory", "Piranesi", "Klara and the Sun", "The Ministry for the Future", "Tomorrow, and Tomorrow, and Tomorrow"],
    "gift ideas for Luz (not urgent)": ["nice headphones case", "plant from the farmers market", "concert gift card", "fancy notebook", "tea sampler"],
    "climbing goals": ["finish v-grade 5", "hangboard 2x/week", "try the new overhang", "lead certification", "stretch more"],
    "side project: CLI todo": ["refactor flags", "add --due parsing", "write tests for sync", "sqlite backend?", "README screenshots"],
    "errands": ["pick up dry cleaning", "call plumber", "return library books", "renew car registration", "post office"],
    "quotes": ["\"make it work, make it right, make it fast\"", "\"slow is smooth, smooth is fast\"", "\"the map is not the territory\""],
}


def _poisson(r, lam):
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= r.random()
        if p < L:
            return k
        k += 1


def _hour(r, curve):
    tot = sum(curve)
    x, acc = r.random() * tot, 0
    for h, w in enumerate(curve):
        acc += w
        if x <= acc:
            return h
    return 23


def _when(r, d: date, curve) -> datetime:
    return datetime(d.year, d.month, d.day, _hour(r, curve), r.randint(0, 59))


def _pick(r, people):
    ws = [LAYER_W.get(p["layer"], 1) for p in people]
    return r.choices(people, ws)[0]


def _personal():
    return [p for p in PEOPLE if p.get("phone") and p["layer"] in LAYER_W and p["key"] != "landlord" and not p.get("own_stream")]


@lru_cache(maxsize=None)
def _dm_picks(d: date, density: float) -> list[str]:
    rates = WEEKEND_RATES if d.weekday() >= 5 else WEEKDAY_RATES
    n = _poisson(rng_for(d.isoformat(), "dm", "n"), rates["dm"] * density)
    r = rng_for(d.isoformat(), "dm", "pick")
    return [_pick(r, _personal())["key"] for _ in range(n)]


@lru_cache(maxsize=None)
def _group_picks(d: date, density: float) -> list[str]:
    rates = WEEKEND_RATES if d.weekday() >= 5 else WEEKDAY_RATES
    n = _poisson(rng_for(d.isoformat(), "group", "n"), rates["group"] * density)
    r = rng_for(d.isoformat(), "group", "pick")
    return [r.choice(list(GROUPS)) for _ in range(n)]


def _weekly_topic(key, d: date, i: int, pool: list[str], picks_fn, who: str) -> str:
    """Topics for one thread are drawn without replacement within an ISO week (depends only on that week's days)."""
    monday = d - timedelta(days=d.weekday())
    k = sum(picks_fn(monday + timedelta(days=j)).count(who) for j in range(d.weekday())) + picks_fn(d)[:i].count(who)
    perm = list(pool)
    rng_for("topic", *key, monday.isoformat()).shuffle(perm)
    return perm[k % len(perm)]


def background_day(d: date, density: float = 1.0) -> tuple[list[dict], list[dict]]:
    """Returns (sessions, templated_records) for one day."""
    weekend = d.weekday() >= 5
    rates = WEEKEND_RATES if weekend else WEEKDAY_RATES
    sessions, recs = [], []
    work = [p for p in PEOPLE if p.get("slack")]
    for kind, lam in rates.items():
        r = rng_for(d.isoformat(), kind)
        n = _poisson(rng_for(d.isoformat(), kind, "n"), lam * density)
        for i in range(n):
            sid = f"bg-{d.isoformat()}-{kind}-{i}"
            if kind == "dm":
                p = BY_KEY[_dm_picks(d, density)[i]]
                fam = p["key"] in ("mom", "luz")
                pool = date_pool(TOPICS["family" if fam else p["layer"] if p["layer"] in TOPICS else "close"], d)
                topic = _weekly_topic(("dm", p["key"]), d, i, pool, lambda dd: _dm_picks(dd, density), p["key"])
                sessions.append(dict(sid=sid, task=None, kind="dm", thread=p["key"], participants=["me", p["key"]],
                                     start=iso(_when(r, d, HOURS["personal"])), topic=topic, n_msgs=r.choice([2, 3, 4, 5, 6, 8]),
                                     slots=[], must_not=[], cf=None))
            elif kind == "group":
                g = _group_picks(d, density)[i]
                topic = _weekly_topic(("group", g), d, i, GROUP_TOPICS[g], lambda dd: _group_picks(dd, density), g)
                sessions.append(dict(sid=sid, task=None, kind="group", thread=g, participants=None,
                                     start=iso(_when(r, d, HOURS["personal"])), topic=f"{GROUPS[g]['topic']}; today: {topic}",
                                     n_msgs=r.choice([3, 4, 6, 8]), slots=[], must_not=[], cf=None))
            elif kind == "slack_channel":
                c = r.choice(list(SLACK_CHANNELS))
                sessions.append(dict(sid=sid, task=None, kind="slack_channel", thread=c, participants=None,
                                     start=iso(_when(r, d, HOURS["work"])), topic=SLACK_CHANNELS[c]["topic"],
                                     n_msgs=r.choice([2, 3, 4, 5, 7]), slots=[], must_not=[], cf=None))
            elif kind == "slack_dm":
                p = r.choice(work)
                sessions.append(dict(sid=sid, task=None, kind="slack_dm", thread=p["key"], participants=["me", p["key"]],
                                     start=iso(_when(r, d, HOURS["work"])), topic=r.choice(TOPICS["work_dm"]),
                                     n_msgs=r.choice([2, 3, 4, 5]), slots=[], must_not=[], cf=None))
            elif kind == "email":
                p = r.choice([q for q in PEOPLE if q.get("email") and q["key"] not in ("landlord", "priya_shah") and not q.get("own_stream")])
                sessions.append(dict(sid=sid, task=None, kind="email", thread=sid, participants=[p["key"], "me"],
                                     start=iso(_when(r, d, HOURS["work"])), topic=r.choice(TOPICS["work_dm"] if p.get("slack") else TOPICS["close"]),
                                     n_msgs=1, slots=[], must_not=[], cf=None))
            elif kind == "ai_chat":
                topic = r.choice(["debugging a Go race condition", "explaining a SQL window function", "a weeknight dinner idea",
                                  "how to fix a squeaky door", "rewriting a polite email to a contractor", "training plan for a 10k"])
                sessions.append(dict(sid=sid, task=None, kind="ai_chat", thread=sid, participants=["me"],
                                     start=iso(_when(r, d, HOURS["personal"])), topic=topic, n_msgs=4, slots=[], must_not=[], cf=None))
            elif kind == "machine":
                rec = machine_record(r, d, i, work)
                if rec:
                    recs.append(rec)
            elif kind == "browser":
                k, what = r.choice(BROWSE)
                if k == "video" and d >= PT_START and r.random() < .7:   # fewer climbing videos while injured
                    k, what = r.choice(BROWSE[15:])
                title = f"{what} - Search" if k == "shop" else what
                slug = what.split("|")[0].split("—")[0].split(":")[0].strip().lower().replace(" ", "").replace("'", "")
                url = f"https://{'search.example/?q=' + what.replace(' ', '+') if k in ('shop', 'recipe') else 'forum.example/' + slug + '/' if slug.startswith('r/') else slug + '.example/'}"
                recs.append(R(("br", d.isoformat(), i), "browser", iso(_when(r, d, HOURS["personal"])),
                              f"Visited: {title}\nURL: {url}", {"url": url, "title": title}))
            elif kind == "maps":
                places = [x for x in PLACES if not (x == "ClimbHouse Oakland" and d >= PT_START)]
                a, b = r.sample(places, 2)
                mode, mins = trip(r, a, b)
                recs.append(R(("map", d.isoformat(), i), "maps", iso(_when(r, d, HOURS["personal"])),
                              f"Trip: {a} → {b}\nMode: {mode}, {mins} min", {"from": a, "to": b, "minutes": mins}))
            elif kind == "notes":
                t = r.choice(date_pool(list(NOTE_TOPICS), d))
                items = NOTE_TOPICS[t]
                recs.append(R(("note", d.isoformat(), i), "notes", iso(_when(r, d, HOURS["personal"])),
                              f"{t}\n- " + "\n- ".join(r.sample(items, min(len(items), r.randint(3, 5)))), {"title": t}))
    recs += scheduled_machine(d)
    sessions += decoy_sessions(d)
    return sessions, recs


def scheduled_machine(d: date) -> list[dict]:
    """Senders on a calendar rather than a daily coin flip: a daily digest, weekly promos, monthly renewals."""
    r = rng_for(d.isoformat(), "machine-scheduled")
    out = []
    at = lambda h: iso(datetime(d.year, d.month, d.day, h, r.randint(0, 59)))
    out.append(machine_email((d.isoformat(), "digest"), at(6), "The Daily Skim <digest@dailyskim.example>",
                             f"Your daily skim: {d.strftime('%a %b %-d')}", HEADLINES[d.toordinal() % len(HEADLINES)]))
    if d.weekday() == 4:
        out.append(machine_email((d.isoformat(), "stream"), at(17), "StreamBox <hello@streambox.example>", "New this week on StreamBox",
                                 SHOWS[d.toordinal() // 7 % len(SHOWS)]))
    if d.weekday() == 1:
        g = GENRES[d.toordinal() // 7 % len(GENRES)]
        out.append(machine_email((d.isoformat(), "books"), at(9), "Bookwise <deals@bookwise.example>", "Picks for you",
                                 f"Because you read {g}: {r.randint(3, 9)} new releases."))
    if d.weekday() == 0 and date(2026, 10, 1) <= d <= date(2026, 11, 30):
        out.append(machine_email((d.isoformat(), "it"), at(8), "Lumen IT <it@lumen.example>", "Reminder: security training due",
                                 "Complete the annual security training by Nov 30."))
    if d.day == 27:
        out.append(machine_email((d.isoformat(), "gym"), at(7), "ClimbHouse Oakland <front@climbhouse.example>",
                                 "Your membership renews soon", "Your monthly membership renews on the 1st."))
    return out


def decoy_sessions(d: date) -> list[dict]:
    """Short 1:1 sessions in which a decoy's single owner mentions it (scheduled on two fixed days)."""
    out = []
    for j, (i, owner) in enumerate(decoy_schedule().get(d.isoformat(), [])):
        kind, text = DECOYS[i]
        p = BY_KEY[owner]
        r = rng_for(d.isoformat(), "decoy", i)
        k = "slack_dm" if kind == "work" else "dm"
        out.append(dict(sid=f"bg-{d.isoformat()}-decoy-{j}", task=None, kind=k, thread=owner, participants=["me", owner],
                        start=iso(_when(r, d, HOURS["work" if kind == "work" else "personal"])),
                        topic=r.choice(TOPICS["work_dm"] if kind == "work" else TOPICS.get(p["layer"], TOPICS["close"])),
                        n_msgs=r.choice([3, 4, 5]), slots=[], cf=None,
                        must_not=[f"{p['name']} mentions, as a short aside, that {text}"]))
    return out


def standing_calendar() -> list[dict]:
    """Standing series that exist before any window (persistent state)."""
    since = "2026-08-01T00:00"
    return [
        cal("uid1000001", "Payments standup", "2026-09-01T09:45", "2026-09-01T10:00", since, location="Zoom",
            rrule="weekly on Mon, Tue, Wed, Thu, Fri", organizer="dev.raman@lumen.example", persistent=True),
        cal("uid1000002", "1:1 Alex / Hana", "2026-09-03T10:00", "2026-09-03T10:30", since, location="Zoom",
            rrule="weekly on Thu", organizer="hana.suzuki@lumen.example", persistent=True, slot="M1-recurring-1on1.f1"),
        cal("uid1000003", "Payments weekly sync", "2026-09-07T11:00", "2026-09-07T11:45", since, location="SF office / Zoom",
            rrule="weekly on Mon", organizer="lin.zhao@lumen.example", persistent=True),
        cal("uid1000004", "climbing", "2026-09-01T19:00", "2026-09-01T21:00", since, location="ClimbHouse Oakland",
            rrule="weekly on Tue", persistent=True),
        cal("uid1000005", "Luz birthday", "2026-03-22T00:00", "2026-03-23T00:00", since, rrule="yearly", persistent=True),
    ]


def personal_calendar(d: date, density: float = 1.0) -> list[dict]:
    r = rng_for(d.isoformat(), "cal")
    out = []
    if r.random() < 0.35 * density:
        title, loc, dur = r.choice([("haircut", "Shear Luck, Piedmont Ave", 45), ("dinner w/ Jordan", "Pho 84", 90),
                                    ("farmers market", "Grand Lake", 60), ("call Mom", "", 30), ("car service", "Oakland Auto", 120),
                                    ("book club", "Laurel Book Store", 90)])
        # future event 3-20 days ahead, created on day d; avoid the planted Wed 11 afternoon window
        h = r.choice([8, 12, 18, 19])
        ok = {"dinner w/ Jordan": (18, 19), "book club": (18, 19), "farmers market": (8, 12), "car service": (8, 12)}.get(title)
        if ok and h not in ok:   # keep the rng sequence; only move implausible hours
            h = ok[h % len(ok)]
        start = datetime(d.year, d.month, d.day, h, 0) + timedelta(days=r.randint(3, 20))
        if date(2026, 11, 9) <= start.date() <= date(2026, 11, 23):   # keep personal events out of the task horizon
            start += timedelta(days=15)
        uid = f"uid{r.randint(2000000, 9999999)}"
        out.append(cal(uid, title, iso(start), iso(start + timedelta(minutes=dur)), iso(_when(r, d, HOURS["personal"])),
                       location=loc))
    return out


KAI_TOPICS = ["what to cook tonight", "Miso knocked a glass off the counter", "who's picking up groceries", "a show to watch tonight",
              "Kai's work deadline", "laundry", "a weekend brunch idea", "Kai's coworker drama", "paying the electric bill",
              "running late from work", "a funny video", "the neighbor's loud music", "an Amazon package", "Miso's vet appointment",
              "plants on the balcony", "a podcast recommendation"]
KAI_RATES = (1.6, 2.2)  # weekday, weekend


def partner_day(d: date, density: float = 1.0) -> list[dict]:
    """Separate stream for the partner (added later; seeded independently so the original background is unchanged)."""
    lam = KAI_RATES[d.weekday() >= 5] * density
    n = _poisson(rng_for(d.isoformat(), "kai", "n"), lam)
    r = rng_for(d.isoformat(), "kai")
    out = []
    for i in range(n):
        out.append(dict(sid=f"bg-{d.isoformat()}-kai-{i}", task=None, kind="dm", thread="kai", participants=["me", "kai"],
                        start=iso(_when(r, d, HOURS["personal"])), topic=r.choice(KAI_TOPICS), n_msgs=r.choice([2, 3, 4, 5, 6]),
                        slots=[], cf=None,
                        must_not=["Kai and Alex live together; keep it everyday and domestic",
                                  "do not mention food allergies, seafood, restaurants, travel, trips, Chicago, family visits, "
                                  "invitations or events",
                                  "Kai's coworkers are named Dana, Ravi or Toni; never use the names Priya, Maya, Sam, Jordan, Ben, "
                                  "Dev, Lin, Hana, Marcus or Luz for anyone in Kai's life"]))
    return out
