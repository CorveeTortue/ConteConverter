"""Tests du converter MD → PDF (app/converters/md_to_pdf.py)."""

from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.md_to_pdf import MdToPdfConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS: dict[str, object] = {}


@pytest.fixture
def markdown_simple(tmp_path: Path) -> Path:
    """Crée un .md avec titre, paragraphe et liste."""
    contenu = (
        "# Titre principal\n\n"
        "Un paragraphe d'introduction avec du texte.\n\n"
        "- premier élément\n"
        "- second élément\n"
    )
    fichier = tmp_path / "source.md"
    fichier.write_text(contenu, encoding="utf-8")
    return fichier


@pytest.fixture
def markdown_long(tmp_path: Path) -> Path:
    """Crée un .md assez long pour tenir sur au moins deux pages A4."""
    paragraphes = "\n\n".join(
        f"## Section {i}\n\nParagraphe {i} avec accents: été à Noël où ça coûte. "
        "Un peu de texte supplémentaire pour occuper de la place sur la page."
        for i in range(1, 60)
    )
    fichier = tmp_path / "source_long.md"
    fichier.write_text(paragraphes, encoding="utf-8")
    return fichier


def test_converter_decouvert_dans_le_registre() -> None:
    """Le converter est découvert par le registre, avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    labels = [c.label for c in registre.all()]
    assert "Markdown → PDF" in labels
    converter = registre.get("Markdown → PDF")
    assert converter.source_ext == "md"
    assert converter.target_ext == "pdf"


def test_produit_un_pdf_valide(markdown_simple: Path, tmp_path: Path) -> None:
    """Le fichier produit existe, a la signature PDF et au moins une page."""
    sortie = tmp_path / "resultat.pdf"

    MdToPdfConverter().convert(markdown_simple, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:5] == b"%PDF-"
    with fitz.open(sortie) as document:
        assert document.page_count >= 1


def test_pdf_multi_pages(markdown_long: Path, tmp_path: Path) -> None:
    """Un Markdown assez long produit un PDF d'au moins deux pages."""
    sortie = tmp_path / "resultat.pdf"

    MdToPdfConverter().convert(markdown_long, sortie, OPTIONS)

    with fitz.open(sortie) as document:
        assert document.page_count >= 2


def test_contenu_markdown_rendu_dans_le_pdf(markdown_simple: Path, tmp_path: Path) -> None:
    """Le titre et le paragraphe du Markdown source se retrouvent dans le PDF."""
    sortie = tmp_path / "resultat.pdf"

    MdToPdfConverter().convert(markdown_simple, sortie, OPTIONS)

    with fitz.open(sortie) as document:
        texte_complet = "".join(page.get_text() for page in document)
    assert "Titre principal" in texte_complet
    assert "introduction" in texte_complet


def test_accents_preserves_dans_le_pdf(tmp_path: Path) -> None:
    """Les accents français du Markdown source sont présents dans le texte extrait."""
    fichier = tmp_path / "accents.md"
    fichier.write_text(
        "# Résumé\n\nUn texte avec des accents: été, très, à, ça, où.\n",
        encoding="utf-8",
    )
    sortie = tmp_path / "resultat.pdf"

    MdToPdfConverter().convert(fichier, sortie, OPTIONS)

    with fitz.open(sortie) as document:
        texte_page = document[0].get_text()
    assert "Résumé" in texte_page or "été" in texte_page


def test_fichier_vide_leve_conversion_error(tmp_path: Path) -> None:
    """Un .md vide est un échec attendu, signalé proprement."""
    fichier = tmp_path / "vide.md"
    fichier.write_text("", encoding="utf-8")

    with pytest.raises(ConversionError, match="vide"):
        MdToPdfConverter().convert(fichier, tmp_path / "resultat.pdf", OPTIONS)


def test_progression_atteint_un(markdown_simple: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        MdToPdfConverter().convert(markdown_simple, tmp_path / "resultat.pdf", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    markdown_simple: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        MdToPdfConverter().convert(
            markdown_simple, tmp_path / "absent" / "resultat.pdf", OPTIONS
        )
