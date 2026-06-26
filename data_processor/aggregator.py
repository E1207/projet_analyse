"""Module d'agrégation des données — Couche de traitement.

Fournit des agrégations complexes avec groupby multiples et tableaux croisés.
Chaque méthode est autonome et peut être composée dans le pipeline principal.
"""

import pandas as pd

from config import setup_logging

logger = setup_logging(__name__)


class DataAggregator:
    """Effectue des agrégations complexes sur les données de ventes.

    Utilise exclusivement les opérations vectorisées Pandas/NumPy pour des
    performances optimales. Chaque groupby est compilé en C sous le capot.

    Example:
        >>> agg = DataAggregator()
        >>> by_cat = agg.sales_by_category(df_clean)
    """

    def sales_by_category(self, df: pd.DataFrame) -> pd.DataFrame:
        """Agrège les ventes par catégorie de produit.

        Calcule : CA total, quantité totale, nombre de transactions, prix moyen.

        Args:
            df: DataFrame nettoyé avec colonne 'chiffre_affaires'.

        Returns:
            DataFrame agrégé par catégorie, trié par CA décroissant.
        """
        result = (
            df.groupby("categorie", as_index=False)
            .agg(
                chiffre_affaires=("chiffre_affaires", "sum"),
                quantite_totale=("quantite", "sum"),
                nb_transactions=("produit", "count"),
                prix_moyen=("prix", "mean"),
            )
            .sort_values("chiffre_affaires", ascending=False)
            .round(2)
        )
        logger.info("Agrégation par catégorie : %d catégorie(s)", len(result))
        return result

    def sales_by_product(self, df: pd.DataFrame) -> pd.DataFrame:
        """Agrège les ventes par produit, triées par CA décroissant.

        Args:
            df: DataFrame nettoyé.

        Returns:
            DataFrame agrégé par produit.
        """
        result = (
            df.groupby("produit", as_index=False)
            .agg(
                chiffre_affaires=("chiffre_affaires", "sum"),
                quantite_totale=("quantite", "sum"),
                nb_transactions=("produit", "count"),
            )
            .sort_values("chiffre_affaires", ascending=False)
            .round(2)
        )
        logger.info("Agrégation par produit : %d produit(s)", len(result))
        return result

    def sales_by_city(self, df: pd.DataFrame) -> pd.DataFrame:
        """Agrège les ventes par ville, triées par CA décroissant.

        Args:
            df: DataFrame nettoyé.

        Returns:
            DataFrame agrégé par ville.
        """
        result = (
            df.groupby("ville", as_index=False)
            .agg(
                chiffre_affaires=("chiffre_affaires", "sum"),
                nb_transactions=("produit", "count"),
            )
            .sort_values("chiffre_affaires", ascending=False)
            .round(2)
        )
        logger.info("Agrégation par ville : %d ville(s)", len(result))
        return result

    def sales_by_month(self, df: pd.DataFrame) -> pd.DataFrame:
        """Agrège les ventes par mois (format YYYY-MM).

        Utilise dt.to_period pour une extraction de période robuste
        indépendante du jour exact dans le mois.

        Args:
            df: DataFrame avec colonne 'date' en datetime.

        Returns:
            DataFrame agrégé par mois, ordonné chronologiquement.
        """
        df = df.copy()
        df["mois"] = df["date"].dt.to_period("M").astype(str)
        result = (
            df.groupby("mois", as_index=False)
            .agg(
                chiffre_affaires=("chiffre_affaires", "sum"),
                quantite_totale=("quantite", "sum"),
                nb_transactions=("produit", "count"),
            )
            .sort_values("mois")
            .round(2)
        )
        logger.info("Agrégation mensuelle : %d mois", len(result))
        return result

    def sales_by_source(self, df: pd.DataFrame) -> pd.DataFrame:
        """Agrège les ventes par canal de distribution (web vs magasin).

        Args:
            df: DataFrame nettoyé.

        Returns:
            DataFrame agrégé par canal de vente.
        """
        result = (
            df.groupby("source", as_index=False)
            .agg(
                chiffre_affaires=("chiffre_affaires", "sum"),
                nb_transactions=("produit", "count"),
            )
            .round(2)
        )
        logger.info("Agrégation par canal : %d canal/canaux", len(result))
        return result

    def pivot_category_city(self, df: pd.DataFrame) -> pd.DataFrame:
        """Crée un tableau croisé dynamique catégorie × ville.

        Le pivot table permet d'identifier rapidement les combinaisons
        catégorie/ville les plus performantes.

        Args:
            df: DataFrame nettoyé.

        Returns:
            DataFrame pivot avec catégories en index et villes en colonnes.
        """
        pivot = pd.pivot_table(
            df,
            values="chiffre_affaires",
            index="categorie",
            columns="ville",
            aggfunc="sum",
            fill_value=0,
        ).round(2)
        logger.info(
            "Pivot catégorie × ville créé : %dx%d", pivot.shape[0], pivot.shape[1]
        )
        return pivot

    def sales_by_category_and_source(self, df: pd.DataFrame) -> pd.DataFrame:
        """Agrégation multi-niveaux : catégorie × canal de vente.

        Exemple de groupby multiple pour analyser les performances
        croisées entre catégories de produits et canaux de distribution.

        Args:
            df: DataFrame nettoyé.

        Returns:
            DataFrame avec index multi-niveaux (catégorie, source).
        """
        result = (
            df.groupby(["categorie", "source"], as_index=False)
            .agg(
                chiffre_affaires=("chiffre_affaires", "sum"),
                nb_transactions=("produit", "count"),
            )
            .round(2)
        )
        return result
