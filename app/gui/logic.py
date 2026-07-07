"""Logique pure du GUI, sans aucun import tkinter : testable headless.

Tout ce qui est décidable sans widget vit ici : filtres du dialogue
d'ouverture pour le converter choisi, normalisation des specs d'options,
textes de statut et machine à états de la fenêtre principale.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from app.core.base import BaseConverter
from app.utils.paths import get_output_path


def resumer_selection(chemins: Sequence[Path]) -> str:
    """Libellé compact de la sélection pour le champ du FileSelector.

    Chaîne vide si rien n'est choisi, chemin complet pour un seul fichier
    (comportement historique), sinon « N fichiers sélectionnés ».
    """
    if not chemins:
        return ""
    if len(chemins) == 1:
        return str(chemins[0])
    return f"{len(chemins)} fichiers sélectionnés"


def extensions_homogenes(chemins: Sequence[Path]) -> bool:
    """Vrai si tous les fichiers partagent la même extension (non vide).

    Sert à imposer « un seul type de conversion à la fois » : une sélection
    mixte (ou un fichier sans extension) est refusée. La comparaison est
    insensible à la casse. ``False`` pour une liste vide.
    """
    if not chemins:
        return False
    extensions = {chemin.suffix.lstrip(".").lower() for chemin in chemins}
    return len(extensions) == 1 and "" not in extensions


def correspond_au_converter(chemins: Sequence[Path], source_ext: str) -> bool:
    """Vrai si TOUS les chemins ont l'extension ``source_ext`` du converter.

    La comparaison est insensible à la casse ; ``source_ext`` est fourni sans
    point (même convention que ``BaseConverter.source_ext``). ``False`` pour
    une liste vide.
    """
    if not chemins:
        return False
    cible = source_ext.lstrip(".").lower()
    return all(chemin.suffix.lstrip(".").lower() == cible for chemin in chemins)


def source_ext_depuis_fichiers(chemins: Sequence[Path]) -> str | None:
    """Déduit l'extension source d'une sélection de fichiers (flux « fichiers d'abord »).

    Réutilise ``extensions_homogenes`` : une sélection vide ou hétérogène (ou
    dont un fichier n'a pas d'extension) ne permet aucune déduction et
    retourne ``None``. Sinon retourne l'extension normalisée sans point, en
    minuscules (même convention que ``BaseConverter.source_ext``).
    """
    if not extensions_homogenes(chemins):
        return None
    return chemins[0].suffix.lstrip(".").lower()


def detecter_collisions_sorties(sorties: Sequence[Path]) -> list[Path]:
    """Détecte les chemins de sortie qui apparaîtraient plus d'une fois dans ``sorties``.

    Deux fichiers source de dossiers différents mais de même nom, convertis
    vers un dossier de sortie commun, produisent le MÊME chemin de sortie :
    le contrôle d'écrasement fait avant le lancement du lot ne voit que les
    fichiers déjà présents sur disque, pas ceux que le lot lui-même va créer
    et écraser silencieusement entre deux de ses propres tâches. Cette
    fonction rend cette collision intra-lot détectable en amont.

    La comparaison est insensible à la casse (``str(chemin).lower()`` :
    application ciblée Windows, système de fichiers insensible à la casse).
    Retourne, dédupliqués et dans l'ordre de première apparition, le premier
    chemin rencontré de chaque groupe en collision ; liste vide si aucune
    collision.
    """
    groupes: dict[str, list[Path]] = {}
    for chemin in sorties:
        cle = str(chemin).lower()
        groupes.setdefault(cle, []).append(chemin)
    return [groupe[0] for groupe in groupes.values() if len(groupe) > 1]


def cle_tri_naturel(chemin: Path) -> tuple[object, ...]:
    """Clé de tri alphabétique « naturel », insensible à la casse, sur le nom.

    Découpe le nom de fichier en morceaux texte/numériques (suites de
    chiffres isolées par ``re.split``) et convertit les morceaux numériques
    en ``int`` : ``page2.jpg`` est ainsi trié avant ``page10.jpg``, contrairement
    à un tri alphabétique strict. Sert à ordonner les pages d'un lot regroupé
    de façon prévisible, indépendamment de l'ordre de sélection dans le
    dialogue.
    """
    morceaux = re.split(r"(\d+)", chemin.name.lower())
    return tuple(int(morceau) if morceau.isdigit() else morceau for morceau in morceaux)


def trier_naturel(chemins: Sequence[Path]) -> list[Path]:
    """Trie les chemins par ordre alphabétique naturel du nom de fichier.

    Sert à ordonner les pages d'un lot regroupé de façon prévisible,
    indépendamment de l'ordre de sélection dans le dialogue.
    """
    return sorted(chemins, key=cle_tri_naturel)


def sources_disponibles(converters: Sequence[BaseConverter]) -> list[str]:
    """Liste triée des extensions source distinctes proposées par ``converters``.

    Chaque extension n'apparaît qu'une fois, même si plusieurs converters la
    partagent (ex. PDF → JPG et PDF → DOCX partagent la source ``pdf``).
    Sert à peupler le menu « Depuis » du GUI, en amont du menu « Vers ».
    """
    return sorted({converter.source_ext for converter in converters})


def converters_pour_source(
    converters: Sequence[BaseConverter], source_ext: str
) -> list[BaseConverter]:
    """Converters dont la source correspond à ``source_ext``, triés par cible.

    La comparaison est insensible à la casse ; ``source_ext`` est fourni avec
    ou sans point (même convention que ``BaseConverter.source_ext``). Sert à
    peupler le menu « Vers » une fois la source choisie. Liste vide si aucun
    converter ne part de cette source.
    """
    cible = source_ext.lstrip(".").lower()
    correspondants = [converter for converter in converters if converter.source_ext.lower() == cible]
    return sorted(correspondants, key=lambda converter: converter.target_ext)


def converter_inverse(
    converters: Sequence[BaseConverter], converter: BaseConverter
) -> BaseConverter | None:
    """Retourne le converter miroir de ``converter`` (cible→source), ou ``None``.

    Cherche dans ``converters`` celui dont ``source_ext`` et ``target_ext``
    sont l'exact inverse de ceux de ``converter`` (comparaison insensible à la
    casse). Sert au bouton d'inversion du GUI : tous les couples n'ont pas
    d'inverse (ex. png→svg sans svg→png), d'où le ``None``.
    """
    source = converter.target_ext.lower()
    cible = converter.source_ext.lower()
    for candidat in converters:
        if candidat.source_ext.lower() == source and candidat.target_ext.lower() == cible:
            return candidat
    return None


def filetypes_pour_sources(converters: Sequence[BaseConverter]) -> list[tuple[str, str]]:
    """Construit les ``filetypes`` du dialogue initial (flux « fichiers d'abord »).

    Une entrée « Tous les formats pris en charge » regroupant les motifs de
    TOUTES les sources connues (``sources_disponibles``), suivie d'une entrée
    par extension (triée), puis « Tous les fichiers ». Symétrique de
    ``filetypes_pour_converter``, pour le cas où aucun converter n'est encore
    choisi.
    """
    sources = sources_disponibles(converters)
    motifs = [f"*.{source}" for source in sources]
    filtres = [("Tous les formats pris en charge", " ".join(motifs))]
    filtres.extend((f"Fichiers {source.upper()}", f"*.{source}") for source in sources)
    filtres.append(("Tous les fichiers", "*.*"))
    return filtres


def filetypes_pour_converter(converter: BaseConverter) -> list[tuple[str, str]]:
    """Construit les filtres ``filetypes`` de ``filedialog.askopenfilename``.

    Un filtre nommé d'après l'extension source du converter (en majuscules),
    suivi du filtre « Tous les fichiers ».
    """
    return [
        (f"Fichiers {converter.source_ext.upper()}", f"*.{converter.source_ext}"),
        ("Tous les fichiers", "*.*"),
    ]


@dataclass(frozen=True)
class SpecSlider:
    """Spec d'option de type slider, normalisée et typée pour l'OptionsPanel."""

    name: str
    label: str
    minimum: int
    maximum: int
    default: int

    @property
    def nombre_de_pas(self) -> int:
        """Nombre de pas du slider pour n'autoriser que des valeurs entières."""
        return self.maximum - self.minimum


def normaliser_specs(specs: list[dict[str, object]]) -> list[SpecSlider]:
    """Convertit les dicts de ``supported_options`` en ``SpecSlider`` typées.

    Seules les specs de ``type`` « slider » sont retenues : les types inconnus
    sont ignorés (leurs défauts sont de toute façon appliqués par
    ``BaseConverter._merge_options``).
    """
    resultat: list[SpecSlider] = []
    for spec in specs:
        if spec.get("type") != "slider":
            continue
        resultat.append(
            SpecSlider(
                name=str(spec["name"]),
                label=str(spec.get("label", spec["name"])),
                minimum=int(spec["min"]),  # type: ignore[call-overload]
                maximum=int(spec["max"]),  # type: ignore[call-overload]
                default=int(spec["default"]),  # type: ignore[call-overload]
            )
        )
    return resultat


def formater_progression_batch(
    index: int, total: int, fraction: float, nom: str | None = None
) -> str:
    """Texte de statut pendant un lot : « Conversion 2/3 : son.wav… 45 % ».

    ``index`` est le numéro du fichier en cours (1-based). Le nom du fichier
    est omis s'il n'est pas fourni ; le pourcentage est arrondi.
    """
    entete = f"Conversion {index}/{total}"
    if nom:
        entete += f" : {nom}"
    return f"{entete}… {round(fraction * 100)} %"


def formater_progression_groupe(total: int, fraction: float) -> str:
    """Texte de statut pendant un regroupement : « Regroupement de 5 fichiers… 40 % ».

    ``total`` est le nombre de fichiers du lot regroupé en une seule sortie ;
    le pluriel de « fichier » est accordé et le pourcentage arrondi.
    """
    pluriel = "s" if total > 1 else ""
    return f"Regroupement de {total} fichier{pluriel}… {round(fraction * 100)} %"


def formater_recap_batch(succes: int, echecs: int) -> str:
    """Texte récapitulatif de fin de lot.

    Exemples : « 3 fichiers convertis. » ; « 2 convertis sur 3, 1 échec. » ;
    « 0 converti sur 3, 3 échecs. ». Le pluriel de « fichier » et « échec » est
    accordé.
    """
    total = succes + echecs
    if echecs == 0:
        pluriel = "s" if succes > 1 else ""
        return f"{succes} fichier{pluriel} converti{pluriel}."
    pluriel_echec = "s" if echecs > 1 else ""
    return f"{succes} converti{'s' if succes > 1 else ''} sur {total}, {echecs} échec{pluriel_echec}."


class EtatApplication:
    """Machine à états de la fenêtre principale, sans aucune référence Tk.

    Porte les choix de l'utilisateur (fichier source, converter, dossier de
    sortie) et le verrou « une conversion à la fois ». Tous les champs sont
    mutés uniquement depuis le thread Tk : aucun verrou nécessaire.
    """

    def __init__(self) -> None:
        self.fichiers_source: list[Path] = []
        self.label_converter: str | None = None
        self.dossier_sortie: Path | None = None
        self.en_cours: bool = False

    def choisir_fichiers(self, chemins: Sequence[Path]) -> None:
        """Enregistre les fichiers source, sans toucher au converter choisi.

        La nouvelle sélection remplace la précédente (pas de cumul en v1).
        """
        self.fichiers_source = list(chemins)

    def choisir_converter(self, label: str) -> None:
        """Enregistre le converter choisi, sans toucher aux fichiers source.

        C'est à l'appelant (la fenêtre principale) de décider de vider la
        sélection si elle devient incompatible avec ce converter.
        """
        self.label_converter = label

    def vider_fichiers(self) -> None:
        """Vide la sélection de fichiers source (fin de lot ou incompatibilité)."""
        self.fichiers_source = []

    def peut_convertir(self) -> bool:
        """Vrai si des fichiers et un converter sont choisis et rien en cours."""
        return (
            bool(self.fichiers_source)
            and self.label_converter is not None
            and not self.en_cours
        )

    def demarrer_conversion(self) -> bool:
        """Prend le verrou de conversion ; ``False`` si une est déjà en cours."""
        if self.en_cours:
            return False
        self.en_cours = True
        return True

    def terminer_conversion(self) -> None:
        """Libère le verrou de conversion (succès comme échec)."""
        self.en_cours = False

    def chemins_sortie(self, converter: BaseConverter) -> list[Path]:
        """Chemins de sortie de chaque fichier source, via ``get_output_path``.

        Même ordre que ``fichiers_source``. Lève ``ValueError`` si aucun
        fichier n'est choisi (erreur de programmation).
        """
        if not self.fichiers_source:
            raise ValueError("Aucun fichier source choisi.")
        return [
            get_output_path(fichier, converter.target_ext, self.dossier_sortie)
            for fichier in self.fichiers_source
        ]

    def chemin_sortie_groupe(self, converter: BaseConverter) -> Path:
        """Chemin de LA sortie unique d'un lot regroupé, via ``get_output_path``.

        Basé sur le PREMIER fichier après ``trier_naturel``, indépendamment de
        l'ordre de sélection dans le dialogue. Lève ``ValueError`` si aucun
        fichier n'est choisi (même contrat que ``chemins_sortie``).
        """
        if not self.fichiers_source:
            raise ValueError("Aucun fichier source choisi.")
        premier = trier_naturel(self.fichiers_source)[0]
        return get_output_path(premier, converter.target_ext, self.dossier_sortie)


class SuiviLot:
    """Compteurs d'avancement d'un lot de conversion, sans aucune référence Tk.

    Mutés uniquement depuis le thread Tk (via les callbacks replanifiés).
    """

    def __init__(self) -> None:
        self.total = 0
        self.index = 0
        self.succes = 0
        self.echecs = 0
        self.messages_echec: list[str] = []
        self.nom_courant = ""
        #: Nombre de fichiers regroupés dans l'unique sortie (0 = lot normal).
        self.total_groupe = 0

    def reinitialiser(self, total: int) -> None:
        """Remet à zéro tous les compteurs avant un nouveau lot."""
        self.total = total
        self.index = 0
        self.succes = 0
        self.echecs = 0
        self.messages_echec = []
        self.nom_courant = ""
        self.total_groupe = 0

    def debuter_fichier(self, nom: str) -> None:
        """Passe au fichier suivant : incrémente ``index``, mémorise ``nom_courant``."""
        self.index += 1
        self.nom_courant = nom

    def compter_succes(self) -> None:
        """Comptabilise un fichier converti (finalisation différée au lot)."""
        self.succes += 1

    def compter_echec(self, message: str) -> None:
        """Comptabilise un échec sans interrompre le lot (récap à la fin)."""
        self.echecs += 1
        self.messages_echec.append(message)

    def fraction_globale(self, fraction: float) -> float:
        """Progression globale du lot : ``(index - 1 + fraction) / total``.

        ``total`` vaut 1 s'il est nul, pour éviter une division par zéro.
        """
        return (self.index - 1 + fraction) / (self.total or 1)
