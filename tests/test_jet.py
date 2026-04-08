import pytest
import pandas as pd
from src.jet import run_jet_filters, JETResult

BASE_ROWS = [
    # Normal weekday entry
    {"Date": pd.Timestamp("2024-03-04"), "Heure": "10:00", "Montant": 1250.50,
     "Compte": "6111", "Journal": "ACH", "Libelle": "Normal", "Utilisateur": "compta1"},
    # Weekend entry (Saturday 2024-03-02)
    {"Date": pd.Timestamp("2024-03-02"), "Heure": "11:00", "Montant": 3000.00,
     "Compte": "6132", "Journal": "OD", "Libelle": "Weekend", "Utilisateur": "compta1"},
    # Round amount
    {"Date": pd.Timestamp("2024-03-05"), "Heure": "14:00", "Montant": 10000.00,
     "Compte": "6120", "Journal": "ACH", "Libelle": "Round", "Utilisateur": "compta2"},
    # After-hours entry (23:00)
    {"Date": pd.Timestamp("2024-03-06"), "Heure": "23:00", "Montant": 500.00,
     "Compte": "6111", "Journal": "OD", "Libelle": "Late", "Utilisateur": "inconnu"},
    # High materiality entry
    {"Date": pd.Timestamp("2024-03-07"), "Heure": "09:00", "Montant": 80000.00,
     "Compte": "6141", "Journal": "ACH", "Libelle": "High", "Utilisateur": "responsable"},
]


def make_df() -> pd.DataFrame:
    return pd.DataFrame(BASE_ROWS)


def test_jet_result_has_required_attributes():
    result = run_jet_filters(make_df(), materiality=50000.0)
    assert isinstance(result, JETResult)
    assert hasattr(result, "weekend_entries")
    assert hasattr(result, "round_amount_entries")
    assert hasattr(result, "after_hours_entries")
    assert hasattr(result, "above_materiality_entries")


def test_weekend_filter_catches_saturday():
    result = run_jet_filters(make_df(), materiality=50000.0)
    assert len(result.weekend_entries) == 1
    assert result.weekend_entries.iloc[0]["Libelle"] == "Weekend"


def test_round_amounts_filter():
    result = run_jet_filters(make_df(), materiality=50000.0)
    assert len(result.round_amount_entries) >= 1
    assert any(result.round_amount_entries["Montant"] == 10000.0)


def test_after_hours_filter():
    result = run_jet_filters(make_df(), materiality=50000.0)
    assert len(result.after_hours_entries) == 1
    assert result.after_hours_entries.iloc[0]["Heure"] == "23:00"


def test_above_materiality_filter():
    result = run_jet_filters(make_df(), materiality=50000.0)
    assert len(result.above_materiality_entries) == 1
    assert result.above_materiality_entries.iloc[0]["Montant"] == 80000.0


def test_total_flagged_count():
    result = run_jet_filters(make_df(), materiality=50000.0)
    assert result.total_flagged > 0


def test_no_entries_when_clean_data():
    clean_df = pd.DataFrame([BASE_ROWS[0]])  # Only the normal entry
    result = run_jet_filters(clean_df, materiality=50000.0)
    assert len(result.weekend_entries) == 0
    assert len(result.after_hours_entries) == 0
