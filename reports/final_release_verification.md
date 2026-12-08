# Verified release audit — 6 December 2026

Source revision: [b54454c](https://github.com/mightyalok00/ecommerce-intelligence/commit/b54454c9f1a75f9b0052eade507406d3e0e732f2). [Smoke run](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47637578005), [MySQL rehearsal](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47637578028), [rollback rehearsal](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47637578004): all passed. 139 tests passed in 13.165 seconds. Dependency installation and pip check passed.

## Frozen API performance

540/540 timed requests succeeded with valid nonnegative finite forecast units and expected horizon length; five model artifact hashes were unchanged. Three warmups per model/horizon, 30 requests per concurrency setting. Stock 23166, local in-process ASGI transport; not hosted network latency or production capacity.

| Model | Weeks | Concurrency | P50 ms | P95 ms | Requests/sec |
|---|---:|---:|---:|---:|---:|
| Last week | 1 | 1 | 6.004 | 6.754 | 161.91 |
| Last week | 1 | 5 | 28.960 | 30.194 | 164.97 |
| Last week | 1 | 10 | 58.406 | 59.884 | 166.12 |
| Last week | 8 | 1 | 6.004 | 6.396 | 164.80 |
| Last week | 8 | 5 | 29.459 | 30.580 | 165.34 |
| Last week | 8 | 10 | 58.131 | 59.772 | 167.02 |
| Random Forest | 1 | 1 | 8.207 | 8.519 | 120.97 |
| Random Forest | 1 | 5 | 41.577 | 42.360 | 117.98 |
| Random Forest | 1 | 10 | 80.393 | 83.060 | 119.42 |
| Random Forest | 8 | 1 | 20.719 | 21.000 | 48.21 |
| Random Forest | 8 | 5 | 120.085 | 122.629 | 41.21 |
| Random Forest | 8 | 10 | 240.129 | 242.251 | 41.38 |
| LSTM | 1 | 1 | 6.711 | 7.021 | 147.81 |
| LSTM | 1 | 5 | 32.181 | 33.607 | 149.85 |
| LSTM | 1 | 10 | 63.911 | 72.089 | 146.06 |
| LSTM | 8 | 1 | 9.513 | 9.794 | 104.53 |
| LSTM | 8 | 5 | 46.963 | 48.667 | 103.41 |
| LSTM | 8 | 10 | 91.775 | 98.082 | 103.70 |

## 100-question document retrieval

100 unique author-labelled questions, 20 per approved source. Hit@1 81%, Hit@2 83%, Hit@5 87%, MRR@5 0.831167, median latency 0.255 ms. The original eight-question lexical evaluation remains separate. This is document-level retrieval, not answer correctness, independently reviewed labels, semantic model validation or hosted LLM quality.

### Misses at rank five

- Which forecasting approach wins at six weeks? — expected forecast_engineering.md
- How many timed repetitions are required for promotion? — expected forecast_promotion.md
- Which bundle information is needed for rollback? — expected forecast_promotion.md
- What hardware setup is required for fair runtime comparison? — expected forecast_promotion.md
- How is a returning buyer identified? — expected recommender_evaluation.md
- What counts as a novel item? — expected recommender_evaluation.md
- Why does normalized discounted cumulative gain reward ranking? — expected recommender_evaluation.md
- How many cold-start customer-windows were scored? — expected recommender_evaluation.md
- Does this evaluation measure real conversion? — expected recommender_evaluation.md
- How were cluster labels aligned? — expected customer_segment_stability.md
- What is the high-spender group size? — expected customer_segment_stability.md
- What happens if free models are rate limited? — expected retailgpt.md
- What happens when remote summaries are disabled? — expected retailgpt.md

## Security

Previous isolated Bandit scan: 2,056 lines, zero findings. Direct pinned-only pip-audit found two distinct advisories for setuptools 80.9.0, and no known vulnerabilities after changing to 84.1.0; CI installation and pip check succeeded. Authentication/validation: 8/8 checks passed; baseline local API: 600/600 requests succeeded. Full transitive dependency audit, hosted load, external penetration testing and factual answer evaluation remain outside verified scope. No new training or artifact promotion was performed; existing CI small reproduction check remains unchanged.

## Presentation

The original 10 slides are retained, followed by 11 evidence slides and one verified audit summary. The screenshot payloads match the repository PNGs byte-for-byte. PPTX archive validation and structural checks passed; visual rendering was not performed. The GitHub Actions screenshot depicts an earlier run, while the audit summary cites the verified b54454c run.

## Latest verified main snapshot — 8 December 2026

Revision [ba166a4](https://github.com/mightyalok00/ecommerce-intelligence/commit/ba166a447555e3c301a89a297f684abe1306c3b4) passed [enterprise acceptance](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476544) (11/11 jobs) and [security and document closeout](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476804) (6/6 jobs). The smoke log records 148 passing unit tests in 25.402 seconds. The 60-second controlled forecast load test returned 4,440 valid requests (100% success; P95 166.95 ms); the 300-second test returned 28,100 valid requests (100% success; P95 123.44 ms). These are revision-specific CI fixture results, not hosted capacity. The earlier 30-minute benchmark remains a separate historical run. All five frozen model artifacts passed parity against v1.0.0. The repository contains 22 notebooks. CI rendered the 29-slide PPTX and validated the 10-page walkthrough and 8-page business impact PDF. Published model accuracy metrics remain unchanged; experimental results are not deployed-model scores. [v1.1.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.1.0) is published at revision 870ac60; this subsequent main snapshot includes the dashboard and documentation refresh. [v1.0.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.0.0) remains preserved. Hosted interactive functionality remains independently unverified.
