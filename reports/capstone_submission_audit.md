# Ecommerce Intelligence submission audit

Reviewed 4 December 2026 against the capstone PDF. Estimated score: **87/100**.

| Rubric area | Score | Assessment |
| --- | ---: | --- |
| Problem understanding and data quality | 10/10 | Business objectives, cleaning rules, and an empty-database load with zero rows added on rerun. |
| Python and reproducibility | 13/15 | Working notebooks and reusable app modules. Expand fresh-install and SQL export instructions. |
| SQL and database design | 15/15 | Normalized schema, ER diagram, constraints, indexes, and eight exercises. |
| Machine learning | 15/15 | K-Means segmentation and Random Forest forecasting with evaluation and interpretation. |
| Deep learning | 15/15 | LSTM with training-only scaling and a comparison on the same holdout. |
| Application and deployment | 9/15 | Six Streamlit pages and local FastAPI work. Public deployment remains pending. |
| Documentation and presentation | 7/10 | Slides, screenshots, and demo outline are ready. Final report, GitHub submission, and live demo are pending. |
| Testing and responsible use | 3/5 | Loader reruns and API edge cases passed. Privacy documentation and credential review are pending. |

## Verified results

- The workbook loader inserted 541,909 lines into an empty test database. The raw and normalized loaders both added zero rows on rerun.
- Streamlit and FastAPI returned HTTP 200 on their local health endpoints. Two-week forecasts succeeded for Last week, Random Forest, and LSTM. An unknown product returned 404. Invalid horizons and models returned 422.
- The dashboard walkthrough covered the France filter, monthly SQL trends, customer segmentation and recommendations, an LSTM forecast, and its monitoring timestamp.

## Remaining submission work

1. Publish Streamlit and verify the public dashboard and forecast. Keep the local run option.
2. Prepare the GitHub submission when ready. Exclude credentials and local environments and document how to obtain or regenerate required files.
3. Finish the report with architecture, privacy considerations, and future improvements. Expand the README so a reviewer can reproduce evaluations from a fresh copy.
4. Deliver the short live demo covering one SQL query, one supervised ML prediction, and one deep-learning forecast. Screenshots already provide backup evidence.

The score is an estimate. Data-drift checks and neural recommendations are optional.
