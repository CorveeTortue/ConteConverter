"""Exceptions métier de l'application."""


class ConversionError(Exception):
    """Échec attendu d'une conversion (fichier invalide, outil externe en erreur…).

    Les converters lèvent cette exception pour signaler un échec « normal » ;
    toute autre exception est considérée comme un bug.
    """
