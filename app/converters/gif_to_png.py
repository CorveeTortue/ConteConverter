"""Converter GIF → PNG : extrait la première frame d'un GIF en PNG."""

from pathlib import Path

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError


class GifToPngConverter(BaseConverter):
    """Convertit un GIF (statique ou animé) en PNG (sans perte, première frame).

    GIF est un format natif de Pillow, mais peut être animé (plusieurs
    frames). Contrairement à ``tiff_to_png.py`` (multipage → une sortie par
    page), on ne veut ICI que la première frame : ``image.seek(0)`` rend
    cette intention explicite (Pillow s'y trouve déjà par défaut à
    l'ouverture, mais l'appel documente que les frames suivantes sont
    délibérément ignorées, pas oubliées). Pas de réutilisation du helper
    partagé ``_pillow_convert.convertir_image_pillow`` : celui-ci ouvre et
    sauvegarde en un seul geste sans intermédiaire pour agir entre les deux
    (le ``seek`` explicite), et son aplatissement alpha ne concerne que les
    cibles sans transparence (JPG/JPEG) — jamais notre cas, la cible est
    PNG et conserve nativement le canal alpha, à l'image de ``bmp_to_png.py``.
    """

    label = "GIF → PNG"
    description = "Convertit un GIF en PNG (première frame, sans perte)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("gif", "png")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Extrait la première frame du GIF et l'enregistre en PNG."""
        from PIL import Image

        try:
            image = Image.open(input_path)
            image.seek(0)  # première frame uniquement, même si le GIF est animé
            image.load()
        except Exception as erreur:
            raise ConversionError(f"Image illisible : {erreur}") from erreur

        try:
            image.save(output_path, format="PNG")
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur

        self.report_progress(1.0)
