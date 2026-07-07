"""Converter WebP → PNG : transcode une image WebP en PNG."""

from pathlib import Path

from app.converters._pillow_convert import convertir_image_pillow
from app.core.base import BaseConverter


class WebpToPngConverter(BaseConverter):
    """Convertit une image WebP en PNG (sans perte, aucune option).

    PyMuPDF (``fitz.Pixmap``) ne sait pas lire le WebP (``FzErrorFormat
    code=7``) : le rendu est donc délégué au helper Pillow partagé
    ``_pillow_convert.convertir_image_pillow`` plutôt qu'au helper PyMuPDF
    ``_image_convert.convertir_image_raster`` utilisé par les autres
    converters raster. PNG gère nativement la transparence : aucun
    aplatissement n'est nécessaire, le canal alpha éventuel du WebP source
    est préservé tel quel.
    """

    label = "WebP → PNG"
    description = "Convertit une image WebP en PNG (sans perte)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("webp", "png")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le WebP en PNG."""
        convertir_image_pillow(self, input_path, output_path)
