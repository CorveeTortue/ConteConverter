"""Tests du converter PNG → PDF (app/converters/png_to_pdf.py)."""

from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.png_to_pdf import PngToPdfConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry


def _creer_png(chemin: Path, largeur: int, hauteur: int, couleur: tuple[int, int, int]) -> Path:
    """Crée un PNG de test uni de la taille et de la couleur données."""
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, largeur, hauteur))
    pixmap.set_rect(pixmap.irect, couleur)
    pixmap.save(chemin)
    return chemin


@pytest.fixture
def trois_pngs(tmp_path: Path) -> list[Path]:
    """Crée trois PNG de tailles différentes, dans un ordre précis."""
    return [
        _creer_png(tmp_path / "un.png", 40, 30, (255, 0, 0)),
        _creer_png(tmp_path / "deux.png", 100, 50, (0, 255, 0)),
        _creer_png(tmp_path / "trois.png", 20, 60, (0, 0, 255)),
    ]


def test_une_image_produit_un_pdf_d_une_page(tmp_path: Path) -> None:
    """Regrouper une seule image produit un PDF d'une page."""
    image = _creer_png(tmp_path / "seule.png", 50, 40, (10, 20, 30))
    sortie = tmp_path / "resultat.pdf"

    PngToPdfConverter().convert_groupe([image], sortie, {})

    with fitz.open(sortie) as document:
        assert document.page_count == 1


def test_trois_images_produisent_un_pdf_dans_l_ordre(
    trois_pngs: list[Path], tmp_path: Path
) -> None:
    """Trois images de tailles différentes produisent un PDF de 3 pages, dans l'ordre."""
    sortie = tmp_path / "resultat.pdf"

    PngToPdfConverter().convert_groupe(trois_pngs, sortie, {})

    # Dimension attendue de chaque page : celle obtenue en convertissant
    # l'image seule, indépendamment de l'assemblage.
    rects_attendus = []
    for index, image in enumerate(trois_pngs):
        solo = tmp_path / f"solo_{index}.pdf"
        PngToPdfConverter().convert_groupe([image], solo, {})
        with fitz.open(solo) as document_solo:
            rects_attendus.append(document_solo[0].rect)

    with fitz.open(sortie) as document:
        assert document.page_count == 3
        for index, rect_attendu in enumerate(rects_attendus):
            assert document[index].rect == rect_attendu


def test_image_corrompue_leve_conversion_error(tmp_path: Path) -> None:
    """Une image .png illisible est un échec attendu, nommant le fichier fautif."""
    valide = _creer_png(tmp_path / "valide.png", 30, 30, (1, 2, 3))
    corrompue = tmp_path / "corrompue.png"
    corrompue.write_bytes(b"ceci n'est pas un PNG valide")

    with pytest.raises(ConversionError, match="corrompue.png"):
        PngToPdfConverter().convert_groupe(
            [valide, corrompue], tmp_path / "resultat.pdf", {}
        )


def test_convert_sur_un_seul_fichier_produit_pdf_d_une_page(tmp_path: Path) -> None:
    """convert() (chemin non-groupé) délègue à convert_groupe() sur un seul fichier."""
    image = _creer_png(tmp_path / "unique.png", 60, 45, (100, 100, 100))
    sortie = tmp_path / "resultat.pdf"

    PngToPdfConverter().convert(image, sortie, {})

    with fitz.open(sortie) as document:
        assert document.page_count == 1


def test_converter_decouvert_et_regroupe_lot_vrai() -> None:
    """Le converter est découvert par le registre et déclare regroupe_lot = True."""
    registre = ConverterRegistry()
    registre.discover()

    labels = [c.label for c in registre.all()]
    assert "PNG → PDF" in labels
    assert registre.get("PNG → PDF").regroupe_lot is True


def test_progression_croissante_jusqu_a_un(trois_pngs: list[Path], tmp_path: Path) -> None:
    """La progression est émise après chaque image, jusqu'à 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        PngToPdfConverter().convert_groupe(trois_pngs, tmp_path / "resultat.pdf", {})
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions == [pytest.approx(1 / 3), pytest.approx(2 / 3), 1.0]
