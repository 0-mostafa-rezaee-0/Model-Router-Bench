"""The extraction task: free-text order request -> validated JSON.

`validate` is the key piece for routing. It checks an output WITHOUT knowing the
right answer (no gold labels), so the router can use it in production to decide
whether to trust a cheap model or escalate to a stronger one.
"""

from __future__ import annotations

import json
import re
from datetime import date

from pydantic import BaseModel, ValidationError

PRODUCTS = [
    "standing desk",
    "ergonomic chair",
    "monitor arm",
    "desk lamp",
    "cable tray",
    "footrest",
    "laptop stand",
    "keyboard tray",
]
FIELDS = ["customer_name", "email", "product", "quantity", "delivery_date"]
REQUIRED = ["customer_name", "email", "product", "quantity"]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


class Extraction(BaseModel):
    customer_name: str | None = None
    email: str | None = None
    product: str | None = None
    quantity: int | None = None
    delivery_date: str | None = None  # ISO 8601 (YYYY-MM-DD) or null


def parse_output(raw: str) -> tuple[Extraction | None, str]:
    """Parse a model's raw text into an Extraction. Returns (result, error)."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None, "invalid JSON"
    if not isinstance(data, dict):
        return None, "JSON is not an object"
    try:
        return Extraction(**{k: data.get(k) for k in FIELDS}), ""
    except ValidationError as exc:
        return None, f"schema error: {exc.errors()[0]['msg']}"


def validate(ext: Extraction, text: str) -> list[str]:
    """Label-free checks. Returns a list of problems; empty means 'looks trustworthy'."""
    issues: list[str] = []
    lower = text.lower()
    for name in REQUIRED:
        if getattr(ext, name) in (None, ""):
            issues.append(f"missing {name}")
    if ext.email:
        if not EMAIL_RE.fullmatch(ext.email):
            issues.append("email is malformed")
        elif ext.email.lower() not in lower:
            issues.append("email does not appear in the message")
    if ext.customer_name and any(part.lower() not in lower for part in ext.customer_name.split()):
        issues.append("name does not appear in the message")
    if ext.product:
        if ext.product not in PRODUCTS:
            issues.append("product is not in the catalog")
        elif ext.product not in lower:
            issues.append("product is not mentioned in the message")
    if ext.quantity is not None and not 1 <= ext.quantity <= 1000:
        issues.append("quantity out of range")
    if ext.delivery_date:
        try:
            if date.fromisoformat(ext.delivery_date).year < 2026:
                issues.append("delivery date is in the past")
        except ValueError:
            issues.append("delivery date is not ISO 8601")
    return issues
