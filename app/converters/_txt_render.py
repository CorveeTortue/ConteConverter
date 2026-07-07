"""Helpers partagés des converters TXT : pagination et rendu via PyMuPDF.

Rend du texte brut en PDF paginé grâce à ``fitz.TextWriter``, avec une
pagination manuelle déterministe ligne par ligne. Factorisé ici car partagé
par TXT → PDF (qui sauvegarde directement le PDF construit) et
TXT → PNG/JPG/JPEG (qui rasterisent chaque page du PDF en mémoire). La
police base-14 ``helv`` couvre le Latin-1 et rend correctement les accents
français, sans dépendance externe.
"""

from pathlib import Path

import fitz  # PyMuPDF

from app.core.base import BaseConverter
from app.core.exceptions import ConversionError
from app.converters._constantes import MARGE
from app.utils.paths import chemin_page

#: Police base-14 utilisée pour le rendu (couvre Latin-1 / accents français).
NOM_POLICE = "helv"
#: Taille de police en points.
TAILLE_POLICE = 11
#: Hauteur d'une ligne de texte, en points.
HAUTEUR_LIGNE = TAILLE_POLICE * 1.4
#: Dimensions d'une page A4, en points (largeur, hauteur).
PAGE_L, PAGE_H = fitz.paper_size("a4")


def lire_texte(input_path: Path) -> str:
    """Lit un fichier texte en essayant l'UTF-8 puis en repli le cp1252.

    Lève ``ConversionError`` si le fichier est illisible (E/S) ou si son
    contenu est vide ou ne contient que des espaces.
    """
    try:
        try:
            texte = input_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            texte = input_path.read_text(encoding="cp1252")
    except Exception as erreur:
        raise ConversionError(f"Fichier texte illisible : {erreur}") from erreur
    if not texte.strip():
        raise ConversionError("Le fichier texte est vide.")
    return texte


def _decouper_ligne(ligne: str, police: fitz.Font) -> list[str]:
    """Découpe une ligne trop large en plusieurs lignes tenant dans la page.

    Découpe d'abord aux espaces (mots) ; si un mot seul dépasse la largeur
    utile, il est coupé caractère par caractère. Une ligne vide renvoie
    ``[""]``.
    """
    largeur_utile = PAGE_L - 2 * MARGE
    if ligne == "":
        return [""]
    resultat: list[str] = []
    courant = ""
    for mot in ligne.split(" "):
        essai = mot if courant == "" else courant + " " + mot
        if police.text_length(essai, TAILLE_POLICE) <= largeur_utile:
            courant = essai
        else:
            if courant:
                resultat.append(courant)
            if police.text_length(mot, TAILLE_POLICE) > largeur_utile:
                tampon = ""
                for caractere in mot:
                    if police.text_length(tampon + caractere, TAILLE_POLICE) <= largeur_utile:
                        tampon += caractere
                    else:
                        resultat.append(tampon)
                        tampon = caractere
                courant = tampon
            else:
                courant = mot
    resultat.append(courant)
    return resultat


def construire_pdf(texte: str) -> fitz.Document:
    """Construit un PDF paginé en mémoire à partir de texte brut.

    Splitte le texte en lignes, découpe chaque ligne trop large via
    ``_decouper_ligne``, puis répartit les lignes obtenues sur des pages A4
    selon une pagination déterministe. Le document est retourné OUVERT :
    l'appelant doit le refermer (idéalement via ``with construire_pdf(...) as
    document:``).
    """
    texte_normalise = texte.replace("\r\n", "\n").replace("\r", "\n")
    police = fitz.Font(NOM_POLICE)
    lignes: list[str] = []
    for ligne in texte_normalise.split("\n"):
        lignes.extend(_decouper_ligne(ligne, police))

    lignes_par_page = int((PAGE_H - 2 * MARGE) // HAUTEUR_LIGNE)
    document = fitz.open()
    for debut in range(0, len(lignes), lignes_par_page):
        page = document.new_page(width=PAGE_L, height=PAGE_H)
        tw = fitz.TextWriter(page.rect)
        y = 0.0
        for ligne in lignes[debut : debut + lignes_par_page]:
            if ligne:
                tw.append((MARGE, y + TAILLE_POLICE), ligne, font=police, fontsize=TAILLE_POLICE)
            y += HAUTEUR_LIGNE
        tw.write_text(page)
    return document


def rendre_pdf(converter: BaseConverter, input_path: Path, output_path: Path) -> None:
    """TXT → PDF : lit le texte, le met en page et sauvegarde le PDF obtenu."""
    texte = lire_texte(input_path)
    with construire_pdf(texte) as document:
        try:
            document.save(output_path)
        except Exception as erreur:
            raise ConversionError(f"Impossible d'écrire {output_path} : {erreur}") from erreur
    converter.report_progress(1.0)


def rendre_images(
    converter: BaseConverter,
    input_path: Path,
    output_path: Path,
    dpi: int,
    qualite: int | None = None,
) -> None:
    """TXT → PNG/JPG/JPEG : rasterise chaque page mise en page, suffixe ``_pageN``.

    Si ``qualite`` est ``None``, le format PNG (sans perte) est utilisé ;
    sinon le format JPEG avec le niveau de qualité donné. La progression est
    signalée page par page.
    """
    texte = lire_texte(input_path)
    with construire_pdf(texte) as document:
        nombre_pages = document.page_count
        for index, page in enumerate(document, start=1):
            pixmap = page.get_pixmap(dpi=dpi)
            page_path = chemin_page(output_path, index)
            try:
                if qualite is None:
                    pixmap.save(page_path)
                else:
                    pixmap.save(page_path, jpg_quality=qualite)
            except Exception as erreur:
                raise ConversionError(
                    f"Impossible d'écrire {page_path} : {erreur}"
                ) from erreur
            converter.report_progress(index / nombre_pages)
