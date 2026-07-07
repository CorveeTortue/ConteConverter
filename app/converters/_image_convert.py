"""Helper partagé des converters raster PNG/JPG : transcodage via PyMuPDF.

Mutualise le transcodage raster de PNG→JPG, PNG→JPEG et JPG→PNG (ouverture,
aplatissement de l'alpha sur fond blanc si la cible ne gère pas la
transparence, sauvegarde). On évite délibérément une classe de base commune :
``registry.discover()`` n'ignore que les classes abstraites et instancierait
une base concrète (même précédent que ``_docx_render.py``).
"""

from pathlib import Path

import fitz  # PyMuPDF

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.converters._constantes import EXTENSIONS_SANS_ALPHA


def _aplatir_sur_blanc(pixmap: fitz.Pixmap) -> fitz.Pixmap:
    """Aplatit un pixmap avec alpha sur fond blanc (JPEG sans transparence)."""
    largeur, hauteur = pixmap.width, pixmap.height
    with fitz.open() as document:
        page = document.new_page(width=largeur, height=hauteur)
        page.insert_image(fitz.Rect(0, 0, largeur, hauteur), pixmap=pixmap)
        return page.get_pixmap()  # fond de page blanc par défaut, rendu 1:1


def convertir_image_raster(
    converter: BaseConverter,
    input_path: Path,
    output_path: Path,
    *,
    jpg_quality: int | None = None,
) -> None:
    """Transcode une image raster via PyMuPDF, avec aplatissement alpha si besoin.

    Ouvre ``input_path`` en pixmap, aplatit sur fond blanc si le pixmap a un
    canal alpha et que la cible (déduite de l'extension de ``output_path``)
    ne gère pas la transparence (JPG/JPEG), puis sauvegarde. La progression
    est signalée une seule fois, à la fin, via ``converter``.
    """
    try:
        pixmap = fitz.Pixmap(str(input_path))
    except Exception as erreur:
        raise ConversionError(f"Image illisible : {erreur}") from erreur

    extension_cible = output_path.suffix.lstrip(".").lower()
    if pixmap.alpha and extension_cible in EXTENSIONS_SANS_ALPHA:
        pixmap = _aplatir_sur_blanc(pixmap)

    try:
        if jpg_quality is not None:
            pixmap.save(output_path, jpg_quality=jpg_quality)
        else:
            pixmap.save(output_path)
    except Exception as erreur:
        raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur

    converter.report_progress(1.0)
