"""Tests du converter JPEG → PNG (app/converters/jpeg_to_png.py)."""

from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.jpeg_to_png import JpegToPngConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}

#: Signature binaire d'un PNG.
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"


def _creer_jpeg(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int]) -> Path:
    """Crée un JPEG de test uni de la taille et de la couleur données."""
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, largeur, hauteur))
    pixmap.set_rect(pixmap.irect, couleur)
    pixmap.save(chemin)
    return chemin


@pytest.fixture
def image_jpeg(tmp_path: Path) -> Path:
    """Crée un JPEG uni de test."""
    return _creer_jpeg(tmp_path / "source.jpeg", 60, 40, (10, 20, 30))


def test_produit_un_png_valide(image_jpeg: Path, tmp_path: Path) -> None:
    """Le fichier produit existe et a la signature PNG."""
    sortie = tmp_path / "resultat.png"

    JpegToPngConverter().convert(image_jpeg, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:8] == SIGNATURE_PNG


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_jpeg: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        JpegToPngConverter().convert(
            image_jpeg, tmp_path / "inexistant" / "resultat.png", OPTIONS
        )


def test_jpeg_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .jpeg illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.jpeg"
    fichier.write_bytes(b"ceci n'est pas un JPEG")

    with pytest.raises(ConversionError, match="illisible"):
        JpegToPngConverter().convert(fichier, tmp_path / "resultat.png", OPTIONS)


def test_progression_atteint_un(image_jpeg: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        JpegToPngConverter().convert(image_jpeg, tmp_path / "resultat.png", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
