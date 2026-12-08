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
