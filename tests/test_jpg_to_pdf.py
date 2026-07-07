"""Tests du converter JPG → PDF (app/converters/jpg_to_pdf.py)."""

from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.jpg_to_pdf import JpgToPdfConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry


def _creer_jpg(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int]) -> Path:
    """Crée un JPG de test uni de la taille et de la couleur données."""
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, largeur, hauteur))
    pixmap.set_rect(pixmap.irect, couleur)
    pixmap.save(chemin)
    return chemin


@pytest.fixture
def trois_jpgs(tmp_path: Path) -> list[Path]:
    """Crée trois JPG de tailles différentes, dans un ordre précis."""
    return [
        _creer_jpg(tmp_path / "un.jpg", 40, 30, (255, 0, 0)),
        _creer_jpg(tmp_path / "deux.jpg", 100, 50, (0, 255, 0)),
        _creer_jpg(tmp_path / "trois.jpg", 20, 60, (0, 0, 255)),
    ]


def test_une_image_produit_un_pdf_d_une_page(tmp_path: Path) -> None:
    """Regrouper une seule image produit un PDF d'une page."""
    image = _creer_jpg(tmp_path / "seule.jpg", 50, 40, (10, 20, 30))
    sortie = tmp_path / "resultat.pdf"

    JpgToPdfConverter().convert_groupe([image], sortie, {})

    with fitz.open(sortie) as document:
        assert document.page_count == 1


def test_trois_images_produisent_un_pdf_dans_l_ordre(
    trois_jpgs: list[Path], tmp_path: Path
) -> None:
    """Trois images de tailles différentes produisent un PDF de 3 pages, dans l'ordre."""
    sortie = tmp_path / "resultat.pdf"

    JpgToPdfConverter().convert_groupe(trois_jpgs, sortie, {})

    # Dimension attendue de chaque page : celle obtenue en convertissant
    # l'image seule, indépendamment de l'assemblage.
    rects_attendus = []
    for index, image in enumerate(trois_jpgs):
        solo = tmp_path / f"solo_{index}.pdf"
        JpgToPdfConverter().convert_groupe([image], solo, {})
        with fitz.open(solo) as document_solo:
            rects_attendus.append(document_solo[0].rect)

    with fitz.open(sortie) as document:
        assert document.page_count == 3
        for index, rect_attendu in enumerate(rects_attendus):
            assert document[index].rect == rect_attendu


def test_image_corrompue_leve_conversion_error(tmp_path: Path) -> None:
    """Une image .jpg illisible est un échec attendu, nommant le fichier fautif."""
    valide = _creer_jpg(tmp_path / "valide.jpg", 30, 30, (1, 2, 3))
    corrompue = tmp_path / "corrompue.jpg"
    corrompue.write_bytes(b"ceci n'est pas un JPG valide")

    with pytest.raises(ConversionError, match="corrompue.jpg"):
        JpgToPdfConverter().convert_groupe(
            [valide, corrompue], tmp_path / "resultat.pdf", {}
        )


def test_convert_sur_un_seul_fichier_produit_pdf_d_une_page(tmp_path: Path) -> None:
    """convert() (chemin non-groupé) délègue à convert_groupe() sur un seul fichier."""
    image = _creer_jpg(tmp_path / "unique.jpg", 60, 45, (100, 100, 100))
    sortie = tmp_path / "resultat.pdf"

    JpgToPdfConverter().convert(image, sortie, {})

    with fitz.open(sortie) as document:
        assert document.page_count == 1


def test_converter_decouvert_et_regroupe_lot_vrai() -> None:
    """Le converter est découvert par le registre et déclare regroupe_lot = True."""
    registre = ConverterRegistry()
    registre.discover()

    labels = [c.label for c in registre.all()]
    assert "JPG → PDF" in labels
    assert registre.get("JPG → PDF").regroupe_lot is True


def test_progression_croissante_jusqu_a_un(trois_jpgs: list[Path], tmp_path: Path) -> None:
    """La progression est émise après chaque image, jusqu'à 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        JpgToPdfConverter().convert_groupe(trois_jpgs, tmp_path / "resultat.pdf", {})
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions == [pytest.approx(1 / 3), pytest.approx(2 / 3), 1.0]
