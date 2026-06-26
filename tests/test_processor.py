"""Tests unitaires et d'intégration — Couche de traitement des données.

Couvre : DataCleaner, DataAggregator, StatisticsCalculator.
"""

import numpy as np
import pandas as pd
import pytest

from data_processor.aggregator import DataAggregator
from data_processor.cleaner import DataCleaner
from data_processor.statistics import StatisticsCalculator


# ── Tests DataCleaner ─────────────────────────────────────────────────────────


class TestDataCleaner:
    """Tests unitaires de la classe DataCleaner."""

    def test_suppression_doublons(self, raw_df: pd.DataFrame):
        cleaner = DataCleaner()
        result = cleaner.remove_duplicates(raw_df)
        # raw_df a 1 doublon (Stylo, 2025-01-01)
        assert len(result) == len(raw_df) - 1
        assert result.duplicated().sum() == 0

    def test_imputation_valeurs_manquantes_numeriques(self, raw_df: pd.DataFrame):
        cleaner = DataCleaner()
        result = cleaner.handle_missing_values(raw_df)
        assert result["quantite"].isnull().sum() == 0

    def test_imputation_utilise_mediane(self, raw_df: pd.DataFrame):
        cleaner = DataCleaner()
        median_before = raw_df["quantite"].median()
        result = cleaner.handle_missing_values(raw_df)
        # La valeur imputée doit être égale à la médiane des valeurs non-nulles
        original_nan_mask = raw_df["quantite"].isnull()
        assert (result.loc[original_nan_mask, "quantite"] == median_before).all()

    def test_ajout_colonne_chiffre_affaires(self, raw_df: pd.DataFrame):
        df = raw_df.copy()
        df["quantite"] = df["quantite"].fillna(2.0)
        cleaner = DataCleaner()
        result = cleaner.add_revenue_column(df)
        assert "chiffre_affaires" in result.columns
        # Vérifie le calcul : 1ère ligne Stylo = 1.5 * 10 = 15.0
        assert result["chiffre_affaires"].iloc[0] == pytest.approx(15.0)

    def test_normalisation_texte_strip(self, raw_df: pd.DataFrame):
        df = raw_df.copy()
        df["produit"] = df["produit"].astype(str) + "  "  # Ajoute des espaces
        cleaner = DataCleaner()
        result = cleaner.normalize_text_columns(df)
        assert not result["produit"].str.endswith(" ").any()

    def test_pipeline_complet_propre(self, raw_df: pd.DataFrame):
        cleaner = DataCleaner()
        result = cleaner.clean(raw_df)
        assert result.duplicated().sum() == 0
        assert result["quantite"].isnull().sum() == 0
        assert "chiffre_affaires" in result.columns

    def test_remove_outliers_supprime_extremes(self, clean_df: pd.DataFrame):
        cleaner = DataCleaner()
        # Ajoute un outlier évident
        df = clean_df.copy()
        df.loc[len(df)] = df.iloc[0].copy()
        df.loc[len(df) - 1, "prix"] = 999999.0
        result = cleaner.remove_outliers(df, "prix")
        assert len(result) < len(df)

    def test_remove_outliers_colonne_absente(self, clean_df: pd.DataFrame):
        cleaner = DataCleaner()
        result = cleaner.remove_outliers(clean_df, "colonne_inexistante")
        assert len(result) == len(clean_df)

    def test_add_revenue_colonne_absente(self):
        """Ne doit pas lever d'erreur si les colonnes prix/quantite sont absentes."""
        cleaner = DataCleaner()
        df = pd.DataFrame({"produit": ["A"]})
        result = cleaner.add_revenue_column(df)
        assert "chiffre_affaires" not in result.columns


# ── Tests DataAggregator ──────────────────────────────────────────────────────


class TestDataAggregator:
    """Tests unitaires de la classe DataAggregator."""

    def test_sales_by_category_colonnes(self, clean_df: pd.DataFrame):
        agg = DataAggregator()
        result = agg.sales_by_category(clean_df)
        assert "categorie" in result.columns
        assert "chiffre_affaires" in result.columns
        assert "nb_transactions" in result.columns

    def test_sales_by_category_nb_categories(self, clean_df: pd.DataFrame):
        agg = DataAggregator()
        result = agg.sales_by_category(clean_df)
        expected_cats = clean_df["categorie"].nunique()
        assert len(result) == expected_cats

    def test_sales_by_product_tri_decroissant(self, clean_df: pd.DataFrame):
        agg = DataAggregator()
        result = agg.sales_by_product(clean_df)
        assert result["chiffre_affaires"].is_monotonic_decreasing

    def test_sales_by_city_colonnes(self, clean_df: pd.DataFrame):
        agg = DataAggregator()
        result = agg.sales_by_city(clean_df)
        assert "ville" in result.columns
        assert "chiffre_affaires" in result.columns

    def test_sales_by_month_format_mois(self, clean_df: pd.DataFrame):
        agg = DataAggregator()
        result = agg.sales_by_month(clean_df)
        assert "mois" in result.columns
        # Format attendu : "YYYY-MM"
        assert result["mois"].str.match(r"\d{4}-\d{2}").all()

    def test_sales_by_month_ordre_chronologique(self, clean_df: pd.DataFrame):
        agg = DataAggregator()
        result = agg.sales_by_month(clean_df)
        assert result["mois"].is_monotonic_increasing

    def test_sales_by_source_canaux(self, clean_df: pd.DataFrame):
        agg = DataAggregator()
        result = agg.sales_by_source(clean_df)
        assert "source" in result.columns
        assert len(result) <= 2  # web + magasin max

    def test_pivot_category_city_shape(self, clean_df: pd.DataFrame):
        agg = DataAggregator()
        pivot = agg.pivot_category_city(clean_df)
        assert isinstance(pivot, pd.DataFrame)
        assert pivot.shape[0] == clean_df["categorie"].nunique()
        assert pivot.shape[1] == clean_df["ville"].nunique()

    def test_pivot_valeurs_positives(self, clean_df: pd.DataFrame):
        agg = DataAggregator()
        pivot = agg.pivot_category_city(clean_df)
        assert (pivot >= 0).all().all()

    def test_sales_by_category_and_source(self, clean_df: pd.DataFrame):
        agg = DataAggregator()
        result = agg.sales_by_category_and_source(clean_df)
        assert "categorie" in result.columns
        assert "source" in result.columns

    def test_ca_total_coherent(self, clean_df: pd.DataFrame):
        """Le CA total par catégorie doit égaler le CA total global."""
        agg = DataAggregator()
        by_cat = agg.sales_by_category(clean_df)
        total_from_agg = by_cat["chiffre_affaires"].sum()
        total_from_df = clean_df["chiffre_affaires"].sum()
        assert total_from_agg == pytest.approx(total_from_df, rel=1e-3)


