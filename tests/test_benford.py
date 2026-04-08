import pytest
import numpy as np
import pandas as pd
from src.benford import benford_analysis, BenfordResult, BENFORD_EXPECTED

# Log-uniform distribution naturally follows Benford's Law
_rng = np.random.default_rng(42)
BENFORD_COMPLIANT_AMOUNTS = (10 ** _rng.uniform(2, 5, 2000)).tolist()

# Artificially inflated "7" digit — suspicious
SUSPICIOUS_AMOUNTS = [7100, 7200, 7300, 7400, 7500, 7600, 7700, 7800, 7900] * 100


def make_df(amounts: list) -> pd.DataFrame:
    return pd.DataFrame({"Montant": [float(a) for a in amounts]})


def test_benford_result_has_expected_shape():
    result = benford_analysis(make_df(BENFORD_COMPLIANT_AMOUNTS))
    assert isinstance(result, BenfordResult)
    assert len(result.observed_freq) == 9
    assert len(result.expected_freq) == 9


def test_benford_expected_sums_to_one():
    assert abs(sum(BENFORD_EXPECTED.values()) - 1.0) < 1e-6


def test_benford_compliant_data_has_high_p_value():
    result = benford_analysis(make_df(BENFORD_COMPLIANT_AMOUNTS))
    assert result.p_value > 0.05


def test_suspicious_data_has_low_p_value():
    result = benford_analysis(make_df(SUSPICIOUS_AMOUNTS))
    assert result.p_value < 0.05


def test_flagged_digits_returned():
    result = benford_analysis(make_df(SUSPICIOUS_AMOUNTS), deviation_threshold=0.05)
    assert 7 in result.flagged_digits


def test_empty_dataframe_raises():
    with pytest.raises(ValueError, match="empty"):
        benford_analysis(pd.DataFrame({"Montant": []}))


def test_zero_and_negative_amounts_excluded():
    df = make_df([0, -100, 150, 250, 300])
    result = benford_analysis(df)
    assert result.n_analyzed == 3  # only 150, 250, 300
