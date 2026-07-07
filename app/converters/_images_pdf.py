"""Helper partagé des converters regroupant des images en PDF (via PyMuPDF).

Ces fonctions sont factorisées ici car ``jpg_to_pdf.py`` et ``png_to_pdf.py``
partagent exactement le même assemblage (chaque image devient une page, dans
l'ordre reçu) : seule l'extension source diffère. On évite délibérément une
classe de base commune : ``registry.discover()`` n'ignore que les classes
abstraites et instancierait une base concrète (même précédent que
``_docx_render.py``, ``_tiff_render.py``, ``_image_convert.py``,
``_txt_render.py``).
"""

from pathlib import Path

import fitz  # PyMuPDF

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError


def regrouper_en_pdf(
    converter: BaseConverter, input_paths: list[Path], output_path: Path
) -> None:
    """Assemble les images, dans l'ordre reçu, en un seul PDF (une page chacune).

    Les images sont insérées dans l'ordre reçu (non trié : le tri, s'il a
    lieu, est fait en amont par le GUI). Une image illisible ou corrompue
    lève ``ConversionError`` en nommant le fichier fautif ; la progression
    est signalée image par image via ``converter``.
    """
    document_final = fitz.open()
    try:
        for index, chemin in enumerate(input_paths, start=1):
            try:
                with fitz.open(chemin) as image_document:
                    octets_pdf = image_document.convert_to_pdf()
            except Exception as erreur:
                raise ConversionError(
                    f"Image illisible ou corrompue : {chemin.name} ({erreur})"
                ) from erreur
            with fitz.open("pdf", octets_pdf) as page_pdf:
                document_final.insert_pdf(page_pdf)
            converter.report_progress(index / len(input_paths))
        try:
            document_final.save(output_path)
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur
    finally:
        document_final.close()
