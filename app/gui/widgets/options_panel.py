"""Panneau d'options reconstruit depuis les ``supported_options`` d'un converter."""

import tkinter as tk

import customtkinter as ctk

from app.gui.logic import SpecSlider, normaliser_specs


class OptionsPanel(ctk.CTkFrame):
    """Affiche un slider par option et fournit les valeurs courantes (entières)."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self._valeurs: dict[str, int] = {}
        self._etiquettes: dict[str, ctk.CTkLabel] = {}
        self.grid_columnconfigure(1, weight=1)

    def afficher_options(self, specs: list[dict[str, object]]) -> None:
        """Reconstruit une ligne (libellé, slider, valeur) par option slider."""
        self.vider()
        for ligne, spec in enumerate(normaliser_specs(specs)):
            self._construire_ligne(ligne, spec)

    def _construire_ligne(self, ligne: int, spec: SpecSlider) -> None:
        """Construit la ligne d'une option et initialise sa valeur au défaut."""
        ctk.CTkLabel(self, text=spec.label).grid(
            row=ligne, column=0, padx=(12, 8), pady=8, sticky="w"
        )
        slider = ctk.CTkSlider(
            self,
            from_=spec.minimum,
            to=spec.maximum,
            number_of_steps=spec.nombre_de_pas,
            command=lambda valeur, nom=spec.name: self._enregistrer_valeur(nom, valeur),
        )
        slider.grid(row=ligne, column=1, sticky="ew", pady=8)
        etiquette = ctk.CTkLabel(self, text=str(spec.default), width=40)
        etiquette.grid(row=ligne, column=2, padx=(8, 12), pady=8)
        self._etiquettes[spec.name] = etiquette
        # slider.set() ne déclenche pas command : initialiser la valeur à la main.
        slider.set(spec.default)
        self._valeurs[spec.name] = spec.default

    def _enregistrer_valeur(self, nom: str, valeur: float) -> None:
        """Arrondit la valeur du slider à l'entier et met à jour l'affichage."""
        entier = int(round(valeur))
        self._valeurs[nom] = entier
        self._etiquettes[nom].configure(text=str(entier))

    def get_valeurs(self) -> dict[str, int]:
        """Instantané des valeurs courantes, prêt pour ``BaseConverter.run``."""
        return dict(self._valeurs)

    def vider(self) -> None:
        """Détruit toutes les lignes d'options et oublie les valeurs."""
        for widget in self.winfo_children():
            widget.destroy()
        self._valeurs.clear()
        self._etiquettes.clear()
