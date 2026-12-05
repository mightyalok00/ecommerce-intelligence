# Customer segment stability

The published K-Means pipeline reproduced all 4,338 customer assignments. This audit reused its three clusters and preprocessing. It refit the pipeline with 10 random starts on all customers and with 10 samples of 3,470 customers drawn without replacement (80% of the snapshot, rounded down). The sampling trials reused the published K-Means random seed. Each refit scored all customers, including those omitted from the fit. Cluster IDs were matched one-to-one by maximizing membership agreement.

## Segment profiles and results

| Published segment | Customers | Median days since purchase | Median orders | Median net spend | Lowest overlap in sample trials |
|---|---:|---:|---:|---:|---:|
| 0 · Recent repeat buyers | 2,057 | 19 | 5 | £1,517.08 | 96.19% |
| 1 · Less recent buyers | 2,247 | 132 | 1 | £329.25 | 97.23% |
| 2 · Frequent high spenders | 34 | 4.5 | 44.5 | £50,638.96 | 55.88% |

The audit flags a segment when its Jaccard overlap drops below 90% in any trial. Jaccard overlap divides members shared by both assignments by all members in either assignment. Segments 0 and 1 cleared that threshold in every trial. Segment 2 kept all 34 members across random-start trials. In three sample trials it fell below the threshold, and its smallest refit contained 19 of the 34 published members. Treat this group as a useful profile of this snapshot with membership sensitive to the customers included in the fit.

Overall aligned agreement ranged from 99.61% to 100% for random starts and from 98.18% to 99.98% for sample trials. Among customers omitted from a trial's fit, agreement ranged from 98.27% to 100%. The aggregate agreement is dominated by the two larger segments. This audit measures sensitivity within one snapshot. Stability across later periods would require a separate time-based evaluation.

## Reproduce

```text
python -m training.cli segment-stability --output-dir runs/segment-stability
```

The command records hashes of the RFM snapshot, the published model, and the published assignments. See [trial metrics](segment_stability_runs.csv), [per-segment details](segment_stability_details.csv), and the [summary](segment_stability_summary.csv).
