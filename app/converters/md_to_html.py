"""Converter MD → HTML : rend un fichier Markdown en page HTML autonome.

Le Markdown est converti en HTML via le paquet ``markdown`` (pur Python),
puis enveloppé dans un document HTML minimal et complet (``<html>``,
``<head>`` avec ``<meta charset="utf-8">``, feuille de style inline).
Contrairement à MD → PDF, aucun moteur de mise en page ne prend le relais :
c'est nous qui écrivons le fichier, donc l'encodage UTF-8 explicite est
impératif pour préserver les accents français.
"""

from pathlib import Path

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.converters._markdown import CSS_BASE, rendre_fragment_html
from app.converters._txt_render import lire_texte


class MdToHtmlConverter(BaseConverter):
    """Convertit un fichier Markdown en page HTML autonome.

    Le Markdown est traduit en HTML (extensions ``extra``, ``tables``,
    ``fenced_code``, ``sane_lists``), puis enveloppé dans un document HTML
    complet avec déclaration d'encodage explicite, écrit en UTF-8.
    """

    label = "Markdown → HTML"
    description = "Convertit un fichier Markdown en page HTML"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("md", "html")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Lit le Markdown, le convertit en HTML puis écrit un document autonome en UTF-8."""
        texte = lire_texte(input_path)
        fragment_html = rendre_fragment_html(texte)
        html_complet = (
            "<html><head><meta charset=\"utf-8\">"
            f"<style>{CSS_BASE}</style></head><body>{fragment_html}</body></html>"
        )

        try:
            output_path.write_text(html_complet, encoding="utf-8")
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur

        self.report_progress(1.0)
