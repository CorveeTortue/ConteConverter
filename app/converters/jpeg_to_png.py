"""Converter JPEG → PNG : transcode une image JPEG en PNG."""

from pathlib import Path

from app.converters._image_convert import convertir_image_raster
from app.core.base import BaseConverter


class JpegToPngConverter(BaseConverter):
    """Convertit un JPEG en PNG (sans perte, aucune option).

    JPG et JPEG désignent le même format (seule l'extension diffère) : ce
    converter est la symétrie de ``png_to_jpeg`` déjà présent, comme
    ``jpg_to_png`` l'est de ``png_to_jpg``. Aucun aplatissement n'est
    nécessaire : un JPEG n'a pas de canal alpha, et la cible PNG gère de
    toute façon la transparence. Le rendu est délégué au helper partagé
    ``_image_convert.convertir_image_raster``.
    """

    label = "JPEG → PNG"
    description = "Convertit une image JPEG en PNG (sans perte)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("jpeg", "png")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le JPEG en PNG."""
        convertir_image_raster(self, input_path, output_path)
