"""Tests du converter MD → HTML (app/converters/md_to_html.py)."""

from pathlib import Path

import pytest

from app.converters.md_to_html import MdToHtmlConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS: dict[str, object] = {}


@pytest.fixture
def markdown_simple(tmp_path: Path) -> Path:
    """Crée un .md avec titre, paragraphe et tableau."""
    contenu = (
        "# Titre principal\n\n"
        "Un paragraphe d'introduction avec du texte.\n\n"
        "| Col A | Col B |\n"
        "| --- | --- |\n"
        "| 1 | 2 |\n"
    )
    fichier = tmp_path / "source.md"
    fichier.write_text(contenu, encoding="utf-8")
    return fichier


def test_instanciation_et_attributs() -> None:
    """Le converter expose les bons attributs de base."""
    converter = MdToHtmlConverter()

    assert converter.source_ext == "md"
    assert converter.target_ext == "html"
    assert converter.label == "Markdown → HTML"
    assert converter.supported_options == []


def test_converter_decouvert_dans_le_registre() -> None:
    """Le converter est découvert par le registre, avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    labels = [c.label for c in registre.all()]
    assert "Markdown → HTML" in labels
    converter = registre.get("Markdown → HTML")
    assert converter.source_ext == "md"
    assert converter.target_ext == "html"


def test_produit_un_html_avec_titre_et_tableau(markdown_simple: Path, tmp_path: Path) -> None:
    """Le fichier produit existe, n'est pas vide, et contient le HTML attendu."""
    sortie = tmp_path / "resultat.html"

    MdToHtmlConverter().convert(markdown_simple, sortie, OPTIONS)

    assert sortie.is_file()
    contenu = sortie.read_text(encoding="utf-8")
    assert contenu.strip() != ""
    assert "<h1>Titre principal</h1>" in contenu
    assert "<table>" in contenu


def test_accents_preserves_et_meta_charset(tmp_path: Path) -> None:
    """Les accents FR sont lisibles en UTF-8 et le meta charset est présent."""
    fichier = tmp_path / "accents.md"
    fichier.write_text(
        "# Résumé\n\nUn texte avec des accents: éàçù.\n",
        encoding="utf-8",
    )
    sortie = tmp_path / "resultat.html"

    MdToHtmlConverter().convert(fichier, sortie, OPTIONS)

    contenu = sortie.read_text(encoding="utf-8")
    assert "éàçù" in contenu
    assert '<meta charset="utf-8">' in contenu


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    markdown_simple: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        MdToHtmlConverter().convert(
            markdown_simple, tmp_path / "absent" / "resultat.html", OPTIONS
        )


def test_fichier_vide_leve_conversion_error(tmp_path: Path) -> None:
    """Un .md vide est un échec attendu, signalé proprement (via lire_texte)."""
    fichier = tmp_path / "vide.md"
    fichier.write_text("", encoding="utf-8")

    with pytest.raises(ConversionError, match="vide"):
        MdToHtmlConverter().convert(fichier, tmp_path / "resultat.html", OPTIONS)


def test_progression_atteint_un(markdown_simple: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        MdToHtmlConverter().convert(markdown_simple, tmp_path / "resultat.html", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
