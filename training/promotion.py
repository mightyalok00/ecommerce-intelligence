"""Apply the offline forecast promotion criteria to a verified experiment."""

import json

import numpy as np

from .backtest import summarize
from .baselines import MOVING_AVERAGE, verify_forecast_run
from .inputs import WEEKLY_KEYS, TrainingInputError, read_forecast_table
from .lstm_experiment import EXPERIMENTAL, MODELS

MIN_MAE_IMPROVEMENT = 0.05
REQUIRED_COVERAGE = 1.0
PENDING_GATES = {
    "multi_horizon_accuracy": "Paired accuracy at each served horizon, including the fallback.",
    "runtime": "Same-host warm p95 latency for single and batch requests.",
    "artifact_and_api_compatibility": "Versioned candidate bundle passes container and API contract checks.",
}


def paired_scores(reference, predictions):
    keys = [*WEEKLY_KEYS, "fold"]
    values = ["units_sold", "lstm", MOVING_AVERAGE]
    paired = predictions.merge(
        reference[[*keys, *values]], on=keys, how="left", indicator=True,
        validate="one_to_one", suffixes=("", "_reference"),
    )
    if not (paired["_merge"].eq("both").all()
            and all(np.isclose(paired[name], paired[f"{name}_reference"], rtol=1e-12, atol=1e-12).all()
                    for name in values)):
        raise TrainingInputError("experiment predictions must match the reference keys, actuals, and shared forecasts")
    return summarize(predictions, MODELS).set_index("model")


def evaluate_promotion(reference, predictions):
    metrics = paired_scores(reference, predictions)
    candidate = metrics.loc[EXPERIMENTAL]
    incumbent = metrics.loc["lstm"]
    baseline = metrics.loc[MOVING_AVERAGE]
    coverage = len(predictions) / len(reference)
    maximum_mae = incumbent.mae * (1 - MIN_MAE_IMPROVEMENT)
    checks = [
        ("incumbent_mae", candidate.mae, maximum_mae, "<=", candidate.mae <= maximum_mae,
         "At least 5% lower one-week MAE than the incumbent."),
        ("baseline_mae", candidate.mae, baseline.mae, "<", candidate.mae < baseline.mae,
         "Lower one-week MAE than the four-week moving average."),
        ("rmse", candidate.rmse, min(incumbent.rmse, baseline.rmse), "<=",
         candidate.rmse <= min(incumbent.rmse, baseline.rmse),
         "One-week RMSE no higher than either comparator."),
        ("coverage", coverage, REQUIRED_COVERAGE, ">=", coverage >= REQUIRED_COVERAGE,
         "Cover all incumbent test rows or verify and test the combined fallback path."),
    ]
    gates = [
        {"gate": gate, "observed": float(value), "threshold": float(threshold),
         "comparison": comparison, "status": "pass" if passed else "fail", "requirement": requirement}
        for gate, value, threshold, comparison, passed, requirement in checks
    ]
    gates.extend(
        {"gate": gate, "observed": None, "threshold": None, "comparison": "",
         "status": "pending", "requirement": requirement}
        for gate, requirement in PENDING_GATES.items()
    )
    return {
        "decision": "hold" if any(gate["status"] == "fail" for gate in gates) else "awaiting_operational_evidence",
        "paired_test_rows": len(predictions),
        "incumbent_test_rows": len(reference),
        "uncovered_test_rows": len(reference) - len(predictions),
        "checks": gates,
    }



def evaluate_with_fallback(reference, predictions):
    """Evaluate the candidate plus incumbent fallback on every reference row."""
    keys = [*WEEKLY_KEYS, "fold"]
    if reference.empty or predictions.empty:
        raise TrainingInputError("reference and candidate predictions must not be empty")

    for frame, columns in (
        (reference, ["units_sold", "lstm", MOVING_AVERAGE]),
        (predictions, ["units_sold", "lstm", MOVING_AVERAGE, EXPERIMENTAL]),
    ):
        if frame.duplicated(keys).any():
            raise TrainingInputError("duplicate forecast keys are not allowed")
        values = frame[columns].to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values < 0).any():
            raise TrainingInputError("forecast values must be finite and nonnegative")

    # Validate shared forecasts and actuals before routing; never fill invalid predictions.
    paired_scores(reference, predictions)
    routed = reference.merge(
        predictions[[*keys, EXPERIMENTAL]],
        on=keys, how="left", validate="one_to_one", indicator=True,
    )
    use_fallback = routed["_merge"].eq("left_only")
    routed["used_fallback"] = use_fallback
    routed.loc[use_fallback, EXPERIMENTAL] = routed.loc[use_fallback, "lstm"]
    routed = routed.drop(columns="_merge")

    record = evaluate_promotion(reference, routed)
    record.update({
        "fallback_model": "lstm",
        "fallback_rows": int(use_fallback.sum()),
        "candidate_rows": len(predictions),
        "standalone_coverage": len(predictions) / len(reference),
        "evaluation_scope": "full_reference_with_incumbent_fallback",
    })
    return record, routed


def run_promotion(source, output, experiment_file, experiment_manifest, baseline_file, baseline_manifest):
    verify_forecast_run(source, experiment_file, experiment_manifest, "lstm-experiment")
    verify_forecast_run(source, baseline_file, baseline_manifest, "baselines")
    reference = read_forecast_table(baseline_file, ("units_sold", "fold", "lstm", MOVING_AVERAGE))
    candidate = read_forecast_table(experiment_file, ("units_sold", "fold", *MODELS))
    try:
        record = evaluate_promotion(reference, candidate)
    except TrainingInputError as error:
        raise TrainingInputError(f"{experiment_file}: {error}") from error
    (output / "forecast_promotion_decision.json").write_text(
        json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
    routed_record, routed = evaluate_with_fallback(reference, candidate)
    (output / "forecast_promotion_with_fallback.json").write_text(
        json.dumps(routed_record, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    routed.to_csv(output / "forecast_routed_predictions.csv", index=False)
    summarize(routed, MODELS).to_csv(
        output / "forecast_routed_summary.csv", index=False,
    )
    return {
        "horizon_weeks": 1,
        "decision": record["decision"],
        "routed_decision": routed_record["decision"],
        "fallback_rows": routed_record["fallback_rows"],
        "paired_test_rows": record["paired_test_rows"],
        "minimum_mae_improvement": MIN_MAE_IMPROVEMENT,
        "required_coverage": REQUIRED_COVERAGE,
    }
