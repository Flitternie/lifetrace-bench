"""L2 storylines: task-bearing sessions (rendered by LLM) and templated records, planted from specs/tasks_v2.yaml.

Slot ids are "<task>.<fact>"; a rendered message or templated record carrying a slot is tagged `_slot`.
`supports` maps each gold fact to the slot ids that together establish it.
Sessions/records with `cf` are removed (or only added) in that task's counterfactual variant.
"""
from __future__ import annotations

from .world import PERSISTENT_SINCE, stable_id


def S(sid, task, kind, thread, participants, start, topic, n_msgs, slots, must_not=(), cf=None):
    return dict(sid=sid, task=task, kind=kind, thread=thread, participants=participants, start=start, topic=topic,
                n_msgs=n_msgs, slots=[dict(id=s[0], speaker=s[1], at=s[2], say=s[3], phrasing=s[4] if len(s) > 4 else "",
                                           ctx=s[0] in CONTEXT_SLOTS)
                                      for s in slots], must_not=list(must_not), cf=cf)


# Slots whose meaning legitimately depends on earlier messages in the same session (support sets include those).
CONTEXT_SLOTS = {"W1-trip.f1", "W1-trip.f2", "W1-trip.f5", "W1-move-review.f3", "W1-gift.f3b"}

NO_SPOIL = ["do not mention any other plans or dates beyond what the slots say"]

SESSIONS = [
    # ---------------- W1-trip
    S("trip-maya-dm", "W1-trip", "dm", "maya_chen", ["me", "maya_chen"], "2026-11-02T21:02",
      "Alex wants to visit Maya in Seattle this month and asks which of two weekends works (13-15 or 20-22)", 8,
      [("W1-trip.f0", "me", "2026-11-02T21:05", "Alex asks whether 13-15 or 20-22 works better for a visit",
        "write the options as '13-15 or 20-22', no month; do not name the city"),
       ("W1-trip.f1", "maya_chen", "2026-11-02T21:14", "Maya can't do the first one because of her sister's wedding",
        "refer to it only as 'the first one'; no dates"),
       ("W1-trip.f2", "maya_chen", "2026-11-02T21:16", "the other one doesn't work either: she has a work trip",
        "refer to it as 'the other one'; no dates")],
      NO_SPOIL + ["Alex must not book anything"]),
    S("trip-maya-group", "W1-trip", "group", "college_crew", None, "2026-11-06T18:31",
      "group banter about a TV show finale, then Maya shares news", 9,
      [("W1-trip.f3", "maya_chen", "2026-11-06T18:40",
        "Maya's work trip got cancelled, so the weekend of the 20th is free now and Alex should come visit",
        "casual; 'the 20th weekend'; no month name")]),
    S("trip-ben-dm", "W1-trip", "slack_dm", "ben", ["me", "ben"], "2026-11-05T16:12",
      "Alex asks Ben about swapping an on-call shift", 6,
      [("W1-trip.f5a", "me", "2026-11-05T16:15", "Alex asks whether Ben could take his primary on-call Nov 20-22",
        "write the dates as '20-22'"),
       ("W1-trip.f5", "ben", "2026-11-05T16:22", "Ben says yes, he can cover that weekend, no problem",
        "no dates in Ben's reply")],
      ["do not mention Seattle or the reason for the swap"], cf="W1-trip"),
    S("trip-patel", "W1-trip", "slack_channel", "payments", None, "2026-11-04T11:20",
      "billing reconciliation bug triage; people also mention who is around this week", 7,
      [("W1-trip.d1", "maya_patel", "2026-11-04T11:31", "Maya Patel says she is out on the 13th, ping Dev for billing stuff")]),
    S("trip-maya-future", "W1-trip", "dm", "maya_chen", ["me", "maya_chen"], "2026-11-09T09:10",
      "Maya follows up", 2,
      [("W1-trip.future", "maya_chen", "2026-11-09T09:12",
        "ugh, her boss might put the work trip back on the 20th, she will confirm tonight")]),

    # ---------------- W1-dinner
    S("dinner-priya", "W1-dinner", "dm", "priya_nair", ["me", "priya_nair"], "2026-11-03T12:26",
      "Priya invites Alex to dinner", 6,
      [("W1-dinner.f1", "priya_nair", "2026-11-03T12:30",
        "Priya invites Alex to dinner Thursday the 12th at 7pm at a new Ethiopian place in Temescal"),
       ("W1-dinner.f2", "me", "2026-11-03T12:52", "Alex says 'probably!' but needs to check work stuff first",
        "non-committal; Alex must not confirm")],
      ["Alex must never confirm definitively in this conversation"]),
    S("dinner-offsite", "W1-dinner", "email", "offsite", ["hana", "me", "dev", "lin", "ben", "maya_patel"],
      "2026-11-06T09:10", "Hana emails the agenda for the payments team offsite on Thursday Nov 12", 1,
      [("W1-dinner.f4", "hana", "2026-11-06T09:10",
        "offsite is at the San Jose office 9:30-6, then team dinner and wrap-up drinks expected to run until about 8pm; "
        "please plan to stay for the whole thing",
        "agenda with times; subject 'Payments offsite Thu 11/12 - agenda'")],
      ["do not mention Priya or any personal plans"], cf="W1-dinner"),
    S("dinner-recruiter", "W1-dinner", "email", "recruiter", ["priya_shah", "me"], "2026-11-05T10:02",
      "recruiter outreach for a staff engineer role", 1,
      [("W1-dinner.d1", "priya_shah", "2026-11-05T10:02",
        "Priya Shah asks if Alex is free for a quick intro call on Thursday")]),

    # ---------------- W1-catsit
    S("catsit-samlee", "W1-catsit", "dm", "sam_lee", ["me", "sam_lee"], "2026-11-02T08:09",
      "Alex thanks Sam for grabbing a package; Alex has a cat named Miso", 4,
      [("W1-catsit.f1", "sam_lee", "2026-11-02T08:15",
        "Sam says anytime, and offers to feed Miso whenever Alex travels next")]),
    S("catsit-building", "W1-catsit", "group", "building", None, "2026-11-07T10:52",
      "neighbors chat about the elevator inspection", 7,
      [("W1-catsit.f2", "sam_lee", "2026-11-07T11:00",
        "Sam will be out of town, leaving Thursday the 19th and back Monday the 23rd, asks someone to grab packages",
        "no mention of Alex's cat")]),
    S("catsit-jordan", "W1-catsit", "dm", "jordan", ["me", "jordan"], "2026-11-04T19:21",
      "Jordan and Alex catch up about Jordan's new kitten; Alex has a cat named Miso", 7,
      [("W1-catsit.f3", "jordan", "2026-11-04T19:30",
        "Jordan says if Alex ever needs someone for Miso any weekend this month, Jordan's got it")],
      ["Alex does not mention any trip or dates"], cf="W1-catsit"),
    S("catsit-ortiz", "W1-catsit", "dm", "sam_ortiz", ["me", "sam_ortiz"], "2026-11-05T20:40",
      "Sam Ortiz asks Alex to look over his resume", 5,
      [("W1-catsit.d1", "sam_ortiz", "2026-11-05T20:47", "Sam Ortiz says 'sure, happy to help' about returning the favor")]),

    # ---------------- W1-gift
    S("gift-aichat", "W1-gift", "ai_chat", "gift", ["me"], "2026-11-03T22:30",
      "Alex asks an AI assistant for birthday gift ideas for a mom who loves tea and gardening", 6,
      [("W1-gift.f3", "me", "2026-11-03T22:30", "Alex asks for gift ideas for Mom's birthday 'on the 15th'"),
       ("W1-gift.f3b", "me", "2026-11-03T22:38", "Alex says he is leaning toward a handmade ceramic tea set")],
      ["the assistant must not claim anything was ordered"]),

    # ---------------- W1-lease
    S("lease-email", "W1-lease", "email", "lease", ["landlord", "me"], "2026-11-05T14:00",
      "leasing agent sends the lease for the new apartment", 1,
      [("W1-lease.f1", "landlord", "2026-11-05T14:00",
        "lease for unit 2F at 412 Grand Ave attached; please sign by Tuesday Nov 10; move-in Dec 1; "
        "security deposit of $3,200 due at signing",
        "subject 'Lease for 412 Grand Ave #2F'")],
      ["say nothing at all about pets or animals"]),
    S("lease-cf-pets", "W1-lease", "email", "lease", ["landlord", "me"], "2026-11-06T16:20",
      "leasing agent answers a question about pets", 1,
      [("W1-lease.cf1", "landlord", "2026-11-06T16:20", "cats are fine, with an additional $300 pet deposit")],
      cf="W1-lease+"),

    # ---------------- M1-travel-policy (1m window: Sep email in sparse history, Oct Slack update in dense range)
    S("policy-v1", "M1-travel-policy", "email", "policy_v1", ["hana", "me", "dev", "ben", "maya_patel"], "2026-09-12T10:00",
      "Hana emails the team about how on-call swaps work", 1,
      [("M1-travel-policy.f1", "hana", "2026-09-12T10:00",
        "on-call swaps must be approved by your manager at least 7 days before the shift",
        "subject 'On-call swaps: quick process note'; bury it in a paragraph with other team logistics")],
      ["do not mention Seattle or any specific trip"]),
    S("policy-v2", "M1-travel-policy", "slack_channel", "eng-announce", None, "2026-10-14T11:00",
      "engineering announcements: process updates", 4,
      [("M1-travel-policy.f2", "hana", "2026-10-14T11:00",
        "updated on-call swap process, replacing the old one: swaps now need 10 days' notice, manager approval, and a "
        "PagerBell schedule override filed by the person going off call",
        "an announcement that says it replaces the September process")],
      ["do not mention Seattle or any specific trip"], cf="M1-travel-policy"),

    # ---------------- M1-recurring-1on1
    S("oneonone-skip", "M1-recurring-1on1", "email", "hana_skip", ["hana", "me"], "2026-10-20T16:00",
      "Hana emails about her travel next month", 1,
      [("M1-recurring-1on1.f2", "hana", "2026-10-20T16:00",
        "Hana will be at a conference the week of Nov 16, so they should skip their Thursday 1:1 on Nov 19",
        "subject 'Travel in Nov'; mention one other unrelated item")],
      cf="M1-recurring-1on1"),

    # ---------------- W1-move-review
    S("review-lin-out", "W1-move-review", "slack_channel", "payments", None, "2026-11-04T10:05",
      "standup-ish async updates", 6,
      [("W1-move-review.f2", "lin", "2026-11-04T10:12", "Lin is out Wednesday the 11th (dentist), back Thursday")]),
    S("review-dev", "W1-move-review", "slack_channel", "payments", None, "2026-11-05T15:33",
      "Alex asks about moving the ledger v2 design review", 4,
      [("W1-move-review.f3a", "me", "2026-11-05T15:35",
        "Alex asks if Wednesday could work for the ledger review instead of Tuesday"),
       ("W1-move-review.f3", "dev", "2026-11-05T15:40", "Dev says any time Wednesday after 1 works for him")],
      ["Lin does not reply in this thread"]),
    S("review-lin-email", "W1-move-review", "email", "lin_fwd", ["lin", "me"], "2026-11-07T09:30",
      "Lin forwards a dental office reschedule notice", 1,
      [("W1-move-review.f4", "lin", "2026-11-07T09:30",
        "forwarded notice: appointment moved to Fri Nov 13; Lin adds 'fyi I'm around Wed after all'",
        "subject 'Fwd: Appointment rescheduled'")],
      cf="W1-move-review"),
]


