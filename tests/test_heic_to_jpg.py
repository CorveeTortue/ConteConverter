"""Tests du converter HEIC → JPG (app/converters/heic_to_jpg.py)."""

from pathlib import Path

import pytest
from PIL import Image
from pillow_heif import register_heif_opener

from app.converters.heic_to_jpg import HeicToJpgConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"qualite": 90}

#: Signature binaire d'un JPEG.
SIGNATURE_JPEG = b"\xff\xd8"

register_heif_opener()


def _creer_heic(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int]) -> Path:
    """Crée un HEIC de test uni, de la taille et couleur données."""
    image = Image.new("RGB", (largeur, hauteur), couleur)
    image.save(chemin, format="HEIF")
    return chemin


@pytest.fixture
def image_heic(tmp_path: Path) -> Path:
    """Crée un HEIC RGB uni de test."""
    return _creer_heic(tmp_path / "source.heic", 60, 40, (10, 20, 30))


def test_produit_un_jpg_valide(image_heic: Path, tmp_path: Path) -> None:
    """Le fichier produit existe, a la signature JPEG et les bonnes dimensions."""
    sortie = tmp_path / "resultat.jpg"

    HeicToJpgConverter().convert(image_heic, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:2] == SIGNATURE_JPEG
    with Image.open(sortie) as resultat:
        assert resultat.size == (60, 40)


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
    source = tmp_path / "bruit.heic"
    image.save(source, format="HEIF")

    HeicToJpgConverter().convert(source, tmp_path / "basse.jpg", {"qualite": 10})
    HeicToJpgConverter().convert(source, tmp_path / "haute.jpg", {"qualite": 100})

    taille_basse = (tmp_path / "basse.jpg").stat().st_size
    taille_haute = (tmp_path / "haute.jpg").stat().st_size
    assert taille_haute > taille_basse


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_heic: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        HeicToJpgConverter().convert(
            image_heic, tmp_path / "inexistant" / "resultat.jpg", OPTIONS
        )


def test_heic_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .heic illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.heic"
    fichier.write_bytes(b"ceci n'est pas un HEIC")

    with pytest.raises(ConversionError, match="illisible"):
        HeicToJpgConverter().convert(fichier, tmp_path / "resultat.jpg", OPTIONS)


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("HEIC → JPG")

    assert converter.source_ext == "heic"
    assert converter.target_ext == "jpg"


def test_progression_atteint_un(image_heic: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        HeicToJpgConverter().convert(image_heic, tmp_path / "resultat.jpg", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
