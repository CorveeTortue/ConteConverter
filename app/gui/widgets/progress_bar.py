"""Widget de progression : barre déterminée + label de statut + bouton dossier."""

import tkinter as tk
from collections.abc import Callable

import customtkinter as ctk

#: Couleur du texte de statut en cas d'échec (lisible en thème clair et sombre).
COULEUR_ERREUR = "#d64545"

#: Largeur fixe du bouton « Ouvrir le dossier », pour ne pas dépendre du texte.
LARGEUR_BOUTON_OUVRIR = 150


class ProgressBar(ctk.CTkFrame):
    """Barre de progression (fraction ``0.0..1.0``), statut et accès au dossier de sortie.

    Le bouton « Ouvrir le dossier » ne connaît pas le dossier à ouvrir : c'est
    le parent qui fournit ``on_ouvrir_dossier`` et décide de l'activer via
    ``set_ouvrir_actif`` (le widget reste « bête »).
    """

    def __init__(self, master: tk.Misc, on_ouvrir_dossier: Callable[[], None]) -> None:
        super().__init__(master)
        self.grid_columnconfigure(0, weight=1)
        self._barre = ctk.CTkProgressBar(self)
        self._barre.set(0)  # la barre customtkinter démarre à 0.5 par défaut
        self._barre.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(12, 4))
        self._label = ctk.CTkLabel(self, text="Prêt", anchor="w")
        self._couleur_normale = self._label.cget("text_color")
        self._label.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
        self._bouton_ouvrir = ctk.CTkButton(
            self,
            text="📂 Ouvrir le dossier",
            width=LARGEUR_BOUTON_OUVRIR,
            state="disabled",
            command=on_ouvrir_dossier,
        )
        self._bouton_ouvrir.grid(row=1, column=1, sticky="e", padx=(0, 12), pady=(0, 8))

    def reinitialiser(self) -> None:
        """Remet la barre à zéro et le statut à « Prêt » (le bouton dossier n'est pas touché)."""
        self._barre.set(0)
        self.set_statut("Prêt")

    def set_ouvrir_actif(self, actif: bool) -> None:
        """Active ou désactive le bouton « Ouvrir le dossier »."""
        self._bouton_ouvrir.configure(state="normal" if actif else "disabled")

    def set_fraction(self, fraction: float) -> None:
        """Affiche la progression (fraction entre 0.0 et 1.0)."""
        self._barre.set(fraction)

    def set_statut(self, message: str, est_erreur: bool = False) -> None:
        """Affiche le message de statut, en rouge si ``est_erreur``."""
        self._label.configure(
            text=message,
            text_color=COULEUR_ERREUR if est_erreur else self._couleur_normale,
        )
