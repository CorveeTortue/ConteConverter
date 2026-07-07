"""Converter JPG → WebP : transcode une image JPG en WebP."""

from pathlib import Path

from app.converters._options import option_qualite
from app.converters._pillow_convert import convertir_image_pillow
from app.core.base import BaseConverter


class JpgToWebpConverter(BaseConverter):
    """Convertit une image JPG en WebP.

    Même famille que ``png_to_webp.py`` : PyMuPDF ne sait pas ENCODER le
    WebP, le rendu est donc délégué au helper Pillow partagé
    ``_pillow_convert.convertir_image_pillow``. Contrairement au PNG, une
    source JPG n'a jamais de canal alpha (toujours RGB) : aucun
    aplatissement de transparence n'est nécessaire ici.
    """

    label = "JPG → WebP"
    description = "Convertit une image JPG en WebP"
    supported_options = [option_qualite(label="Qualité WebP")]

    def __init__(self) -> None:
        super().__init__("jpg", "webp")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le JPG en WebP à la qualité ``qualite``."""
        qualite = self._option_int(options, "qualite")
        convertir_image_pillow(self, input_path, output_path, jpg_quality=qualite)
