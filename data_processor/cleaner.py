"""Module de nettoyage des données — Couche de traitement.

Implémente le pipeline de nettoyage : suppression des doublons,
imputation des valeurs manquantes, détection des outliers,
calcul des colonnes dérivées et normalisation des textes.
"""

import numpy as np
import pandas as pd

from config import DATA_CONFIG, setup_logging

logger = setup_logging(__name__)


class DataCleaner:
    """Nettoyage avancé des données de ventes.

    Pipeline de nettoyage en plusieurs étapes respectant le principe
    de Single Responsibility : chaque méthode a une responsabilité unique
    et peut être appelée indépendamment ou via le pipeline complet.

    Attributes:
        outlier_threshold (float): Multiplicateur IQR pour la détection des outliers.
            Valeur standard : 1.5 (Tukey). Utiliser 3.0 pour un seuil plus permissif.

    Example:
        >>> cleaner = DataCleaner()
        >>> df_clean = cleaner.clean(df_raw)
    """

    def __init__(self, outlier_threshold: float = 1.5) -> None:
        self.outlier_threshold = outlier_threshold

    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """Exécute le pipeline de nettoyage complet dans l'ordre optimal.

        Ordre : doublons → manquants → colonne dérivée → normalisation texte.
        Le copy() initial garantit l'immuabilité du DataFrame source.

        Args:
            df: DataFrame brut issu du chargement.

        Returns:
            DataFrame nettoyé, prêt pour l'agrégation et les statistiques.
        """
        logger.info("Début du pipeline de nettoyage — %d lignes en entrée", len(df))
        df = df.copy()
        df = self.remove_duplicates(df)
        df = self.handle_missing_values(df)
        df = self.add_revenue_column(df)
        df = self.normalize_text_columns(df)
        logger.info("Nettoyage terminé — %d lignes en sortie", len(df))
        return df

    def remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Supprime les lignes entièrement dupliquées.

        Performance : drop_duplicates utilise l'implémentation C de Pandas,
        bien plus rapide qu'une itération Python sur de larges datasets.

        Args:
            df: DataFrame source.

        Returns:
            DataFrame sans doublons.
        """
        initial = len(df)
        df = df.drop_duplicates()
        removed = initial - len(df)
        if removed:
            logger.info("Doublons supprimés : %d ligne(s)", removed)
        else:
            logger.debug("Aucun doublon détecté.")
        return df

    def handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Impute les valeurs manquantes par des estimateurs robustes.

        Stratégie d'imputation :
        - Colonnes numériques  → médiane (robuste aux outliers contrairement à la moyenne)
        - Colonnes catégorielles → mode (valeur la plus fréquente)

        Args:
            df: DataFrame avec potentiellement des NaN.

        Returns:
            DataFrame sans valeurs manquantes.
        """
        for col in DATA_CONFIG["numeric_columns"]:
            if col in df.columns and df[col].isnull().any():
                median_val = df[col].median()
                df[col] = df[col].fillna(median_val)
                logger.debug(
                    "'%s' : %d valeur(s) manquante(s) imputée(s) par la médiane (%.2f)",
                    col, df[col].isnull().sum(), median_val,
                )

        for col in DATA_CONFIG["categorical_columns"]:
            if col in df.columns and df[col].isnull().any():
                mode_val = df[col].mode().iloc[0]
                df[col] = df[col].fillna(mode_val)
                logger.debug(
                    "'%s' : valeurs manquantes imputées par le mode ('%s')", col, mode_val
                )
        return df

    def remove_outliers(self, df: pd.DataFrame, column: str) -> pd.DataFrame:
        """Détecte et supprime les outliers d'une colonne numérique via la méthode IQR.

        La méthode IQR (Interquartile Range) est robuste car elle ne dépend pas
        de la distribution des données, contrairement au Z-score.

        Formule : lower = Q1 - k*IQR, upper = Q3 + k*IQR
        où k = outlier_threshold (défaut 1.5, standard de Tukey).

        Args:
            df: DataFrame source.
            column: Nom de la colonne numérique à traiter.

        Returns:
            DataFrame filtré, ou df inchangé si la colonne est absente.
        """
        if column not in df.columns:
            logger.warning("Colonne '%s' introuvable, suppression d'outliers ignorée.", column)
            return df

        q1 = df[column].quantile(0.25)
        q3 = df[column].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - self.outlier_threshold * iqr
        upper = q3 + self.outlier_threshold * iqr

        initial = len(df)
        df = df[(df[column] >= lower) & (df[column] <= upper)]
        removed = initial - len(df)
        if removed:
            logger.info(
                "Outliers supprimés dans '%s' : %d ligne(s) (IQR × %.1f)",
                column, removed, self.outlier_threshold,
            )
        return df

    def add_revenue_column(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcule et ajoute la colonne dérivée 'chiffre_affaires' = prix × quantité.

        Utilise la multiplication vectorisée NumPy (opération element-wise)
        pour des performances optimales sur de larges DataFrames.

        Args:
            df: DataFrame avec colonnes 'prix' et 'quantite'.

        Returns:
            DataFrame avec la colonne 'chiffre_affaires' ajoutée.
        """
        if "prix" in df.columns and "quantite" in df.columns:
            # Multiplication vectorisée — O(n) sans boucle Python
            df["chiffre_affaires"] = df["prix"].to_numpy() * df["quantite"].to_numpy()
            logger.debug("Colonne 'chiffre_affaires' calculée et ajoutée.")
        return df

    def normalize_text_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalise les colonnes texte : suppression des espaces parasites.

        Utilise les méthodes vectorisées Pandas str pour éviter les boucles Python.

        Args:
            df: DataFrame avec colonnes textuelles.

        Returns:
            DataFrame avec colonnes texte normalisées.
        """
        for col in DATA_CONFIG["categorical_columns"]:
            if col in df.columns and df[col].dtype == object:
                df[col] = df[col].str.strip()
        logger.debug("Normalisation des colonnes texte effectuée.")
        return df
