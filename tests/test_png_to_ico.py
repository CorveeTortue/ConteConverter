"""Tests du converter PNG → ICO (app/converters/png_to_ico.py)."""

from pathlib import Path

import pytest
from PIL import Image

from app.converters.png_to_ico import PngToIcoConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Options explicites : convert() est testé directement, sans la fusion de run() (aucune option exposée).
OPTIONS: dict[str, object] = {}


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
    """Crée un PNG RGB uni de test, assez grand pour couvrir toutes les tailles d'icône."""
    return _creer_png(tmp_path / "source.png", 256, 256, (10, 20, 30))


def test_produit_un_ico_valide(image_png: Path, tmp_path: Path) -> None:
    """Le fichier produit existe et Pillow le reconnaît comme une icône Windows."""
    sortie = tmp_path / "resultat.ico"

    PngToIcoConverter().convert(image_png, sortie, OPTIONS)

    assert sortie.is_file()
    with Image.open(sortie) as resultat:
        assert resultat.format == "ICO"


def test_ico_contient_les_tailles_attendues(image_png: Path, tmp_path: Path) -> None:
    """L'icône produite contient bien les 4 tailles demandées (source 256×256, aucune n'est droppée)."""
    sortie = tmp_path / "resultat.ico"

    PngToIcoConverter().convert(image_png, sortie, OPTIONS)

    with Image.open(sortie) as resultat:
        tailles = resultat.ico.sizes()
        for taille_attendue in PngToIcoConverter.TAILLES_ICO:
            assert taille_attendue in tailles


def test_alpha_preserve_dans_lico(tmp_path: Path) -> None:
    """Un PNG avec canal alpha conserve sa transparence dans l'ICO produit."""
    source = _creer_png_avec_alpha(tmp_path / "avec_alpha.png", 256, 256)
    sortie = tmp_path / "resultat.ico"

    PngToIcoConverter().convert(source, sortie, OPTIONS)

    with Image.open(sortie) as resultat:
        resultat.size  # force le chargement de la plus grande frame par défaut
        assert "A" in resultat.convert("RGBA").getbands()
        pixel_transparent = resultat.convert("RGBA").getpixel((2, 2))
        assert pixel_transparent[3] == 0


def test_png_mode_p_avec_transparence_preserve_lalpha(tmp_path: Path) -> None:
    """Un PNG8 en mode P avec transparence (info['transparency']) conserve sa transparence.

    Piège Images/Pillow documenté : la transparence en mode "P" n'est pas
    portée par un canal alpha explicite tant qu'on ne convertit pas en RGBA.
    Palette et index de transparence sont ici construits à la main (pas de
    quantification ``ADAPTIVE``, qui ignore l'alpha et ne garantit pas que
    l'index déclaré transparent tombe sur la zone voulue).
    """
    source_img = Image.new("P", (256, 256), 0)  # tout l'index 0 par défaut
    for y in range(256):
        for x in range(128, 256):
            source_img.putpixel((x, y), 1)  # zone opaque en index 1 (moitié droite)
    source_img.putpalette([0, 0, 0, 255, 0, 0])  # idx0=noir, idx1=rouge
    source_img.info["transparency"] = 0  # index 0 = transparent
    source = tmp_path / "png8_transparent.png"
    source_img.save(source, "PNG")
    sortie = tmp_path / "resultat.ico"

    PngToIcoConverter().convert(source, sortie, OPTIONS)

    with Image.open(sortie) as resultat:
        rgba = resultat.convert("RGBA")
        pixel_transparent = rgba.getpixel((2, 2))
        assert pixel_transparent[3] == 0
        pixel_opaque = rgba.getpixel((200, 200))
        assert pixel_opaque[3] == 255


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_png: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        PngToIcoConverter().convert(
            image_png, tmp_path / "inexistant" / "resultat.ico", OPTIONS
        )


def test_png_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .png illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.png"
    fichier.write_bytes(b"ceci n'est pas un PNG")

    with pytest.raises(ConversionError, match="illisible"):
        PngToIcoConverter().convert(fichier, tmp_path / "resultat.ico", OPTIONS)


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("PNG → ICO")

    assert converter.source_ext == "png"
    assert converter.target_ext == "ico"


def test_progression_atteint_un(image_png: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        PngToIcoConverter().convert(image_png, tmp_path / "resultat.ico", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
