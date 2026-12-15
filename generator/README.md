# LifeTrace generator

This is the code, prompts and task specifications that produced LifeTrace. One command runs the whole pipeline and
writes a benchmark directory in the released format: `data/`, `tasks.jsonl`, `answers.jsonl`, `splits.json` and
`world/cast.json`.

```bash
cd generator
pip install -r requirements.txt

# 1. Rebuild the released data exactly, with no LLM calls (uses the shipped render cache)
python -m lifetrace_gen --out runs/replay --backend replay

# 2. Generate fresh text with the Anthropic API
export ANTHROPIC_API_KEY=...
python -m lifetrace_gen --out runs/new --backend anthropic [--model claude-sonnet-5-5]

# 2b. ...or the OpenAI API (or any OpenAI-compatible endpoint via OPENAI_BASE_URL)
export OPENAI_API_KEY=...
python -m lifetrace_gen --out runs/new --backend openai [--model gpt-6.1-terra]

# 2c. ...or through the Claude Code CLI (`claude -p`), billed to the CLI's login
python -m lifetrace_gen --out runs/new --backend claude-cli
```

The released text was written by Claude Sonnet. Other models keep the same structure but write in their own style.

**Output.** `runs/<name>/lifetrace-bench/` has the same layout as the repository root. Score against it with
`python ../eval/score.py predictions.jsonl --root runs/<name>/lifetrace-bench`. Internal files (annotations,
counterfactual variants, the audit report) are in `runs/<name>/build/`.

**Replay vs fresh.**
- Replay reproduces the released files byte for byte.
- A fresh run keeps everything except the wording of LLM-written messages: the same people, storylines, record ids,
  timestamps, planted facts and gold answers. Message text, and which background records the leak filter drops, will
  differ.
- Record ids come from session ids and message positions, so the gold evidence ids stay valid as long as each planted
  message lands at the same position. The renderer enforces this.

**Cost and time.** A fresh run makes about 1,400 rendering calls plus verification and leak-filter calls. In a small
test through the Claude Code CLI with Sonnet, two sessions (one planted, one background) cost $0.04. That suggests
roughly $20–40 and about an hour for a full run at the default concurrency of 8. Re-running with the same `--cache`
resumes where it stopped and reuses finished sessions.

## Pipeline

| Step | What | How | Where |
|---|---|---|---|
| 1. People | Alex plus 52 others: names, relationships, contact details, speaking style; groups and Slack channels | hand-written, seeded | `world.py` |
| 2. World facts | About 20 dated facts about Alex's life (e.g. no driving after dark since Aug 3) that background text must not contradict or mention | hand-written | `world_facts.py` |
| 3. Storylines | 14 hidden facts (`H1`–`H14`), each recurring over several episodes (questions). Each episode lists its question, the facts that decide it (claim, app, time) and a gold answer | hand-written | `specs/tasks.yaml` |
| 4. Planted records | Each fact becomes one or more *slots*. A slot sits in a chat/Slack/email session with a speaker and exact time (`SESSIONS`), or is a templated browser page, calendar event, doc or email (`TEMPLATED`) | hand-written | `plots.py` |
| 5. Daily rhythm | Background activity for every day: who talks to whom, when, on which app (weekday/weekend rates, hour-of-day curves, reply gaps), plus browsing, automated email, trips, notes | code, seeded | `background.py` |
| 6. Text | One LLM call per conversation session turns a structured brief (medium, participants and styles, topic, length, required slots, things never to mention) into messages. Each slot message is checked by a second LLM call and re-generated up to 4 times until it conveys its fact | LLM | `render.py` |
| 7. Assembly | Timestamps, record formatting, consistency fixes (e.g. no evening drives after Aug 3), de-duplication, the time window, gold evidence ids | code | `build.py` |
| 8. Leak filter | For each hidden fact, the 40 most similar background records are shown to an LLM, which flags any that state the fact. Flagged records are dropped and the world is re-assembled from cache | LLM | `leak_filter.py` |
| 9. Audit | Slot coverage, pivotal evidence visible before each question, regex leak candidates, calendar collisions, and a format probe (can format alone tell planted from background?) | code | `audit.py` → `build/audit.md` |
| 10. Export | The released format: records split by app, tasks and answers separated | code | `export.py` |

The prompts are plain strings in the code:
- `SYSTEM` and `build_prompt` in `render.py` write the messages.
- `VERIFY_SYS` in `render.py` checks each planted message.
- `CHECK` in `leak_filter.py` flags leaks.

None of the prompts contain task-specific examples.

## How the learn-episode outcomes were made

After each learn episode (episodes 1–2), a few records show what Alex did ("gonna skip the river but i'll meet you all
at the bbq after"). These are the `future*` slots in `plots.py`. They were written by hand together with the gold
answers and rendered by the LLM like any other slot. They always follow the gold decision. They are not sampled from
a model of Alex's behavior.

## Changing the world

- **New people or styles:** edit `world.py`.
- **A new storyline:** add tasks to `specs/tasks.yaml` and their slots to `plots.py`. A slot id is
  `<task id>.<fact id>`. Facts reused across episodes are mapped in `SUPPORTS`. Add the hidden fact to `HIDDEN` in
  `leak_filter.py`, and add keywords that background text must avoid to `FORBIDDEN` (in `plots.py`) and
  `AVOID_EXTRA` (in `world_facts.py`).
- **A different person:** replace the cast, the world facts and the storylines. The simulator, renderer, checks and
  exporter do not depend on Alex.

Only the 50 `H` tasks are exported. The specs also contain earlier task sets (`W1`, `M1`, `F1`–`F7`, and
counterfactual variants) that we did not release. Their planted records are still part of the world, as extra
storylines in the background.
