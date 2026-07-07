"""Helper partagé des converters raster passant par Pillow (formats hors PyMuPDF).

Mutualise le transcodage raster des formats illisibles par PyMuPDF (WebP en
tête : ``fitz.Pixmap`` échoue avec ``FzErrorFormat code=7``) mais lus
nativement par Pillow, déjà tirée transitivement par ``rapidocr``. Miroir de
``_image_convert.py`` (ouverture, aplatissement de l'alpha sur fond blanc si
la cible ne gère pas la transparence, sauvegarde). On évite délibérément une
classe de base commune : ``registry.discover()`` n'ignore que les classes
abstraites et instancierait une base concrète (même précédent que
``_image_convert.py`` et ``_docx_render.py``).
"""

from pathlib import Path

from PIL import Image

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.converters._constantes import EXTENSIONS_SANS_ALPHA


def _aplatir_sur_blanc(image: Image.Image) -> Image.Image:
    """Aplatit une image avec canal alpha sur fond blanc (JPEG sans transparence)."""
    fond = Image.new("RGB", image.size, (255, 255, 255))
    masque = image.convert("RGBA").split()[-1]
    fond.paste(image, mask=masque)
    return fond


def convertir_image_pillow(
    converter: BaseConverter,
    input_path: Path,
    output_path: Path,
    *,
    jpg_quality: int | None = None,
) -> None:
    """Transcode une image raster via Pillow, avec aplatissement alpha si besoin.

    Ouvre ``input_path`` avec Pillow, aplatit sur fond blanc si l'image a un
    canal alpha et que la cible (déduite de l'extension de ``output_path``)
    ne gère pas la transparence (JPG/JPEG), sinon convertit en ``RGB`` si
    nécessaire pour la cible. La progression est signalée une seule fois, à
    la fin, via ``converter``.
    """
    try:
        image = Image.open(input_path)
        image.load()
    except Exception as erreur:
        raise ConversionError(f"Image illisible : {erreur}") from erreur

    extension_cible = output_path.suffix.lstrip(".").lower()
    a_alpha = "A" in image.getbands()
    if a_alpha and extension_cible in EXTENSIONS_SANS_ALPHA:
        image = _aplatir_sur_blanc(image)
    elif not a_alpha and image.mode != "RGB" and extension_cible in EXTENSIONS_SANS_ALPHA:
        image = image.convert("RGB")

    try:
        if jpg_quality is not None:
            image.save(output_path, quality=jpg_quality)
        else:
            image.save(output_path)
    except Exception as erreur:
        raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur

    converter.report_progress(1.0)
