# Notebook guide

Use Jupyter with the repository's Python environment. Install `requirements.txt` for the analytical notebooks or `requirements/test.txt` for the optional verification steps. Open notebooks from the repository checkout.

| Start here | What it covers |
| --- | --- |
| [Repository review](13_repository_review.ipynb) | Saved model results, comparison horizons, release checks, and the optional independent forecast evaluator |
| [Data preparation](10_prepare_transactions.ipynb) and [MySQL load](load_data.ipynb) | Original workbook, cleaned transactions, and the database import |
| [Data quality](01_data_quality.ipynb), [product pairs](02_product_pairs.ipynb), and [sales EDA](03_sales_eda.ipynb) | Data validation, market trends, and basket relationships |
| [RFM features](04_customer_rfm.ipynb) and [customer segmentation](06_customer_segmentation.ipynb) | Customer features and cluster profiles |
| [Weekly demand](05_weekly_demand.ipynb), [Random Forest](07_demand_forecast.ipynb), and [LSTM](08_lstm_forecast.ipynb) | Forecast features, training, and historical evaluation |
| [Product recommendations](09_product_recommender.ipynb) and [model evaluation](11_model_evaluation.ipynb) | Offline ranking and published model comparisons |
| [Reproduction and service checks](12_reproduction_and_service_checks.ipynb) | Local runs for inspecting release behavior and evidence |

## Python source notebooks

Every tracked Python file appears once in the seven source notebooks. Each module has a review note above its export cell. The cell writes an exact copy of the module to a temporary directory. Edit the tracked Python file for application changes, then run [Refresh source notebooks](00_refresh_source_notebooks.ipynb) and review the resulting diff.

| Source area | Notebook |
| --- | --- |
| API | [Endpoints and telemetry](source/api.ipynb) |
| App | [Dashboard, inference, and RetailGPT](source/app.ipynb) |
| Deployment | [Service startup](source/deploy.ipynb) |
| MySQL tooling | [MCP reporting](source/mcp_server.ipynb) |
| Scripts | [Evaluation and verification commands](source/scripts.ipynb) |
| Tests | [Automated checks](source/tests.ipynb) |
| Training | [Models and experiments](source/training.ipynb) |

[Engineering guide](../docs/ENGINEERING_GUIDE.md) · [Reports index](../reports/README.md)
