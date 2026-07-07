"""Tests du converter PNG → JPG (app/converters/png_to_jpg.py)."""

from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.png_to_jpg import PngToJpgConverter
from app.core.events import EventType, event_bus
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


def test_produit_un_jpg_valide(image_png: Path, tmp_path: Path) -> None:
    """Le fichier produit existe et a la signature JPEG."""
    sortie = tmp_path / "resultat.jpg"

    PngToJpgConverter().convert(image_png, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:2] == b"\xff\xd8"


def test_qualite_influe_sur_la_taille(tmp_path: Path) -> None:
    """Une qualité JPEG plus élevée produit un fichier plus volumineux (image bruitée).

    Une image unie ne convient pas ici : la taille JPEG n'y est pas monotone
    avec la qualité. On génère donc une image à contenu haute fréquence
    (bruit pseudo-aléatoire à graine fixe, pour la reproductibilité).
    """
    import random

    rng = random.Random(0)
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 80, 80))
    for y in range(pixmap.height):
        for x in range(pixmap.width):
            pixmap.set_pixel(x, y, (rng.randrange(256), rng.randrange(256), rng.randrange(256)))
    source = tmp_path / "bruit.png"
    pixmap.save(source)

    PngToJpgConverter().convert(source, tmp_path / "basse.jpg", {"qualite": 10})
    PngToJpgConverter().convert(source, tmp_path / "haute.jpg", {"qualite": 100})

    taille_basse = (tmp_path / "basse.jpg").stat().st_size
    taille_haute = (tmp_path / "haute.jpg").stat().st_size
    assert taille_haute > taille_basse


def test_aplatissement_alpha_sur_fond_blanc(tmp_path: Path) -> None:
    """Une zone transparente du PNG source devient blanche dans le JPG produit."""
    source = _creer_png_avec_alpha(tmp_path / "avec_alpha.png", 40, 40)
    sortie = tmp_path / "resultat.jpg"

    PngToJpgConverter().convert(source, sortie, OPTIONS)

    pixmap_sortie = fitz.Pixmap(str(sortie))
    pixel_transparent = pixmap_sortie.pixel(2, 2)
    assert all(canal > 240 for canal in pixel_transparent[:3])


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_png: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        PngToJpgConverter().convert(
            image_png, tmp_path / "inexistant" / "resultat.jpg", OPTIONS
        )


def test_png_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .png illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.png"
    fichier.write_bytes(b"ceci n'est pas un PNG")

    with pytest.raises(ConversionError, match="illisible"):
        PngToJpgConverter().convert(fichier, tmp_path / "resultat.jpg", OPTIONS)


def test_progression_atteint_un(image_png: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        PngToJpgConverter().convert(image_png, tmp_path / "resultat.jpg", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
