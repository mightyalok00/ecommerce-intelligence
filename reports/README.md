# Reports and evaluation evidence

Use this index to locate the capstone deliverables and distinguish historical evaluation, automated checks and deployment evidence.

| Area | Primary evidence |
| --- | --- |
| Project overview | [Capstone report](capstone_report.md), [walkthrough PDF](capstone_walkthrough.pdf), [submission checklist](submission_checklist.md) |
| Data and SQL | [Data dictionary](data_dictionary.md), [ER diagram](database_er_diagram.md), [SQL exercises](../sql/analytics_queries.sql), [fresh database validation](fresh_database_validation.txt) |
| Segmentation | [Cluster profiles](customer_segment_profiles.csv), [stability audit](customer_segment_stability.md) |
| Forecasting | [Common holdout metrics](lstm_test_metrics.csv), [forecast engineering](forecast_engineering.md), [baseline comparison](baseline_summary.csv), [promotion decision](forecast_promotion.md), [high-volume challenger](high_volume_forecast_challenger.md) |
| Recommendations | [Test metrics](recommender_test_metrics.csv), [rolling evaluation](recommender_evaluation.md), [coverage audit](recommender_coverage.md) |
| RetailGPT | [Setup and limitations](retailgpt.md), [100-question retrieval benchmark](final_release_verification.md#100-question-document-retrieval) |
| Experimental optimization | [Closeout report and release decision](model_optimization_closeout.md) |
| Verification | [Reproduction audit](capstone_submission_audit.md), [verification snapshot](verification_snapshot.md), [release audit](final_release_verification.md) |
| Presentation | [Demo outline](demo_outline.md), [screenshot index](demo/README.md), [PowerPoint](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx) |

## Reading the evidence

- Published forecast metrics use a common historical one-week holdout of 30,171 product-weeks. Separate rolling evaluations have different cohorts and must not be combined with those metrics.
- Recommendation metrics describe offline purchase prediction, not conversion or revenue uplift.
- Document retrieval scores are not factual answer accuracy.
- Local API benchmarks and CI rehearsals are not hosted performance or public MySQL connection checks.
- Use the [current Actions results](https://github.com/mightyalok00/ecommerce-intelligence/actions) for revision-specific workflow status.

[Project overview](../README.md) · [Engineering guide](../docs/ENGINEERING_GUIDE.md)
