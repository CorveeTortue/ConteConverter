"""Converter DOCX → JPEG : rend chaque page du document Word en image JPEG.

Format rigoureusement identique à DOCX → JPG : seule l'extension de sortie
(.jpeg) change. Le rendu est mutualisé dans le helper partagé.
"""

from pathlib import Path

from app.core.base import BaseConverter
from app.converters._docx_render import rasteriser_en_images
from app.converters._options import option_dpi, option_qualite


class DocxToJpegConverter(BaseConverter):
    """Rend chaque page d'un .docx en JPEG, avec le suffixe ``_pageN``.

    Identique à DOCX → JPG, extension de sortie ``.jpeg``. Le rendu est
    délégué au helper partagé ``rasteriser_en_images``.
    """

    label = "DOCX → JPEG"
    description = "Convertit chaque page d'un document Word (DOCX) en image JPEG"
    supported_options = [option_dpi(), option_qualite()]

    def __init__(self) -> None:
        super().__init__("docx", "jpeg")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Rasterise chaque page en JPEG à la résolution ``dpi`` et qualité ``qualite``."""
        dpi = self._option_int(options, "dpi")
        qualite = self._option_int(options, "qualite")
        rasteriser_en_images(self, input_path, output_path, dpi, qualite)
