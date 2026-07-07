"""Converter DOCX → TXT : extrait le texte natif d'un document Word."""

from pathlib import Path

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.converters._constantes import SEPARATEUR_PAGE
from app.converters._docx_render import ouvrir_docx


class DocxToTxtConverter(BaseConverter):
    """Extrait le texte d'un .docx vers un .txt UTF-8, pages séparées par ``\\f``.

    Contrairement à PDF → TXT, aucun repli OCR : un .docx contient toujours du
    texte natif. Un document sans aucun texte extractible est un échec attendu
    (``ConversionError``).
    """

    label = "DOCX → TXT"
    description = "Extrait le texte d'un document Word (DOCX) vers un fichier texte (TXT)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("docx", "txt")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Concatène le texte de chaque page, séparé par ``\\f``, et l'écrit en UTF-8."""
        with ouvrir_docx(input_path) as document:
            textes_pages: list[str] = []
            for index, page in enumerate(document, start=1):
                textes_pages.append(page.get_text())
                self.report_progress(index / document.page_count)
            if not any(texte.strip() for texte in textes_pages):
                raise ConversionError("Le document ne contient aucun texte.")
            texte_complet = SEPARATEUR_PAGE.join(textes_pages)
        try:
            output_path.write_text(texte_complet, encoding="utf-8")
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur
