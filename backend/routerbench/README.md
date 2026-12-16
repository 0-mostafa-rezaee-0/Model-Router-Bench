<h1 align="center">routerbench package</h1>

# 1. Purpose

All the logic of the project. Each module does one job, so you can read them in order.

# 2. Modules (in reading order)

| Module | Job |
| --- | --- |
| [`config.py`](config.py) | Paths, environment settings, the model registry loader and `ModelSpec.cost_usd` |
| [`schema.py`](schema.py) | The task: product catalog, `Extraction` schema, JSON parsing, and **label-free validation** |
| [`data.py`](data.py) | Loads the labelled requests from `data/requests.jsonl` |
| [`providers.py`](providers.py) | One interface for the regex baseline, simulated LLM tiers, Ollama and OpenAI-compatible APIs |
| [`router.py`](router.py) | Routing policies: single model, cheapest passing, cascade, agreement cascade (sequential or parallel start) |
| [`scoring.py`](scoring.py) | Field accuracy against gold labels, percentiles, metric summaries |
| [`bench.py`](bench.py) | Runs every model and policy, writes `results/latest.json` and `results/report.md` |
| [`api.py`](api.py) | FastAPI app exposing routing and results |

# 3. Key idea

`schema.validate` never looks at the right answer. That is what makes it usable in production: the router decides whether to trust a cheap model using only the request text and the model's output. Its blind spot (outputs that are valid but wrong) is what the agreement policy in `router.py` addresses.