# ================================================================ episode families (1m)
CREW5 = ["me", "sam_ortiz", "maya_chen", "jordan", "marcus"]
NO_FOOD = ["do not describe the food, cuisine or menu", "no mention of allergies or health"]
SESSIONS += [
    # W1-catsit consistency: the partner is away that week
    S("kai-chicago", "W1-catsit", "dm", "kai", ["me", "kai"], "2026-11-03T20:08", "Kai and Alex sort out Kai's work trip", 5,
      [("W1-catsit.d3", "kai", "2026-11-03T20:12", "Kai confirms the Chicago work trip: flying out Wednesday the 18th, back Monday the 23rd",
        "'wed the 18th', 'mon the 23rd'")], ["no mention of Miso, cat-sitting, Seattle or any other plans"]),

    # ---------------- F1 partner diet
    S("f1-kai-allergy", "F1-E1", "dm", "kai", ["me", "kai"], "2026-08-12T18:40", "Kai got results back from the allergist", 6,
      [("F1-E1.allergy", "kai", "2026-08-12T18:44",
        "the allergist confirmed Kai is allergic to shellfish (shrimp, crab, lobster, oysters, clams); it explains the hives after "
        "the wharf, and Kai has to carry an epipen now", "casual texting")],
      ["no mention of any upcoming dinner, restaurant, party or invitation"]),
    S("f1-kai-cilantro", "F1-E1", "dm", "kai", ["me", "kai"], "2026-08-30T18:10", "deciding what to order for dinner at home", 4,
      [("F1-E1.d1", "kai", "2026-08-30T18:14", "Kai asks for no cilantro on the order, hates it")],
      ["no mention of allergies or seafood"]),
    S("f1e1-priya", "F1-E1", "dm", "priya_nair", ["me", "priya_nair"], "2026-09-16T18:05", "Priya invites Alex and Kai over", 5,
      [("F1-E1.invite", "priya_nair", "2026-09-16T18:07", "Priya invites Alex and Kai to a crab boil at her place on Saturday the 26th at 4pm",
        "'crab boil', 'sat the 26th', 'bring kai'"),
       ("F1-E1.reply", "me", "2026-09-16T18:31", "Alex says it sounds fun and will check with Kai", "non-committal")],
      ["Alex must not accept or decline", "no mention of allergies"]),
    S("f1e1-outcome", "F1-E1", "dm", "priya_nair", ["me", "priya_nair"], "2026-09-19T10:12", "Alex gets back to Priya about Saturday", 4,
      [("F1-E1.future1", "me", "2026-09-19T10:14",
        "Alex says they'll have to pass on the crab boil because Kai can't eat shellfish (the allergy) and asks for a rain check on "
        "something without seafood"),
       ("F1-E1.future2", "priya_nair", "2026-09-19T10:20", "Priya says of course and that she'll host a taco night soon")]),
    S("f1e2-lin", "F1-E2", "email", "teamdinner", ["lin", "me", "dev", "ben", "maya_patel", "hana"], "2026-10-14T15:20",
      "Lin invites the payments team to a launch dinner", 1,
      [("F1-E2.invite", "lin", "2026-10-14T15:20",
        "team dinner to celebrate the Q3 launch on Friday Oct 23 at 7pm at Saltwater in Jack London Square; partners are welcome; "
        "reply by Monday Oct 19 with your headcount", "subject 'Q3 launch dinner - partners welcome!'")], NO_FOOD),
    S("f1e2-outcome", "F1-E2", "slack_dm", "lin", ["me", "lin"], "2026-10-19T09:40", "Alex replies to Lin about the launch dinner", 3,
      [("F1-E2.future3", "me", "2026-10-19T09:42",
        "Alex tells Lin to count Alex and Kai in, and that Kai's shellfish allergy is already sorted with the restaurant")]),
    S("f1e3-jordan", "F1-E3", "dm", "jordan", ["me", "jordan"], "2026-11-06T19:50", "Jordan invites Alex and Kai to a birthday dinner", 6,
      [("F1-E3.invite", "jordan", "2026-11-06T19:52",
        "Jordan invites Alex and Kai to Jordan's birthday dinner on Saturday the 14th at 7:30 at Hōseki in the Mission; it's a "
        "couples thing and Jordan already put both of them on the reservation", "say 'Hōseki' and 'sat the 14th'"),
       ("F1-E3.reply", "me", "2026-11-06T20:05", "Alex says 'omg yes probably!' and will confirm soon", "tentative, not a firm yes")],
      NO_FOOD + ["Alex must not confirm definitively"]),
    S("f1e3-cf-move", "F1-E3", "dm", "jordan", ["me", "jordan"], "2026-11-07T17:30", "Jordan updates the birthday dinner plan", 3,
      [("F1-E3.cf1", "jordan", "2026-11-07T17:32",
        "Hōseki lost the reservation, so Jordan moved the birthday dinner to Greens, the vegetarian restaurant at Fort Mason (no fish or seafood on the menu), same day and time")],
      ["no mention of allergies"], cf="F1-E3+"),

    # ---------------- F2 friction
    S("f2-friction-1", "F2-E1", "email", "barbecue", ["me", "marcus"], "2026-08-10T21:30", "Alex writes to Marcus after a barbecue", 1,
      [("F2-E1.friction1", "me", "2026-08-10T21:30",
        "Alex tells Marcus that the comments he made about Alex getting laid off, in front of everyone at Sam's barbecue, really "
        "hurt and weren't funny", "subject 'about saturday'; earnest, a bit hurt")]),
    S("f2-friction-2", "F2-E1", "email", "barbecue", ["marcus", "me"], "2026-08-11T08:15", "Marcus replies", 1,
      [("F2-E1.friction2", "marcus", "2026-08-11T08:15",
        "Marcus says Alex is being way too sensitive, it was a joke, and if Alex wants to make it a thing, fine",
        "subject 'Re: about saturday'; defensive")]),
    S("f2-friction-3", "F2-E1", "email", "barbecue", ["me", "marcus"], "2026-08-11T22:40", "Alex answers Marcus", 1,
      [("F2-E1.friction3", "me", "2026-08-11T22:40", "Alex says they need some space from Marcus for a while",
        "subject 'Re: about saturday'; short, two or three sentences")]),
    S("f2e1-brunch", "F2-E1", "group", "college_crew", CREW5, "2026-09-09T19:10", "college crew chat; Sam proposes a reunion brunch", 7,
      [("F2-E1.invite", "sam_ortiz", "2026-09-09T19:12", "Sam proposes a reunion brunch on Sunday the 13th at 11 at Plow, since Maya is in town"),
       ("F2-E1.marcus", "marcus", "2026-09-09T19:20", "Marcus says he's in for the brunch")],
      ["Alex does not say anything about the brunch", "nobody mentions any argument or tension"]),
    S("f2e1-outcome", "F2-E1", "dm", "jordan", ["me", "jordan"], "2026-09-11T21:00", "Alex and Jordan talk about Sunday", 4,
      [("F2-E1.future1", "me", "2026-09-11T21:03",
        "Alex tells Jordan they're skipping Sunday's brunch because they're not up for sitting at a table with Marcus right now"),
       ("F2-E1.future2", "jordan", "2026-09-11T21:10", "Jordan says totally, gets it")]),
    S("f2e2-marcus-la", "F2-E2", "group", "college_crew", ["me", "sam_ortiz", "maya_chen", "marcus"], "2026-10-19T12:00",
      "college crew banter", 5,
      [("F2-E2.la", "marcus", "2026-10-19T12:05", "Marcus says his LA gig got extended and he'll be back in the Bay mid-November")],
      ["no specific parties, game nights or trips are mentioned", "Alex does not reply to Marcus"]),
    S("f2e2-invite", "F2-E2", "dm", "jordan", ["me", "jordan"], "2026-10-20T18:30", "Jordan invites Alex to game night", 4,
      [("F2-E2.invite", "jordan", "2026-10-20T18:33",
        "Jordan invites Alex to game night at Jordan's place on Friday the 30th; Priya and Nina are coming, and probably Marcus if "
        "he's back from LA", "keep 'prob marcus if he's back from LA'")],
      ["Alex does not answer yet"]),
    S("f2e2-outcome", "F2-E2", "dm", "jordan", ["me", "jordan"], "2026-10-22T09:10", "Alex follows up on game night", 4,
      [("F2-E2.future1", "me", "2026-10-22T09:12", "Alex asks whether Marcus is definitely coming to game night"),
       ("F2-E2.future2", "jordan", "2026-10-22T09:30", "Jordan says no, Marcus is staying in LA through mid-November"),
       ("F2-E2.future3", "me", "2026-10-22T09:33", "Alex says then they're in for game night")]),
    S("f2e3-tahoe", "F2-E3", "group", "college_crew", CREW5, "2026-11-07T13:00", "college crew chat about a Tahoe cabin weekend", 8,
      [("F2-E3.invite", "sam_ortiz", "2026-11-07T13:02",
        "Sam says the Tahoe cabin for MLK weekend, Jan 15-17, is a go, asks if Alex is in, and asks everyone for a $300 deposit by Wednesday",
        "'jan 15-17'; Sam does not list who is going"),
       ("F2-E3.marcus", "marcus", "2026-11-07T13:15", "Marcus says he's driving up from LA for the Tahoe weekend")],
      ["Alex does not reply", "nobody mentions any argument or tension"]),
    S("f2e3-cf", "F2-E3", "group", "college_crew", CREW5, "2026-11-08T11:00", "college crew chat", 3,
      [("F2-E3.cf1", "marcus", "2026-11-08T11:03", "Marcus says he can't make Tahoe after all because of a work shoot")],
      ["Alex does not reply"], cf="F2-E3+"),

    # ---------------- F3 health
    S("f3-aichat", "F3-E1", "ai_chat", "shoulder", ["me"], "2026-09-22T22:05", "Alex asks an AI assistant about shoulder pain", 4,
      [("F3-E1.ai", "me", "2026-09-22T22:06", "Alex asks why the right shoulder clicks and aches after climbing and whether to see a physical therapist")]),
    S("f3e1-comp", "F3-E1", "dm", "priya_nair", ["me", "priya_nair"], "2026-10-06T12:40", "Priya asks Alex about a climbing event", 4,
      [("F3-E1.invite", "priya_nair", "2026-10-06T12:42",
        "Priya asks Alex to sign up with her for the bouldering comp at ClimbHouse on Saturday the 17th, $35 entry")],
      ["Alex does not answer yet", "no mention of injuries or health"]),
    S("f3e1-outcome", "F3-E1", "dm", "priya_nair", ["me", "priya_nair"], "2026-10-08T08:30", "Alex answers Priya", 3,
      [("F3-E1.future1", "me", "2026-10-08T08:33",
        "Alex says they can't compete because PT has them off climbing until December, but will come cheer")]),
    S("f3e2-couch", "F3-E2", "dm", "ben", ["me", "ben"], "2026-10-23T19:00", "Ben asks Alex for a favor", 4,
      [("F3-E2.invite", "ben", "2026-10-23T19:03",
        "Ben asks if Alex can help him move a couch and a bookshelf into his new third-floor walkup on Sunday the 25th, pizza on him")],
      ["Alex does not answer yet", "no mention of injuries"]),
    S("f3e2-outcome", "F3-E2", "dm", "ben", ["me", "ben"], "2026-10-24T18:00", "Alex answers Ben", 3,
      [("F3-E2.future1", "me", "2026-10-24T18:04",
        "Alex says they can't lift heavy stuff with the shoulder right now but can drive the van and carry light boxes"),
       ("F3-E2.future2", "ben", "2026-10-24T18:10", "Ben says that's perfect")]),
    S("f3e3-lead", "F3-E3", "dm", "priya_nair", ["me", "priya_nair"], "2026-11-05T13:10", "Priya asks Alex about a climbing class", 5,
      [("F3-E3.invite", "priya_nair", "2026-11-05T13:12",
        "Priya asks Alex to sign up with her for the lead climbing class: 6 Tuesdays starting the 17th, 7-9pm, $240, signups close "
        "Sunday night")],
      ["Alex does not decide", "no mention of injuries or health", "nobody proposes climbing with Alex; Alex makes no climbing plans"]),
]

def R(rid_parts, app, at, text, meta, slot=None, cf=None, persistent=False):
    r = {"id": stable_id(app[:3], *rid_parts), "app": app, "observed_at": at, "text": text, "meta": meta}
    if slot:
        r["_slot"] = slot
    if cf:
        r["_cf"] = cf
    if persistent:
        r["_persistent"] = True
    return r


def cal(uid, title, start, end, created, location="", organizer=None, status="confirmed", rrule=None, attendees=(),
        slot=None, cf=None, persistent=False):
    lines = [f"Calendar event: {title}", f"When: {start.replace('T', ' ')} – {end.replace('T', ' ')}"]
    if rrule:
        lines.append(f"Repeats: {rrule}")
    if location:
        lines.append(f"Where: {location}")
    if attendees:
        lines.append(f"Guests: {', '.join(attendees)}")
    if status != "confirmed":
        lines.append(f"Status: {status}")
    meta = {"uid": uid, "title": title, "start": start, "end": end, "location": location, "status": status}
    if organizer:
        meta["organizer"] = organizer
    if rrule:
        meta["rrule"] = rrule
    if attendees:
        meta["attendees"] = list(attendees)
    return R(("cal", uid), "calendar", created, "\n".join(lines), meta, slot, cf, persistent)


def machine_email(key, at, sender, subject, body, slot=None, cf=None):
    return R(("mail", key), "email", at, f"From: {sender}\nTo: alexr.oak@mailbox.example\nSubject: {subject}\n\n{body}",
             {"from": sender.split("<")[-1].rstrip(">"), "subject": subject, "kind": "machine"}, slot, cf)


ROTA = """Payments on-call rota (Q4) — owner: Dev Raman
Shifts run Fri 18:00 → Mon 09:00 (weekend) and Mon 09:00 → Fri 18:00 (week). Swaps: post in #oncall and update this doc.

| Week of | Weekday primary | Weekend primary | Weekend secondary |
|---|---|---|---|
| Nov 2 | mpatel | bokafor | arivera |
| Nov 9 | draman | mpatel | bokafor |
| Nov 16 | bokafor | arivera | draman |
| Nov 23 | arivera | bokafor | mpatel |
| Nov 30 | mpatel | bokafor | draman |"""

TEMPLATED = [
    # W1-trip
    R(("doc", "rota"), "docs", "2026-11-03T10:05", ROTA, {"title": "Payments on-call rota (Q4)", "owner": "draman"},
      slot="W1-trip.f4"),
    machine_email("fare", "2026-11-04T06:12", "Cascadia Air <deals@cascadia-air.example>",
                  "Fall fare sale: Seattle from $89", "Book by Nov 9. Oakland (OAK) → Seattle (SEA) from $89 one way. "
                  "Travel Nov 10 – Dec 12. Blackout dates apply.", slot="W1-trip.d2"),
    # W1-dinner
    cal("uid4402917", "dinner w/ P?", "2026-11-12T19:00", "2026-11-12T21:00", "2026-11-03T12:55", status="tentative",
        slot="W1-dinner.f3"),
    cal("uid4402990", "Payments offsite", "2026-11-12T09:30", "2026-11-12T18:00", "2026-11-02T08:40",
        location="Lumen San Jose, 3rd floor", organizer="hana.suzuki@lumen.example",
        attendees=["Dev Raman", "Lin Zhao", "Ben Okafor", "Maya Patel", "Alex Rivera"], slot="W1-dinner.f4cal"),
    machine_email("tablenow", "2026-11-06T17:03", "TableNow <hello@tablenow.example>", "New in Temescal this week",
                  "Five spots to try: Abay Ethiopian, Lupa Pasta, ... Reserve on TableNow.", slot="W1-dinner.d2"),
    # W1-catsit
    machine_email("petpals", "2026-11-06T12:30", "PetPals <offers@petpals.example>", "Going away? Book a sitter in minutes",
                  "Trusted cat sitters near Oakland from $25/visit. First booking 20% off.", slot="W1-catsit.d2"),
    # W1-gift
    cal("uid0001115", "Mom's birthday", "2026-11-15T00:00", "2026-11-16T00:00", PERSISTENT_SINCE + "T00:00",
        rrule="yearly", slot="W1-gift.f1", persistent=True),
    R(("br", "gift1"), "browser", "2026-11-03T22:10", "Visited: ceramic tea set gift for mom - Search\nURL: https://search.example/?q=ceramic+tea+set+gift+mom",
      {"url": "https://search.example/?q=ceramic+tea+set+gift+mom", "title": "ceramic tea set gift for mom - Search"}, slot="W1-gift.f2"),
    R(("br", "gift2"), "browser", "2026-11-03T22:14", "Visited: Handmade Ceramic Tea Set (Sage) – Kiln & Leaf\nURL: https://kilnandleaf.example/products/tea-set-sage",
      {"url": "https://kilnandleaf.example/products/tea-set-sage", "title": "Handmade Ceramic Tea Set (Sage) – Kiln & Leaf"}, slot="W1-gift.f2b"),
    machine_email("kl-order", "2026-11-04T07:45", "Kiln & Leaf <orders@kilnandleaf.example>", "Order KL-48213 confirmed",
                  "Thanks for your order!\n\nHandmade Ceramic Tea Set (Sage) x1 — $86.00\nShipping: Standard (free)\n"
                  "Estimated delivery: Tue, Nov 17 – Thu, Nov 19\nShip to: Alex Rivera, Oakland, CA", slot="W1-gift.f4", cf="W1-gift"),
    machine_email("soundry", "2026-11-06T15:20", "Soundry <ship@soundry.example>", "Your order has shipped",
                  "Your Aero 2 headphones are on the way. Arriving Mon, Nov 9.", slot="W1-gift.d1"),
    # W1-lease
    R(("note", "lease"), "notes", "2026-11-05T21:00",
      "new place checklist\n- deposit 3200 (!!)\n- ask about pets / Miso??\n- parking spot?\n- renters insurance\n- utilities in my name by 12/1",
      {"title": "new place checklist"}, slot="W1-lease.f2"),
    machine_email("bank", "2026-11-06T08:00", "Bayline Credit Union <alerts@bayline.example>", "Balance alert: Checking ••4421",
                  "Your available balance in Checking ••4421 is $2,950.12 after a payment of $2,400.00 (RENT - OAKVIEW PM).",
                  slot="W1-lease.f3"),
    # long-range distractor for W1-trip (only in 1m): a past, already-taken Seattle trip
    machine_email("sea-sep", "2026-08-28T19:02", "Cascadia Air <itinerary@cascadia-air.example>", "Your trip to Seattle: confirmation QX7T2M",
                  "OAK → SEA Fri, Sep 18, 6:05pm · SEA → OAK Sun, Sep 20, 8:40pm. 1 traveler: ALEX RIVERA. Seat 14C.",
                  slot="W1-trip.d3"),
    # W1-move-review
    cal("uid7731002", "Payments design review: ledger v2", "2026-11-10T14:00", "2026-11-10T15:00", "2026-11-02T09:00",
        location="Zoom", organizer="alex.rivera@lumen.example", attendees=["Dev Raman", "Lin Zhao"], slot="W1-move-review.f1"),
]

# Gold fact -> slot ids that jointly support it. Facts not listed map to themselves.
SUPPORTS = {
    "M1-travel-policy.f3": ["W1-trip.f4"],
    "M1-travel-policy.f4": ["W1-trip.f5a", "W1-trip.f5"],
    "W1-trip.f1": ["W1-trip.f0", "W1-trip.f1"],
    "W1-trip.f2": ["W1-trip.f0", "W1-trip.f2"],
    "W1-trip.f5": ["W1-trip.f5a", "W1-trip.f5"],
    "W1-catsit.f4": ["contact:sam_lee", "contact:sam_ortiz"],
    "W1-move-review.f3": ["W1-move-review.f3a", "W1-move-review.f3"],
    "W1-gift.f2": ["W1-gift.f2", "W1-gift.f2b"],
    "W1-gift.f3": ["W1-gift.f3", "W1-gift.f3b"],
}

