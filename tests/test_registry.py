"""Tests du registre des converters (app/core/registry.py)."""

from pathlib import Path

import pytest

from app.core.base import BaseConverter
from app.core.registry import CONVERTERS_PACKAGE, ConverterRegistry


def _converter_factice(nom_label: str) -> type[BaseConverter]:
    """Fabrique une sous-classe concrète rattachée au package des converters."""

    class Factice(BaseConverter):
        label = nom_label
        description = "Converter factice pour les tests"

        def __init__(self) -> None:
            super().__init__("txt", "out")

        def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
            pass

    # Simule une définition dans app/converters/, condition de la découverte.
    Factice.__module__ = f"{CONVERTERS_PACKAGE}.factice"
    return Factice


def test_les_converters_reels_sont_decouverts() -> None:
    """Les converters du package app/converters/ sont découverts."""
    registre = ConverterRegistry()
    registre.discover()
    labels = [c.label for c in registre.all()]
    assert "PDF → JPG" in labels
    assert "WAV → MP3" in labels


def test_decouverte_d_un_converter_concret() -> None:
    """Une sous-classe concrète du package des converters est découverte."""
    classe = _converter_factice("TXT → OUT (test)")
    registre = ConverterRegistry()

    registre.discover()

    labels = [c.label for c in registre.all()]
    assert "TXT → OUT (test)" in labels
    assert isinstance(registre.get("TXT → OUT (test)"), classe)


def test_les_classes_hors_package_sont_ignorees() -> None:
    """Une sous-classe définie ailleurs (ex. dans un test) n'est pas découverte."""

    class HorsPackage(BaseConverter):
        label = "HORS PACKAGE"
        description = "Ne doit pas être découvert"

        def __init__(self) -> None:
            super().__init__("txt", "out")

        def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
            pass

    registre = ConverterRegistry()
    registre.discover()

    assert "HORS PACKAGE" not in [c.label for c in registre.all()]


def test_les_classes_abstraites_sont_ignorees() -> None:
    """Une ABC intermédiaire du package des converters n'est pas instanciée."""

    class Intermediaire(BaseConverter):
        label = "ABSTRAITE"
        description = "ABC intermédiaire"

    Intermediaire.__module__ = f"{CONVERTERS_PACKAGE}.intermediaire"

    registre = ConverterRegistry()
    registre.discover()

    assert "ABSTRAITE" not in [c.label for c in registre.all()]


def test_discover_est_idempotent() -> None:
    """Deux découvertes successives ne dupliquent pas les converters."""
    classe = _converter_factice("TXT → OUT (idempotence)")  # noqa: F841 — référence forte
    registre = ConverterRegistry()

    registre.discover()
    registre.discover()

    labels = [c.label for c in registre.all()]
    assert labels.count("TXT → OUT (idempotence)") == 1


def test_get_label_inconnu_leve_keyerror() -> None:
    """Demander un label inconnu lève une KeyError explicite."""
    registre = ConverterRegistry()
    registre.discover()

    with pytest.raises(KeyError, match="inconnu"):
        registre.get("inconnu")
