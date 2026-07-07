"""Tests du converter TXT → JPEG (app/converters/txt_to_jpeg.py)."""

from pathlib import Path

import pytest

from app.converters.txt_to_jpeg import TxtToJpegConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"dpi": 72, "qualite": 80}

#: Signature binaire d'un JPEG (3 premiers octets).
SIGNATURE_JPEG = bytes([0xFF, 0xD8, 0xFF])


@pytest.fixture
def texte_court(tmp_path: Path) -> Path:
    """Crée un .txt de test avec des accents français."""
    fichier = tmp_path / "source.txt"
    fichier.write_text("Ligne avec accents: été à Noël où ça coûte.", encoding="utf-8")
    return fichier


def test_produit_un_jpeg_valide(texte_court: Path, tmp_path: Path) -> None:
    """Le fichier produit existe et a la signature JPEG."""
    sortie = tmp_path / "resultat.jpeg"

    TxtToJpegConverter().convert(texte_court, sortie, OPTIONS)

    page1 = tmp_path / "resultat_page1.jpeg"
    assert page1.is_file()
    assert page1.read_bytes()[:3] == SIGNATURE_JPEG


def test_fichier_vide_leve_conversion_error(tmp_path: Path) -> None:
    """Un .txt vide est un échec attendu, signalé proprement."""
    fichier = tmp_path / "vide.txt"
    fichier.write_text("", encoding="utf-8")

    with pytest.raises(ConversionError, match="vide"):
        TxtToJpegConverter().convert(fichier, tmp_path / "resultat.jpeg", OPTIONS)


def test_progression_atteint_un(texte_court: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        TxtToJpegConverter().convert(texte_court, tmp_path / "resultat.jpeg", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
