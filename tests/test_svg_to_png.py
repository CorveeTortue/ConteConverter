"""Tests du converter SVG → PNG (app/converters/svg_to_png.py)."""

from pathlib import Path

import pytest

from app.converters.svg_to_png import SvgToPngConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry

#: Signature binaire d'un PNG.
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"

#: SVG vectoriel simple valide, utilisé comme fixture de base.
SVG_VALIDE = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100" height="80" viewBox="0 0 100 80">
  <rect x="0" y="0" width="100" height="80" fill="#3366cc"/>
  <circle cx="50" cy="40" r="25" fill="#ffcc00"/>
</svg>
"""


@pytest.fixture
def svg_valide(tmp_path: Path) -> Path:
    """Crée un fichier SVG vectoriel simple et valide."""
    fichier = tmp_path / "source.svg"
    fichier.write_text(SVG_VALIDE, encoding="utf-8")
    return fichier


def test_produit_un_png_valide(svg_valide: Path, tmp_path: Path) -> None:
    """convert() produit une sortie directe (pas de suffixe _pageN), au format PNG."""
    sortie = tmp_path / "resultat.png"

    SvgToPngConverter().convert(svg_valide, sortie, {"dpi": 150})

    assert sortie.is_file()
    assert sortie.read_bytes()[:8] == SIGNATURE_PNG
    assert not (tmp_path / "resultat_page1.png").exists()


def test_dpi_plus_eleve_produit_une_image_plus_grande(
    svg_valide: Path, tmp_path: Path
) -> None:
    """L'option dpi contrôle la résolution du rendu."""
    SvgToPngConverter().convert(svg_valide, tmp_path / "basse.png", {"dpi": 72})
    SvgToPngConverter().convert(svg_valide, tmp_path / "haute.png", {"dpi": 150})

    taille_basse = (tmp_path / "basse.png").stat().st_size
    taille_haute = (tmp_path / "haute.png").stat().st_size
    assert taille_haute > taille_basse


def test_svg_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .svg au contenu non-SVG est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.svg"
    fichier.write_bytes(b"ceci n'est pas un svg")

    with pytest.raises(ConversionError):
        SvgToPngConverter().convert(fichier, tmp_path / "resultat.png", {"dpi": 150})


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    svg_valide: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        SvgToPngConverter().convert(
            svg_valide, tmp_path / "inexistant" / "resultat.png", {"dpi": 150}
        )


def test_converter_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    labels = [c.label for c in registre.all()]
    assert "SVG → PNG" in labels

    converter = registre.get("SVG → PNG")
    assert converter.source_ext == "svg"
    assert converter.target_ext == "png"


def test_progression_atteint_un(svg_valide: Path, tmp_path: Path) -> None:
    """La progression émise (unique, SVG → PNG n'a qu'une seule sortie) vaut 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        SvgToPngConverter().convert(svg_valide, tmp_path / "resultat.png", {"dpi": 150})
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
