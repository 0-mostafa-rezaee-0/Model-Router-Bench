"""Routing policies.

- single model: send everything to one model (the baselines).
- cheapest_passing: offline choice. Pick the cheapest model whose benchmark
  quality clears the bar, then send everything there.
- cascade: online choice, per request. Try the cheapest model first; if its
  output fails label-free validation (schema.validate), escalate to the next
  model up. The last model's answer is always accepted. You pay for every try.
- agreement cascade: like cascade, but a cheap answer is accepted only when it
  passes validation AND an independent model gave the same answer. This catches
  "silent" errors that look valid (an off-by-one quantity) at the price of one
  extra cheap call.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .config import ModelSpec
from .data import Example
from .providers import Provider
from .schema import Extraction, parse_output, validate


@dataclass
class Attempt:
    model: str
    raw: str
    issues: list[str]
    cost_usd: float
    latency_ms: float
    accepted: bool


@dataclass
class RouteResult:
    output: Extraction | None
    model: str
    attempts: list[Attempt] = field(default_factory=list)

    @property
    def cost_usd(self) -> float:
        return sum(a.cost_usd for a in self.attempts)

    @property
    def latency_ms(self) -> float:  # tries run one after another
        return sum(a.latency_ms for a in self.attempts)

    @property
    def escalations(self) -> int:
        return len(self.attempts) - 1


def call(spec: ModelSpec, provider: Provider, text: str, example: Example | None) -> tuple[Extraction | None, Attempt]:
    comp = provider.complete(text, example)
    ext, error = parse_output(comp.raw)
    issues = [error] if ext is None else validate(ext, text)
    attempt = Attempt(spec.name, comp.raw, issues, spec.cost_usd(comp.input_tokens, comp.output_tokens),
                      comp.latency_ms, accepted=not issues)
    return ext, attempt


def single(spec: ModelSpec, provider: Provider, text: str, example: Example | None = None) -> RouteResult:
    ext, attempt = call(spec, provider, text, example)
    attempt.accepted = True  # no fallback: whatever comes back is the answer
    return RouteResult(ext, spec.name, [attempt])


def cascade(chain: list[tuple[ModelSpec, Provider]], text: str, example: Example | None = None) -> RouteResult:
    if not chain:
        raise ValueError("cascade needs at least one model")
    result = RouteResult(None, "")
    for i, (spec, provider) in enumerate(chain):
        ext, attempt = call(spec, provider, text, example)
        last = i == len(chain) - 1
        attempt.accepted = attempt.accepted or last
        result.attempts.append(attempt)
        if attempt.accepted:
            result.output, result.model = ext, spec.name
            break
    return result


def agreement_cascade(chain: list[tuple[ModelSpec, Provider]], text: str,
                      example: Example | None = None) -> RouteResult:
    if not chain:
        raise ValueError("agreement cascade needs at least one model")
    result = RouteResult(None, "")
    valid: list[tuple[Extraction, str]] = []
    for i, (spec, provider) in enumerate(chain):
        ext, attempt = call(spec, provider, text, example)
        last = i == len(chain) - 1
        passed = attempt.accepted
        agrees = passed and any(ext == other for other, _ in valid)
        attempt.accepted = agrees or last
        result.attempts.append(attempt)
        if attempt.accepted:
            result.output, result.model = ext, spec.name
            break
        if passed:
            attempt.issues.append("valid, but no other model agreed yet")
            valid.append((ext, spec.name))
    return result


def cheapest_passing(model_metrics: dict[str, dict], specs: list[ModelSpec], bar: float) -> str:
    """Cheapest model whose measured field accuracy clears the bar (falls back to the best one)."""
    by_cost = sorted(specs, key=lambda s: model_metrics[s.name]["cost_per_1k_usd"])
    for spec in by_cost:
        if model_metrics[spec.name]["field_accuracy"] >= bar:
            return spec.name
    return max(specs, key=lambda s: model_metrics[s.name]["field_accuracy"]).name


def cost_order(specs: list[ModelSpec]) -> list[ModelSpec]:
    """Cascade order: cheapest list price first."""
    return sorted(specs, key=lambda s: (s.output_per_mtok + s.input_per_mtok, s.name))
