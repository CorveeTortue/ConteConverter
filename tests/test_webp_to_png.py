"""Tests du converter WebP → PNG (app/converters/webp_to_png.py)."""

from pathlib import Path

import pytest
from PIL import Image

from app.converters.webp_to_png import WebpToPngConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}

#: Signature binaire d'un PNG.
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"


def _creer_webp(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int, int]) -> Path:
    """Crée un WebP de test uni, avec canal alpha, de la taille et couleur données."""
    image = Image.new("RGBA", (largeur, hauteur), couleur)
    image.save(chemin, "WEBP")
    return chemin


@pytest.fixture
def image_webp(tmp_path: Path) -> Path:
    """Crée un WebP RGBA uni de test."""
    return _creer_webp(tmp_path / "source.webp", 60, 40, (10, 20, 30, 128))


def test_aucune_option_supportee() -> None:
    """Ce converter n'expose aucune option."""
    assert WebpToPngConverter.supported_options == []


def test_produit_un_png_valide(image_webp: Path, tmp_path: Path) -> None:
    """Le fichier produit existe, a la signature PNG, se rouvre aux bonnes
    dimensions et conserve le canal alpha (invariant central de ce converter)."""
    sortie = tmp_path / "resultat.png"

    WebpToPngConverter().convert(image_webp, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:8] == SIGNATURE_PNG
    with Image.open(sortie) as resultat:
        assert resultat.size == (60, 40)
        assert resultat.mode == "RGBA"
        assert resultat.getpixel((0, 0))[3] == 128


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_webp: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        WebpToPngConverter().convert(
            image_webp, tmp_path / "inexistant" / "resultat.png", OPTIONS
        )


def test_webp_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .webp illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.webp"
    fichier.write_bytes(b"ceci n'est pas un WebP")

    with pytest.raises(ConversionError, match="illisible"):
        WebpToPngConverter().convert(fichier, tmp_path / "resultat.png", OPTIONS)


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("WebP → PNG")

    assert converter.source_ext == "webp"
    assert converter.target_ext == "png"


def test_progression_atteint_un(image_webp: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        WebpToPngConverter().convert(image_webp, tmp_path / "resultat.png", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
