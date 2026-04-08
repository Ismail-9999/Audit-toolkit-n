import pytest
import pandas as pd
from pathlib import Path
from src.data_loader import load_grand_livre, MissingColumnsError

FIXTURE = Path("tests/fixtures/sample_grand_livre.csv")
REQUIRED_COLUMNS = {"Date", "Libelle", "Compte", "Montant", "Journal"}


def test_load_csv_returns_dataframe():
    df = load_grand_livre(FIXTURE)
    assert isinstance(df, pd.DataFrame)
    assert len(df) > 0


def test_load_csv_has_required_columns():
    df = load_grand_livre(FIXTURE)
    assert REQUIRED_COLUMNS.issubset(set(df.columns))


def test_load_raises_on_missing_column(tmp_path):
    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_text("Date,Libelle,Montant\n2024-01-01,Test,100\n")
    with pytest.raises(MissingColumnsError) as exc_info:
        load_grand_livre(bad_csv)
    assert "Compte" in str(exc_info.value)


def test_load_raises_on_missing_file():
    with pytest.raises(FileNotFoundError):
        load_grand_livre(Path("nonexistent.csv"))


def test_load_excel(tmp_path):
    df_original = pd.read_csv(FIXTURE)
    xlsx = tmp_path / "test.xlsx"
    df_original.to_excel(xlsx, index=False)
    df = load_grand_livre(xlsx)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == len(df_original)
