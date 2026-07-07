"""Tests du converter TXT → PNG (app/converters/txt_to_png.py)."""

from pathlib import Path

import pytest

from app.converters.txt_to_png import TxtToPngConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"dpi": 72}

#: Signature binaire d'un PNG.
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"


@pytest.fixture
def texte_long(tmp_path: Path) -> Path:
    """Crée un .txt assez long pour tenir sur au moins deux pages A4."""
    contenu = "\n".join(
        f"Ligne {i} avec accents: été à Noël où ça coûte." for i in range(1, 121)
    )
    fichier = tmp_path / "source.txt"
    fichier.write_text(contenu, encoding="utf-8")
    return fichier


def test_produit_un_png_par_page(texte_long: Path, tmp_path: Path) -> None:
    """Chaque page produit un PNG suffixé _pageN, non vide et au format PNG."""
    sortie = tmp_path / "resultat.png"

    TxtToPngConverter().convert(texte_long, sortie, OPTIONS)

    pages = [tmp_path / "resultat_page1.png", tmp_path / "resultat_page2.png"]
    for page in pages:
        assert page.is_file()
        assert page.read_bytes()[:8] == SIGNATURE_PNG
    assert not sortie.exists()


def test_progression_signale_chaque_page(texte_long: Path, tmp_path: Path) -> None:
    """La progression est émise page par page et se termine à 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        TxtToPngConverter().convert(texte_long, tmp_path / "resultat.png", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0


def test_dpi_plus_eleve_produit_une_image_plus_grande(
    texte_long: Path, tmp_path: Path
) -> None:
    """L'option dpi contrôle la résolution du rendu."""
    TxtToPngConverter().convert(texte_long, tmp_path / "basse.png", {"dpi": 72})
    TxtToPngConverter().convert(texte_long, tmp_path / "haute.png", {"dpi": 150})

    taille_basse = (tmp_path / "basse_page1.png").stat().st_size
    taille_haute = (tmp_path / "haute_page1.png").stat().st_size
    assert taille_haute > taille_basse


def test_fichier_vide_leve_conversion_error(tmp_path: Path) -> None:
    """Un .txt vide est un échec attendu, signalé proprement."""
    fichier = tmp_path / "vide.txt"
    fichier.write_text("", encoding="utf-8")

    with pytest.raises(ConversionError, match="vide"):
        TxtToPngConverter().convert(fichier, tmp_path / "resultat.png", OPTIONS)


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    texte_long: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        TxtToPngConverter().convert(
            texte_long, tmp_path / "inexistant" / "resultat.png", OPTIONS
        )
