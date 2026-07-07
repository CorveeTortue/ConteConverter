"""Tests du converter TXT → PDF (app/converters/txt_to_pdf.py)."""

from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.txt_to_pdf import TxtToPdfConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS: dict[str, object] = {}


@pytest.fixture
def texte_long(tmp_path: Path) -> Path:
    """Crée un .txt assez long pour tenir sur au moins deux pages A4."""
    contenu = "\n".join(
        f"Ligne {i} avec accents: été à Noël où ça coûte." for i in range(1, 121)
    )
    fichier = tmp_path / "source.txt"
    fichier.write_text(contenu, encoding="utf-8")
    return fichier


def test_produit_un_pdf_valide(texte_long: Path, tmp_path: Path) -> None:
    """Le fichier produit existe et a la signature PDF."""
    sortie = tmp_path / "resultat.pdf"

    TxtToPdfConverter().convert(texte_long, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:5] == b"%PDF-"


def test_pdf_multi_pages(texte_long: Path, tmp_path: Path) -> None:
    """Un texte assez long produit un PDF d'au moins deux pages."""
    sortie = tmp_path / "resultat.pdf"

    TxtToPdfConverter().convert(texte_long, sortie, OPTIONS)

    with fitz.open(sortie) as document:
        assert document.page_count >= 2


def test_fichier_vide_leve_conversion_error(tmp_path: Path) -> None:
    """Un .txt vide est un échec attendu, signalé proprement."""
    fichier = tmp_path / "vide.txt"
    fichier.write_text("", encoding="utf-8")

    with pytest.raises(ConversionError, match="vide"):
        TxtToPdfConverter().convert(fichier, tmp_path / "resultat.pdf", OPTIONS)


def test_progression_atteint_un(texte_long: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        TxtToPdfConverter().convert(texte_long, tmp_path / "resultat.pdf", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    texte_long: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        TxtToPdfConverter().convert(
            texte_long, tmp_path / "inexistant" / "resultat.pdf", OPTIONS
        )


def test_accents_preserves_dans_le_pdf(texte_long: Path, tmp_path: Path) -> None:
    """Le texte du PDF produit est du vrai texte sélectionnable, accents inclus."""
    sortie = tmp_path / "resultat.pdf"

    TxtToPdfConverter().convert(texte_long, sortie, OPTIONS)

    with fitz.open(sortie) as document:
        texte_page = document[0].get_text()
    assert "été" in texte_page or "Noël" in texte_page
