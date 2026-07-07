"""Converter HEIC → JPG : transcode une image HEIC/HEIF en JPEG."""

from pathlib import Path

from app.converters._options import option_qualite
from app.converters._pillow_convert import convertir_image_pillow
from app.core.base import BaseConverter
from app.core.exceptions import ConversionError


class HeicToJpgConverter(BaseConverter):
    """Convertit une image HEIC en JPG.

    PyMuPDF (``fitz.Pixmap``) ne sait pas lire le HEIC : le rendu est donc
    délégué au helper Pillow partagé ``_pillow_convert.convertir_image_pillow``,
    comme pour ``webp_to_jpg.py``. Le décodage HEIF est fourni par
    ``pillow-heif``, qui doit enregistrer son ouvreur auprès de Pillow
    (``register_heif_opener()``) avant toute ouverture d'image HEIC. Le HEIC
    est toujours RGB/RGBA (jamais en mode palette), donc le piège Pillow du
    mode ``"P"`` transparent ne s'applique pas ici.
    """

    label = "HEIC → JPG"
    description = "Convertit une image HEIC en JPG"
    supported_options = [option_qualite()]

    def __init__(self) -> None:
        super().__init__("heic", "jpg")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le HEIC en JPG à la qualité ``qualite``."""
        try:
            from pillow_heif import register_heif_opener
        except ImportError as erreur:
            raise ConversionError(
                "pillow-heif n'est pas installé ou ne se charge pas "
                "(pip install pillow-heif)."
            ) from erreur

        register_heif_opener()

        qualite = self._option_int(options, "qualite")
        convertir_image_pillow(self, input_path, output_path, jpg_quality=qualite)
