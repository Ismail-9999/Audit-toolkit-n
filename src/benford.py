"""Benford's Law analysis for financial audit.

Tests whether the distribution of leading digits in transaction amounts
conforms to Benford's Law. Significant deviation is a red flag for
data manipulation or fraud.

ISA 200 - Risque de non-detection: statistical anomaly detection.
ISA 500 - Elements probants: provides quantitative audit evidence.
"""
import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import stats


# Theoretical Benford distribution: P(d) = log10(1 + 1/d)
BENFORD_EXPECTED: dict[int, float] = {
    d: math.log10(1 + 1 / d) for d in range(1, 10)
}


@dataclass
class BenfordResult:
    """Results of Benford's Law analysis.

    Attributes:
        observed_freq: Observed relative frequency per leading digit (1-9).
        expected_freq: Expected frequency per Benford's Law.
        chi2_stat: Chi-square test statistic.
        p_value: Chi-square p-value (< 0.05 = significant deviation).
        flagged_digits: Digits whose observed frequency deviates beyond threshold.
        n_analyzed: Number of transactions included in analysis.
    """
    observed_freq: dict[int, float]
    expected_freq: dict[int, float]
    chi2_stat: float
    p_value: float
    flagged_digits: list[int]
    n_analyzed: int


def _extract_first_digit(amount: float) -> int | None:
    """Return the leading significant digit (1-9) of a positive amount."""
    if amount <= 0:
        return None
    s = f"{abs(amount):.10g}".replace(".", "").lstrip("0")
    if not s:
        return None
    return int(s[0])


def benford_analysis(
    df: pd.DataFrame,
    amount_col: str = "Montant",
    deviation_threshold: float = 0.05,
) -> BenfordResult:
    """Run Benford's Law test on transaction amounts.

    Extracts the first significant digit of each positive amount,
    calculates observed frequencies, runs a chi-square goodness-of-fit
    test against the theoretical Benford distribution, and flags any
    digits with absolute deviation exceeding the threshold.

    Args:
        df: DataFrame containing the amounts column.
        amount_col: Name of the column with transaction amounts.
        deviation_threshold: Minimum |observed - expected| to flag a digit.

    Returns:
        BenfordResult with frequencies, chi-square stats, and flagged digits.

    Raises:
        ValueError: If the DataFrame is empty or has no valid positive amounts.

    Example:
        >>> result = benford_analysis(df_clean)
        >>> if result.p_value < 0.05:
        ...     print(f"Anomaly detected! Flagged digits: {result.flagged_digits}")
    """
    amounts = df[amount_col].dropna()
    amounts = amounts[amounts > 0]

    if len(amounts) == 0:
        raise ValueError("DataFrame is empty or contains no positive amounts.")

    # Extract first digits
    first_digits = amounts.apply(_extract_first_digit).dropna().astype(int)
    n = len(first_digits)

    # Observed counts and frequencies
    counts = first_digits.value_counts().reindex(range(1, 10), fill_value=0)
    observed_freq = (counts / n).to_dict()

    # Expected frequencies
    expected_freq = BENFORD_EXPECTED.copy()

    # Chi-square test
    observed_counts = np.array([counts[d] for d in range(1, 10)])
    expected_counts = np.array([expected_freq[d] * n for d in range(1, 10)])
    chi2_stat, p_value = stats.chisquare(observed_counts, expected_counts)

    # Flag digits with significant deviation
    flagged_digits = [
        d for d in range(1, 10)
        if abs(observed_freq[d] - expected_freq[d]) > deviation_threshold
    ]

    return BenfordResult(
        observed_freq=observed_freq,
        expected_freq=expected_freq,
        chi2_stat=float(chi2_stat),
        p_value=float(p_value),
        flagged_digits=flagged_digits,
        n_analyzed=n,
    )