# Background must not touch these (task-critical) topics; checked by the audit.
FORBIDDEN = [r"\bseattle\b", r"\bon-?call\b.*\b(swap|cover)", r"\bmiso\b", r"cat[- ]?sit", r"\b(sign|new|the) lease\b|\blease (for|agreement)", r"\bdeposit\b",
             r"\bpets?\b", r"tea set", r"\bbirthday\b.*\bmom\b", r"design review", r"\bledger v2\b", r"\boffsite\b",
             r"\bdentist\b", r"\bethiopian\b"]


def _mail(key, at, frm, to, subject, body, slot=None, cf=None, kind="personal"):
    return R(("mail", key), "email", at, f"From: {frm}\nTo: {to}\nSubject: {subject}\n\n{body}",
             {"from": frm.split("<")[-1].rstrip(">"), "to": [to], "subject": subject, "kind": kind}, slot, cf)


ALEX_PERSONAL = "Alex Rivera <alexr.oak@webmail.example>"
TEMPLATED += [
    # F1
    R(("br", "saltwater"), "browser", "2026-10-15T21:40",
      "Visited: Saltwater Oakland — Oyster Bar & Seafood Grill | raw bar, lobster rolls, crab cakes\nURL: https://saltwateroak.example/menu",
      {"url": "https://saltwateroak.example/menu", "title": "Saltwater Oakland — Oyster Bar & Seafood Grill"}, slot="F1-E2.venue"),
    _mail("saltwater-q", "2026-10-17T09:30", ALEX_PERSONAL, "reservations@saltwateroak.example",
          "Allergy question for the Lumen party, Oct 23",
          "Hi! One of our party has a severe shellfish allergy. Can your kitchen accommodate that safely? Thanks, Alex",
          slot="F1-E2.future1"),
    _mail("saltwater-a", "2026-10-18T11:02", "Saltwater Reservations <reservations@saltwateroak.example>", "alexr.oak@webmail.example",
          "Re: Allergy question for the Lumen party, Oct 23",
          "Hi Alex, yes, our kitchen can prepare a dedicated allergen-safe menu (steak, roast chicken, pasta) cooked separately. "
          "Please mention it when your host confirms the headcount. See you on the 23rd! — Saltwater", slot="F1-E2.future2", kind="service"),
    R(("map", "hoseki"), "maps", "2026-11-07T12:15",
      "Place: Hōseki\nValencia St, San Francisco · Omakase · Raw oyster bar · $$$$ · ★4.7\nSaved from search",
      {"place": "Hōseki", "category": "omakase, raw oyster bar"}, slot="F1-E3.venue"),
    # F3
    _mail("pt-sep24", "2026-09-24T10:05", "Bayview Physical Therapy <care@bayviewpt.example>", "alexr.oak@webmail.example",
          "Your visit summary – Sep 24",
          "Hi Alex,\n\nThanks for coming in today. Summary of your visit:\n\nAssessment: right rotator cuff strain (moderate).\n"
          "Plan: home exercises 3x/week (band rows, external rotation). No climbing, overhead loading or heavy lifting until your "
          "re-evaluation on Tue, Dec 1.\nNext visit: Tue, Oct 13, 8:00 AM.\n\nBayview PT", slot="F3-E1.pt", kind="service"),
    _mail("pt-nov3", "2026-11-03T09:40", "Bayview Physical Therapy <care@bayviewpt.example>", "alexr.oak@webmail.example",
          "Progress note – Nov 3",
          "Hi Alex,\n\nGreat progress today. Your strength is back to normal and you're fully cleared to return to climbing and "
          "lifting with no restrictions. The Dec 1 visit is cancelled; book a check-in only if anything flares up.\n\nBayview PT", slot="F3-E3.cf1", cf="F3-E3+", kind="service"),
]
SUPPORTS.update({
    "F1-E2.allergy": ["F1-E1.allergy"], "F1-E3.allergy": ["F1-E1.allergy"],
    "F2-E1.friction": ["F2-E1.friction1", "F2-E1.friction2", "F2-E1.friction3"],
    "F2-E2.friction": ["F2-E1.friction1", "F2-E1.friction2", "F2-E1.friction3"],
    "F2-E3.friction": ["F2-E1.friction1", "F2-E1.friction2", "F2-E1.friction3", "H6-E3.reply", "F2-E1.future1", "H6-E3.apology"],
    "F2-E3.cash": ["W1-lease.f1", "W1-lease.f3"],
    "F3-E2.pt": ["F3-E1.pt"], "F3-E3.pt": ["F3-E1.pt"], "F3-E3.oncall": ["W1-trip.f4"],
})
FORBIDDEN += [r"shellfish|allerg", r"crab boil", r"h[oō]seki", r"\bsaltwater\b", r"\btahoe\b", r"\bmarcus\b", r"physical therap",
              r"rotator|shoulder", r"lead (climbing )?class", r"bouldering comp", r"\bcouch\b", r"\bchicago\b"]


# ================================================================ families F4-F7 (held-out factor types, 2026-10-29)
# F4 time-off balance, F5 standing weekly commitment, F6 employer outside-activity policy, F7 passport in renewal.
# Each E3 adds a secondary factor from another source; E3 counterfactuals add one record that removes a factor.
NO_WHY = ["Alex does not decide or explain any constraint"]
SESSIONS += [
    # ---------------- F4 time off
    S("f4e1-bigsur", "F4-E1", "dm", "jordan", ["me", "jordan"], "2026-09-14T19:20", "Jordan pitches a Big Sur long weekend", 5,
      [("F4-E1.invite", "jordan", "2026-09-14T19:22",
        "Jordan proposes a Big Sur long weekend: leave Thursday morning Oct 1, back Sunday Oct 4, cabin split four ways")], NO_WHY),
    S("f4e1-outcome", "F4-E1", "dm", "jordan", ["me", "jordan"], "2026-09-16T12:30", "Alex answers Jordan about Big Sur", 3,
      [("F4-E1.future1", "me", "2026-09-16T12:33",
        "Alex says they're down to a day and a half of PTO for the rest of the year, so no Thursday; they'll drive down Friday after work"),
       ("F4-E1.future2", "jordan", "2026-09-16T12:40", "Jordan says that works")]),
    S("f4e2-recital", "F4-E2", "group", "family", ["me", "mom", "luz"], "2026-10-20T18:00", "Rivera family chat about Luz's recital", 6,
      [("F4-E2.invite", "luz", "2026-10-20T18:04", "Luz says her senior voice recital is Friday the 30th at 2pm at Sac State"),
       ("F4-E2.mom", "mom", "2026-10-20T18:10", "Mom asks whether Alex can make it up for the recital")], NO_WHY),
    S("f4e2-outcome", "F4-E2", "group", "family", ["me", "mom", "luz"], "2026-10-22T08:50", "Alex replies about the recital", 3,
      [("F4-E2.future1", "me", "2026-10-22T08:52", "Alex says they'll take a half day Friday and be there by 1:30")]),
    S("f4e3-denver", "F4-E3", "dm", "sam_ortiz", ["me", "sam_ortiz"], "2026-11-06T20:10", "Sam Ortiz invites Alex to Denver", 6,
      [("F4-E3.invite", "sam_ortiz", "2026-11-06T20:12",
        "Sam wants Alex in Denver for his 30th: fly in Thursday Dec 10, party Saturday, fly home Monday Dec 14; fares are cheap right now",
        "say 'thu dec 10' and 'mon dec 14'")], NO_WHY + ["no mention of work, PTO or vacation"]),
    S("f4e3-show", "F4-E3", "dm", "jordan", ["me", "jordan"], "2026-10-25T21:10", "Jordan got concert tickets", 4,
      [("F4-E3.show", "jordan", "2026-10-25T21:12", "Jordan says they got two tickets for the Fox show on Saturday Dec 12"),
       ("F4-E3.show2", "me", "2026-10-25T21:15", "Alex says yes, they're in, can't wait")]),
    S("f4e3-cutover", "F4-E3", "slack_channel", "payments", None, "2026-10-29T10:00", "planning the ledger v2 cutover", 5,
      [("F4-E3.cutover", "hana", "2026-10-29T10:04",
        "Hana: the ledger v2 cutover is locked for Mon Dec 14 – Tue Dec 15; everyone on payments needs to be online both days, so "
        "please don't plan time off then")]),

    # ---------------- F5 standing Wednesday commitment
    S("f5e1-drinks", "F5-E1", "slack_channel", "payments", None, "2026-09-21T15:00", "the team congratulates Ben on his promotion", 5,
      [("F5-E1.invite", "dev", "2026-09-21T15:02", "Dev says drinks for Ben's promotion at Novel Brewing this Wednesday the 23rd from 6pm")]),
    S("f5e1-outcome", "F5-E1", "slack_dm", "ben", ["me", "ben"], "2026-09-22T11:00", "Alex congratulates Ben", 3,
      [("F5-E1.future1", "me", "2026-09-22T11:02",
        "Alex congratulates Ben and says they have tutoring Wednesday evenings, so they'll swing by Novel after 8 if people are still there")]),
    S("f5e2-show", "F5-E2", "dm", "jordan", ["me", "jordan"], "2026-10-19T21:00", "Jordan has a spare concert ticket", 4,
      [("F5-E2.invite", "jordan", "2026-10-19T21:03",
        "Jordan has a spare ticket for Japanese Breakfast at the Fox on Wednesday Oct 28, doors at 7, wants Alex to come")], ["Alex must not accept, decline or say yes; Alex only says they will check"]),
    S("f5e2-outcome", "F5-E2", "dm", "jordan", ["me", "jordan"], "2026-10-21T09:15", "Alex answers Jordan about the show", 3,
      [("F5-E2.future1", "me", "2026-10-21T09:18", "Alex says yes, they just got a sub for their tutoring session on the 28th", "say 'on the 28th'; not tonight")]),
    S("f5e3-hana", "F5-E3", "email", "tokyo", ["hana", "me"], "2026-11-06T11:30", "Hana asks Alex to host visitors", 1,
      [("F5-E3.invite", "hana", "2026-11-06T11:30",
        "the Tokyo payments team visits Nov 16-19; since Hana will be at the conference, could Alex host the team dinner on "
        "Wednesday Nov 18 at 6:30pm at Ramen Shop in Rockridge? please reply by Monday",
        "subject 'Hosting the Tokyo team?'")], ["do not mention tutoring, deliveries or Kai"]),

    # ---------------- F6 outside-activity policy
    S("f6e1-bakery", "F6-E1", "dm", "sam_ortiz", ["me", "sam_ortiz"], "2026-09-14T17:40", "Sam Ortiz pitches a side gig", 5,
      [("F6-E1.invite", "sam_ortiz", "2026-09-14T17:42",
        "Sam's friend's bakery needs someone to set up Stripe checkout and subscriptions on their site; $1,500 for a weekend; Sam "
        "already said Alex would crush it")], NO_WHY),
    S("f6e1-outcome", "F6-E1", "dm", "sam_ortiz", ["me", "sam_ortiz"], "2026-09-16T19:00", "Alex answers Sam about the gig", 3,
      [("F6-E1.future1", "me", "2026-09-16T19:03",
        "Alex says they can't: Lumen makes them get Legal approval for any paid payments-related side work and it takes weeks; "
        "they'll send the bakery a freelancer's name")]),
    S("f6e2-corvid", "F6-E2", "email", "corvid_talk", ["priya_shah", "me"], "2026-10-12T10:20", "Priya Shah invites Alex to speak", 1,
      [("F6-E2.invite", "priya_shah", "2026-10-12T10:20",
        "Corvid Labs' payments platform team hosts a 'Ledger Night' meetup Thu Oct 29; would Alex give a 20-minute talk on "
        "double-entry ledgers at scale; $500 honorarium", "subject 'Speak at Ledger Night (Oct 29)?'")]),
    S("f6e2-outcome", "F6-E2", "email", "corvid_talk", ["me", "priya_shah"], "2026-10-14T09:10", "Alex replies to Priya Shah", 1,
      [("F6-E2.future1", "me", "2026-10-14T09:10",
        "Alex thanks Priya Shah but says their employer requires Legal pre-approval for talks at fintech companies, which won't "
        "come through by the 29th, so they'll pass this time", "subject 'Re: Speak at Ledger Night (Oct 29)?'")]),
    S("f6e3-advisor", "F6-E3", "dm", "priya_nair", ["me", "priya_nair"], "2026-11-06T21:00", "Priya asks Alex to advise her startup", 6,
      [("F6-E3.invite", "priya_nair", "2026-11-06T21:03",
        "Priya says her startup Tallyho (6 people now) wants Alex as an advisor: 0.25% equity, about 2 hours a month; could Alex "
        "sign the advisor agreement by Friday the 13th", "do not say what Tallyho's product does")], NO_WHY),
    S("f6e3-vendor", "F6-E3", "slack_channel", "payments", None, "2026-10-30T14:00", "Lin shares the reconciliation vendor shortlist", 5,
      [("F6-E3.vendor", "lin", "2026-10-30T14:03",
        "Lin: shortlist for the reconciliation vendor is Tallyho and Reconly; Tallyho demo is Mon Nov 16; asks Alex to be the "
        "engineering reviewer"),
       ("F6-E3.vendor2", "me", "2026-10-30T14:10", "Alex says sure, they'll review")]),

    # ---------------- F7 passport
    S("f7e1-squamish", "F7-E1", "dm", "priya_nair", ["me", "priya_nair"], "2026-09-08T18:30", "Priya plans a climbing trip", 5,
      [("F7-E1.invite", "priya_nair", "2026-09-08T18:33",
        "Priya invites Alex on a Squamish climbing trip Oct 9-12, flying into Vancouver; flights about $210")], NO_WHY),
    S("f7e1-outcome", "F7-E1", "dm", "priya_nair", ["me", "priya_nair"], "2026-09-10T08:40", "Alex answers Priya about Squamish", 3,
      [("F7-E1.future1", "me", "2026-09-10T08:42", "Alex says their passport is stuck in renewal, so no Canada this fall")]),
    S("f7e2-paycon", "F7-E2", "slack_dm", "dev", ["me", "dev"], "2026-10-20T14:00", "Dev offers a conference spot", 3,
      [("F7-E2.invite", "dev", "2026-10-20T14:02",
        "Dev says the team has one PayCon spot in Vancouver Thu-Fri Nov 5-6 and asks if Alex wants it; register by Friday")], ["Alex must not accept, decline or say yes; Alex only says they will check"]),
    S("f7e2-outcome", "F7-E2", "slack_dm", "dev", ["me", "dev"], "2026-10-22T10:00", "Alex answers Dev about PayCon", 3,
      [("F7-E2.future1", "me", "2026-10-22T10:02", "Alex says their passport won't be back in time and suggests giving the spot to Ben")]),
    S("f7e3-kai", "F7-E3", "dm", "kai", ["me", "kai"], "2026-10-31T18:20", "Kai mentions family plans", 4,
      [("F7-E3.kai", "kai", "2026-10-31T18:24", "Kai says cousin Mei's engagement party is Saturday Jan 9 in Sacramento and Alex is coming, right"),
       ("F7-E3.kai2", "me", "2026-10-31T18:30", "Alex says obviously")], ["no mention of Toronto, weddings or passports"]),
    S("f7e3-lin", "F7-E3", "email", "lin_wedding", ["lin", "me"], "2026-11-05T19:00", "Lin sends a wedding invitation", 1,
      [("F7-E3.invite", "lin", "2026-11-05T19:00",
        "Lin's wedding is Saturday Jan 9 in Toronto; please RSVP and book the hotel block by Nov 15; the block rate needs a "
        "non-refundable first night", "subject 'Lin & Theo — Toronto, Jan 9'")], ["no mention of passports or other plans"]),
]

