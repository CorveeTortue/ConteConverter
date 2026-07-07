"""Converter JPG → ICO : produit une icône Windows multi-tailles depuis un JPG."""

from pathlib import Path

from app.converters import _ico_convert
from app.core.base import BaseConverter


class JpgToIcoConverter(BaseConverter):
    """Convertit une image JPG en icône Windows (.ico) multi-résolutions.

    Délègue le cœur de la conversion au helper partagé
    ``_ico_convert.convertir_vers_ico`` (commun avec le jumeau PNG → ICO).
    Une source JPG est toujours décodée en mode ``"RGB"`` par Pillow (pas de
    canal alpha) ; la conversion en ``"RGBA"`` faite par le helper produit
    donc simplement une icône opaque, ce qui est le comportement attendu.
    """

    label = "JPG → ICO"
    description = "Convertit une image JPG en icône Windows"
    supported_options: list[dict[str, object]] = []

    #: Tailles fixes encodées dans l'icône, du plus petit au plus grand.
    TAILLES_ICO = [(16, 16), (32, 32), (48, 48), (256, 256)]

    def __init__(self) -> None:
        super().__init__("jpg", "ico")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Convertit le JPG en icône Windows contenant les tailles ``TAILLES_ICO``."""
        _ico_convert.convertir_vers_ico(input_path, output_path, self.TAILLES_ICO)
        self.report_progress(1.0)
