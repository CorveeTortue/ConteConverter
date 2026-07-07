"""Converter TXT → JPG : rend un fichier texte en image(s) JPG, une par page."""

from pathlib import Path

from app.core.base import BaseConverter
from app.converters._options import option_dpi, option_qualite
from app.converters._txt_render import rendre_images


class TxtToJpgConverter(BaseConverter):
    """Rend chaque page du texte mis en page en JPG, avec le suffixe ``_pageN``.

    Pour ``sortie.jpg`` demandé, produit ``sortie_page1.jpg``,
    ``sortie_page2.jpg``, etc. Le rendu est délégué au helper partagé
    ``rendre_images`` (mutualisé avec TXT → JPEG).
    """

    label = "TXT → JPG"
    description = "Rend un fichier texte en image(s) JPG, une par page"
    supported_options = [option_dpi(), option_qualite()]

    def __init__(self) -> None:
        super().__init__("txt", "jpg")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Met en page le texte puis rasterise chaque page en JPG (résolution ``dpi``, qualité ``qualite``)."""
        dpi = self._option_int(options, "dpi")
        qualite = self._option_int(options, "qualite")
        rendre_images(self, input_path, output_path, dpi, qualite)
