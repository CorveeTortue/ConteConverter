"""Converter TXT → JPEG : rend un fichier texte en image(s) JPEG, une par page.

Format rigoureusement identique à TXT → JPG : seule l'extension de sortie
(.jpeg) change. Le rendu est mutualisé dans le helper partagé.
"""

from pathlib import Path

from app.core.base import BaseConverter
from app.converters._options import option_dpi, option_qualite
from app.converters._txt_render import rendre_images


class TxtToJpegConverter(BaseConverter):
    """Rend chaque page du texte mis en page en JPEG, avec le suffixe ``_pageN``.

    Identique à TXT → JPG, JPEG = JPG. Le rendu est délégué au helper
    partagé ``rendre_images``.
    """

    label = "TXT → JPEG"
    description = "Rend un fichier texte en image(s) JPEG, une par page"
    supported_options = [option_dpi(), option_qualite()]

    def __init__(self) -> None:
        super().__init__("txt", "jpeg")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Met en page le texte puis rasterise chaque page en JPEG (résolution ``dpi``, qualité ``qualite``)."""
        dpi = self._option_int(options, "dpi")
        qualite = self._option_int(options, "qualite")
        rendre_images(self, input_path, output_path, dpi, qualite)
