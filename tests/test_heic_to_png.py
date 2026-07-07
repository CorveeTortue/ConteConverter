"""Tests du converter HEIC → PNG (app/converters/heic_to_png.py)."""

from pathlib import Path

import pytest
from PIL import Image
from pillow_heif import register_heif_opener

from app.converters.heic_to_png import HeicToPngConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}

#: Signature binaire d'un PNG.
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"

register_heif_opener()


def _creer_heic(
    chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int, int]
) -> Path:
    """Crée un HEIC de test uni, avec canal alpha, de la taille et couleur données."""
    image = Image.new("RGBA", (largeur, hauteur), couleur)
    image.save(chemin, format="HEIF")
    return chemin


@pytest.fixture
def image_heic(tmp_path: Path) -> Path:
    """Crée un HEIC RGBA uni de test (canal alpha semi-transparent)."""
    return _creer_heic(tmp_path / "source.heic", 60, 40, (10, 20, 30, 128))


def test_aucune_option_supportee() -> None:
    """Ce converter n'expose aucune option."""
    assert HeicToPngConverter.supported_options == []


def test_produit_un_png_valide(image_heic: Path, tmp_path: Path) -> None:
    """Le fichier produit existe, a la signature PNG, se rouvre aux bonnes
    dimensions et conserve le canal alpha (invariant central de ce converter)."""
    sortie = tmp_path / "resultat.png"

    HeicToPngConverter().convert(image_heic, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:8] == SIGNATURE_PNG
    with Image.open(sortie) as resultat:
        assert resultat.size == (60, 40)
        assert resultat.mode == "RGBA"
        assert resultat.getpixel((0, 0))[3] == 128


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_heic: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        HeicToPngConverter().convert(
            image_heic, tmp_path / "inexistant" / "resultat.png", OPTIONS
        )


def test_heic_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .heic illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.heic"
    fichier.write_bytes(b"ceci n'est pas un HEIC")

    with pytest.raises(ConversionError, match="illisible"):
        HeicToPngConverter().convert(fichier, tmp_path / "resultat.png", OPTIONS)


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("HEIC → PNG")

    assert converter.source_ext == "heic"
    assert converter.target_ext == "png"


def test_progression_atteint_un(image_heic: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        HeicToPngConverter().convert(image_heic, tmp_path / "resultat.png", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
