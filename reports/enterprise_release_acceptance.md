# Enterprise release acceptance

## Verified enterprise pilot evidence — 8 December 2026

Validated code revision [fbd4b6f](https://github.com/mightyalok00/ecommerce-intelligence/commit/fbd4b6f2b3fcf91e3f305336faee7fd388ba1b34). The unified CI passed 11/11 jobs and 148 unit tests; the dedicated endurance workflow passed both jobs. The separate validation-branch smoke run passed three jobs and skipped eight branch-specific jobs.

| Continuous workload | Valid requests | Success rate | Requests/s | P50 (ms) | P95 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 seconds | 5,640 | 100% | 93.85 | 98.49 | 124.62 |
| 300 seconds | 27,560 | 100% | 91.82 | 99.32 | 125.36 |
| 1,800 seconds | 193,280 | 100% | 107.37 | 85.93 | 104.67 |

Total: **226,480 successful requests**, no failed responses. Each run used ten concurrent workers and the same one-week LSTM product fixture on GitHub-hosted runners. These are independent runs, not evidence of improved model accuracy or capacity across every endpoint. The full benchmark passed the 99.5% success and 500 ms P95 thresholds.

[Unified CI](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48020853970) · [Continuous endurance](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48020858945) · [Validation-branch smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48020858815)

The forecast runtime passed strict HIGH/CRITICAL Trivy checks. Private ingress authorization and port isolation, encrypted fixture backup and retention, deployment rollback, persistent metrics and simulated outage webhook delivery passed. The five tracked model artifact blob identifiers match v1.0.0; all 22 notebooks remain present. No real production deployment or prospective accuracy claim is made.

## Release closeout checklist

- [x] Unified CI and dedicated continuous endurance at fbd4b6f.
- [x] Alert delivery to isolated receiver.
- [x] Five artifact parity and 22 notebook inventory.
- [x] Main protection is active and latest main CI passed; detailed administrative rule configuration was not independently inspected.
- [x] Review low-severity source findings and validate all four deployment image scans.
- [x] Verify 29-slide rendering in CI.
- [x] Correct slide 24 spacing and verify the 29-slide deck in native PowerPoint and both PDF reports.
- [x] Verify all 17 jobs on 8629f22.
- [x] Final document refresh merged at ba166a4; 17/17 post-merge jobs passed.
- [x] Verify the merged main revision and remove both fully merged enterprise branches.
- [x] v1.1.0 published at 870ac60; subsequent main revisions are separately documented.

Production TLS, individual identity, real external receiver configuration, scheduled offsite backup and prospective accuracy remain separate deployment requirements. Keep v1.0.0 unchanged.

## Closeout run #2 findings

Bandit reports B404 and B603 (LOW severity) in deploy/run.py. Reviewed: the launcher uses a fixed module/argument list, sys.executable and shell=False by default; the port is passed as a separate argument. Retain the findings and existing scoped B104 exception; no new suppression. Nginx passed the strict scan. Prometheus v3.13.6 was not found in the registry; v3.16.0 is the next candidate based on the upstream release and must pass retrieval, scanning and monitoring rehearsals. Alertmanager v0.35.1 fails CVE-2026-78661 (golang.org/x/net v0.61.0; scanner reports v0.62.0 as fixed); upstream latest remains v0.35.1. Keep this gate blocking until a patched image is validated. Presentation ZIP integrity passed but LibreOffice could not load the document; the next run pins Ubuntu 24.04 and checks slide structure before rendering. This is diagnostic, not proof of a repaired presentation. All new results remain pending.

## Alertmanager remediation candidate

Upstream v0.35.1 remains the latest published release. Build both Alertmanager and amtool from its pinned source revision cc2a702d3833dcdb115465827b2820cdef8a0a38, using upstream checksummed UI assets and upgrading golang.org/x/net to v0.62.0. The build asserts both binaries contain the patched dependency. Use the same local image in Compose and the strict Trivy gate; existing alert delivery rehearsal must pass again. This is a candidate, not a verified security fix. Remove the custom build when an upstream patched release passes the same gates.

## Closeout run #4 and Prometheus remediation candidate

Run 48043187415 passed the strict patched Alertmanager and ingress image scans and source findings gate. Prometheus v3.16.0 pulled successfully but failed the same HIGH CVE-2026-78661. Build both Prometheus and promtool from pinned upstream source e2e28adeee2c5883d000fc82aca6008cfbf7e96d with checksummed UI assets and x/net v0.62.0. Require the exact patched dependency in both binaries, strict image scanning and monitoring rehearsals. Presentation parsing confirmed 29 slides but LibreOffice failed to load the original. Try a lossless-intent python-pptx package round trip in temporary storage before rendering; original deck is untouched and visual parity still requires review. These are unverified candidates until CI completes.

## Final enterprise CI evidence — 8 December 2026

Revision [8629f22](https://github.com/mightyalok00/ecommerce-intelligence/commit/8629f228e52798fe018e29c9736cc816c22ca121) passed [security closeout #5](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48043706643) (6/6 jobs) and [Capstone CI #170](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48043706529) (11/11 jobs). All four deployment image scans passed, including the patched Prometheus and Alertmanager builds. The monitored alert delivery rehearsal, short and intermediate load checks, model artifact integrity, regression suite and deployment rollback passed. The 29-slide presentation rendered successfully after temporary package normalization; a visual overview review identified a title/subtitle spacing issue on slide 24. The original PPTX and walkthrough PDF still require final compatibility/layout verification before submission. [Rendered presentation artifact](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48043706643/artifacts/16159808659). These results describe the tested revision and controlled CI fixtures, not production certification. No model retraining or promotion occurred. Earlier pending statements describe historical iterations, superseded where explicitly verified here.

## Merged main verification

Merged main revision [c47c7fd](https://github.com/mightyalok00/ecommerce-intelligence/commit/c47c7fd2d7d11db4c3f3701356c2dcfb79520a19) passed [Capstone CI](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48067861300) (11/11 jobs), [security closeout](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48067861308) (6/6), and [optimization experiments](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48067861319) (5/5). The 60-second and 300-second runs returned 4,340 and 37,700 valid forecasts at 100% success with P95 latency of 162.95 ms and 89.89 ms. The separate [30-minute run](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48020858945) on fbd4b6f returned 193,280 valid forecasts at 100% success and 104.67 ms P95. All runs used a controlled one-week LSTM request. The frozen artifacts are byte-identical to v1.0.0.

The corrected native PPTX opened and exported all 29 slides in PowerPoint 2024. Both PDF reports include an enterprise acceptance supplement with links to the tested revisions and runs.

## Verified main snapshot — 8 December 2026

Revision [ba166a4](https://github.com/mightyalok00/ecommerce-intelligence/commit/ba166a447555e3c301a89a297f684abe1306c3b4) passed [enterprise acceptance](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476544) (11/11 jobs) and [security and document closeout](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48105476804) (6/6 jobs). The smoke log records 148 passing unit tests in 25.402 seconds. The 60-second controlled forecast load test returned 4,440 valid requests (100% success; P95 166.95 ms); the 300-second test returned 28,100 valid requests (100% success; P95 123.44 ms). These are revision-specific CI fixture results, not hosted capacity. The earlier 30-minute benchmark remains a separate historical run. All five frozen model artifacts passed parity against v1.0.0. The repository contains 22 notebooks. CI rendered the 29-slide PPTX and validated the 10-page walkthrough and 8-page business impact PDF. Published model accuracy metrics remain unchanged; experimental results are not deployed-model scores. [v1.1.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.1.0) is published at revision 870ac60; this subsequent main snapshot includes the dashboard and documentation refresh. [v1.0.0](https://github.com/mightyalok00/ecommerce-intelligence/releases/tag/v1.0.0) remains preserved. Hosted interactive functionality remains independently unverified.

## Post-merge acceptance — 9 December 2026

Revision [0154bdf](https://github.com/mightyalok00/ecommerce-intelligence/commit/0154bdfff44b1ebd5fa4712fccfd9fb399623cdc), following PR #6, passed [Capstone CI #195](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48241153330) (11/11 jobs) and [security closeout #21](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48241153287) (6/6 jobs), including model parity, document rendering and the 300-second fixture load test. Earlier request counts, latency and test counts remain attached to their original revisions; no new numerical measurements are asserted here. The tracked outputs of all 22 notebooks are cleared. The [source notebook audit](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48279062497/job/148221054343) executed the source generator and seven source exports. Full runtime verification of the other 14 notebooks remains open. The audit extracted text from all 18 PDF pages. A hosted smoke test verified the France sales filter, local forecast generation, and a RetailGPT answer from saved sales evidence. The hosted MySQL page requires an MCP connection, and the forecast used Streamlit because FastAPI was unavailable. Full numerical verification of embedded screenshots remains open. Slide 6 reports the two-week historical LSTM RMSE as 101.15, rounded from 101.152 in the multi-objective report. Published model artifacts and metrics are unchanged.
