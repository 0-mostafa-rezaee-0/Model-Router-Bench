<h1 align="center">lib</h1>

# 1. Purpose

Code shared by the pages.

# 2. Contents

| File | What it is |
| --- | --- |
| [`api.ts`](api.ts) | Typed client for the FastAPI backend (`/results`, `/examples`, `/route`) |
| [`snapshot.json`](snapshot.json) | Copy of `results/latest.json` used when the API is not reachable |

Refresh the snapshot after a new benchmark run:

```bash
cp results/latest.json frontend/lib/snapshot.json
```
