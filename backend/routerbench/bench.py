"""Run the benchmark: every model alone, then the routing policies.

    python -m routerbench.bench            # from backend/, writes ../results/
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from .config import RESULTS_DIR, load_models, quality_bar
from .data import Example, load_examples
from .providers import make_provider
from .router import RouteResult, agreement_cascade, cascade, cheapest_passing, cost_order, single
from .scoring import field_accuracy, summarize

CASCADE = "cascade (validate, then escalate)"
AGREEMENT = "agreement cascade (validate + 2 models agree)"
PARALLEL = "agreement cascade, first three models in parallel"


def _row(example: Example, result: RouteResult) -> dict:
    return {
        "id": example.id,
        "difficulty": example.difficulty,
        "model": result.model,
        "field_accuracy": field_accuracy(result.output, example.gold),
        "valid_json": result.output is not None,
        "cost_usd": result.cost_usd,
        "latency_ms": result.latency_ms,
        "escalations": result.escalations,
    }


def run(bar: float | None = None) -> dict:
    bar = quality_bar() if bar is None else bar
    specs = load_models()
    providers = {s.name: make_provider(s) for s in specs}
    examples = load_examples()

    per_model: dict[str, list[dict]] = {
        s.name: [_row(e, single(s, providers[s.name], e.text, e)) for e in examples] for s in specs
    }
    model_metrics = {name: summarize(rows) for name, rows in per_model.items()}
    for name, rows in per_model.items():
        model_metrics[name]["by_difficulty"] = {
            d: summarize([r for r in rows if r["difficulty"] == d])["field_accuracy"]
            for d in ("easy", "medium", "hard")
        }

    pick = cheapest_passing(model_metrics, specs, bar)
    strongest = max(specs, key=lambda s: model_metrics[s.name]["field_accuracy"]).name
    chain = [(s, providers[s.name]) for s in cost_order(specs)]
    cascade_rows = [_row(e, cascade(chain, e.text, e)) for e in examples]
    agree_rows = [_row(e, agreement_cascade(chain, e.text, e)) for e in examples]
    parallel_rows = [_row(e, agreement_cascade(chain, e.text, e, parallel_start=3)) for e in examples]
    policies = {
        f"always {strongest} (strongest)": model_metrics[strongest],
        f"always {pick} (cheapest passing)": model_metrics[pick],
        CASCADE: summarize(cascade_rows),
        AGREEMENT: summarize(agree_rows),
        PARALLEL: summarize(parallel_rows),
    }
    for name, rows in ((CASCADE, cascade_rows), (AGREEMENT, agree_rows), (PARALLEL, parallel_rows)):
        share: dict[str, int] = {}
        for r in rows:
            share[r["model"]] = share.get(r["model"], 0) + 1
        policies[name]["answered_by"] = share
        policies[name]["escalation_rate"] = round(sum(r["escalations"] > 0 for r in rows) / len(rows), 4)

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_size": len(examples),
        "quality_bar": bar,
        "cascade_order": [s.name for s in cost_order(specs)],
        "strongest_model": strongest,
        "cheapest_passing_model": pick,
        "models": {s.name: {**model_metrics[s.name], "provider": s.provider, "note": s.note} for s in specs},
        "policies": policies,
        "rows": {CASCADE: cascade_rows, AGREEMENT: agree_rows, PARALLEL: parallel_rows},
    }


def to_markdown(res: dict) -> str:
    head = "| {} | Field acc. | Exact match | Valid JSON | Cost / 1k req (USD) | p50 ms | p95 ms |"
    sep = "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"

    def line(name: str, m: dict) -> str:
        return (f"| {name} | {m['field_accuracy']:.1%} | {m['exact_match']:.1%} | {m['valid_json']:.1%} | "
                f"{m['cost_per_1k_usd']:.4f} | {m['latency_p50_ms']:.1f} | {m['latency_p95_ms']:.1f} |")

    out = [f"# Model Router Bench results\n",
           f"{res['dataset_size']} requests · quality bar {res['quality_bar']:.0%} field accuracy · "
           f"generated {res['generated_at']}\n", "## Single models\n", head.format("Model"), sep]
    out += [line(n, m) for n, m in res["models"].items()]
    out += ["\n## Routing policies\n", head.format("Policy"), sep]
    out += [line(n, m) for n, m in res["policies"].items()]
    strongest = res["models"][res["strongest_model"]]
    out.append("")
    for name in (CASCADE, AGREEMENT, PARALLEL):
        pol = res["policies"][name]
        saving = 1 - pol["cost_per_1k_usd"] / strongest["cost_per_1k_usd"] if strongest["cost_per_1k_usd"] else 0
        out.append(f"- **{name}:** answered by " + ", ".join(f"{k} {v}" for k, v in pol["answered_by"].items())
                   + f"; escalation rate {pol['escalation_rate']:.0%}; cost {saving:.1%} lower than always "
                   f"{res['strongest_model']}; meets the bar: {'yes' if pol['field_accuracy'] >= res['quality_bar'] else 'no'}.")
    out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=RESULTS_DIR)
    parser.add_argument("--bar", type=float, default=None, help="quality bar (default 0.95)")
    args = parser.parse_args(argv)
    res = run(args.bar)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "latest.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    (args.out / "report.md").write_text(to_markdown(res), encoding="utf-8")
    print(to_markdown(res))


if __name__ == "__main__":
    main()
