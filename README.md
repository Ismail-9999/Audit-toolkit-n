# Data Analytics Audit — Planet Sport / Baker Tilly Majer

Toolkit d'audit analytique en Python pour l'analyse du Grand Livre comptable.  
Couvre l'ingestion, le nettoyage ETL, la loi de Benford, les tests JET et la détection d'anomalies par Machine Learning, avec export d'un rapport Excel structuré.

---

## Table des matières

- [Aperçu](#aperçu)
- [Architecture du projet](#architecture-du-projet)
- [Stack technique](#stack-technique)
- [Installation](#installation)
- [Utilisation](#utilisation)
  - [CLI](#cli)
  - [Interface Streamlit](#interface-streamlit)
- [Format des données d'entrée](#format-des-données-dentrée)
- [Modules `src/`](#modules-src)
  - [data\_loader.py](#data_loaderpy)
  - [etl.py](#etlpy)
  - [benford.py](#benfordpy)
  - [jet.py](#jetpy)
  - [ml\_detector.py](#ml_detectorpy)
  - [report\_generator.py](#report_generatorpy)
- [Pipeline d'audit](#pipeline-daudit)
- [Rapport Excel généré](#rapport-excel-généré)
- [Tests](#tests)
- [Références ISA](#références-isa)

---

## Aperçu

Ce projet implémente un pipeline complet d'**audit analytique assisté par IA** sur un export de Grand Livre. Il a été développé dans le cadre d'un PFE (Projet de Fin d'Études) en partenariat avec Baker Tilly Majer, appliqué au dossier Planet Sport.

L'objectif est de détecter des transactions suspectes ou risquées en combinant :

- des **tests statistiques** (loi de Benford),
- des **procédures de test des écritures journalières** (JET — standard ISA 330),
- une **détection par apprentissage automatique** (Isolation Forest).

---

## Architecture du projet

```
data-analytics-audit/
├── src/                        # Logique métier (modules réutilisables)
│   ├── __init__.py
│   ├── data_loader.py          # Chargement et validation du fichier source
│   ├── etl.py                  # Nettoyage et transformation des données
│   ├── benford.py              # Analyse de la loi de Benford
│   ├── jet.py                  # Journal Entry Testing (filtres de risque)
│   ├── ml_detector.py          # Détection ML via Isolation Forest
│   └── report_generator.py     # Génération du rapport Excel
├── app/
│   └── dashboard.py            # Interface Streamlit interactive
├── tests/                      # Tests unitaires pytest
├── data/                       # Fichiers source (Grand Livre CSV/Excel)
├── output/                     # Rapports Excel générés
├── main.py                     # Point d'entrée CLI
└── requirements.txt
```

---

## Stack technique

| Outil | Rôle |
|---|---|
| **Python 3.11+** | Langage principal |
| **pandas** | Manipulation et nettoyage des données |
| **numpy** | Calculs numériques |
| **scipy** | Test du chi-deux (Benford) |
| **scikit-learn** | Isolation Forest (détection d'anomalies ML) |
| **openpyxl** | Génération et mise en forme du rapport Excel |
| **matplotlib / seaborn** | Visualisations dans le dashboard |
| **Streamlit** | Interface web interactive |
| **pytest / pytest-cov** | Tests unitaires et couverture |

---

## Installation

```bash
# Cloner le dépôt
git clone <url-du-repo>
cd data-analytics-audit

# Créer un environnement virtuel
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/macOS

# Installer les dépendances
pip install -r requirements.txt
```

---

## Utilisation

### CLI

```bash
python main.py \
  --input data/grand_livre.csv \
  --output output/rapport_audit.xlsx \
  --materiality 50000 \
  --contamination 0.02 \
  --client "Planet Sport"
```

| Argument | Requis | Défaut | Description |
|---|---|---|---|
| `--input` | Oui | — | Chemin vers le CSV ou Excel du Grand Livre |
| `--output` | Oui | — | Chemin de sortie du rapport `.xlsx` |
| `--materiality` | Non | `50000.0` | Seuil de signification (en MAD) |
| `--contamination` | Non | `0.02` | Taux d'anomalies attendu pour l'Isolation Forest |
| `--client` | Non | `"Planet Sport"` | Nom du client pour l'en-tête du rapport |

**Sortie console (exemple) :**

```
[1/5] Loading data from data/grand_livre.csv...
      960 rows loaded.
[2/5] Cleaning data (ETL)...
      960 rows after cleaning.
[3/5] Running Benford's Law analysis...
      p-value=0.4321 -> CONFORME
[4/5] Running Journal Entry Testing (JET)...
      Total JET anomalies: 47
        - Week-end: 20
        - Heures indues: 5
        - Montants ronds: 18
        - Au-dessus seuil: 12
[5/5] Running ML anomaly detection (Isolation Forest)...
      19 transactions flagged as anomalous.

Generating report -> output/rapport_audit.xlsx
Report saved to output/rapport_audit.xlsx
```

### Interface Streamlit

```bash
streamlit run app/dashboard.py
```

Le dashboard propose :
- Upload d'un fichier Grand Livre (CSV ou Excel)
- Paramétrage interactif (seuil de matérialité, taux de contamination)
- Visualisation des résultats par onglet (ETL, Benford, JET, ML)
- Téléchargement du rapport Excel

---

## Format des données d'entrée

Le fichier d'entrée (CSV UTF-8 ou Excel `.xlsx`) doit contenir **au minimum** les colonnes suivantes :

| Colonne | Type | Description |
|---|---|---|
| `Date` | date | Date de l'écriture comptable |
| `Libelle` | texte | Libellé de la transaction |
| `Compte` | texte | Code du compte comptable |
| `Montant` | numérique | Montant (virgule ou point décimal accepté) |
| `Journal` | texte | Code journal (ex. `AC`, `VT`, `OD`) |

**Colonnes optionnelles :**

| Colonne | Description |
|---|---|
| `Heure` | Heure de saisie (format `HH:MM`) — active le filtre JET heures indues |
| `Num_Piece` | Numéro de pièce — active la détection des doublons |

---

## Modules `src/`

### `data_loader.py`

Charge le fichier Grand Livre et valide la présence des colonnes obligatoires.

```python
from src.data_loader import load_grand_livre, MissingColumnsError

df = load_grand_livre("data/grand_livre.csv")
```

- Supporte `.csv` (UTF-8) et `.xlsx` / `.xls`
- Lève `FileNotFoundError` si le fichier est absent
- Lève `MissingColumnsError` si des colonnes requises manquent
- Toutes les colonnes sont chargées en `str` pour préserver le format source

---

### `etl.py`

Nettoie le DataFrame brut et retourne un `CleaningLog` pour la traçabilité.

```python
from src.etl import clean_grand_livre

df_clean, log = clean_grand_livre(df_raw)
print(log.summary())
# {'total_input_rows': 960, 'invalid_dates_dropped': 0,
#  'invalid_amounts_dropped': 0, 'duplicates_flagged': 3, 'total_output_rows': 960}
```

**Opérations (dans l'ordre) :**
1. Parsing des dates — suppression des lignes invalides
2. Parsing des montants — normalisation du séparateur décimal (`,` → `.`), suppression des non-numériques
3. Détection des doublons sur `Num_Piece` (si la colonne existe)

La source originale n'est **jamais modifiée** (`df_raw.copy()`).

---

### `benford.py`

Teste si la distribution des premiers chiffres significatifs suit la loi de Benford.

```python
from src.benford import benford_analysis

result = benford_analysis(df_clean)
print(f"p-value: {result.p_value:.4f}")
print(f"Chiffres signalés: {result.flagged_digits}")
```

**Algorithme :**
- Extraction du premier chiffre significatif de chaque montant positif
- Comparaison avec la distribution théorique `P(d) = log₁₀(1 + 1/d)`
- Test du chi-deux (`scipy.stats.chisquare`) — `p-value < 0.05` = anomalie
- Signalement des chiffres dont l'écart |observé − théorique| dépasse 5 %

| Attribut | Description |
|---|---|
| `observed_freq` | Fréquence relative observée par chiffre (1–9) |
| `expected_freq` | Fréquence théorique de Benford |
| `chi2_stat` | Statistique du test du chi-deux |
| `p_value` | p-value (< 0.05 = déviation significative) |
| `flagged_digits` | Liste des chiffres avec écart excessif |
| `n_analyzed` | Nombre de transactions analysées |

---

### `jet.py`

Applique les quatre filtres standard du **Journal Entry Testing** (ISA 330).

```python
from src.jet import run_jet_filters

result = run_jet_filters(df_clean, materiality=50000.0)
print(f"Total JET: {result.total_flagged}")
print(f"Week-end: {len(result.weekend_entries)}")
```

**Filtres appliqués :**

| Filtre | Condition | ISA |
|---|---|---|
| Écritures week-end | `weekday >= 5` (sam/dim) | ISA 330 |
| Heures indues | `Heure` hors 06:00–22:00 (si colonne présente) | ISA 315 |
| Montants ronds | Multiple de 1 000 MAD (≥ 1 000) | ISA 330 |
| Au-dessus du seuil | `|Montant| >= materiality` | ISA 315 |

Une même écriture peut apparaître dans plusieurs catégories. `total_flagged` comptabilise l'union sans doublons.

---

### `ml_detector.py`

Détecte les transactions anormales par **Isolation Forest** (scikit-learn).

```python
from src.ml_detector import detect_anomalies

result = detect_anomalies(df_clean, contamination=0.02)
print(f"{result.n_flagged} transactions suspectes")
```

**Features utilisées :**

| Feature | Transformation |
|---|---|
| `Montant` | `log1p(|Montant|)` — normalise les distributions asymétriques |
| `Date` | `day_of_week` (0 = lundi, 6 = dimanche) |
| `Compte` | `LabelEncoder` — encode les codes de comptes |

- Nécessite au minimum **10 lignes** (lève `ValueError` sinon)
- `anomaly_score` : score inversé (plus élevé = plus suspect)
- `is_anomaly` : `True` pour les transactions flagguées

---

### `report_generator.py`

Génère un classeur Excel multi-feuilles mis en forme selon les standards Baker Tilly.

```python
from src.report_generator import generate_report, ReportConfig

config = ReportConfig(
    output_path="output/rapport_audit.xlsx",
    client_name="Planet Sport",
    fiscal_year="2024",
)
generate_report(config, cleaning_log, benford_result, jet_result, ml_result)
```

---

## Pipeline d'audit

```
Grand Livre (CSV / Excel)
        │
        ▼
  [1] data_loader.py     ← Validation des colonnes requises
        │
        ▼
  [2] etl.py             ← Nettoyage + CleaningLog (traçabilité)
        │
        ├──────────────────────────────────┐
        ▼                                  ▼
  [3] benford.py          [4] jet.py      [5] ml_detector.py
  Test chi-deux           4 filtres       Isolation Forest
  (distribution)          de risque       (3 features)
        │                  │                   │
        └──────────────────┴───────────────────┘
                           │
                           ▼
                 [6] report_generator.py
                 Rapport Excel 4 feuilles
```

---

## Rapport Excel généré

Le fichier `.xlsx` contient quatre feuilles :

| Feuille | Contenu |
|---|---|
| **Resume** | Synthèse KPIs : lignes analysées, résultat Benford, total JET, total ML |
| **Benford** | Tableau chiffres 1–9 : fréquence observée vs théorique, écart, signalement |
| **JET** | Toutes les écritures flagguées avec la règle déclenchée (`Regle JET`) |
| **ML_Anomalies** | Transactions suspectes triées par `anomaly_score` décroissant |

Les en-têtes sont stylisées (fond bleu foncé `#1F4E79`, texte blanc), les colonnes sont auto-dimensionnées.

---

## Tests

```bash
# Lancer tous les tests
pytest tests/ -v

# Avec rapport de couverture
pytest tests/ --cov=src --cov-report=term-missing
```

Les tests couvrent chaque module `src/` (chargement, ETL, Benford, JET, ML, rapport).

---

## Références ISA

| Norme | Application dans ce projet |
|---|---|
| **ISA 200** | Risque de non-détection — justifie Benford + ML |
| **ISA 230** | Documentation de l'audit — `CleaningLog`, rapport Excel structuré |
| **ISA 315** | Identification des risques — filtres JET week-end & heures indues |
| **ISA 330** | Procédures en réponse aux risques — JET montants ronds & seuil |
| **ISA 500** | Éléments probants — validation colonnes, log ETL, test statistique |