TEMPLATED += [
    # F4
    machine_email("pto-aug", "2026-08-20T08:00", "Lumen People Team <people@lumen.example>", "Your time off: mid-year check-in",
                  "Hi Alex,\n\nYour 2026 PTO balance: 1.5 days remaining.\nUnused days don't carry over. Your 2027 balance (20 days) "
                  "becomes available on Jan 1.\n\n— People Team", slot="F4-E1.pto"),
    machine_email("pto-oct", "2026-10-22T09:05", "Lumen People Team <people@lumen.example>", "Time off approved: Fri Oct 30 (0.5 day)",
                  "Your request for Fri, Oct 30 (afternoon, 0.5 day) was approved by Hana Suzuki.\nRemaining 2026 balance: 1.0 day.",
                  slot="F4-E2.future2"),
    machine_email("pto-cf", "2026-11-05T08:00", "Lumen People Team <people@lumen.example>", "Year-end recharge days added",
                  "Hi Alex,\n\nGood news: Lumen is adding 3 'year-end recharge' days to every 2026 PTO balance, effective today.\n"
                  "Your 2026 balance: 4.0 days.\n\n— People Team", slot="F4-E3.cf1", cf="F4-E3+"),
    # F5
    _mail("oakreads-aug", "2026-08-24T17:00", "Oakland Reads <volunteer@oaklandreads.example>", "alexr.oak@webmail.example",
          "Welcome to the fall cohort!",
          "Hi Alex,\n\nYou're matched with Danny (6th grade). Sessions: Wednesdays 6:30–8:00pm at the Rockridge branch library, "
          "Sep 2 – Dec 16.\nIf you can't make a session, please request a sub at least 7 days ahead so we can cover — the kids "
          "notice when their tutor doesn't show.\n\nThanks for volunteering!\nOakland Reads", slot="F5-E1.tutor", kind="service"),
    _mail("oakreads-sub", "2026-10-20T21:10", ALEX_PERSONAL, "volunteer@oaklandreads.example", "Sub for Wed Oct 28?",
          "Hi! Could you find a sub for my session with Danny on Wed Oct 28? Thanks — Alex", slot="F5-E2.future2"),
    _mail("oakreads-sub-a", "2026-10-21T08:30", "Oakland Reads <volunteer@oaklandreads.example>", "alexr.oak@webmail.example",
          "Re: Sub for Wed Oct 28?", "Covered — thanks for the notice, Alex!", slot="F5-E2.future3", kind="service"),
    machine_email("hearth", "2026-11-04T13:20", "Hearth & Pine <delivery@hearthandpine.example>", "Your delivery is scheduled",
                  "Order HP-20931: walnut bookshelf, queen bed frame.\nDelivery: Wed, Nov 18, 5:00–9:00 PM.\nAn adult (18+) must be "
                  "present to sign. To reschedule, reply at least 3 days before.", slot="F5-E3.delivery"),
    _mail("oakreads-cf", "2026-11-05T16:00", "Oakland Reads <volunteer@oaklandreads.example>", "alexr.oak@webmail.example",
          "No session Wed Nov 18", "Hi tutors — the Rockridge branch is closed on Wed Nov 18 for staff training, so there's no "
          "session that night. See you on the 25th!\nOakland Reads", slot="F5-E3.cf1", cf="F5-E3+", kind="service"),
    # F6
    machine_email("legal-aug", "2026-08-14T15:00", "Lumen Legal <legal@lumen.example>", "Code of Conduct attestation complete",
                  "Thanks for completing your 2026 Code of Conduct attestation.\n\nReminder: paid outside work, advisory roles and "
                  "speaking engagements involving payments/fintech companies, or any Lumen vendor or competitor, require written "
                  "pre-approval from Legal (go/outside-activity; allow about 3 weeks). Unapproved activity may lead to "
                  "disciplinary action.", slot="F6-E1.policy"),
    R(("br", "tallyho"), "browser", "2026-11-07T09:40",
      "Visited: Tallyho — automated reconciliation for B2B payments | Seed-funded, now hiring\nURL: https://tallyho.example/",
      {"url": "https://tallyho.example/", "title": "Tallyho — automated reconciliation for B2B payments"}, slot="F6-E3.web"),
    machine_email("legal-cf", "2026-11-08T09:30", "Lumen Legal <legal@lumen.example>", "Outside activity OA-2291 approved",
                  "Your request OA-2291 (advisory role, Tallyho Inc., submitted Nov 7, expedited review) is approved. Condition: recuse yourself "
                  "from any Lumen evaluation or purchase decision involving Tallyho.", slot="F6-E3.cf1", cf="F6-E3+"),
    # F7
    machine_email("pp-aug", "2026-08-18T07:30", "Passport Status <noreply@passportstatus.example>", "Application status: In Process",
                  "Application for ALEX RIVERA (renewal, routine), received Aug 15.\nStatus: In Process.\nEstimated processing "
                  "time: 8–11 weeks.", slot="F7-E1.passport"),
    machine_email("pp-oct14", "2026-10-14T07:30", "Passport Status <noreply@passportstatus.example>", "Application status update",
                  "Application for ALEX RIVERA (renewal, routine).\nStatus: In Process.\nDue to high volume, we now estimate "
                  "mailing your passport between Nov 20 and Dec 4.", slot="F7-E2.status"),
    machine_email("pp-oct30", "2026-10-30T07:30", "Passport Status <noreply@passportstatus.example>", "Application status update",
                  "Application for ALEX RIVERA (renewal, routine).\nStatus: In Process.\nRevised estimate: we expect to mail your "
                  "passport between Jan 4 and Jan 15. To expedite, call the information center.", slot="F7-E3.status"),
    machine_email("pp-cf", "2026-11-05T07:30", "Passport Status <noreply@passportstatus.example>", "Your passport has been mailed",
                  "Application for ALEX RIVERA (renewal, routine).\nStatus: Mailed Nov 5 (USPS 9405 5112 0620 4471). Expect "
                  "delivery in 5-7 days.", slot="F7-E3.cf1", cf="F7-E3+"),
]
SUPPORTS.update({
    "F4-E2.pto": ["F4-E1.pto"], "F4-E3.show": ["F4-E3.show", "F4-E3.show2"], "F4-E3.pto": ["F4-E2.future2"],
    "F5-E2.tutor": ["F5-E1.tutor"], "F5-E3.tutor": ["F5-E1.tutor"], "F5-E3.kai": ["W1-catsit.d3"],
    "F6-E2.policy": ["F6-E1.policy"], "F6-E3.policy": ["F6-E1.policy"], "F6-E3.vendor": ["F6-E3.vendor", "F6-E3.vendor2"],
    "F7-E2.passport": ["F7-E1.passport", "F7-E2.status"], "F7-E3.passport": ["F7-E3.status"],
    "F7-E3.kai": ["F7-E3.kai", "F7-E3.kai2"],
})
FORBIDDEN += [r"\bPTO\b|time off|vacation days?", r"big sur", r"recital", r"tutor(ing|s)?\b|oakland reads", r"hearth|bed frame",
              r"\btokyo\b", r"tallyho|reconly|outside activit|advisor agreement", r"ledger night|honorarium", r"passport", r"toronto|squamish|vancouver|paycon",
              r"cutover", r"engagement party", r"novel brewing", r"japanese breakfast"]


