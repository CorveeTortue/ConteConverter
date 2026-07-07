"""Helper partagé pour l'écriture d'icônes Windows (.ico) multi-résolutions.

Factorise le cœur commun aux converters ``*_to_ico`` (précédents : PNG → ICO,
JPG → ICO). N'est PAS un converter : préfixe ``_``, aucune classe
``BaseConverter``, non découvert par le registre (voir piège « Registre &
converters jumeaux » de ``docs/pieges.md`` — une classe de base concrète
partagée entre deux converters serait, elle, instanciée par
``registry.discover()``).
"""

from pathlib import Path

from PIL import Image

from app.core.exceptions import ConversionError


def convertir_vers_ico(input_path: Path, output_path: Path, tailles: list[tuple[int, int]]) -> None:
    """Convertit une image source en icône Windows contenant les tailles données.

    L'image est toujours convertie en ``"RGBA"`` avant sauvegarde : le format
    ICO gère nativement l'alpha, et RGBA est le chemin le plus direct pour
    obtenir une icône correcte à toutes les tailles, que la source porte une
    transparence (PNG) ou non (JPG, toujours RGB sans canal alpha — la
    conversion produit alors simplement une icône opaque).
    """
    try:
        image = Image.open(input_path)
        image.load()
    except Exception as erreur:
        raise ConversionError(f"Image illisible : {erreur}") from erreur

    image = image.convert("RGBA")

    try:
        image.save(output_path, format="ICO", sizes=tailles)
    except Exception as erreur:
        raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur
