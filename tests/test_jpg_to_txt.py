"""Tests du converter JPG → TXT (app/converters/jpg_to_txt.py)."""

from pathlib import Path

import fitz  # PyMuPDF
import pytest

from app.converters.jpg_to_txt import JpgToTxtConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}


class FauxResultat:
    """Imite rapidocr.utils.output.RapidOCROutput (seul .txts est consommé)."""

    def __init__(self, txts: tuple[str, ...] | None) -> None:
        self.txts = txts


class FauxMoteur:
    """Moteur OCR factice : renvoie des txts fixés, sans charger RapidOCR."""

    def __init__(self, txts: tuple[str, ...] | None) -> None:
        self._txts = txts

    def __call__(self, chemin: str) -> FauxResultat:
        return FauxResultat(self._txts)


@pytest.fixture
def image_jpg(tmp_path: Path) -> Path:
    """Crée une image JPG quelconque (le contenu réel importe peu, moteur factice)."""
    fichier = tmp_path / "source.jpg"
    with fitz.open() as document:
        page = document.new_page(width=100, height=100)
        pix = page.get_pixmap()
        pix.save(fichier)
    return fichier


def test_produit_un_txt_valide(image_jpg: Path, tmp_path: Path) -> None:
    """Le .txt produit existe, est lisible en UTF-8 et contient les lignes jointes."""
    sortie = tmp_path / "resultat.txt"
    conv = JpgToTxtConverter()
    conv._engine = FauxMoteur(("Ligne un", "Ligne deux"))

    conv.convert(image_jpg, sortie, OPTIONS)

    assert sortie.is_file()
    texte = sortie.read_text(encoding="utf-8")
    assert texte == "Ligne un\nLigne deux"


def test_aucun_texte_detecte_txts_vide_leve_conversion_error(
    image_jpg: Path, tmp_path: Path
) -> None:
    """Un résultat OCR avec .txts vide est un échec attendu."""
    conv = JpgToTxtConverter()
    conv._engine = FauxMoteur(())

    with pytest.raises(ConversionError, match="Aucun texte"):
        conv.convert(image_jpg, tmp_path / "resultat.txt", OPTIONS)


def test_aucun_texte_detecte_txts_none_leve_conversion_error(
    image_jpg: Path, tmp_path: Path
) -> None:
    """Un résultat OCR avec .txts à None est un échec attendu."""
    conv = JpgToTxtConverter()
    conv._engine = FauxMoteur(None)

    with pytest.raises(ConversionError, match="Aucun texte"):
        conv.convert(image_jpg, tmp_path / "resultat.txt", OPTIONS)


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    image_jpg: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    conv = JpgToTxtConverter()
    conv._engine = FauxMoteur(("Bonjour",))

    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        conv.convert(image_jpg, tmp_path / "inexistant" / "resultat.txt", OPTIONS)


def test_progression_atteint_un(image_jpg: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    conv = JpgToTxtConverter()
    conv._engine = FauxMoteur(("Bonjour",))
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        conv.convert(image_jpg, tmp_path / "resultat.txt", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0


def test_mauvaise_extension_emet_failed(tmp_path: Path) -> None:
    """Un fichier .png échoue à la validation, sans jamais charger le moteur OCR."""
    fichier = tmp_path / "source.png"
    fichier.write_bytes(b"contenu")
    evenements: list[EventType] = []

    def enregistrer(**data: object) -> None:
        evenements.append(EventType.CONVERSION_FAILED)

    event_bus.subscribe(EventType.CONVERSION_FAILED, enregistrer)
    try:
        JpgToTxtConverter().run(fichier, tmp_path / "resultat.txt")
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_FAILED, enregistrer)

    assert evenements == [EventType.CONVERSION_FAILED]


@pytest.mark.ocr
def test_ocr_reel_reconnait_le_mot(tmp_path: Path) -> None:
    """Test d'intégration : le vrai moteur RapidOCR reconnaît un mot en grande police."""
    fichier_jpg = tmp_path / "bonjour.jpg"
    with fitz.open() as doc:
        page = doc.new_page(width=600, height=200)
        page.insert_text((40, 120), "BONJOUR", fontsize=72)
        pix = page.get_pixmap(dpi=200)
        pix.save(fichier_jpg)

    sortie_txt = tmp_path / "resultat.txt"
    JpgToTxtConverter().convert(fichier_jpg, sortie_txt, {})

    assert "bonjour" in sortie_txt.read_text(encoding="utf-8").lower()
