"""Converter HEIC → PNG : transcode une image HEIC/HEIF en PNG."""

from pathlib import Path

from app.converters._pillow_convert import convertir_image_pillow
from app.core.base import BaseConverter
from app.core.exceptions import ConversionError


class HeicToPngConverter(BaseConverter):
    """Convertit une image HEIC en PNG (sans perte, aucune option).

    Même patron que ``heic_to_jpg.py`` : PyMuPDF (``fitz.Pixmap``) ne sait pas
    lire le HEIC, le rendu est donc délégué au helper Pillow partagé
    ``_pillow_convert.convertir_image_pillow``. Le décodage HEIF est fourni
    par ``pillow-heif``, qui doit enregistrer son ouvreur auprès de Pillow
    (``register_heif_opener()``) avant toute ouverture d'image HEIC. PNG gère
    nativement la transparence : le canal alpha éventuel du HEIC source
    (rare) est préservé tel quel, comme pour ``webp_to_png.py``.
    """

    label = "HEIC → PNG"
    description = "Convertit une image HEIC en PNG (sans perte)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("heic", "png")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le HEIC en PNG."""
        try:
            from pillow_heif import register_heif_opener
        except ImportError as erreur:
            raise ConversionError(
                "pillow-heif n'est pas installé ou ne se charge pas "
                "(pip install pillow-heif)."
            ) from erreur

        register_heif_opener()

        convertir_image_pillow(self, input_path, output_path)
