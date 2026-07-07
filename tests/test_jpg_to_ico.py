"""Tests du converter JPG → ICO (app/converters/jpg_to_ico.py)."""

from pathlib import Path

import pytest
from PIL import Image

from app.converters.jpg_to_ico import JpgToIcoConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Options explicites : convert() est testé directement, sans la fusion de run() (aucune option exposée).
OPTIONS: dict[str, object] = {}


def _creer_jpg(chemin: Path, largeur: int, hauteur: int) -> Path:
    """Crée un JPG de test RGB (sans alpha, JPEG ne le supporte pas), avec deux zones distinctes."""
    image = Image.new("RGB", (largeur, hauteur), (10, 20, 30))
    for y in range(hauteur // 2):
        for x in range(largeur // 2):
            image.putpixel((x, y), (200, 50, 50))
    image.save(chemin, "JPEG")
    return chemin


@pytest.fixture
def image_jpg(tmp_path: Path) -> Path:
    """Crée un JPG RGB de test, assez grand pour couvrir toutes les tailles d'icône."""
    return _creer_jpg(tmp_path / "source.jpg", 256, 256)


def test_produit_un_ico_valide(image_jpg: Path, tmp_path: Path) -> None:
    """Le fichier produit existe et Pillow le reconnaît comme une icône Windows."""
    sortie = tmp_path / "resultat.ico"

    JpgToIcoConverter().convert(image_jpg, sortie, OPTIONS)

    assert sortie.is_file()
    with Image.open(sortie) as resultat:
        assert resultat.format == "ICO"


def test_ico_contient_les_tailles_attendues(image_jpg: Path, tmp_path: Path) -> None:
    """L'icône produite contient bien les 4 tailles demandées (source 256×256, aucune n'est droppée)."""
    sortie = tmp_path / "resultat.ico"

    JpgToIcoConverter().convert(image_jpg, sortie, OPTIONS)

    with Image.open(sortie) as resultat:
        tailles = resultat.ico.sizes()
        for taille_attendue in JpgToIcoConverter.TAILLES_ICO:
            assert taille_attendue in tailles


def test_ico_produit_est_opaque(image_jpg: Path, tmp_path: Path) -> None:
    """Une source JPG (toujours RGB, sans alpha) produit une icône entièrement opaque."""
    sortie = tmp_path / "resultat.ico"

    JpgToIcoConverter().convert(image_jpg, sortie, OPTIONS)

    with Image.open(sortie) as resultat:
        rgba = resultat.convert("RGBA")
        assert rgba.getpixel((2, 2))[3] == 255
        assert rgba.getpixel((200, 200))[3] == 255


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_jpg: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        JpgToIcoConverter().convert(
            image_jpg, tmp_path / "inexistant" / "resultat.ico", OPTIONS
        )


def test_jpg_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .jpg illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.jpg"
    fichier.write_bytes(b"ceci n'est pas un JPG")

    with pytest.raises(ConversionError, match="illisible"):
        JpgToIcoConverter().convert(fichier, tmp_path / "resultat.ico", OPTIONS)


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("JPG → ICO")

    assert converter.source_ext == "jpg"
    assert converter.target_ext == "ico"


def test_progression_atteint_un(image_jpg: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        JpgToIcoConverter().convert(image_jpg, tmp_path / "resultat.ico", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
