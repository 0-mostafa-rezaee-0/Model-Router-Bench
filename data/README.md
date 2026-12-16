<h1 align="center">Data</h1>

# 1. Purpose

The benchmark set and the model registries.

# 2. Contents

| File | What it is |
| --- | --- |
| [`requests.jsonl`](requests.jsonl) | 24 synthetic order requests (8 easy, 8 medium, 8 hard), each with a gold JSON label |
| [`models.json`](models.json) | Default registry: regex baseline plus four simulated LLM tiers with illustrative prices and latency profiles |
| [`models.real.example.json`](models.real.example.json) | Template for real models: local Ollama and OpenAI-compatible endpoints |

# 3. The task

Each request is a short customer message. The goal is JSON with five fields:

```json
{"customer_name": "Laura Chen", "email": "laura.chen@example.com",
 "product": "standing desk", "quantity": 2, "delivery_date": "2027-01-15"}
```

Difficulty levels:

- **Easy:** labelled fields or one clear sentence.
- **Medium:** free prose, number words ("three"), month-name dates.
- **Hard:** corrections ("make that 5 instead of 3"), someone writing on behalf of the customer, a cc'd manager, a cancelled item next to the real one, "half a dozen".

All names and emails are invented and use the reserved `example.com/.org/.net` domains.

# 4. Registry fields

`name`, `provider` (`rules`, `simulated`, `ollama`, `openai`), `input_per_mtok` and `output_per_mtok` (USD per million tokens). Simulated entries add `error_rate`, `base_latency_ms`, `ms_per_output_token`; real entries add `model`, `base_url` and `api_key_env`.