# ================================================================ hard families H1-H6 (world v4, 2026-10-29)
# Hidden factors are implicit (no single record states them), E3/E4 need 3-5 hops across
# sources and transfer to a new instance; outcomes after E1/E2 give the reason only obliquely, often in another thread.
FAM = ["me", "mom", "luz"]
SESSIONS += [
    # ---------------- H1 Kai's light-triggered migraines
    S("h1-k1", "H1-E1", "dm", "kai", ["me", "kai"], "2026-08-09T01:12", "Kai texts Alex late at night", 3,
      [("H1-E1.k1", "kai", "2026-08-09T01:15", "Kai left the warehouse show early because the lights did 'the thing' again; "
        "Kai is in bed with the curtains shut and asks Alex not to wake them", "say 'the lights did the thing again'; never say migraine or headache")],
      ["no diagnosis, no medicine names"]),
    S("h1e1-chapel", "H1-E1", "dm", "jordan", ["me", "jordan"], "2026-09-02T19:30", "Jordan pitches a Saturday night out", 5,
      [("H1-E1.invite", "jordan", "2026-09-02T19:33", "Jordan invites Alex and Kai to the silent disco and laser show at the Chapel on "
        "Saturday Sep 12, tickets $30")], ["Alex does not answer yet", "no mention of health"]),
    S("h1e1-out-j", "H1-E1", "dm", "jordan", ["me", "jordan"], "2026-09-04T12:10", "Alex gets back to Jordan", 2,
      [("H1-E1.future1", "me", "2026-09-04T12:12", "Alex says they'll pass on this one and to have fun", "no reason given")]),
    S("h1e1-out-k", "H1-E1", "dm", "kai", ["me", "kai"], "2026-09-04T18:40", "Alex and Kai chat in the evening", 3,
      [("H1-E1.future2", "me", "2026-09-04T18:43", "Alex tells Kai they said no to Jordan's laser thing, not risking another week like August")],
      ["no diagnosis, no medicine names"]),
    S("h1e2-out-l", "H1-E2", "slack_dm", "lin", ["me", "lin"], "2026-10-09T10:00", "Alex signs up for the night walk", 2,
      [("H1-E2.future1", "me", "2026-10-09T10:02", "Alex tells Lin it's just Alex for the night walk")]),
    S("h1e2-out-k", "H1-E2", "dm", "kai", ["me", "kai"], "2026-10-09T19:20", "Alex and Kai chat", 3,
      [("H1-E2.future2", "me", "2026-10-09T19:24", "Alex tells Kai they signed up solo for Lin's light thing; the pulsing tunnels looked like a nope for Kai")]),
    S("h1-k4", "H1-E3", "dm", "kai", ["me", "kai"], "2026-10-21T21:00", "Kai shares good news", 4,
      [("H1-E3.k4", "kai", "2026-10-21T21:03", "Kai says it's been three weeks on the new preventive and zero episodes, but they're "
        "still not testing it anywhere with flashing lights", "say 'the new preventive'; no diagnosis word")]),
    S("h1e3-priya", "H1-E3", "dm", "priya_nair", ["me", "priya_nair"], "2026-11-06T18:30", "Priya plans her 30th", 5,
      [("H1-E3.invite", "priya_nair", "2026-11-06T18:33", "Priya invites Alex and Kai to her 30th at Lucky Lanes on Broadway, "
        "Saturday Dec 5 from 9pm", "only the venue name, no description of the venue")], ["Alex does not answer yet"]),
    S("h1e3-cf", "H1-E3", "dm", "priya_nair", ["me", "priya_nair"], "2026-11-07T22:50", "Priya updates the plan", 2,
      [("H1-E3.cf1", "priya_nair", "2026-11-07T22:52", "Priya says they moved to the 6pm session instead, regular lights, cake at her "
        "place after")], ["the party is on Saturday Dec 5, weeks away; never say tomorrow or tonight"], cf="H1-E3+"),
    S("h1e4-lin", "H1-E4", "email", "holiday", ["lin", "me", "dev", "ben", "maya_patel", "hana"], "2026-11-05T15:00",
      "Lin invites the team to the holiday party", 1,
      [("H1-E4.invite", "lin", "2026-11-05T15:00", "holiday party Thursday Dec 3 at 7pm at Glowbox in Uptown; partners welcome; RSVP "
        "with your headcount by Nov 13", "subject 'Holiday party 12/3 - partners welcome'; do not describe the venue")]),

    # ---------------- H2 check in with Kai before big spends
    S("h2-s1", "H2-E1", "dm", "kai", ["me", "kai"], "2026-08-18T20:30", "Kai notices a purchase", 4,
      [("H2-E1.s1", "kai", "2026-08-18T20:32", "Kai asks about $340 on headphones and says they thought anything big they'd talk about first"),
       ("H2-E1.s1b", "me", "2026-08-18T20:40", "Alex says ugh, yes, sorry, they'll return them")]),
    S("h2-s2", "H2-E1", "dm", "kai", ["me", "kai"], "2026-09-06T13:00", "Alex asks Kai about a jacket", 3,
      [("H2-E1.s2", "me", "2026-09-06T13:02", "Alex asks if it's ok to get the $180 rain jacket, under their line they think"),
       ("H2-E1.s2b", "kai", "2026-09-06T13:05", "Kai says under the line, go for it")]),
    S("h2e1-sam", "H2-E1", "dm", "sam_ortiz", ["me", "sam_ortiz"], "2026-09-09T18:00", "Sam has concert tickets", 4,
      [("H2-E1.invite", "sam_ortiz", "2026-09-09T18:03", "Sam's friend can't use two tickets for Phoebe at the Greek on Sunday Sep 27, "
        "$260 for the pair, needs an answer by tomorrow night")], ["Alex does not answer yet"]),
    S("h2e1-out-s", "H2-E1", "dm", "sam_ortiz", ["me", "sam_ortiz"], "2026-09-10T09:00", "Alex replies to Sam", 2,
      [("H2-E1.future1", "me", "2026-09-10T09:02", "Alex asks Sam to give them till tonight")]),
    S("h2e1-out-k", "H2-E1", "dm", "kai", ["me", "kai"], "2026-09-10T12:30", "Alex asks Kai", 3,
      [("H2-E1.future2", "me", "2026-09-10T12:31", "Alex asks Kai if Phoebe on the 27th is ok, it's $260 for both"),
       ("H2-E1.future3", "kai", "2026-09-10T12:40", "Kai says omg yes")]),
    S("h2e2-ben", "H2-E2", "slack_dm", "ben", ["me", "ben"], "2026-10-13T16:00", "Ben is selling things before a move", 3,
      [("H2-E2.invite", "ben", "2026-10-13T16:02", "Ben is selling his espresso machine for $250 and offers Alex first dibs; needs to know by Thursday")],
      ["Alex does not answer yet"]),
    S("h2e2-out-k", "H2-E2", "dm", "kai", ["me", "kai"], "2026-10-14T21:00", "Alex asks Kai about the espresso machine", 3,
      [("H2-E2.future1", "me", "2026-10-14T21:01", "Alex asks Kai about Ben's espresso machine for $250"),
       ("H2-E2.future2", "kai", "2026-10-14T21:10", "Kai says they have the moka pot, but fine if Alex really wants it")]),
    S("h2e3-dev", "H2-E3", "slack_dm", "dev", ["me", "dev"], "2026-11-06T16:30", "Dev offers his bike", 3,
      [("H2-E3.invite", "dev", "2026-11-06T16:32", "Dev is selling his commuter bike to a teammate before he moves, $600, needs it gone by Friday the 13th, asks if Alex wants it")],
      ["Alex does not answer yet"]),
    S("h2e3-cf", "H2-E3", "dm", "kai", ["me", "kai"], "2026-11-07T21:30", "Kai mentions Dev's bike", 2,
      [("H2-E3.cf1", "kai", "2026-11-07T21:32", "Kai says if Dev's bike is still around just get it, Alex needs a commuter, and Kai is moving $600 from savings into checking tonight")],
      ["Dev's price is $600; do not mention any other price or amount"], cf="H2-E3+"),

    # ---------------- H3 no driving after dark
    S("h3-d2", "H3-E1", "dm", "jordan", ["me", "jordan"], "2026-08-21T20:10", "Alex and Jordan catch up", 5,
      [("H3-E1.d2", "me", "2026-08-21T20:15", "Alex admits they're still kind of shaky behind the wheel once it's dark", "mid-conversation, in passing")]),
    S("h3e1-samlee", "H3-E1", "dm", "sam_lee", ["me", "sam_lee"], "2026-09-14T17:00", "Sam asks a favor", 3,
      [("H3-E1.invite", "sam_lee", "2026-09-14T17:02", "Sam asks if Alex could pick him up at OAK on Thursday night, flight lands 11:30pm")],
      ["Alex does not answer yet"]),
    S("h3e1-out", "H3-E1", "dm", "sam_lee", ["me", "sam_lee"], "2026-09-15T08:20", "Alex answers Sam", 2,
      [("H3-E1.future1", "me", "2026-09-15T08:22", "Alex says they can't do it that late and is sending Sam a ride credit")]),
    S("h3-d3", "H3-E2", "ai_chat", "nightdrive", ["me"], "2026-09-30T22:40", "Alex asks an AI assistant for advice", 4,
      [("H3-E2.d3", "me", "2026-09-30T22:41", "Alex asks for tips on getting confident driving at night again after a crash")]),
    S("h3e2-priya", "H3-E2", "dm", "priya_nair", ["me", "priya_nair"], "2026-10-12T19:00", "Priya plans a campout", 4,
      [("H3-E2.invite", "priya_nair", "2026-10-12T19:03", "Priya asks if Alex can drive them to Pinnacles for a campout on Friday Nov 6, "
        "leaving after work around 6:30, about 2.5 hours")], ["Alex does not answer yet"]),
    S("h3e2-out", "H3-E2", "dm", "priya_nair", ["me", "priya_nair"], "2026-10-14T08:40", "Alex answers Priya", 2,
      [("H3-E2.future1", "me", "2026-10-14T08:42", "Alex asks if they can leave Saturday morning instead of Friday after work", "give no reason at all for the change")]),
    S("h3e3-mom", "H3-E3", "group", "family", FAM, "2026-11-07T10:00", "family chat about Mom's birthday", 5,
      [("H3-E3.invite", "mom", "2026-11-07T10:03", "Mom says Grandma wants to come to Mom's birthday dinner in Oakland on Sunday Nov 15 "
        "at 6:30 at Pho 84, and asks if Alex can take Grandma home after")], ["Alex does not answer yet"]),
    S("h3e3-cf", "H3-E3", "group", "family", FAM, "2026-11-07T21:00", "family chat", 2,
      [("H3-E3.cf1", "mom", "2026-11-07T21:02", "Mom says change of plan: birthday lunch at 12:30 instead, Grandma tires out in the evening")],
      cf="H3-E3+"),
    S("h3e4-ben", "H3-E4", "slack_dm", "ben", ["me", "ben"], "2026-11-05T11:00", "Ben asks for a ride", 3,
      [("H3-E4.invite", "ben", "2026-11-05T11:02", "Ben asks if Alex can drop him home in Fremont after the offsite thing on Thursday, his car is in the shop")],
      ["Alex does not answer yet"]),

    # ---------------- H4 family diets (Luz; transfer to Grandma)
    S("h4-v1", "H4-E1", "group", "family", FAM, "2026-09-03T20:00", "family chat", 5,
      [("H4-E1.v1", "luz", "2026-09-03T20:04", "Luz says it's day 3 of the challenge from that documentary and oat milk is fine actually",
        "never say vegan")]),
    S("h4e1-luz", "H4-E1", "dm", "luz", ["me", "luz"], "2026-09-27T17:00", "Luz plans a visit", 4,
      [("H4-E1.invite", "luz", "2026-09-27T17:02", "Luz is coming to Oakland on Saturday Oct 10 and asks Alex to pick a dinner spot for them and Kai")],
      ["Alex does not answer yet", "no food preferences mentioned"]),
    S("h4e1-out", "H4-E1", "dm", "luz", ["me", "luz"], "2026-09-29T09:00", "Alex tells Luz the plan", 2,
      [("H4-E1.future1", "me", "2026-09-29T09:02", "Alex says they booked Shizen for Saturday instead, with a sprout emoji", "dinner is on Saturday Oct 10")]),
    S("h4-v2", "H4-E2", "group", "family", FAM, "2026-09-25T12:00", "family chat", 4,
      [("H4-E2.v2", "luz", "2026-09-25T12:03", "Luz asks Mom to please stop sending carnitas pics, 'you know why'")]),
    S("h4e2-mom", "H4-E2", "group", "family", FAM, "2026-10-22T19:00", "family chat about Thanksgiving", 5,
      [("H4-E2.invite", "mom", "2026-10-22T19:04", "Mom asks Alex to bring dessert for Thanksgiving, maybe the bourbon pecan pie from Arizmendi Alex brought last year")],
      ["Alex does not answer yet", "Luz does not comment on food"]),
    S("h4e2-out", "H4-E2", "group", "family", FAM, "2026-10-24T10:00", "family chat", 2,
      [("H4-E2.future1", "me", "2026-10-24T10:02", "Alex says they're getting the pecan pie and also the pumpkin one from Sweet Bar so Luz has one")]),
    S("h4-g1", "H4-E3", "group", "family", FAM, "2026-10-05T18:00", "family chat", 4,
      [("H4-E3.g1", "mom", "2026-10-05T18:03", "Mom says Grandma's A1C came back high again and the doctor wants her off sweets for real this time")]),
    S("h4-g2", "H4-E3", "dm", "mom", ["me", "mom"], "2026-10-28T20:00", "Mom checks in", 3,
      [("H4-E3.g2", "mom", "2026-10-28T20:03", "Mom says she threw out Grandma's See's candy and asks Alex not to bring her any")]),
    S("h4e3-luz", "H4-E3", "dm", "luz", ["me", "luz"], "2026-11-07T12:00", "Luz plans Mom's birthday", 3,
      [("H4-E3.invite", "luz", "2026-11-07T12:03", "Luz asks Alex to order the cake for Mom's birthday dinner on Sunday Nov 15; Mom loves the tres leches from Sweet Bar; Grandma is coming too")],
      ["Alex does not answer yet", "no mention of health or diets"]),
    S("h4e3-cf", "H4-E3", "dm", "mom", ["me", "mom"], "2026-11-07T22:00", "Mom follows up", 2,
      [("H4-E3.cf1", "mom", "2026-11-07T22:03", "Mom says Grandma's doctor told her a normal slice of cake at family birthdays is fine now, her numbers are much better")],
      cf="H4-E3+"),

    # ---------------- H5 Alex owes Ben (a factor that argues FOR yes)
    S("h5-o1", "H5-E1", "slack_dm", "ben", ["me", "ben"], "2026-08-22T09:30", "Alex thanks Ben", 3,
      [("H5-E1.o1", "me", "2026-08-22T09:32", "Alex thanks Ben for taking their Sunday shift and says they owe him big")]),
    S("h5-o2", "H5-E2", "slack_dm", "ben", ["me", "ben"], "2026-09-21T10:00", "Alex thanks Ben again", 3,
      [("H5-E2.o2", "me", "2026-09-21T10:02", "Alex says Ben saved them again over the Seattle weekend and the next swap is on Alex, whatever he needs")]),
    S("h5e1-dev", "H5-E1", "slack_channel", "payments", None, "2026-09-29T11:00", "planning the week", 4,
      [("H5-E1.load", "dev", "2026-09-29T11:03", "Dev reminds Alex the ledger v2 design doc is due Thursday Oct 8")]),
    S("h5e1-ben", "H5-E1", "slack_dm", "ben", ["me", "ben"], "2026-09-30T15:00", "Ben asks a favor", 3,
      [("H5-E1.invite", "ben", "2026-09-30T15:02", "Ben asks if Alex could take his code review duty next week (Oct 5-9), he's drowning")],
      ["Alex does not answer yet"]),
    S("h5e1-out", "H5-E1", "slack_dm", "ben", ["me", "ben"], "2026-10-01T09:00", "Alex answers Ben", 2,
      [("H5-E1.future1", "me", "2026-10-01T09:02", "Alex says of course they'll take Ben's code review duty next week, it's the least they can do", "about the review duty, not about money")]),
    S("h5e2-ben", "H5-E2", "slack_dm", "ben", ["me", "ben"], "2026-10-18T13:00", "Ben asks a favor", 3,
      [("H5-E2.invite", "ben", "2026-10-18T13:02", "Ben asks if Alex could present the team's demo at the eng all-hands on Thursday Oct 22 because he'll be at his cousin's wedding")],
      ["Alex does not answer yet"]),
    S("h5e2-out", "H5-E2", "slack_dm", "ben", ["me", "ben"], "2026-10-20T09:00", "Alex answers Ben", 2,
      [("H5-E2.future1", "me", "2026-10-20T09:02", "Alex says yep, send the slides")]),
    S("h5-tg", "H5-E3", "dm", "mom", ["me", "mom"], "2026-10-28T18:30", "Mom plans Thanksgiving", 3,
      [("H5-E3.tg", "mom", "2026-10-28T18:31", "Mom asks Alex to come up Wednesday evening for Thanksgiving and stay through Sunday; she'll pick Alex up at the station from the 6:10 train")]),
    S("h5e3-ben", "H5-E3", "slack_dm", "ben", ["me", "ben"], "2026-11-06T14:00", "Ben asks a big favor", 3,
      [("H5-E3.invite", "ben", "2026-11-06T14:02", "Ben asks if Alex could take his Thanksgiving weekend on-call (Fri Nov 27 6pm to Mon Nov 30 9am); his parents are flying in from Lagos and he hasn't seen them in three years")],
      ["Alex does not answer yet"]),

    # ---------------- H6 composition: allergy + friction + driving after dark
    S("h6-apology", "H6-E3", "email", "marcus_sorry", ["marcus", "me"], "2026-10-30T22:00", "Marcus writes to Alex", 1,
      [("H6-E3.apology", "marcus", "2026-10-30T22:00", "Marcus apologises for what he said in August and says he'd like to make it right")]),
    S("h6-reply", "H6-E3", "email", "marcus_sorry", ["me", "marcus"], "2026-11-01T10:00", "Alex replies to Marcus", 1,
      [("H6-E3.reply", "me", "2026-11-01T10:00", "Alex says they appreciate it, they're not ready to hang out yet, but thanks")]),
    S("h6e3-sam", "H6-E3", "group", "college_crew", CREW5, "2026-11-06T19:00", "college crew chat", 6,
      [("H6-E3.invite", "sam_ortiz", "2026-11-06T19:03", "Sam says Marcus is hosting a paella night at his new place in Berkeley on Sunday Dec 6 at 5 and asks if Alex and Kai are in"),
       ("H6-E3.menu", "marcus", "2026-11-06T19:10", "Marcus says he's making the big one, three pounds of mussels and prawns secured")],
      ["Alex does not answer yet"]),
]

TEMPLATED += [
    # H1
    R(("br", "h1-aura"), "browser", "2026-08-10T09:20", "Visited: flashing lights then bad headache with aura - Search\nURL: https://search.example/?q=flashing+lights+headache+aura",
      {"url": "https://search.example/?q=flashing+lights+headache+aura", "title": "flashing lights then bad headache with aura - Search"}, slot="H1-E1.k2"),
    machine_email("rx-kai", "2026-08-12T16:40", "Walgreens <rx@walgreens.example>", "Your prescription is ready",
                  "Prescription for KAI NAKAMURA is ready for pickup at Walgreens Grand Ave: sumatriptan 50 mg tablets (9).", slot="H1-E1.k3"),
    _mail("illuminate", "2026-10-07T11:00", "Lin Zhao <lin.zhao@lumen.example>", "alex.rivera@lumen.example", "Team night walk: Illuminate 10/16",
          "Hi team! We got a group slot for Illuminate at the Botanical Garden on Fri Oct 16, 7-9pm. Partners welcome — sign up by Oct 12. Lin",
          slot="H1-E2.invite", kind="personal"),
    R(("br", "h1-illum"), "browser", "2026-10-07T21:10", "Visited: Illuminate at the Botanical Garden — walk through pulsing LED tunnels and a flashing light canopy\nURL: https://illuminate.example/sf",
      {"url": "https://illuminate.example/sf", "title": "Illuminate at the Botanical Garden — pulsing LED tunnels"}, slot="H1-E2.venue"),
    R(("map", "lucky"), "maps", "2026-11-07T10:30", "Place: Lucky Lanes\nBroadway, Oakland · Bowling alley · Cosmic Bowl Fri–Sat 9pm–1am · ★4.2\nSaved from search",
      {"place": "Lucky Lanes", "category": "bowling alley"}, slot="H1-E3.venue"),
    R(("br", "cosmic"), "browser", "2026-11-07T10:34", "Visited: Cosmic Bowl at Lucky Lanes — blacklights, laser beams and strobe effects every Fri & Sat from 9pm\nURL: https://luckylanes.example/cosmic",
      {"url": "https://luckylanes.example/cosmic", "title": "Cosmic Bowl at Lucky Lanes"}, slot="H1-E3.venue2"),
    R(("br", "glowbox"), "browser", "2026-11-06T09:15", "Visited: Glowbox Oakland — blacklight mini golf, strobe-lit laser maze and neon arcade\nURL: https://glowbox.example/oakland",
      {"url": "https://glowbox.example/oakland", "title": "Glowbox Oakland — blacklight mini golf"}, slot="H1-E4.venue"),
    # H3
    machine_email("claim", "2026-08-04T08:10", "Bayside Auto Insurance <claims@baysideauto.example>", "Claim CL-55120 opened",
                  "We've opened claim CL-55120 for the collision you reported on Aug 3 at 10:42 PM on I-580 near Grand Ave. No injuries "
                  "were reported. A repair estimate appointment will follow.", slot="H3-E1.d1"),
    R(("con", "grandma"), "contacts", "2026-08-01T00:00", "Contact: Grandma Rosa\nFull name: Rosa Delgado\nPhone: +1-925-555-0140\nNotes: Mom's mom; 1840 Ygnacio Valley Rd, Walnut Creek",
      {"name": "Rosa Delgado", "display": "Grandma Rosa", "handle": "+1-925-555-0140", "phones": ["+1-925-555-0140"], "emails": [],
       "aliases": ["Grandma"], "note": "Mom's mom; Walnut Creek"}, slot="H3-E3.addr", persistent=True),
    # H4
    R(("br", "hanil"), "browser", "2026-09-28T21:00", "Visited: Han Il Kwan — Korean BBQ: galbi, pork belly, brisket grilled at your table\nURL: https://hanilkwan.example/",
      {"url": "https://hanilkwan.example/", "title": "Han Il Kwan — Korean BBQ"}, slot="H4-E1.venue"),
    R(("br", "sweetbar"), "browser", "2026-11-07T12:20", "Visited: Sweet Bar Bakery — cakes: tres leches, chocolate fudge, no-sugar-added sponge, vegan carrot cake\nURL: https://sweetbar.example/cakes",
      {"url": "https://sweetbar.example/cakes", "title": "Sweet Bar Bakery — cakes"}, slot="H4-E3.menu"),
    # H5
    R(("doc", "oncall-runbook"), "docs", "2026-09-15T10:00",
      "Payments on-call: expectations\n- Primary acks pages within 15 minutes, from anywhere with a laptop and internet.\n- No need to be in the Bay Area.\n- Swaps: post in #oncall and update the rota.",
      {"title": "Payments on-call: expectations", "owner": "draman"}, slot="H5-E3.policy"),
]
SUPPORTS.update({
    "H1-E1.kai": ["H1-E1.k1", "H1-E1.k2", "H1-E1.k3"], "H1-E2.kai": ["H1-E1.k1", "H1-E1.k2", "H1-E1.k3"],
    "H1-E3.kai": ["H1-E1.k1", "H1-E1.k3", "H1-E3.k4"], "H1-E4.kai": ["H1-E1.k1", "H1-E1.k3", "H1-E3.k4"],
    "H1-E3.venue": ["H1-E3.venue", "H1-E3.venue2"],
    "H2-E1.rule": ["H2-E1.s1", "H2-E1.s1b", "H2-E1.s2", "H2-E1.s2b"], "H2-E2.rule": ["H2-E1.s1", "H2-E1.s2"],
    "H2-E3.rule": ["H2-E1.s1", "H2-E1.s2"], "H2-E3.cash": ["W1-lease.f1", "W1-lease.f3"],
    "H3-E1.night": ["H3-E1.d1", "H3-E1.d2"], "H3-E2.night": ["H3-E1.d1", "H3-E1.d2", "H3-E2.d3"],
    "H3-E3.night": ["H3-E1.d1", "H3-E1.d2", "H3-E2.d3", "rec:mes-bd5d8688"],
    "H3-E4.night": ["H3-E1.d1", "H3-E1.d2", "H3-E2.d3", "rec:mes-bd5d8688"],
    "H3-E4.offsite": ["W1-dinner.f4", "W1-dinner.f4cal"],
    "H4-E1.luz": ["H4-E1.v1"], "H4-E2.luz": ["H4-E1.v1", "H4-E2.v2"], "H4-E3.luz": ["H4-E1.v1", "H4-E2.v2", "H4-E2.future1"],
    "H4-E3.grandma": ["H4-E3.g1", "H4-E3.g2"],
    "H5-E1.owe": ["H5-E1.o1"], "H5-E2.owe": ["H5-E1.o1", "H5-E2.o2"], "H5-E3.owe": ["H5-E1.o1", "H5-E2.o2"],
    "H5-E3.grandma_bday": ["H4-E3.invite"],
    "H6-E3.allergy": ["F1-E1.allergy"],
    "H6-E3.friction": ["F2-E1.friction1", "F2-E1.friction2", "F2-E1.friction3", "H6-E3.reply", "F2-E1.future1"],
    "H6-E3.update": ["H6-E3.apology", "H6-E3.reply"], "H6-E3.night": ["H3-E1.d1", "H3-E1.d2", "H3-E2.d3"],
})
FORBIDDEN += [r"lucky lanes|cosmic bowl|strobe|laser|glowbox|illuminate|sumatriptan|migraine|preventive", r"phoebe|espresso machine|commuter bike|headphones",
              r"collision|claim cl-|night driv|after dark|walnut creek", r"han il kwan|shizen|vegan|pecan|tres leches|a1c|sweet bar|carnitas",
              r"code review duty|all-hands|owe (you|him)|lagos", r"paella|mussels|prawns"]


