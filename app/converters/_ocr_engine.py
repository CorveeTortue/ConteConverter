"""Helper partagé des converters OCR : chargement et exécution de RapidOCR.

Mutualise le chargement du moteur RapidOCR pour PNG→TXT, JPG→TXT et le repli
OCR de PDF→TXT. Le moteur est mis en cache AU NIVEAU MODULE : une seule
instance RapidOCR est chargée en RAM et partagée par les trois converters
(au lieu d'une par converter). Chaque converter conserve néanmoins un
attribut ``self._engine`` (cache d'instance ET point d'injection des tests)
qui pointe vers ce moteur partagé. On évite délibérément une classe de base
commune : ``registry.discover()`` n'ignore que les classes abstraites et
instancierait une base concrète (même précédent que ``_image_convert.py``).
"""

from pathlib import Path
from typing import Any

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError

#: Moteur RapidOCR partagé, chargé paresseusement au premier appel.
_moteur: Any = None


def charger_moteur() -> Any:
    """Charge (une fois) le moteur RapidOCR partagé et le met en cache au niveau module."""
    global _moteur
    if _moteur is None:
        try:
            from rapidocr import RapidOCR
        except ImportError as erreur:
            raise ConversionError(
                "RapidOCR n'est pas installé (pip install \"rapidocr>=3\" onnxruntime)."
            ) from erreur
        try:
            _moteur = RapidOCR()
        except Exception as erreur:
            raise ConversionError(f"Initialisation OCR impossible : {erreur}") from erreur
    return _moteur


def moteur_pour(converter: BaseConverter) -> Any:
    """Retourne le moteur OCR de ``converter``, en le chargeant au besoin.

    ``converter._engine`` reste à la fois le cache d'instance (réutilisé sur
    les fichiers suivants du lot) ET le point d'injection des tests (les
    tests font ``conv._engine = FauxMoteur(...)`` pour éviter de charger le
    vrai RapidOCR) : ce contrat est préservé absolument, cette fonction ne
    fait que centraliser le « si None, charger » déjà dupliqué entre les
    converters OCR.
    """
    if converter._engine is None:  # type: ignore[attr-defined]
        converter._engine = charger_moteur()  # type: ignore[attr-defined]
    return converter._engine  # type: ignore[attr-defined]


def reconnaitre_texte(moteur: Any, image: Any) -> list[str]:
    """Exécute l'OCR sur `image` (chemin str ou tableau BGR) et renvoie les lignes reconnues.

    Renvoie une liste vide si rien n'est reconnu. Ne capture PAS les exceptions
    du moteur : l'appelant les enveloppe avec un message contextualisé.
    """
    resultat = moteur(image)
    lignes = resultat.txts if resultat is not None else None
    return list(lignes) if lignes else []


def ocr_image_vers_txt(converter: BaseConverter, input_path: Path, output_path: Path) -> None:
    """Exécute l'OCR sur une image et écrit le texte reconnu dans un fichier TXT.

    Factorisé ici car ``png_to_txt.py`` et ``jpg_to_txt.py`` partagent
    exactement le même traitement (moteur via ``moteur_pour``, OCR sur
    ``str(input_path)``, écriture UTF-8) : seule l'extension source diffère.
    La progression est signalée une seule fois, à la fin, car RapidOCR ne
    fournit pas de progression intermédiaire.
    """
    engine = moteur_pour(converter)

    try:
        lignes = reconnaitre_texte(engine, str(input_path))
    except Exception as erreur:
        raise ConversionError(f"Image illisible ou OCR échoué : {erreur}") from erreur
    if not lignes:
        raise ConversionError("Aucun texte détecté dans l'image.")

    texte = "\n".join(lignes)
    try:
        output_path.write_text(texte, encoding="utf-8")
    except Exception as erreur:
        raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur

    converter.report_progress(1.0)
