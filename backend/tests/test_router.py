from routerbench.config import ModelSpec
from routerbench.providers import Completion, Provider
from routerbench.router import agreement_cascade, cascade, cheapest_passing, cost_order

TEXT = "Hi, Laura Chen (laura.chen@example.com) needs 2 standing desks by 2027-01-15."
RIGHT = ('{"customer_name": "Laura Chen", "email": "laura.chen@example.com", "product": "standing desk",'
         ' "quantity": 2, "delivery_date": "2027-01-15"}')
SILENT = RIGHT.replace('"quantity": 2', '"quantity": 3')  # passes validation, still wrong
BROKEN = RIGHT[:20]


class Fixed(Provider):
    def __init__(self, spec, raw):
        super().__init__(spec)
        self.raw = raw

    def complete(self, text, example=None):
        return Completion(self.raw, 100, 30, 10.0)


def chain(*raws):
    specs = [ModelSpec(name=f"m{i}", provider="simulated", input_per_mtok=i, output_per_mtok=i)
             for i, _ in enumerate(raws)]
    return [(s, Fixed(s, r)) for s, r in zip(specs, raws)]


def test_cascade_escalates_past_invalid_output():
    res = cascade(chain(BROKEN, RIGHT, RIGHT), TEXT)
    assert res.model == "m1" and res.escalations == 1
    assert res.attempts[0].issues == ["invalid JSON"]


def test_cascade_accepts_silent_error():
    assert cascade(chain(SILENT, RIGHT), TEXT).model == "m0"


def test_agreement_cascade_needs_two_matching_answers():
    res = agreement_cascade(chain(SILENT, RIGHT, RIGHT), TEXT)
    assert res.model == "m2" and res.output.quantity == 2


def test_last_model_is_always_accepted_and_all_tries_are_paid():
    res = cascade(chain(BROKEN, BROKEN), TEXT)
    assert res.model == "m1" and res.output is None
    assert res.cost_usd == sum(a.cost_usd for a in res.attempts) > 0
    assert res.latency_ms == 20.0


def test_cheapest_passing_and_cost_order():
    specs = [ModelSpec("big", "simulated", 5, 5), ModelSpec("small", "simulated", 1, 1)]
    metrics = {"big": {"field_accuracy": 0.99, "cost_per_1k_usd": 5},
               "small": {"field_accuracy": 0.96, "cost_per_1k_usd": 1}}
    assert cheapest_passing(metrics, specs, 0.95) == "small"
    assert cheapest_passing(metrics, specs, 0.98) == "big"
    assert cheapest_passing(metrics, specs, 1.0) == "big"
    assert [s.name for s in cost_order(specs)] == ["small", "big"]


def test_parallel_start_keeps_decisions_and_overlaps_latency():
    seq = agreement_cascade(chain(SILENT, RIGHT, RIGHT), TEXT)
    par = agreement_cascade(chain(SILENT, RIGHT, RIGHT), TEXT, parallel_start=2)
    assert par.model == seq.model and par.cost_usd == seq.cost_usd
    assert seq.latency_ms == 30.0 and par.latency_ms == 20.0


def test_parallel_start_pays_for_unneeded_calls():
    res = agreement_cascade(chain(RIGHT, RIGHT, RIGHT), TEXT, parallel_start=3)
    assert res.model == "m1" and len(res.attempts) == 3
    assert res.attempts[2].issues == ["called in parallel, not needed"]
    assert res.latency_ms == 10.0
