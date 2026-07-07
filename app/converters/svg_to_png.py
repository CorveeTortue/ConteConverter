"""Converter SVG → PNG : rend un fichier SVG en image PNG."""

from pathlib import Path

import fitz  # PyMuPDF

from app.converters._options import option_dpi
from app.core.base import BaseConverter
from app.core.exceptions import ConversionError


class SvgToPngConverter(BaseConverter):
    """Convertit un fichier SVG en PNG.

    Un SVG ne comporte qu'une seule page : la sortie est directe, sans
    suffixe ``_pageN``. Aucune option de qualité (PNG sans perte).
    """

    label = "SVG → PNG"
    description = "Rend un fichier SVG en image PNG"
    supported_options = [option_dpi()]

    def __init__(self) -> None:
        super().__init__("svg", "png")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Rend le SVG en PNG à la résolution ``dpi``."""
        dpi = self._option_int(options, "dpi")
        try:
            document = fitz.open(input_path, filetype="svg")
        except Exception as erreur:
            raise ConversionError(f"SVG illisible : {erreur}") from erreur
        with document:
            if document.page_count == 0:
                raise ConversionError("Le SVG ne contient aucune page.")
            pixmap = document[0].get_pixmap(dpi=dpi)
            try:
                pixmap.save(output_path)
            except Exception as erreur:
                raise ConversionError(
                    f"Impossible d'écrire {output_path} : {erreur}"
                ) from erreur
            self.report_progress(1.0)
