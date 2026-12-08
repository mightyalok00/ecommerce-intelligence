# Enterprise pilot readiness

Baseline: `3dc7189b31b89e848d191b815bdb7e523f4e586f`. Stable release v1.0.0 remains unchanged. No training or artifact promotion is authorized.

## Acceptance gates

| Phase | Existing evidence | Next evidence required |
| --- | --- | --- |
| Security | Partial Bandit and pinned dependency scan | Full installed dependency audit, static scan, image scan and reviewed findings |
| Access control | Request validation and private report deployment guidance | Fail-closed private deployment, tested roles and secret handling; keep public demo isolated |
| Performance | 540 local ASGI requests | Real HTTP workload, sustained traffic and resource measurements |
| Observability | Process-local forecast metrics and health routes | Persistent telemetry and tested alert delivery |
| Recovery | Container rollback and MySQL integration | Isolated backup/restore, data reconciliation and measured recovery time |
| Data reliability | Input rejection and historical drift diagnostics | Incremental ingestion checks, freshness and prospective outcome monitoring |

Security findings are evidence, not a reason to silently weaken checks. A failed gate blocks promotion. Hosted uptime, independent model outcomes and actual ROI need a business pilot.

## Initial CI experiments

Security audit runs on the enterprise branch only. The HTTP probe targets the isolated forecast container; it does not call the hosted application or paid services. MySQL recovery rehearsal uses only disposable CI schemas. Results must be reviewed before merging.

## Pilot targets

Provisional targets: valid request success >=99.5%, forecast p95 <=500 ms at the agreed load, RPO 24 hours, RTO 30 minutes. A short CI probe cannot establish these sustained service objectives. Use measured limits to set pilot capacity.

## Status

Branch created; initial audit and rehearsal checks proposed. Authentication, persistent monitoring, incremental ingestion and prospective validation remain implementation work. No enterprise certification is claimed.

## Security review — B104

The initial enterprise run found no known vulnerabilities in the installed dependency audit. Bandit reported a medium-confidence, medium-severity B104 finding on the dashboard's intentional all-interface bind in `deploy/run.py`. The public Streamlit listener must be reachable by container ingress; the companion API binds only to 127.0.0.1. The exact dashboard line has a scoped B104 exception, not a global rule disable. Private deployments require authenticated TLS ingress and restricted container networking. This exception does not establish external penetration-test results or safe direct public exposure of private records. Two low-severity findings were also counted by Bandit; review remains pending. The security job now runs separately from functional smoke tests and still fails the workflow on unresolved findings at the configured threshold. Both jobs must pass before promotion.

The isolated synthetic MySQL backup and restoration rehearsal passed on run 47989619493. Full application-data recovery and sustained load testing remain pending.

## Access, workload and telemetry increment

The optional standalone API mode `RETAIL_API_ACCESS_MODE=private` requires three distinct deployment-generated secrets of at least 32 characters: `RETAIL_API_ADMIN_TOKEN`, `RETAIL_API_ANALYST_TOKEN`, `RETAIL_API_VIEWER_TOKEN`. Keep them outside Git. Only liveness is public. The viewer can read readiness, the analyst can request forecasts and reports, and the admin can also read metrics. Chat still requires its existing separate token; integration with private mode is pending. This is service-token RBAC, not individual identity, JWT, SSO or a complete private dashboard. The default demo mode preserves existing behaviour and must not expose private data. Use TLS and an authenticated ingress before private deployment.

The new /metrics/prometheus endpoint exposes process-local cumulative latency histograms and request counters alongside existing JSON metrics. External Prometheus persistence, dashboards and alert delivery are not yet configured. The isolated HTTP test adds a 60-second continuous workload and a container resource snapshot. It is not the proposed 30-minute capacity test. CI and regression results are pending.

## Acceptance increment — recovery, data quality and monitoring

The latest previously verified revision is 9eed09c: three workflows and four jobs passed. The next increment adds an application-schema fixture restore (six tables, checksum verification, sorted row comparison), snapshot validation using the existing weekly-sales validator and historical drift detector, and a local Prometheus stack with a named persistent volume. Alert rules cover scrape failure and forecast server error ratio; promtool checks and a synthetic outage-rule test are included.

Run the isolated demo monitoring stack from the repository root with `docker compose -f deploy/monitoring/compose.yml up --build`. It uses the public historical snapshot only; Prometheus listens on host loopback. For private deployments configure authenticated scraping, TLS, secret management and an alert receiver separately. Rule evaluation is not proof of delivered notifications.

