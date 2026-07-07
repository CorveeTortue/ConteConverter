"""Converter TXT → PNG : rend un fichier texte en image(s) PNG, une par page."""

from pathlib import Path

from app.core.base import BaseConverter
from app.converters._options import option_dpi
from app.converters._txt_render import rendre_images


class TxtToPngConverter(BaseConverter):
    """Rend chaque page du texte mis en page en PNG, avec le suffixe ``_pageN``.

    Pour ``sortie.png`` demandé, produit ``sortie_page1.png``,
    ``sortie_page2.png``, etc. Aucune option de qualité (PNG sans perte). Le
    rendu est délégué au helper partagé ``rendre_images``.
    """

    label = "TXT → PNG"
    description = "Rend un fichier texte en image(s) PNG, une par page"
    supported_options = [option_dpi()]

    def __init__(self) -> None:
        super().__init__("txt", "png")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Met en page le texte puis rasterise chaque page en PNG à la résolution ``dpi``."""
        dpi = self._option_int(options, "dpi")
        rendre_images(self, input_path, output_path, dpi)