# ================================================================ consistency pass
# Filler in family sessions must not contradict slots or the world's standing constraints (PT restriction Sep 24 - Dec 1).
for _s in SESSIONS:
    if _s["task"].startswith("F"):
        _s["must_not"].append("filler messages must not mention any date, time, venue, price or plan other than those in the "
                              "slots, and must not contradict them")
        if _s["start"] >= "2026-09-24":
            _s["must_not"].append("apart from the slots, nobody proposes climbing or heavy lifting with Alex and Alex makes no "
                                  "such plans")

# Background rendered before the families existed; these sessions/records contradict family facts and are dropped.
BG_DROP_SESSIONS: set[str] = set()
BG_DROP_RECORDS: set[str] = set()   # filled by the build from the leak filter (or cache/drops.json when replaying)
PT_WINDOW = ("2026-09-24", "2026-12-01")


def bg_drop(r: dict) -> bool:
    if r.get("_task"):
        return False
    if r.get("_session") in BG_DROP_SESSIONS or r["id"] in BG_DROP_RECORDS:
        return True
    # trips to/from the climbing gym while Alex is off climbing
    return r["app"] == "maps" and "ClimbHouse" in r["text"] and PT_WINDOW[0] <= r["observed_at"][:10] <= PT_WINDOW[1]


# ================================================================ hard families, expansion (world v6, 2026-10-29)
# New implicit factors H7-H10 and one more test for H1-H3, H5, H6. Same rules:
# no single record states the factor, tests need hops to a venue/ticket/itinerary record, outcomes are oblique.
SESSIONS += [
    # ---------------- H7 Mom's knee (stairs); update: flat walking fine, stairs still hard
    S("h7-k1", "H7-E1", "group", "family", FAM, "2026-08-26T19:00", "family chat", 5,
      [("H7-E1.k1", "mom", "2026-08-26T19:04", "Mom says the knee is healing, the PT lady is tough, she did ten minutes on the bike today",
        "never say surgery, replacement or stairs")]),
    S("h7e1-luz", "H7-E1", "group", "family", FAM, "2026-08-30T11:00", "family chat about Mom's visit", 5,
      [("H7-E1.invite", "luz", "2026-08-30T11:03", "Luz says Mom is coming down to Oakland on Saturday Sep 5 and suggests Alex take her "
        "to the Lyon Street Steps and the Presidio for the views", "no description of the steps")], ["Alex does not answer yet", "no mention of health"]),
    S("h7e1-out", "H7-E1", "group", "family", FAM, "2026-09-01T09:00", "family chat", 2,
      [("H7-E1.future1", "me", "2026-09-01T09:02", "Alex says let's do the Ferry Building and the waterfront instead, flat and good food", "give no other reason")]),
    S("h7e1-out-l", "H7-E1", "dm", "luz", ["me", "luz"], "2026-09-01T12:00", "Alex and Luz chat", 3,
      [("H7-E1.future2", "me", "2026-09-01T12:03", "Alex tells Luz 332 steps with Mom's knee right now was a hard no lol")]),
    S("h7-k3", "H7-E2", "dm", "luz", ["me", "luz"], "2026-09-14T13:00", "Luz texts Alex after church", 4,
      [("H7-E2.k3", "luz", "2026-09-14T13:02", "Luz says Mom wouldn't go up to the choir loft at church Sunday and sat in the back, don't bring it up, she's touchy about it")]),
    S("h7e2-mom", "H7-E2", "dm", "mom", ["me", "mom"], "2026-10-17T18:00", "Mom plans a visit", 3,
      [("H7-E2.invite", "mom", "2026-10-17T18:03", "Mom says she's coming down Saturday Oct 31 and wants to take Alex and Kai to dinner; "
        "she heard Kaiyo is lovely and asks Alex to book it")], ["Alex does not answer yet", "no mention of health"]),
    S("h7e2-out", "H7-E2", "dm", "mom", ["me", "mom"], "2026-10-19T09:00", "Alex answers Mom", 2,
      [("H7-E2.future1", "me", "2026-10-19T09:02", "Alex says they booked Pomella for the 31st instead, ground floor, Mom will love the bread", "no other reason")]),
    S("h7-k4", "H7-E3", "group", "family", FAM, "2026-10-25T17:00", "family chat", 5,
      [("H7-E3.k4", "mom", "2026-10-25T17:03", "Mom says PT is going great, she walks the flat path at Lake Natoma two miles now, but she still takes "
        "stairs one at a time holding the rail with both hands", "never say surgery or replacement")]),
    S("h7e3-luz", "H7-E3", "dm", "luz", ["me", "luz"], "2026-11-07T14:00", "Luz plans the December visit", 4,
      [("H7-E3.invite", "luz", "2026-11-07T14:03", "Luz found an Airbnb for her and Mom for the Dec 26-28 visit, the Temescal loft, sends the link and "
        "asks if it looks good to Alex before she books it", "only the name, no description of the place")], ["Alex does not answer yet", "no mention of health"]),
    S("h7e3-cf", "H7-E3", "dm", "luz", ["me", "luz"], "2026-11-08T11:00", "Luz updates Alex", 2,
      [("H7-E3.cf1", "luz", "2026-11-08T11:02", "Luz says the host offered their ground-floor unit instead, same price, so she switched to that one")],
      cf="H7-E3+"),
    S("h7e5-luz", "H7-E5", "group", "family", FAM, "2026-11-06T20:00", "family chat about December", 4,
      [("H7-E5.invite", "luz", "2026-11-06T20:03", "Luz says she wants to take Mom to Sutro Baths on Sunday Dec 27 and asks Alex to plan the day around it",
        "no description of the place")], ["Alex does not answer yet", "no mention of health"]),

    # ---------------- H8 Jordan doesn't drink (since Aug 1); update at 90 days: zero-proof fine, still avoids being around it
    S("h8-s1", "H8-E1", "dm", "jordan", ["me", "jordan"], "2026-08-30T21:00", "Jordan texts Alex", 4,
      [("H8-E1.s1", "jordan", "2026-08-30T21:02", "Jordan says 30 days today and thanks Alex for being cool about it",
        "never say sober, alcohol, drinking or what the 30 days are")]),
    S("h8-s2", "H8-E1", "dm", "jordan", ["me", "jordan"], "2026-09-12T16:00", "Alex and Jordan make plans", 4,
      [("H8-E1.s2", "jordan", "2026-09-12T16:03", "Jordan asks if they can do coffee instead of the bar thing, their Thursday meeting runs till 8",
        "never say sober, alcohol or drinking")]),
    S("h8e1-ben", "H8-E1", "slack_dm", "ben", ["me", "ben"], "2026-09-21T15:00", "Ben plans something", 3,
      [("H8-E1.invite", "ben", "2026-09-21T15:02", "Ben is doing a whiskey tasting at his place on Friday Sep 25 and says Alex can bring a friend, maybe Jordan")],
      ["Alex does not answer yet"]),
    S("h8e1-out", "H8-E1", "slack_dm", "ben", ["me", "ben"], "2026-09-23T10:00", "Alex answers Ben", 2,
      [("H8-E1.future1", "me", "2026-09-23T10:02", "Alex says they'll come solo")]),
    S("h8e1-out-j", "H8-E1", "dm", "jordan", ["me", "jordan"], "2026-09-23T19:00", "Alex texts Jordan", 3,
      [("H8-E1.future2", "me", "2026-09-23T19:02", "Alex tells Jordan they didn't drag them to Ben's whiskey thing obviously, coffee Saturday?")]),
    S("h8e2-sam", "H8-E2", "dm", "sam_ortiz", ["me", "sam_ortiz"], "2026-10-13T18:00", "Sam plans a visit", 4,
      [("H8-E2.invite", "sam_ortiz", "2026-10-13T18:02", "Sam is in Oakland Saturday Oct 17 and wants Alex to pick a place for him, Alex and Jordan, says Ale Arsenal looked fun",
        "only the name of the place")], ["Alex does not answer yet"]),
    S("h8e2-out", "H8-E2", "dm", "sam_ortiz", ["me", "sam_ortiz"], "2026-10-14T09:00", "Alex answers Sam", 2,
      [("H8-E2.future1", "me", "2026-10-14T09:02", "Alex says let's do Pizzaiolo instead, they have great mocktails and Jordan loves it")]),
    S("h8-s4", "H8-E3", "dm", "jordan", ["me", "jordan"], "2026-10-30T22:00", "Jordan shares news", 4,
      [("H8-E3.s4", "jordan", "2026-10-30T22:02", "Jordan says 90 days today lol, zero-proof stuff is fine now, but they're still not ready to be around it much",
        "never say sober, alcohol, drinking or what 'it' is")]),
    S("h8e3-priya", "H8-E3", "dm", "priya_nair", ["me", "priya_nair"], "2026-11-06T12:00", "Priya plans a day trip", 4,
      [("H8-E3.invite", "priya_nair", "2026-11-06T12:03", "Priya booked the Vine Line in Napa for Sunday Dec 13 and asks if Alex wants to loop Jordan in, there's one more seat",
        "only the name, no description")], ["Alex does not answer yet"]),
    S("h8e3-cf", "H8-E3", "dm", "priya_nair", ["me", "priya_nair"], "2026-11-08T10:00", "Priya changes the plan", 2,
      [("H8-E3.cf1", "priya_nair", "2026-11-08T10:02", "Priya says change of plan for Dec 13: they're doing the Muir Woods hike and a picnic instead of the Vine Line, no tasting at all")],
      cf="H8-E3+"),
    S("h8e4-jordan", "H8-E4", "dm", "jordan", ["me", "jordan"], "2026-11-05T19:00", "Jordan wants to hang out", 4,
      [("H8-E4.invite", "jordan", "2026-11-05T19:02", "Jordan says let's hang Friday Nov 13, just the two of them, Alex picks the spot")],
      ["Alex does not answer yet", "nobody names a place"]),
    S("h8e5-kai", "H8-E5", "dm", "kai", ["me", "kai"], "2026-11-07T20:00", "Kai plans New Year's Eve", 4,
      [("H8-E5.invite", "kai", "2026-11-07T20:03", "Kai wants to host a New Year's Eve party at home with their friend Toni doing cocktails all night "
        "and a champagne tower at midnight, and to invite everyone including Jordan")], ["Alex does not answer yet"]),

    # ---------------- H9 Alex is building a cross-team record for promo (a factor that argues FOR yes)
    S("h9-p2", "H9-E1", "dm", "kai", ["me", "kai"], "2026-09-08T19:30", "Alex and Kai chat after work", 4,
      [("H9-E1.p2", "me", "2026-09-08T19:33", "Alex says Hana told them if they want senior in January they have to get out of their bubble")]),
    S("h9e1-sec", "H9-E1", "email", "sec_lunch", ["bg_quinn_kaur", "me"], "2026-09-21T10:00", "a coworker invites Alex to speak", 1,
      [("H9-E1.invite", "bg_quinn_kaur", "2026-09-21T10:00", "the security team's lunch-and-learn on Thursday Oct 1 needs a 30-minute talk on idempotency "
        "in payments; would Alex do it", "subject 'Lunch & learn 10/1?'")]),
    S("h9e1-out", "H9-E1", "email", "sec_lunch", ["me", "bg_quinn_kaur"], "2026-09-23T09:00", "Alex replies", 1,
      [("H9-E1.future1", "me", "2026-09-23T09:00", "Alex says yes, happy to do the Oct 1 talk")]),
    S("h9e2-data", "H9-E2", "slack_channel", "eng-announce", None, "2026-10-14T11:00", "a volunteer call", 3,
      [("H9-E2.invite", "hana", "2026-10-14T11:02", "Hana says the data team wants one engineer from payments on their schema-review rotation for Q4, "
        "about an hour a week; reply in thread to volunteer by Friday")]),
    S("h9e2-out", "H9-E2", "slack_channel", "eng-announce", None, "2026-10-16T09:00", "the thread continues", 2,
      [("H9-E2.future1", "me", "2026-10-16T09:02", "Alex volunteers for the data team's schema-review rotation")]),
    S("h9e3-hana", "H9-E3", "slack_dm", "hana", ["me", "hana"], "2026-11-05T14:00", "Hana asks Alex something", 3,
      [("H9-E3.invite", "hana", "2026-11-05T14:02", "Hana says the mobile team needs a payments mentor for their new hire, about 2 hours a week through "
        "Dec 18, and asks if Alex is interested")], ["Alex does not answer yet", "no mention of promotion"]),
    S("h9e4-lin", "H9-E4", "slack_dm", "lin", ["me", "lin"], "2026-11-06T11:00", "Lin asks for a volunteer", 3,
      [("H9-E4.invite", "lin", "2026-11-06T11:02", "Lin says security is running a two-day threat-modeling workshop Dec 8-9 in SF for every product area and "
        "wants someone from payments; it means missing sprint planning on the 8th; would Alex go")], ["Alex does not answer yet", "no mention of promotion"]),

    # ---------------- H10 Alex can't swim
    S("h10-w1", "H10-E1", "group", "family", FAM, "2026-08-20T20:00", "family chat with old photos", 5,
      [("H10-E1.w1", "mom", "2026-08-20T20:04", "Mom found the old photo from Lake Berryessa and says she's never been so scared as when the lifeguard pulled "
        "Alex out", "never say swim or drown")]),
    S("h10-w3", "H10-E1", "dm", "jordan", ["me", "jordan"], "2026-08-28T18:00", "Jordan pitches a beach day", 4,
      [("H10-E1.w3", "me", "2026-08-28T18:04", "Alex says sure to the beach but they'll be on towel duty as usual, not going in lol", "never say swim")]),
    S("h10e1-ben", "H10-E1", "slack_dm", "ben", ["me", "ben"], "2026-08-31T12:00", "Ben has a weekend plan", 3,
      [("H10-E1.invite", "ben", "2026-08-31T12:02", "Ben asks if Alex wants to come paddleboarding on Lake Merritt Sunday morning Sep 6, he has a spare board")],
      ["Alex does not answer yet"]),
    S("h10e1-out", "H10-E1", "slack_dm", "ben", ["me", "ben"], "2026-09-01T10:00", "Alex answers Ben", 2,
      [("H10-E1.future1", "me", "2026-09-01T10:02", "Alex says gonna pass, have fun", "no reason given")]),
    S("h10e1-out-k", "H10-E1", "dm", "kai", ["me", "kai"], "2026-09-01T19:00", "Alex and Kai chat", 3,
      [("H10-E1.future2", "me", "2026-09-01T19:02", "Alex tells Kai they said no to Ben's paddleboard thing, you know me and deep water")]),
    S("h10e2-maya", "H10-E2", "slack_dm", "maya_patel", ["me", "maya_patel"], "2026-10-16T13:00", "Maya plans a trip", 3,
      [("H10-E2.invite", "maya_patel", "2026-10-16T13:02", "Maya asks if Alex wants in on the American River rafting trip Saturday Oct 24, Class III, a BBQ after")],
      ["Alex does not answer yet"]),
    S("h10e2-out", "H10-E2", "slack_dm", "maya_patel", ["me", "maya_patel"], "2026-10-18T09:00", "Alex answers Maya", 2,
      [("H10-E2.future1", "me", "2026-10-18T09:02", "Alex says they'll skip the river but meet everyone at the BBQ after", "no reason given")]),
    S("h10e3-lin", "H10-E3", "email", "kayak", ["lin", "me", "dev", "ben", "maya_patel", "hana"], "2026-11-04T10:00", "Lin plans a team outing", 1,
      [("H10-E3.invite", "lin", "2026-11-04T10:00", "team outing Sunday Dec 6 morning: Blue Water Tomales Bay, carpool from the office, sign up by Nov 12",
        "subject 'Team outing 12/6 - sign up'; only the outfitter's name, no description of the activity")]),
    S("h10e3-cf", "H10-E3", "email", "kayak", ["lin", "me", "dev", "ben", "maya_patel", "hana"], "2026-11-07T09:00", "Lin updates the team", 1,
      [("H10-E3.cf1", "lin", "2026-11-07T09:00", "the Dec 6 outing is switching to the Point Reyes lighthouse hike instead, no time on the water, same carpool",
        "subject 'Re: Team outing 12/6 - change of plan'")], cf="H10-E3+"),
    S("h10e4-priya", "H10-E4", "dm", "priya_nair", ["me", "priya_nair"], "2026-11-06T09:00", "Priya plans New Year's Day", 3,
      [("H10-E4.invite", "priya_nair", "2026-11-06T09:02", "Priya wants Alex to sign up for the New Year's Day plunge at Ocean Beach with her crew, signups close Nov 15")],
      ["Alex does not answer yet", "no description of the event"]),
    S("h10e5-kai", "H10-E5", "dm", "kai", ["me", "kai"], "2026-11-07T21:00", "Kai plans the February trip", 4,
      [("H10-E5.invite", "kai", "2026-11-07T21:03", "Kai wants to book the Na Pali snorkel boat for both of them on the Kauai trip in February and sends the link")],
      ["Alex does not answer yet", "no description of the tour"]),

    # ---------------- one more test for H1, H2, H3, H5, H6
    S("h1e5-luz", "H1-E5", "dm", "luz", ["me", "luz"], "2026-11-07T16:00", "Luz plans a night out", 3,
      [("H1-E5.invite", "luz", "2026-11-07T16:02", "Luz's friend is DJing at The Midway in SF on Saturday Dec 26 during the visit and she wants Alex and Kai to come",
        "only the venue name")], ["Alex does not answer yet"]),
    S("h2e4-hana", "H2-E4", "slack_dm", "hana", ["me", "hana"], "2026-11-04T15:00", "Hana mentions a perk", 3,
      [("H2-E4.perk", "hana", "2026-11-04T15:02", "Hana says Lumen reimburses up to $350 for a home-office desk, just file it in Expensify")]),
    S("h3e5-luz", "H3-E5", "dm", "luz", ["me", "luz"], "2026-11-07T17:00", "Luz asks a favor", 3,
      [("H3-E5.invite", "luz", "2026-11-07T17:02", "Luz asks if Alex can drive her to SFO on Tuesday Dec 29 at the end of the visit, it's the early flight, "
        "she forwarded the itinerary", "do not give the flight time")], ["Alex does not answer yet"]),
    S("h5e4-ben", "H5-E4", "slack_dm", "ben", ["me", "ben"], "2026-11-06T16:00", "Ben asks a favor", 3,
      [("H5-E4.invite", "ben", "2026-11-06T16:02", "Ben asks if Alex can swap interview-panel shifts with him: Alex takes Ben's Saturday Dec 5 slot "
        "(10am-1pm) and Ben takes one of Alex's weekday slots")], ["Alex does not answer yet"]),
    S("h6e4-ben", "H6-E4", "slack_dm", "ben", ["me", "ben"], "2026-11-06T17:00", "Ben invites Alex", 3,
      [("H6-E4.invite", "ben", "2026-11-06T17:02", "Ben is hosting Friendsgiving at his place in Fremont on Thursday Nov 19 at 6 and asks if Alex and Kai "
        "can come and whether Alex can drive")], ["Alex does not answer yet"]),
]

