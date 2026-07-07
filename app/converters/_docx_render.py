"""Helpers partagés des converters DOCX : ouverture et rendu image via PyMuPDF.

PyMuPDF ouvre nativement un .docx (OOXML) : aucun moteur bureautique
(Word/COM, LibreOffice) n'est requis, tout reste pur Python et offline.
Ces fonctions sont factorisées ici car JPG et JPEG partagent exactement le
même rendu (seule l'extension du chemin de sortie change). On évite
délibérément une classe de base commune : registry.discover() n'ignore que
les classes abstraites et instancierait une base concrète.
"""

from pathlib import Path

import fitz  # PyMuPDF

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.utils.paths import chemin_page


def ouvrir_docx(input_path: Path) -> fitz.Document:
    """Ouvre un .docx avec PyMuPDF ; lève ``ConversionError`` si illisible.

    Un ``.doc`` binaire, un document chiffré/protégé ou corrompu provoque un
    échec d'ouverture, converti ici en ``ConversionError`` explicite. Le
    document retourné est ouvert : l'appelant DOIT le refermer (idéalement via
    ``with ouvrir_docx(...) as document:``).
    """
    try:
        document = fitz.open(input_path)
    except Exception as erreur:
        raise ConversionError(f"DOCX illisible : {erreur}") from erreur
    if document.needs_pass:
        document.close()
        raise ConversionError("DOCX protégé par mot de passe.")
    if document.page_count == 0:
        document.close()
        raise ConversionError("Le document ne contient aucune page.")
    return document


def rasteriser_en_images(
    converter: BaseConverter,
    input_path: Path,
    output_path: Path,
    dpi: int,
    qualite: int,
) -> None:
    """Rasterise chaque page du .docx en image, avec le suffixe ``_pageN``.

    Le format (JPG ou JPEG) est choisi par ``pixmap.save()`` d'après
    l'extension de ``output_path`` : le rendu est rigoureusement identique.
    La progression est signalée page par page via ``converter``.
    """
    with ouvrir_docx(input_path) as document:
        for index, page in enumerate(document, start=1):
            pixmap = page.get_pixmap(dpi=dpi)
            page_path = chemin_page(output_path, index)
            try:
                pixmap.save(page_path, jpg_quality=qualite)
            except Exception as erreur:
                raise ConversionError(
                    f"Impossible d'écrire {page_path} : {erreur}"
                ) from erreur
            converter.report_progress(index / document.page_count)
