"""Fenêtre principale de l'application : possède le registre et le câblage."""

import os
import threading
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from app.core.base import BaseConverter
from app.core.events import EventType, event_bus
from app.core.registry import ConverterRegistry
from app.gui.logic import (
    EtatApplication,
    SuiviLot,
    converter_inverse,
    converters_pour_source,
    correspond_au_converter,
    detecter_collisions_sorties,
    extensions_homogenes,
    filetypes_pour_converter,
    filetypes_pour_sources,
    formater_progression_batch,
    formater_progression_groupe,
    formater_recap_batch,
    source_ext_depuis_fichiers,
    sources_disponibles,
    trier_naturel,
)
from app.gui.widgets import FileSelector, OptionsPanel, OutputSelector, ProgressBar
from app.version import VERSION

#: Géométrie initiale et minimale de la fenêtre.
LARGEUR_FENETRE = 640
HAUTEUR_FENETRE = 600

#: Texte du menu « Depuis » avant tout choix de l'utilisateur.
PLACEHOLDER_SOURCE = "Depuis…"
#: Texte du menu « Vers » avant le choix d'une source (ou juste après elle).
PLACEHOLDER_CIBLE = "Vers…"


class MainWindow(ctk.CTk):
    """Fenêtre principale : choix du converter, sélection des fichiers, conversion.

    Reçoit un registre déjà découvert ; toute interaction avec les converters
    passe par lui. Le flux est unifié : aucun ordre n'est imposé entre les
    deux points d'entrée, tous deux actifs dès l'ouverture — le premier geste
    de l'utilisateur contraint le second.
    - Fichiers d'abord : la sélection initiale (dialogue filtré sur toutes
      les sources connues) déduit la source de l'extension commune ; le menu
      « Depuis » se fige sur cette valeur (désactivé) et le menu « Vers » se
      peuple des cibles compatibles (auto-sélectionnée s'il n'en existe
      qu'une), la destination déjà choisie étant conservée si elle reste
      compatible avec la nouvelle source (sinon remise à « choisir » et
      options vidées).
    - Format d'abord : le menu « Depuis » (toutes les extensions source dès
      la construction) puis « Vers » (filtré sur cette source, activé à ce
      moment, auto-sélectionné s'il n'existe qu'une seule cible) comme
      historiquement ; le sélecteur de fichiers resserre alors son filtre
      sur la source choisie, puis sur le converter une fois la cible
      résolue, sans jamais se désactiver.
    Le bouton ⇄ (inversion) se grise dès qu'une sélection de fichiers existe
    (la source est alors figée par les fichiers, inverser n'a plus de sens) ;
    le bouton « Réinitialiser » remet toute la fenêtre à son état vierge et
    redonne le choix entre les deux flux. La sélection de fichiers est vidée
    en fin de lot, le converter et ses options restant en place. Les
    conversions tournent dans un ``threading.Thread`` daemon ; les
    événements du bus, émis depuis ce thread, sont re-routés vers le thread
    Tk via ``after`` (une conversion à la fois). Un lot ayant produit au
    moins un succès mémorise son dossier de sortie et active le bouton
    « Ouvrir le dossier » de la barre de progression, qui reste actif d'un
    lot à l'autre.
    """

    def __init__(self, registre: ConverterRegistry) -> None:
        super().__init__()
        self._registre = registre
        self._etat = EtatApplication()
        self._detruite = False
        #: Extension source choisie dans le menu « Depuis » (MAJUSCULES), ou
        #: ``None`` tant qu'aucune n'est choisie ; sert à résoudre le converter
        #: une fois la cible choisie dans le menu « Vers ».
        self._source_courante: str | None = None
        #: Vrai si ``_source_courante`` a été déduite d'une sélection de
        #: fichiers (flux « fichiers d'abord ») plutôt que choisie à la main
        #: dans le menu « Depuis » : le menu reste alors désactivé (figé)
        #: jusqu'à « Réinitialiser ».
        self._source_figee_par_fichiers: bool = False

        #: État d'avancement du lot en cours, réinitialisé à chaque conversion.
        self._suivi = SuiviLot()
        #: Dossier de sortie du lot en cours, capturé avant le lancement du thread.
        self._dossier_lot: Path | None = None
        #: Dossier du dernier lot ayant produit au moins un succès (jamais remis
        #: à None par un nouveau lot, y compris un lot entièrement en échec).
        self._dernier_dossier_converti: Path | None = None

        self.title(f"ConteConverter v{VERSION}")
        self.geometry(f"{LARGEUR_FENETRE}x{HAUTEUR_FENETRE}")
        self.minsize(LARGEUR_FENETRE, HAUTEUR_FENETRE)
        self.grid_columnconfigure(0, weight=1)

        self._construire_widgets()

        #: Abonnements au bus, gardés pour le désabonnement à la fermeture.
        self._abonnements: list[tuple[EventType, Callable[..., None]]] = [
            (EventType.CONVERSION_STARTED, self._sur_conversion_started),
            (EventType.CONVERSION_PROGRESS, self._sur_conversion_progress),
            (EventType.CONVERSION_COMPLETED, self._sur_conversion_completed),
            (EventType.CONVERSION_FAILED, self._sur_conversion_failed),
        ]
        for event_type, handler in self._abonnements:
            event_bus.subscribe(event_type, handler)

        self.protocol("WM_DELETE_WINDOW", self._sur_fermeture)

    def _construire_widgets(self) -> None:
        """Construit et place les widgets de la fenêtre."""
        ligne_converter = ctk.CTkFrame(self)
        ligne_converter.grid_columnconfigure(1, weight=1)
        ligne_converter.grid_columnconfigure(4, weight=1)

        ctk.CTkLabel(ligne_converter, text="Depuis").grid(
            row=0, column=0, padx=(12, 8), pady=(12, 4)
        )
        sources = [ext.upper() for ext in sources_disponibles(self._registre.all())]
        self._menu_sources = ctk.CTkOptionMenu(
            ligne_converter,
            values=sources,
            state="normal",
            command=self._sur_source_choisie,
        )
        self._menu_sources.set(PLACEHOLDER_SOURCE)
        self._menu_sources.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=(12, 4))

        self._bouton_inverser = ctk.CTkButton(
            ligne_converter,
            text="⇄",
            width=36,
            state="disabled",
            command=self._sur_clic_inverser,
        )
        self._bouton_inverser.grid(row=0, column=2, padx=8, pady=(12, 4))

        ctk.CTkLabel(ligne_converter, text="Vers").grid(
            row=0, column=3, padx=(12, 8), pady=(12, 4)
        )
        self._menu_cibles = ctk.CTkOptionMenu(
            ligne_converter,
            values=[],
            state="disabled",
            command=self._sur_cible_choisie,
        )
        self._menu_cibles.set(PLACEHOLDER_CIBLE)
        self._menu_cibles.grid(row=0, column=4, sticky="ew", padx=(0, 8), pady=(12, 4))

        self._bouton_reinitialiser = ctk.CTkButton(
            ligne_converter,
            text="Réinitialiser",
            width=110,
            state="disabled",
            command=self._sur_clic_reinitialiser,
        )
        self._bouton_reinitialiser.grid(row=0, column=5, padx=(0, 12), pady=(12, 4))

        self._label_description = ctk.CTkLabel(ligne_converter, text="", anchor="w")
        self._label_description.grid(
            row=1, column=0, columnspan=6, sticky="ew", padx=12, pady=(0, 8)
        )
        ligne_converter.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="ew")

        # Flux unifié : actif d'emblée, filtré sur TOUTES les sources connues
        # tant qu'aucune n'est encore choisie (menu ou fichiers).
        self._file_selector = FileSelector(
            self,
            filetypes=filetypes_pour_sources(self._registre.all()),
            on_fichiers_choisis=self._sur_fichiers_choisis,
        )
        self._file_selector.grid(row=1, column=0, padx=16, pady=8, sticky="ew")

        self._options_panel = OptionsPanel(self)
        self._options_panel.grid(row=2, column=0, padx=16, pady=8, sticky="ew")

        self._output_selector = OutputSelector(
            self, on_dossier_choisi=self._sur_dossier_choisi
        )
        self._output_selector.grid(row=3, column=0, padx=16, pady=8, sticky="ew")

        self._bouton_convertir = ctk.CTkButton(
            self, text="Convertir", state="disabled", command=self._sur_clic_convertir
        )
        self._bouton_convertir.grid(row=4, column=0, padx=16, pady=8)

        self._progress = ProgressBar(self, on_ouvrir_dossier=self._ouvrir_dossier_sortie)
        self._progress.grid(row=5, column=0, padx=16, pady=(8, 16), sticky="ew")

    # --- Callbacks des widgets (thread Tk) -----------------------------------

    def _sur_fichiers_choisis(self, chemins: list[Path]) -> None:
        """Valide la sélection de fichiers, source déjà choisie ou à déduire.

        Une sélection mixte (extensions différentes) est toujours refusée.
        Ensuite, deux chemins selon le geste déjà fait par l'utilisateur :
        - Source choisie à la main (menu « Depuis ») : gardes historiques
          inchangées (correspondance à l'extension du converter déjà choisi).
        - Aucune source choisie, ou source précédemment déduite d'une
          sélection de fichiers : la nouvelle sélection déduit (ou re-déduit)
          la source via ``source_ext_depuis_fichiers`` ; une extension
          inconnue du registre est refusée. Sinon la source est figée dans le
          menu « Depuis » (désactivé), le menu « Vers » est peuplé des
          cibles compatibles, et la destination déjà choisie est conservée
          si elle reste compatible (sinon remise à « choisir » et options
          vidées), avec auto-sélection s'il n'existe qu'une seule cible.
        Dans tous les cas de refus, l'ancien affichage est restauré.
        """
        if not chemins:
            return
        if not extensions_homogenes(chemins):
            messagebox.showerror(
                "Sélection mixte",
                "Tous les fichiers doivent avoir la même extension : un seul "
                "type de conversion est appliqué à l'ensemble du lot.",
                parent=self,
            )
            # Le widget s'est déjà affiché : on restaure la sélection valide.
            self._file_selector.set_paths(self._etat.fichiers_source)
            return

        if self._source_courante is not None and not self._source_figee_par_fichiers:
            # Source choisie à la main : gardes historiques inchangées.
            label = self._etat.label_converter
            converter = self._registre.get(label) if label is not None else None
            if converter is not None and not correspond_au_converter(
                chemins, converter.source_ext
            ):
                messagebox.showerror(
                    "Fichiers incompatibles",
                    f"Ce converter attend des fichiers .{converter.source_ext}.",
                    parent=self,
                )
                self._file_selector.set_paths(self._etat.fichiers_source)
                return
            self._etat.choisir_fichiers(chemins)
            self._maj_bouton_convertir()
            self._maj_bouton_inverser()
            self._maj_bouton_reinitialiser()
            return

        # Aucune source choisie, ou source précédemment déduite des fichiers :
        # la nouvelle sélection dicte (ou change) la source.
        source_ext = source_ext_depuis_fichiers(chemins)
        extensions_connues = sources_disponibles(self._registre.all())
        if source_ext is None or source_ext not in extensions_connues:
            extension_affichee = source_ext or chemins[0].suffix.lstrip(".")
            messagebox.showerror(
                "Format non pris en charge",
                f"Aucun converter ne part des fichiers .{extension_affichee}.",
                parent=self,
            )
            self._file_selector.set_paths(self._etat.fichiers_source)
            return

        ancienne_cible = self._menu_cibles.get()
        cibles = converters_pour_source(self._registre.all(), source_ext)
        valeurs = [converter.target_ext.upper() for converter in cibles]

        self._source_courante = source_ext.upper()
        self._source_figee_par_fichiers = True
        self._menu_sources.set(self._source_courante)
        self._menu_sources.configure(state="disabled")
        self._menu_cibles.configure(values=valeurs, state="normal")

        self._etat.choisir_fichiers(chemins)

        if ancienne_cible in valeurs:
            # La destination déjà choisie reste compatible : on la conserve.
            self._menu_cibles.set(ancienne_cible)
            self._sur_cible_choisie(ancienne_cible)
        else:
            self._menu_cibles.set(PLACEHOLDER_CIBLE)
            self._etat.label_converter = None
            self._label_description.configure(text="")
            self._options_panel.afficher_options([])
            if len(valeurs) == 1:
                self._menu_cibles.set(valeurs[0])
                self._sur_cible_choisie(valeurs[0])

        self._maj_bouton_convertir()
        self._maj_bouton_inverser()
        self._maj_bouton_reinitialiser()

    def _sur_source_choisie(self, source: str) -> None:
        """Filtre le menu « Vers » sur la source choisie et réinitialise l'aval.

        Efface la description, vide l'``OptionsPanel`` et oublie le converter
        et les fichiers déjà choisis : tant que la cible n'est pas choisie,
        aucune conversion n'est possible. Resserre le filtre du
        ``FileSelector`` sur cette source, sans jamais le désactiver (flux
        unifié : les fichiers restent choisissables à tout moment). Si cette
        source n'admet qu'une seule cible, elle est sélectionnée
        automatiquement (évite un clic superflu).
        """
        self._source_courante = source
        self._source_figee_par_fichiers = False
        cibles = converters_pour_source(self._registre.all(), source)
        valeurs = [converter.target_ext.upper() for converter in cibles]
        self._menu_cibles.configure(values=valeurs, state="normal")
        self._menu_cibles.set(PLACEHOLDER_CIBLE)

        self._label_description.configure(text="")
        self._options_panel.afficher_options([])
        self._file_selector.set_filetypes(
            [(f"Fichiers {source.upper()}", f"*.{source.lower()}"), ("Tous les fichiers", "*.*")]
        )
        self._etat.label_converter = None
        self._etat.vider_fichiers()
        self._file_selector.set_paths([])
        self._maj_bouton_convertir()

        if len(valeurs) == 1:
            self._menu_cibles.set(valeurs[0])
            self._sur_cible_choisie(valeurs[0])
        self._maj_bouton_inverser()
        self._maj_bouton_reinitialiser()

    def _sur_cible_choisie(self, cible: str) -> None:
        """Résout le converter (source courante + cible) et affiche ses options.

        Reproduit le comportement historique d'un menu unique : description,
        options, filtres du sélecteur de fichiers, purge de la sélection
        devenue incompatible avec ce converter.
        """
        if self._source_courante is None:
            return
        converter = self._resoudre_converter(self._source_courante, cible)
        self._etat.choisir_converter(converter.label)
        self._label_description.configure(text=converter.description)
        self._options_panel.afficher_options(converter.supported_options)
        self._file_selector.set_filetypes(filetypes_pour_converter(converter))
        self._file_selector.set_enabled(True)
        if self._etat.fichiers_source and not correspond_au_converter(
            self._etat.fichiers_source, converter.source_ext
        ):
            self._etat.vider_fichiers()
            self._file_selector.set_paths([])
        self._maj_bouton_convertir()
        self._maj_bouton_inverser()

    def _sur_clic_inverser(self) -> None:
        """Intervertit source et cible en rechargeant les menus sur le converter miroir.

        Sans effet si aucun converter n'est choisi ou si le couple courant n'a pas
        d'inverse (le bouton est alors désactivé). Recharge les deux menus via le
        flux normal (``_sur_source_choisie`` puis ``_sur_cible_choisie``), ce qui
        vide la sélection de fichiers devenue incompatible.
        """
        label = self._etat.label_converter
        if label is None:
            return
        inverse = converter_inverse(self._registre.all(), self._registre.get(label))
        if inverse is None:
            return
        nouvelle_source = inverse.source_ext.upper()
        nouvelle_cible = inverse.target_ext.upper()
        self._menu_sources.set(nouvelle_source)
        self._sur_source_choisie(nouvelle_source)
        self._menu_cibles.set(nouvelle_cible)
        self._sur_cible_choisie(nouvelle_cible)

    def _resoudre_converter(self, source_ext: str, target_ext: str) -> BaseConverter:
        """Retrouve le converter correspondant à la paire (source, cible) affichée.

        La comparaison est insensible à la casse ; les paires (source_ext,
        target_ext) sont uniques dans le registre actuel. Lève ``KeyError``
        si la paire est introuvable (incohérence entre les deux menus).
        """
        for converter in converters_pour_source(self._registre.all(), source_ext):
            if converter.target_ext.lower() == target_ext.lstrip(".").lower():
                return converter
        raise KeyError(f"Aucun converter de {source_ext} vers {target_ext}")

    def _sur_dossier_choisi(self, dossier: Path | None) -> None:
        """Enregistre le dossier de sortie choisi (``None`` = à côté de la source)."""
        self._etat.dossier_sortie = dossier

    def _maj_bouton_convertir(self) -> None:
        """Active le bouton Convertir seulement si une conversion est possible."""
        self._bouton_convertir.configure(
            state="normal" if self._etat.peut_convertir() else "disabled"
        )

    def _maj_bouton_inverser(self) -> None:
        """Active le bouton d'inversion si le couple courant a un inverse et rien n'est sélectionné.

        Grisé dès qu'une sélection de fichiers existe : la source est alors
        figée par les fichiers, inverser n'a plus de sens (il ne doit donc
        plus jamais vider la sélection).
        """
        label = self._etat.label_converter
        inverse = None
        if label is not None:
            inverse = converter_inverse(self._registre.all(), self._registre.get(label))
        actif = inverse is not None and not self._etat.fichiers_source
        self._bouton_inverser.configure(state="normal" if actif else "disabled")

    def _maj_bouton_reinitialiser(self) -> None:
        """Active « Réinitialiser » dès qu'un fichier ou une source est sélectionné."""
        actif = bool(self._etat.fichiers_source) or self._source_courante is not None
        self._bouton_reinitialiser.configure(state="normal" if actif else "disabled")

    def _sur_clic_reinitialiser(self) -> None:
        """Remet toute la fenêtre à son état vierge et redonne le choix des deux flux.

        Vide la sélection de fichiers, remet les menus « Depuis »/« Vers » à
        leur placeholder (le menu « Depuis » redevient actif, même s'il avait
        été figé par une sélection de fichiers), efface la description et les
        options, et réactive le filtre générique du ``FileSelector``.
        """
        self._etat.vider_fichiers()
        self._etat.label_converter = None
        self._source_courante = None
        self._source_figee_par_fichiers = False

        self._file_selector.set_paths([])
        self._file_selector.set_filetypes(filetypes_pour_sources(self._registre.all()))

        self._menu_sources.configure(state="normal")
        self._menu_sources.set(PLACEHOLDER_SOURCE)
        self._menu_cibles.configure(values=[], state="disabled")
        self._menu_cibles.set(PLACEHOLDER_CIBLE)

        self._label_description.configure(text="")
        self._options_panel.afficher_options([])

        self._maj_bouton_convertir()
        self._maj_bouton_inverser()
        self._maj_bouton_reinitialiser()

    def _sur_clic_convertir(self) -> None:
        """Confirme l'écrasement éventuel puis lance la conversion du lot."""
        fichiers = self._etat.fichiers_source
        label = self._etat.label_converter
        if not fichiers or label is None or self._etat.en_cours:
            return
        converter = self._registre.get(label)
        if converter.regroupe_lot:
            self._lancer_conversion_groupe(converter)
            return
        sorties = self._etat.chemins_sortie(converter)
        collisions = detecter_collisions_sorties(sorties)
        if collisions:
            lignes = "\n".join(str(chemin) for chemin in collisions)
            messagebox.showerror(
                "Noms de sortie en conflit",
                "Plusieurs fichiers source de ce lot produiraient le même "
                "fichier de sortie, qui serait écrasé silencieusement :\n\n"
                f"{lignes}\n\n"
                "Renommez les fichiers source ou choisissez des dossiers de "
                "sortie distincts.",
                parent=self,
            )
            return
        # Les converters écrasent silencieusement : la confirmation se joue ici,
        # groupée pour tout le lot (une seule demande au lieu de N pop-ups).
        # Limitation v1 : les fichiers _pageN de PDF → JPG ne sont pas détectés.
        existants = [sortie for sortie in sorties if sortie.exists()]
        if existants and not messagebox.askyesno(
            "Fichiers existants",
            f"{self._resumer_existants(existants)}\n\nLes écraser ?",
            parent=self,
        ):
            return
        options = self._options_panel.get_valeurs()  # instantané pris dans le thread Tk
        taches = list(zip(fichiers, sorties))
        self._reinitialiser_lot(len(taches))
        self._dossier_lot = sorties[0].parent
        self._etat.demarrer_conversion()
        self._maj_bouton_convertir()
        self._progress.reinitialiser()
        # run() ne lève jamais : l'issue de chaque fichier arrive par le bus.
        threading.Thread(
            target=self._worker_batch,
            args=(converter, taches, options),
            daemon=True,
        ).start()

    def _lancer_conversion_groupe(self, converter: BaseConverter) -> None:
        """Confirme l'écrasement éventuel puis lance le regroupement en un seul fichier.

        Chemin dédié aux converters ``regroupe_lot`` : les fichiers sont triés
        naturellement (indépendamment de l'ordre de sélection) et produisent
        UNE seule sortie, nommée d'après le premier fichier après tri.
        """
        fichiers = trier_naturel(self._etat.fichiers_source)
        sortie = self._etat.chemin_sortie_groupe(converter)
        # Même formulation que le cas normal, appliquée à l'unique sortie.
        if sortie.exists() and not messagebox.askyesno(
            "Fichiers existants",
            f"{self._resumer_existants([sortie])}\n\nLes écraser ?",
            parent=self,
        ):
            return
        options = self._options_panel.get_valeurs()  # instantané pris dans le thread Tk
        self._reinitialiser_lot(1)
        self._suivi.total_groupe = len(fichiers)
        self._dossier_lot = sortie.parent
        self._etat.demarrer_conversion()
        self._maj_bouton_convertir()
        self._progress.reinitialiser()
        # run_groupe() ne lève jamais : l'issue arrive par le bus.
        threading.Thread(
            target=self._worker_groupe,
            args=(converter, fichiers, sortie, options),
            daemon=True,
        ).start()

    @staticmethod
    def _resumer_existants(existants: list[Path]) -> str:
        """Liste les chemins déjà présents, tronquée si le lot est long."""
        limite = 10
        lignes = [str(chemin) for chemin in existants[:limite]]
        reste = len(existants) - limite
        if reste > 0:
            lignes.append(f"… et {reste} autre(s)")
        entete = (
            "Ces fichiers existent déjà :"
            if len(existants) > 1
            else "Ce fichier existe déjà :"
        )
        return entete + "\n" + "\n".join(lignes)

    def _reinitialiser_lot(self, total: int) -> None:
        """Remet à zéro les compteurs d'avancement avant un nouveau lot."""
        self._suivi.reinitialiser(total)
        self._dossier_lot = None

    def _worker_batch(
        self,
        converter: BaseConverter,
        taches: list[tuple[Path, Path]],
        options: dict[str, int],
    ) -> None:
        """Convertit les fichiers l'un après l'autre puis finalise le lot.

        Exécuté dans un thread daemon. Chaque ``run()`` émet ses événements de
        façon synchrone ; ``_finaliser_batch`` est planifié en dernier, donc
        (FIFO des ``after``) après toutes les mises à jour de progression.
        """
        for source, sortie in taches:
            converter.run(source, sortie, options)
        self._planifier(self._finaliser_batch)

    def _worker_groupe(
        self,
        converter: BaseConverter,
        fichiers: list[Path],
        sortie: Path,
        options: dict[str, int],
    ) -> None:
        """Regroupe les fichiers en une seule sortie puis finalise le lot.

        Exécuté dans un thread daemon. ``run_groupe()`` n'émet ses événements
        (dont la progression) que de façon synchrone ; ``_finaliser_batch`` est
        planifié en dernier, donc (FIFO des ``after``) après elles.
        """
        converter.run_groupe(fichiers, sortie, options)
        self._planifier(self._finaliser_batch)

    # --- Handlers de l'event bus (appelés dans le thread worker) -------------

    def _planifier(self, fonction: Callable[[], None]) -> None:
        """Route un callback venu d'un thread worker vers le thread Tk.

        Silencieux si la fenêtre est détruite : un ``emit`` du worker peut
        être en vol au moment exact du ``destroy`` (``TclError``), ou la
        mainloop déjà terminée (``RuntimeError``).
        """
        if self._detruite:
            return
        try:
            self.after(0, fonction)
        except (tk.TclError, RuntimeError):
            pass

    def _sur_conversion_started(self, converter: str, input_path: str) -> None:
        nom = Path(input_path).name
        self._planifier(lambda n=nom: self._debuter_fichier(n))

    def _sur_conversion_progress(self, fraction: float) -> None:
        self._planifier(lambda f=fraction: self._maj_progression(f))

    def _sur_conversion_completed(self, output_path: str) -> None:
        self._planifier(self._compter_succes)

    def _sur_conversion_failed(self, message: str) -> None:
        self._planifier(lambda m=message: self._compter_echec(m))

    # --- Mises à jour replanifiées (thread Tk) --------------------------------

    def _debuter_fichier(self, nom: str) -> None:
        """Passe au fichier suivant du lot et affiche son statut initial."""
        self._suivi.debuter_fichier(nom)
        if self._suivi.total_groupe > 0:
            self._progress.set_statut(formater_progression_groupe(self._suivi.total_groupe, 0.0))
        else:
            self._progress.set_statut(
                formater_progression_batch(self._suivi.index, self._suivi.total, 0.0, nom)
            )

    def _maj_progression(self, fraction: float) -> None:
        """Met à jour la barre (progression globale du lot) et le statut."""
        globale = self._suivi.fraction_globale(fraction)
        self._progress.set_fraction(globale)
        if self._suivi.total_groupe > 0:
            self._progress.set_statut(
                formater_progression_groupe(self._suivi.total_groupe, fraction)
            )
        else:
            self._progress.set_statut(
                formater_progression_batch(
                    self._suivi.index, self._suivi.total, fraction, self._suivi.nom_courant
                )
            )

    def _compter_succes(self) -> None:
        """Comptabilise un fichier converti (finalisation différée au lot)."""
        self._suivi.compter_succes()

    def _compter_echec(self, message: str) -> None:
        """Comptabilise un échec sans interrompre le lot (récap à la fin)."""
        self._suivi.compter_echec(message)

    def _finaliser_batch(self) -> None:
        """Rétablit l'UI en fin de lot, affiche le récapitulatif et vide la sélection.

        Les chemins de sortie ne sont pas vérifiés sur disque : PDF → JPG
        écrit des fichiers ``_pageN``, pas le chemin annoncé. Le converter et
        ses options restent en place ; seule la sélection de fichiers est
        vidée, pour éviter de reconvertir accidentellement le même lot. Si le
        lot a produit au moins un succès, son dossier devient le dossier
        mémorisé pour le bouton « Ouvrir le dossier » ; un lot entièrement en
        échec ne touche ni au dossier mémorisé ni à l'état du bouton.
        """
        self._etat.terminer_conversion()
        self._progress.set_fraction(1.0)
        texte = formater_recap_batch(self._suivi.succes, self._suivi.echecs)
        self._progress.set_statut(texte, est_erreur=self._suivi.echecs > 0)
        if self._suivi.succes > 0 and self._dossier_lot is not None:
            self._dernier_dossier_converti = self._dossier_lot
            self._progress.set_ouvrir_actif(True)
        self._etat.vider_fichiers()
        self._file_selector.set_paths([])
        self._maj_bouton_convertir()
        # Un seul fichier réussi reste silencieux (comportement historique) ;
        # un lot montre un récap, un échec un avertissement détaillé.
        if self._suivi.echecs > 0:
            detail = "\n".join(self._suivi.messages_echec)
            messagebox.showwarning(
                "Conversion terminée avec des échecs",
                f"{texte}\n\n{detail}",
                parent=self,
            )
        elif self._suivi.total > 1 or self._suivi.total_groupe > 1:
            messagebox.showinfo("Conversion terminée", texte, parent=self)

    # --- Dossier de sortie -----------------------------------------------------

    def _ouvrir_dossier_sortie(self) -> None:
        """Ouvre dans l'explorateur le dossier du dernier lot converti avec succès.

        Silencieux si aucun lot n'a encore réussi ; un message d'erreur si le
        dossier mémorisé n'existe plus sur disque (déplacé/supprimé entre-temps)
        ou si l'ouverture échoue (dossier réseau démonté, association de
        l'explorateur cassée…), plutôt qu'un traceback avalé par Tk.
        """
        if self._dernier_dossier_converti is None:
            return
        if not self._dernier_dossier_converti.exists():
            messagebox.showerror(
                "Dossier introuvable",
                f"Le dossier « {self._dernier_dossier_converti} » n'existe plus.",
                parent=self,
            )
            return
        try:
            os.startfile(self._dernier_dossier_converti)  # application ciblée Windows uniquement
        except OSError as erreur:
            messagebox.showerror(
                "Impossible d'ouvrir le dossier",
                f"Le dossier « {self._dernier_dossier_converti} » n'a pas pu être "
                f"ouvert : {erreur}",
                parent=self,
            )

    # --- Fermeture -------------------------------------------------------------

    def _sur_fermeture(self) -> None:
        """Avertit si une conversion est en cours puis détruit la fenêtre.

        Le thread daemon tué à la sortie ne tue PAS un ``ffmpeg.exe`` enfant :
        l'utilisateur doit confirmer en connaissance de cause.
        """
        if self._etat.en_cours and not messagebox.askyesno(
            "Conversion en cours",
            "Une conversion est en cours ; quitter maintenant peut laisser "
            "des fichiers incomplets. Quitter quand même ?",
            parent=self,
        ):
            return
        self._detruite = True
        for event_type, handler in self._abonnements:
            event_bus.unsubscribe(event_type, handler)
        self.destroy()
