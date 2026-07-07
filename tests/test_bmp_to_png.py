"""Tests du converter BMP → PNG (app/converters/bmp_to_png.py)."""

from pathlib import Path

import pytest
from PIL import Image

from app.converters.bmp_to_png import BmpToPngConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}

#: Signature binaire d'un PNG.
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"


def _creer_bmp(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int]) -> Path:
    """Crée un BMP de test uni, de la taille et couleur données."""
    image = Image.new("RGB", (largeur, hauteur), couleur)
    image.save(chemin, format="BMP")
    return chemin


@pytest.fixture
def image_bmp(tmp_path: Path) -> Path:
    """Crée un BMP RGB uni de test."""
    return _creer_bmp(tmp_path / "source.bmp", 60, 40, (10, 20, 30))


def test_aucune_option_supportee() -> None:
    """Ce converter n'expose aucune option."""
    assert BmpToPngConverter.supported_options == []


def test_produit_un_png_valide(image_bmp: Path, tmp_path: Path) -> None:
    """Le fichier produit existe, a la signature PNG, se rouvre aux bonnes
    dimensions et conserve la couleur du BMP source."""
    sortie = tmp_path / "resultat.png"

    BmpToPngConverter().convert(image_bmp, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.stat().st_size > 0
    assert sortie.read_bytes()[:8] == SIGNATURE_PNG
    with Image.open(sortie) as resultat:
        assert resultat.size == (60, 40)
        assert resultat.convert("RGB").getpixel((0, 0)) == (10, 20, 30)


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_bmp: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        BmpToPngConverter().convert(
            image_bmp, tmp_path / "inexistant" / "resultat.png", OPTIONS
        )


def test_bmp_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .bmp illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.bmp"
    fichier.write_bytes(b"ceci n'est pas un BMP")

    with pytest.raises(ConversionError, match="illisible"):
        BmpToPngConverter().convert(fichier, tmp_path / "resultat.png", OPTIONS)


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("BMP → PNG")

    assert converter.source_ext == "bmp"
    assert converter.target_ext == "png"


def test_progression_atteint_un(image_bmp: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        BmpToPngConverter().convert(image_bmp, tmp_path / "resultat.png", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
