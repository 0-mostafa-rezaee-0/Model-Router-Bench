"""Load the labelled benchmark set (data/requests.jsonl)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .config import dataset_path
from .schema import Extraction


@dataclass
class Example:
    id: str
    difficulty: str  # easy | medium | hard
    text: str
    gold: Extraction


def load_examples(path: Path | None = None) -> list[Example]:
    rows = []
    for line in (path or dataset_path()).read_text(encoding="utf-8").splitlines():
        if line.strip():
            item = json.loads(line)
            rows.append(Example(item["id"], item["difficulty"], item["text"], Extraction(**item["gold"])))
    return rows
