"""CLI entry point for the Planet Sport Audit Analytics toolkit.

Usage:
    python main.py --input data/grand_livre.csv --output output/rapport_audit.xlsx --materiality 50000

ISA 330 - Documents the audit execution as a reproducible procedure.
"""
import argparse
import sys
from pathlib import Path

from src.data_loader import load_grand_livre, MissingColumnsError
from src.etl import clean_grand_livre
from src.benford import benford_analysis
from src.jet import run_jet_filters
from src.ml_detector import detect_anomalies, MLResult
from src.report_generator import generate_report, ReportConfig


def main(args: list | None = None) -> int:
    """Run the full audit pipeline and generate an Excel report.

    Args:
        args: Command-line arguments (defaults to sys.argv if None).

    Returns:
        Exit code: 0 = success, 1 = error.
    """
    parser = argparse.ArgumentParser(
        description="Audit Analytics - Planet Sport / Baker Tilly Majer"
    )
    parser.add_argument(
        "--input", required=True, type=Path,
        help="Path to the Grand Livre export (CSV or Excel)"
    )
    parser.add_argument(
        "--output", required=True, type=Path,
        help="Path for the generated Excel report"
    )
    parser.add_argument(
        "--materiality", type=float, default=50000.0,
        help="Audit materiality threshold in MAD (default: 50000)"
    )
    parser.add_argument(
        "--contamination", type=float, default=0.02,
        help="Expected anomaly rate for ML (default: 0.02 = 2%%)"
    )
    parser.add_argument(
        "--client", type=str, default="Planet Sport",
        help="Client name for the report header"
    )

    parsed = parser.parse_args(args)

    print(f"[1/5] Loading data from {parsed.input}...")
    try:
        df_raw = load_grand_livre(parsed.input)
    except (FileNotFoundError, MissingColumnsError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print(f"      {len(df_raw)} rows loaded.")

    print("[2/5] Cleaning data (ETL)...")
    df_clean, cleaning_log = clean_grand_livre(df_raw)
    for note in cleaning_log.notes:
        print(f"      {note}")
    print(f"      {cleaning_log.total_output_rows} rows after cleaning.")

    print("[3/5] Running Benford's Law analysis...")
    benford_result = benford_analysis(df_clean)
    verdict = "CONFORME" if benford_result.p_value >= 0.05 else "ANOMALIE DETECTEE"
    print(f"      p-value={benford_result.p_value:.4f} -> {verdict}")
    if benford_result.flagged_digits:
        print(f"      Flagged digits: {benford_result.flagged_digits}")

    print("[4/5] Running Journal Entry Testing (JET)...")
    jet_result = run_jet_filters(df_clean, materiality=parsed.materiality)
    print(f"      Total JET anomalies: {jet_result.total_flagged}")
    print(f"        - Week-end: {len(jet_result.weekend_entries)}")
    print(f"        - Heures indues: {len(jet_result.after_hours_entries)}")
    print(f"        - Montants ronds: {len(jet_result.round_amount_entries)}")
    print(f"        - Au-dessus seuil: {len(jet_result.above_materiality_entries)}")

    print("[5/5] Running ML anomaly detection (Isolation Forest)...")
    import pandas as pd
    ml_result: MLResult
    try:
        ml_result = detect_anomalies(df_clean, contamination=parsed.contamination)
        print(f"      {ml_result.n_flagged} transactions flagged as anomalous.")
    except ValueError as e:
        print(f"      ML skipped: {e}")
        ml_result = MLResult(
            scored_df=df_clean,
            flagged_df=pd.DataFrame(),
            n_flagged=0,
            contamination=parsed.contamination,
        )

    print(f"\nGenerating report -> {parsed.output}")
    config = ReportConfig(
        output_path=parsed.output,
        client_name=parsed.client,
        fiscal_year="2024",
    )
    generate_report(
        config=config,
        cleaning_log=cleaning_log,
        benford_result=benford_result,
        jet_result=jet_result,
        ml_result=ml_result,
    )
    print(f"Report saved to {parsed.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
