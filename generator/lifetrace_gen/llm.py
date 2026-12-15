"""LLM backends for rendering and checks. Every backend exposes `json_call(system, user, **_) -> (dict, usage)`.

  anthropic   Anthropic API (needs ANTHROPIC_API_KEY and `pip install anthropic`)
  openai      OpenAI API or any compatible endpoint (needs OPENAI_API_KEY, optional OPENAI_BASE_URL; `pip install openai`)
  claude-cli  the Claude Code CLI (`claude -p`), billed to the CLI's own login
  replay      no LLM at all: every call must already be in the render cache
"""
from __future__ import annotations

import asyncio
import json


class CacheMiss(RuntimeError):
    pass


def first_json(text: str) -> dict:
    i = text.find("{")
    if i < 0:
        raise ValueError(f"no JSON in output: {text[:200]}")
    obj, _ = json.JSONDecoder().raw_decode(text[i:])   # first object only; models sometimes append a second
    return obj


class AnthropicLLM:
    def __init__(self, model: str, concurrency: int = 8, max_tokens: int = 4096):
        import anthropic
        self.client, self.model, self.max_tokens = anthropic.AsyncAnthropic(), model, max_tokens
        self.sem = asyncio.Semaphore(concurrency)
        self.calls, self.input_tokens, self.output_tokens = 0, 0, 0

    async def json_call(self, system: str, user: str, **_):
        async with self.sem:
            err = None
            for attempt in range(3):
                try:
                    msg = await self.client.messages.create(
                        model=self.model, max_tokens=self.max_tokens, system=system,
                        messages=[{"role": "user", "content": user + ("" if attempt == 0 else "\n\nReturn valid JSON only.")}])
                    self.calls += 1
                    self.input_tokens += msg.usage.input_tokens
                    self.output_tokens += msg.usage.output_tokens
                    return first_json("".join(b.text for b in msg.content if b.type == "text")), {}
                except ValueError as ex:
                    err = ex
            raise RuntimeError(f"no valid JSON after 3 attempts: {err!r}")

    def summary(self) -> str:
        return f"{self.calls} calls, {self.input_tokens:,} input / {self.output_tokens:,} output tokens ({self.model})"


class OpenAILLM:
    def __init__(self, model: str, concurrency: int = 8, max_tokens: int = 4096, reasoning_effort: str | None = "low"):
        import openai
        self.client, self.model, self.max_tokens, self.effort = openai.AsyncOpenAI(), model, max_tokens, reasoning_effort
        self.sem = asyncio.Semaphore(concurrency)
        self.calls, self.input_tokens, self.output_tokens = 0, 0, 0

    async def json_call(self, system: str, user: str, **_):
        async with self.sem:
            err = None
            for attempt in range(3):
                try:
                    resp = await self.client.chat.completions.create(
                        model=self.model, response_format={"type": "json_object"}, max_completion_tokens=self.max_tokens,
                        **({"reasoning_effort": self.effort} if self.effort else {}),
                        messages=[{"role": "system", "content": system},
                                  {"role": "user", "content": user + ("" if attempt == 0 else "\n\nReturn valid JSON only.")}])
                    self.calls += 1
                    self.input_tokens += resp.usage.prompt_tokens
                    self.output_tokens += resp.usage.completion_tokens
                    return first_json(resp.choices[0].message.content or ""), {}
                except ValueError as ex:
                    err = ex
            raise RuntimeError(f"no valid JSON after 3 attempts: {err!r}")

    def summary(self) -> str:
        return f"{self.calls} calls, {self.input_tokens:,} input / {self.output_tokens:,} output tokens ({self.model})"


class ClaudeCLI:
    def __init__(self, model: str = "sonnet", concurrency: int = 8, timeout: int = 300):
        self.model, self.timeout = model, timeout
        self.sem = asyncio.Semaphore(concurrency)
        self.calls, self.spent = 0, 0.0

    async def json_call(self, system: str, user: str, **_):
        async with self.sem:
            err = None
            for attempt in range(3):
                try:
                    out, cost = await self._run(system, user + ("" if attempt == 0 else "\n\nReturn valid JSON only."))
                    self.calls += 1
                    self.spent += cost
                    return out, {"cost_usd": cost}
                except (ValueError, asyncio.TimeoutError) as ex:
                    err = ex
            raise RuntimeError(f"claude cli failed: {err!r}")

    async def _run(self, system: str, user: str):
        proc = await asyncio.create_subprocess_exec(
            "claude", "-p", "--model", self.model, "--system-prompt", system, "--tools", "", "--output-format", "json",
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            so, se = await asyncio.wait_for(proc.communicate(user.encode()), self.timeout)
        except asyncio.TimeoutError:
            proc.kill()
            raise
        env = json.loads(so.decode() or "{}")
        if env.get("is_error"):
            raise ValueError(env.get("result") or se.decode()[:300])
        return first_json(env.get("result", "")), float(env.get("total_cost_usd") or 0)

    def summary(self) -> str:
        return f"{self.calls} calls, ${self.spent:.2f} reported by the CLI (model {self.model})"


class Replay:
    calls = 0

    async def json_call(self, system: str, user: str, **_):
        raise CacheMiss("replay mode: this call is not in the render cache")

    def summary(self) -> str:
        return "replay: no LLM calls"


def make_llm(backend: str, model: str | None, concurrency: int = 8):
    if backend == "anthropic":
        return AnthropicLLM(model or "claude-sonnet-5-5", concurrency)
    if backend == "openai":
        return OpenAILLM(model or "gpt-6.1-terra", concurrency)
    if backend == "claude-cli":
        return ClaudeCLI(model or "sonnet", concurrency)
    if backend == "replay":
        return Replay()
    raise ValueError(backend)
