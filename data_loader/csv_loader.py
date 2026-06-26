"""Module de chargement des fichiers CSV — Couche d'entrée des données.

Implémente le Repository Pattern pour abstraire l'accès aux sources de données.
Fournit une gestion d'erreurs robuste avec des exceptions personnalisées.
"""

import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List

import pandas as pd

from config import DATA_CONFIG, setup_logging

logger = setup_logging(__name__)


# ── Exceptions personnalisées ─────────────────────────────────────────────────


class DataLoadError(Exception):
    """Erreur de base levée lors d'un problème de chargement des données."""


class FileNotFoundError(DataLoadError):
    """Erreur levée quand le fichier source est introuvable."""


class InvalidFormatError(DataLoadError):
    """Erreur levée quand le format ou le contenu du fichier est invalide."""


# ── Repository Pattern ────────────────────────────────────────────────────────


class DataRepository(ABC):
    """Interface abstraite pour l'accès aux données (Repository Pattern).

    Découple la logique métier de la source concrète des données,
    permettant de substituer facilement CSV, base de données, API, etc.
    """

    @abstractmethod
    def load(self, source: str) -> pd.DataFrame:
        """Charge les données depuis une source unique.

        Args:
            source: Identifiant de la source (chemin, URL, etc.).

        Returns:
            DataFrame contenant les données chargées.
        """

    @abstractmethod
    def load_multiple(self, sources: List[str]) -> pd.DataFrame:
        """Charge et fusionne les données depuis plusieurs sources.

        Args:
            sources: Liste d'identifiants de sources.

        Returns:
            DataFrame fusionné.
        """


# ── Implémentation concrète ───────────────────────────────────────────────────


class CSVLoader(DataRepository):
    """Classe responsable du chargement des fichiers CSV avec gestion d'erreurs robuste.

    Implémente le Repository Pattern : les couches supérieures interagissent
    uniquement avec l'interface DataRepository, sans connaître la source réelle.

    Attributes:
        encoding (str): Encodage des fichiers CSV (défaut : utf-8).
        separator (str): Séparateur de colonnes (défaut : virgule).

    Example:
        >>> loader = CSVLoader()
        >>> df = loader.load("data/ventes_2025.csv")
        >>> print(df.shape)
    """

    def __init__(
        self,
        encoding: str = DATA_CONFIG["encoding"],
        separator: str = DATA_CONFIG["separator"],
    ) -> None:
        self.encoding = encoding
        self.separator = separator
        logger.info(
            "CSVLoader initialisé — encoding=%s, sep='%s'", encoding, separator
        )

    def load(self, source: str) -> pd.DataFrame:
        """Charge un fichier CSV et retourne un DataFrame Pandas.

        Parse automatiquement la colonne de dates définie dans DATA_CONFIG.
        Mesure et logue le temps de chargement pour le monitoring des performances.

        Args:
            source: Chemin absolu ou relatif vers le fichier CSV.

        Returns:
            DataFrame avec la colonne date parsée en datetime.

        Raises:
            FileNotFoundError: Si le fichier n'existe pas sur le système de fichiers.
            InvalidFormatError: Si l'extension n'est pas .csv ou si le fichier est vide.
            DataLoadError: Pour toute autre erreur inattendue de lecture.
        """
        path = Path(source)
        logger.info("Chargement du fichier : %s", path)
        start = time.perf_counter()

        if not path.exists():
            logger.error("Fichier introuvable : %s", path)
            raise FileNotFoundError(f"Fichier introuvable : {path}")

        if path.suffix.lower() != ".csv":
            raise InvalidFormatError(
                f"Format non supporté : '{path.suffix}' (attendu : .csv)"
            )

        try:
            df = pd.read_csv(
                path,
                encoding=self.encoding,
                sep=self.separator,
                parse_dates=[DATA_CONFIG["date_column"]],
            )
        except pd.errors.EmptyDataError as exc:
            raise InvalidFormatError(f"Fichier vide ou sans données : {path}") from exc
        except Exception as exc:
            raise DataLoadError(
                f"Erreur inattendue lors du chargement de {path} : {exc}"
            ) from exc

        elapsed = time.perf_counter() - start
        logger.info(
            "Fichier chargé en %.3fs — %d lignes × %d colonnes",
            elapsed, len(df), len(df.columns),
        )
        return df

    def load_multiple(self, sources: List[str]) -> pd.DataFrame:
        """Charge et concatène plusieurs fichiers CSV en un seul DataFrame.

        Les fichiers invalides sont ignorés (avec un warning) plutôt que
        de stopper l'ensemble du traitement (fail-soft strategy).

        Args:
            sources: Liste des chemins vers les fichiers CSV à charger.

        Returns:
            DataFrame fusionné, réindexé depuis 0.

        Raises:
            DataLoadError: Si aucune source valide n'a pu être chargée.
        """
        logger.info("Chargement de %d source(s)...", len(sources))
        frames: List[pd.DataFrame] = []

        for source in sources:
            try:
                frames.append(self.load(source))
            except DataLoadError as exc:
                logger.warning("Source ignorée (%s) : %s", source, exc)

        if not frames:
            raise DataLoadError(
                "Aucune source valide n'a pu être chargée parmi : "
                + str(sources)
            )

        combined = pd.concat(frames, ignore_index=True)
        logger.info("Fusion de %d fichier(s) réussie — %d lignes au total", len(frames), len(combined))
        return combined
