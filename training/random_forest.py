import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

FEATURES = ["lag_1", "lag_4", "previous_4_mean", "month", "iso_week"]
TARGET = "units_sold"
HOLDOUT_WEEKS = 8
FOREST_TREES = 50
FOREST_SEED = 42


def split_weeks(weekly, required_features=FEATURES):
    """Reserve eight weeks each for validation and testing."""
    last_weeks = sorted(weekly["week_start"].unique())
    validation_start = last_weeks[-2 * HOLDOUT_WEEKS]
    test_start = last_weeks[-HOLDOUT_WEEKS]
    eligible = weekly.dropna(subset=required_features).copy()
    train = eligible.loc[eligible["week_start"] < validation_start]
    validation = eligible.loc[eligible["week_start"].ge(validation_start) & eligible["week_start"].lt(test_start)]
    test = eligible.loc[eligible["week_start"] >= test_start]
    assert train["week_start"].max() < validation["week_start"].min()
    assert validation["week_start"].max() < test["week_start"].min()

    return train, validation, test


def errors(actual, predicted):
    return {
        "mae": mean_absolute_error(actual, predicted),
        "rmse": root_mean_squared_error(actual, predicted),
    }


def make_forest(max_depth, *, min_samples_leaf=8, max_features=1.0):
    return RandomForestRegressor(
        n_estimators=FOREST_TREES, max_depth=max_depth, min_samples_leaf=min_samples_leaf,
        max_features=max_features, n_jobs=4, random_state=FOREST_SEED,
    )


def select_depth(train, validation):
    """Choose forest depth by validation MAE."""
    results = [{"model": "last_week", **errors(validation[TARGET], validation["lag_1"])}]
    for depth in (8, 14):
        forest = make_forest(depth)
        forest.fit(train[FEATURES], train[TARGET])
        predicted = forest.predict(validation[FEATURES])
        results.append({"model": f"forest_depth_{depth}", "depth": depth,
                        **errors(validation[TARGET], predicted)})

    validation_scores = pd.DataFrame(results)
    best_forest = validation_scores.dropna(subset=["depth"]).sort_values("mae").iloc[0]
    depth = int(best_forest["depth"])
    return depth, validation_scores


def fit_and_score(train, validation, test, depth, *, min_samples_leaf=8, max_features=1.0):
    """Refit on train and validation and score the test weeks."""
    training_rows = pd.concat([train, validation])
    forest = make_forest(depth, min_samples_leaf=min_samples_leaf, max_features=max_features)
    forest.fit(training_rows[FEATURES], training_rows[TARGET])

    predictions = test[["StockCode", "week_start", TARGET]].copy()
    predictions["last_week"] = test["lag_1"]
    predictions["random_forest"] = forest.predict(test[FEATURES])
    scores = pd.DataFrame({
        name: errors(predictions[TARGET], predictions[name])
        for name in ("last_week", "random_forest")
    }).T
    return forest, predictions, scores
