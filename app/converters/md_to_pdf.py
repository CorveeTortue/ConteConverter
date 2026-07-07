"""Converter MD → PDF : rend un fichier Markdown en PDF paginé.

Le Markdown est d'abord converti en HTML via le paquet ``markdown`` (pur
Python), puis ce HTML est mis en page et paginé en un seul PDF multipage
grâce à ``fitz.Story`` (PyMuPDF), qui gère nativement la pagination d'un
document HTML/CSS sur un format de page donné.
"""

from pathlib import Path

import fitz  # PyMuPDF

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.converters._constantes import MARGE
from app.converters._markdown import CSS_BASE, rendre_fragment_html
from app.converters._txt_render import lire_texte


class MdToPdfConverter(BaseConverter):
    """Convertit un fichier Markdown en PDF paginé.

    Le Markdown est traduit en HTML (extensions ``extra``, ``tables``,
    ``fenced_code``, ``sane_lists``), puis rendu en PDF A4 multipage par
    ``fitz.Story``/``fitz.DocumentWriter``. Un seul PDF est produit quel que
    soit le nombre de pages : pas de suffixe ``_pageN``.
    """

    label = "Markdown → PDF"
    description = "Convertit un fichier Markdown en PDF paginé"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("md", "pdf")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Lit le Markdown, le convertit en HTML puis le rend en PDF paginé."""
        texte = lire_texte(input_path)
        fragment_html = rendre_fragment_html(texte)
        html_complet = f"<html><head><style>{CSS_BASE}</style></head><body>{fragment_html}</body></html>"

        mediabox = fitz.paper_rect("a4")
        zone_contenu = mediabox + (MARGE, MARGE, -MARGE, -MARGE)

        try:
            story = fitz.Story(html=html_complet)
            writer = fitz.DocumentWriter(output_path)
            more = 1
            while more:
                device = writer.begin_page(mediabox)
                more, _ = story.place(zone_contenu)
                story.draw(device)
                writer.end_page()
            writer.close()
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur

        self.report_progress(1.0)
