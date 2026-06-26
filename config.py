"""Configuration centralisée de la plateforme d'analyse de données.

Centralise tous les paramètres : chemins, données, export, logging.
Conforme aux principes SoC (Séparation des Responsabilités) et SOLID.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

# ── Chemins ───────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = BASE_DIR / "logs"

# Création automatique des répertoires nécessaires
for _directory in [DATA_DIR, OUTPUT_DIR, LOGS_DIR]:
    _directory.mkdir(parents=True, exist_ok=True)

# ── Configuration des données ─────────────────────────────────────────────────
DATA_CONFIG = {
    "encoding": "utf-8",
    "separator": ",",
    "date_column": "date",
    "date_format": "%Y-%m-%d",
    "required_columns": [
        "date", "produit", "categorie", "prix", "quantite", "ville", "source"
    ],
    "numeric_columns": ["prix", "quantite"],
    "categorical_columns": ["produit", "categorie", "ville", "source"],
}

# ── Configuration des exports ─────────────────────────────────────────────────
_charts_dir = OUTPUT_DIR / "charts"
_charts_dir.mkdir(parents=True, exist_ok=True)

EXPORT_CONFIG = {
    "excel_file": OUTPUT_DIR / "resultats.xlsx",
    "html_report": OUTPUT_DIR / "rapport.html",
    "pdf_report": OUTPUT_DIR / "rapport.pdf",
    "charts_dir": _charts_dir,
}

# ── Configuration du logging ──────────────────────────────────────────────────
LOG_FILE = LOGS_DIR / "app.log"
LOG_LEVEL = logging.DEBUG
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
LOG_MAX_BYTES = 5 * 1024 * 1024  # 5 MB
LOG_BACKUP_COUNT = 3


def setup_logging(name: str = "projet_analyse") -> logging.Logger:
    """Configure et retourne un logger avec handlers console et fichier rotatif.

    Implémente deux niveaux de sortie :
    - Console : INFO et supérieur (lisibilité opérationnelle)
    - Fichier  : DEBUG et supérieur avec rotation automatique

    Args:
        name: Nom du logger (utiliser __name__ dans chaque module).

    Returns:
        Logger configuré et prêt à l'emploi.
    """
    logger = logging.getLogger(name)

    # Évite l'ajout multiple de handlers si appelé plusieurs fois
    if logger.handlers:
        return logger

    logger.setLevel(LOG_LEVEL)
    formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT)

    # Handler console — niveau INFO pour ne pas surcharger la sortie standard
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # Handler fichier avec rotation — niveau DEBUG pour traçabilité complète
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(LOG_LEVEL)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    return logger
