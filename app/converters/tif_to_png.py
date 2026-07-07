"""Converter TIFF (.tif) → PNG : transcode un TIFF (mono ou multipage) en PNG."""

from pathlib import Path

from app.converters._tiff_render import convertir_tiff_en_png
from app.core.base import BaseConverter


class TifToPngConverter(BaseConverter):
    """Convertit un TIFF (.tif, mono ou multipage) en PNG (sans perte, aucune option).

    Jumeau d'extension strict de ``tiff_to_png.py`` (même format TIFF, même
    bibliothèque Pillow native, même comportement multipage) : le rendu est
    délégué au helper partagé ``convertir_tiff_en_png`` (mutualisé avec
    TIFF → PNG), plus de report manuel des corrections entre les deux.
    Un TIFF peut contenir plusieurs pages (frames) : dans ce cas, chaque
    page produit une sortie ``<stem>_pageN.png`` distincte, à l'image de
    ``pdf_to_png.py``. Un TIFF mono-page produit directement le fichier de
    sortie demandé, sans suffixe.
    """

    label = "TIFF (.tif) → PNG"
    description = "Convertit un TIFF .tif (mono ou multipage) en PNG (sans perte)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("tif", "png")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Transcode le TIFF en PNG, une sortie par page si multipage."""
        convertir_tiff_en_png(self, input_path, output_path)
