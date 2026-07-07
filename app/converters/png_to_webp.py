"""Converter PNG → WebP : transcode une image PNG en WebP."""

from pathlib import Path

from app.converters._options import option_qualite
from app.converters._pillow_convert import convertir_image_pillow
from app.core.base import BaseConverter


class PngToWebpConverter(BaseConverter):
    """Convertit une image PNG en WebP.

    PyMuPDF sait bien lire le PNG source, mais ``fitz.Pixmap.save()`` ne sait
    pas ENCODER le WebP (seul le décodage manque pour le WebP en entrée, cf.
    ``webp_to_jpg.py`` ; en sortie, MuPDF n'a tout simplement pas cet
    encodeur) : le rendu est donc délégué, comme pour les autres converters
    de la famille WebP, au helper Pillow partagé
    ``_pillow_convert.convertir_image_pillow`` plutôt qu'au helper PyMuPDF
    ``_image_convert.convertir_image_raster``. WebP gère l'alpha nativement :
    le helper n'aplatit la transparence que pour les cibles JPG/JPEG, donc un
    PNG transparent produit un WebP transparent.
    """

    label = "PNG → WebP"
    description = "Convertit une image PNG en WebP"
    supported_options = [option_qualite(label="Qualité WebP")]

    def __init__(self) -> None:
        super().__init__("png", "webp")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le PNG en WebP à la qualité ``qualite``."""
        qualite = self._option_int(options, "qualite")
        convertir_image_pillow(self, input_path, output_path, jpg_quality=qualite)
