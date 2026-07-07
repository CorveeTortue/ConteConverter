"""Fabriques d'options « slider » partagées entre converters.

Mutualise trois specs d'option répétées quasi verbatim dans ~15 converters
(qualité JPEG/WebP, DPI, débit audio). Chaque fabrique renvoie un dict NEUF
à chaque appel : jamais de dict partagé mutable au niveau module, pour que
chaque converter possède sa propre instance dans ``supported_options``. On
évite délibérément une classe de base commune, comme pour les autres
helpers de ce paquet : ce ne sont que des fonctions pures, non découvertes
par ``registry.discover()`` (préfixe ``_``).
"""


def option_qualite(label: str = "Qualité JPEG") -> dict[str, object]:
    """Construit la spec d'option slider de qualité (10-100, défaut 90)."""
    return {"name": "qualite", "label": label, "type": "slider", "min": 10, "max": 100, "default": 90}


def option_dpi() -> dict[str, object]:
    """Construit la spec d'option slider de résolution DPI (72-300, défaut 150)."""
    return {"name": "dpi", "label": "Résolution (DPI)", "type": "slider", "min": 72, "max": 300, "default": 150}


def option_bitrate() -> dict[str, object]:
    """Construit la spec d'option slider de débit audio (64-320 kbps, défaut 192)."""
    return {
        "name": "bitrate_kbps",
        "label": "Débit (kbps)",
        "type": "slider",
        "min": 64,
        "max": 320,
        "default": 192,
    }
