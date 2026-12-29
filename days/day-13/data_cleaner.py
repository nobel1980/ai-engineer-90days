from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).parent


def normalize_phone_series(series: pd.Series) -> pd.Series:
    """Vectorized cleanup of Bangladesh phone numbers to 8801XXXXXXXXX format."""
    digits = series.fillna("").astype(str).str.replace(r"\D", "", regex=True)
    normalized = np.where(
        digits.str.startswith("01") & (digits.str.len() == 11),
        "88" + digits,
        np.where(digits.str.startswith("8801") & (digits.str.len() == 13), digits, pd.NA),
    )
    return pd.Series(normalized, index=series.index, dtype="string")


def clean_candidates_df(raw_df: pd.DataFrame, benchmarks_df: pd.DataFrame) -> pd.DataFrame:
    """Clean, deduplicate, impute missing values, and enrich candidate records."""
    df = raw_df.copy()

    # 1. Deduplicate by candidate_id
    df = df.drop_duplicates(subset=["candidate_id"], keep="first").reset_index(drop=True)

    # 2. Standardize text columns
    df["full_name"] = (
        df["full_name"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True).str.title()
    )
    df["trade"] = df["trade"].astype(str).str.strip().str.lower().str.replace(" ", "_")
    df["country"] = df["country"].astype(str).str.strip().str.lower().str.replace(" ", "_")
    df["medical_status"] = df["medical_status"].astype(str).str.strip().str.lower()

    # 3. Clean phone numbers & drop rows without valid BD mobile numbers
    df["phone"] = normalize_phone_series(df["phone"])
    df = df.dropna(subset=["phone"]).reset_index(drop=True)

    # 4. Convert numeric fields & impute missing values using median by trade/country
    df["age"] = pd.to_numeric(df["age"], errors="coerce")
    df["age"] = df["age"].fillna(df["age"].median()).astype(int)

    df["expected_salary_bdt"] = pd.to_numeric(df["expected_salary_bdt"], errors="coerce")
    df["expected_salary_bdt"] = df["expected_salary_bdt"].fillna(
        df.groupby("country")["expected_salary_bdt"].transform("median")
    )
    df["expected_salary_bdt"] = (
        df["expected_salary_bdt"].fillna(df["expected_salary_bdt"].median()).astype(int)
    )

    # 5. Merge with country benchmark rates (SQL-style left join)
    merged = df.merge(benchmarks_df, on="country", how="left")

    # 6. Vectorized NumPy eligibility & salary gap features
    merged["salary_diff_bdt"] = merged["expected_salary_bdt"] - merged["benchmark_salary_bdt"]
    merged["is_deployment_ready"] = np.where(
        (merged["medical_status"] == "cleared") & (merged["age"] >= 21),
        True,
        False,
    )

    return merged


def summarize_pipeline(cleaned_df: pd.DataFrame) -> dict[str, Any]:
    """Generate executive summary statistics using pandas groupby and NumPy."""
    salaries = cleaned_df["expected_salary_bdt"].to_numpy(dtype=float)

    country_summary = (
        cleaned_df.groupby("country", as_index=False)
        .agg(
            candidates=("candidate_id", "count"),
            ready_count=("is_deployment_ready", "sum"),
            avg_salary_bdt=("expected_salary_bdt", "mean"),
        )
        .sort_values(by="candidates", ascending=False)
    )
    country_summary["avg_salary_bdt"] = country_summary["avg_salary_bdt"].round(2)

    return {
        "total_valid_candidates": int(len(cleaned_df)),
        "deployment_ready_count": int(cleaned_df["is_deployment_ready"].sum()),
        "salary_mean_bdt": round(float(np.mean(salaries)), 2),
        "salary_p90_bdt": round(float(np.percentile(salaries, 90)), 2),
        "by_country": country_summary.to_dict(orient="records"),
    }


def main() -> None:
    raw_df = pd.read_csv(BASE_DIR / "messy_candidates.csv")
    benchmarks_df = pd.read_csv(BASE_DIR / "demand_rates.csv")

    cleaned_df = clean_candidates_df(raw_df, benchmarks_df)
    output_csv = BASE_DIR / "cleaned_candidates.csv"
    cleaned_df.to_csv(output_csv, index=False)

    summary = summarize_pipeline(cleaned_df)
    print(
        f"Cleaned {len(raw_df)} raw rows -> {len(cleaned_df)} valid rows saved to {output_csv.name}"
    )
    print("\n--- Cleaned DataFrame ---")
    print(
        cleaned_df[
            [
                "candidate_id",
                "full_name",
                "trade",
                "country",
                "age",
                "expected_salary_bdt",
                "is_deployment_ready",
            ]
        ]
    )
    print("\n--- Pipeline Summary ---")
    print(summary)


if __name__ == "__main__":
    main()
