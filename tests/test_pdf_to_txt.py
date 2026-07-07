"""Tests du converter PDF → TXT (app/converters/pdf_to_txt.py)."""

from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.pdf_to_txt import PdfToTxtConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

try:
    import rapidocr  # noqa: F401

    RAPIDOCR_DISPONIBLE = True
except ImportError:
    RAPIDOCR_DISPONIBLE = False

rapidocr_requis = pytest.mark.skipif(
    not RAPIDOCR_DISPONIBLE,
    reason="RapidOCR n'est pas installé (pip install \"rapidocr>=3\" onnxruntime).",
)

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}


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


@pytest.fixture
def pdf_protege(tmp_path: Path) -> Path:
    """Crée un PDF protégé par mot de passe."""
    fichier = tmp_path / "protege.pdf"
    with fitz.open() as document:
        document.new_page()
        document.save(
            fichier,
            encryption=fitz.PDF_ENCRYPT_AES_256,
            user_pw="secret",
            owner_pw="secret",
        )
    return fichier


@pytest.fixture
def pdf_sans_texte(tmp_path: Path) -> Path:
    """Crée un PDF d'une page vierge, sans texte extractible."""
    fichier = tmp_path / "vierge.pdf"
    with fitz.open() as document:
        document.new_page()
        document.save(fichier)
    return fichier


def test_produit_un_txt_valide(pdf_deux_pages: Path, tmp_path: Path) -> None:
    """Le .txt produit existe, est lisible en UTF-8 et contient le texte des deux pages."""
    sortie = tmp_path / "resultat.txt"

    PdfToTxtConverter().convert(pdf_deux_pages, sortie, OPTIONS)

    assert sortie.is_file()
    texte = sortie.read_text(encoding="utf-8")
    assert "Page 1" in texte
    assert "Page 2" in texte


def test_pdf_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .pdf illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.pdf"
    fichier.write_bytes(b"ceci n'est pas un PDF")

    with pytest.raises(ConversionError, match="illisible"):
        PdfToTxtConverter().convert(fichier, tmp_path / "resultat.txt", OPTIONS)


def test_pdf_protege_leve_conversion_error(pdf_protege: Path, tmp_path: Path) -> None:
    """Un PDF protégé par mot de passe est un échec attendu."""
    with pytest.raises(ConversionError, match="protégé"):
        PdfToTxtConverter().convert(pdf_protege, tmp_path / "resultat.txt", OPTIONS)


def test_pdf_sans_texte_leve_conversion_error(pdf_sans_texte: Path, tmp_path: Path) -> None:
    """Un PDF sans texte extractible passe par le repli OCR, qui ne détecte rien sur une page vierge."""
    with pytest.raises(ConversionError, match="[Dd]étecté|OCR"):
        PdfToTxtConverter().convert(pdf_sans_texte, tmp_path / "resultat.txt", OPTIONS)


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    pdf_deux_pages: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        PdfToTxtConverter().convert(
            pdf_deux_pages, tmp_path / "inexistant" / "resultat.txt", OPTIONS
        )


def test_progression_atteint_un(pdf_deux_pages: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        PdfToTxtConverter().convert(pdf_deux_pages, tmp_path / "resultat.txt", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0


@pytest.mark.ocr
@rapidocr_requis
def test_repli_ocr_reel_reconnait_le_mot(tmp_path: Path) -> None:
    """Test d'intégration : un PDF sans texte natif est reconnu via le repli OCR."""
    # Rend un mot en grande police sous forme d'image (texte « aplati »).
    with fitz.open() as document_source:
        page_source = document_source.new_page(width=600, height=200)
        page_source.insert_text((40, 120), "BONJOUR", fontsize=72)
        image_png = page_source.get_pixmap(dpi=200).tobytes("png")

    # Insère cette image dans un nouveau PDF, sur une page vierge : get_text()
    # y renverra une chaîne vide, ce qui doit déclencher le repli OCR.
    fichier_pdf = tmp_path / "scanne.pdf"
    with fitz.open() as document:
        page = document.new_page(width=600, height=200)
        page.insert_image(page.rect, stream=image_png)
        document.save(fichier_pdf)

    sortie = tmp_path / "resultat.txt"
    PdfToTxtConverter().convert(fichier_pdf, sortie, OPTIONS)

    assert "BONJOUR" in sortie.read_text(encoding="utf-8").upper()
