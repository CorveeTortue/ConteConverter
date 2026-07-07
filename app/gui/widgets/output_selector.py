"""Widget de choix du dossier de sortie (optionnel)."""

import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

#: Texte affiché quand aucun dossier n'est choisi (sortie à côté de la source).
TEXTE_DOSSIER_DEFAUT = "(à côté du fichier source)"


class OutputSelector(ctk.CTkFrame):
    """Ligne « Dossier de sortie » : champ en lecture seule + Choisir/Par défaut.

    ``None`` signifie « à côté du fichier source » (comportement par défaut de
    ``get_output_path``) ; le choix est remonté via ``on_dossier_choisi``.
    """

    def __init__(
        self,
        master: tk.Misc,
        on_dossier_choisi: Callable[[Path | None], None],
    ) -> None:
        super().__init__(master)
        self._on_dossier_choisi = on_dossier_choisi
        self._dossier: Path | None = None
        self._texte = tk.StringVar(value=TEXTE_DOSSIER_DEFAUT)

        self.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text="Dossier de sortie").grid(
            row=0, column=0, padx=(12, 8), pady=12
        )
        champ = ctk.CTkEntry(self, textvariable=self._texte, state="readonly")
        champ.grid(row=0, column=1, sticky="ew", pady=12)
        ctk.CTkButton(self, text="Choisir…", width=110, command=self._choisir).grid(
            row=0, column=2, padx=(8, 4), pady=12
        )
        ctk.CTkButton(
            self, text="Par défaut", width=110, command=self._remettre_defaut
        ).grid(row=0, column=3, padx=(4, 12), pady=12)

    def _choisir(self) -> None:
        """Ouvre le dialogue natif et notifie le parent si un dossier est choisi."""
        dossier = filedialog.askdirectory(
            parent=self.winfo_toplevel(),
            title="Choisir le dossier de sortie",
        )
        if not dossier:  # chaîne vide si l'utilisateur annule
            return
        self._dossier = Path(dossier)
        self._texte.set(str(self._dossier))
        self._on_dossier_choisi(self._dossier)

    def _remettre_defaut(self) -> None:
        """Revient au comportement par défaut : sortie à côté de la source."""
        self._dossier = None
        self._texte.set(TEXTE_DOSSIER_DEFAUT)
        self._on_dossier_choisi(None)
