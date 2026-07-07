"""Tests du numéro de version de l'application (app/version.py)."""

import re

from app.version import VERSION

#: Format semver strict attendu : ``X.Y.Z`` (entiers séparés par des points).
MOTIF_SEMVER = r"^\d+\.\d+\.\d+$"


def test_version_est_une_chaine_non_vide() -> None:
    """``VERSION`` est une chaîne de caractères non vide."""
    assert isinstance(VERSION, str)
    assert VERSION != ""


def test_version_respecte_le_format_semver() -> None:
    """``VERSION`` respecte le format semver ``X.Y.Z``."""
    assert re.match(MOTIF_SEMVER, VERSION) is not None
