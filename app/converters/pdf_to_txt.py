"""Converter PDF → TXT : extrait le texte du PDF vers un fichier texte."""

from pathlib import Path
from typing import Any

import fitz  # PyMuPDF

from app.converters._constantes import SEPARATEUR_PAGE
from app.converters._ocr_engine import moteur_pour, reconnaitre_texte
from app.core.base import BaseConverter
from app.core.exceptions import ConversionError

#: Résolution (en DPI) utilisée pour rasteriser les pages avant OCR, en repli
#: quand aucun texte natif n'est extractible. Une valeur trop basse dégrade
#: la reconnaissance, une valeur trop haute ralentit l'OCR sans gain notable.
DPI_OCR = 300


class PdfToTxtConverter(BaseConverter):
    """Extrait le texte d'un PDF vers un fichier .txt unique encodé en UTF-8.

    Fonctionnement hybride : le texte natif de chaque page (``page.get_text()``)
    est privilégié, car rapide et fidèle à la mise en forme d'origine. Si AU
    MOINS une page contient du texte extractible, celui-ci est utilisé pour
    tout le document et aucun OCR n'est déclenché. Ce n'est que si AUCUNE page
    n'a de texte extractible (PDF scanné, composé uniquement d'images) que le
    document entier est rasterisé et passé à l'OCR (RapidOCR) en repli. Dans
    les deux cas, le texte de chaque page est concaténé dans l'ordre, séparé
    par un caractère de saut de page (``\\f``), convention standard de
    pdftotext pour délimiter les pages dans un fichier texte plat. La
    progression est signalée page par page.
    """

    label = "PDF → TXT"
    description = "Extrait le texte d'un PDF vers un fichier texte (TXT)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("pdf", "txt")
        self._engine: Any = None

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Extrait le texte page par page (natif, ou OCR en repli) et l'écrit dans un TXT."""
        try:
            document = fitz.open(input_path)
        except Exception as erreur:
            raise ConversionError(f"PDF illisible : {erreur}") from erreur
        with document:
            if document.needs_pass:
                raise ConversionError("PDF protégé par mot de passe.")
            if document.page_count == 0:
                raise ConversionError("Le PDF ne contient aucune page.")

            # L'extraction native est quasi instantanée : elle n'émet pas de
            # progression intermédiaire, pour ne pas faire reculer la barre
            # si un repli OCR (0 → 1.0) suit ensuite. La progression 0 → 1.0
            # n'est ainsi émise qu'une seule fois, par la phase réellement
            # utilisée (native ou OCR), garantissant une barre monotone.
            textes_pages = [page.get_text() for page in document]

            if any(texte.strip() for texte in textes_pages):
                texte_complet = SEPARATEUR_PAGE.join(textes_pages)
                self.report_progress(1.0)
            else:
                texte_complet = self._extraire_par_ocr(document)

        try:
            output_path.write_text(texte_complet, encoding="utf-8")
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur

    def _extraire_par_ocr(self, document: fitz.Document) -> str:
        """Rasterise chaque page et exécute l'OCR en repli, quand le PDF est scanné."""
        import numpy as np  # import différé : inutile hors repli OCR (cf. pieges.md)

        engine = moteur_pour(self)

        textes_pages: list[str] = []
        for index, page in enumerate(document, start=1):
            pixmap = page.get_pixmap(dpi=DPI_OCR)
            image_rgb = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(
                pixmap.height, pixmap.width, pixmap.n
            )
            # RapidOCR décode ses images en BGR (convention OpenCV) : on
            # n'inverse que les 3 canaux couleur, en ignorant un éventuel
            # canal alpha.
            image_bgr = image_rgb[:, :, :3][:, :, ::-1].copy()

            try:
                lignes = reconnaitre_texte(engine, image_bgr)
            except Exception as erreur:
                raise ConversionError(f"OCR échoué sur la page {index} : {erreur}") from erreur
            textes_pages.append("\n".join(lignes))
            self.report_progress(index / document.page_count)

        if not any(texte.strip() for texte in textes_pages):
            raise ConversionError("Aucun texte détecté (même par OCR) dans ce PDF.")

        return SEPARATEUR_PAGE.join(textes_pages)
