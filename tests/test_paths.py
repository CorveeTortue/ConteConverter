"""Tests des helpers de chemins (app/utils/paths.py)."""

import sys
from pathlib import Path

import pytest

from app.utils.paths import get_asset_path, get_output_path


def test_get_asset_path_en_developpement() -> None:
    """En développement, les ressources sont résolues sous ``assets/`` à la racine du projet."""
    racine = Path(__file__).resolve().parents[1]
    assert get_asset_path("ffmpeg", "ffmpeg.exe") == racine / "assets" / "ffmpeg" / "ffmpeg.exe"


def test_get_asset_path_sans_argument() -> None:
    """Sans argument, retourne le dossier ``assets/`` lui-même."""
    assert get_asset_path().name == "assets"


def test_get_asset_path_en_mode_pyinstaller(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Dans l'exécutable gelé, la racine des ressources est le dossier ``_MEIPASS``."""
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert get_asset_path("icone.png") == tmp_path / "assets" / "icone.png"


def test_get_output_path_a_cote_de_la_source() -> None:
    """Sans dossier de sortie, le fichier converti est placé à côté de la source."""
    source = Path("C:/docs/rapport.pdf")
    assert get_output_path(source, "jpg") == Path("C:/docs/rapport.jpg")


def test_get_output_path_dans_le_dossier_choisi(tmp_path: Path) -> None:
    """Avec un dossier de sortie, le fichier converti y est placé."""
    source = Path("C:/docs/rapport.pdf")
    assert get_output_path(source, "jpg", tmp_path) == tmp_path / "rapport.jpg"


def test_get_output_path_normalise_l_extension() -> None:
    """L'extension cible est acceptée avec ou sans point, quelle que soit la casse."""
    source = Path("C:/docs/musique.wav")
    assert get_output_path(source, ".MP3") == Path("C:/docs/musique.mp3")
