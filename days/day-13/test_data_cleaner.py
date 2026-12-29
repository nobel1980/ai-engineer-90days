from pathlib import Path

import pandas as pd
from data_cleaner import clean_candidates_df, summarize_pipeline

BASE_DIR = Path(__file__).parent


def test_clean_and_summarize_messy_csv() -> None:
    raw_df = pd.read_csv(BASE_DIR / "messy_candidates.csv")
    benchmarks_df = pd.read_csv(BASE_DIR / "demand_rates.csv")

    cleaned = clean_candidates_df(raw_df, benchmarks_df)

    # 9 raw rows -> minus 1 duplicate (C001) -> minus 1 invalid phone (C006) = 7 valid rows
    assert len(cleaned) == 7
    assert cleaned["candidate_id"].is_unique

    # Check normalization & imputation
    c001 = cleaned.loc[cleaned["candidate_id"] == "C001"].iloc[0]
    assert c001["full_name"] == "Rahim Uddin"
    assert c001["phone"] == "8801711223344"
    assert c001["is_deployment_ready"] == True  # noqa: E712

    # C005 is age 19 -> not deployment ready (< 21)
    c005 = cleaned.loc[cleaned["candidate_id"] == "C005"].iloc[0]
    assert c005["is_deployment_ready"] == False  # noqa: E712

    # C004 had missing salary -> imputed from Qatar median (85000)
    c004 = cleaned.loc[cleaned["candidate_id"] == "C004"].iloc[0]
    assert c004["expected_salary_bdt"] == 85000
    assert c004["salary_diff_bdt"] == 5000

    summary = summarize_pipeline(cleaned)
    assert summary["total_valid_candidates"] == 7
    assert summary["deployment_ready_count"] == 5
    assert summary["salary_p90_bdt"] > summary["salary_mean_bdt"]
