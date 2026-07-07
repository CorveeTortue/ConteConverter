"""Tests du converter PDF → DOCX (app/converters/pdf_to_docx.py)."""

from pathlib import Path

import docx
import fitz  # PyMuPDF
import pytest

from app.converters.pdf_to_docx import PdfToDocxConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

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


def test_produit_un_docx_valide(pdf_deux_pages: Path, tmp_path: Path) -> None:
    """Le .docx produit est non vide, au format ZIP et s'ouvre avec python-docx."""
    sortie = tmp_path / "resultat.docx"

    PdfToDocxConverter().convert(pdf_deux_pages, sortie, OPTIONS)

    assert sortie.is_file()
    contenu = sortie.read_bytes()
    assert len(contenu) > 0
    # Signature ZIP : un .docx est une archive ZIP.
    assert contenu[:2] == b"PK"

    document = docx.Document(str(sortie))
    texte = "\n".join(paragraphe.text for paragraphe in document.paragraphs)
    assert "Page" in texte


def test_pdf_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .pdf illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.pdf"
    fichier.write_bytes(b"ceci n'est pas un PDF")

    with pytest.raises(ConversionError, match="illisible"):
        PdfToDocxConverter().convert(fichier, tmp_path / "resultat.docx", OPTIONS)


def test_pdf_protege_leve_conversion_error(pdf_protege: Path, tmp_path: Path) -> None:
    """Un PDF protégé par mot de passe est un échec attendu."""
    with pytest.raises(ConversionError, match="protégé"):
        PdfToDocxConverter().convert(pdf_protege, tmp_path / "resultat.docx", OPTIONS)


def test_pdf_sans_texte_leve_conversion_error(pdf_sans_texte: Path, tmp_path: Path) -> None:
    """Un PDF sans texte extractible (scanné) n'est pas pris en charge."""
    with pytest.raises(ConversionError, match="[Ss]canné|texte"):
        PdfToDocxConverter().convert(pdf_sans_texte, tmp_path / "resultat.docx", OPTIONS)


def test_progression_atteint_un(pdf_deux_pages: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        PdfToDocxConverter().convert(pdf_deux_pages, tmp_path / "resultat.docx", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
