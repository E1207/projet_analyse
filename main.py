"""Point d'entrée principal — Plateforme d'Analyse de Données Temps Réel.

Orchestre le pipeline complet :
    1. Chargement CSV  →  2. Validation  →  3. Nettoyage
    4. Agrégations     →  5. Statistiques →  6. Visualisations
    7. Rapport HTML/PDF →  8. Export Excel

Usage :
    python main.py                          # Utilise data/ventes_2025.csv
    python main.py data/f1.csv data/f2.csv  # Sources multiples
"""

import sys
import time
from pathlib import Path

from config import DATA_DIR, EXPORT_CONFIG, setup_logging
from data_loader.csv_loader import CSVLoader, DataLoadError
from data_loader.data_validator import DataValidator
from data_processor.aggregator import DataAggregator
from data_processor.cleaner import DataCleaner
from data_processor.statistics import StatisticsCalculator
from visualization.chart_builder import ChartBuilder
from visualization.report_generator import ReportGenerator

logger = setup_logging("main")


# ── Export Excel ──────────────────────────────────────────────────────────────


def export_to_excel(aggregations: dict, stats: dict) -> Path:
    """Exporte les données agrégées et les statistiques vers un fichier Excel.

    Chaque agrégation est écrite dans un onglet séparé, facilitant
    l'exploration par les équipes non techniques.

    Args:
        aggregations: Dictionnaire {nom_onglet: DataFrame}.
        stats: Statistiques descriptives par colonne numérique.

    Returns:
        Chemin vers le fichier Excel généré.
    """
    import pandas as pd

    path = EXPORT_CONFIG["excel_file"]

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        # Onglets d'agrégation
        for sheet_name, df in aggregations.items():
            if isinstance(df, pd.DataFrame) and not df.empty:
                safe_name = sheet_name[:31]  # Excel limite les noms à 31 caractères
                df.to_excel(writer, sheet_name=safe_name, index=False)

        # Onglets statistiques
        for col, col_stats in stats.items():
            pd.DataFrame([col_stats]).to_excel(
                writer,
                sheet_name=f"stats_{col[:24]}",
                index=False,
            )

    logger.info("Export Excel généré : %s", path)
    return path


# ── Pipeline principal ────────────────────────────────────────────────────────


