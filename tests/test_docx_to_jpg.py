"""Tests du converter DOCX → JPG (app/converters/docx_to_jpg.py)."""

from pathlib import Path

import pytest

from app.converters.docx_to_jpg import DocxToJpgConverter
from app.core.exceptions import ConversionError

OPTIONS = {"dpi": 72, "qualite": 80}


def test_produit_un_jpg_par_page(docx_multipage: Path, tmp_path: Path) -> None:
    """Chaque page produit un JPG suffixé _pageN, à la signature JPEG."""
    sortie = tmp_path / "resultat.jpg"

    DocxToJpgConverter().convert(docx_multipage, sortie, OPTIONS)

    page1 = tmp_path / "resultat_page1.jpg"
    assert page1.is_file()
    # Signature JPEG : octets FF D8.
    assert page1.read_bytes()[:2] == b"\xff\xd8"
    # Document multipage : au moins une 2e page produite.
    assert (tmp_path / "resultat_page2.jpg").is_file()
    # Le chemin brut (sans suffixe) n'est jamais écrit.
    assert not sortie.exists()


def test_dpi_plus_eleve_produit_une_image_plus_grande(
    docx_simple: Path, tmp_path: Path
) -> None:
    """L'option dpi contrôle la résolution du rendu."""
    DocxToJpgConverter().convert(docx_simple, tmp_path / "basse.jpg", {"dpi": 72, "qualite": 80})
    DocxToJpgConverter().convert(docx_simple, tmp_path / "haute.jpg", {"dpi": 150, "qualite": 80})

    taille_basse = (tmp_path / "basse_page1.jpg").stat().st_size
    taille_haute = (tmp_path / "haute_page1.jpg").stat().st_size
    assert taille_haute > taille_basse


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    docx_simple: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        DocxToJpgConverter().convert(
            docx_simple, tmp_path / "inexistant" / "resultat.jpg", OPTIONS
        )


def test_docx_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un .docx illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.docx"
    fichier.write_bytes(b"ceci n'est pas un docx")

    with pytest.raises(ConversionError, match="illisible"):
        DocxToJpgConverter().convert(fichier, tmp_path / "resultat.jpg", OPTIONS)
