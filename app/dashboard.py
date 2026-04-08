"""Streamlit dashboard for Planet Sport audit analytics.

Provides a browser-based interface where the auditor can:
1. Upload a Grand Livre Excel/CSV export.
2. Configure parameters (materiality, contamination rate).
3. View results for each audit module in tabs.
4. Download the Excel report.

Run with: streamlit run app/dashboard.py
"""
import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from src.data_loader import load_grand_livre, MissingColumnsError
from src.etl import clean_grand_livre
from src.benford import benford_analysis
from src.jet import run_jet_filters
from src.ml_detector import detect_anomalies, MLResult
from src.report_generator import generate_report, ReportConfig


st.set_page_config(
    page_title="Audit Analytics - Baker Tilly Majer",
    page_icon="magnifying glass",
    layout="wide",
)

st.title("Audit Analytics - Planet Sport")
st.caption(
    "Outil d'analyse exhaustive des comptes de charges (Classe 6) - Baker Tilly Majer"
)

# Sidebar: configuration
with st.sidebar:
    st.header("Parametres d'audit")
    materiality = st.number_input(
        "Seuil de signification (MAD)",
        min_value=1000.0,
        max_value=10_000_000.0,
        value=50_000.0,
        step=1000.0,
    )
    contamination = st.slider(
        "Taux d'anomalies attendu (ML)",
        min_value=0.01,
        max_value=0.10,
        value=0.02,
        step=0.01,
        help="Proportion estimee de transactions suspectes (1%-10%)",
    )
    client_name = st.text_input("Nom du client", value="Planet Sport")

# File upload
uploaded_file = st.file_uploader(
    "Charger le Grand Livre (CSV ou Excel)",
    type=["csv", "xlsx"],
    help="Colonnes requises : Date, Libelle, Compte, Montant, Journal",
)

if uploaded_file is None:
    st.info("Chargez un fichier Grand Livre pour demarrer l'analyse.")
    st.stop()

# Save upload to temp file for loader
with tempfile.NamedTemporaryFile(
    suffix=Path(uploaded_file.name).suffix, delete=False
) as tmp:
    tmp.write(uploaded_file.read())
    tmp_path = Path(tmp.name)

try:
    df_raw = load_grand_livre(tmp_path)
except MissingColumnsError as e:
    st.error(f"Colonnes manquantes dans le fichier : {e}")
    st.stop()
except Exception as e:
    st.error(f"Erreur de chargement : {e}")
    st.stop()

# ETL
df_clean, cleaning_log = clean_grand_livre(df_raw)

st.success(
    f"OK : {cleaning_log.total_output_rows} ecritures chargees et nettoyees "
    f"(sur {cleaning_log.total_input_rows} lignes brutes)."
)

if cleaning_log.notes:
    with st.expander("Details du nettoyage"):
        for note in cleaning_log.notes:
            st.write(f"- {note}")

# Tabs for each module
tab_benford, tab_jet, tab_ml, tab_report = st.tabs(
    ["Loi de Benford", "JET", "Machine Learning", "Rapport"]
)

# Tab 1: Benford
with tab_benford:
    st.subheader("Test de la Loi de Benford")
    st.markdown(
        "Verifie si la distribution du premier chiffre significatif des montants "
        "suit la loi de Benford. Un ecart significatif (p < 0,05) indique une "
        "possible manipulation des donnees."
    )
    benford_result = benford_analysis(df_clean)

    col1, col2, col3 = st.columns(3)
    col1.metric("Transactions analysees", benford_result.n_analyzed)
    col2.metric("Chi2 statistique", f"{benford_result.chi2_stat:.2f}")
    verdict = "CONFORME" if benford_result.p_value >= 0.05 else "ANOMALIE"
    col3.metric("p-value", f"{benford_result.p_value:.4f}", delta=verdict)

    fig, ax = plt.subplots(figsize=(9, 4))
    digits = list(range(1, 10))
    observed = [benford_result.observed_freq[d] * 100 for d in digits]
    expected = [benford_result.expected_freq[d] * 100 for d in digits]
    x = range(len(digits))
    ax.bar(x, observed, width=0.4, label="Observe (%)", color="#1F4E79", alpha=0.8)
    ax.bar(
        [i + 0.4 for i in x], expected, width=0.4,
        label="Benford theorique (%)", color="#ED7D31", alpha=0.8,
    )
    ax.set_xticks([i + 0.2 for i in x])
    ax.set_xticklabels([str(d) for d in digits])
    ax.set_xlabel("Premier chiffre significatif")
    ax.set_ylabel("Frequence (%)")
    ax.set_title("Distribution des premiers chiffres vs Loi de Benford")
    ax.legend()
    st.pyplot(fig)
    plt.close(fig)

    if benford_result.flagged_digits:
        st.warning(f"Chiffres en ecart significatif : {benford_result.flagged_digits}")

