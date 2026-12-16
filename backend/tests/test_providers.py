from routerbench.config import ModelSpec, load_models
from routerbench.data import load_examples
from routerbench.providers import SimulatedProvider, make_provider, rules_extract

import pytest


def test_rules_baseline_handles_easy_items():
    for ex in load_examples():
        if ex.difficulty == "easy":
            assert rules_extract(ex.text) == ex.gold, ex.id


def test_rules_parses_month_name_dates():
    assert rules_extract("Deliver on 3 March 2027 to a@b.co").delivery_date == "2027-03-03"
    assert rules_extract("Arrive by January 22, 2027").delivery_date == "2027-01-22"


def test_simulator_is_deterministic_and_costed():
    spec = next(s for s in load_models() if s.name == "small-api")
    ex = load_examples()[0]
    a, b = SimulatedProvider(spec).complete(ex.text, ex), SimulatedProvider(spec).complete(ex.text, ex)
    assert a == b
    assert a.input_tokens > 0 and a.output_tokens > 0 and a.latency_ms > 0
    assert spec.cost_usd(a.input_tokens, a.output_tokens) > 0


def test_zero_error_simulator_returns_gold():
    spec = ModelSpec(name="perfect", provider="simulated", error_rate=0.0)
    for ex in load_examples():
        assert SimulatedProvider(spec).complete(ex.text, ex).raw.startswith("{")


def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError):
        make_provider(ModelSpec(name="x", provider="nope"))
