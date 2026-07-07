"""Converter DOCX → PDF : convertit un document Word en PDF via PyMuPDF."""

from pathlib import Path

import fitz  # PyMuPDF

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.converters._docx_render import ouvrir_docx


class DocxToPdfConverter(BaseConverter):
    """Convertit un document Word (.docx OOXML) en PDF via PyMuPDF.

    PyMuPDF ouvre nativement le .docx et le convertit en PDF sans moteur
    bureautique externe (offline, pur Python). La fidélité de rendu est
    approximative sur les documents complexes (polices substituées, mise en
    page) : c'est une limitation connue de MuPDF, pas un bug.
    """

    label = "DOCX → PDF"
    description = "Convertit un document Word (DOCX) en PDF"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("docx", "pdf")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Ouvre le .docx, le convertit en flux PDF puis l'écrit sur disque."""
        with ouvrir_docx(input_path) as document:
            self.report_progress(0.5)
            try:
                octets_pdf = document.convert_to_pdf()
            except Exception as erreur:
                raise ConversionError(f"Conversion PDF impossible : {erreur}") from erreur
        try:
            with fitz.open("pdf", octets_pdf) as pdf:
                pdf.save(output_path)
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur
        self.report_progress(1.0)
