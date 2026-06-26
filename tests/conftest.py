"""Configuration pytest partagée — fixtures communes à tous les modules de tests."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

# Ajoute la racine du projet au PYTHONPATH pour tous les tests
sys.path.insert(0, str(Path(__file__).parent.parent))


# ── Fixtures partagées ────────────────────────────────────────────────────────


@pytest.fixture(scope="session")
def sample_csv_path(tmp_path_factory) -> Path:
    """Crée un fichier CSV de test valide, partagé pour toute la session."""
    data = (
        "date,produit,categorie,prix,quantite,ville,source\n"
        "2025-01-01,Stylo,Fournitures,1.5,10,Paris,web\n"
        "2025-01-01,Cahier,Fournitures,3.0,5,Lyon,magasin\n"
        "2025-01-02,Souris,Electronique,25.0,2,Paris,web\n"
        "2025-01-03,Clavier,Electronique,80.0,3,Marseille,web\n"
        "2025-02-01,Ecran,Electronique,350.0,1,Paris,magasin\n"
    )
    p = tmp_path_factory.mktemp("data") / "test.csv"
    p.write_text(data, encoding="utf-8")
    return p


@pytest.fixture
def raw_df() -> pd.DataFrame:
    """DataFrame brut avec doublons et valeurs manquantes pour tester le nettoyage."""
    return pd.DataFrame({
        "date": pd.to_datetime([
            "2025-01-01", "2025-01-01", "2025-01-02",
            "2025-01-03", "2025-02-01", "2025-02-15",
        ]),
        "produit": ["Stylo", "Stylo", "Souris", "Clavier", "Ecran", "Webcam"],
        "categorie": ["Fournitures", "Fournitures", "Electronique", "Electronique", "Electronique", "Electronique"],
        "prix": [1.5, 1.5, 25.0, 80.0, 350.0, 60.0],
        "quantite": [10.0, 10.0, 2.0, np.nan, 1.0, 4.0],
        "ville": ["Paris", "Paris", "Lyon", "Marseille", "Paris", "Lille"],
        "source": ["web", "web", "magasin", "web", "magasin", "web"],
    })


@pytest.fixture
def clean_df(raw_df: pd.DataFrame) -> pd.DataFrame:
    """DataFrame nettoyé prêt pour les agrégations et statistiques."""
    from data_processor.cleaner import DataCleaner
    cleaner = DataCleaner()
    return cleaner.clean(raw_df)
