import unittest
from unittest.mock import patch

import pandas as pd

from test_backtest import weekly_fixture
from training import lstm_experiment as experiment
from training.backtest import build_features
from training.inputs import TrainingInputError


class LstmExperimentTests(unittest.TestCase):
    def prefix(self):
        original = weekly_fixture()
        weekly = pd.concat([
            original,
            original.iloc[25:].assign(StockCode="00456"),
            original.iloc[32:].assign(StockCode="00789"),
        ], ignore_index=True)
        return build_features(weekly)

    def test_history_sequences_and_coverage_use_consecutive_prior_weeks(self):
        prefix = self.prefix()
        splits = experiment.history_splits(prefix)
        for period in (1, 2):
            self.assertLess(len(splits[8][period]), len(splits[4][period]))
        sequence = splits[8][0].iloc[0]
        self.assertEqual(sequence[experiment.history_columns(8)].tolist(), list(range(8)))

    def test_candidates_share_validation_and_only_the_winner_scores_test_rows(self):
        prefix = self.prefix()
        splits = experiment.history_splits(prefix)
        common_validation, common_test = splits[8][1:]
        baseline = splits[4][2][["StockCode", "week_start", "units_sold"]].assign(
            lstm=5.0, moving_average_4w=4.0,
        )
        predict_calls = []

        def fit(train, validation, *, history_columns, units):
            self.assertLess(train["week_start"].max(), validation["week_start"].min())
            self.assertEqual(validation.index.tolist(), common_validation.index.tolist())
            self.assertEqual(train.index.tolist(), splits[len(history_columns)][0].index.tolist())
            return (len(history_columns), units), object(), pd.DataFrame({"val_loss": [1]})

        def predict(candidate, _scaler, frame, columns):
            is_test = frame.index.equals(common_test.index)
            if not is_test:
                self.assertEqual(frame.index.tolist(), common_validation.index.tolist())
            self.assertEqual(candidate[0], len(columns))
            predict_calls.append((candidate, is_test))
            return frame["units_sold"].to_numpy() + (0 if candidate == (8, 12) else 2)

        with patch("training.lstm_experiment.lstm.fit_lstm", side_effect=fit):
            with patch("training.lstm_experiment.lstm.predict_lstm", side_effect=predict):
                results, search, window = experiment.evaluate_fold(prefix, baseline)
        self.assertEqual(predict_calls, [
            ((4, 12), False), ((8, 12), False), ((8, 24), False), ((8, 12), True),
        ])
        self.assertEqual(len(results), len(common_test))
        self.assertEqual(window["reference_test_rows"], len(baseline))
        self.assertEqual(search.loc[search["selected"], "history_weeks"].item(), 8)
        self.assertEqual(search.loc[search["selected"], "units"].item(), 12)

    def test_comparison_rejects_mismatched_test_keys_before_training(self):
        prefix = self.prefix()
        baseline = experiment.history_splits(prefix)[4][2].iloc[1:]
        with patch("training.lstm_experiment.lstm.fit_lstm") as fit:
            with self.assertRaisesRegex(TrainingInputError, "identical test keys and actuals"):
                experiment.evaluate_fold(prefix, baseline)
        fit.assert_not_called()
