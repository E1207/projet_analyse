"""Module de validation des données — Couche d'entrée des données.

Valide la qualité des données avant traitement :
types, valeurs manquantes, doublons, règles métier.
"""

from typing import Any, Dict, List

import pandas as pd

from config import DATA_CONFIG, setup_logging

logger = setup_logging(__name__)


# ── Exceptions personnalisées ─────────────────────────────────────────────────


class ValidationError(Exception):
    """Erreur levée lors d'un échec de validation bloquant."""


# ── Résultat de validation ────────────────────────────────────────────────────


class ValidationResult:
    """Encapsule le résultat d'une validation avec erreurs, warnings et statistiques.

    Attributes:
        is_valid (bool): True si aucune erreur bloquante n'a été détectée.
        errors (list): Liste des erreurs bloquantes.
        warnings (list): Liste des avertissements non bloquants.
        stats (dict): Statistiques descriptives sur les données validées.

    Example:
        >>> result = ValidationResult()
        >>> result.add_warning("5 valeurs manquantes dans 'quantite'")
        >>> result.is_valid
        True
    """

    def __init__(self) -> None:
        self.is_valid: bool = True
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.stats: Dict[str, Any] = {}

    def add_error(self, message: str) -> None:
        """Enregistre une erreur bloquante et invalide le résultat.

        Args:
            message: Description de l'erreur.
        """
        self.errors.append(message)
        self.is_valid = False

    def add_warning(self, message: str) -> None:
        """Enregistre un avertissement non bloquant.

        Args:
            message: Description de l'avertissement.
        """
        self.warnings.append(message)

    def __repr__(self) -> str:
        return (
            f"ValidationResult(valid={self.is_valid}, "
            f"errors={len(self.errors)}, warnings={len(self.warnings)})"
        )


# ── Validateur principal ──────────────────────────────────────────────────────


class DataValidator:
    """Valide la qualité des données : colonnes, types, manquants, doublons, règles métier.

    Chaque vérification est isolée dans une méthode privée (SRP),
    facilitant les tests unitaires et l'extension future.

    Attributes:
        required_columns (list): Colonnes obligatoires dans le DataFrame.
        numeric_columns (list): Colonnes devant contenir des valeurs numériques.

    Example:
        >>> validator = DataValidator()
        >>> result = validator.validate(df)
        >>> if not result.is_valid:
        ...     for error in result.errors:
        ...         print(error)
    """

    def __init__(
        self,
        required_columns: List[str] = None,
        numeric_columns: List[str] = None,
    ) -> None:
        self.required_columns = required_columns or DATA_CONFIG["required_columns"]
        self.numeric_columns = numeric_columns or DATA_CONFIG["numeric_columns"]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        """Effectue une validation complète du DataFrame.

        Exécute séquentiellement : vérification des colonnes, valeurs manquantes,
        doublons, types de données et règles métier.

        Args:
            df: DataFrame à valider.

        Returns:
            ValidationResult détaillant toutes les anomalies détectées.
        """
        result = ValidationResult()
        logger.info("Début de la validation — %d lignes × %d colonnes", len(df), len(df.columns))

        self._check_columns(df, result)
        self._check_missing_values(df, result)
        self._check_duplicates(df, result)
        self._check_data_types(df, result)
        self._check_business_rules(df, result)

        result.stats["total_rows"] = len(df)
        result.stats["total_columns"] = len(df.columns)

        if result.is_valid:
            logger.info("Validation réussie : %s", result)
        else:
            logger.warning(
                "Validation terminée avec %d erreur(s) et %d warning(s)",
                len(result.errors), len(result.warnings),
            )
        return result

    # ── Vérifications privées ─────────────────────────────────────────────────

    def _check_columns(self, df: pd.DataFrame, result: ValidationResult) -> None:
        """Vérifie la présence de toutes les colonnes requises."""
        missing = [c for c in self.required_columns if c not in df.columns]
        if missing:
            result.add_error(f"Colonnes manquantes : {missing}")
            logger.error("Colonnes manquantes : %s", missing)
        else:
            logger.debug("Toutes les colonnes requises sont présentes.")

    def _check_missing_values(self, df: pd.DataFrame, result: ValidationResult) -> None:
        """Détecte et rapporte les valeurs manquantes par colonne."""
        missing_counts = df.isnull().sum()
        cols_with_missing = missing_counts[missing_counts > 0]
        if not cols_with_missing.empty:
            for col, count in cols_with_missing.items():
                pct = count / len(df) * 100
                result.add_warning(
                    f"Valeurs manquantes dans '{col}' : {count} ({pct:.1f}%)"
                )
            result.stats["missing_values"] = cols_with_missing.to_dict()

    def _check_duplicates(self, df: pd.DataFrame, result: ValidationResult) -> None:
        """Détecte les lignes entièrement dupliquées."""
        n_dup = int(df.duplicated().sum())
        if n_dup > 0:
            result.add_warning(f"Doublons détectés : {n_dup} ligne(s) dupliquée(s)")
            result.stats["duplicates"] = n_dup

    def _check_data_types(self, df: pd.DataFrame, result: ValidationResult) -> None:
        """Vérifie que les colonnes numériques ne contiennent pas de valeurs non numériques."""
        for col in self.numeric_columns:
            if col not in df.columns:
                continue
            non_numeric = pd.to_numeric(df[col], errors="coerce").isna() & df[col].notna()
            if non_numeric.any():
                result.add_error(
                    f"Valeurs non numériques détectées dans la colonne '{col}'"
                )

    def _check_business_rules(self, df: pd.DataFrame, result: ValidationResult) -> None:
        """Applique les règles métier : prix et quantités doivent être positifs."""
        if "prix" in df.columns:
            neg_prices = int((pd.to_numeric(df["prix"], errors="coerce") < 0).sum())
            if neg_prices > 0:
                result.add_error(f"Prix négatifs détectés : {neg_prices} ligne(s)")

        if "quantite" in df.columns:
            numeric_qty = pd.to_numeric(df["quantite"], errors="coerce").dropna()
            neg_qty = int((numeric_qty < 0).sum())
            if neg_qty > 0:
                result.add_error(f"Quantités négatives détectées : {neg_qty} ligne(s)")
