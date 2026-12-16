# Model Router Bench results

24 requests · quality bar 95% field accuracy · generated 2026-12-16T11:16:29Z

## Single models

| Model | Field acc. | Exact match | Valid JSON | Cost / 1k req (USD) | p50 ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| rules-baseline | 90.0% | 62.5% | 100.0% | 0.0000 | 0.0 | 0.3 |
| small-local-3b | 85.8% | 54.2% | 95.8% | 0.0034 | 474.3 | 576.3 |
| small-api | 92.5% | 79.2% | 95.8% | 0.0273 | 390.5 | 445.2 |
| mid-api | 95.8% | 79.2% | 100.0% | 0.1198 | 589.0 | 650.5 |
| large-api | 99.2% | 95.8% | 100.0% | 0.9320 | 1037.2 | 1184.2 |

## Routing policies

| Policy | Field acc. | Exact match | Valid JSON | Cost / 1k req (USD) | p50 ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| always large-api (strongest) | 99.2% | 95.8% | 100.0% | 0.9320 | 1037.2 | 1184.2 |
| always mid-api (cheapest passing) | 95.8% | 79.2% | 100.0% | 0.1198 | 589.0 | 650.5 |
| cascade (validate, then escalate) | 93.3% | 70.8% | 100.0% | 0.0006 | 0.0 | 448.0 |
| agreement cascade (validate + 2 models agree) | 99.2% | 95.8% | 100.0% | 0.1798 | 791.9 | 2445.1 |
| agreement cascade, first three models in parallel | 99.2% | 95.8% | 100.0% | 0.1907 | 521.0 | 2007.4 |

- **cascade (validate, then escalate):** answered by rules-baseline 20, small-local-3b 4; escalation rate 17%; cost 99.9% lower than always large-api; meets the bar: no.
- **agreement cascade (validate + 2 models agree):** answered by small-local-3b 10, small-api 6, mid-api 5, large-api 3; escalation rate 100%; cost 80.7% lower than always large-api; meets the bar: yes.
- **agreement cascade, first three models in parallel:** answered by small-local-3b 10, small-api 6, mid-api 5, large-api 3; escalation rate 100%; cost 79.5% lower than always large-api; meets the bar: yes.
