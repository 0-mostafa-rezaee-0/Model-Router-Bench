<h1 align="center">Backend</h1>

# 1. Purpose

The Python service: providers, validation, routing policies and the benchmark runner, behind a small FastAPI app.

# 2. Contents

| Path | What it is |
| --- | --- |
| [`routerbench/`](routerbench/) | The package: one module per concern |
| [`tests/`](tests/) | Unit, API and benchmark quality-gate tests |
| `requirements.txt` | Runtime dependencies (FastAPI, Uvicorn, httpx, Pydantic) |
| `requirements-dev.txt` | Runtime plus pytest |
| `pytest.ini` | Test settings |
| `Dockerfile` | Container image; build it from the repository root |

# 3. Usage

```bash
pip install -r backend/requirements-dev.txt
cd backend
pytest                                   # run the tests
python -m routerbench.bench              # run the benchmark, write ../results/
cd .. && uvicorn routerbench.api:app --app-dir backend --port 8000   # start the API
```

Endpoints: `POST /route`, `GET /results`, `POST /benchmark`, `GET /models`, `GET /examples`, `GET /health`. Interactive docs at `http://localhost:8000/docs`.

Settings come from environment variables; see [`../.env.example`](../.env.example).
