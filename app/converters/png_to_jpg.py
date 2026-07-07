"""Converter PNG → JPG : transcode une image PNG en JPEG."""

from pathlib import Path

from app.converters._image_convert import convertir_image_raster
from app.converters._options import option_qualite
from app.core.base import BaseConverter


class PngToJpgConverter(BaseConverter):
    """Convertit un PNG en JPG.

    Si le PNG source a un canal alpha, la zone transparente est aplatie sur
    fond blanc (JPEG ne gère pas la transparence). Le rendu est délégué au
    helper partagé ``_image_convert.convertir_image_raster``.
    """

    label = "PNG → JPG"
    description = "Convertit une image PNG en JPG"
    supported_options = [option_qualite()]

    def __init__(self) -> None:
        super().__init__("png", "jpg")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le PNG en JPG à la qualité ``qualite``."""
        qualite = self._option_int(options, "qualite")
        convertir_image_raster(self, input_path, output_path, jpg_quality=qualite)
