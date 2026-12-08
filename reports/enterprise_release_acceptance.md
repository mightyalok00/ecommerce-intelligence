# Enterprise release acceptance candidate

Baseline evidence: commit a638466, unified workflow [48016454480](https://github.com/mightyalok00/ecommerce-intelligence/actions/runs/48016454480), 11/11 jobs and 148 unit tests passed.

| Check | Verified baseline |
| --- | --- |
| 60-second HTTP benchmark | 5,660 valid requests, 100% success, P95 124.77 ms |
| 300-second HTTP benchmark | 21,640 valid requests, 100% success, P95 167.14 ms |
| Five model artifacts | Stable v1.0.0 parity |
| Private ingress | Authorized HTTP access, unauthorized rejection, no host port publishing |
| Recovery | Encrypted fixture backup, retention and restore |
| Container image | HIGH/CRITICAL Trivy gate passed |

## Promotion checklist

- [ ] Unified CI at final candidate revision.
- [ ] Alertmanager outage delivery to isolated receiver.
- [ ] Full uninterrupted 1800-second benchmark at candidate revision (>=99.5% valid responses and P95 <=500 ms).
- [ ] Review branch protection and required check names, because routine workflows were consolidated.
- [ ] Review low-severity and dashboard/monitoring image security findings.
- [ ] Review and merge only after acceptance; preserve v1.0.0.

Production TLS, individual identity, external receiver configuration, actual scheduled offsite backups and prospective accuracy require a real deployment or fresh sales. Historical fixture results are not production certification. No change to trained artifacts or their model metrics is implied. Existing submission slides describe the academic release; update enterprise presentation only with verified final evidence.
