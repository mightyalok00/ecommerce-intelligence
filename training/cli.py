"""Train one capstone model and export it to an isolated run directory."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from .manifest import describe_inputs, write_manifest

ROOT = Path(__file__).resolve().parents[1]
WEEKLY_INPUT = ROOT / "data/processed/weekly_product_demand.csv"
DEFAULT_COMPARISON = ROOT / "reports/weekly_demand_test_predictions.csv"
DEFAULT_HORIZON_METRICS = ROOT / "reports/forecast_horizon_metrics.csv"


def train_kmeans(source, output):
    from joblib import dump

    from .inputs import read_rfm
    from .segmentation import FEATURES, fit_segments, score_clusters

    rfm = read_rfm(source)
    _, scores = score_clusters(rfm[FEATURES])
    model, segments, profile, selected_count = fit_segments(rfm, scores)
    dump(model, output / "customer_kmeans_v1.joblib")
    scores.to_csv(output / "customer_cluster_scores.csv", index=False)
    segments.to_csv(output / "customer_segments.csv", index=False)
    profile.round(2).to_csv(output / "customer_segment_profiles.csv")
    (_, transformer), (_, estimator) = model.steps
    return {
        "features": FEATURES,
        "transform": transformer.get_params(),
        "cluster_candidates": scores["clusters"].tolist(),
        "selected_clusters": selected_count,
        "selection_metric": "silhouette",
        "estimator": estimator.get_params(),
    }


def forecast_splits(train, validation, test):
    return {
        label: {
            "first_week": rows["week_start"].min().date().isoformat(),
            "last_week": rows["week_start"].max().date().isoformat(),
            "rows": len(rows),
        }
        for label, rows in (("train", train), ("validation", validation), ("test", test))
    }


def train_random_forest(source, output):
    from joblib import dump

    from .inputs import read_weekly
    from .random_forest import FEATURES, TARGET, fit_and_score, select_depth, split_weeks

    train, validation, test = split_weeks(read_weekly(source))
    depth, validation_scores = select_depth(train, validation)
    model, predictions, scores = fit_and_score(train, validation, test, depth)
    dump(model, output / "weekly_random_forest_v1.joblib")
    validation_scores.to_csv(output / "weekly_demand_validation_metrics.csv", index=False)
    scores.to_csv(output / "weekly_demand_test_metrics.csv", index_label="model")
    predictions.to_csv(output / "weekly_demand_test_predictions.csv", index=False)
    return {
        "features": FEATURES,
        "target": TARGET,
        "splits": forecast_splits(train, validation, test),
        "depth_candidates": validation_scores["depth"].dropna().astype(int).tolist(),
        "selection_metric": "validation_mae",
        "estimator": model.get_params(),
    }


def train_lstm(source, output, comparison_source):
    from joblib import dump

    from .inputs import LSTM_INPUT_FEATURES, read_comparison, read_weekly
    from . import lstm

    comparison = read_comparison(comparison_source)
    weekly = read_weekly(source, features=LSTM_INPUT_FEATURES)
    train, validation, test = lstm.prepare_holdout(weekly, comparison)
    model, scaler, history = lstm.fit_lstm(train, validation)
    predictions, scores = lstm.score_lstm(model, scaler, test, comparison)
    predictions["lstm_error"] = predictions["lstm"] - predictions["units_sold"]
    weekly_errors = predictions.groupby("week_start")["lstm_error"].agg(["sum", "mean"])
    model.save(output / "weekly_lstm_v1.keras")
    dump(scaler, output / "weekly_lstm_scaler_v1.joblib")
    history.to_csv(output / "lstm_training_history.csv")
    scores.to_csv(output / "lstm_test_metrics.csv")
    predictions.to_csv(output / "lstm_test_predictions.csv", index=False)
    weekly_errors.to_csv(output / "lstm_weekly_errors.csv")
    return {
        "history_columns": lstm.HISTORY_COLUMNS,
        "splits": forecast_splits(train, validation, test),
        "seed": lstm.SEED,
        "lstm_units": lstm.LSTM_UNITS,
        "optimizer": type(model.optimizer).__name__,
        "learning_rate": lstm.LEARNING_RATE,
        "loss": model.loss,
        "fit": lstm.FIT_OPTIONS,
        "early_stopping": lstm.EARLY_STOPPING_OPTIONS,
        "epochs_run": len(history),
        "scaler": type(scaler).__name__,
    }


def train_recommender(source, output):
    import pandas as pd
    from joblib import dump

    from .inputs import read_retail
    from . import recommender

    retail = read_retail(source)
    purchases, train, test, cutoff = recommender.purchase_holdout(retail)
    metrics = recommender.evaluate_recommender(recommender.fit_recommender(train), test)
    model = recommender.fit_recommender(purchases)
    dump(model, output / "product_recommender_v1.joblib")
    metrics.to_csv(output / "recommender_test_metrics.csv")
    rows = (
        {"customer_id": customer, "rank": rank, **item}
        for customer in model["history"]
        for rank, item in enumerate(recommender.recommend(model, customer), start=1)
    )
    pd.DataFrame(rows).to_csv(output / "customer_recommendations.csv", index=False)
    pd.DataFrame(recommender.recommend(model, None)).to_csv(output / "popular_products.csv", index=False)
    return {
        "version": model["version"],
        "seed": None,
        "holdout_days": recommender.HOLDOUT_DAYS,
        "holdout_start": cutoff.date().isoformat(),
        "minimum_shared_baskets": recommender.MIN_SHARED_BASKETS,
        "top_k": recommender.TOP_K,
    }


def backtest(source, output, folds):
    from .backtest import run_backtest

    return run_backtest(source, output, folds)


def baselines(source, output, predictions, manifest, seasonal_lag):
    from .baselines import run_baselines

    return run_baselines(source, output, predictions, manifest, seasonal_lag)


def tune_forest(source, output, folds):
    from .tuning import run_forest_tuning

    return run_forest_tuning(source, output, folds)


def diagnose(source, output, baseline_file, baseline_manifest, horizon_file, *tuning_inputs):
    from .diagnostics import run_diagnostics

    return run_diagnostics(source, output, baseline_file, baseline_manifest, horizon_file, *tuning_inputs)


def lstm_experiment(source, output, baseline_file, baseline_manifest):
    from .lstm_experiment import run_lstm_experiment

    return run_lstm_experiment(source, output, baseline_file, baseline_manifest)


def intervals(source, output, predictions, manifest):
    from .intervals import run_intervals

    return run_intervals(source, output, predictions, manifest)


def promotion(source, output, baseline_file, baseline_manifest, experiment_file, experiment_manifest):
    from .promotion import run_promotion

    return run_promotion(source, output, experiment_file, experiment_manifest, baseline_file, baseline_manifest)


def segment_stability(source, output, model_file, assignments_file):
    from .segment_stability import run_segment_stability

    return run_segment_stability(source, output, model_file, assignments_file)


def evaluate_recommender(source, output):
    from .recommender_evaluation import run_recommender_evaluation

    return run_recommender_evaluation(source, output)


def compare_recommenders(source, output):
    from .recommender_candidates import run_candidate_evaluation

    return run_candidate_evaluation(source, output)


def audit_recommender_coverage(source, output):
    from .recommender_coverage import run_coverage_evaluation

    return run_coverage_evaluation(source, output)


COMMANDS = {
    "kmeans": (train_kmeans, ROOT / "data/processed/customer_rfm.csv"),
    "segment-stability": (segment_stability, ROOT / "data/processed/customer_rfm.csv"),
    "random-forest": (train_random_forest, WEEKLY_INPUT),
    "lstm": (train_lstm, WEEKLY_INPUT),
    "backtest": (backtest, WEEKLY_INPUT),
    "baselines": (baselines, WEEKLY_INPUT),
    "tune-forest": (tune_forest, WEEKLY_INPUT),
    "diagnose": (diagnose, WEEKLY_INPUT),
    "lstm-experiment": (lstm_experiment, WEEKLY_INPUT),
    "intervals": (intervals, WEEKLY_INPUT),
    "promotion": (promotion, WEEKLY_INPUT),
    "recommender": (train_recommender, ROOT / "data/Online Retail.xlsx"),
    "evaluate-recommender": (evaluate_recommender, ROOT / "data/Online Retail.xlsx"),
    "compare-recommenders": (compare_recommenders, ROOT / "data/Online Retail.xlsx"),
    "recommendation-coverage": (audit_recommender_coverage, ROOT / "data/Online Retail.xlsx"),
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
                             help="new directory for training or evaluation outputs")
        if name == "lstm":
            command.add_argument("--comparison", type=Path, default=DEFAULT_COMPARISON,
                                 help="matching Random Forest test predictions (default: %(default)s)")
        if name in ("backtest", "tune-forest"):
            command.add_argument("--folds", type=int, default=3,
                                 help="number of rolling test windows (default: %(default)s)")
        if name == "baselines":
            command.add_argument("--backtest-dir", type=Path, required=True,
                                 help="completed backtest run containing predictions and its manifest")
            command.add_argument("--seasonal-lag", type=int, default=13,
                                 help="seasonal lag in calendar weeks (default: %(default)s)")
        if name in ("diagnose", "lstm-experiment", "promotion"):
            command.add_argument("--baseline-dir", type=Path, required=True,
                                 help="completed baselines run")
        if name == "diagnose":
            command.add_argument("--tuning-dir", type=Path,
                                 help="optional matching Random Forest tuning run")
            command.add_argument("--horizon-metrics", type=Path, default=DEFAULT_HORIZON_METRICS,
                                 help="published serving-horizon evaluation (default: %(default)s)")
        if name in ("intervals", "promotion"):
            command.add_argument("--experiment-dir", type=Path, required=True,
                                 help="completed LSTM experiment run")
    args = parser.parse_args(argv)

    if args.model in ("backtest", "tune-forest") and args.folds < 1:
        parser.error("--folds must be at least 1")
    if args.model == "baselines" and args.seasonal_lag < 1:
        parser.error("--seasonal-lag must be at least 1")
    output = args.output_dir.absolute()
    if output.exists() or output.is_symlink():
        parser.error(f"output directory already exists: {output}")
    sources = {"dataset": args.input}
    trainer_options = []
    if args.model == "lstm":
        sources["comparison"] = args.comparison
        trainer_options = [args.comparison]
    if args.model in ("backtest", "tune-forest"):
        trainer_options = [args.folds]
    if args.model == "baselines":
        predictions = args.backtest_dir / "backtest_predictions.csv"
        manifest = args.backtest_dir / "run_manifest.json"
        sources.update(backtest_predictions=predictions, backtest_manifest=manifest)
        trainer_options = [predictions, manifest, args.seasonal_lag]
    if args.model in ("diagnose", "lstm-experiment", "promotion"):
        baseline_file = args.baseline_dir / "baseline_predictions.csv"
        baseline_manifest = args.baseline_dir / "run_manifest.json"
        sources.update(baseline_predictions=baseline_file, baseline_manifest=baseline_manifest)
        trainer_options = [baseline_file, baseline_manifest]
    if args.model == "diagnose":
        sources["horizon_metrics"] = args.horizon_metrics
        trainer_options.append(args.horizon_metrics)
        if args.tuning_dir is not None:
            tuning_file = args.tuning_dir / "forest_tuning_predictions.csv"
            tuning_manifest = args.tuning_dir / "run_manifest.json"
            sources.update(tuning_predictions=tuning_file, tuning_manifest=tuning_manifest)
            trainer_options.extend((tuning_file, tuning_manifest))
    if args.model in ("intervals", "promotion"):
        predictions = args.experiment_dir / "lstm_experiment_predictions.csv"
        manifest = args.experiment_dir / "run_manifest.json"
        sources.update(experiment_predictions=predictions, experiment_manifest=manifest)
        trainer_options.extend((predictions, manifest))
    if args.model == "segment-stability":
        model_file = ROOT / "artifacts/customer_kmeans_v1.joblib"
        assignments_file = ROOT / "reports/customer_segments.csv"
        sources.update(published_model=model_file, published_assignments=assignments_file)
        trainer_options = [model_file, assignments_file]
    for source in sources.values():
        if not source.is_file():
            parser.error(f"input file does not exist: {source}")

    from .inputs import TrainingInputError

    inputs = describe_inputs(sources)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".training-", dir=output.parent) as workspace:
        staged = Path(workspace) / "result"
        staged.mkdir()
        try:
            settings = args.trainer(args.input, staged, *trainer_options)
        except TrainingInputError as error:
            parser.error(str(error))
        for role, current in describe_inputs(sources).items():
            if current != inputs[role]:
                parser.error(f"input file changed during training: {current['path']}")
        write_manifest(staged, args.model, inputs, settings)
        staged.rename(output)
    print(f"Saved {args.model} results to {output}")


if __name__ == "__main__":
    main()
