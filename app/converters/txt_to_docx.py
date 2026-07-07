"""Converter TXT → DOCX : transforme un fichier texte en document Word."""

from pathlib import Path

from docx import Document

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.converters._txt_render import lire_texte


class TxtToDocxConverter(BaseConverter):
    """Convertit un fichier texte brut en document Word (.docx).

    Chaque ligne du fichier source devient un paragraphe du document, y
    compris les lignes vides, afin de préserver la mise en page d'origine.
    Repose sur ``python-docx`` (import ``docx``), sans dépendance bureautique.
    """

    label = "TXT → DOCX"
    description = "Convertit un fichier texte en document Word (.docx)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("txt", "docx")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Lit le texte, crée un paragraphe par ligne et sauvegarde le DOCX obtenu."""
        texte = lire_texte(input_path)
        texte_normalise = texte.replace("\r\n", "\n").replace("\r", "\n")
        document = Document()
        for ligne in texte_normalise.split("\n"):
            document.add_paragraph(ligne)
        try:
            document.save(str(output_path))
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur
        self.report_progress(1.0)
