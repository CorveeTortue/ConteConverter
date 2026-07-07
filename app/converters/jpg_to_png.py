"""Converter JPG → PNG : transcode une image JPG en PNG."""

from pathlib import Path

from app.converters._image_convert import convertir_image_raster
from app.core.base import BaseConverter


class JpgToPngConverter(BaseConverter):
    """Convertit un JPG en PNG (sans perte, aucune option).

    Aucun aplatissement n'est nécessaire : un JPG n'a pas de canal alpha, et
    la cible PNG gère de toute façon la transparence. Le rendu est délégué
    au helper partagé ``_image_convert.convertir_image_raster``.
    """

    label = "JPG → PNG"
    description = "Convertit une image JPG en PNG (sans perte)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("jpg", "png")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le JPG en PNG."""
        convertir_image_raster(self, input_path, output_path)
