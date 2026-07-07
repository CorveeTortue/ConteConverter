"""Tests du converter PNG → JPEG (app/converters/png_to_jpeg.py)."""

from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.png_to_jpeg import PngToJpegConverter
from app.core.exceptions import ConversionError

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"qualite": 90}


def _creer_png(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int]) -> Path:
    """Crée un PNG de test uni de la taille et de la couleur données."""
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, largeur, hauteur))
    pixmap.set_rect(pixmap.irect, couleur)
    pixmap.save(chemin)
    return chemin


def _creer_png_avec_alpha(chemin: Path, largeur: int, hauteur: int) -> Path:
    """Crée un PNG rouge opaque avec un coin transparent (canal alpha)."""
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, largeur, hauteur), True)
    assert pixmap.alpha
    pixmap.set_rect(pixmap.irect, (255, 0, 0, 255))
    coin = fitz.IRect(0, 0, largeur // 2, hauteur // 2)
    pixmap.set_rect(coin, (0, 0, 0, 0))
    pixmap.save(chemin)
    return chemin


@pytest.fixture
def image_png(tmp_path: Path) -> Path:
    """Crée un PNG uni de test."""
    return _creer_png(tmp_path / "source.png", 60, 40, (10, 20, 30))


def test_produit_un_jpeg_valide(image_png: Path, tmp_path: Path) -> None:
    """Le fichier .jpeg produit existe et a la signature JPEG."""
    sortie = tmp_path / "resultat.jpeg"

    PngToJpegConverter().convert(image_png, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:2] == b"\xff\xd8"


def test_aplatissement_alpha_sur_fond_blanc(tmp_path: Path) -> None:
    """Une zone transparente du PNG source devient blanche dans le JPEG produit."""
    source = _creer_png_avec_alpha(tmp_path / "avec_alpha.png", 40, 40)
    sortie = tmp_path / "resultat.jpeg"

    PngToJpegConverter().convert(source, sortie, OPTIONS)

    pixmap_sortie = fitz.Pixmap(str(sortie))
    pixel_transparent = pixmap_sortie.pixel(2, 2)
    assert all(canal > 240 for canal in pixel_transparent[:3])


def test_png_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .png illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.png"
    fichier.write_bytes(b"ceci n'est pas un PNG")

    with pytest.raises(ConversionError, match="illisible"):
        PngToJpegConverter().convert(fichier, tmp_path / "resultat.jpeg", OPTIONS)
