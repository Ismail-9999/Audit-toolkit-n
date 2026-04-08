import pytest
import numpy as np
import pandas as pd
from src.ml_detector import detect_anomalies, MLResult

# 95 normal entries + 5 obvious outliers
NORMAL_AMOUNTS = [float(100 + i * 10) for i in range(95)]
OUTLIER_AMOUNTS = [500000.0, 600000.0, 700000.0, 800000.0, 900000.0]
ALL_AMOUNTS = NORMAL_AMOUNTS + OUTLIER_AMOUNTS


def make_df(amounts: list | None = None) -> pd.DataFrame:
    if amounts is None:
        amounts = ALL_AMOUNTS
    n = len(amounts)
    return pd.DataFrame({
        "Montant": amounts,
        "Date": pd.date_range("2024-01-01", periods=n, freq="D"),
        "Compte": ["6111"] * n,
    })


def test_detect_returns_ml_result():
    result = detect_anomalies(make_df())
    assert isinstance(result, MLResult)


def test_scored_df_has_anomaly_score_column():
    result = detect_anomalies(make_df())
    assert "anomaly_score" in result.scored_df.columns


def test_scored_df_has_is_anomaly_column():
    result = detect_anomalies(make_df())
    assert "is_anomaly" in result.scored_df.columns


def test_flagged_df_is_subset_of_input():
    result = detect_anomalies(make_df())
    assert len(result.flagged_df) <= len(make_df())
    assert len(result.flagged_df) > 0


def test_outliers_are_detected():
    result = detect_anomalies(make_df(), contamination=0.05)
    flagged_amounts = set(result.flagged_df["Montant"].tolist())
    outlier_set = set(OUTLIER_AMOUNTS)
    overlap = flagged_amounts & outlier_set
    assert len(overlap) >= 3


def test_contamination_controls_flag_count():
    result_low = detect_anomalies(make_df(), contamination=0.01)
    result_high = detect_anomalies(make_df(), contamination=0.10)
    assert len(result_low.flagged_df) <= len(result_high.flagged_df)


def test_raises_on_insufficient_data():
    with pytest.raises(ValueError, match="at least"):
        detect_anomalies(make_df([100.0, 200.0]), contamination=0.1)
