# Release audit extension

The previous verified revision is 324f6e1 (139 tests, three passing workflows). The new direct dependency candidate setuptools 84.1.0 returned no known vulnerabilities in the isolated pinned-only pip-audit check, versus two distinct advisory IDs on 80.9.0. The full dependency graph and CI compatibility are not yet established.

The isolated source scan covered 2,056 lines in api, app and mcp_server with zero Bandit findings. The in-process baseline audit returned 600/600 successful requests and 8/8 validation/authentication checks. Baseline forecast p95 was 4.362, 21.355 and 45.006 ms at concurrency 1, 5 and 10. These are not production network measurements.

The existing smoke workflow now schedules 540 timed local forecast calls across three frozen models, two horizons and three concurrency levels, with artifact hashes checked before and after. It also schedules 100 unique author-labelled document retrieval questions across five approved reports. This measures document-level retrieval, not factual answer correctness, external independent annotation or hosted LLM quality. Results will be in the CI logs; no scores are asserted before execution. The existing eight-question gate remains unchanged.

No published model is retrained by these new scripts. Existing CI retains its separate small reproduction check.


## Verified audit update — 6 December 2026

[Final release verification](final_release_verification.md) documents 139 passing tests, three successful workflows, 540/540 frozen API requests, and 100-question document retrieval (Hit@5 87%, MRR@5 0.831167). The 22-slide presentation now contains all eleven genuine captures. Setuptools 84.1.0 passed CI compatibility. All five published model hashes remain unchanged. Results are from revision b54454c; hosted capacity, answer-level accuracy and full transitive security are not established.
