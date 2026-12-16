<h1 align="center">Results</h1>

# 1. Purpose

The output of the latest benchmark run, committed so readers can see the numbers without running anything.

# 2. Contents

| File | What it is |
| --- | --- |
| [`report.md`](report.md) | Human-readable tables: every model alone, then every routing policy |
| [`latest.json`](latest.json) | The same results plus per-request rows; served by `GET /results` and used by the dashboard |

# 3. Regenerate

```bash
cd backend && python -m routerbench.bench
```

Simulated models are deterministic, so only the regex baseline's measured latency changes between runs.
