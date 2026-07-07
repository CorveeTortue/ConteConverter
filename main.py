"""Point d'entrée de l'application ConteConverter."""

import customtkinter as ctk

from app.core.registry import ConverterRegistry
from app.gui.main_window import MainWindow


def main() -> None:
    """Configure customtkinter, découvre les converters et lance la fenêtre."""
    ctk.set_appearance_mode("system")
    ctk.set_default_color_theme("blue")
    registre = ConverterRegistry()
    registre.discover()
    MainWindow(registre).mainloop()


if __name__ == "__main__":
    main()
