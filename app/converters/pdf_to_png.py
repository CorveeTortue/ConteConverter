"""Converter PDF → PNG : rend chaque page du PDF en image PNG."""

from pathlib import Path

import fitz  # PyMuPDF

from app.converters._options import option_dpi
from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.utils.paths import chemin_page


class PdfToPngConverter(BaseConverter):
    """Convertit chaque page d'un PDF en PNG, avec le suffixe ``_pageN``.

    Pour ``sortie.png`` demandé, produit ``sortie_page1.png``,
    ``sortie_page2.png``, etc. Aucune option de qualité (PNG sans perte).
    La progression est signalée page par page.
    """

    label = "PDF → PNG"
    description = "Convertit chaque page d'un PDF en image PNG"
    supported_options = [option_dpi()]

    def __init__(self) -> None:
        super().__init__("pdf", "png")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Rend chaque page en PNG à la résolution ``dpi``."""
        dpi = self._option_int(options, "dpi")
        try:
            document = fitz.open(input_path)
        except Exception as erreur:
            raise ConversionError(f"PDF illisible : {erreur}") from erreur
        with document:
            if document.needs_pass:
                raise ConversionError("PDF protégé par mot de passe.")
            if document.page_count == 0:
                raise ConversionError("Le PDF ne contient aucune page.")
            for index, page in enumerate(document, start=1):
                pixmap = page.get_pixmap(dpi=dpi)
                page_path = chemin_page(output_path, index)
                try:
                    pixmap.save(page_path)
                except Exception as erreur:
                    raise ConversionError(
                        f"Impossible d'écrire {page_path} : {erreur}"
                    ) from erreur
                self.report_progress(index / document.page_count)
