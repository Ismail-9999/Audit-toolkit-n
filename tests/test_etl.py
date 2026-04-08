import pytest
import pandas as pd
from src.etl import clean_grand_livre, CleaningLog

RAW_DATA = {
    "Date": ["2024-01-03", "2024-01-03", "invalid-date", "2024-01-06"],
    "Heure": ["09:30", "09:30", "10:00", "11:00"],
    "Libelle": ["Achat A", "Achat A", "Loyer", "Elect"],
    "Compte": ["6111", "6111", "6132", "6141"],
    "Fournisseur": ["Fournisseur A", "Fournisseur A", "Immo SA", "Energie SA"],
    "Montant": ["1250,50", "1250,50", "15000.00", "abc"],
    "Journal": ["ACH", "ACH", "OD", "BQ"],
    "Num_Piece": ["F001", "F001", "F002", "F003"],
    "Utilisateur": ["compta1", "compta1", "compta2", "compta1"],
}


def make_raw_df() -> pd.DataFrame:
    return pd.DataFrame(RAW_DATA)


def test_clean_returns_dataframe_and_log():
    df_clean, log = clean_grand_livre(make_raw_df())
    assert isinstance(df_clean, pd.DataFrame)
    assert isinstance(log, CleaningLog)


def test_dates_are_parsed():
    df_clean, _ = clean_grand_livre(make_raw_df())
    assert pd.api.types.is_datetime64_any_dtype(df_clean["Date"])


def test_invalid_dates_are_dropped():
    df_clean, log = clean_grand_livre(make_raw_df())
    assert log.invalid_dates_dropped == 1
    assert len(df_clean) < len(make_raw_df())


def test_amounts_with_comma_are_parsed():
    df_clean, _ = clean_grand_livre(make_raw_df())
    assert df_clean["Montant"].dtype == float


def test_non_numeric_amounts_are_dropped():
    df_clean, log = clean_grand_livre(make_raw_df())
    assert log.invalid_amounts_dropped == 1


def test_duplicate_pieces_are_flagged():
    df_clean, log = clean_grand_livre(make_raw_df())
    assert log.duplicates_flagged == 1
    assert "is_duplicate" in df_clean.columns


def test_cleaning_log_summary():
    _, log = clean_grand_livre(make_raw_df())
    summary = log.summary()
    assert "invalid_dates_dropped" in summary
    assert "invalid_amounts_dropped" in summary
