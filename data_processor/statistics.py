"""Module de calcul statistique — Couche de traitement.

Calcule des statistiques descriptives et analyse les tendances temporelles.
Utilise NumPy pour les calculs vectorisés sur les arrays bruts (plus rapide
que les méthodes Pandas sur de larges datasets).
"""

from typing import Any, Dict

import numpy as np
import pandas as pd

from config import setup_logging

logger = setup_logging(__name__)


class StatisticsCalculator:
    """Calcule des statistiques descriptives et analyse les tendances de ventes.

    Combine NumPy (performance) et Pandas (ergonomie) selon le cas d'usage :
    - NumPy arrays pour les calculs vectorisés sur colonnes numériques
    - Pandas pour les groupby et les opérations relationnelles

    Example:
        >>> calc = StatisticsCalculator()
        >>> stats = calc.descriptive_stats(df_clean)
        >>> print(stats["chiffre_affaires"]["mean"])
    """

    def descriptive_stats(self, df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
        """Calcule les statistiques descriptives pour toutes les colonnes numériques.

        Utilise np.ndarray pour les calculs (évite le overhead des Series Pandas
        sur de grandes séquences de valeurs).

        Métriques calculées : moyenne, médiane, écart-type, min, max, Q1, Q3, asymétrie.

        Args:
            df: DataFrame nettoyé contenant au moins les colonnes numériques.

        Returns:
            Dictionnaire {nom_colonne: {métrique: valeur}}.
        """
        logger.info("Calcul des statistiques descriptives...")
        numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
        summary: Dict[str, Dict[str, Any]] = {}

        for col in numeric_cols:
            # Conversion en ndarray NumPy — opérations C pures, sans overhead Python
            arr = df[col].dropna().to_numpy(dtype=float)
            if len(arr) == 0:
                continue

            summary[col] = {
                "count": int(len(arr)),
                "mean": float(np.mean(arr)),
                "median": float(np.median(arr)),
                "std": float(np.std(arr, ddof=1)),
                "min": float(np.min(arr)),
                "max": float(np.max(arr)),
                "q1": float(np.percentile(arr, 25)),
                "q3": float(np.percentile(arr, 75)),
                # Asymétrie calculée avec Pandas (formule de Fisher, corrigée par n)
                "skewness": float(pd.Series(arr).skew()),
            }

        logger.info("Statistiques calculées pour %d colonne(s) numérique(s).", len(summary))
        return summary

    def top_products(self, df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
        """Retourne les N produits avec le chiffre d'affaires le plus élevé.

        Args:
            df: DataFrame nettoyé avec colonne 'chiffre_affaires'.
            n: Nombre de produits à retourner (défaut : 5).

        Returns:
            DataFrame des top N produits, trié par CA décroissant.
        """
        result = (
            df.groupby("produit")["chiffre_affaires"]
            .sum()
            .nlargest(n)
            .reset_index()
            .rename(columns={"chiffre_affaires": "ca_total"})
        )
        logger.info("Top %d produits calculés.", n)
        return result

    def monthly_growth(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcule l'évolution mensuelle du CA et le taux de croissance.

        Utilise pct_change() Pandas qui applique la formule :
        croissance = (valeur_n - valeur_n-1) / valeur_n-1 × 100

        Args:
            df: DataFrame avec colonne 'date' en datetime.

        Returns:
            DataFrame avec colonnes : mois, chiffre_affaires, croissance_pct.
        """
        df = df.copy()
        df["mois"] = df["date"].dt.to_period("M").astype(str)
        monthly = (
            df.groupby("mois")["chiffre_affaires"]
            .sum()
            .reset_index()
            .sort_values("mois")
        )
        monthly["croissance_pct"] = monthly["chiffre_affaires"].pct_change() * 100
        monthly = monthly.round(2)
        logger.info("Évolution mensuelle calculée sur %d mois.", len(monthly))
        return monthly

    def correlation_matrix(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcule la matrice de corrélation entre colonnes numériques.

        Utilise np.corrcoef sur le tableau NumPy sous-jacent : plus rapide
        que pd.DataFrame.corr() pour les DataFrames de grande taille.

        Args:
            df: DataFrame avec colonnes numériques.

        Returns:
            DataFrame carré de corrélations (valeurs entre -1 et 1).
        """
        numeric_df = df.select_dtypes(include=np.number).dropna()
        if numeric_df.empty or numeric_df.shape[1] < 2:
            logger.warning("Pas assez de colonnes numériques pour la corrélation.")
            return pd.DataFrame()

        # np.corrcoef : calcul matriciel C, plus performant sur large datasets
        corr_matrix = np.corrcoef(numeric_df.values.T)
        result = pd.DataFrame(
            corr_matrix,
            index=numeric_df.columns,
            columns=numeric_df.columns,
        ).round(3)
        logger.info("Matrice de corrélation calculée (%dx%d).", *result.shape)
        return result

    def category_performance(self, df: pd.DataFrame) -> pd.DataFrame:
        """Analyse la performance de chaque catégorie avec part de marché.

        Args:
            df: DataFrame nettoyé avec colonnes 'categorie' et 'chiffre_affaires'.

        Returns:
            DataFrame avec : CA total, CA moyen, nb ventes, part du CA total (%).
        """
        total_ca = df["chiffre_affaires"].sum()
        result = (
            df.groupby("categorie", as_index=False)
            .agg(
                ca_total=("chiffre_affaires", "sum"),
                ca_moyen=("chiffre_affaires", "mean"),
                nb_ventes=("produit", "count"),
            )
        )
        result["part_ca_pct"] = (result["ca_total"] / total_ca * 100).round(2)
        result = result.round(2).sort_values("ca_total", ascending=False)
        return result
