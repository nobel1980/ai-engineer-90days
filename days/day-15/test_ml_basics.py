import numpy as np
import pandas as pd

from main import create_three_way_split, evaluate_leaf_sizes


def test_three_way_split_preserves_proportions():
    X = pd.DataFrame({"f1": np.arange(100), "f2": np.arange(100) * 2})
    y = pd.Series(np.arange(100) * 10)

    X_train, X_val, X_test, y_train, y_val, y_test = create_three_way_split(X, y)

    assert len(X_train) == 70
    assert len(X_val) == 15
    assert len(X_test) == 15
    assert len(set(X_train.index) & set(X_val.index)) == 0
    assert len(set(X_val.index) & set(X_test.index)) == 0


def test_overfitting_increases_generalization_gap():
    rng = np.random.default_rng(42)
    X = pd.DataFrame({"x1": rng.normal(size=200), "x2": rng.normal(size=200)})
    y = pd.Series(5 * X["x1"] + rng.normal(scale=2.0, size=200))

    X_train, X_val, _, y_train, y_val, _ = create_three_way_split(X, y)
    results = evaluate_leaf_sizes(X_train, y_train, X_val, y_val, [2, 100])

    small_tree = results.iloc[0]
    overfit_tree = results.iloc[1]

    # Larger tree drives training MAE lower than small tree
    assert overfit_tree["train_mae_usd"] < small_tree["train_mae_usd"]
    # Overfit tree has a larger gap between validation and training error
    assert overfit_tree["generalization_gap"] > small_tree["generalization_gap"]