# Tab 2: JET
with tab_jet:
    st.subheader("Journal Entry Testing (JET)")
    st.markdown(
        "Filtres automatises detectant les ecritures a haut risque selon ISA 330."
    )
    jet_result = run_jet_filters(df_clean, materiality=materiality)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Week-end", len(jet_result.weekend_entries))
    col2.metric("Heures indues", len(jet_result.after_hours_entries))
    col3.metric("Montants ronds", len(jet_result.round_amount_entries))
    col4.metric(f">= {materiality:,.0f} MAD", len(jet_result.above_materiality_entries))

    filter_map = {
        "Ecritures week-end": jet_result.weekend_entries,
        "Heures indues (22h-06h)": jet_result.after_hours_entries,
        f"Montants ronds (multiples de 1000)": jet_result.round_amount_entries,
        f"Au-dessus seuil ({materiality:,.0f} MAD)": jet_result.above_materiality_entries,
    }
    for label, df_flag in filter_map.items():
        if len(df_flag) > 0:
            with st.expander(f"{label} - {len(df_flag)} ecriture(s)"):
                st.dataframe(df_flag, use_container_width=True)

# Tab 3: ML
with tab_ml:
    st.subheader("Detection d'anomalies - Isolation Forest")
    st.markdown(
        "L'algorithme Isolation Forest isole statistiquement les transactions "
        "atypiques. Les transactions avec le score le plus eleve sont les cibles "
        "prioritaires pour la verification manuelle."
    )
    ml_result: MLResult
    try:
        ml_result = detect_anomalies(df_clean, contamination=contamination)
        st.metric("Transactions suspectes detectees", ml_result.n_flagged)
        if len(ml_result.flagged_df) > 0:
            st.dataframe(
                ml_result.flagged_df.sort_values("anomaly_score", ascending=False),
                use_container_width=True,
            )
        else:
            st.success("Aucune anomalie ML detectee avec ce taux de contamination.")
    except ValueError as e:
        st.warning(f"ML non disponible : {e}")
        ml_result = MLResult(
            scored_df=df_clean,
            flagged_df=pd.DataFrame(),
            n_flagged=0,
            contamination=contamination,
        )

# Tab 4: Report download
with tab_report:
    st.subheader("Telecharger le rapport Excel")

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp_report:
        report_path = Path(tmp_report.name)

    config = ReportConfig(
        output_path=report_path,
        client_name=client_name,
        fiscal_year="2024",
    )
    generate_report(
        config=config,
        cleaning_log=cleaning_log,
        benford_result=benford_result,
        jet_result=jet_result,
        ml_result=ml_result,
    )

    with open(report_path, "rb") as f:
        st.download_button(
            label="Telecharger le rapport d'audit (Excel)",
            data=f.read(),
            file_name="rapport_audit_planet_sport.xlsx",
            mime=(
                "application/vnd.openxmlformats-officedocument"
                ".spreadsheetml.sheet"
            ),
        )
    st.caption(
        "Le rapport contient 4 feuilles : Resume, Benford, JET, ML_Anomalies. "
        "Chaque anomalie est tracable jusqu'a son ecriture source (ISA 230)."
    )