Recovery uses disposable CI fixture data, not production records; backup scheduling, offsite retention and operational recovery drills remain pending. Snapshot staleness is reported rather than hidden; new sales are required for prospective model accuracy. The 30-minute load test, image scanning, low-severity review, private dashboard integration and final merge remain pending. New CI evidence must pass before promotion.

## Final acceptance increment

Baseline artifact comparison against v1.0.0: all five tracked artifact blob IDs match. The new independent endurance job checks 30 minutes of real HTTP traffic at ten concurrent workers, at least 99.5% successful valid predictions and P95 <=500 ms for the one-week LSTM fixture. It samples container resources and verifies the release artifact tree. Container image scanning is a separate step in that job; findings remain blocking even when workload evidence is collected. The monitoring job now rehearses restarting Prometheus with its named storage volume and querying recorded samples. All new execution results are pending.

This is still a controlled pilot candidate, not a production certification. Private dashboard identity, external alert delivery, scheduled encrypted offsite backups, review of low-severity findings and newly observed model outcomes remain outstanding. Do not merge before reviewing the acceptance evidence.

## Container security gate correction

The previous image scan failed and the running job logs were unavailable through the API. The supplied screenshot showed OpenSSL advisories CVE-2026-107494 and CVE-2026-124709. The build now refreshes the base image and installs available distribution security updates; the strict HIGH/CRITICAL scan is retained. Endurance testing now runs only after a successful scan. No claim is made that these advisories have available fixes or that all findings are remediated until the new scan reports success. Full findings must be reviewed if the gate remains red.

## Alternative runtime candidate

Run 48003799075 reported 47 HIGH and zero CRITICAL Debian 13.8 package findings after available upgrades. The scan failed and endurance was correctly skipped. This candidate selects the explicit Python 3.12 Debian Bookworm base, retains package updates and the strict scanner, and runs both image targets as UID 10001 instead of root. The build checks the effective UID. No CVEs are ignored. The alternate distribution may have its own findings; compatibility, security and endurance must be established by CI before promotion. The change is isolated to the enterprise branch.

## Minimal runtime candidate (batch 1)

Bookworm candidate e451fb0 reported 78 HIGH and two CRITICAL findings and is rejected for promotion. The next candidate uses Ubuntu 24.04 LTS with explicit Python 3.12 and a two-stage build. The runtime omits the builder's venv installation tooling, uses only declared OS runtime dependencies, and retains the exact Python requirements and model artifacts. A CI import probe covers TensorFlow, NumPy, scikit-learn, SQLite and OpenSSL; the effective user remains 10001. The endurance container additionally runs with no Linux capabilities, no privilege escalation, a read-only root filesystem and bounded writable temporary mounts. A CycloneDX SBOM is retained for review. The strict HIGH/CRITICAL gate remains unchanged; no CVE exemptions are added. Ubuntu may report its own vulnerabilities; no remediation or compatibility claim is made until CI completes. Dashboard functionality beyond existing regression checks and all remaining operational acceptance items remain pending.

## Isolated CI acceptance (supersedes the automatic 30-minute job)

Commit 14392ba passed the Ubuntu runtime HIGH/CRITICAL security gate, runtime imports and SBOM upload. Its endurance job was cancelled after about seven minutes; this is not a measured failure or a completed benchmark. Routine enterprise CI now separates runtime compatibility, image security/SBOM and stable artifact integrity into independent jobs, followed by 60-second and 300-second load gates. Both load jobs use a shared reusable workflow that rebuilds and scans its exact image before running under the existing runtime restrictions. Progress is logged every 30 seconds. Thresholds remain at least 99.5% valid responses and P95 <=500 ms for the fixture. The full 1800-second continuous test is a separate opt-in workflow; it can be dispatched once its workflow file is on the default branch, or triggered by pushing the accepted revision to enterprise-endurance-validation before merge. No automatic 30-minute test runs on ordinary enterprise pushes. Short tests do not replace the continuous final acceptance test. No security findings are suppressed. New workflow results remain pending.

## Operational security batch 1

