"""Machine Learning anomaly detection using Isolation Forest.

Isolation Forest isolates observations by randomly partitioning features.
Anomalies require fewer splits to isolate -- they receive a higher anomaly score.

Features used: Montant (log-scaled), day-of-week, account code (encoded).
The contamination parameter represents the expected proportion of anomalies.

ISA 200 - Risque de non-detection: ML reduces risk of missing complex anomalies.
ISA 330 - Procedures substantives: provides an additional layer of coverage.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import LabelEncoder


MIN_ROWS_REQUIRED = 10


@dataclass
class MLResult:
    """Results from the Isolation Forest anomaly detector.

    Attributes:
        scored_df: Full input DataFrame with 'anomaly_score' and 'is_anomaly' columns.
        flagged_df: Subset of scored_df where is_anomaly is True.
        n_flagged: Number of transactions flagged as anomalous.
        contamination: Contamination rate used.
    """
    scored_df: pd.DataFrame
    flagged_df: pd.DataFrame
    n_flagged: int
    contamination: float


def detect_anomalies(
    df: pd.DataFrame,
    amount_col: str = "Montant",
    date_col: str = "Date",
    compte_col: str = "Compte",
    contamination: float = 0.02,
    random_state: int = 42,
) -> MLResult:
    """Detect anomalous transactions using Isolation Forest.

    Features used:
    - log1p(Montant): log-scaled amount (handles skewed distributions)
    - day_of_week: 0=Monday ... 6=Sunday (temporal pattern)
    - compte_encoded: Label-encoded account code

    Args:
        df: Cleaned DataFrame from clean_grand_livre().
        amount_col: Column name for transaction amounts.
        date_col: Column name for transaction dates.
        compte_col: Column name for account codes.
        contamination: Expected proportion of outliers (0.01-0.1).
        random_state: Seed for reproducibility.

    Returns:
        MLResult with scored DataFrame and flagged subset.

    Raises:
        ValueError: If DataFrame has fewer than MIN_ROWS_REQUIRED rows.

    Example:
        >>> result = detect_anomalies(df_clean, contamination=0.02)
        >>> print(f"Flagged {result.n_flagged} suspicious transactions.")
        Flagged 19 suspicious transactions.
    """
    if len(df) < MIN_ROWS_REQUIRED:
        raise ValueError(
            f"DataFrame must have at least {MIN_ROWS_REQUIRED} rows for Isolation Forest."
        )

    df_work = df.copy()

    # Feature: log-scaled amount
    amounts = pd.to_numeric(df_work[amount_col], errors="coerce").fillna(0)
    log_amounts = np.log1p(amounts.abs())

    # Feature: day of week (0=Mon, 6=Sun)
    dates = pd.to_datetime(df_work[date_col], errors="coerce")
    day_of_week = dates.dt.weekday.fillna(0).astype(float)

    # Feature: encoded account code
    if compte_col in df_work.columns:
        le = LabelEncoder()
        compte_encoded = le.fit_transform(
            df_work[compte_col].fillna("UNKNOWN").astype(str)
        ).astype(float)
    else:
        compte_encoded = np.zeros(len(df_work))

    features = np.column_stack([log_amounts, day_of_week, compte_encoded])

    model = IsolationForest(
        contamination=contamination,
        random_state=random_state,
        n_estimators=100,
    )
    model.fit(features)

    # score_samples returns negative scores -- more negative = more anomalous
    raw_scores = model.score_samples(features)
    # Invert so that higher score = more anomalous (intuitive for auditors)
    anomaly_scores = -raw_scores
    predictions = model.predict(features)  # -1 = anomaly, 1 = normal

    df_work["anomaly_score"] = anomaly_scores
    df_work["is_anomaly"] = predictions == -1

    flagged_df = df_work[df_work["is_anomaly"]].sort_values(
        "anomaly_score", ascending=False
    )

    return MLResult(
        scored_df=df_work,
        flagged_df=flagged_df,
        n_flagged=len(flagged_df),
        contamination=contamination,
    )
