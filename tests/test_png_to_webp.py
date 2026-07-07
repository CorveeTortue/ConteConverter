"""Tests du converter PNG → WebP (app/converters/png_to_webp.py)."""

from pathlib import Path

import pytest
from PIL import Image

from app.converters.png_to_webp import PngToWebpConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"qualite": 90}


def _creer_png(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int]) -> Path:
    """Crée un PNG de test uni, sans alpha, de la taille et couleur données."""
    image = Image.new("RGB", (largeur, hauteur), couleur)
    image.save(chemin, "PNG")
    return chemin


def _creer_png_avec_alpha(chemin: Path, largeur: int, hauteur: int) -> Path:
    """Crée un PNG rouge opaque avec un coin transparent (canal alpha)."""
    image = Image.new("RGBA", (largeur, hauteur), (255, 0, 0, 255))
    for y in range(hauteur // 2):
        for x in range(largeur // 2):
            image.putpixel((x, y), (0, 0, 0, 0))
    image.save(chemin, "PNG")
    return chemin


@pytest.fixture
def image_png(tmp_path: Path) -> Path:
    """Crée un PNG RGB uni de test."""
    return _creer_png(tmp_path / "source.png", 60, 40, (10, 20, 30))


def test_produit_un_webp_valide(image_png: Path, tmp_path: Path) -> None:
    """Le fichier produit existe et Pillow le reconnaît comme un WebP."""
    sortie = tmp_path / "resultat.webp"

    PngToWebpConverter().convert(image_png, sortie, OPTIONS)

    assert sortie.is_file()
    with Image.open(sortie) as resultat:
        assert resultat.format == "WEBP"


def test_qualite_influe_sur_la_taille(tmp_path: Path) -> None:
    """Une qualité WebP plus élevée produit un fichier plus volumineux (image bruitée).

    Une image unie ne convient pas ici : la taille WebP n'y est pas monotone
    avec la qualité. On génère donc une image à contenu haute fréquence
    (bruit pseudo-aléatoire à graine fixe, pour la reproductibilité).
    """
    import random

    rng = random.Random(0)
    image = Image.new("RGB", (80, 80))
    for y in range(80):
        for x in range(80):
            image.putpixel((x, y), (rng.randrange(256), rng.randrange(256), rng.randrange(256)))
    source = tmp_path / "bruit.png"
    image.save(source, "PNG")

    PngToWebpConverter().convert(source, tmp_path / "basse.webp", {"qualite": 10})
    PngToWebpConverter().convert(source, tmp_path / "haute.webp", {"qualite": 100})

    taille_basse = (tmp_path / "basse.webp").stat().st_size
    taille_haute = (tmp_path / "haute.webp").stat().st_size
    assert taille_haute > taille_basse


def test_alpha_preserve_dans_le_webp(tmp_path: Path) -> None:
    """Un PNG avec canal alpha conserve sa transparence dans le WebP produit."""
    source = _creer_png_avec_alpha(tmp_path / "avec_alpha.png", 40, 40)
    sortie = tmp_path / "resultat.webp"

    PngToWebpConverter().convert(source, sortie, OPTIONS)

    with Image.open(sortie) as resultat:
        assert "A" in resultat.getbands()
        pixel_transparent = resultat.convert("RGBA").getpixel((2, 2))
        assert pixel_transparent[3] == 0


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_png: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        PngToWebpConverter().convert(
            image_png, tmp_path / "inexistant" / "resultat.webp", OPTIONS
        )


def test_png_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .png illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.png"
    fichier.write_bytes(b"ceci n'est pas un PNG")

    with pytest.raises(ConversionError, match="illisible"):
        PngToWebpConverter().convert(fichier, tmp_path / "resultat.webp", OPTIONS)


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("PNG → WebP")

    assert converter.source_ext == "png"
    assert converter.target_ext == "webp"


def test_progression_atteint_un(image_png: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        PngToWebpConverter().convert(image_png, tmp_path / "resultat.webp", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
