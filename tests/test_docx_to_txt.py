"""Tests du converter DOCX → TXT (app/converters/docx_to_txt.py)."""

from pathlib import Path

import pytest

from app.converters.docx_to_txt import SEPARATEUR_PAGE, DocxToTxtConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

OPTIONS: dict[str, object] = {}


def test_produit_un_txt_valide(docx_simple: Path, tmp_path: Path) -> None:
    """Le .txt produit est lisible en UTF-8 et contient le texte accentué."""
    sortie = tmp_path / "resultat.txt"

    DocxToTxtConverter().convert(docx_simple, sortie, OPTIONS)

    assert sortie.is_file()
    texte = sortie.read_text(encoding="utf-8")
    assert "Bonjour le monde" in texte
    assert "Résumé accentué" in texte


def test_multipage_separe_les_pages_par_form_feed(
    docx_multipage: Path, tmp_path: Path
) -> None:
    """Un document multipage sépare ses pages par le caractère de saut de page."""
    sortie = tmp_path / "resultat.txt"

    DocxToTxtConverter().convert(docx_multipage, sortie, OPTIONS)

    assert SEPARATEUR_PAGE in sortie.read_text(encoding="utf-8")


def test_docx_vide_leve_conversion_error(docx_vide: Path, tmp_path: Path) -> None:
    """Un document sans texte extractible est un échec attendu."""
    with pytest.raises(ConversionError, match="aucun texte"):
        DocxToTxtConverter().convert(docx_vide, tmp_path / "resultat.txt", OPTIONS)


def test_docx_corrompu_leve_conversion_error(tmp_path: Path) -> None:
    """Un .docx illisible est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.docx"
    fichier.write_bytes(b"ceci n'est pas un docx")

    with pytest.raises(ConversionError, match="illisible"):
        DocxToTxtConverter().convert(fichier, tmp_path / "resultat.txt", OPTIONS)


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    docx_simple: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        DocxToTxtConverter().convert(
            docx_simple, tmp_path / "inexistant" / "resultat.txt", OPTIONS
        )


def test_progression_atteint_un(docx_simple: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        DocxToTxtConverter().convert(docx_simple, tmp_path / "resultat.txt", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