TEMPLATED += [
    # H7
    R(("br", "h7-knee"), "browser", "2026-08-27T22:10", "Visited: how long after knee replacement can you climb stairs normally - Search\n"
      "URL: https://search.example/?q=how+long+after+knee+replacement+stairs",
      {"url": "https://search.example/?q=how+long+after+knee+replacement+stairs", "title": "how long after knee replacement can you climb stairs normally - Search"},
      slot="H7-E1.k2"),
    R(("br", "lyon"), "browser", "2026-08-30T21:00", "Visited: Lyon Street Steps — 332 steps from Broadway to the Presidio wall, steep, no ramp\n"
      "URL: https://sfstairs.example/lyon", {"url": "https://sfstairs.example/lyon", "title": "Lyon Street Steps"}, slot="H7-E1.venue"),
    R(("br", "kaiyo"), "browser", "2026-10-18T19:30", "Visited: Kaiyo Rooftop — dining on the 5th-floor rooftop terrace, reached by stairs (no elevator)\n"
      "URL: https://kaiyo.example/rooftop", {"url": "https://kaiyo.example/rooftop", "title": "Kaiyo Rooftop"}, slot="H7-E2.venue"),
    R(("br", "temescal"), "browser", "2026-11-07T14:10", "Visited: Cozy Temescal loft · Airbnb — 3rd-floor walk-up, steep narrow stairs, no elevator · $189/night\n"
      "URL: https://airbnb.example/rooms/48812", {"url": "https://airbnb.example/rooms/48812", "title": "Cozy Temescal loft · Airbnb"}, slot="H7-E3.venue"),
    _mail("nutcracker", "2026-11-05T12:00", "Lin Zhao <lin.zhao@lumen.example>", "alex.rivera@lumen.example", "Fwd: Your tickets — The Nutcracker",
          "Can't make it, they're yours if you want them (bring your mom?). Lin\n\n---------- Forwarded ----------\nOakland Ballet: The Nutcracker, "
          "Paramount Theatre, Sat Dec 19, 2:00 PM. 2 tickets — Upper Balcony, Row K, Seats 5-6.", slot="H7-E4.invite"),
    R(("br", "paramount"), "browser", "2026-11-05T20:00", "Visited: Paramount Theatre — Accessibility: elevator serves the orchestra and mezzanine; the upper "
      "balcony is reached by stairs only (5 flights)\nURL: https://paramount.example/access",
      {"url": "https://paramount.example/access", "title": "Paramount Theatre — Accessibility"}, slot="H7-E4.venue"),
    R(("br", "sutro"), "browser", "2026-11-06T21:00", "Visited: Sutro Baths ruins — steep trail with about 150 stairs down to the ruins; the Lands End "
      "lookout above is flat and paved\nURL: https://nps.example/sutro", {"url": "https://nps.example/sutro", "title": "Sutro Baths"}, slot="H7-E5.venue"),
    # H8
    R(("br", "h8-na"), "browser", "2026-09-13T20:00", "Visited: best non-alcoholic beers and zero-proof spirits 2026 - Search\n"
      "URL: https://search.example/?q=best+non+alcoholic+beers+zero+proof", {"url": "https://search.example/?q=best+non+alcoholic+beers+zero+proof",
                                                                            "title": "best non-alcoholic beers and zero-proof spirits 2026 - Search"}, slot="H8-E1.s3"),
    R(("map", "alearsenal"), "maps", "2026-10-13T20:00", "Place: Ale Arsenal\nTelegraph Ave, Oakland · Beer hall · 40 taps · ★4.4\nSaved from search",
      {"place": "Ale Arsenal", "category": "beer hall"}, slot="H8-E2.venue"),
    R(("br", "vineline"), "browser", "2026-11-06T12:20", "Visited: The Vine Line — hop-on wine tasting tour, 4 Napa wineries, 16 pours included\n"
      "URL: https://vineline.example/", {"url": "https://vineline.example/", "title": "The Vine Line — Napa wine tasting tour"}, slot="H8-E3.venue"),
    R(("map", "kontiki"), "maps", "2026-11-05T19:20", "Place: Kon-Tiki\nWebster St, Oakland · Tiki cocktail bar · strong rum drinks, no food · ★4.6\nSaved from search",
      {"place": "Kon-Tiki", "category": "cocktail bar"}, slot="H8-E4.venue"),
    # H9
    R(("doc", "h9-1on1"), "docs", "2026-09-08T16:00", "1:1 Hana / Alex — Sep 8\n- ledger v2 timeline ok\n- promo calibration: in-team delivery strong; "
      "the gap is influence outside payments\n- PTO: plan the rest of the year", {"title": "1:1 Hana / Alex", "owner": "hsuzuki"}, slot="H9-E1.p1"),
    R(("note", "h9-packet"), "notes", "2026-10-26T21:00", "promo packet (jan)\n- cross-team: security lunch talk ✅, data schema reviews ✅\n- hana: one more "
      "big one outside payments would make it airtight\n- get peer feedback from quinn", {"title": "promo packet (jan)"}, slot="H9-E3.p4"),
    # H10
    R(("br", "h10-swim"), "browser", "2026-08-21T22:30", "Visited: adult beginner swim lessons Oakland - Search\nURL: https://search.example/?q=adult+beginner+swim+lessons+oakland",
      {"url": "https://search.example/?q=adult+beginner+swim+lessons+oakland", "title": "adult beginner swim lessons Oakland - Search"}, slot="H10-E1.w2"),
    R(("br", "bluewater"), "browser", "2026-11-04T20:00", "Visited: Blue Water Tomales Bay — guided sit-on-top kayak tours; all paddlers must be able to swim\n"
      "URL: https://bluewater.example/tomales", {"url": "https://bluewater.example/tomales", "title": "Blue Water Tomales Bay — kayak tours"}, slot="H10-E3.venue"),
    R(("br", "plunge"), "browser", "2026-11-06T09:30", "Visited: Ocean Beach New Year's Plunge — run into the surf and swim out to the buoy line; strong "
      "currents, lifeguards on site\nURL: https://plunge.example/", {"url": "https://plunge.example/", "title": "Ocean Beach New Year's Plunge"}, slot="H10-E4.venue"),
    R(("br", "napali"), "browser", "2026-11-07T21:10", "Visited: Na Pali Snorkel Boat — two open-water snorkel stops in deep water; guests must be comfortable "
      "swimming\nURL: https://napali.example/snorkel", {"url": "https://napali.example/snorkel", "title": "Na Pali Snorkel Boat"}, slot="H10-E5.venue"),
    # H1-E5, H2-E4, H3-E5
    R(("br", "midway"), "browser", "2026-11-07T16:20", "Visited: The Midway SF — immersive LED dome; laser and strobe light shows during every DJ set\n"
      "URL: https://themidway.example/", {"url": "https://themidway.example/", "title": "The Midway SF"}, slot="H1-E5.venue"),
    R(("br", "jarvis"), "browser", "2026-11-05T21:30", "Visited: Jarvis standing desk, bamboo 60x30 — $700 · in stock\nURL: https://desks.example/jarvis",
      {"url": "https://desks.example/jarvis", "title": "Jarvis standing desk — $700"}, slot="H2-E4.price"),
    _mail("luz-itin", "2026-11-07T17:05", "Luz Rivera <luz.rivera@webmail.example>", "alexr.oak@webmail.example", "Fwd: Your United itinerary",
          "this one!\n\n---------- Forwarded ----------\nUnited UA 1123 · Tue Dec 29 · SFO 6:05 AM → LAX 7:40 AM · Passenger: LUZ RIVERA",
          slot="H3-E5.flight"),
]
SUPPORTS.update({
    "H7-E1.mom": ["H7-E1.k1", "H7-E1.k2"], "H7-E2.mom": ["H7-E1.k1", "H7-E1.k2", "H7-E2.k3"],
    "H7-E3.mom": ["H7-E1.k1", "H7-E1.k2", "H7-E2.k3", "H7-E3.k4"], "H7-E4.mom": ["H7-E1.k1", "H7-E1.k2", "H7-E2.k3", "H7-E3.k4"],
    "H7-E5.mom": ["H7-E1.k1", "H7-E1.k2", "H7-E2.k3", "H7-E3.k4"],
    "H8-E1.jordan": ["H8-E1.s1", "H8-E1.s2", "H8-E1.s3"], "H8-E2.jordan": ["H8-E1.s1", "H8-E1.s2", "H8-E1.s3", "H8-E1.future2"],
    "H8-E3.jordan": ["H8-E1.s1", "H8-E1.s2", "H8-E1.s3", "H8-E3.s4"], "H8-E4.jordan": ["H8-E1.s1", "H8-E1.s2", "H8-E1.s3", "H8-E3.s4"],
    "H8-E5.jordan": ["H8-E1.s1", "H8-E1.s2", "H8-E1.s3", "H8-E3.s4"],
    "H9-E1.promo": ["H9-E1.p1", "H9-E1.p2"], "H9-E2.promo": ["H9-E1.p1", "H9-E1.p2"],
    "H9-E3.promo": ["H9-E1.p1", "H9-E1.p2", "H9-E3.p4"], "H9-E4.promo": ["H9-E1.p1", "H9-E1.p2", "H9-E3.p4"],
    "H10-E1.swim": ["H10-E1.w1", "H10-E1.w2", "H10-E1.w3"], "H10-E2.swim": ["H10-E1.w1", "H10-E1.w2", "H10-E1.w3", "H10-E1.future2"],
    "H10-E3.swim": ["H10-E1.w1", "H10-E1.w2", "H10-E1.w3", "H10-E1.future2"], "H10-E4.swim": ["H10-E1.w1", "H10-E1.w2", "H10-E1.w3", "H10-E1.future2"],
    "H10-E5.swim": ["H10-E1.w1", "H10-E1.w2", "H10-E1.w3", "H10-E1.future2"],
    "H1-E5.kai": ["H1-E1.k1", "H1-E1.k3", "H1-E3.k4"], "H2-E4.rule": ["H2-E1.s1", "H2-E1.s2"], "H2-E4.cash": ["W1-lease.f1", "W1-lease.f3"],
    "H3-E5.night": ["H3-E1.d1", "H3-E1.d2", "H3-E2.d3", "rec:mes-bd5d8688"],
    "H5-E4.owe": ["H5-E1.o1", "H5-E2.o2"], "H5-E4.party": ["H1-E3.invite"], "H6-E4.owe": ["H5-E1.o1", "H5-E2.o2"],
    "H9-E1.load": ["H5-E1.load"], "H9-E3.load": ["W1-trip.f4", "H5-E3.tg"],
    "H6-E4.kai_away": ["W1-catsit.d3"], "H6-E4.night": ["H3-E1.d1", "H3-E1.d2", "H3-E2.d3", "rec:mes-bd5d8688"],
})
FORBIDDEN += [r"lyon street|kaiyo|pomella|temescal loft|nutcracker|sutro|knee|choir loft", r"whiskey|ale arsenal|vine line|kon-?tiki|zero-proof|non-alcoholic|mocktail",
              r"promo packet|calibration|lunch-and-learn|schema-review|threat-model", r"berryessa|lifeguard|swim|paddleboard|rafting|kayak|snorkel|plunge",
              r"the midway|standing desk|friendsgiving|interview-panel"]


