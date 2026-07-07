"""Converter WebP → JPG : transcode une image WebP en JPEG."""

from pathlib import Path

from app.converters._options import option_qualite
from app.converters._pillow_convert import convertir_image_pillow
from app.core.base import BaseConverter


class WebpToJpgConverter(BaseConverter):
    """Convertit une image WebP en JPG.

    PyMuPDF (``fitz.Pixmap``) ne sait pas lire le WebP (``FzErrorFormat
    code=7``) : le rendu est donc délégué au helper Pillow partagé
    ``_pillow_convert.convertir_image_pillow`` plutôt qu'au helper PyMuPDF
    ``_image_convert.convertir_image_raster`` utilisé par les autres
    converters raster. Si le WebP source a un canal alpha, la zone
    transparente est aplatie sur fond blanc (JPEG ne gère pas la
    transparence).
    """

    label = "WebP → JPG"
    description = "Convertit une image WebP en JPG"
    supported_options = [option_qualite()]

    def __init__(self) -> None:
        super().__init__("webp", "jpg")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le WebP en JPG à la qualité ``qualite``."""
        qualite = self._option_int(options, "qualite")
        convertir_image_pillow(self, input_path, output_path, jpg_quality=qualite)
