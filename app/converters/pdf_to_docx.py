"""Converter PDF → DOCX : convertit un PDF en document Word éditable."""

from pathlib import Path

import fitz  # PyMuPDF

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError


class PdfToDocxConverter(BaseConverter):
    """Convertit un PDF en document Word (DOCX) éditable via pdf2docx.

    Ne gère pas les PDF scannés (sans texte extractible) : cela nécessiterait
    un OCR, non pris en charge ici. La progression est grossière (0.2 après
    les pré-contrôles, 1.0 en fin de conversion) car pdf2docx ne fournit pas
    de callback par page.
    """

    label = "PDF → DOCX"
    description = "Convertit un PDF en document Word (DOCX) éditable"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("pdf", "docx")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Vérifie le PDF puis délègue la conversion à pdf2docx."""
        try:
            document = fitz.open(input_path)
        except Exception as erreur:
            raise ConversionError(f"PDF illisible : {erreur}") from erreur
        with document:
            if document.needs_pass:
                raise ConversionError("PDF protégé par mot de passe.")
            if document.page_count == 0:
                raise ConversionError("Le PDF ne contient aucune page.")
            if not any(page.get_text().strip() for page in document):
                raise ConversionError(
                    "Aucun texte extractible dans ce PDF (document scanné ?) : "
                    "la conversion en DOCX nécessiterait un OCR, non pris en charge."
                )
        # Le document fitz doit être refermé (bloc with ci-dessus) avant
        # d'appeler pdf2docx, qui rouvre lui-même le fichier source.
        self.report_progress(0.2)

        # Import paresseux : charger pdf2docx charge aussi opencv/numpy,
        # ce qui ralentirait le démarrage de l'application via
        # registry.discover(). PyInstaller détecte quand même les imports
        # situés dans les corps de fonctions, donc pas de souci de packaging.
        from pdf2docx import Converter

        cv = Converter(str(input_path))
        try:
            cv.convert(str(output_path))
        except Exception as erreur:
            raise ConversionError(f"Échec de la conversion DOCX : {erreur}") from erreur
        finally:
            cv.close()
        self.report_progress(1.0)
