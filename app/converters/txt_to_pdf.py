"""Converter TXT → PDF : met en page un fichier texte en PDF paginé."""

from pathlib import Path

from app.core.base import BaseConverter
from app.converters._txt_render import rendre_pdf


class TxtToPdfConverter(BaseConverter):
    """Met en page un fichier texte brut en PDF, avec pagination automatique.

    Le rendu (pagination, police, découpe des lignes) est délégué au helper
    partagé ``rendre_pdf``, mutualisé avec TXT → PNG/JPG/JPEG.
    """

    label = "TXT → PDF"
    description = "Met en page un fichier texte en PDF paginé"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("txt", "pdf")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Lit le texte, le met en page et sauvegarde le PDF obtenu."""
        rendre_pdf(self, input_path, output_path)
