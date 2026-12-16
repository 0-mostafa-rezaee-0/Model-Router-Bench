"""Paths and settings. Everything can be overridden with environment variables."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
RESULTS_DIR = REPO_ROOT / "results"


@dataclass
class ModelSpec:
    """One entry of the model registry (data/models.json)."""

    name: str
    provider: str  # rules | simulated | ollama | openai
    input_per_mtok: float = 0.0
    output_per_mtok: float = 0.0
    note: str = ""
    # simulated-only knobs
    error_rate: float = 0.0
    base_latency_ms: float = 0.0
    ms_per_output_token: float = 0.0
    # real-provider knobs
    model: str = ""
    base_url: str = ""
    api_key_env: str = ""
    extra: dict = field(default_factory=dict)

    def cost_usd(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens * self.input_per_mtok + output_tokens * self.output_per_mtok) / 1_000_000


def models_path() -> Path:
    return Path(os.getenv("ROUTERBENCH_MODELS", DATA_DIR / "models.json"))


def dataset_path() -> Path:
    return Path(os.getenv("ROUTERBENCH_DATASET", DATA_DIR / "requests.jsonl"))


def quality_bar() -> float:
    """Minimum mean field accuracy a model must reach to count as 'good enough'."""
    return float(os.getenv("ROUTERBENCH_QUALITY_BAR", "0.95"))


def load_models(path: Path | None = None) -> list[ModelSpec]:
    raw = json.loads((path or models_path()).read_text(encoding="utf-8"))
    known = set(ModelSpec.__dataclass_fields__)
    specs = []
    for entry in raw["models"]:
        extra = {k: v for k, v in entry.items() if k not in known}
        specs.append(ModelSpec(**{k: v for k, v in entry.items() if k in known}, extra=extra))
    return specs
