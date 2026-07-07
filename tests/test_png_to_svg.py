"""Tests du converter PNG → SVG (app/converters/png_to_svg.py)."""

import base64
import re
from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.png_to_svg import SIGNATURE_PNG, PngToSvgConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry


def _creer_png(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int]) -> Path:
    """Crée un PNG de test uni de la taille et de la couleur données."""
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, largeur, hauteur))
    pixmap.set_rect(pixmap.irect, couleur)
    pixmap.save(chemin)
    return chemin


def test_svg_contient_les_bonnes_dimensions(tmp_path: Path) -> None:
    """Le SVG produit déclare la largeur, la hauteur et le viewBox du PNG source."""
    image = _creer_png(tmp_path / "source.png", 40, 30, (255, 0, 0))
    sortie = tmp_path / "resultat.svg"

    PngToSvgConverter().convert(image, sortie, {})

    contenu = sortie.read_text(encoding="utf-8")
    assert 'width="40"' in contenu
    assert 'height="30"' in contenu
    assert 'viewBox="0 0 40 30"' in contenu


def test_svg_embarque_le_png_source_intact(tmp_path: Path) -> None:
    """Le PNG source est embarqué en base64, décodable en octets identiques à l'original."""
    image = _creer_png(tmp_path / "source.png", 20, 15, (0, 255, 0))
    sortie = tmp_path / "resultat.svg"

    PngToSvgConverter().convert(image, sortie, {})

    contenu = sortie.read_text(encoding="utf-8")
    assert "data:image/png;base64," in contenu
    assert "<image" in contenu

    correspondance = re.search(r"base64,([^\"]+)\"", contenu)
    assert correspondance is not None
    octets_decodes = base64.b64decode(correspondance.group(1))
    assert octets_decodes == image.read_bytes()


def test_signature_invalide_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .png dont la signature n'est pas PNG est un échec attendu."""
    fichier = tmp_path / "invalide.png"
    fichier.write_bytes(b"pas un png du tout, mais assez long pour depasser 24 octets....")

    with pytest.raises(ConversionError):
        PngToSvgConverter().convert(fichier, tmp_path / "resultat.svg", {})


def test_fichier_trop_court_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .png avec la bonne signature mais trop court pour l'en-tête IHDR échoue."""
    fichier = tmp_path / "tronque.png"
    fichier.write_bytes(SIGNATURE_PNG)

    with pytest.raises(ConversionError):
        PngToSvgConverter().convert(fichier, tmp_path / "resultat.svg", {})


def test_converter_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    labels = [c.label for c in registre.all()]
    assert "PNG → SVG" in labels

    converter = registre.get("PNG → SVG")
    assert converter.source_ext == "png"
    assert converter.target_ext == "svg"


def test_progression_atteint_un(tmp_path: Path) -> None:
    """La progression émise (unique, PNG → SVG n'a qu'une seule sortie) vaut 1.0."""
    image = _creer_png(tmp_path / "source.png", 10, 10, (0, 0, 255))
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        PngToSvgConverter().convert(image, tmp_path / "resultat.svg", {})
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
