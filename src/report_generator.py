"""Excel report generator for audit results.

Produces a multi-sheet Excel workbook following the working paper
standards of Baker Tilly Majer. Each sheet corresponds to one audit
procedure, with a summary sheet providing an executive overview.

ISA 230 - Documentation de l'audit: structured audit trail.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Union

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from src.benford import BenfordResult
from src.etl import CleaningLog
from src.jet import JETResult
from src.ml_detector import MLResult


@dataclass
class ReportConfig:
    """Configuration for the Excel report output.

    Args:
        output_path: Full path (including filename) for the .xlsx output.
        client_name: Client name for the report header.
        fiscal_year: Fiscal year label.
    """
    output_path: Union[str, Path]
    client_name: str = "Planet Sport"
    fiscal_year: str = "2024"


def _style_header_row(ws, row: int = 1) -> None:
    """Apply bold + blue background to header row of a worksheet."""
    header_fill = PatternFill("solid", fgColor="1F4E79")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[row]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")


def _auto_column_width(ws) -> None:
    """Set each column width to fit its longest content."""
    for col in ws.columns:
        max_len = max(
            (len(str(cell.value)) for cell in col if cell.value is not None),
            default=8,
        )
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(
            max_len + 2, 50
        )


def generate_report(
    config: ReportConfig,
    cleaning_log: CleaningLog,
    benford_result: BenfordResult,
    jet_result: JETResult,
    ml_result: MLResult,
) -> Path:
    """Generate a multi-sheet Excel audit report.

    Sheets:
    - Resume: executive summary with KPIs from all modules.
    - Benford: digit frequency table + chi-square result.
    - JET: all flagged JET entries (weekend, round, after-hours, materiality).
    - ML_Anomalies: Isolation Forest flagged transactions sorted by score.

    Args:
        config: Output path and metadata.
        cleaning_log: ETL cleaning summary.
        benford_result: Benford analysis output.
        jet_result: JET filter results.
        ml_result: ML anomaly detection results.

    Returns:
        Path to the generated Excel file.

    Example:
        >>> path = generate_report(config, log, benford, jet, ml)
        >>> print(f"Report saved to {path}")
    """
    output_path = Path(config.output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:

        # Sheet 1: Resume (ASCII name for Windows compatibility)
        summary_data = {
            "Indicateur": [
                "Client", "Exercice",
                "Lignes analysees", "Lignes nettoyees",
                "Doublons detectes",
                "Loi de Benford - p-value", "Loi de Benford - verdict",
                "JET - Total anomalies",
                "ML - Transactions suspectes",
            ],
            "Valeur": [
                config.client_name, config.fiscal_year,
                cleaning_log.total_input_rows, cleaning_log.total_output_rows,
                cleaning_log.duplicates_flagged,
                f"{benford_result.p_value:.4f}",
                "Conforme" if benford_result.p_value >= 0.05 else "ANOMALIE DETECTEE",
                jet_result.total_flagged,
                ml_result.n_flagged,
            ],
        }
        pd.DataFrame(summary_data).to_excel(writer, sheet_name="Resume", index=False)

        # Sheet 2: Benford
        benford_data = {
            "Chiffre": list(range(1, 10)),
            "Frequence observee (%)": [
                round(benford_result.observed_freq[d] * 100, 2)
                for d in range(1, 10)
            ],
            "Frequence theorique (%)": [
                round(benford_result.expected_freq[d] * 100, 2)
                for d in range(1, 10)
            ],
            "Ecart (%)": [
                round(
                    (benford_result.observed_freq[d] - benford_result.expected_freq[d])
                    * 100,
                    2,
                )
                for d in range(1, 10)
            ],
            "Signale": [
                "OUI" if d in benford_result.flagged_digits else ""
                for d in range(1, 10)
            ],
        }
        pd.DataFrame(benford_data).to_excel(writer, sheet_name="Benford", index=False)

        # Sheet 3: JET — combine all JET DataFrames with rule label
        jet_frames = []
        for label, df in [
            ("Week-end", jet_result.weekend_entries),
            ("Heures indues", jet_result.after_hours_entries),
            ("Montant rond", jet_result.round_amount_entries),
            ("Au-dessus seuil", jet_result.above_materiality_entries),
        ]:
            if len(df) > 0:
                tagged = df.copy()
                tagged["Regle JET"] = label
                jet_frames.append(tagged)

        if jet_frames:
            pd.concat(jet_frames, ignore_index=True).to_excel(
                writer, sheet_name="JET", index=False
            )
        else:
            pd.DataFrame({"Resultat": ["Aucune anomalie JET detectee"]}).to_excel(
                writer, sheet_name="JET", index=False
            )

        # Sheet 4: ML Anomalies
        if len(ml_result.flagged_df) > 0:
            ml_result.flagged_df.to_excel(
                writer, sheet_name="ML_Anomalies", index=False
            )
        else:
            pd.DataFrame({"Resultat": ["Aucune anomalie ML detectee"]}).to_excel(
                writer, sheet_name="ML_Anomalies", index=False
            )

    # Apply styles post-write
    wb = load_workbook(output_path)
    for ws in wb.worksheets:
        _style_header_row(ws)
        _auto_column_width(ws)
    wb.save(output_path)

    return output_path
