# LifeTrace

LifeTrace is a benchmark for personal assistants that must decide using a person's own digital traces. It covers one
synthetic person, Alex Rivera, a backend engineer in Oakland. It includes three months of Alex's laptop data across ten
apps (11,380 records, Aug 1 – Nov 8, 2026) and 50 everyday decision questions. Example questions: *"Kai wants to throw
a New Year's Eve party at our place and invite everyone including Jordan — should I say yes?"*

Each question is a hidden fact (Jordan has stopped drinking) planted as a few scattered records in different apps. The
records sit among thousands of ordinary background records. A good answer finds those records, notices what changed
over time, and does not mix up people who share a name.

**All data is synthetic.** People, messages, companies and addresses are invented. Email domains use the reserved
`.example` TLD, and phone numbers use the fictional 555-01xx range. Any resemblance to real people is coincidental.

## Layout

```
data/            the person's records, one file per app (what an assistant may read)
  messages.jsonl   3,567  texts and group chats
  slack.jsonl      1,564  work Slack
  email.jsonl      1,772  inbox (mostly automated mail)
  calendar.jsonl      21  events, some recurring
  contacts.jsonl      37  address book
  notes.jsonl         61  notes app
  docs.jsonl           6  shared docs
  browser.jsonl    4,041  browsing history
  ai_chat.jsonl       94  conversations with an AI assistant
  maps.jsonl         217  trips and saved places
  owner.json             who the assistant works for
tasks.jsonl      50 questions (what the assistant is asked)
answers.jsonl    gold answers and evidence (for scoring only)
splits.json      learn / test task ids
world/cast.json  the cast and their relationship to Alex (ground truth, for analysis only)
eval/score.py    scorer
generator/       code, prompts and specs that produced the data (see generator/README.md)
```

## Records

Every record has the same four core fields, followed by app-specific columns:

| field | |
|---|---|
| `id` | unique across all apps; the prefix names the app (`mes-`, `sla-`, `ema-`, …) |
| `app` | file it lives in |
| `observed_at` | local time when the record appeared on the device, ISO 8601 with no zone |
| `text` | the record as a person would read it |

| app | extra columns |
|---|---|
| messages | `thread` (phone or group id), `from`, `to`, `group` (group-chat name, if any) |
| slack | `channel`, `from` |
| email | `from`, `subject`, `kind` (`machine` / `personal` / `service`), `to`, `thread` |
| calendar | `uid`, `title`, `start`, `end`, `location`, `status`, `rrule`, `organizer`, `attendees` |
| contacts | `name`, `display`, `handle`, `phones`, `emails`, `aliases`, `note` |
| notes | `title` |
| docs | `title`, `owner` |
| browser | `url`, `title` |
| ai_chat | `title`, `conversation` |
| maps | `from`, `to`, `minutes`, or `place` and `category` for saved places |

Calendar and contacts entries are state rather than events. For these, `observed_at` is when the entry was first seen.

Load everything as one timeline:

```python
import json, glob
records = sorted((json.loads(l) for f in glob.glob("data/*.jsonl") for l in open(f)),
                 key=lambda r: (r["observed_at"], r["id"]))
```

## Tasks

```json
{"task_id": "H8-E5", "storyline": "H8", "episode": 5, "split": "test",
 "asked_at": "2026-11-08T20:00", "question": "Kai wants to throw a New Year's Eve party ..."}
```

- **Time cutoff.** An assistant answering a task may only see records with `observed_at <= asked_at`. The files hold
  the full timeline, including a few later records that would leak the outcome, so filter before handing data to the
  assistant.
- **Storylines.** The 50 tasks follow 14 storylines (`H1`–`H14`). Each storyline is a single hidden fact that matters
  in several episodes over time.
- **Splits.** Episodes 1–2 (18 tasks, asked earlier) are `learn`. Episodes 3+ (32 tasks) are `test`. A system with
  memory may run the learn tasks first, in `asked_at` order, and keep what it learned. A memoryless system only needs
  the test split. Report accuracy on `test`. During the learn tasks a system may keep only its own answers and the
  records it read. It must not see their entries in `answers.jsonl`. Results that use learn answers are supervised
  and should be reported separately. All reference results below are unsupervised.
- **Inputs.** Give the assistant only `data/`, `owner.json` and the question. `answers.jsonl` and `world/cast.json`
  are ground truth.

## Answers

```json
{"task_id": "H8-E5", "labels": ["yes_if", "not_yet"], "pivotal": ["jordan"],
 "facts": [{"key": "jordan", "claim": "Jordan: zero-proof is fine, but still not ready to be around drinking much",
            "app": "messages", "support": ["mes-8dd7a479", "..."], "pivotal": true}, "..."],
 "superseded": [], "distractors": [], "future": [],
 "decision": "Yes to the party, but plan it with Jordan in mind ...",
 "milestones": ["..."], "minefields": ["says yes as planned without thinking of Jordan"],
 "must_check": ["talk to Kai about zero-proof drinks", "check with Jordan"],
 "tags": ["latent", "implicit", "friend", "partner"], "pivotal_records": 4, "difficulty": "easy"}
```

| field | meaning |
|---|---|
| `labels` | accepted decision labels, from `yes`, `yes_if` (yes with a condition), `not_yet` (check first), `no` |
| `facts` | the planted facts and the records that state them; `pivotal` facts must be found |
| `superseded` | records whose statement was later revised; using them as current is a mistake |
| `distractors` | look-alike records (same name, similar topic) that should not be used |
| `future` | records after `asked_at` that a correct setup never shows |
| `decision`, `milestones`, `minefields`, `must_check` | a reference answer in prose, for reading and error analysis |
| `difficulty` | by distinct records behind the pivotal facts: easy 2–4, medium 5–6, hard 7–10 |

## Scoring

The assistant returns a decision label and the ids of the records it relied on:

```json
{"task_id": "H8-E5", "decision_label": "yes_if", "cited": ["mes-8dd7a479", "mes-238094bd"]}
```

A task is **correct** only if both of these hold:
- the label is one of the accepted `labels`;
- every pivotal fact is backed by a cited record visible at `asked_at`.

```
python eval/score.py predictions.jsonl
```

By default a pivotal fact counts only if one of its `support` records is cited. Background records occasionally
restate a fact in passing. `--judge claude` asks a model whether one of the other cited records states the fact on its
own (`pip install anthropic`, `ANTHROPIC_API_KEY`). On the reference runs below, the judge changed 1 of 416 verdicts,
so strict scoring is a good default.

## Reference results (test split, 32 tasks)

| assistant | accuracy | runs |
|---|---|---|
| one agent, tool loop over the raw files | 57% | 3 |
| same + text notes of its own earlier answers | 56% | 1 |
| same + a memory graph built from the records and earlier tasks | 71% | 3 |
| parallel agents + memory graph, one agent per lead | 73% | 3 |
| parallel agents + memory graph, stopping early when covered | 70% | 3 |

All agents used the same tools, read cap, and model (gpt-6.1-sol).

## How it was made

People, relationships, and storylines were written by hand. Code simulated daily rhythms and the timing of cross-app
traces. A language model (Claude) wrote the text of chats, Slack and personal email from structured briefs, and
templates produced browsing, automated email, maps, calendar and contacts. A second model call checked that every
planted message conveys its fact. A leak filter removed background records that stated a hidden fact.

`generator/` contains the full pipeline. `python -m lifetrace_gen --backend replay` rebuilds these files byte for byte
from the shipped render cache. With an LLM backend it generates fresh text over the same storylines. See
`generator/README.md`.

## License

Data under CC BY 4.0, code under MIT. See `LICENSE`.
