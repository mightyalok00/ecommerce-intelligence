# Release finalization and reviewer checklist

## Published release baseline

As of 5 December 2026, commit [8372f8c](https://github.com/mightyalok00/ecommerce-intelligence/commit/8372f8c581576005a2b8494dcb8d402ca4bac0f3) passed [76 unit tests and container checks](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47532793594) and the [isolated deployment/rollback rehearsal](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47532793660). Node.js 20 warnings were absent from these completed logs. The new finalization commit still requires its own CI verification.

| Published forecast (original matched one-week holdout, 30,171 product-weeks) | MAE | RMSE |
|---|---:|---:|
| Last week | 29.44 | 109.42 |
| Random Forest | 28.95 | 97.45 |
| LSTM | 26.02 | 95.85 |

Published recommendation Precision@10 was 4.72%, Recall@10 3.93%; K-Means silhouette was 0.4439. See the committed reports for evaluation protocols. Experimental LSTM promotion remains on hold. No retraining or replacement is required for the capstone.

## Verification boundaries

- Dependency changes: test-only HTTPX2, separate from MCP's HTTPX dependency; temporary Pyparsing 3.2.5 compatibility pin while YData Profiling constrains Matplotlib. Reassess when upstream constraints change. No warning filters.
- Database: the [previous isolated schema verification](fresh_database_validation.txt) records 541,909 order items, 4,372 customers and 4,070 products. The new MySQL workflow exercises a disposable two-row sales/return fixture with read-only views, the actual dashboard data path and real MCP-backed HTTP report routes. This is not evidence of a hosted database.
- Hosted dashboard: the URL could not be accessed by the audit environment; the previous handoff reported a sign-in redirect. Verify in a signed-out browser and test all six pages. Do not advertise the snapshot as live MySQL.
- Hosted MySQL: requires private database connectivity and credentials configured by the deployment owner. Use separate read-only accounts; grant SELECT on the views each account needs. See [deployment](../deploy/README.md) and [MCP setup](../mcp_server/README.md). Never expose the local database or credentials.
- GitHub administration: at the baseline, main was unprotected and two merged branches remained. In GitHub Settings > Branches or Rulesets require pull requests and successful smoke, deployment and MySQL integration checks; delete merged branches only after confirming zero unique commits. These are owner-side actions, not accomplished by documentation.
- Security: use the ignored local credential files or host secret manager; optional MCP routes must remain disabled for public unauthenticated services. Do not interpret this checklist as a completed vulnerability scan.

## Reviewer checklist

1. Verify the latest CI results, test count and warning logs.
2. Check public HTTPS access in a signed-out browser and run the demo in README.
3. If using hosted MySQL, verify the dashboard source explicitly reports MySQL, and compare monthly totals with the saved export; exercise both protected MCP report routes.
4. Present the published metrics and explain that forecasts estimate historical observed sales, not inventory-aware demand. Do not present experimental metrics as deployed results.
5. Keep the published model artifacts unchanged unless a replacement passes all promotion gates.

## Final verified CI evidence (5 December 2026)

Commit [dcd9803](https://github.com/mightyalok00/ecommerce-intelligence/commit/dcd9803cabf09805777307a9fd62d900233dcec5) passed all three workflows: [smoke](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47534576720) (76 tests), [MySQL](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47534576676) (real fixture and both reports), and [rollback](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/47534576731) (missing-model readiness failure and known-good recovery). No targeted deprecation warnings were found in these completed logs. Five model artifact hashes remained unchanged. The release candidate notes are in [RELEASE_NOTES.md](../docs/RELEASE_NOTES.md); release publication, branch administration and hosted verification are still outstanding.
