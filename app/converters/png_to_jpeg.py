"""Converter PNG → JPEG : transcode une image PNG en JPEG."""

from pathlib import Path

from app.converters._image_convert import convertir_image_raster
from app.converters._options import option_qualite
from app.core.base import BaseConverter


class PngToJpegConverter(BaseConverter):
    """Convertit un PNG en JPEG.

    Format rigoureusement identique à PNG → JPG (seule l'extension change) :
    le rendu est mutualisé dans le helper partagé
    ``_image_convert.convertir_image_raster``, qui aplatit sur fond blanc la
    zone transparente d'un éventuel canal alpha (JPEG ne gère pas la
    transparence).
    """

    label = "PNG → JPEG"
    description = "Convertit une image PNG en JPEG"
    supported_options = [option_qualite()]

    def __init__(self) -> None:
        super().__init__("png", "jpeg")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le PNG en JPEG à la qualité ``qualite``."""
        qualite = self._option_int(options, "qualite")
        convertir_image_raster(self, input_path, output_path, jpg_quality=qualite)
