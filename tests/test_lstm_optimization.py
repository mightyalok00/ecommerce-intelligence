"""Bounded real-data training check; not a production promotion benchmark."""

import json
import unittest
from pathlib import Path

import numpy as np

from training import lstm
from training.backtest import build_features
from training.inputs import read_weekly
from training.lstm_candidate import fit_candidate
from training.lstm_experiment import history_columns, history_splits
from training.random_forest import TARGET, errors


class LstmOptimizationTests(unittest.TestCase):
    def test_robust_candidates_train_on_real_retail_subset(self):
        source = Path(__file__).resolve().parents[1] / (
            "data/processed/weekly_product_demand.csv"
        )
        weekly = read_weekly(source, features=())
        weeks = sorted(weekly["week_start"].unique())
        early = weekly.loc[weekly["week_start"] < weeks[-16]]
        # Sample across historical sales volumes, not future outcomes.
        volume = early.groupby("StockCode")[TARGET].mean().sort_values()
        positions = np.linspace(0, len(volume) - 1, 64, dtype=int)
        products = volume.iloc[positions].index
        sample = weekly.loc[weekly["StockCode"].isin(products)]
        splits = history_splits(build_features(sample))
        common_validation, common_test = splits[8][1:]
        results = []
        candidates = (
            (4, 24, "mse", "adam", 0.0),
            (4, 24, "huber", "adamw", 0.1),
            (8, 24, "huber", "adamw", 0.1),
        )
        fitted = []
        for history_weeks, units, loss, optimizer, dropout in candidates:
            columns = history_columns(history_weeks)
            train = splits[history_weeks][0]
            self.assertLess(train["week_start"].max(),
                            common_validation["week_start"].min())
            model, scaler, _ = fit_candidate(
                train, common_validation, history_columns=columns,
                units=units, loss=loss, optimizer=optimizer,
                dropout=dropout, epochs=6,
            )
            self.assertAlmostEqual(
                scaler.mean_[0], train[columns].to_numpy().mean(), places=5,
            )
            validation_prediction = lstm.predict_lstm(
                model, scaler, common_validation, columns,
            )
            scores = errors(common_validation[TARGET], validation_prediction)
            self.assertTrue(np.isfinite(list(scores.values())).all())
            results.append({
                "history_weeks": history_weeks, "loss": loss,
                "optimizer": optimizer, "dropout": dropout,
                "validation_mae": float(scores["mae"]),
                "validation_rmse": float(scores["rmse"]),
            })
            fitted.append((model, scaler, columns))

        winner = min(range(len(results)), key=lambda i: (
            results[i]["validation_mae"], results[i]["validation_rmse"],
        ))
        test_scores = {}
        for index in sorted({0, winner}):
            model, scaler, columns = fitted[index]
            prediction = lstm.predict_lstm(model, scaler, common_test, columns)
            self.assertTrue(np.isfinite(prediction).all())
            self.assertTrue((prediction >= 0).all())
            test_scores[str(index)] = {
                key: float(value)
                for key, value in errors(common_test[TARGET], prediction).items()
            }
        print("LSTM_REAL_DATA_CHECK " + json.dumps({
            "scope": "bounded_sample_not_promotion",
            "products": len(products),
            "test_rows": len(common_test),
            "epochs_limit": 6,
            "validation_candidates": results,
            "selected": winner,
            "test_scores": test_scores,
        }, allow_nan=False), flush=True)
