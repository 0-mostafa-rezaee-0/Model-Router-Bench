"""FastAPI service: route one request live, read benchmark results, re-run the benchmark.

    uvicorn routerbench.api:app --app-dir backend --port 8000
"""

from __future__ import annotations

import json
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import __version__
from .bench import run, to_markdown
from .config import RESULTS_DIR, load_models
from .data import load_examples
from .providers import make_provider
from .router import agreement_cascade, cascade, cost_order, single

app = FastAPI(title="Model Router Bench", version=__version__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ROUTERBENCH_CORS", "http://localhost:3000").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


class RouteRequest(BaseModel):
    text: str = Field(min_length=5, max_length=4000)
    policy: str = Field("agreement", description="'agreement', 'agreement-parallel', 'cascade' or a model name")


def _registry():
    specs = load_models()
    return specs, {s.name: make_provider(s) for s in specs}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/models")
def models() -> list[dict]:
    return [{"name": s.name, "provider": s.provider, "input_per_mtok": s.input_per_mtok,
             "output_per_mtok": s.output_per_mtok, "note": s.note} for s in cost_order(load_models())]


@app.get("/examples")
def examples() -> list[dict]:
    return [{"id": e.id, "difficulty": e.difficulty, "text": e.text} for e in load_examples()]


@app.post("/route")
def route(req: RouteRequest) -> dict:
    specs, providers = _registry()
    # Benchmark texts reuse their item so simulated models behave as in the report.
    example = next((e for e in load_examples() if e.text == req.text.strip()), None)
    chain = [(s, providers[s.name]) for s in cost_order(specs)]
    if req.policy == "agreement":
        result = agreement_cascade(chain, req.text, example)
    elif req.policy == "agreement-parallel":
        result = agreement_cascade(chain, req.text, example, parallel_start=3)
    elif req.policy == "cascade":
        result = cascade(chain, req.text, example)
    else:
        spec = next((s for s in specs if s.name == req.policy), None)
        if spec is None:
            raise HTTPException(404, f"unknown policy or model '{req.policy}'")
        result = single(spec, providers[spec.name], req.text, example)
    return {
        "policy": req.policy,
        "answered_by": result.model,
        "output": result.output.model_dump() if result.output else None,
        "cost_usd": round(result.cost_usd, 8),
        "latency_ms": round(result.latency_ms, 1),
        "attempts": [{"model": a.model, "accepted": a.accepted, "issues": a.issues,
                      "cost_usd": round(a.cost_usd, 8), "latency_ms": round(a.latency_ms, 1)}
                     for a in result.attempts],
    }


@app.get("/results")
def results() -> dict:
    path = RESULTS_DIR / "latest.json"
    if not path.exists():
        raise HTTPException(404, "no results yet: run `python -m routerbench.bench`")
    return json.loads(path.read_text(encoding="utf-8"))


@app.post("/benchmark")
def benchmark() -> dict:
    """Re-run the benchmark in memory (does not overwrite results/)."""
    res = run()
    return {"summary_markdown": to_markdown(res), "results": res}
