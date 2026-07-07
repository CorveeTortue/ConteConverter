"""Helper partagé des converters TIFF : rendu PNG (mono ou multipage).

Ces fonctions sont factorisées ici car ``tif_to_png.py`` et
``tiff_to_png.py`` sont des jumeaux d'extension stricts (même format TIFF,
même bibliothèque Pillow native, même comportement multipage) : seule
l'extension source (``tif``/``tiff``) diffère. On évite délibérément une
classe de base commune : ``registry.discover()`` n'ignore que les classes
abstraites et instancierait une base concrète (même précédent que
``_docx_render.py``, ``_image_convert.py``, ``_txt_render.py``).
"""

from pathlib import Path

from PIL import Image

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.utils.paths import chemin_page

#: Modes Pillow que l'encodeur PNG accepte directement, sans conversion.
MODES_COMPATIBLES_PNG = {"1", "L", "LA", "P", "RGB", "RGBA"}


def _preparer_frame_pour_png(image: Image.Image) -> Image.Image:
    """Convertit une frame TIFF vers un mode accepté par l'encodeur PNG.

    PNG gère nativement les modes ``1``, ``L``, ``LA``, ``P``, ``RGB`` et
    ``RGBA``. Les modes TIFF exotiques (``CMYK``, ``I``, ``I;16``,
    ``YCbCr``…) sont convertis vers ``RGBA`` si une transparence est
    présente (canal alpha ou palette avec ``transparency``), sinon vers
    ``RGB``. Aucun aplatissement sur fond blanc : PNG gère l'alpha
    nativement (contrairement à JPEG).
    """
    a_transparence = "A" in image.getbands() or (
        image.mode == "P" and "transparency" in image.info
    )
    if a_transparence:
        return image if image.mode == "RGBA" else image.convert("RGBA")
    if image.mode in MODES_COMPATIBLES_PNG:
        return image
    return image.convert("RGB")


def convertir_tiff_en_png(converter: BaseConverter, input_path: Path, output_path: Path) -> None:
    """Transcode le TIFF en PNG, une sortie par page si multipage.

    Un TIFF mono-page produit directement ``output_path``, sans suffixe ; un
    TIFF multipage produit une sortie ``_pageN`` par page (via ``chemin_page``,
    même convention que ``pdf_to_png.py``). La progression est signalée page
    par page via ``converter``.
    """
    try:
        image = Image.open(input_path)
        image.load()
    except Exception as erreur:
        raise ConversionError(f"Image illisible : {erreur}") from erreur

    n_frames = getattr(image, "n_frames", 1)

    if n_frames == 1:
        frame = _preparer_frame_pour_png(image)
        try:
            frame.save(output_path, format="PNG")
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur
        converter.report_progress(1.0)
        return

    for index in range(1, n_frames + 1):
        image.seek(index - 1)
        frame = _preparer_frame_pour_png(image)
        page_path = chemin_page(output_path, index)
        try:
            frame.save(page_path, format="PNG")
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {page_path} : {erreur}") from erreur
        converter.report_progress(index / n_frames)
