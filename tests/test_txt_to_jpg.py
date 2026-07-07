"""Tests du converter TXT → JPG (app/converters/txt_to_jpg.py)."""

from pathlib import Path

import pytest

from app.converters.txt_to_jpg import TxtToJpgConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"dpi": 72, "qualite": 80}

#: Signature binaire d'un JPEG (3 premiers octets).
SIGNATURE_JPEG = bytes([0xFF, 0xD8, 0xFF])


@pytest.fixture
def texte_long(tmp_path: Path) -> Path:
    """Crée un .txt assez long pour tenir sur au moins deux pages A4."""
    contenu = "\n".join(
        f"Ligne {i} avec accents: été à Noël où ça coûte." for i in range(1, 121)
    )
    fichier = tmp_path / "source.txt"
    fichier.write_text(contenu, encoding="utf-8")
    return fichier


def test_produit_un_jpg_par_page(texte_long: Path, tmp_path: Path) -> None:
    """Chaque page produit un JPG suffixé _pageN, au format JPEG."""
    sortie = tmp_path / "resultat.jpg"

    TxtToJpgConverter().convert(texte_long, sortie, OPTIONS)

    page1 = tmp_path / "resultat_page1.jpg"
    assert page1.is_file()
    assert page1.read_bytes()[:3] == SIGNATURE_JPEG
    assert not sortie.exists()


def test_qualite_plus_elevee_produit_une_image_plus_grande(
    texte_long: Path, tmp_path: Path
) -> None:
    """L'option qualite contrôle le taux de compression JPEG."""
    TxtToJpgConverter().convert(texte_long, tmp_path / "basse.jpg", {"dpi": 72, "qualite": 30})
    TxtToJpgConverter().convert(texte_long, tmp_path / "haute.jpg", {"dpi": 72, "qualite": 95})

    taille_basse = (tmp_path / "basse_page1.jpg").stat().st_size
    taille_haute = (tmp_path / "haute_page1.jpg").stat().st_size
    assert taille_haute > taille_basse


def test_fichier_vide_leve_conversion_error(tmp_path: Path) -> None:
    """Un .txt vide est un échec attendu, signalé proprement."""
    fichier = tmp_path / "vide.txt"
    fichier.write_text("", encoding="utf-8")

    with pytest.raises(ConversionError, match="vide"):
        TxtToJpgConverter().convert(fichier, tmp_path / "resultat.jpg", OPTIONS)


def test_progression_atteint_un(texte_long: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        TxtToJpgConverter().convert(texte_long, tmp_path / "resultat.jpg", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
