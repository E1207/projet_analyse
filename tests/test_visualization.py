"""Tests unitaires et d'intégration — Couche de visualisation.

Couvre : ChartBuilder (6 types de graphiques), ReportGenerator (HTML + PDF).
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import pytest

from visualization.chart_builder import ChartBuilder
from visualization.report_generator import ReportGenerator


# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def chart_builder(tmp_path: Path) -> ChartBuilder:
    """ChartBuilder avec répertoire de sortie temporaire (Dependency Injection)."""
    return ChartBuilder(output_dir=tmp_path)


@pytest.fixture
def report_generator(tmp_path: Path) -> ReportGenerator:
    """ReportGenerator avec répertoire de sortie temporaire."""
    return ReportGenerator(output_dir=tmp_path)


@pytest.fixture
def df_category() -> pd.DataFrame:
    return pd.DataFrame({
        "categorie": ["Fournitures", "Electronique"],
        "chiffre_affaires": [1200.0, 4500.0],
        "quantite_totale": [150.0, 80.0],
        "nb_transactions": [25, 18],
        "prix_moyen": [8.0, 56.25],
    })


@pytest.fixture
def df_source() -> pd.DataFrame:
    return pd.DataFrame({
        "source": ["web", "magasin"],
        "chiffre_affaires": [3200.0, 2500.0],
        "nb_transactions": [30, 20],
    })


@pytest.fixture
def df_monthly() -> pd.DataFrame:
    return pd.DataFrame({
        "mois": ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05"],
        "chiffre_affaires": [1100.0, 1300.0, 1250.0, 1400.0, 1600.0],
        "quantite_totale": [60.0, 70.0, 65.0, 75.0, 80.0],
        "nb_transactions": [12, 14, 13, 15, 16],
    })


@pytest.fixture
def df_top_products() -> pd.DataFrame:
    return pd.DataFrame({
        "produit": ["Ecran", "Clavier", "Webcam", "Souris", "USB-C Hub"],
        "ca_total": [1400.0, 640.0, 360.0, 300.0, 270.0],
    })


@pytest.fixture
def df_pivot() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "bordeaux": [337.5, 270.0],
            "lille": [219.0, 600.0],
            "lyon": [142.5, 1230.0],
            "marseille": [0.0, 960.0],
            "paris": [432.0, 1440.0],
        },
        index=pd.Index(["Fournitures", "Electronique"], name="categorie"),
    )


@pytest.fixture
def df_cross() -> pd.DataFrame:
    return pd.DataFrame({
        "categorie": ["Electronique", "Electronique", "Fournitures", "Fournitures"],
        "source": ["magasin", "web", "magasin", "web"],
        "chiffre_affaires": [1800.0, 2700.0, 450.0, 750.0],
        "nb_transactions": [9, 13, 10, 15],
    })


@pytest.fixture
def sample_stats() -> dict:
    return {
        "chiffre_affaires": {
            "count": 95,
            "mean": 97.5,
            "median": 45.0,
            "std": 120.3,
            "min": 7.5,
            "max": 700.0,
            "q1": 22.5,
            "q3": 140.0,
            "skewness": 2.1,
        }
    }


# ── Tests ChartBuilder ────────────────────────────────────────────────────────


class TestChartBuilder:
    """Tests unitaires de la classe ChartBuilder."""

    def test_bar_chart_fichier_cree(self, chart_builder: ChartBuilder, df_category: pd.DataFrame):
        path = chart_builder.bar_chart_by_category(df_category)
        assert path.exists()
        assert path.suffix == ".png"

    def test_pie_chart_fichier_cree(self, chart_builder: ChartBuilder, df_source: pd.DataFrame):
        path = chart_builder.pie_chart_by_source(df_source)
        assert path.exists()
        assert path.suffix == ".png"

    def test_line_chart_fichier_cree(self, chart_builder: ChartBuilder, df_monthly: pd.DataFrame):
        path = chart_builder.line_chart_monthly(df_monthly)
        assert path.exists()
        assert path.suffix == ".png"

    def test_horizontal_bar_fichier_cree(
        self, chart_builder: ChartBuilder, df_top_products: pd.DataFrame
    ):
        path = chart_builder.horizontal_bar_top_products(df_top_products)
        assert path.exists()
        assert path.suffix == ".png"

    def test_heatmap_fichier_cree(self, chart_builder: ChartBuilder, df_pivot: pd.DataFrame):
        path = chart_builder.heatmap_city_category(df_pivot)
        assert path.exists()
        assert path.suffix == ".png"

    def test_stacked_bar_fichier_cree(self, chart_builder: ChartBuilder, df_cross: pd.DataFrame):
        path = chart_builder.stacked_bar_category_source(df_cross)
        assert path.exists()
        assert path.suffix == ".png"

    def test_interactive_bar_retourne_figure_plotly(
        self, chart_builder: ChartBuilder, df_category: pd.DataFrame
    ):
        df = df_category.rename(columns={"categorie": "produit"})
        fig = chart_builder.interactive_bar_chart(df)
        assert isinstance(fig, go.Figure)

    def test_interactive_line_retourne_figure_plotly(
        self, chart_builder: ChartBuilder, df_monthly: pd.DataFrame
    ):
        fig = chart_builder.interactive_line_chart(df_monthly)
        assert isinstance(fig, go.Figure)

    def test_output_dir_cree_automatiquement(self, tmp_path: Path):
        new_dir = tmp_path / "new_charts_dir"
        assert not new_dir.exists()
        builder = ChartBuilder(output_dir=new_dir)
        assert new_dir.exists()

    def test_fichiers_non_vides(self, chart_builder: ChartBuilder, df_category: pd.DataFrame):
        path = chart_builder.bar_chart_by_category(df_category)
        assert path.stat().st_size > 0


# ── Tests ReportGenerator ─────────────────────────────────────────────────────


class TestReportGenerator:
    """Tests unitaires de la classe ReportGenerator."""

    def test_html_fichier_cree(
        self,
        report_generator: ReportGenerator,
        sample_stats: dict,
        df_category: pd.DataFrame,
        df_top_products: pd.DataFrame,
        df_monthly: pd.DataFrame,
        df_source: pd.DataFrame,
        chart_builder: ChartBuilder,
    ):
        aggregations = {
            "by_category": df_category,
            "top_products": df_top_products,
            "monthly": df_monthly,
            "by_city": pd.DataFrame(),
            "by_source": df_source,
        }
        chart_paths = [
            chart_builder.bar_chart_by_category(df_category),
            chart_builder.pie_chart_by_source(df_source),
        ]
        plotly_figs = []
        path = report_generator.generate_html_report(
            sample_stats, aggregations, chart_paths, plotly_figs
        )
        assert path.exists()
        assert path.suffix == ".html"

    def test_html_contient_kpis(
        self,
        report_generator: ReportGenerator,
        sample_stats: dict,
        df_category: pd.DataFrame,
        df_source: pd.DataFrame,
        chart_builder: ChartBuilder,
    ):
        aggregations = {"by_category": df_category, "by_source": df_source}
        path = report_generator.generate_html_report(
            sample_stats, aggregations, [], []
        )
        content = path.read_text(encoding="utf-8")
        assert "CA Total" in content
        assert "Transactions" in content

    def test_html_est_valide_html(
        self,
        report_generator: ReportGenerator,
        sample_stats: dict,
    ):
        path = report_generator.generate_html_report(sample_stats, {}, [], [])
        content = path.read_text(encoding="utf-8")
        assert "<!DOCTYPE html>" in content
        assert "</html>" in content

    def test_pdf_fichier_cree(
        self,
        report_generator: ReportGenerator,
        sample_stats: dict,
        df_top_products: pd.DataFrame,
        chart_builder: ChartBuilder,
        df_category: pd.DataFrame,
        df_source: pd.DataFrame,
    ):
        try:
            aggregations = {"top_products": df_top_products}
            chart_paths = [chart_builder.bar_chart_by_category(df_category)]
            path = report_generator.generate_pdf_report(
                sample_stats, aggregations, chart_paths
            )
            assert path.exists()
            assert path.suffix == ".pdf"
            assert path.stat().st_size > 0
        except ImportError:
            pytest.skip("reportlab non installé")

    def test_output_dir_injecte(self, tmp_path: Path):
        rg = ReportGenerator(output_dir=tmp_path)
        assert rg.html_path.parent == tmp_path
        assert rg.pdf_path.parent == tmp_path


# ── Tests d'intégration ───────────────────────────────────────────────────────


class TestIntegrationVisualization:
    """Tests d'intégration : ChartBuilder + ReportGenerator."""

    def test_pipeline_visualisation_complet(
        self,
        clean_df: pd.DataFrame,
        tmp_path: Path,
    ):
        from data_processor.aggregator import DataAggregator
        from data_processor.statistics import StatisticsCalculator

        agg = DataAggregator()
        calc = StatisticsCalculator()
        builder = ChartBuilder(output_dir=tmp_path / "charts")
        reporter = ReportGenerator(output_dir=tmp_path / "reports")

        by_cat = agg.sales_by_category(clean_df)
        by_source = agg.sales_by_source(clean_df)
        monthly = agg.sales_by_month(clean_df)
        top_products = calc.top_products(clean_df)
        stats = calc.descriptive_stats(clean_df)

        chart_paths = [
            builder.bar_chart_by_category(by_cat),
            builder.pie_chart_by_source(by_source),
            builder.line_chart_monthly(monthly),
        ]

        aggregations = {
            "by_category": by_cat,
            "by_source": by_source,
            "monthly": monthly,
            "top_products": top_products,
        }

        html_path = reporter.generate_html_report(stats, aggregations, chart_paths, [])

        assert html_path.exists()
        assert all(p.exists() for p in chart_paths)
