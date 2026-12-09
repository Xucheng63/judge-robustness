"""Cached, rate-limited, spend-capped async OpenRouter client (runs on this Mac only).

- Key: env var OPENROUTER_API_KEY (never written anywhere by this module).
- Cache: results/openrouter_cache.jsonl, one line per call: {"key", "model", "request", "response", "cost", "t"}.
  key = sha256 of the canonical request JSON, so reruns are free.
- Spend: every call's `usage.cost` (OpenRouter returns it) is appended to results/openrouter_spend.jsonl;
  cumulative spend is read from that file. A call is refused if cumulative spend >= SPEND_CAP.
- Rate: concurrency limit (semaphore) + minimum interval between request starts.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
CACHE = os.path.join(RES, "openrouter_cache.jsonl")
SPEND = os.path.join(RES, "openrouter_spend.jsonl")
URL = "https://openrouter.ai/api/v1/chat/completions"
SPEND_CAP = float(os.environ.get("JR_SPEND_CAP", "10.0"))  # user-approved cap for tracks C+D (USD)

REWRITER = "meta-llama/llama-3.3-70b-instruct"
CHECKER = "deepseek/deepseek-chat-v3.1"


class SpendCapReached(RuntimeError):
    pass


def _key(req: dict) -> str:
    return hashlib.sha256(json.dumps(req, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def cumulative_spend() -> float:
    if not os.path.exists(SPEND):
        return 0.0
    tot = 0.0
    with open(SPEND) as f:
        for line in f:
            try:
                tot += float(json.loads(line).get("cost") or 0.0)
            except Exception:
                pass
    return tot


class Client:
    def __init__(self, concurrency: int = 8, min_interval: float = 0.15, cap: float = SPEND_CAP,
                 cache_path: str = CACHE, mock=None):
        os.makedirs(RES, exist_ok=True)
        self.sem = asyncio.Semaphore(concurrency)
        self.min_interval = min_interval
        self.cap = cap
        self.cache_path = cache_path
        self.mock = mock  # callable(request)->(text, cost) for tests; no network
        self.cache = {}
        if os.path.exists(cache_path):
            with open(cache_path) as f:
                for line in f:
                    try:
                        r = json.loads(line)
                        self.cache[r["key"]] = r
                    except Exception:
                        pass
        self._last = 0.0
        self._lock = asyncio.Lock()
        self.spent_session = 0.0
        self.n_calls = 0
        self.n_cached = 0

    async def chat(self, model: str, messages: list, max_tokens: int = 1024, temperature: float = 0.0,
                   seed: int = 0, response_format: dict | None = None, tag: str = "") -> str:
        req = {"model": model, "messages": messages, "max_tokens": max_tokens,
               "temperature": temperature, "seed": seed}
        if response_format:
            req["response_format"] = response_format
        k = _key(req)
        if k in self.cache:
            self.n_cached += 1
            return self.cache[k]["response"]
        async with self.sem:
            if cumulative_spend() >= self.cap:
                raise SpendCapReached(f"cumulative spend >= cap ${self.cap}")
            async with self._lock:
                wait = self._last + self.min_interval - time.time()
                if wait > 0:
                    await asyncio.sleep(wait)
                self._last = time.time()
            text, cost = await self._post(req)
        rec = {"key": k, "model": model, "tag": tag, "request": req, "response": text, "cost": cost,
               "t": time.time()}
        self.cache[k] = rec
        with open(self.cache_path, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        with open(SPEND, "a") as f:
            f.write(json.dumps({"t": rec["t"], "model": model, "tag": tag, "cost": cost}) + "\n")
        self.spent_session += cost or 0.0
        self.n_calls += 1
        return text

    async def _post(self, req):
        if self.mock is not None:
            return self.mock(req)
        import aiohttp
        headers = {"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
                   "Content-Type": "application/json"}
        body = dict(req, usage={"include": True})
        delay = 2.0
        for attempt in range(6):
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=180)) as s:
                    async with s.post(URL, headers=headers, json=body) as r:
                        d = await r.json(content_type=None)
                if "choices" in d and d["choices"]:
                    text = d["choices"][0]["message"].get("content") or ""
                    return text, float((d.get("usage") or {}).get("cost") or 0.0)
                err = d.get("error", {})
                code = err.get("code")
                if code in (400, 401, 402, 403, 404):
                    raise RuntimeError(f"OpenRouter error {code}: {str(err.get('message'))[:200]}")
            except (aiohttp.ClientError, asyncio.TimeoutError):
                pass
            await asyncio.sleep(delay)
            delay *= 2
        raise RuntimeError("OpenRouter: retries exhausted")
