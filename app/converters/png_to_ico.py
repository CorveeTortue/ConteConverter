"""Converter PNG → ICO : produit une icône Windows multi-tailles depuis un PNG."""

from pathlib import Path

from app.converters import _ico_convert
from app.core.base import BaseConverter


class PngToIcoConverter(BaseConverter):
    """Convertit une image PNG en icône Windows (.ico) multi-résolutions.

    Délègue le cœur de la conversion au helper partagé
    ``_ico_convert.convertir_vers_ico`` (commun avec le jumeau JPG → ICO) :
    Pillow encode plusieurs résolutions dans un seul fichier via l'argument
    ``sizes``, après conversion de l'image en ``"RGBA"`` — nécessaire
    notamment pour les PNG8 en mode ``"P"`` avec transparence
    (``image.info["transparency"]``), qui ne portent pas de canal alpha
    explicite tant qu'on ne convertit pas (piège Images/Pillow déjà
    documenté pour ce mode).
    """

    label = "PNG → ICO"
    description = "Convertit une image PNG en icône Windows"
    supported_options: list[dict[str, object]] = []

    #: Tailles fixes encodées dans l'icône, du plus petit au plus grand.
    TAILLES_ICO = [(16, 16), (32, 32), (48, 48), (256, 256)]

    def __init__(self) -> None:
        super().__init__("png", "ico")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Convertit le PNG en icône Windows contenant les tailles ``TAILLES_ICO``."""
        _ico_convert.convertir_vers_ico(input_path, output_path, self.TAILLES_ICO)
        self.report_progress(1.0)
