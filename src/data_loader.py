"""Load and validate the Grand Livre export file.

Supports .csv and .xlsx formats. Validates required columns are present.
ISA 500 - Elements probants: ensures data integrity at ingestion point.
"""
from pathlib import Path
from typing import Union

import pandas as pd


REQUIRED_COLUMNS = {"Date", "Libelle", "Compte", "Montant", "Journal"}


class MissingColumnsError(ValueError):
    """Raised when the input file is missing required audit columns."""


def load_grand_livre(file_path: Union[str, Path]) -> pd.DataFrame:
    """Load a Grand Livre export file into a DataFrame.

    Supports CSV (UTF-8) and Excel (.xlsx) formats.

    Args:
        file_path: Path to the CSV or Excel export file.

    Returns:
        Raw DataFrame with all columns from the file, unmodified.

    Raises:
        FileNotFoundError: If file_path does not exist.
        MissingColumnsError: If required columns are missing.

    Example:
        >>> df = load_grand_livre("data/grand_livre.csv")
        >>> df.shape
        (50000, 9)
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if path.suffix.lower() in {".xlsx", ".xls"}:
        df = pd.read_excel(path, dtype=str)
    else:
        df = pd.read_csv(path, dtype=str, encoding="utf-8")

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise MissingColumnsError(
            f"Missing required columns: {', '.join(sorted(missing))}. "
            f"File has: {', '.join(df.columns)}"
        )

    return df
