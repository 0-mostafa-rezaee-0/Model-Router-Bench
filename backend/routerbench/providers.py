"""Model providers behind one interface.

- `rules`     : a real regex extractor. Free, instant, brittle.
- `simulated` : a calibrated simulator of an LLM tier (default, offline, no key).
- `ollama`    : a local open model through Ollama's /api/chat.
- `openai`    : any OpenAI-compatible endpoint (OpenAI, vLLM, Together, Groq, LM Studio...).

Every provider returns the raw text it produced plus token counts and latency, so
the benchmark can account cost and latency the same way for all of them.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from datetime import date, timedelta

import httpx

from .config import ModelSpec
from .data import Example
from .schema import EMAIL_RE, FIELDS, PRODUCTS, Extraction

PROMPT = (
    "Extract the order from the customer message. Reply with JSON only, keys: "
    "customer_name, email, product (one of: " + ", ".join(PRODUCTS) + "), "
    "quantity (integer), delivery_date (YYYY-MM-DD or null). "
    "The customer is the person the order is for, not an assistant or a cc. "
    "Use the latest value when the message corrects itself.\n\nMessage:\n"
)


def estimate_tokens(text: str) -> int:
    """Rough token count (about 4 characters per token for English)."""
    return max(1, round(len(text) / 4))


@dataclass
class Completion:
    raw: str
    input_tokens: int
    output_tokens: int
    latency_ms: float


class Provider:
    def __init__(self, spec: ModelSpec):
        self.spec = spec

    def complete(self, text: str, example: Example | None = None) -> Completion:  # pragma: no cover
        raise NotImplementedError


# --------------------------------------------------------------------------- rules
_WORDS = {"one": 1, "a": 1, "an": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
          "seven": 7, "eight": 8, "nine": 9, "ten": 10, "dozen": 12, "couple": 2}
_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


def _find_date(text: str) -> str | None:
    m = re.search(r"\b(20\d\d)[-/](\d\d)[-/](\d\d)\b", text)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.search(r"\b([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}),? (20\d\d)\b", text)
    if m and m.group(1).lower() in _MONTHS:
        return date(int(m.group(3)), _MONTHS[m.group(1).lower()], int(m.group(2))).isoformat()
    m = re.search(r"\b(\d{1,2}) ([A-Z][a-z]{2})[a-z]* (20\d\d)\b", text)
    if m and m.group(2).lower() in _MONTHS:
        return date(int(m.group(3)), _MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    return None


def rules_extract(text: str) -> Extraction:
    """A deliberately simple, honest baseline: first email, first product, nearby number."""
    lower = text.lower()
    email_m = EMAIL_RE.search(text)
    email = email_m.group(0) if email_m else None
    name = None
    if email_m:  # closest "Firstname Lastname" before the email
        names = re.findall(r"\b([A-Z][a-z]+ [A-Z][a-z]+)\b", text[: email_m.start()])
        name = names[-1] if names else None
    product, pos = None, len(text)
    for p in PRODUCTS:
        i = lower.find(p)
        if i != -1 and i < pos:
            product, pos = p, i
    quantity = None
    if product:
        before = lower[max(0, pos - 25):pos]
        tokens = re.findall(r"\d{1,3}|[a-z]+", before)
        for tok in reversed(tokens):
            if tok.isdigit():
                quantity = int(tok)
                break
            if tok in _WORDS:
                quantity = _WORDS[tok]
                break
        if quantity is None:
            after = re.search(r"(?:x|qty:?)\s*(\d{1,3})", lower[pos:pos + 40])
            quantity = int(after.group(1)) if after else None
    if quantity is None:
        qty = re.search(r"qty:?\s*(\d{1,3})", lower)
        quantity = int(qty.group(1)) if qty else None
    return Extraction(customer_name=name, email=email, product=product,
                      quantity=quantity, delivery_date=_find_date(text))


class RulesProvider(Provider):
    def complete(self, text: str, example: Example | None = None) -> Completion:
        start = time.perf_counter()
        raw = rules_extract(text).model_dump_json()
        return Completion(raw, 0, 0, (time.perf_counter() - start) * 1000)


# ----------------------------------------------------------------------- simulated
_DIFFICULTY = {"easy": 0.5, "medium": 1.0, "hard": 3.0}


def _u(*parts: str) -> float:
    """Deterministic uniform number in [0, 1) from a few strings."""
    digest = hashlib.sha256("|".join(parts).encode()).hexdigest()
    return int(digest[:12], 16) / 16**12


class SimulatedProvider(Provider):
    """Calibrated stand-in for an LLM tier, so the whole benchmark runs offline.

    It starts from the reference answer (the gold label for benchmark items, the
    rules baseline for new text) and injects field errors at the model's
    `error_rate`, scaled by item difficulty. Errors mix the kinds real models make:
    some are caught by label-free validation (a missing field, an email that is
    not in the message), others are silent (an off-by-one quantity). Results are
    deterministic for a given (model, item) pair.
    """

    def complete(self, text: str, example: Example | None = None) -> Completion:
        key = example.id if example else hashlib.sha256(text.encode()).hexdigest()[:10]
        mult = _DIFFICULTY.get(example.difficulty if example else "medium", 1.0)
        rate = self.spec.error_rate * mult
        ref = (example.gold if example else rules_extract(text)).model_dump()
        out = dict(ref)
        for f in FIELDS:
            if _u(self.spec.name, key, f) < rate:
                out[f] = self._corrupt(f, ref[f], _u(self.spec.name, key, f, "kind"))
        raw = json.dumps(out)
        if _u(self.spec.name, key, "json") < rate * 0.5:
            raw = raw[: len(raw) // 2]  # truncated output: invalid JSON
        out_tokens = estimate_tokens(raw)
        jitter = 0.85 + 0.3 * _u(self.spec.name, key, "latency")
        latency = (self.spec.base_latency_ms + self.spec.ms_per_output_token * out_tokens) * jitter
        return Completion(raw, estimate_tokens(PROMPT + text), out_tokens, latency)

    @staticmethod
    def _corrupt(field: str, value, u: float):
        silent = u >= 0.5
        if field == "customer_name":
            return value.split()[0] if (silent and value) else None
        if field == "email":
            return value.replace("@", "@mail.") if (silent and value) else None
        if field == "product":
            others = [p for p in PRODUCTS if p != value]
            return others[int(u * 1000) % len(others)] if silent else None
        if field == "quantity":
            return (value or 0) + 1 if silent else None
        if field == "delivery_date":
            if silent and value:
                return (date.fromisoformat(value) + timedelta(days=1)).isoformat()
            return None
        return value


# ------------------------------------------------------------------- real models
class OllamaProvider(Provider):
    def complete(self, text: str, example: Example | None = None) -> Completion:
        url = (self.spec.base_url or "http://localhost:11434").rstrip("/") + "/api/chat"
        body = {"model": self.spec.model or self.spec.name, "stream": False, "format": "json",
                "messages": [{"role": "user", "content": PROMPT + text}],
                "options": {"temperature": 0}}
        start = time.perf_counter()
        resp = httpx.post(url, json=body, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        raw = data.get("message", {}).get("content", "")
        return Completion(raw, data.get("prompt_eval_count") or estimate_tokens(PROMPT + text),
                          data.get("eval_count") or estimate_tokens(raw),
                          (time.perf_counter() - start) * 1000)


class OpenAICompatibleProvider(Provider):
    def complete(self, text: str, example: Example | None = None) -> Completion:
        url = (self.spec.base_url or "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
        key = os.getenv(self.spec.api_key_env or "OPENAI_API_KEY", "")
        body = {"model": self.spec.model or self.spec.name, "temperature": 0,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "user", "content": PROMPT + text}]}
        start = time.perf_counter()
        resp = httpx.post(url, json=body, timeout=120,
                          headers={"Authorization": f"Bearer {key}"} if key else {})
        resp.raise_for_status()
        data = resp.json()
        raw = data["choices"][0]["message"]["content"] or ""
        usage = data.get("usage") or {}
        return Completion(raw, usage.get("prompt_tokens") or estimate_tokens(PROMPT + text),
                          usage.get("completion_tokens") or estimate_tokens(raw),
                          (time.perf_counter() - start) * 1000)


PROVIDERS = {"rules": RulesProvider, "simulated": SimulatedProvider,
             "ollama": OllamaProvider, "openai": OpenAICompatibleProvider}


def make_provider(spec: ModelSpec) -> Provider:
    try:
        return PROVIDERS[spec.provider](spec)
    except KeyError as exc:
        raise ValueError(f"unknown provider '{spec.provider}' for model '{spec.name}'") from exc
