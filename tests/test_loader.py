"""Tests unitaires et d'intégration — Couche de chargement des données.

Couvre : CSVLoader (load, load_multiple, erreurs) + DataValidator (toutes règles).
"""

from pathlib import Path

import pandas as pd
import pytest

from data_loader.csv_loader import (
    CSVLoader,
    DataLoadError,
    FileNotFoundError,
    InvalidFormatError,
)
from data_loader.data_validator import DataValidator, ValidationResult


# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def loader() -> CSVLoader:
    return CSVLoader()


@pytest.fixture
def validator() -> DataValidator:
    return DataValidator()


@pytest.fixture
def valid_csv(tmp_path: Path) -> Path:
    """CSV valide sans anomalie."""
    data = (
        "date,produit,categorie,prix,quantite,ville,source\n"
        "2025-01-01,Stylo,Fournitures,1.5,10,Paris,web\n"
        "2025-01-02,Souris,Electronique,25.0,2,Lyon,magasin\n"
        "2025-01-03,Clavier,Electronique,80.0,3,Marseille,web\n"
    )
    p = tmp_path / "valid.csv"
    p.write_text(data, encoding="utf-8")
    return p


@pytest.fixture
def csv_with_missing(tmp_path: Path) -> Path:
    """CSV avec valeurs manquantes dans 'quantite'."""
    data = (
        "date,produit,categorie,prix,quantite,ville,source\n"
        "2025-01-04,Cahier,Fournitures,3.0,,Lyon,web\n"
        "2025-01-05,Ecran,Electronique,350.0,1,Paris,web\n"
    )
    p = tmp_path / "missing.csv"
    p.write_text(data, encoding="utf-8")
    return p


@pytest.fixture
def csv_with_duplicates(tmp_path: Path) -> Path:
    """CSV avec une ligne dupliquée."""
    data = (
        "date,produit,categorie,prix,quantite,ville,source\n"
        "2025-01-15,Stylo,Fournitures,1.5,50,Bordeaux,web\n"
        "2025-01-15,Stylo,Fournitures,1.5,50,Bordeaux,web\n"
    )
    p = tmp_path / "duplicates.csv"
    p.write_text(data, encoding="utf-8")
    return p


@pytest.fixture
def csv_empty(tmp_path: Path) -> Path:
    """Fichier CSV vide."""
    p = tmp_path / "empty.csv"
    p.write_text("", encoding="utf-8")
    return p


# ── Tests CSVLoader ───────────────────────────────────────────────────────────


class TestCSVLoader:
    """Tests unitaires de la classe CSVLoader."""

    def test_load_retourne_dataframe(self, loader: CSVLoader, valid_csv: Path):
        df = loader.load(str(valid_csv))
        assert isinstance(df, pd.DataFrame)

    def test_load_nombre_lignes_correct(self, loader: CSVLoader, valid_csv: Path):
        df = loader.load(str(valid_csv))
        assert len(df) == 3

    def test_load_colonnes_correctes(self, loader: CSVLoader, valid_csv: Path):
        df = loader.load(str(valid_csv))
        expected = ["date", "produit", "categorie", "prix", "quantite", "ville", "source"]
        assert list(df.columns) == expected

    def test_load_date_parsee_en_datetime(self, loader: CSVLoader, valid_csv: Path):
        df = loader.load(str(valid_csv))
        assert pd.api.types.is_datetime64_any_dtype(df["date"])

    def test_load_fichier_introuvable(self, loader: CSVLoader):
        with pytest.raises(FileNotFoundError):
            loader.load("/tmp/fichier_qui_nexiste_pas_xyz.csv")

    def test_load_extension_invalide(self, loader: CSVLoader, tmp_path: Path):
        p = tmp_path / "data.xlsx"
        p.write_text("some data")
        with pytest.raises(InvalidFormatError):
            loader.load(str(p))

    def test_load_fichier_vide(self, loader: CSVLoader, csv_empty: Path):
        with pytest.raises(InvalidFormatError):
            loader.load(str(csv_empty))

    def test_load_multiple_fusionne_correctement(
        self, loader: CSVLoader, valid_csv: Path, csv_with_missing: Path
    ):
        df = loader.load_multiple([str(valid_csv), str(csv_with_missing)])
        assert len(df) == 5  # 3 + 2

    def test_load_multiple_ignore_source_invalide(
        self, loader: CSVLoader, valid_csv: Path
    ):
        df = loader.load_multiple([str(valid_csv), "/nonexistent.csv"])
        assert len(df) == 3

    def test_load_multiple_toutes_sources_invalides(self, loader: CSVLoader):
        with pytest.raises(DataLoadError):
            loader.load_multiple(["/nope1.csv", "/nope2.csv"])

    def test_load_multiple_reindex_depuis_zero(
        self, loader: CSVLoader, valid_csv: Path, csv_with_missing: Path
    ):
        df = loader.load_multiple([str(valid_csv), str(csv_with_missing)])
        assert df.index.tolist() == list(range(len(df)))


