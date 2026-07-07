"""Converter DOCX → JPG : rend chaque page du document Word en image JPEG."""

from pathlib import Path

from app.core.base import BaseConverter
from app.converters._docx_render import rasteriser_en_images
from app.converters._options import option_dpi, option_qualite


class DocxToJpgConverter(BaseConverter):
    """Rend chaque page d'un .docx en JPG, avec le suffixe ``_pageN``.

    Pour ``sortie.jpg`` demandé, produit ``sortie_page1.jpg``,
    ``sortie_page2.jpg``, etc. Le rendu est délégué au helper partagé
    ``rasteriser_en_images`` (mutualisé avec DOCX → JPEG).
    """

    label = "DOCX → JPG"
    description = "Convertit chaque page d'un document Word (DOCX) en image JPG"
    supported_options = [option_dpi(), option_qualite()]

    def __init__(self) -> None:
        super().__init__("docx", "jpg")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Rasterise chaque page en JPG à la résolution ``dpi`` et qualité ``qualite``."""
        dpi = self._option_int(options, "dpi")
        qualite = self._option_int(options, "qualite")
        rasteriser_en_images(self, input_path, output_path, dpi, qualite)
