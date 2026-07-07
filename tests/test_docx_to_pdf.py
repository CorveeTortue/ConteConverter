"""Tests du converter DOCX → PDF (app/converters/docx_to_pdf.py)."""

from pathlib import Path

import pytest

from app.converters.docx_to_pdf import DocxToPdfConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

OPTIONS: dict[str, object] = {}


def test_produit_un_pdf_valide(docx_simple: Path, tmp_path: Path) -> None:
    """Le PDF produit existe et porte la signature %PDF."""
    sortie = tmp_path / "resultat.pdf"

    DocxToPdfConverter().convert(docx_simple, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:4] == b"%PDF"


def test_docx_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un .docx illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.docx"
    fichier.write_bytes(b"ceci n'est pas un docx")

    with pytest.raises(ConversionError, match="illisible"):
        DocxToPdfConverter().convert(fichier, tmp_path / "resultat.pdf", OPTIONS)


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    docx_simple: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        DocxToPdfConverter().convert(
            docx_simple, tmp_path / "inexistant" / "resultat.pdf", OPTIONS
        )


def test_progression_atteint_un(docx_simple: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        DocxToPdfConverter().convert(docx_simple, tmp_path / "resultat.pdf", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
