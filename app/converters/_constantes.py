"""Constantes partagées par plusieurs converters, regroupées en un seul point.

Chaque constante ici est définie exactement une fois et importée par les
converters concernés, pour éviter toute divergence silencieuse entre copies.
"""

#: Séparateur entre les pages dans un fichier TXT produit : le caractère de
#: saut de page (form feed), convention standard héritée de pdftotext.
SEPARATEUR_PAGE = "\f"

#: Marge autour du contenu, en points, sur chaque bord de la page A4.
MARGE = 50

#: Extensions cibles ne gérant pas la transparence (JPEG n'a pas de canal alpha).
EXTENSIONS_SANS_ALPHA = {"jpg", "jpeg"}
