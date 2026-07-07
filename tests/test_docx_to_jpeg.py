"""Tests du converter DOCX → JPEG (app/converters/docx_to_jpeg.py)."""

from pathlib import Path

import pytest

from app.converters.docx_to_jpeg import DocxToJpegConverter
from app.core.exceptions import ConversionError

OPTIONS = {"dpi": 72, "qualite": 80}


def test_produit_un_jpeg_par_page(docx_multipage: Path, tmp_path: Path) -> None:
    """Chaque page produit un fichier .jpeg suffixé _pageN, à la signature JPEG."""
    sortie = tmp_path / "resultat.jpeg"

    DocxToJpegConverter().convert(docx_multipage, sortie, OPTIONS)

    page1 = tmp_path / "resultat_page1.jpeg"
    assert page1.is_file()
    assert page1.read_bytes()[:2] == b"\xff\xd8"
    assert (tmp_path / "resultat_page2.jpeg").is_file()
    assert not sortie.exists()


def test_docx_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un .docx illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.docx"
    fichier.write_bytes(b"ceci n'est pas un docx")

    with pytest.raises(ConversionError, match="illisible"):
        DocxToJpegConverter().convert(fichier, tmp_path / "resultat.jpeg", OPTIONS)
