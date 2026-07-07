"""Registre central : découverte et accès aux converters de l'application."""

import importlib
import inspect
from collections.abc import Iterator

from app.core.base import BaseConverter

#: Package contenant les converters concrets.
CONVERTERS_PACKAGE = "app.converters"


def _iter_sous_classes(cls: type[BaseConverter]) -> Iterator[type[BaseConverter]]:
    """Parcourt récursivement toutes les sous-classes de ``cls``."""
    for sous_classe in cls.__subclasses__():
        yield sous_classe
        yield from _iter_sous_classes(sous_classe)


class ConverterRegistry:
    """Découvre les converters de ``app/converters/`` et les expose au GUI.

    La découverte repose sur l'import de ``app.converters`` (dont le
    ``__init__.py`` importe explicitement chaque module — compatible
    PyInstaller, contrairement à un scan du filesystem) puis sur le parcours
    des sous-classes concrètes de ``BaseConverter`` définies dans ce package.
    """

    def __init__(self) -> None:
        self._converters: dict[str, BaseConverter] = {}

    def discover(self) -> None:
        """(Re)construit le registre : une instance par converter concret trouvé."""
        importlib.import_module(CONVERTERS_PACKAGE)
        self._converters = {}
        for cls in _iter_sous_classes(BaseConverter):
            if inspect.isabstract(cls):
                continue
            if not cls.__module__.startswith(CONVERTERS_PACKAGE):
                continue
            converter = cls()
            self._converters[converter.label] = converter

    def all(self) -> list[BaseConverter]:
        """Retourne les converters découverts, triés par label."""
        return sorted(self._converters.values(), key=lambda c: c.label)

    def get(self, label: str) -> BaseConverter:
        """Retourne le converter portant ``label`` ; ``KeyError`` si inconnu."""
        try:
            return self._converters[label]
        except KeyError:
            raise KeyError(f"Aucun converter nommé « {label} »") from None
