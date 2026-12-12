# Evaluation and release evidence

Start with the [technical report](capstone_report.md) for the business findings and system design, or open the [repository review notebook](../notebooks/13_repository_review.ipynb) to inspect the saved comparison tables.

The [CSV report notes](csv_report_notes.md) explain what each row represents, how to read the key columns, and which results can be compared.

## Forecast decision

The released LSTM remains in service. The high-volume rule and residual LSTM improved on the fold-trained LSTM recipe in historical testing and passed clean-container serving checks. Both remain on **HOLD** for production promotion pending validation on newly observed sales.

| What to verify | Primary evidence |
| --- | --- |
| Released forecast performance | [One-week holdout metrics](lstm_test_metrics.csv), [forecast methodology](forecast_engineering.md) |
| High-volume rule and its 80/100 pilot-readiness assessment | [Challenger study](high_volume_forecast_challenger.md), [per-horizon metrics](high_volume_forecast_metrics.json) |
| Residual LSTM and its 75/100 pilot-readiness assessment | [Successor study](lstm_successor.md) |
| Accuracy, coverage, latency, and compatibility requirements | [Forecast promotion gates](forecast_promotion.md), [prospective pilot](prospective_forecast_pilot.md) |

## Supporting evidence

| Area | Primary evidence |
| --- | --- |
| Data and SQL | [Data dictionary](data_dictionary.md), [ER diagram](database_er_diagram.md), [SQL exercises](../sql/analytics_queries.sql) |
| Segmentation and recommendations | [Segment stability](segment_stability_summary.csv), [held-out recommendation results](recommender_test_metrics.csv) |
| RetailGPT and other experiments | [RetailGPT methods](retailgpt.md), [optimization closeout](model_optimization_closeout.md) |
| Reproduction and release checks | [Reproduction audit](capstone_submission_audit.md), [release audit](final_release_verification.md), [GitHub Actions](https://github.com/mightyalok00/ecommerce-intelligence/actions) |
| Notebooks and project materials | [Notebook guide](../notebooks/README.md), [walkthrough PDF](capstone_walkthrough.pdf), [PowerPoint](../docs/submission/Ecommerce%20Intelligence%20_%20Business%20Capstone.pptx), [submission checklist](submission_checklist.md) |
| Business impact and ROI | [Business impact report (PDF)](business_impact_and_roi.pdf); illustrative time savings, cost assumptions and pilot plan, not measured business outcomes. |
| Application evidence | [Dashboard, API, and CI captures](demo/README.md) |

- [Enterprise pilot release acceptance](enterprise_release_acceptance.md): verified CI, security, recovery and endurance evidence; remaining promotion gates.
