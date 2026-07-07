"""Classe de base abstraite de tous les converters de l'application."""

from abc import ABC, abstractmethod
from pathlib import Path

from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError


class BaseConverter(ABC):
    """Contrat commun des converters : métadonnées, validation et événements.

    Les sous-classes déclarent ``label``, ``description`` et
    ``supported_options`` (specs des widgets d'options du GUI), appellent
    ``super().__init__("ext_src", "ext_dst")`` et implémentent ``convert()``.
    La logique doit rester pure : aucun import GUI, aucune boîte de dialogue.
    Les converters qui regroupent tout un lot d'entrées en une seule sortie
    déclarent ``regroupe_lot = True`` et implémentent ``convert_groupe()``.
    """

    #: Nom affiché dans le GUI (ex. « PDF → JPG »).
    label: str = ""
    #: Description courte affichée sous le label.
    description: str = ""
    #: Specs des options : dicts avec au moins ``name`` et ``default``
    #: (plus ``label`` — libellé affichable dans le GUI —, ``type``,
    #: ``min``, ``max``… consommés par l'OptionsPanel).
    supported_options: list[dict[str, object]] = []
    #: Les converters qui savent regrouper tout un lot d'entrées en UNE
    #: seule sortie mettent ce drapeau à ``True`` et implémentent
    #: ``convert_groupe()``. Le GUI le consulte avant d'appeler ``run_groupe()``.
    regroupe_lot: bool = False

    def __init__(self, source_ext: str, target_ext: str) -> None:
        """Enregistre les extensions source et cible, sans point, en minuscules."""
        self.source_ext = source_ext.lstrip(".").lower()
        self.target_ext = target_ext.lstrip(".").lower()

    @abstractmethod
    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Effectue la conversion ; lève ``ConversionError`` en cas d'échec attendu."""

    def convert_groupe(
        self, input_paths: list[Path], output_path: Path, options: dict[str, object]
    ) -> None:
        """Regroupe plusieurs fichiers source en une seule sortie.

        Seuls les converters déclarant ``regroupe_lot = True`` implémentent
        cette méthode ; l'implémentation par défaut lève ``NotImplementedError``.
        L'ordre de ``input_paths`` est celui des pages/du contenu produit : le
        converter le préserve, il ne le trie pas.
        """
        raise NotImplementedError

    def run(self, input_path: Path, output_path: Path, options: dict[str, object] | None = None) -> None:
        """Enveloppe ``convert()`` : validation, options par défaut et événements.

        Émet ``CONVERSION_STARTED`` puis, selon l'issue, ``CONVERSION_COMPLETED``
        ou ``CONVERSION_FAILED``. Aucune exception ne remonte : ``run()`` est
        destiné à être appelé depuis un thread worker, où elle serait perdue et
        laisserait le GUI figé « en cours… ». Les échecs attendus
        (``ConversionError``) comme les exceptions imprévues (bugs) sont donc
        signalés par ``CONVERSION_FAILED``.
        """
        merged_options = self._merge_options(options or {})
        event_bus.emit(
            EventType.CONVERSION_STARTED,
            converter=self.label,
            input_path=str(input_path),
        )
        try:
            self._validate_input(input_path)
            self.convert(input_path, output_path, merged_options)
        except ConversionError as erreur:
            event_bus.emit(EventType.CONVERSION_FAILED, message=str(erreur))
        except Exception as erreur:  # filet de sécurité : voir docstring
            event_bus.emit(
                EventType.CONVERSION_FAILED,
                message=f"Erreur inattendue ({type(erreur).__name__}) : {erreur}",
            )
        else:
            event_bus.emit(EventType.CONVERSION_COMPLETED, output_path=str(output_path))

    def run_groupe(
        self,
        input_paths: list[Path],
        output_path: Path,
        options: dict[str, object] | None = None,
    ) -> None:
        """Enveloppe ``convert_groupe()`` : validation, options par défaut et événements.

        Miroir de ``run()`` pour le cas d'un lot regroupé en une seule sortie.
        Émet ``CONVERSION_STARTED`` puis, selon l'issue, ``CONVERSION_COMPLETED``
        ou ``CONVERSION_FAILED``. Aucune exception ne remonte : ``run_groupe()``
        est destiné à être appelé depuis un thread worker, où elle serait perdue
        et laisserait le GUI figé « en cours… ». Les échecs attendus
        (``ConversionError``) comme les exceptions imprévues (bugs) sont donc
        signalés par ``CONVERSION_FAILED``.
        """
        merged_options = self._merge_options(options or {})
        event_bus.emit(
            EventType.CONVERSION_STARTED,
            converter=self.label,
            input_path=str(input_paths[0]) if input_paths else "",
        )
        try:
            if not input_paths:
                raise ConversionError("Aucun fichier source à regrouper.")
            for input_path in input_paths:
                self._validate_input(input_path)
            self.convert_groupe(input_paths, output_path, merged_options)
        except ConversionError as erreur:
            event_bus.emit(EventType.CONVERSION_FAILED, message=str(erreur))
        except Exception as erreur:  # filet de sécurité : voir docstring
            event_bus.emit(
                EventType.CONVERSION_FAILED,
                message=f"Erreur inattendue ({type(erreur).__name__}) : {erreur}",
            )
        else:
            event_bus.emit(EventType.CONVERSION_COMPLETED, output_path=str(output_path))

    def report_progress(self, fraction: float) -> None:
        """Émet la progression, bornée à l'intervalle ``0.0..1.0``."""
        event_bus.emit(
            EventType.CONVERSION_PROGRESS,
            fraction=max(0.0, min(1.0, fraction)),
        )

    def _validate_input(self, input_path: Path) -> None:
        """Vérifie que le fichier source existe et porte la bonne extension."""
        if not input_path.is_file():
            raise ConversionError(f"Fichier introuvable : {input_path}")
        if input_path.suffix.lstrip(".").lower() != self.source_ext:
            raise ConversionError(
                f"Extension inattendue : {input_path.suffix or '(aucune)'} "
                f"au lieu de .{self.source_ext}"
            )

    def _merge_options(self, options: dict[str, object]) -> dict[str, object]:
        """Complète les options fournies par les défauts de ``supported_options``."""
        merged = {spec["name"]: spec["default"] for spec in self.supported_options}
        merged.update(options)
        return merged

    def _option_int(self, options: dict[str, object], nom: str) -> int:
        """Retourne l'option ``nom`` convertie en entier (valeurs des sliders GUI,
        déjà fusionnées avec leurs défauts par ``_merge_options``)."""
        return int(options[nom])  # type: ignore[call-overload]
