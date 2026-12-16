"""Quality gate run in CI: routing must stay good enough AND cheap."""

from routerbench.bench import AGREEMENT, CASCADE, PARALLEL, run, to_markdown
from routerbench.scoring import percentile


def test_benchmark_quality_gate():
    res = run()
    strongest = res["models"][res["strongest_model"]]
    agree = res["policies"][AGREEMENT]
    assert agree["field_accuracy"] >= res["quality_bar"]
    assert agree["cost_per_1k_usd"] <= 0.5 * strongest["cost_per_1k_usd"]
    assert res["policies"][CASCADE]["cost_per_1k_usd"] < agree["cost_per_1k_usd"]
    parallel = res["policies"][PARALLEL]
    assert parallel["field_accuracy"] == agree["field_accuracy"]
    assert parallel["latency_p50_ms"] < agree["latency_p50_ms"]
    assert "Routing policies" in to_markdown(res)


def test_percentile():
    assert percentile([1, 2, 3, 4], 50) == 2
    assert percentile([5], 95) == 5
    assert percentile([], 95) == 0.0
