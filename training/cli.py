"""Train one capstone model and export it to an isolated run directory."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
WEEKLY_INPUT = ROOT / "data/processed/weekly_product_demand.csv"
DEFAULT_COMPARISON = ROOT / "reports/weekly_demand_test_predictions.csv"


def train_kmeans(source, output):
    from joblib import dump

    from .inputs import read_rfm
    from .segmentation import FEATURES, fit_segments, score_clusters

    rfm = read_rfm(source)
    _, scores = score_clusters(rfm[FEATURES])
    model, segments, profile, _ = fit_segments(rfm, scores)
    dump(model, output / "customer_kmeans_v1.joblib")
    scores.to_csv(output / "customer_cluster_scores.csv", index=False)
    segments.to_csv(output / "customer_segments.csv", index=False)
    profile.round(2).to_csv(output / "customer_segment_profiles.csv")


def train_random_forest(source, output):
    from joblib import dump

    from .inputs import read_weekly
    from .random_forest import fit_and_score, select_depth, split_weeks

    train, validation, test = split_weeks(read_weekly(source))
    depth, validation_scores = select_depth(train, validation)
    model, predictions, scores = fit_and_score(train, validation, test, depth)
    dump(model, output / "weekly_random_forest_v1.joblib")
    validation_scores.to_csv(output / "weekly_demand_validation_metrics.csv", index=False)
    scores.to_csv(output / "weekly_demand_test_metrics.csv", index_label="model")
    predictions.to_csv(output / "weekly_demand_test_predictions.csv", index=False)


def train_lstm(source, output, comparison_source):
    from joblib import dump

    from .inputs import LSTM_INPUT_FEATURES, read_comparison, read_weekly
    from .lstm import fit_lstm, prepare_holdout, score_lstm

    comparison = read_comparison(comparison_source)
    weekly = read_weekly(source, features=LSTM_INPUT_FEATURES)
    train, validation, test = prepare_holdout(weekly, comparison)
    model, scaler, history = fit_lstm(train, validation)
    predictions, scores = score_lstm(model, scaler, test, comparison)
    predictions["lstm_error"] = predictions["lstm"] - predictions["units_sold"]
    weekly_errors = predictions.groupby("week_start")["lstm_error"].agg(["sum", "mean"])
    model.save(output / "weekly_lstm_v1.keras")
    dump(scaler, output / "weekly_lstm_scaler_v1.joblib")
    history.to_csv(output / "lstm_training_history.csv")
    scores.to_csv(output / "lstm_test_metrics.csv")
    predictions.to_csv(output / "lstm_test_predictions.csv", index=False)
    weekly_errors.to_csv(output / "lstm_weekly_errors.csv")


def train_recommender(source, output):
    import pandas as pd
    from joblib import dump

    from .inputs import read_retail
    from .recommender import evaluate_recommender, fit_recommender, purchase_holdout, recommend

    retail = read_retail(source)
    purchases, train, test, _ = purchase_holdout(retail)
    metrics = evaluate_recommender(fit_recommender(train), test)
    model = fit_recommender(purchases)
    dump(model, output / "product_recommender_v1.joblib")
    metrics.to_csv(output / "recommender_test_metrics.csv")
    rows = (
        {"customer_id": customer, "rank": rank, **item}
        for customer in model["history"]
        for rank, item in enumerate(recommend(model, customer), start=1)
    )
    pd.DataFrame(rows).to_csv(output / "customer_recommendations.csv", index=False)
    pd.DataFrame(recommend(model, None)).to_csv(output / "popular_products.csv", index=False)


COMMANDS = {
    "kmeans": (train_kmeans, ROOT / "data/processed/customer_rfm.csv"),
    "random-forest": (train_random_forest, WEEKLY_INPUT),
    "lstm": (train_lstm, WEEKLY_INPUT),
    "recommender": (train_recommender, ROOT / "data/Online Retail.xlsx"),
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    models = parser.add_subparsers(dest="model", required=True)
    for name, (trainer, default_source) in COMMANDS.items():
        command = models.add_parser(name)
        command.set_defaults(trainer=trainer)
        command.add_argument("--input", type=Path, default=default_source,
                             help="input dataset (default: %(default)s)")
        command.add_argument("--output-dir", type=Path, required=True,
                             help="new directory for model files and evaluation CSVs")
        if name == "lstm":
            command.add_argument("--comparison", type=Path, default=DEFAULT_COMPARISON,
                                 help="matching Random Forest test predictions (default: %(default)s)")
    args = parser.parse_args(argv)

    output = args.output_dir.absolute()
    if output.exists() or output.is_symlink():
        parser.error(f"output directory already exists: {output}")
    extra_sources = [args.comparison] if args.model == "lstm" else []
    for source in (args.input, *extra_sources):
        if not source.is_file():
            parser.error(f"input file does not exist: {source}")

    from .inputs import TrainingInputError

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".training-", dir=output.parent) as workspace:
        staged = Path(workspace) / "result"
        staged.mkdir()
        try:
            args.trainer(args.input, staged, *extra_sources)
        except TrainingInputError as error:
            parser.error(str(error))
        staged.rename(output)
    print(f"Saved {args.model} model and evaluation to {output}")


if __name__ == "__main__":
    main()
