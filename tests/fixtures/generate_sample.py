"""Generate a realistic sample Grand Livre (Classe 6) CSV for testing."""
import random
import csv
from datetime import datetime, timedelta

random.seed(42)

FOURNISSEURS = [
    "Fournisseur Alpha", "Fournisseur Beta", "Immo SA",
    "Telecom Maroc", "Office Plus", "Transport Express",
    "Entretien Pro", "Energie SA",
]
COMPTES = ["6111", "6113", "6120", "6130", "6132", "6141", "6142", "6150"]
JOURNAUX = ["ACH", "OD", "BQ", "CA"]
UTILISATEURS = ["compta1", "compta2", "compta3", "responsable", "inconnu"]
LIBELLES = [
    "Achat fournitures bureau", "Loyer mensuel", "Facture electricite",
    "Frais transport", "Abonnement telephone", "Entretien locaux",
    "Honoraires conseil", "Achat materiel",
]

START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2024, 12, 31)


def random_date(start: datetime, end: datetime) -> datetime:
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days))


def benford_amount(min_val: float = 100.0, max_val: float = 50000.0) -> float:
    """Generate amount with natural Benford distribution."""
    return round(random.uniform(min_val, max_val), 2)


def generate_rows(n_normal: int = 900) -> list[dict]:
    rows = []

    # Normal entries (weekday, business hours)
    for i in range(1, n_normal + 1):
        dt = random_date(START_DATE, END_DATE)
        while dt.weekday() >= 5:
            dt = random_date(START_DATE, END_DATE)
        rows.append({
            "Date": dt.strftime("%Y-%m-%d"),
            "Heure": f"{random.randint(8, 18):02d}:{random.randint(0, 59):02d}",
            "Libelle": random.choice(LIBELLES),
            "Compte": random.choice(COMPTES),
            "Fournisseur": random.choice(FOURNISSEURS),
            "Montant": benford_amount(),
            "Journal": random.choice(JOURNAUX),
            "Num_Piece": f"F{2024000 + i}",
            "Utilisateur": random.choice(UTILISATEURS[:3]),
        })

    # ANOMALY: 20 weekend entries
    for i in range(20):
        dt = random_date(START_DATE, END_DATE)
        while dt.weekday() < 5:
            dt = random_date(START_DATE, END_DATE)
        rows.append({
            "Date": dt.strftime("%Y-%m-%d"),
            "Heure": f"{random.randint(10, 16):02d}:{random.randint(0, 59):02d}",
            "Libelle": "Ecriture week-end",
            "Compte": random.choice(COMPTES),
            "Fournisseur": random.choice(FOURNISSEURS),
            "Montant": benford_amount(),
            "Journal": "OD",
            "Num_Piece": f"WE{2024000 + i}",
            "Utilisateur": "compta1",
        })

    # ANOMALY: 15 round amounts
    for i in range(15):
        dt = random_date(START_DATE, END_DATE)
        while dt.weekday() >= 5:
            dt = random_date(START_DATE, END_DATE)
        rows.append({
            "Date": dt.strftime("%Y-%m-%d"),
            "Heure": f"{random.randint(9, 17):02d}:00",
            "Libelle": "Achat exceptionnel",
            "Compte": random.choice(COMPTES),
            "Fournisseur": random.choice(FOURNISSEURS),
            "Montant": random.choice([5000.0, 10000.0, 20000.0, 50000.0]),
            "Journal": "ACH",
            "Num_Piece": f"RD{2024000 + i}",
            "Utilisateur": "compta2",
        })

    # ANOMALY: 10 after-hours entries
    for i in range(10):
        dt = random_date(START_DATE, END_DATE)
        rows.append({
            "Date": dt.strftime("%Y-%m-%d"),
            "Heure": f"{random.randint(22, 23):02d}:{random.randint(0, 59):02d}",
            "Libelle": "Regularisation nocturne",
            "Compte": random.choice(COMPTES),
            "Fournisseur": random.choice(FOURNISSEURS),
            "Montant": benford_amount(100, 5000),
            "Journal": "OD",
            "Num_Piece": f"AH{2024000 + i}",
            "Utilisateur": "inconnu",
        })

    # ANOMALY: 5 exact duplicates
    base_row = rows[10].copy()
    for _ in range(5):
        dup = base_row.copy()
        rows.append(dup)

    # ANOMALY: 10 ML outliers (very high amounts)
    for i in range(10):
        dt = random_date(START_DATE, END_DATE)
        rows.append({
            "Date": dt.strftime("%Y-%m-%d"),
            "Heure": f"{random.randint(9, 17):02d}:{random.randint(0, 59):02d}",
            "Libelle": "Charge exceptionnelle",
            "Compte": random.choice(COMPTES),
            "Fournisseur": "Fournisseur Alpha",
            "Montant": round(random.uniform(200000, 500000), 2),
            "Journal": "ACH",
            "Num_Piece": f"ML{2024000 + i}",
            "Utilisateur": "compta1",
        })

    return rows


if __name__ == "__main__":
    rows = generate_rows()
    import pathlib
    out = pathlib.Path(__file__).parent / "sample_grand_livre.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Generated {len(rows)} rows -> {out}")
