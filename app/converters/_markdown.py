"""Helpers partagés des converters Markdown : rendu HTML et CSS commun.

Mutualise la conversion Markdown → fragment HTML (mêmes extensions) et le CSS
minimal appliqué au document, partagés par MD → PDF et MD → HTML. Chaque
converter reste responsable de sa propre enveloppe HTML (``<html>``,
``<head>``, encodage), qui diffère entre les deux.
"""

import markdown

#: CSS minimal appliqué au document HTML avant rendu : police sans-serif
#: lisible (accents FR corrects), titres, code et tableaux sobres.
CSS_BASE = """
body { font-family: Helvetica, Arial, sans-serif; font-size: 11pt; line-height: 1.4; }
h1 { font-size: 18pt; margin-top: 0.6em; margin-bottom: 0.4em; }
h2 { font-size: 15pt; margin-top: 0.6em; margin-bottom: 0.4em; }
h3 { font-size: 13pt; margin-top: 0.6em; margin-bottom: 0.4em; }
code, pre { font-family: Courier, monospace; background-color: #f0f0f0; }
pre { padding: 0.5em; }
table { border-collapse: collapse; }
th, td { border: 1px solid #999999; padding: 0.3em 0.6em; }
"""


def rendre_fragment_html(texte: str) -> str:
    """Convertit du Markdown en fragment HTML (sans ``<html>``/``<head>``).

    Utilise les extensions ``extra``, ``tables``, ``fenced_code`` et
    ``sane_lists``, communes à MD → PDF et MD → HTML.
    """
    return markdown.markdown(texte, extensions=["extra", "tables", "fenced_code", "sane_lists"])
