"""Widget de sélection des fichiers source à convertir."""

import tkinter as tk
from collections.abc import Callable, Sequence
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from app.gui.logic import resumer_selection


class FileSelector(ctk.CTkFrame):
    """Ligne « Fichiers source » : champ en lecture seule + bouton Parcourir.

    Widget « bête » : il ne connaît pas le registre ; les filtres du dialogue
    lui sont fournis et les fichiers choisis sont remontés via
    ``on_fichiers_choisis``. La multi-sélection est autorisée ; le champ
    n'affiche qu'un résumé compact (voir ``resumer_selection``).
    """

    def __init__(
        self,
        master: tk.Misc,
        filetypes: list[tuple[str, str]],
        on_fichiers_choisis: Callable[[list[Path]], None],
    ) -> None:
        super().__init__(master)
        self._filetypes = filetypes
        self._on_fichiers_choisis = on_fichiers_choisis
        self._chemins: list[Path] = []
        #: Le champ est en lecture seule : on écrit via la variable, pas insert().
        self._texte = tk.StringVar(value="")

        self.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text="Fichiers source").grid(
            row=0, column=0, padx=(12, 8), pady=12
        )
        champ = ctk.CTkEntry(self, textvariable=self._texte, state="readonly")
        champ.grid(row=0, column=1, sticky="ew", pady=12)
        self._bouton_parcourir = ctk.CTkButton(
            self, text="Parcourir…", width=110, command=self._parcourir
        )
        self._bouton_parcourir.grid(row=0, column=2, padx=(8, 12), pady=12)

    def _parcourir(self) -> None:
        """Ouvre le dialogue natif et notifie le parent si des fichiers sont choisis."""
        chemins = filedialog.askopenfilenames(
            parent=self.winfo_toplevel(),
            title="Choisir les fichiers à convertir",
            filetypes=self._filetypes,
        )
        if not chemins:  # tuple vide si l'utilisateur annule
            return
        selection = [Path(chemin) for chemin in chemins]
        self.set_paths(selection)
        self._on_fichiers_choisis(selection)

    def get_paths(self) -> list[Path]:
        """Fichiers actuellement affichés (liste éventuellement vide)."""
        return list(self._chemins)

    def set_paths(self, chemins: Sequence[Path]) -> None:
        """Affiche le résumé de ``chemins`` dans le champ (sans notifier le parent)."""
        self._chemins = list(chemins)
        self._texte.set(resumer_selection(self._chemins))

    def set_filetypes(self, filetypes: list[tuple[str, str]]) -> None:
        """Change les filtres du dialogue d'ouverture (converter choisi)."""
        self._filetypes = filetypes

    def set_enabled(self, actif: bool) -> None:
        """Grise ou dégrise le bouton « Parcourir… » (aucun converter choisi = gris)."""
        self._bouton_parcourir.configure(state="normal" if actif else "disabled")