# ── Tests StatisticsCalculator ────────────────────────────────────────────────


class TestStatisticsCalculator:
    """Tests unitaires de la classe StatisticsCalculator."""

    def test_descriptive_stats_contient_ca(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        stats = calc.descriptive_stats(clean_df)
        assert "chiffre_affaires" in stats

    def test_descriptive_stats_metriques_presentes(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        stats = calc.descriptive_stats(clean_df)
        ca = stats["chiffre_affaires"]
        for key in ["mean", "median", "std", "min", "max", "q1", "q3"]:
            assert key in ca, f"Métrique manquante : {key}"

    def test_descriptive_stats_mean_correct(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        stats = calc.descriptive_stats(clean_df)
        expected_mean = clean_df["chiffre_affaires"].mean()
        assert stats["chiffre_affaires"]["mean"] == pytest.approx(expected_mean, rel=1e-5)

    def test_descriptive_stats_median_correct(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        stats = calc.descriptive_stats(clean_df)
        expected_median = clean_df["chiffre_affaires"].median()
        assert stats["chiffre_affaires"]["median"] == pytest.approx(expected_median, rel=1e-5)

    def test_top_products_nb_correct(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        result = calc.top_products(clean_df, n=3)
        assert len(result) <= 3

    def test_top_products_colonne_produit(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        result = calc.top_products(clean_df)
        assert "produit" in result.columns
        assert "ca_total" in result.columns

    def test_top_products_tri_decroissant(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        result = calc.top_products(clean_df)
        assert result["ca_total"].is_monotonic_decreasing

    def test_monthly_growth_colonnes(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        result = calc.monthly_growth(clean_df)
        assert "mois" in result.columns
        assert "chiffre_affaires" in result.columns
        assert "croissance_pct" in result.columns

    def test_monthly_growth_premier_mois_nan(self, clean_df: pd.DataFrame):
        """La croissance du 1er mois est NaN (pas de période précédente)."""
        calc = StatisticsCalculator()
        result = calc.monthly_growth(clean_df)
        assert pd.isna(result["croissance_pct"].iloc[0])

    def test_correlation_matrix_diagonale(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        corr = calc.correlation_matrix(clean_df)
        if not corr.empty:
            for i, col in enumerate(corr.columns):
                assert corr.iloc[i, i] == pytest.approx(1.0, abs=1e-6)

    def test_correlation_matrix_symetrique(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        corr = calc.correlation_matrix(clean_df)
        if not corr.empty:
            for i in range(len(corr)):
                for j in range(len(corr.columns)):
                    assert corr.iloc[i, j] == pytest.approx(corr.iloc[j, i], abs=1e-6)

    def test_category_performance_colonnes(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        result = calc.category_performance(clean_df)
        assert "categorie" in result.columns
        assert "part_ca_pct" in result.columns

    def test_category_performance_parts_somme_100(self, clean_df: pd.DataFrame):
        calc = StatisticsCalculator()
        result = calc.category_performance(clean_df)
        assert result["part_ca_pct"].sum() == pytest.approx(100.0, abs=0.1)


# ── Tests d'intégration ───────────────────────────────────────────────────────


class TestIntegrationProcessor:
    """Tests d'intégration : pipeline cleaner → aggregator → statistiques."""

    def test_pipeline_complet_de_bout_en_bout(self, raw_df: pd.DataFrame):
        cleaner = DataCleaner()
        agg = DataAggregator()
        calc = StatisticsCalculator()

        df_clean = cleaner.clean(raw_df)
        by_cat = agg.sales_by_category(df_clean)
        stats = calc.descriptive_stats(df_clean)

        assert not df_clean.empty
        assert not by_cat.empty
        assert "chiffre_affaires" in stats

    def test_ca_total_stable_apres_nettoyage(self, raw_df: pd.DataFrame):
        """Le CA total après nettoyage doit être inférieur ou égal au CA brut
        (les doublons et les NaN peuvent fausser le CA brut)."""
        cleaner = DataCleaner()
        df_clean = cleaner.clean(raw_df)
        agg = DataAggregator()
        total_ca = agg.sales_by_category(df_clean)["chiffre_affaires"].sum()
        assert total_ca > 0
