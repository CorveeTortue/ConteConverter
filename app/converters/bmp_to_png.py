"""Converter BMP → PNG : transcode une image BMP en PNG."""

from pathlib import Path

from app.converters._pillow_convert import convertir_image_pillow
from app.core.base import BaseConverter


class BmpToPngConverter(BaseConverter):
    """Convertit une image BMP en PNG (sans perte, aucune option).

    BMP est un format natif de Pillow : le rendu est délégué au helper
    partagé ``_pillow_convert.convertir_image_pillow`` (même patron que
    ``webp_to_png.py``) plutôt qu'au helper PyMuPDF
    ``_image_convert.convertir_image_raster``. PNG gère nativement la
    transparence : aucun aplatissement n'est nécessaire dans le cas
    (rare) où le BMP source porterait un canal alpha.
    """

    label = "BMP → PNG"
    description = "Convertit une image BMP en PNG (sans perte)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("bmp", "png")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le BMP en PNG."""
        convertir_image_pillow(self, input_path, output_path)
