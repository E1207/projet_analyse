"""Module de génération de rapports HTML et PDF — Couche de visualisation.

Crée des rapports professionnels complets à partir des données analysées :
- Rapport HTML avec graphiques intégrés en base64 + Plotly interactif
- Rapport PDF avec ReportLab
"""

import base64
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import plotly.graph_objects as go

from config import EXPORT_CONFIG, setup_logging

logger = setup_logging(__name__)


class ReportGenerator:
    """Crée des rapports visuels complets en HTML et PDF.

    Applique la Dependency Injection : les chemins de sortie sont injectés
    au constructeur (facilite les tests et la configuration dynamique).

    Attributes:
        html_path (Path): Chemin du rapport HTML de sortie.
        pdf_path (Path): Chemin du rapport PDF de sortie.

    Example:
        >>> reporter = ReportGenerator()
        >>> html = reporter.generate_html_report(stats, aggregations, charts, figs)
    """

    def __init__(self, output_dir: Path = None) -> None:
        base = output_dir or EXPORT_CONFIG["html_report"].parent
        base.mkdir(parents=True, exist_ok=True)
        self.html_path = base / "rapport.html"
        self.pdf_path = base / "rapport.pdf"

    def _encode_image(self, img_path: Path) -> str:
        """Encode une image PNG en chaîne base64 pour intégration HTML inline.

        L'encodage base64 permet d'obtenir un rapport HTML autonome (self-contained)
        sans dépendance sur le système de fichiers local.

        Args:
            img_path: Chemin vers l'image PNG.

        Returns:
            Chaîne base64 prête pour un attribut src HTML.
        """
        with open(img_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def _df_to_html_table(self, df: pd.DataFrame) -> str:
        """Convertit un DataFrame en table HTML stylisée.

        Args:
            df: DataFrame à convertir.

        Returns:
            Chaîne HTML représentant la table.
        """
        return df.to_html(
            index=False,
            classes="data-table",
            border=0,
            float_format=lambda x: f"{x:,.2f}",
        )

    def generate_html_report(
        self,
        stats: Dict[str, Any],
        aggregations: Dict[str, pd.DataFrame],
        chart_paths: List[Path],
        plotly_figs: List[go.Figure],
    ) -> Path:
        """Génère un rapport HTML complet et autonome (self-contained).

        Intègre :
        - KPIs clés calculés depuis les agrégations
        - Graphiques PNG en base64 (pas de dépendance externe)
        - Figures Plotly interactives
        - Tables de données agrégées

        Args:
            stats: Dictionnaire de statistiques descriptives par colonne.
            aggregations: Dictionnaire de DataFrames agrégés.
            chart_paths: Liste des chemins vers les images PNG.
            plotly_figs: Liste des figures Plotly interactives.

        Returns:
            Chemin vers le fichier HTML généré.
        """
        logger.info("Génération du rapport HTML...")
        now = datetime.now().strftime("%d/%m/%Y à %H:%M:%S")

        # Calcul des KPIs depuis les agrégations
        by_cat = aggregations.get("by_category", pd.DataFrame())
        total_ca = float(by_cat["chiffre_affaires"].sum()) if not by_cat.empty else 0.0
        total_tx = int(by_cat["nb_transactions"].sum()) if not by_cat.empty else 0
        ca_stats = stats.get("chiffre_affaires", {})

        # Graphiques PNG → base64
        charts_html = ""
        for path in chart_paths:
            if path.exists():
                b64 = self._encode_image(path)
                title = path.stem.replace("_", " ").title()
                charts_html += (
                    f'<div class="chart-card">'
                    f'<img src="data:image/png;base64,{b64}" alt="{title}" class="chart-img"/>'
                    f'<p class="chart-title">{title}</p>'
                    f'</div>\n'
                )

        # Figures Plotly → HTML snippets
        plotly_html = ""
        for fig in plotly_figs:
            plotly_html += fig.to_html(full_html=False, include_plotlyjs="cdn") + "\n"

        # Tables de données
        tables = {
            "Ventes par Catégorie": aggregations.get("by_category", pd.DataFrame()),
            "Top Produits": aggregations.get("top_products", pd.DataFrame()),
            "Ventes par Ville": aggregations.get("by_city", pd.DataFrame()),
            "Évolution Mensuelle": aggregations.get("monthly", pd.DataFrame()),
            "Ventes par Canal": aggregations.get("by_source", pd.DataFrame()),
        }
        tables_html = ""
        for title, df in tables.items():
            if not df.empty:
                tables_html += f"""
                <div class="card">
                    <h2>{title}</h2>
                    {self._df_to_html_table(df)}
                </div>"""

        html_content = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Rapport d'Analyse des Ventes 2025</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', Tahoma, sans-serif; background: #f0f4f8; color: #2d3748; }}
  header {{ background: linear-gradient(135deg, #27ae60, #1a8a4a); color: white; padding: 32px 48px; }}
  header h1 {{ font-size: 1.9em; margin-bottom: 6px; }}
  header p {{ opacity: 0.88; font-size: 0.95em; }}
  main {{ max-width: 1280px; margin: 32px auto; padding: 0 24px; }}
  .card {{ background: white; border-radius: 10px; box-shadow: 0 2px 12px rgba(0,0,0,.07); padding: 28px; margin-bottom: 28px; }}
  h2 {{ color: #27ae60; font-size: 1.25em; border-bottom: 2px solid #e2f5ea; padding-bottom: 10px; margin-bottom: 20px; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 18px; }}
  .kpi {{ background: linear-gradient(135deg, #e8f8f0, #d5f2e3); border-left: 4px solid #27ae60; padding: 18px 20px; border-radius: 8px; }}
  .kpi-label {{ font-size: .8em; color: #555; text-transform: uppercase; letter-spacing: .6px; margin-bottom: 6px; }}
  .kpi-value {{ font-size: 1.7em; font-weight: 700; color: #1a8a4a; }}
  .charts-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(440px, 1fr)); gap: 22px; }}
  .chart-card {{ text-align: center; }}
  .chart-img {{ width: 100%; border-radius: 8px; border: 1px solid #e2e8f0; }}
  .chart-title {{ margin-top: 8px; font-size: .85em; color: #666; }}
  .data-table {{ width: 100%; border-collapse: collapse; font-size: .88em; }}
  .data-table th {{ background: #27ae60; color: white; padding: 10px 14px; text-align: left; font-weight: 600; }}
  .data-table td {{ padding: 9px 14px; border-bottom: 1px solid #edf2f7; }}
  .data-table tr:hover td {{ background: #f0faf5; }}
  footer {{ text-align: center; padding: 24px; color: #999; font-size: .82em; border-top: 1px solid #e2e8f0; margin-top: 16px; }}
</style>
</head>
<body>
<header>
  <h1>Rapport d'Analyse des Ventes 2025</h1>
  <p>Généré automatiquement le {now} | Plateforme d'Analyse de Données</p>
</header>
<main>

<div class="card">
  <h2>KPIs Principaux</h2>
  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-label">CA Total</div>
      <div class="kpi-value">{total_ca:,.2f} €</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Transactions</div>
      <div class="kpi-value">{total_tx:,}</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">CA Moyen / vente</div>
      <div class="kpi-value">{ca_stats.get('mean', 0):,.2f} €</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">CA Médian</div>
      <div class="kpi-value">{ca_stats.get('median', 0):,.2f} €</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">CA Max / vente</div>
      <div class="kpi-value">{ca_stats.get('max', 0):,.2f} €</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Écart-type</div>
      <div class="kpi-value">{ca_stats.get('std', 0):,.2f} €</div>
    </div>
  </div>
</div>

<div class="card">
  <h2>Graphiques Statiques</h2>
  <div class="charts-grid">
    {charts_html}
  </div>
</div>

<div class="card">
  <h2>Graphiques Interactifs</h2>
  {plotly_html}
</div>

{tables_html}

</main>
<footer>Projet Final — Plateforme d'Analyse de Données Temps Réel | Données ventes_2025.csv</footer>
</body>
</html>"""

        self.html_path.write_text(html_content, encoding="utf-8")
        logger.info("Rapport HTML généré : %s", self.html_path)
        return self.html_path

    def generate_pdf_report(
        self,
        stats: Dict[str, Any],
        aggregations: Dict[str, pd.DataFrame],
        chart_paths: List[Path],
    ) -> Path:
        """Génère un rapport PDF professionnel avec ReportLab.

        Structure du rapport : titre, statistiques descriptives,
        table top produits, graphiques intégrés.

        Args:
            stats: Statistiques descriptives.
            aggregations: DataFrames agrégés.
            chart_paths: Chemins vers les images PNG.

        Returns:
            Chemin vers le fichier PDF généré.

        Raises:
            ImportError: Si reportlab n'est pas installé.
        """
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            HRFlowable,
            Image,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )

        logger.info("Génération du rapport PDF...")
        GREEN = colors.HexColor("#27ae60")
        LIGHT_GREEN = colors.HexColor("#e8f8f0")

        doc = SimpleDocTemplate(
            str(self.pdf_path),
            pagesize=A4,
            topMargin=1.5 * cm,
            bottomMargin=1.5 * cm,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
        )
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "CustomTitle", parent=styles["Title"],
            textColor=GREEN, fontSize=20, spaceAfter=8,
        )
        h2_style = ParagraphStyle(
            "CustomH2", parent=styles["Heading2"],
            textColor=GREEN, fontSize=13, spaceBefore=12, spaceAfter=6,
        )
        normal_style = styles["Normal"]

        story = [
            Paragraph("Rapport d'Analyse des Ventes 2025", title_style),
            Paragraph(
                f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}",
                normal_style,
            ),
            HRFlowable(width="100%", color=GREEN, spaceAfter=10),
            Spacer(1, 0.3 * cm),
        ]

        # ── Statistiques descriptives ─────────────────────────────────────────
        ca_stats = stats.get("chiffre_affaires", {})
        if ca_stats:
            story.append(Paragraph("Statistiques du Chiffre d'Affaires", h2_style))
            labels = {
                "count": "Nombre de ventes",
                "mean": "Moyenne (€)",
                "median": "Médiane (€)",
                "std": "Écart-type (€)",
                "min": "Minimum (€)",
                "max": "Maximum (€)",
                "q1": "Q1 (€)",
                "q3": "Q3 (€)",
            }
            table_data = [["Indicateur", "Valeur"]] + [
                [labels.get(k, k), f"{v:,.2f}" if isinstance(v, float) else str(v)]
                for k, v in ca_stats.items()
                if k in labels
            ]
            t = Table(table_data, colWidths=[9 * cm, 7 * cm])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GREEN]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("PADDING", (0, 0), (-1, -1), 7),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ]))
            story += [t, Spacer(1, 0.5 * cm)]

        # ── Top produits ──────────────────────────────────────────────────────
        top_df = aggregations.get("top_products", pd.DataFrame())
        if not top_df.empty:
            story.append(Paragraph("Top Produits par CA", h2_style))
            rows = [["Produit", "CA Total (€)"]] + [
                [row["produit"], f"{row['ca_total']:,.2f}"]
                for _, row in top_df.iterrows()
            ]
            t2 = Table(rows, colWidths=[11 * cm, 5 * cm])
            t2.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_GREEN]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("PADDING", (0, 0), (-1, -1), 7),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ]))
            story += [t2, Spacer(1, 0.5 * cm)]

        # ── Graphiques ────────────────────────────────────────────────────────
        story.append(Paragraph("Visualisations", h2_style))
        for img_path in chart_paths:
            if img_path.exists():
                story.append(Image(str(img_path), width=16 * cm, height=9 * cm))
                story.append(Spacer(1, 0.4 * cm))

        doc.build(story)
        logger.info("Rapport PDF généré : %s", self.pdf_path)
        return self.pdf_path
