"""Tests du converter GIF → PNG (app/converters/gif_to_png.py)."""

from pathlib import Path

import pytest
from PIL import Image

from app.converters.gif_to_png import GifToPngConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}

#: Signature binaire d'un PNG.
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"


def _creer_gif(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int]) -> Path:
    """Crée un GIF de test uni (une seule frame), de la taille et couleur données."""
    image = Image.new("RGB", (largeur, hauteur), couleur)
    image.save(chemin, format="GIF")
    return chemin


def _creer_gif_anime(
    chemin: Path,
    largeur: int,
    hauteur: int,
    couleurs: list[tuple[int, int, int]],
) -> Path:
    """Crée un GIF animé de test : une frame par couleur de ``couleurs``."""
    frames = [Image.new("RGB", (largeur, hauteur), couleur) for couleur in couleurs]
    frames[0].save(
        chemin, format="GIF", save_all=True, append_images=frames[1:]
    )
    return chemin


@pytest.fixture
def image_gif(tmp_path: Path) -> Path:
    """Crée un GIF RGB uni de test (une seule frame)."""
    return _creer_gif(tmp_path / "source.gif", 60, 40, (10, 20, 30))


def test_aucune_option_supportee() -> None:
    """Ce converter n'expose aucune option."""
    assert GifToPngConverter.supported_options == []


def test_produit_un_png_valide(image_gif: Path, tmp_path: Path) -> None:
    """Le fichier produit existe, a la signature PNG, se rouvre aux bonnes
    dimensions et conserve la couleur du GIF source."""
    sortie = tmp_path / "resultat.png"

    GifToPngConverter().convert(image_gif, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.stat().st_size > 0
    assert sortie.read_bytes()[:8] == SIGNATURE_PNG
    with Image.open(sortie) as resultat:
        assert resultat.size == (60, 40)
        assert resultat.convert("RGB").getpixel((0, 0)) == (10, 20, 30)


def test_gif_anime_ne_produit_que_la_premiere_frame(tmp_path: Path) -> None:
    """Un GIF multi-frames ne produit qu'une seule sortie PNG, sans suffixe
    ``_pageN`` : la première frame uniquement, à l'image de la convention
    des formats ANIMATION (cf. docs/pieges.md)."""
    source = _creer_gif_anime(
        tmp_path / "anime.gif",
        30,
        20,
        [(255, 0, 0), (0, 255, 0), (0, 0, 255)],
    )
    sortie = tmp_path / "resultat.png"

    GifToPngConverter().convert(source, sortie, OPTIONS)

    assert sortie.is_file()
    assert not (tmp_path / "resultat_page1.png").exists()
    assert not (tmp_path / "resultat_page2.png").exists()
    fichiers_png = sorted(tmp_path.glob("resultat*.png"))
    assert fichiers_png == [sortie]
    with Image.open(sortie) as resultat:
        assert resultat.convert("RGB").getpixel((0, 0)) == (255, 0, 0)


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_gif: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        GifToPngConverter().convert(
            image_gif, tmp_path / "inexistant" / "resultat.png", OPTIONS
        )


def test_gif_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .gif illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.gif"
    fichier.write_bytes(b"ceci n'est pas un GIF")

    with pytest.raises(ConversionError, match="illisible"):
        GifToPngConverter().convert(fichier, tmp_path / "resultat.png", OPTIONS)


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("GIF → PNG")

    assert converter.source_ext == "gif"
    assert converter.target_ext == "png"


def test_progression_atteint_un(image_gif: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        GifToPngConverter().convert(image_gif, tmp_path / "resultat.png", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
