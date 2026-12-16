"""Score an output against the gold label."""

from __future__ import annotations

from statistics import median

from .schema import FIELDS, Extraction


def _norm(value):
    return value.strip().lower() if isinstance(value, str) else value


def field_accuracy(pred: Extraction | None, gold: Extraction) -> float:
    """Share of the five fields that match exactly (case-insensitive). Invalid output scores 0."""
    if pred is None:
        return 0.0
    hits = sum(_norm(getattr(pred, f)) == _norm(getattr(gold, f)) for f in FIELDS)
    return hits / len(FIELDS)


def percentile(values: list[float], q: float) -> float:
    """Nearest-rank percentile; fine for small benchmark sets."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, round(q / 100 * len(ordered)))
    return ordered[min(rank, len(ordered)) - 1]


def summarize(rows: list[dict]) -> dict:
    """Aggregate per-request rows (one policy or model) into headline metrics."""
    n = len(rows)
    lat = [r["latency_ms"] for r in rows]
    return {
        "requests": n,
        "field_accuracy": round(sum(r["field_accuracy"] for r in rows) / n, 4),
        "exact_match": round(sum(r["field_accuracy"] == 1.0 for r in rows) / n, 4),
        "valid_json": round(sum(r["valid_json"] for r in rows) / n, 4),
        "cost_per_1k_usd": round(sum(r["cost_usd"] for r in rows) / n * 1000, 4),
        "latency_p50_ms": round(median(lat), 1),
        "latency_p95_ms": round(percentile(lat, 95), 1),
    }
