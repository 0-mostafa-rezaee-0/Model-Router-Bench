# Methodology

## 1. Metrics

- **Field accuracy:** share of the five fields that exactly match the gold label (strings compared case-insensitively). Invalid JSON scores 0. This is the quality bar metric (default 95%).
- **Exact match:** share of requests where all five fields are right.
- **Valid JSON:** share of requests whose final answer parsed into the schema.
- **Cost per 1,000 requests:** `(input_tokens × input_price + output_tokens × output_price) / 1e6`, averaged and scaled. A routed request pays for **every** model it tried.
- **Latency p50 / p95:** per request, summed over all tries (the cascade runs models one after another). Nearest-rank percentiles.

## 2. Routing policies

| Policy | Decision | Uses labels? |
| --- | --- | --- |
| Always one model | None | No |
| Cheapest passing | Offline: cheapest model whose benchmark accuracy clears the bar | Yes, at selection time |
| Cascade | Per request: accept the first output that passes validation | No |
| Agreement cascade | Per request: accept the first output that passes validation and equals an earlier valid output from another model | No |
| Agreement cascade, parallel start | Same decisions; the three cheapest models are called at once (latency = slowest of them), and all three are paid for | No |

Models are tried in order of list price. The last model's answer is always accepted.

## 3. The simulator

Each simulated tier has an `error_rate`. For every (model, item, field) a deterministic pseudo-random number (SHA-256 of the three names) decides whether that field is wrong, with the rate multiplied by 0.5 / 1 / 3 for easy / medium / hard items. A second number picks the error kind:

| Field | Detectable error | Silent error |
| --- | --- | --- |
| customer_name | missing | first name only |
| email | missing | domain changed (caught: not in message) |
| product | missing | another catalog product (caught unless also mentioned) |
| quantity | missing | off by one |
| delivery_date | missing | one day later |

With probability `error_rate × difficulty / 2` the output is also truncated into invalid JSON. Token counts use about 4 characters per token; latency is `base + ms_per_token × output_tokens` with ±15% deterministic jitter.

For text that is not in the benchmark (for example in the playground), the simulator starts from the regex baseline's answer instead of a gold label.

## 4. Limits

1. Simulated errors are independent across models. Real models share blind spots, so agreement between two real models is weaker evidence than it is here.
2. 24 items give wide confidence intervals: one item is about 4 points of exact match.
3. The cheapest-passing policy is chosen and scored on the same items (optimistic).
4. Prices are illustrative.

Running the benchmark on real models (README section 5) removes limits 1 and 4.