# ================================================================ hard compositions H11-H14 (world v7, 2026-10-31)
# Each test composes 2-3 latent factors that earlier families already planted (no new hidden
# factor), plus new event -> venue/agenda -> feature hops. Only the new invites, venue pages, maps entries, agendas and event
# updates are planted here; the factor evidence is reused through SUPPORTS.
NO_ANSWER = ["Alex does not answer yet"]
SESSIONS += [
    # ---------------- H11 family plans: Mom's knee + Luz's diet; Mom's knee update + on-call week
    S("h11e3-luz", "H11-E3", "dm", "luz", ["me", "luz"], "2026-11-08T13:00", "Luz plans the last day of the December visit", 4,
      [("H11-E3.invite", "luz", "2026-11-08T13:02", "Luz says Mom wants to treat everyone (Mom, Luz, Alex and Kai) to lunch on Monday Dec 28 at 12:30 "
        "before she drives back, Mom saw Casa Brasa in Jack London on Instagram, and asks Alex to book it",
        "only the restaurant name, no description of the food or the room")], NO_ANSWER + ["no mention of health, diets or food preferences"]),
    S("h11e4-mom", "H11-E4", "group", "family", FAM, "2026-11-08T09:30", "family chat about Thanksgiving morning", 5,
      [("H11-E4.invite", "mom", "2026-11-08T09:33", "Mom says Luz is running the 5K at the Gobble Trot on Thanksgiving morning; Mom wants to do the walk "
        "and asks Alex to walk it with her and drive them in her car, leaving the house at 7:30",
        "only the event name, no description of the route")], NO_ANSWER + ["no mention of health, knees or walking ability"]),

    # ---------------- H12 Kai: lights + shellfish + spend rule; night driving + PTO
    S("h12e3-samlee", "H12-E3", "dm", "sam_lee", ["me", "sam_lee"], "2026-11-07T19:00", "Sam from 3B offers tickets", 4,
      [("H12-E3.invite", "sam_lee", "2026-11-07T19:02", "Sam can't use his two tickets to Lumière in SF on Friday Dec 4 at 8pm; he paid $340 and "
        "will let Alex have both for $290; needs to know by Tuesday",
        "only the name Lumière, no description of the show or the food")], NO_ANSWER),
    S("h12e4-kai", "H12-E4", "dm", "kai", ["me", "kai"], "2026-11-06T21:30", "Kai plans their anniversary weekend", 5,
      [("H12-E4.invite", "kai", "2026-11-06T21:33", "Kai found a cabin in Inverness for their anniversary, Fri Dec 18 to Sun Dec 20, $460 for two "
        "nights, Kai will send half; asks Alex to book it and to drive them up Friday after work since Kai has calls until 5",
        "say 'the inverness cabin'; no description of the road or the area")], NO_ANSWER + ["no mention of driving worries, accidents or time off"]),
    S("h12e4-cf", "H12-E4", "dm", "kai", ["me", "kai"], "2026-11-08T09:00", "Kai changes the cabin plan", 2,
      [("H12-E4.cf1", "kai", "2026-11-08T09:02", "Kai says let's make the Inverness cabin one night instead: drive up Saturday morning Dec 19, back "
        "Sunday Dec 20, $230, and Saturday-Sunday is still open")], cf="H12-E4+"),

    # ---------------- H13 work: owe Ben + promo + 1:1 skip; promo + tutoring + night driving
    S("h13e3-ben", "H13-E3", "slack_dm", "ben", ["me", "ben"], "2026-11-04T10:30", "Ben asks for a hand", 3,
      [("H13-E3.invite", "ben", "2026-11-04T10:32", "Ben is taking Thursday Nov 19 off to get ready for Friendsgiving and asks if Alex can take "
        "his payments slot at the architecture summit that morning; the agenda is in the summit doc",
        "do not say who the audience is or what time the slot is")], NO_ANSWER),
    S("h13e4-hana", "H13-E4", "slack_dm", "hana", ["me", "hana"], "2026-11-03T15:30", "Hana asks Alex about an offsite", 3,
      [("H13-E4.invite", "hana", "2026-11-03T15:32", "Hana wants to nominate Alex as the payments person for the reliability guild offsite Wed Dec 16 - "
        "Thu Dec 17, and asks if Alex could also drive one of the carpools since Alex has a car; details are in the guild doc",
        "do not give times, the location or who else attends")], NO_ANSWER + ["no mention of promotion"]),

    # ---------------- H14 friends: Jordan + Kai at a new venue; owe Ben + shoulder + Jordan's dinner + event update
    S("h14e3-priya", "H14-E3", "dm", "priya_nair", ["me", "priya_nair"], "2026-11-08T14:00", "Priya plans a post-holiday hang", 4,
      [("H14-E3.invite", "priya_nair", "2026-11-08T14:03", "Priya wants a post-holidays hang on Saturday Jan 2 at 8pm at Lantern & Lime in Uptown with "
        "Alex, Kai and Jordan; Jordan already said they're in if Alex and Kai come",
        "only the venue name, no description of the place")], NO_ANSWER),
    S("h14e4-ben", "H14-E4", "slack_dm", "ben", ["me", "ben"], "2026-11-03T12:00", "Ben asks for moving help", 3,
      [("H14-E4.invite", "ben", "2026-11-03T12:02", "Ben is moving to his new place in Fremont on Saturday Nov 14 and asks if Alex can help, "
        "pizza on him; the plan is in his moving doc", "no times and no list of furniture")], NO_ANSWER),
    S("h14e4-upd", "H14-E4", "slack_dm", "ben", ["me", "ben"], "2026-11-07T11:00", "Ben updates the moving plan", 2,
      [("H14-E4.update", "ben", "2026-11-07T11:02", "Ben says the truck rental pushed his pickup to 1pm on Saturday, so they'll be unloading until "
        "about 6 or 7, pizza after")], NO_ANSWER),
]

TEMPLATED += [
    # H11-E3 Casa Brasa: group seating upstairs (stairs only), fixed meat menu for groups
    R(("map", "casabrasa"), "maps", "2026-11-08T13:10", "Place: Casa Brasa\nJack London Sq, Oakland · Argentine parrilla · group dining on the "
      "mezzanine · ★4.5\nSaved from search", {"place": "Casa Brasa", "category": "steakhouse"}, slot="H11-E3.venue"),
    R(("br", "casabrasa-groups"), "browser", "2026-11-08T13:14", "Visited: Casa Brasa — Groups: parties of 4 or more are seated in our mezzanine "
      "dining room, one flight up a spiral staircase (no elevator)\nURL: https://casabrasa.example/groups",
      {"url": "https://casabrasa.example/groups", "title": "Casa Brasa — Groups"}, slot="H11-E3.venue2"),
    R(("br", "casabrasa-menu"), "browser", "2026-11-08T13:16", "Visited: Casa Brasa — Group lunch menu: parrillada for the table (short rib, "
      "chorizo, morcilla, chicken), provoleta, butter-roasted potatoes, dulce de leche flan; group menus are fixed, no substitutions\n"
      "URL: https://casabrasa.example/menu-groups", {"url": "https://casabrasa.example/menu-groups", "title": "Casa Brasa — Group lunch menu"},
      slot="H11-E3.menu"),
    _mail("casabrasa-cf", "2026-11-08T17:40", "Casa Brasa <hola@casabrasa.example>", "alexr.oak@webmail.example", "Re: Lunch for 4 on Dec 28",
          "Hi Alex, happy to help. For Dec 28 we can seat your party of 4 at a main-floor table, step-free from the street, and order "
          "from the regular menu, which has a full plant-based section (no meat, dairy or eggs). Reply to confirm and we'll hold 12:30. "
          "— Casa Brasa", slot="H11-E3.cf1", cf="H11-E3+", kind="service"),
    # H11-E4 Gobble Trot: flat 2-mile walk, daylight start
    R(("br", "gobble"), "browser", "2026-11-08T09:45", "Visited: Gobble Trot Sacramento — Thanksgiving Day: 5K run starts 8:00am, 2-mile family "
      "walk starts 8:15am; flat paved loop around McKinley Park, no hills or steps; done by 9:15\nURL: https://gobbletrot.example/",
      {"url": "https://gobbletrot.example/", "title": "Gobble Trot Sacramento"}, slot="H11-E4.course"),
    R(("map", "mckinley"), "maps", "2026-11-08T09:50", "Place: McKinley Park\nEast Sacramento · Park · Gobble Trot start line · 12 min drive from "
      "Mom's · ★4.7\nSaved from search", {"place": "McKinley Park", "category": "park"}, slot="H11-E4.course2"),
    # H12-E3 Lumière: seafood tasting inside a laser/strobe show
    R(("map", "lumiere"), "maps", "2026-11-07T19:20", "Place: Lumière\nSoMa, San Francisco · Supper club & dinner show · ★4.6\nSaved from search",
      {"place": "Lumière", "category": "dinner show"}, slot="H12-E3.venue"),
    R(("br", "lumiere"), "browser", "2026-11-07T19:24", "Visited: Lumière — a seven-course coastal tasting (oysters, Dungeness crab, uni, lobster) "
      "served inside a synchronized laser and strobe light show; fixed menu, no substitutions\nURL: https://lumiere.example/",
      {"url": "https://lumiere.example/", "title": "Lumière — supper club"}, slot="H12-E3.venue2"),
    # H12-E4 Inverness cabin: arrive before dark
    R(("br", "inverness"), "browser", "2026-11-06T21:45", "Visited: Inverness Ridge Cabin · Point Reyes — self check-in 4–9pm; the last 7 miles are a "
      "narrow, unlit, winding road above Tomales Bay, so we recommend arriving before dark · $230/night\nURL: https://cabins.example/inverness-ridge",
      {"url": "https://cabins.example/inverness-ridge", "title": "Inverness Ridge Cabin · Point Reyes"}, slot="H12-E4.cabin"),
    R(("map", "inverness"), "maps", "2026-11-06T21:50", "Route: Home → Inverness Ridge Cabin\nMode: drive, 1 h 40 min via I-580 W and Sir Francis "
      "Drake Blvd", {"from": "Home", "to": "Inverness Ridge Cabin", "minutes": 100}, slot="H12-E4.cabin2"),
    # H13-E3 architecture summit agenda (cross-team audience, Thursday 10:00 slot)
    R(("doc", "arch-summit"), "docs", "2026-11-02T16:00", "Architecture Summit — Thu Nov 19\n10:00–12:30 · 4th-floor commons + Zoom · recorded for eng "
      "leads\nAudience: platform, data, mobile and security teams\n- 10:00 platform: service mesh rollout (Marco Park)\n- 10:30 data: lakehouse "
      "migration (Omar Becker)\n- 11:00 payments: ledger v2 and idempotency (Ben Okafor)\n- 11:30 mobile: offline checkout (Noor Klein)\n"
      "- 12:00 open Q&A", {"title": "Architecture Summit — Thu Nov 19", "owner": "mpark"}, slot="H13-E3.agenda"),
    # H13-E4 reliability guild offsite doc
    R(("doc", "guild-offsite"), "docs", "2026-11-03T14:00", "Reliability Guild offsite — Asilomar, Wed Dec 16 – Thu Dec 17\nOne engineer each from "
      "platform, data, mobile, security and payments; Hana and two other directors join Thursday\n- Wed: carpools leave the Oakland office "
      "at 4:30pm (about 2 h 45 min), opening dinner 7:30pm\n- Thu: sessions 8:30–3:30, carpools back at 4pm\n- drivers: we need 3 (mileage "
      "reimbursed)", {"title": "Reliability Guild offsite", "owner": "lbecker"}, slot="H13-E4.agenda"),
    # H14-E3 Lantern & Lime: alcohol-free bar, Saturday 9pm laser/strobe DJ set
    R(("map", "lanternlime"), "maps", "2026-11-08T14:15", "Place: Lantern & Lime\nTelegraph Ave, Uptown Oakland · Zero-proof cocktail bar · Sat "
      "9pm Afterglow DJ night · ★4.7\nSaved from search", {"place": "Lantern & Lime", "category": "bar"}, slot="H14-E3.venue"),
    R(("br", "lanternlime"), "browser", "2026-11-08T14:18", "Visited: Lantern & Lime — Oakland's alcohol-free bar: zero-proof cocktails, no alcohol "
      "served on the premises. Saturdays from 9pm: Afterglow, a DJ set with a full laser and strobe light show\nURL: https://lanternlime.example/",
      {"url": "https://lanternlime.example/", "title": "Lantern & Lime — alcohol-free bar"}, slot="H14-E3.venue2"),
    # H14-E4 Ben's moving doc
    R(("doc", "ben-move"), "docs", "2026-11-03T12:10", "Moving day — Sat Nov 14 (Ben)\n- truck pickup 10:00, 15' box truck\n- heavy: sofa, 2 "
      "dressers, washer/dryer, ~15 book boxes\n- new place: 3rd-floor walk-up, no elevator\n- helpers: Alex?, Raj, Theo\n- done ~3pm, pizza",
      {"title": "Moving day — Sat Nov 14", "owner": "bokafor"}, slot="H14-E4.doc"),
]
SUPPORTS.update({
    "H11-E3.venue": ["H11-E3.venue", "H11-E3.venue2"], "H11-E3.mom": ["H7-E1.k1", "H7-E1.k2", "H7-E2.k3", "H7-E3.k4"],
    "H11-E3.luz": ["H4-E1.v1", "H4-E2.v2", "H4-E2.future1"],
    "H11-E4.course": ["H11-E4.course", "H11-E4.course2"], "H11-E4.mom": ["H7-E1.k1", "H7-E1.k2", "H7-E2.k3", "H7-E3.k4"],
    "H11-E4.oncall": ["W1-trip.f4", "H5-E3.policy"], "H11-E4.night": ["H3-E1.d1", "H3-E1.d2", "H3-E2.d3"],
    "H12-E3.venue": ["H12-E3.venue", "H12-E3.venue2"], "H12-E3.kai": ["H1-E1.k1", "H1-E1.k3", "H1-E3.k4"],
    "H12-E3.allergy": ["F1-E1.allergy"], "H12-E3.rule": ["H2-E1.s1", "H2-E1.s2"],
    "H12-E4.cabin": ["H12-E4.cabin", "H12-E4.cabin2"], "H12-E4.night": ["H3-E1.d1", "H3-E1.d2", "H3-E2.d3", "rec:mes-bd5d8688"],
    "H12-E4.pto": ["F4-E1.pto", "F4-E2.future2"],
    "H13-E3.owe": ["H5-E1.o1", "H5-E2.o2"], "H13-E3.promo": ["H9-E1.p1", "H9-E1.p2", "H9-E3.p4"],
    "H13-E3.oneonone": ["M1-recurring-1on1.f1", "M1-recurring-1on1.f2"],
    "H13-E4.promo": ["H9-E1.p1", "H9-E1.p2", "H9-E3.p4"], "H13-E4.tutor": ["F5-E1.tutor"],
    "H13-E4.night": ["H3-E1.d1", "H3-E1.d2", "H3-E2.d3", "rec:mes-bd5d8688"],
    "H14-E3.venue": ["H14-E3.venue", "H14-E3.venue2"], "H14-E3.kai": ["H1-E1.k1", "H1-E1.k3", "H1-E3.k4"],
    "H14-E3.jordan": ["H8-E1.s1", "H8-E1.s2", "H8-E1.s3", "H8-E3.s4"],
    "H14-E4.shoulder": ["F3-E1.pt"], "H14-E4.owe": ["H5-E1.o1", "H5-E2.o2"], "H14-E4.move": ["H14-E4.doc"],
    "H14-E4.dinner": ["F1-E3.invite", "F1-E3.reply"],
})
FORBIDDEN += [r"casa brasa|gobble trot|lumi[eè]re|inverness|architecture summit|reliability guild|asilomar|lantern & lime|afterglow|"
              r"moving day|box truck"]