Optional private dashboard ingress: deploy/private/compose.yml publishes only Nginx on loopback, requires an externally generated htpasswd file and protects all HTTP paths including the Streamlit websocket route. Use a trusted TLS ingress or SSH tunnel; do not expose this HTTP port publicly. Create a bcrypt htpasswd file using htpasswd -cB on a trusted host, allow the proxy process read access and set DASHBOARD_HTPASSWD_FILE to its absolute path. Start with docker compose -f deploy/private/compose.yml up --build. The internal dashboard/API are not directly published; the internal API retains demo service mode on loopback. This is a shared dashboard access boundary, not per-user RBAC or SSO. The public demo remains unchanged. CI rehearses authorized HTTP access and unauthorized rejection, not real TLS or an authenticated websocket session. Nginx image security remains a separate deployment review requirement.

Encrypted MySQL backup: run bash deploy/backup/mysql-backup.sh on a trusted host with mysqldump, gzip, GPG and flock. Supply MYSQL_BACKUP_CNF and BACKUP_KEY_FILE as external mode-600 files and BACKUP_DIR as a dedicated absolute path. Use a least-privilege dump account appropriate for the schema and views. BACKUP_DATABASE defaults to ecommerce_intelligence and BACKUP_RETENTION_DAYS to 30. Schedule daily using the host's cron or systemd timer (for example 0 2 * * * with a restricted wrapper exporting those paths). Retain a separately protected key and copy encrypted backups and checksums offsite. The script locks concurrent executions, encrypts without a plaintext dump on disk, validates decompression before publishing, and prunes expired backups only after success. CI rehearses encrypted fixture restoration and retention. Scheduling, offsite storage, production restoration, TLS and actual credential provisioning require a deployment host and remain unverified. No secrets or production data are committed.

### Dashboard ingress rehearsal correction

Run 48014822470 recorded HTTP 200 for valid credentials and HTTP 401 for missing or incorrect credentials, including the unauthenticated stream route. Its final assertion used Docker Compose port output as a proxy for host publishing; exposed-only ports can produce a nonempty placeholder. The revised assertion inspects the container's actual HostConfig.PortBindings and rejects any host binding. Authentication checks remain unchanged. The encrypted database backup rehearsal passed in run 48014822421. The revised ingress job still requires CI validation.

## Unified routine CI

The smoke, MySQL and deployment rollback workflows now share smoke.yml, with their existing jobs retained independently and parallel where dependencies permit. The reusable load workflow and full endurance workflow remain separate; optimization experiments retain their original branch/manual triggers. No acceptance gate is removed. The old mysql.yml and deployment.yml entrypoints are removed on this branch to prevent duplicate automatic runs; their job bodies are preserved in smoke.yml. Existing branch protection check names must be reviewed before merge. Unified CI serializes runs on the same ref without cancelling an already running run; GitHub concurrency may replace an older pending run. Existing runs from the old workflow definitions are not cancelled retroactively. Validation is pending.

## Batch 2–4 candidate

Optional Alertmanager overlay: set ALERT_WEBHOOK_URL_FILE to a protected external file containing a compatible HTTPS webhook URL accessible to Alertmanager; grant the container read access. Run docker compose -f deploy/monitoring/compose.yml -f deploy/monitoring/alerting.compose.yml up --build. The default monitoring stack remains unchanged. The CI-only receiver overlay exercises Prometheus -> Alertmanager -> isolated HTTP receiver by stopping the API after a healthy scrape and asserting delivery of ForecastApiUnavailable. This does not demonstrate delivery to a real external service. Use an approved receiver/relay, TLS, private networking and secure credential handling in deployment. The artifact upload action is updated to v7.0.2. Results are pending. The full endurance validation branch must point to the exact release candidate. See reports/enterprise_release_acceptance.md for remaining release gates.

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

## Final enterprise CI evidence — 8 December 2026

Revision [8629f22](https://github.com/mightyalok00/ecommerce-intelligence/commit/8629f228e52798fe018e29c9736cc816c22ca121) passed [security closeout #5](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48043706643) (6/6 jobs) and [Capstone CI #170](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48043706529) (11/11 jobs). All four deployment image scans passed, including the patched Prometheus and Alertmanager builds. The monitored alert delivery rehearsal, short and intermediate load checks, model artifact integrity, regression suite and deployment rollback passed. The 29-slide presentation rendered successfully after temporary package normalization; a visual overview review identified a title/subtitle spacing issue on slide 24. The original PPTX and walkthrough PDF still require final compatibility/layout verification before submission. [Rendered presentation artifact](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48043706643/artifacts/16159808659). These results describe the tested revision and controlled CI fixtures, not production certification. No model retraining or promotion occurred. Earlier pending statements describe historical iterations, superseded where explicitly verified here.
