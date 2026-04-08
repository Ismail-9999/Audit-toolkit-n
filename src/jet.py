"""Journal Entry Testing (JET) - automated filter-based risk detection.

Implements the standard JET procedures used in financial audit:
- Weekend entries: suspicious for office-based operations
- After-hours entries: written between 22:00 and 06:00
- Round amounts: likely manual estimates rather than real invoices
- Above materiality: entries exceeding the audit significance threshold

ISA 330 - Procedures en reponse aux risques evalues.
ISA 315 - Identification et evaluation des risques.
"""
from dataclasses import dataclass, field

import pandas as pd


@dataclass
class JETResult:
    """Container for all Journal Entry Testing results.

    Each attribute is a DataFrame of entries that triggered that filter.
    An entry can appear in multiple DataFrames.
    """
    weekend_entries: pd.DataFrame = field(default_factory=pd.DataFrame)
    after_hours_entries: pd.DataFrame = field(default_factory=pd.DataFrame)
    round_amount_entries: pd.DataFrame = field(default_factory=pd.DataFrame)
    above_materiality_entries: pd.DataFrame = field(default_factory=pd.DataFrame)

    @property
    def total_flagged(self) -> int:
        """Total distinct flagged entries (union of all filters)."""
        all_indices: set = set()
        for df in [
            self.weekend_entries,
            self.after_hours_entries,
            self.round_amount_entries,
            self.above_materiality_entries,
        ]:
            all_indices.update(df.index.tolist())
        return len(all_indices)


def _is_round_amount(amount: float, round_threshold: float = 1000.0) -> bool:
    """Return True if amount is a round multiple of round_threshold."""
    return amount >= round_threshold and amount % round_threshold == 0.0


def run_jet_filters(
    df: pd.DataFrame,
    materiality: float,
    round_threshold: float = 1000.0,
    after_hours_start: int = 22,
    after_hours_end: int = 6,
) -> JETResult:
    """Run all JET filters on a cleaned Grand Livre DataFrame.

    Applies four risk-based filters aligned with ISA 330 procedures:
    1. Weekend entries (Saturday = 5, Sunday = 6 in Python weekday).
    2. After-hours entries using the 'Heure' column if present.
    3. Round amount entries (multiples of round_threshold).
    4. Entries above the materiality threshold.

    Args:
        df: Cleaned DataFrame from clean_grand_livre().
        materiality: Audit materiality threshold (amounts above this are flagged).
        round_threshold: Minimum round multiple to flag (default: 1000).
        after_hours_start: Hour (24h) marking start of after-hours window.
        after_hours_end: Hour (24h) marking end of after-hours window.

    Returns:
        JETResult with one DataFrame per filter containing matching rows.

    Example:
        >>> result = run_jet_filters(df_clean, materiality=50000.0)
        >>> print(f"Weekend entries: {len(result.weekend_entries)}")
        Weekend entries: 20
    """
    result = JETResult()

    # Filter 1: Weekend entries
    dates = pd.to_datetime(df["Date"], errors="coerce")
    weekend_mask = dates.dt.weekday >= 5
    result.weekend_entries = df[weekend_mask].copy()

    # Filter 2: After-hours entries (requires "Heure" column)
    if "Heure" in df.columns:
        def _parse_hour(h: str) -> int | None:
            try:
                return int(str(h).split(":")[0])
            except (ValueError, AttributeError):
                return None

        hours = df["Heure"].apply(_parse_hour)
        after_mask = hours.apply(
            lambda h: h is not None and (h >= after_hours_start or h < after_hours_end)
        )
        result.after_hours_entries = df[after_mask].copy()

    # Filter 3: Round amounts
    round_mask = df["Montant"].apply(
        lambda m: _is_round_amount(float(m), round_threshold)
    )
    result.round_amount_entries = df[round_mask].copy()

    # Filter 4: Above materiality
    materiality_mask = df["Montant"].abs() >= materiality
    result.above_materiality_entries = df[materiality_mask].copy()

    return result
