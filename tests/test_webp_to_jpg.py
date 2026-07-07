"""Tests du converter WebP → JPG (app/converters/webp_to_jpg.py)."""

from pathlib import Path

import pytest
from PIL import Image

from app.converters.webp_to_jpg import WebpToJpgConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"qualite": 90}

#: Signature binaire d'un JPEG.
SIGNATURE_JPEG = b"\xff\xd8"


def _creer_webp(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int, int]) -> Path:
    """Crée un WebP de test uni, avec canal alpha, de la taille et couleur données."""
    image = Image.new("RGBA", (largeur, hauteur), couleur)
    image.save(chemin, "WEBP")
    return chemin


@pytest.fixture
def image_webp(tmp_path: Path) -> Path:
    """Crée un WebP RGBA uni de test."""
    return _creer_webp(tmp_path / "source.webp", 60, 40, (10, 20, 30, 255))


def test_produit_un_jpg_valide(image_webp: Path, tmp_path: Path) -> None:
    """Le fichier produit existe et a la signature JPEG."""
    sortie = tmp_path / "resultat.jpg"

    WebpToJpgConverter().convert(image_webp, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:2] == SIGNATURE_JPEG


def test_qualite_influe_sur_la_taille(tmp_path: Path) -> None:
    """Une qualité JPEG plus élevée produit un fichier plus volumineux (image bruitée).

    Une image unie ne convient pas ici : la taille JPEG n'y est pas monotone
    avec la qualité. On génère donc une image à contenu haute fréquence
    (bruit pseudo-aléatoire à graine fixe, pour la reproductibilité).
    """
    import random

    rng = random.Random(0)
    image = Image.new("RGB", (80, 80))
    for y in range(80):
        for x in range(80):
            image.putpixel((x, y), (rng.randrange(256), rng.randrange(256), rng.randrange(256)))
    source = tmp_path / "bruit.webp"
    image.save(source, "WEBP", lossless=True)

    WebpToJpgConverter().convert(source, tmp_path / "basse.jpg", {"qualite": 10})
    WebpToJpgConverter().convert(source, tmp_path / "haute.jpg", {"qualite": 100})

    taille_basse = (tmp_path / "basse.jpg").stat().st_size
    taille_haute = (tmp_path / "haute.jpg").stat().st_size
    assert taille_haute > taille_basse


def test_aplatissement_alpha_sur_fond_blanc(tmp_path: Path) -> None:
    """Une zone transparente du WebP source devient blanche dans le JPG produit."""
    source = tmp_path / "avec_alpha.webp"
    image = Image.new("RGBA", (40, 40), (255, 0, 0, 255))
    for y in range(20):
        for x in range(20):
            image.putpixel((x, y), (0, 0, 0, 0))
    image.save(source, "WEBP")
    sortie = tmp_path / "resultat.jpg"

    WebpToJpgConverter().convert(source, sortie, OPTIONS)

    with Image.open(sortie) as resultat:
        pixel_transparent = resultat.getpixel((2, 2))
        assert all(canal > 240 for canal in pixel_transparent[:3])


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_webp: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        WebpToJpgConverter().convert(
            image_webp, tmp_path / "inexistant" / "resultat.jpg", OPTIONS
        )


def test_webp_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .webp illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.webp"
    fichier.write_bytes(b"ceci n'est pas un WebP")

    with pytest.raises(ConversionError, match="illisible"):
        WebpToJpgConverter().convert(fichier, tmp_path / "resultat.jpg", OPTIONS)


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("WebP → JPG")

    assert converter.source_ext == "webp"
    assert converter.target_ext == "jpg"


def test_progression_atteint_un(image_webp: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        WebpToJpgConverter().convert(image_webp, tmp_path / "resultat.jpg", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
