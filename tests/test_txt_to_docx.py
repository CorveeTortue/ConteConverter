"""Tests du converter TXT → DOCX (app/converters/txt_to_docx.py)."""

from pathlib import Path

import docx
import pytest

from app.converters.txt_to_docx import TxtToDocxConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}


@pytest.fixture
def texte_avec_accents(tmp_path: Path) -> Path:
    """Crée un .txt de quelques lignes contenant des accents français."""
    contenu = "Bonjour à tous.\nOn se retrouve à Noël, cette année encore.\nÀ bientôt !"
    fichier = tmp_path / "source.txt"
    fichier.write_text(contenu, encoding="utf-8")
    return fichier


def test_produit_un_docx_valide(texte_avec_accents: Path, tmp_path: Path) -> None:
    """Le .docx produit est non vide, au format ZIP et s'ouvre avec python-docx."""
    sortie = tmp_path / "resultat.docx"

    TxtToDocxConverter().convert(texte_avec_accents, sortie, OPTIONS)

    assert sortie.is_file()
    contenu = sortie.read_bytes()
    assert len(contenu) > 0
    # Signature ZIP : un .docx est une archive ZIP.
    assert contenu[:2] == b"PK"

    document = docx.Document(str(sortie))
    texte = "\n".join(paragraphe.text for paragraphe in document.paragraphs)
    assert "Noël" in texte or "à" in texte


def test_une_ligne_par_paragraphe(tmp_path: Path) -> None:
    """Chaque ligne du texte source devient exactement un paragraphe DOCX, dans l'ordre."""
    lignes_source = ["Première ligne", "Deuxième ligne", "Troisième ligne"]
    fichier = tmp_path / "source.txt"
    fichier.write_text("\n".join(lignes_source), encoding="utf-8")
    sortie = tmp_path / "resultat.docx"

    TxtToDocxConverter().convert(fichier, sortie, OPTIONS)

    document = docx.Document(str(sortie))
    paragraphes = [p.text for p in document.paragraphs]
    assert paragraphes == lignes_source


def test_lignes_vides_preservees(tmp_path: Path) -> None:
    """Une ligne vide au milieu du texte source produit un paragraphe vide."""
    fichier = tmp_path / "source.txt"
    fichier.write_text("a\n\nb", encoding="utf-8")
    sortie = tmp_path / "resultat.docx"

    TxtToDocxConverter().convert(fichier, sortie, OPTIONS)

    document = docx.Document(str(sortie))
    paragraphes = [p.text for p in document.paragraphs]
    assert paragraphes == ["a", "", "b"]


def test_fichier_vide_leve_conversion_error(tmp_path: Path) -> None:
    """Un .txt vide est un échec attendu, signalé proprement."""
    fichier = tmp_path / "vide.txt"
    fichier.write_text("", encoding="utf-8")

    with pytest.raises(ConversionError, match="vide"):
        TxtToDocxConverter().convert(fichier, tmp_path / "resultat.docx", OPTIONS)


def test_progression_atteint_un(texte_avec_accents: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        TxtToDocxConverter().convert(texte_avec_accents, tmp_path / "resultat.docx", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0


def test_dossier_de_sortie_inexistant_leve_conversion_error(
    texte_avec_accents: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, signalé proprement."""
    with pytest.raises(ConversionError, match="Impossible d'écrire"):
        TxtToDocxConverter().convert(
            texte_avec_accents, tmp_path / "inexistant" / "resultat.docx", OPTIONS
        )
