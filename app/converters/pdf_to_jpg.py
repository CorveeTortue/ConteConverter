"""Converter PDF → JPG : rend chaque page du PDF en image JPEG."""

from pathlib import Path

import fitz  # PyMuPDF

from app.converters._options import option_dpi, option_qualite
from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.utils.paths import chemin_page


class PdfToJpgConverter(BaseConverter):
    """Convertit chaque page d'un PDF en JPG, avec le suffixe ``_pageN``.

    Pour ``sortie.jpg`` demandé, produit ``sortie_page1.jpg``,
    ``sortie_page2.jpg``, etc. La progression est signalée page par page.
    """

    label = "PDF → JPG"
    description = "Convertit chaque page d'un PDF en image JPG"
    supported_options = [option_dpi(), option_qualite()]

    def __init__(self) -> None:
        super().__init__("pdf", "jpg")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Rend chaque page en JPG à la résolution ``dpi`` et qualité ``qualite``."""
        dpi = self._option_int(options, "dpi")
        qualite = self._option_int(options, "qualite")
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
                    pixmap.save(page_path, jpg_quality=qualite)
                except Exception as erreur:
                    raise ConversionError(
                        f"Impossible d'écrire {page_path} : {erreur}"
                    ) from erreur
                self.report_progress(index / document.page_count)
