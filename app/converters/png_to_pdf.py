"""Converter PNG → PDF : regroupe plusieurs images sélectionnées en un seul PDF."""

from pathlib import Path

from app.converters._images_pdf import regrouper_en_pdf
from app.core.base import BaseConverter


class PngToPdfConverter(BaseConverter):
    """Regroupe plusieurs PNG sélectionnés dans un seul PDF, une image par page.

    Les images sont insérées dans l'ordre reçu (non trié : le tri, s'il a lieu,
    est fait en amont par le GUI). Chaque page du PDF final reprend les
    dimensions de l'image source correspondante. L'assemblage est délégué au
    helper partagé ``regrouper_en_pdf`` (mutualisé avec JPG → PDF).
    """

    label = "PNG → PDF"
    description = "Regroupe plusieurs images PNG sélectionnées dans un seul PDF (une image par page)"
    supported_options: list[dict[str, object]] = []
    regroupe_lot = True

    def __init__(self) -> None:
        super().__init__("png", "pdf")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Convertit un unique PNG en PDF d'une page (délègue à ``convert_groupe``)."""
        self.convert_groupe([input_path], output_path, options)

    def convert_groupe(
        self, input_paths: list[Path], output_path: Path, options: dict[str, object]
    ) -> None:
        """Assemble les images, dans l'ordre reçu, en un seul PDF (une page chacune)."""
        regrouper_en_pdf(self, input_paths, output_path)
