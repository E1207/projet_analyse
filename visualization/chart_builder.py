"""Module de création de graphiques — Couche de visualisation.

Génère au moins 5 types de graphiques différents :
- Barres verticales (CA par catégorie)
- Camembert (répartition par canal)
- Courbe (évolution mensuelle)
- Barres horizontales (top produits)
- Heatmap (catégorie × ville)
- Graphiques interactifs Plotly (barres + courbe)

Utilise Matplotlib pour les exports PNG statiques
et Plotly pour les figures HTML interactives.
"""

import matplotlib
matplotlib.use("Agg")  # Backend non-interactif — génère des fichiers sans afficher de fenêtre

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from pathlib import Path

from config import EXPORT_CONFIG, setup_logging

logger = setup_logging(__name__)


class ChartBuilder:
    """Génère des graphiques variés en PNG (Matplotlib) et HTML interactif (Plotly).

    Applique le principe de Dependency Injection : le répertoire de sortie
    est injecté au constructeur, facilitant les tests unitaires.

    Attributes:
        output_dir (Path): Répertoire de destination des fichiers PNG.
        COLORS (list): Palette de couleurs cohérente pour tous les graphiques.

    Example:
        >>> builder = ChartBuilder()
        >>> path = builder.bar_chart_by_category(df_category)
    """

    COLORS = ["#2ecc71", "#3498db", "#e74c3c", "#f39c12", "#9b59b6", "#1abc9c", "#e67e22"]

    def __init__(self, output_dir: Path = None) -> None:
        self.output_dir = output_dir or EXPORT_CONFIG["charts_dir"]
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _save(self, fig: plt.Figure, filename: str) -> Path:
        """Sauvegarde une figure Matplotlib et ferme proprement la mémoire.

        Fermer la figure après sauvegarde libère la mémoire allouée par Matplotlib
        (important en traitement batch de nombreux graphiques).

        Args:
            fig: Figure Matplotlib à sauvegarder.
            filename: Nom du fichier PNG de sortie.

        Returns:
            Chemin absolu du fichier sauvegardé.
        """
        path = self.output_dir / filename
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)  # Libère la mémoire — évite les fuites sur traitements répétés
        logger.info("Graphique sauvegardé : %s", path)
        return path

    # ── Graphiques Matplotlib (PNG statiques) ─────────────────────────────────

    def bar_chart_by_category(self, df_agg: pd.DataFrame) -> Path:
        """Graphique en barres verticales : chiffre d'affaires par catégorie.

        Args:
            df_agg: DataFrame avec colonnes 'categorie' et 'chiffre_affaires'.

        Returns:
            Chemin vers le fichier PNG généré.
        """
        fig, ax = plt.subplots(figsize=(8, 5))
        colors = self.COLORS[:len(df_agg)]
        bars = ax.bar(df_agg["categorie"], df_agg["chiffre_affaires"], color=colors, edgecolor="white")

        ax.set_title("Chiffre d'affaires par catégorie", fontsize=14, fontweight="bold", pad=12)
        ax.set_xlabel("Catégorie", fontsize=11)
        ax.set_ylabel("CA (€)", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f} €"))
        ax.spines[["top", "right"]].set_visible(False)

        for bar in bars:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() * 1.01,
                f"{bar.get_height():,.0f} €",
                ha="center", va="bottom", fontsize=9, fontweight="bold",
            )
        plt.tight_layout()
        return self._save(fig, "ca_par_categorie.png")

    def pie_chart_by_source(self, df_agg: pd.DataFrame) -> Path:
        """Camembert : répartition du chiffre d'affaires par canal de vente.

        Args:
            df_agg: DataFrame avec colonnes 'source' et 'chiffre_affaires'.

        Returns:
            Chemin vers le fichier PNG généré.
        """
        fig, ax = plt.subplots(figsize=(7, 7))
        ax.pie(
            df_agg["chiffre_affaires"],
            labels=df_agg["source"],
            autopct="%1.1f%%",
            colors=self.COLORS[:len(df_agg)],
            startangle=90,
            wedgeprops={"edgecolor": "white", "linewidth": 2},
            textprops={"fontsize": 12},
        )
        ax.set_title(
            "Répartition du CA par canal de vente",
            fontsize=14, fontweight="bold", pad=16,
        )
        return self._save(fig, "repartition_canal.png")

    def line_chart_monthly(self, df_monthly: pd.DataFrame) -> Path:
        """Courbe de l'évolution mensuelle du chiffre d'affaires.

        Args:
            df_monthly: DataFrame avec colonnes 'mois' et 'chiffre_affaires'.

        Returns:
            Chemin vers le fichier PNG généré.
        """
        fig, ax = plt.subplots(figsize=(10, 5))
        x_idx = range(len(df_monthly))

        ax.plot(
            x_idx, df_monthly["chiffre_affaires"],
            marker="o", color=self.COLORS[0], linewidth=2.5, markersize=8, zorder=3,
        )
        ax.fill_between(x_idx, df_monthly["chiffre_affaires"], alpha=0.12, color=self.COLORS[0])

        ax.set_title("Évolution mensuelle du chiffre d'affaires", fontsize=14, fontweight="bold", pad=12)
        ax.set_xlabel("Mois", fontsize=11)
        ax.set_ylabel("CA (€)", fontsize=11)
        ax.set_xticks(list(x_idx))
        ax.set_xticklabels(df_monthly["mois"], rotation=45, ha="right")
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f} €"))
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.3)

        plt.tight_layout()
        return self._save(fig, "evolution_mensuelle.png")

    def horizontal_bar_top_products(self, df_top: pd.DataFrame) -> Path:
        """Barres horizontales : top produits par chiffre d'affaires.

        Args:
            df_top: DataFrame avec colonnes 'produit' et 'ca_total'.

        Returns:
            Chemin vers le fichier PNG généré.
        """
        fig, ax = plt.subplots(figsize=(9, 5))
        df_sorted = df_top.sort_values("ca_total")
        colors = self.COLORS[:len(df_sorted)]

        bars = ax.barh(df_sorted["produit"], df_sorted["ca_total"], color=colors, edgecolor="white")
        ax.set_title("Top produits par chiffre d'affaires", fontsize=14, fontweight="bold", pad=12)
        ax.set_xlabel("CA (€)", fontsize=11)
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f} €"))
        ax.spines[["top", "right"]].set_visible(False)

        for bar in bars:
            ax.text(
                bar.get_width() * 1.01, bar.get_y() + bar.get_height() / 2,
                f"{bar.get_width():,.0f} €",
                va="center", fontsize=9, fontweight="bold",
            )
        plt.tight_layout()
        return self._save(fig, "top_produits.png")

    def heatmap_city_category(self, pivot: pd.DataFrame) -> Path:
        """Heatmap des ventes : catégorie × ville.

        Utilise imshow() de Matplotlib pour une heatmap colorée permettant
        d'identifier visuellement les combinaisons les plus performantes.

        Args:
            pivot: DataFrame pivot avec catégories en index et villes en colonnes.

        Returns:
            Chemin vers le fichier PNG généré.
        """
        fig, ax = plt.subplots(figsize=(11, 4))
        data = pivot.values.astype(float)

        im = ax.imshow(data, cmap="YlGn", aspect="auto")
        ax.set_xticks(range(len(pivot.columns)))
        ax.set_xticklabels(pivot.columns, rotation=45, ha="right", fontsize=10)
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels(pivot.index, fontsize=10)
        ax.set_title("CA par catégorie et ville (€)", fontsize=14, fontweight="bold", pad=12)
        plt.colorbar(im, ax=ax, label="CA (€)")

        for i in range(len(pivot.index)):
            for j in range(len(pivot.columns)):
                ax.text(j, i, f"{data[i, j]:,.0f}", ha="center", va="center", fontsize=9)

        plt.tight_layout()
        return self._save(fig, "heatmap_categorie_ville.png")

    def stacked_bar_category_source(self, df_cross: pd.DataFrame) -> Path:
        """Barres empilées : CA par catégorie et canal de vente.

        Graphique supplémentaire montrant la décomposition des ventes
        par canal au sein de chaque catégorie.

        Args:
            df_cross: DataFrame avec colonnes 'categorie', 'source', 'chiffre_affaires'.

        Returns:
            Chemin vers le fichier PNG généré.
        """
        pivot = df_cross.pivot(index="categorie", columns="source", values="chiffre_affaires").fillna(0)
        fig, ax = plt.subplots(figsize=(8, 5))
        pivot.plot(kind="bar", ax=ax, color=self.COLORS[:len(pivot.columns)], edgecolor="white")

        ax.set_title("CA par catégorie et canal de vente", fontsize=14, fontweight="bold", pad=12)
        ax.set_xlabel("Catégorie", fontsize=11)
        ax.set_ylabel("CA (€)", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f} €"))
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(title="Canal")
        plt.xticks(rotation=0)
        plt.tight_layout()
        return self._save(fig, "ca_categorie_canal.png")

    # ── Graphiques Plotly (HTML interactifs) ──────────────────────────────────

    def interactive_bar_chart(self, df_agg: pd.DataFrame) -> go.Figure:
        """Graphique en barres interactif : CA par produit (Plotly).

        Args:
            df_agg: DataFrame avec colonnes 'produit' et 'chiffre_affaires'.

        Returns:
            Figure Plotly prête pour l'intégration HTML.
        """
        df_sorted = df_agg.sort_values("chiffre_affaires", ascending=True)
        fig = px.bar(
            df_sorted,
            x="chiffre_affaires",
            y="produit",
            orientation="h",
            title="Chiffre d'affaires par produit (interactif)",
            labels={"chiffre_affaires": "CA (€)", "produit": "Produit"},
            color="chiffre_affaires",
            color_continuous_scale="Greens",
        )
        fig.update_layout(showlegend=False, plot_bgcolor="white")
        return fig

    def interactive_line_chart(self, df_monthly: pd.DataFrame) -> go.Figure:
        """Courbe d'évolution mensuelle interactive avec Plotly.

        Args:
            df_monthly: DataFrame avec colonnes 'mois' et 'chiffre_affaires'.

        Returns:
            Figure Plotly prête pour l'intégration HTML.
        """
        fig = px.line(
            df_monthly,
            x="mois",
            y="chiffre_affaires",
            title="Évolution mensuelle du CA (interactif)",
            markers=True,
            labels={"mois": "Mois", "chiffre_affaires": "CA (€)"},
        )
        fig.update_traces(line_color="#2ecc71", marker_color="#27ae60")
        fig.update_layout(plot_bgcolor="white")
        return fig
