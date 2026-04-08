import pytest
import pandas as pd
from pathlib import Path
from src.report_generator import generate_report, ReportConfig
from src.etl import CleaningLog
from src.benford import BenfordResult, BENFORD_EXPECTED
from src.jet import JETResult
from src.ml_detector import MLResult


def make_sample_df() -> pd.DataFrame:
    return pd.DataFrame({
        "Date": pd.date_range("2024-01-01", periods=5),
        "Libelle": ["A", "B", "C", "D", "E"],
        "Montant": [100.0, 200.0, 300.0, 10000.0, 500000.0],
        "Compte": ["6111"] * 5,
        "Journal": ["ACH"] * 5,
        "is_duplicate": [False] * 5,
        "anomaly_score": [0.1, 0.2, 0.3, 0.4, 0.9],
        "is_anomaly": [False, False, False, False, True],
    })


def make_cleaning_log() -> CleaningLog:
    log = CleaningLog()
    log.total_input_rows = 100
    log.invalid_dates_dropped = 2
    log.invalid_amounts_dropped = 1
    log.duplicates_flagged = 3
    log.total_output_rows = 97
    return log


def make_benford_result() -> BenfordResult:
    return BenfordResult(
        observed_freq={d: BENFORD_EXPECTED[d] for d in range(1, 10)},
        expected_freq=BENFORD_EXPECTED.copy(),
        chi2_stat=2.5,
        p_value=0.96,
        flagged_digits=[],
        n_analyzed=97,
    )


def make_jet_result(df: pd.DataFrame) -> JETResult:
    result = JETResult()
    result.round_amount_entries = df[df["Montant"] == 10000.0].copy()
    return result


def make_ml_result(df: pd.DataFrame) -> MLResult:
    return MLResult(
        scored_df=df,
        flagged_df=df[df["is_anomaly"]].copy(),
        n_flagged=1,
        contamination=0.02,
    )


def test_generate_report_creates_excel(tmp_path):
    df = make_sample_df()
    output_path = tmp_path / "report.xlsx"
    config = ReportConfig(output_path=output_path)
    generate_report(
        config=config,
        cleaning_log=make_cleaning_log(),
        benford_result=make_benford_result(),
        jet_result=make_jet_result(df),
        ml_result=make_ml_result(df),
    )
    assert output_path.exists()


def test_report_has_expected_sheets(tmp_path):
    df = make_sample_df()
    output_path = tmp_path / "report.xlsx"
    config = ReportConfig(output_path=output_path)
    generate_report(
        config=config,
        cleaning_log=make_cleaning_log(),
        benford_result=make_benford_result(),
        jet_result=make_jet_result(df),
        ml_result=make_ml_result(df),
    )
    xf = pd.ExcelFile(output_path)
    assert "Resume" in xf.sheet_names
    assert "Benford" in xf.sheet_names
    assert "JET" in xf.sheet_names
    assert "ML_Anomalies" in xf.sheet_names
