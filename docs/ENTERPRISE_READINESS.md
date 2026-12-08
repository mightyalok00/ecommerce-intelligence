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