# ── Tests DataValidator ───────────────────────────────────────────────────────


class TestDataValidator:
    """Tests unitaires de la classe DataValidator."""

    def test_validation_df_valide(self, validator: DataValidator, loader: CSVLoader, valid_csv: Path):
        df = loader.load(str(valid_csv))
        result = validator.validate(df)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_detection_colonnes_manquantes(self, validator: DataValidator):
        df = pd.DataFrame({"date": [], "produit": []})
        result = validator.validate(df)
        assert result.is_valid is False
        assert any("Colonnes manquantes" in e for e in result.errors)

    def test_detection_valeurs_manquantes(
        self, validator: DataValidator, loader: CSVLoader, csv_with_missing: Path
    ):
        df = loader.load(str(csv_with_missing))
        result = validator.validate(df)
        assert any("manquantes" in w for w in result.warnings)

    def test_detection_doublons(
        self, validator: DataValidator, loader: CSVLoader, csv_with_duplicates: Path
    ):
        df = loader.load(str(csv_with_duplicates))
        result = validator.validate(df)
        assert any("Doublons" in w for w in result.warnings)
        assert result.stats.get("duplicates", 0) == 1

    def test_detection_prix_negatif(self, validator: DataValidator):
        df = pd.DataFrame({
            "date": pd.to_datetime(["2025-01-01"]),
            "produit": ["X"], "categorie": ["C"], "prix": [-10.0],
            "quantite": [1.0], "ville": ["Paris"], "source": ["web"],
        })
        result = validator.validate(df)
        assert result.is_valid is False
        assert any("négatifs" in e for e in result.errors)

    def test_detection_quantite_negative(self, validator: DataValidator):
        df = pd.DataFrame({
            "date": pd.to_datetime(["2025-01-01"]),
            "produit": ["X"], "categorie": ["C"], "prix": [10.0],
            "quantite": [-5.0], "ville": ["Paris"], "source": ["web"],
        })
        result = validator.validate(df)
        assert result.is_valid is False
        assert any("négatives" in e for e in result.errors)

    def test_stats_total_rows_renseigne(self, validator: DataValidator, loader: CSVLoader, valid_csv: Path):
        df = loader.load(str(valid_csv))
        result = validator.validate(df)
        assert result.stats["total_rows"] == 3

    def test_repr_validation_result(self):
        r = ValidationResult()
        assert "ValidationResult" in repr(r)
        assert "valid=True" in repr(r)

    def test_add_error_invalide_le_resultat(self):
        r = ValidationResult()
        assert r.is_valid is True
        r.add_error("Une erreur")
        assert r.is_valid is False
        assert len(r.errors) == 1

    def test_add_warning_ne_change_pas_is_valid(self):
        r = ValidationResult()
        r.add_warning("Un warning")
        assert r.is_valid is True
        assert len(r.warnings) == 1


# ── Tests d'intégration ───────────────────────────────────────────────────────


class TestIntegrationLoader:
    """Tests d'intégration : chargement + validation combinés."""

    def test_pipeline_charge_et_valide(self, valid_csv: Path):
        loader = CSVLoader()
        validator = DataValidator()
        df = loader.load(str(valid_csv))
        result = validator.validate(df)
        assert isinstance(df, pd.DataFrame)
        assert result.is_valid is True

    def test_pipeline_multi_sources_et_validation(self, valid_csv: Path, csv_with_missing: Path):
        loader = CSVLoader()
        validator = DataValidator()
        df = loader.load_multiple([str(valid_csv), str(csv_with_missing)])
        result = validator.validate(df)
        # Le DataFrame fusionné a des valeurs manquantes → warnings attendus
        assert len(result.warnings) >= 1
        assert len(df) == 5
