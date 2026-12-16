<h1 align="center">Model Router Bench</h1>

<p align="center">
  <b>Pick the cheapest model that is good enough, per request, and prove it with numbers.</b><br>
  FastAPI · Next.js · structured-extraction benchmark · quality / latency / cost accounting · cascade and agreement routing · Ollama and OpenAI-compatible providers · CI quality gate
</p>

<p align="center">
  <img alt="tests" src="https://img.shields.io/badge/tests-23%20passing-2E7D32">
  <img alt="routing" src="https://img.shields.io/badge/agreement%20routing-99.2%25%20acc%20at%2081%25%20lower%20cost-2E7D32">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-blue">
</p>

<details>
<summary><b>Table of Contents</b></summary>

- [1. Why this project](#1-why-this-project)
- [2. Results](#2-results)
- [3. How it works](#3-how-it-works)
- [4. Quick start](#4-quick-start)
- [5. Running real models](#5-running-real-models)
- [6. Repository structure](#6-repository-structure)
- [7. Testing and CI](#7-testing-and-ci)
- [8. Design decisions and limits](#8-design-decisions-and-limits)
- [9. Roadmap](#9-roadmap)
- [10. License](#10-license)

</details>

# 1. Why this project

Teams often send every request to the biggest model because it is the safe choice. For many tasks that is 5 to 50 times more expensive than needed. The real engineering questions are:

- **How good is good enough?** Set a quality bar for the task and measure every model against it.
- **What does each model cost, and how slow is it?** Account tokens, price and latency the same way for every model, local or hosted.
- **Can we decide per request?** Most requests are easy. Send them to a cheap model and pay for a strong one only when needed.
- **How do we know when a cheap answer is wrong, without the right answer?** That is the hard part, and the main lesson of this repo.

Model Router Bench answers these on one concrete task: turning a free-text order request into validated JSON (customer, email, product, quantity, delivery date). It runs fully offline with no API key, so anyone can clone it, run the tests and reproduce the numbers.

# 2. Results

24 labelled requests (8 easy, 8 medium, 8 hard), quality bar 95% field accuracy. Full report: [`results/report.md`](results/report.md).

| Policy | Field acc. | Exact match | Cost / 1k requests | p50 latency | p95 latency |
| --- | ---: | ---: | ---: | ---: | ---: |
| Always the strongest model (`large-api`) | 99.2% | 95.8% | $0.932 | 1037 ms | 1184 ms |
| Always the cheapest model that passes the bar (`mid-api`) | 95.8% | 79.2% | $0.120 | 589 ms | 651 ms |
| Cascade: validate, escalate on failure | 93.3% | 70.8% | $0.001 | 0 ms | 448 ms |
| **Agreement cascade: validate + two models agree** | **99.2%** | **95.8%** | **$0.180** | 792 ms | 2445 ms |
| Agreement cascade, first three models called in parallel | 99.2% | 95.8% | $0.191 | 521 ms | 2007 ms |

What the numbers say:

1. **A plain cascade is very cheap but misses the bar.** Label-free validation catches broken outputs (invalid JSON, a missing field, an email that is not in the message), but not *silent* errors that look valid, such as an off-by-one quantity. The free regex baseline answers 20 of 24 requests and is confidently wrong on several hard ones.
2. **Agreement fixes most of that.** Accept a cheap answer only when it passes validation *and* a second, independent model gives the same answer. This matches the strongest model's quality at about **81% lower cost**.
3. **The price is latency, and you can buy it back.** Requests climb the ladder one model at a time, so p95 latency doubles. Calling the three cheapest models at the same time gives the same answers, cuts median latency from 792 ms to 521 ms (faster than the strongest model alone) and costs only about 6% more, because you sometimes pay for a call you did not need.

> The default models are **calibrated simulators** of LLM tiers (see [section 8](#8-design-decisions-and-limits)), so the absolute numbers are illustrative. The method, the code paths and the conclusions are what this repo demonstrates; [section 5](#5-running-real-models) shows how to run the same benchmark on real models.

# 3. How it works

```mermaid
flowchart LR
    T[Order request] --> M0[rules-baseline<br/>free]
    M0 --> V0{valid and<br/>agrees?}
    V0 -- yes --> OUT[JSON answer]
    V0 -- no --> M1[small-local-3b]
    M1 --> V1{valid and<br/>agrees?}
    V1 -- yes --> OUT
    V1 -- no --> M2[small-api] --> V2{...} --> M4[large-api<br/>always accepted] --> OUT
```

1. **Task and data** ([`data/`](data/)): 24 synthetic order requests with gold JSON labels. Hard items include corrections ("make that 5 instead of 3"), an assistant writing for someone else, a cc'd manager and number words ("half a dozen").
2. **Providers** ([`backend/routerbench/providers.py`](backend/routerbench/providers.py)): one interface for a regex baseline, simulated LLM tiers, Ollama and any OpenAI-compatible API. Every call returns raw text, token counts and latency.
3. **Validation** ([`schema.py`](backend/routerbench/schema.py)): Pydantic schema plus checks that need no label: required fields, email and name appear in the message, product is in the catalog, quantity in range, ISO date.
4. **Routing** ([`router.py`](backend/routerbench/router.py)): single model, cheapest passing model, cascade, agreement cascade, and agreement cascade with a parallel start. Cost adds up over every call; latency adds up over calls made one after another.
5. **Benchmark** ([`bench.py`](backend/routerbench/bench.py)): runs every model and policy, scores field accuracy and exact match, and writes `results/latest.json` and `results/report.md`.
6. **API and UI**: FastAPI serves `/route`, `/results`, `/benchmark`; the Next.js page shows the tables and a playground that traces each routing decision.

# 4. Quick start

Requirements: Python 3.11+, Node 20+ (only for the UI).

```bash
git clone https://github.com/0-mostafa-rezaee-0/Model-Router-Bench.git
cd Model-Router-Bench

# Backend
pip install -r backend/requirements-dev.txt
cd backend && pytest && python -m routerbench.bench && cd ..   # tests + benchmark report
uvicorn routerbench.api:app --app-dir backend --port 8000      # API at http://localhost:8000/docs

# Frontend (second terminal)
cd frontend && npm ci && npm run dev                           # UI at http://localhost:3000
```

Try one request from the command line:

```bash
curl -s localhost:8000/route -H 'content-type: application/json' \
  -d '{"text": "Sam Lee (sam.lee@example.com) needs 2 footrests by 2027-02-01.", "policy": "agreement"}'
```

# 5. Running real models

The model list lives in a JSON registry, so switching from simulators to real models is configuration, not code:

```bash
cp data/models.real.example.json data/models.local.json   # edit model names and prices
export ROUTERBENCH_MODELS=data/models.local.json
ollama pull llama3.2:3b && ollama pull qwen2.5:7b             # free, local
export OPENAI_API_KEY=...                                      # only if you add hosted models
cd backend && python -m routerbench.bench --out ../results/real
```

- `ollama` entries call Ollama's `/api/chat` with JSON mode.
- `openai` entries call any OpenAI-compatible `/chat/completions` endpoint (OpenAI, vLLM, LM Studio, and others) with `response_format: json_object`.
- Token counts come from the provider's usage fields; latency is measured wall time; cost uses the prices you put in the registry.

# 6. Repository structure

| Path | What it is |
| --- | --- |
| [`backend/`](backend/) | Python package `routerbench`, FastAPI app, tests, Dockerfile |
| [`data/`](data/) | Benchmark requests with gold labels, model registries |
| [`results/`](results/) | Latest benchmark output (JSON + Markdown report) |
| [`frontend/`](frontend/) | Next.js dashboard and routing playground |
| [`docs/`](docs/) | Methodology and design notes |
| [`.github/`](.github/) | CI workflow |

Every folder has its own README that explains what is inside.

# 7. Testing and CI

- 23 pytest tests: schema and validation, the regex baseline, simulator determinism, every routing policy, the API, and a **quality gate**.
- The quality gate fails the build if the agreement cascade drops below the quality bar or costs more than half of always using the strongest model.
- GitHub Actions runs the tests, publishes the benchmark report to the job summary, and type-checks and builds the frontend on every push and pull request.

# 8. Design decisions and limits

- **Simulated tiers by default.** So the repo runs anywhere for free, LLM tiers are simulated: each starts from the reference answer and injects field errors at its own rate, scaled by difficulty (hard items 3x). Errors mix detectable kinds (missing field, foreign email) with silent ones (off-by-one quantity, a plausible wrong date). Results are deterministic per model and item. Details in [`docs/methodology.md`](docs/methodology.md).
- **Simulated errors are independent across models; real errors are not.** Real models often fail on the same hard items in the same way, which makes agreement less reliable than shown here. Running the benchmark on real models measures this directly.
- **Small benchmark.** 24 items is enough to show the method, not to make fine-grained claims. The "cheapest passing" choice is made and scored on the same items; a real study would pick on a dev split and report on a held-out test split.
- **Illustrative prices.** Prices in `data/models.json` are placeholders shaped like real price tiers. Edit them for the models you use.

# 9. Roadmap

- [ ] Run the benchmark on 2 local Ollama models and publish the real-model report
- [x] Parallel first step to cut latency
- [ ] Difficulty-aware entry point: start long or self-correcting messages higher up the ladder
- [ ] Larger dataset with a dev / test split
- [ ] Deploy the dashboard (Vercel Hobby) with the bundled snapshot

# 10. License

[MIT](LICENSE) © 2026 Mostafa Rezaee
