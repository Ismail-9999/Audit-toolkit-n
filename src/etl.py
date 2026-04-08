"""ETL pipeline for Grand Livre data cleaning.

Cleans raw data exported from the accounting system before analysis.
ISA 500 - Elements probants: ensures data quality and reliability.
All cleaning operations are logged for audit trail (never modifies source).
"""
from dataclasses import dataclass, field

import pandas as pd


@dataclass
class CleaningLog:
    """Records all transformations applied during cleaning.

    Provides a complete audit trail of data modifications,
    required by ISA 500 traceability obligations.
    """
    total_input_rows: int = 0
    invalid_dates_dropped: int = 0
    invalid_amounts_dropped: int = 0
    duplicates_flagged: int = 0
    total_output_rows: int = 0
    notes: list[str] = field(default_factory=list)

    def summary(self) -> dict:
        """Return a dictionary summary of all cleaning operations."""
        return {
            "total_input_rows": self.total_input_rows,
            "invalid_dates_dropped": self.invalid_dates_dropped,
            "invalid_amounts_dropped": self.invalid_amounts_dropped,
            "duplicates_flagged": self.duplicates_flagged,
            "total_output_rows": self.total_output_rows,
        }


def clean_grand_livre(df_raw: pd.DataFrame) -> tuple[pd.DataFrame, CleaningLog]:
    """Clean a raw Grand Livre DataFrame.

    Operations performed (in order):
    1. Parse dates -- drop rows with invalid dates.
    2. Parse amounts -- normalise comma separators, drop non-numeric rows.
    3. Flag duplicate Num_Piece entries.

    Args:
        df_raw: Raw DataFrame from load_grand_livre().

    Returns:
        Tuple of (cleaned DataFrame, CleaningLog with operation counts).

    Example:
        >>> df_clean, log = clean_grand_livre(df_raw)
        >>> print(log.summary())
        {'total_input_rows': 960, 'invalid_dates_dropped': 0, ...}
    """
    log = CleaningLog(total_input_rows=len(df_raw))
    df = df_raw.copy()

    # Step 1: Parse dates
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    invalid_date_mask = df["Date"].isna()
    log.invalid_dates_dropped = int(invalid_date_mask.sum())
    if log.invalid_dates_dropped:
        log.notes.append(f"Dropped {log.invalid_dates_dropped} rows with invalid dates.")
    df = df[~invalid_date_mask].copy()

    # Step 2: Parse amounts -- replace comma decimal separator, cast to float
    df["Montant"] = (
        df["Montant"].astype(str)
        .str.replace(",", ".", regex=False)
        .str.strip()
    )
    df["Montant"] = pd.to_numeric(df["Montant"], errors="coerce")
    invalid_amount_mask = df["Montant"].isna()
    log.invalid_amounts_dropped = int(invalid_amount_mask.sum())
    if log.invalid_amounts_dropped:
        log.notes.append(
            f"Dropped {log.invalid_amounts_dropped} rows with non-numeric amounts."
        )
    df = df[~invalid_amount_mask].copy()

    # Step 3: Flag duplicate Num_Piece (same piece number = potential double payment)
    if "Num_Piece" in df.columns:
        dup_mask = df.duplicated(subset=["Num_Piece"], keep="first")
        df["is_duplicate"] = dup_mask
        log.duplicates_flagged = int(dup_mask.sum())
        if log.duplicates_flagged:
            log.notes.append(
                f"Flagged {log.duplicates_flagged} duplicate Num_Piece entries."
            )
    else:
        df["is_duplicate"] = False

    log.total_output_rows = len(df)
    return df, log
