# Model optimization protocol

Base release: e0f4c9f28b8cda9fb7ea2ef2a8d97bb2f165e1f8.
All work is experimental; do not overwrite released artifacts or change serving defaults.

## Acceptance criteria
- Reuse identical rolling test keys and actuals for all forecast comparisons. Select parameters on validation only.
- Compare against the four-week moving average (MAE 22.9019568, RMSE 80.6150496 on 86,597 rows). Apply existing forecast promotion gates, including coverage, horizons, latency and API compatibility.
- Treat previously inspected test windows as retrospective evidence, not independent final validation.
- Compare recommendation candidates on identical customer windows, novel-item targets and full catalog; report precision, recall, hit rate, NDCG and coverage. Preserve cold-start fallback.
- Assess clustering with silhouette, cluster sizes, stability and interpretability; do not optimize silhouette alone.
- Evaluate RetailGPT retrieval separately from grounded factual answer correctness, using labelled questions and abstention checks.
- Retain current release until all relevant gates pass. Report failures as well as improvements.

## Execution order
1. Freeze baseline (branch established).
2. Add leakage-safe lag and rolling features.
3. Compare forest and histogram gradient boosting on common rows.
4. Extend existing recurrent experiments (GRU and CNN-LSTM if justified).
5. Select statistical/ML blends on validation; test full fallback route.
6. Compare hybrid recommender against existing recency candidate.
7. Compare segmentation candidates and stability.
8. Expand RetailGPT evaluation and retrieval experiments.
9. Validate fixed candidates independently where fresh data exists.
10. Promote only passing artifacts, update docs and verify CI.

No new scores are claimed by this protocol.
