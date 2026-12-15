"""Generate LifeTrace end to end: build the world -> drop background that leaks hidden facts -> audit -> export.

  python -m lifetrace_gen --out runs/replay --backend replay          # rebuild the released data from the shipped cache
  python -m lifetrace_gen --out runs/new --backend anthropic          # fresh text (needs ANTHROPIC_API_KEY)
  python -m lifetrace_gen --out runs/new --backend openai             # fresh text (needs OPENAI_API_KEY)
  python -m lifetrace_gen --out runs/new --backend claude-cli         # fresh text via the Claude Code CLI

Output: <out>/lifetrace-bench/ in the benchmark format, plus <out>/build/ (internal files, audit report).
"""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from .audit import audit
from .build import ROOT, build
from .export import export
from .leak_filter import find_leaks
from .llm import make_llm

SHIPPED_CACHE, SHIPPED_DROPS = ROOT / "cache" / "render_cache.json", ROOT / "cache" / "drops.json"


async def run(a):
    out = Path(a.out)
    build_dir = out / "build"
    llm = make_llm(a.backend, a.model, a.concurrency)
    replay = a.backend == "replay"
    cache = Path(a.cache) if a.cache else (SHIPPED_CACHE if replay else out / "render_cache.json")
    if replay:   # the shipped cache comes with the leak filter's verdicts on that same text
        drops = set(json.loads(SHIPPED_DROPS.read_text()))
        await build(build_dir, llm, cache, drops)
    else:
        await build(build_dir, llm, cache)
        if not a.skip_leak_filter:
            leaks = await find_leaks(build_dir, llm)
            (build_dir / "leaks.json").write_text(json.dumps(leaks, indent=1))
            drops = {h["id"] for hits in leaks.values() for h in hits}
            print(f"[leaks] {len(drops)} background records state a hidden fact; rebuilding without them (cached, no new calls)")
            await build(build_dir, make_llm("replay", None), cache, drops)
    audit(build_dir)
    export(build_dir, out / "lifetrace-bench")
    print(f"[llm] {llm.summary()}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--backend", choices=["replay", "anthropic", "openai", "claude-cli"], default="replay")
    ap.add_argument("--model", help="model id (anthropic default claude-sonnet-5-5; openai default gpt-6.1-terra; claude-cli default sonnet)")
    ap.add_argument("--cache", help="render cache file (default: the shipped cache for replay, <out>/render_cache.json otherwise); "
                                    "an existing cache is reused, so an interrupted run resumes where it stopped")
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--skip-leak-filter", action="store_true")
    asyncio.run(run(ap.parse_args()))


if __name__ == "__main__":
    main()
