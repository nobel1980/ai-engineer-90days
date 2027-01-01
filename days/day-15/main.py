import numpy as np
import pandas as pd
from sklearn.datasets import fetch_california_housing
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeRegressor


def load_data() -> tuple[pd.DataFrame, pd.Series]:
    """Lesson 2: Explore data and separate features (X) from prediction target (y)."""
    housing = fetch_california_housing(as_frame=True)
    df = housing.frame

    features = ["MedInc", "HouseAge", "AveRooms", "AveBedrms", "Population", "AveOccup"]
    X = df[features]
    y = df["MedHouseVal"] * 100_000  # Convert to USD for intuitive MAE interpretation
    return X, y


def create_three_way_split(
    X: pd.DataFrame, y: pd.Series, random_state: int = 42
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.Series]:
    """Split data into 70% Train, 15% Validation, and 15% Held-Out Test."""
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, random_state=random_state
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, random_state=random_state
    )
    return X_train, X_val, X_test, y_train, y_val, y_test


def evaluate_leaf_sizes(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series,
    candidate_leaf_nodes: list[int],
) -> pd.DataFrame:
    """Lesson 3 & 4: Measure Train vs Validation MAE across tree complexities."""
    rows = []
    for max_leaves in candidate_leaf_nodes:
        model = DecisionTreeRegressor(max_leaf_nodes=max_leaves, random_state=42)
        model.fit(X_train, y_train)

        train_mae = mean_absolute_error(y_train, model.predict(X_train))
        val_mae = mean_absolute_error(y_val, model.predict(X_val))

        rows.append(
            {
                "max_leaf_nodes": max_leaves,
                "train_mae_usd": round(float(train_mae), 2),
                "val_mae_usd": round(float(val_mae), 2),
                "generalization_gap": round(float(val_mae - train_mae), 2),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    X, y = load_data()
    print(f"Dataset shape: {X.shape[0]:,} rows x {X.shape[1]} features")
    print("\n--- Feature Summary (Lesson 2: .describe()) ---")
    print(X.describe().round(2).to_string())

    X_train, X_val, X_test, y_train, y_val, y_test = create_three_way_split(X, y)
    print(
        f"\nSplit sizes -> Train: {len(X_train):,} | "
        f"Validation: {len(X_val):,} | Test: {len(X_test):,}"
    )

    # Lesson 3: Unconstrained Decision Tree (Classic Overfitting Example)
    unconstrained = DecisionTreeRegressor(random_state=42)
    unconstrained.fit(X_train, y_train)
    in_sample_mae = mean_absolute_error(y_train, unconstrained.predict(X_train))
    out_sample_mae = mean_absolute_error(y_val, unconstrained.predict(X_val))
    print("\n--- Unconstrained Tree (Overfit Baseline) ---")
    print(f"Train MAE (in-sample):      ${in_sample_mae:,.2f}")
    print(f"Validation MAE (unseen):    ${out_sample_mae:,.2f}")

    # Lesson 4: Underfitting vs. Overfitting Sweep
    candidates = [5, 25, 50, 100, 250, 500, 1000, 2500]
    results = evaluate_leaf_sizes(X_train, y_train, X_val, y_val, candidates)
    print("\n--- Lesson 4: Underfitting vs. Overfitting Trade-off ---")
    print(results.to_string(index=False))

    # Pick optimal hyperparameter using ONLY validation MAE
    best_row = results.loc[results["val_mae_usd"].idxmin()]
    best_leaves = int(best_row["max_leaf_nodes"])

    # Final one-time evaluation on the held-out Test Set (fit on Train + Val)
    X_train_full = pd.concat([X_train, X_val])
    y_train_full = pd.concat([y_train, y_val])
    final_model = DecisionTreeRegressor(max_leaf_nodes=best_leaves, random_state=42)
    final_model.fit(X_train_full, y_train_full)

    test_mae = mean_absolute_error(y_test, final_model.predict(X_test))
    print(f"\nOptimal max_leaf_nodes (chosen on Val): {best_leaves}")
    print(f"Final Held-Out Test MAE:                ${test_mae:,.2f}")


if __name__ == "__main__":
    main()