def run_pipeline(csv_paths: list) -> dict:
    """Exécute le pipeline complet d'analyse de données.

    Enchaîne les 8 étapes du pipeline en loggant chaque transition.
    Retourne un dictionnaire de résultats pour faciliter les tests d'intégration.

    Args:
        csv_paths: Liste des chemins vers les fichiers CSV source.

    Returns:
        Dictionnaire contenant les clés :
        - df_clean    : DataFrame nettoyé
        - aggregations: Dictionnaire de DataFrames agrégés
        - stats       : Statistiques descriptives
        - chart_paths : Liste des chemins PNG générés
        - html_path   : Chemin du rapport HTML
    """
    start_total = time.perf_counter()
    logger.info("=" * 60)
    logger.info("DÉMARRAGE DU PIPELINE D'ANALYSE")
    logger.info("Sources : %s", csv_paths)
    logger.info("=" * 60)

    # ── Étape 1 : Chargement ──────────────────────────────────────────────────
    logger.info("--- Étape 1/8 : Chargement des données ---")
    loader = CSVLoader()
    try:
        df_raw = loader.load_multiple(csv_paths)
    except DataLoadError as exc:
        logger.error("Chargement impossible — arrêt du pipeline : %s", exc)
        sys.exit(1)

    # ── Étape 2 : Validation ──────────────────────────────────────────────────
    logger.info("--- Étape 2/8 : Validation des données ---")
    validator = DataValidator()
    validation_result = validator.validate(df_raw)
    for warning in validation_result.warnings:
        logger.warning("[VALIDATION] %s", warning)
    for error in validation_result.errors:
        logger.error("[VALIDATION] %s", error)

    # ── Étape 3 : Nettoyage ───────────────────────────────────────────────────
    logger.info("--- Étape 3/8 : Nettoyage des données ---")
    cleaner = DataCleaner()
    df_clean = cleaner.clean(df_raw)

    # ── Étape 4 : Agrégations ─────────────────────────────────────────────────
    logger.info("--- Étape 4/8 : Calcul des agrégations ---")
    aggregator = DataAggregator()
    aggregations = {
        "by_category": aggregator.sales_by_category(df_clean),
        "by_product": aggregator.sales_by_product(df_clean),
        "by_city": aggregator.sales_by_city(df_clean),
        "monthly": aggregator.sales_by_month(df_clean),
        "by_source": aggregator.sales_by_source(df_clean),
        "cat_x_source": aggregator.sales_by_category_and_source(df_clean),
    }

    # ── Étape 5 : Statistiques ────────────────────────────────────────────────
    logger.info("--- Étape 5/8 : Calcul des statistiques ---")
    calc = StatisticsCalculator()
    stats = calc.descriptive_stats(df_clean)
    top_products = calc.top_products(df_clean, n=5)
    monthly_growth = calc.monthly_growth(df_clean)
    category_perf = calc.category_performance(df_clean)

    aggregations["top_products"] = top_products
    aggregations["monthly_growth"] = monthly_growth
    aggregations["category_perf"] = category_perf

    # ── Étape 6 : Visualisations ──────────────────────────────────────────────
    logger.info("--- Étape 6/8 : Génération des visualisations ---")
    builder = ChartBuilder()
    pivot = aggregator.pivot_category_city(df_clean)

    chart_paths = [
        builder.bar_chart_by_category(aggregations["by_category"]),
        builder.pie_chart_by_source(aggregations["by_source"]),
        builder.line_chart_monthly(aggregations["monthly"]),
        builder.horizontal_bar_top_products(top_products),
        builder.heatmap_city_category(pivot),
        builder.stacked_bar_category_source(aggregations["cat_x_source"]),
    ]
    logger.info("%d graphique(s) PNG généré(s).", len(chart_paths))

    plotly_figs = [
        builder.interactive_bar_chart(aggregations["by_product"]),
        builder.interactive_line_chart(aggregations["monthly"]),
    ]

    # ── Étape 7 : Rapports ────────────────────────────────────────────────────
    logger.info("--- Étape 7/8 : Génération des rapports ---")
    reporter = ReportGenerator()
    html_path = reporter.generate_html_report(stats, aggregations, chart_paths, plotly_figs)

    try:
        pdf_path = reporter.generate_pdf_report(stats, aggregations, chart_paths)
        logger.info("Rapport PDF : %s", pdf_path)
    except ImportError:
        logger.warning("reportlab non installé — rapport PDF ignoré.")
        pdf_path = None

    # ── Étape 8 : Export Excel ────────────────────────────────────────────────
    logger.info("--- Étape 8/8 : Export Excel ---")
    excel_path = export_to_excel(aggregations, stats)

    # ── Résumé ────────────────────────────────────────────────────────────────
    elapsed = time.perf_counter() - start_total
    logger.info("=" * 60)
    logger.info("PIPELINE TERMINÉ EN %.2f SECONDES", elapsed)
    logger.info("Rapport HTML  : %s", html_path)
    if pdf_path:
        logger.info("Rapport PDF   : %s", pdf_path)
    logger.info("Export Excel  : %s", excel_path)
    logger.info("Graphiques    : %s", EXPORT_CONFIG["charts_dir"])
    logger.info("=" * 60)

    return {
        "df_clean": df_clean,
        "aggregations": aggregations,
        "stats": stats,
        "chart_paths": chart_paths,
        "html_path": html_path,
    }


# ── Point d'entrée CLI ────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Sources par défaut : le CSV fourni dans data/
    default_sources = [str(DATA_DIR / "ventes_2025.csv")]

    # Surcharge possible via arguments en ligne de commande
    sources = sys.argv[1:] if len(sys.argv) > 1 else default_sources

    run_pipeline(sources)
