"""Tests du converter TIFF (.tif) → PNG (app/converters/tif_to_png.py)."""

from pathlib import Path

import pytest
from PIL import Image

from app.converters.tif_to_png import TifToPngConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}

#: Signature binaire d'un PNG.
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"


def _creer_tif(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int]) -> Path:
    """Crée un TIFF mono-page uni, de la taille et couleur données."""
    image = Image.new("RGB", (largeur, hauteur), couleur)
    image.save(chemin, format="TIFF")
    return chemin


def _creer_tif_multipage(chemin: Path, n_pages: int, largeur: int, hauteur: int) -> Path:
    """Crée un TIFF multipage de ``n_pages`` frames, une couleur distincte par page."""
    pages = [
        Image.new("RGB", (largeur, hauteur), (10 * i, 20 * i, 30 * i)) for i in range(n_pages)
    ]
    pages[0].save(chemin, format="TIFF", save_all=True, append_images=pages[1:])
    return chemin


@pytest.fixture
def image_tif(tmp_path: Path) -> Path:
    """Crée un TIFF RGB uni de test, mono-page."""
    return _creer_tif(tmp_path / "source.tif", 60, 40, (10, 20, 30))


def test_aucune_option_supportee() -> None:
    """Ce converter n'expose aucune option."""
    assert TifToPngConverter.supported_options == []


def test_produit_un_png_valide(image_tif: Path, tmp_path: Path) -> None:
    """Le fichier produit existe, a la signature PNG, se rouvre aux bonnes
    dimensions et conserve la couleur du TIFF source (cas mono-page)."""
    sortie = tmp_path / "resultat.png"

    TifToPngConverter().convert(image_tif, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.stat().st_size > 0
    assert sortie.read_bytes()[:8] == SIGNATURE_PNG
    with Image.open(sortie) as resultat:
        assert resultat.size == (60, 40)
        assert resultat.convert("RGB").getpixel((0, 0)) == (10, 20, 30)


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_tif: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        TifToPngConverter().convert(
            image_tif, tmp_path / "inexistant" / "resultat.png", OPTIONS
        )


def test_tif_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .tif illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.tif"
    fichier.write_bytes(b"ceci n'est pas un TIFF")

    with pytest.raises(ConversionError, match="illisible"):
        TifToPngConverter().convert(fichier, tmp_path / "resultat.png", OPTIONS)


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("TIFF (.tif) → PNG")

    assert converter.source_ext == "tif"
    assert converter.target_ext == "png"


def test_progression_atteint_un(image_tif: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        TifToPngConverter().convert(image_tif, tmp_path / "resultat.png", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0


def test_tif_multipage_produit_une_sortie_par_page(tmp_path: Path) -> None:
    """Un TIFF de 3 pages produit 3 PNG suffixés ``_pageN``, aucun sans suffixe."""
    source = _creer_tif_multipage(tmp_path / "source_multipage.tif", 3, 30, 20)
    sortie = tmp_path / "resultat.png"

    TifToPngConverter().convert(source, sortie, OPTIONS)

    assert not sortie.exists()
    for index in (1, 2, 3):
        page = tmp_path / f"resultat_page{index}.png"
        assert page.is_file()
        assert page.read_bytes()[:8] == SIGNATURE_PNG
        with Image.open(page) as resultat:
            assert resultat.size == (30, 20)
