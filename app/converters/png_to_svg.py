"""Converter PNG → SVG : encapsule le PNG dans un SVG via un wrapper base64."""

import base64
from pathlib import Path

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError

#: Signature binaire attestant qu'un fichier est bien un PNG.
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"
#: Taille minimale (octets) pour couvrir la signature PNG et le bloc IHDR
#: (largeur/hauteur), nécessaire avant de lire ``octets[16:24]``.
TAILLE_MIN_HEADER_PNG = 24


class PngToSvgConverter(BaseConverter):
    """Convertit un PNG en SVG en l'embarquant tel quel (wrapper base64).

    Le SVG produit reste matriciel : l'image PNG source est encodée en
    base64 et embarquée dans une balise ``<image>``, sans vectorisation du
    contenu. Seule l'enveloppe est vectorielle (SVG), pas le dessin lui-même.
    """

    label = "PNG → SVG"
    description = "Encapsule un PNG dans un fichier SVG (image matricielle embarquée en base64)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("png", "svg")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Lit le PNG, vérifie sa signature et génère un SVG l'embarquant en base64."""
        try:
            octets = input_path.read_bytes()
        except Exception as erreur:
            raise ConversionError(f"PNG illisible : {erreur}") from erreur

        if octets[:8] != SIGNATURE_PNG:
            raise ConversionError("Le fichier n'est pas un PNG valide.")
        if len(octets) < TAILLE_MIN_HEADER_PNG:
            raise ConversionError("Le fichier n'est pas un PNG valide.")

        largeur = int.from_bytes(octets[16:20], "big")
        hauteur = int.from_bytes(octets[20:24], "big")

        b64 = base64.b64encode(octets).decode("ascii")

        contenu_svg = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{largeur}" height="{hauteur}" '
            f'viewBox="0 0 {largeur} {hauteur}">\n'
            f'  <image width="{largeur}" height="{hauteur}" '
            f'href="data:image/png;base64,{b64}" />\n'
            "</svg>\n"
        )

        try:
            output_path.write_text(contenu_svg, encoding="utf-8")
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur

        self.report_progress(1.0)
