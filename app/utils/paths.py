"""Helpers de chemins, compatibles développement et exécutable PyInstaller."""

import sys
from pathlib import Path

#: Racine du projet en développement (dossier contenant ``app/`` et ``assets/``).
_RACINE_PROJET = Path(__file__).resolve().parents[2]


def _base_path() -> Path:
    """Racine des ressources : dossier d'extraction PyInstaller ou racine du projet.

    Dans un exécutable PyInstaller, les ressources embarquées sont extraites
    dans le dossier temporaire exposé par ``sys._MEIPASS``.
    """
    return Path(getattr(sys, "_MEIPASS", _RACINE_PROJET))


def get_asset_path(*parts: str) -> Path:
    """Retourne le chemin absolu d'une ressource du dossier ``assets/``.

    Exemple : ``get_asset_path("ffmpeg", "ffmpeg.exe")``. Fonctionne en
    développement comme dans l'exécutable PyInstaller.
    """
    return Path(_base_path(), "assets", *parts)


def get_output_path(input_path: Path, target_ext: str, output_dir: Path | None = None) -> Path:
    """Construit le chemin du fichier converti.

    Même nom que la source avec l'extension cible (normalisée sans point,
    en minuscules), placé dans ``output_dir`` si fourni, sinon à côté du
    fichier source.
    """
    dossier = output_dir if output_dir is not None else input_path.parent
    return dossier / f"{input_path.stem}.{target_ext.lstrip('.').lower()}"


def chemin_page(output_path: Path, index: int) -> Path:
    """Construit le chemin de sortie d'une page d'un document multipage.

    Insère le suffixe ``_pageN`` juste avant l'extension de ``output_path``
    (ex. ``sortie.png`` avec ``index=2`` donne ``sortie_page2.png``), utilisé
    par les converters qui produisent une image par page (PDF, DOCX, TXT).
    """
    return output_path.with_stem(f"{output_path.stem}_page{index}")
