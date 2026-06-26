# Plateforme d'Analyse de Données Temps Réel

> Projet Final — Architecture complète pour le traitement et la visualisation de données de ventes massives.

---

## Table des Matières

1. [Présentation](#présentation)
2. [Architecture](#architecture)
3. [Installation](#installation)
4. [Utilisation](#utilisation)
5. [Modules et Classes](#modules-et-classes)
6. [Patterns de Conception](#patterns-de-conception)
7. [Tests](#tests)
8. [Livrables générés](#livrables-générés)
9. [Guide de contribution](#guide-de-contribution)

---

## Présentation

Plateforme SaaS d'analyse de données de ventes multi-sources. Le système ingère des fichiers CSV, nettoie et transforme les données, calcule des statistiques avancées, génère des visualisations professionnelles et produit des rapports complets en HTML et PDF.

**Stack technique :**

| Domaine | Bibliothèque |
|---|---|
| Données | `pandas >= 2.0`, `numpy >= 1.24` |
| Visualisation | `matplotlib >= 3.7`, `plotly >= 5.15` |
| Export Excel | `openpyxl >= 3.1` |
| Export PDF | `reportlab >= 4.0` |
| Tests | `pytest >= 7.4`, `pytest-cov >= 4.1` |
| Logging | `logging` (stdlib) |

---

## Architecture

```
projet_analyse/
├── data_loader/           # Couche 1 : Entrée des données
│   ├── __init__.py
│   ├── csv_loader.py      # CSVLoader — Repository Pattern
│   └── data_validator.py  # DataValidator — validation qualité
│
├── data_processor/        # Couche 2 : Traitement
│   ├── __init__.py
│   ├── cleaner.py         # DataCleaner — nettoyage pipeline
│   ├── aggregator.py      # DataAggregator — groupby + pivots
│   └── statistics.py      # StatisticsCalculator — stats descriptives
│
├── visualization/         # Couche 3 : Visualisation
│   ├── __init__.py
│   ├── chart_builder.py   # ChartBuilder — 6 types de graphiques
│   └── report_generator.py# ReportGenerator — HTML + PDF
│
├── tests/                 # Tests (unitaires + intégration)
│   ├── conftest.py        # Fixtures partagées
│   ├── test_loader.py
│   ├── test_processor.py
│   └── test_visualization.py
│
├── data/
│   └── ventes_2025.csv    # Données source (Jan–Mai 2025)
│
├── output/                # Généré automatiquement
│   ├── charts/            # PNG des graphiques
│   ├── rapport.html       # Rapport interactif
│   ├── rapport.pdf        # Rapport imprimable
│   └── resultats.xlsx     # Données traitées
│
├── logs/
│   └── app.log            # Logs rotatifs (5 MB × 3 backups)
│
├── main.py                # Point d'entrée — pipeline complet
├── config.py              # Configuration centralisée
├── requirements.txt       # Dépendances Python
└── setup.cfg              # Configuration pytest + flake8
```

### Flux de données

```
CSV source(s)
    │
    ▼
CSVLoader.load_multiple()         [Repository Pattern]
    │
    ▼
DataValidator.validate()          [Rapport de qualité]
    │
    ▼
DataCleaner.clean()               [Doublons → Manquants → CA → Texte]
    │
    ├──► DataAggregator            [groupby × 6 axes]
    │
    ├──► StatisticsCalculator      [stats NumPy + tendances]
    │
    ├──► ChartBuilder              [6 PNG + 2 Plotly interactifs]
    │
    ├──► ReportGenerator           [HTML self-contained + PDF]
    │
    └──► ExcelWriter               [onglets par agrégation]
```

---

## Installation

### Prérequis

- Python 3.10+
- pip

### Étapes

```bash
# 1. Cloner / se placer dans le répertoire du projet
cd ~/projet_analyse

# 2. Créer un environnement virtuel (recommandé)
python3 -m venv .venv
source .venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt
```

---

## Utilisation

### Lancer le pipeline complet

```bash
# Depuis le répertoire racine du projet
python main.py
```

### Utiliser des fichiers CSV personnalisés

```bash
python main.py data/ventes_2025.csv data/ventes_2026.csv
```

### Résultats générés

Après exécution, les fichiers suivants sont créés dans `output/` :

| Fichier | Description |
|---|---|
| `rapport.html` | Rapport interactif avec KPIs, graphiques et tables |
| `rapport.pdf` | Rapport imprimable professionnel |
| `resultats.xlsx` | Données agrégées (9 onglets) + statistiques |
| `charts/*.png` | 6 graphiques PNG haute résolution (150 dpi) |

---

## Modules et Classes

### `data_loader/csv_loader.py`

#### `CSVLoader`
Charge les fichiers CSV avec gestion d'erreurs robuste. Implémente l'interface `DataRepository` (Repository Pattern).

```python
loader = CSVLoader()
df = loader.load("data/ventes_2025.csv")
df_multi = loader.load_multiple(["data/jan.csv", "data/feb.csv"])
```

**Exceptions :**
- `FileNotFoundError` — fichier introuvable
- `InvalidFormatError` — extension invalide ou fichier vide
- `DataLoadError` — erreur générique de chargement

---

### `data_loader/data_validator.py`

#### `DataValidator`
Valide la qualité des données avant traitement.

```python
validator = DataValidator()
result = validator.validate(df)
if not result.is_valid:
    for error in result.errors:
        print(f"ERREUR: {error}")
```

**Vérifications :** colonnes requises, valeurs manquantes, doublons, types numériques, règles métier (prix/quantités positifs).

---

### `data_processor/cleaner.py`

#### `DataCleaner`
Pipeline de nettoyage en 4 étapes.

```python
cleaner = DataCleaner(outlier_threshold=1.5)
df_clean = cleaner.clean(df_raw)
# Ou étape par étape :
df = cleaner.remove_duplicates(df)
df = cleaner.handle_missing_values(df)
df = cleaner.add_revenue_column(df)
df = cleaner.normalize_text_columns(df)
```

**Stratégie d'imputation :** médiane pour les numériques, mode pour les catégorielles.

---

### `data_processor/aggregator.py`

#### `DataAggregator`
Agrégations complexes vectorisées.

```python
agg = DataAggregator()
by_cat    = agg.sales_by_category(df_clean)
by_prod   = agg.sales_by_product(df_clean)
by_city   = agg.sales_by_city(df_clean)
monthly   = agg.sales_by_month(df_clean)
by_source = agg.sales_by_source(df_clean)
pivot     = agg.pivot_category_city(df_clean)
```

---

### `data_processor/statistics.py`

#### `StatisticsCalculator`
Statistiques descriptives et analyse des tendances.

```python
calc = StatisticsCalculator()
stats    = calc.descriptive_stats(df_clean)   # NumPy vectorisé
top5     = calc.top_products(df_clean, n=5)
growth   = calc.monthly_growth(df_clean)
corr     = calc.correlation_matrix(df_clean)
perf_cat = calc.category_performance(df_clean)
```

---

### `visualization/chart_builder.py`

#### `ChartBuilder`
Génère 6 types de graphiques PNG + 2 figures Plotly interactives.

```python
builder = ChartBuilder(output_dir=Path("output/charts"))
builder.bar_chart_by_category(by_cat)       # Barres verticales
builder.pie_chart_by_source(by_source)      # Camembert
builder.line_chart_monthly(monthly)         # Courbe temporelle
builder.horizontal_bar_top_products(top5)  # Barres horizontales
builder.heatmap_city_category(pivot)        # Heatmap
builder.stacked_bar_category_source(cross)  # Barres empilées
fig = builder.interactive_bar_chart(by_prod)
fig = builder.interactive_line_chart(monthly)
```

---

### `visualization/report_generator.py`

#### `ReportGenerator`
Génère les rapports HTML et PDF.

```python
reporter = ReportGenerator(output_dir=Path("output"))
html = reporter.generate_html_report(stats, aggregations, chart_paths, plotly_figs)
pdf  = reporter.generate_pdf_report(stats, aggregations, chart_paths)
```

---

## Patterns de Conception

### Repository Pattern
`DataRepository` (ABC) ← `CSVLoader` : découple la logique métier de la source de données. Pour remplacer CSV par une base de données, il suffit d'implémenter une nouvelle classe concrète.

### Factory Pattern
`ChartBuilder` et `ReportGenerator` encapsulent la création des objets de sortie (figures, documents), masquant la complexité Matplotlib/Plotly/ReportLab.

### Dependency Injection
`ChartBuilder(output_dir=...)` et `ReportGenerator(output_dir=...)` reçoivent leurs dépendances en paramètre, rendant les tests unitaires sans effets de bord.

### Pipeline Pattern
`DataCleaner.clean()` orchestre les étapes de nettoyage dans un ordre déterministe. Chaque étape est testable indépendamment.

---

## Tests

### Lancer les tests avec couverture

```bash
cd ~/projet_analyse
pytest
```

### Lancer sans couverture (plus rapide)

```bash
pytest --no-cov
```

### Résultats attendus

```
tests/test_loader.py         — 15+ tests (CSVLoader + DataValidator)
tests/test_processor.py      — 20+ tests (Cleaner + Aggregator + Statistics)
tests/test_visualization.py  — 15+ tests (ChartBuilder + ReportGenerator)
Couverture cible : ≥ 70%
```

---

## Livrables générés

| # | Livrable | Fichier/Dossier |
|---|---|---|
| 1 | Architecture modulaire | Structure du projet |
| 2 | Code documenté | Docstrings PEP 257 sur toutes les classes |
| 3 | Suite de tests | `tests/` — couverture ≥ 70% |
| 4 | Visualisations | `output/charts/` — 6 PNG + 2 Plotly |
| 5 | Données traitées | `output/resultats.xlsx` — 9 onglets |
| 6 | Documentation | Ce README + docstrings inline |

---

## Guide de contribution

### Standards de code

- **PEP 8** : lignes ≤ 100 caractères (vérifié par flake8)
- **Docstrings** : format Google/NumPy pour toutes les classes et méthodes publiques
- **DRY** : pas de code dupliqué — créer des méthodes privées si nécessaire
- **SOLID** : chaque classe a une responsabilité unique

### Ajouter un nouveau type de graphique

1. Ajouter une méthode dans `ChartBuilder` (ou `ReportGenerator` pour les rapports)
2. Écrire le test correspondant dans `tests/test_visualization.py`
3. L'appeler dans `main.py` si pertinent dans le pipeline

### Ajouter une source de données

1. Créer une nouvelle classe héritant de `DataRepository` dans `data_loader/`
2. Implémenter `load()` et `load_multiple()`
3. Écrire les tests dans `tests/test_loader.py`

### Workflow

```bash
# Vérifier la qualité du code
flake8 . --max-line-length=100

# Lancer les tests
pytest

# Exécuter le pipeline
python main.py
```
