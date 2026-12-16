<h1 align="center">Tests</h1>

# 1. Purpose

Fast, offline tests (about one second, no network, no API key) that also act as the CI quality gate.

# 2. Contents

| File | What it checks |
| --- | --- |
| `conftest.py` | Puts `backend/` on the import path |
| [`test_schema.py`](test_schema.py) | JSON parsing and every label-free validation rule, including the silent-error blind spot |
| [`test_providers.py`](test_providers.py) | Regex baseline on easy items and date formats, simulator determinism and cost accounting |
| [`test_router.py`](test_router.py) | Cascade escalation, agreement acceptance, parallel start, cost and latency accounting, cheapest-passing choice |
| [`test_api.py`](test_api.py) | FastAPI endpoints with `TestClient` |
| [`test_bench_gate.py`](test_bench_gate.py) | **Quality gate:** agreement routing must clear the bar at no more than half the strongest model's cost |

# 3. Usage

```bash
cd backend && pytest
```
