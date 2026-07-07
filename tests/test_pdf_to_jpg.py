"""Tests du converter PDF → JPG (app/converters/pdf_to_jpg.py)."""

from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.pdf_to_jpg import PdfToJpgConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"dpi": 72, "qualite": 80}


@pytest.fixture
def pdf_deux_pages(tmp_path: Path) -> Path:
    """Crée un PDF de deux pages contenant un peu de texte."""
    fichier = tmp_path / "source.pdf"
    with fitz.open() as document:
        for numero in (1, 2):
            page = document.new_page()
            page.insert_text((72, 72), f"Page {numero}")
        document.save(fichier)
    return fichier


def test_produit_un_jpg_par_page(pdf_deux_pages: Path, tmp_path: Path) -> None:
    """Chaque page produit un JPG suffixé _pageN, non vide et au format JPEG."""
    sortie = tmp_path / "resultat.jpg"

    PdfToJpgConverter().convert(pdf_deux_pages, sortie, OPTIONS)

    pages = [tmp_path / "resultat_page1.jpg", tmp_path / "resultat_page2.jpg"]
    for page in pages:
        assert page.is_file()
        # Signature JPEG : les fichiers commencent par les octets FF D8.
        assert page.read_bytes()[:2] == b"\xff\xd8"
    assert not sortie.exists()


def test_progression_signale_chaque_page(pdf_deux_pages: Path, tmp_path: Path) -> None:
    """La progression est émise page par page jusqu'à 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        PdfToJpgConverter().convert(pdf_deux_pages, tmp_path / "resultat.jpg", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions == [0.5, 1.0]


def test_dpi_plus_eleve_produit_une_image_plus_grande(
    pdf_deux_pages: Path, tmp_path: Path
) -> None:
    """L'option dpi contrôle la résolution du rendu."""
    PdfToJpgConverter().convert(pdf_deux_pages, tmp_path / "basse.jpg", {"dpi": 72, "qualite": 80})
    PdfToJpgConverter().convert(pdf_deux_pages, tmp_path / "haute.jpg", {"dpi": 150, "qualite": 80})

    taille_basse = (tmp_path / "basse_page1.jpg").stat().st_size
    taille_haute = (tmp_path / "haute_page1.jpg").stat().st_size
    assert taille_haute > taille_basse


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    pdf_deux_pages: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        PdfToJpgConverter().convert(
            pdf_deux_pages, tmp_path / "inexistant" / "resultat.jpg", OPTIONS
        )


def test_pdf_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .pdf illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.pdf"
    fichier.write_bytes(b"ceci n'est pas un PDF")

    with pytest.raises(ConversionError, match="illisible"):
        PdfToJpgConverter().convert(fichier, tmp_path / "resultat.jpg", OPTIONS)
