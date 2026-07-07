"""Tests de BaseConverter (app/core/base.py)."""

from pathlib import Path

import pytest

from app.converters.pdf_to_jpg import PdfToJpgConverter
from app.converters.wav_to_mp3 import WavToMp3Converter
from app.core.base import BaseConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError

Evenement = tuple[EventType, dict[str, object]]


class FakeConverter(BaseConverter):
    """Converter factice : enregistre les options reçues et signale mi-parcours."""

    label = "TXT → OUT"
    description = "Converter factice pour les tests"
    supported_options = [
        {"name": "qualite", "type": "slider", "min": 1, "max": 100, "default": 80},
    ]

    def __init__(self) -> None:
        super().__init__("txt", "out")
        self.options_recues: dict[str, object] | None = None

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        self.options_recues = options
        self.report_progress(0.5)


class FakeConverterEnEchec(FakeConverter):
    """Converter factice dont la conversion échoue toujours."""

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        raise ConversionError("échec simulé")


class FakeConverterGroupe(FakeConverter):
    """Converter factice qui regroupe tout un lot d'entrées en une seule sortie."""

    regroupe_lot = True

    def __init__(self) -> None:
        super().__init__()
        self.input_paths_recus: list[Path] | None = None

    def convert_groupe(
        self, input_paths: list[Path], output_path: Path, options: dict[str, object]
    ) -> None:
        self.input_paths_recus = input_paths
        self.options_recues = options


@pytest.fixture
def evenements() -> list[Evenement]:
    """Enregistre tous les événements émis sur le bus global pendant le test."""
    recus: list[Evenement] = []
    callbacks = {
        event_type: (lambda et: lambda **data: recus.append((et, data)))(event_type)
        for event_type in EventType
    }
    for event_type, callback in callbacks.items():
        event_bus.subscribe(event_type, callback)
    yield recus
    for event_type, callback in callbacks.items():
        event_bus.unsubscribe(event_type, callback)


@pytest.fixture
def fichier_txt(tmp_path: Path) -> Path:
    """Crée un fichier source .txt valide."""
    fichier = tmp_path / "source.txt"
    fichier.write_text("contenu", encoding="utf-8")
    return fichier


def types(evenements: list[Evenement]) -> list[EventType]:
    """Extrait la séquence des types d'événements."""
    return [event_type for event_type, _ in evenements]


def test_succes_emet_started_progress_completed(
    evenements: list[Evenement], fichier_txt: Path, tmp_path: Path
) -> None:
    """En cas de succès : STARTED, la progression de convert(), puis COMPLETED."""
    sortie = tmp_path / "resultat.out"

    FakeConverter().run(fichier_txt, sortie)

    assert types(evenements) == [
        EventType.CONVERSION_STARTED,
        EventType.CONVERSION_PROGRESS,
        EventType.CONVERSION_COMPLETED,
    ]
    assert evenements[0][1] == {"converter": "TXT → OUT", "input_path": str(fichier_txt)}
    assert evenements[2][1] == {"output_path": str(sortie)}


def test_echec_de_convert_emet_failed(
    evenements: list[Evenement], fichier_txt: Path, tmp_path: Path
) -> None:
    """Une ConversionError dans convert() est signalée par CONVERSION_FAILED."""
    FakeConverterEnEchec().run(fichier_txt, tmp_path / "resultat.out")

    assert types(evenements) == [EventType.CONVERSION_STARTED, EventType.CONVERSION_FAILED]
    assert "échec simulé" in str(evenements[1][1]["message"])


def test_fichier_introuvable_emet_failed(evenements: list[Evenement], tmp_path: Path) -> None:
    """Un fichier source inexistant échoue sans appeler convert()."""
    converter = FakeConverter()

    converter.run(tmp_path / "absent.txt", tmp_path / "resultat.out")

    assert types(evenements) == [EventType.CONVERSION_STARTED, EventType.CONVERSION_FAILED]
    assert converter.options_recues is None


def test_mauvaise_extension_emet_failed(evenements: list[Evenement], tmp_path: Path) -> None:
    """Une extension source inattendue échoue sans appeler convert()."""
    fichier = tmp_path / "source.wav"
    fichier.write_text("x", encoding="utf-8")
    converter = FakeConverter()

    converter.run(fichier, tmp_path / "resultat.out")

    assert types(evenements) == [EventType.CONVERSION_STARTED, EventType.CONVERSION_FAILED]
    assert converter.options_recues is None


def test_options_completees_par_les_defauts(fichier_txt: Path, tmp_path: Path) -> None:
    """Les options fournies sont fusionnées avec les défauts de supported_options."""
    converter = FakeConverter()

    converter.run(fichier_txt, tmp_path / "resultat.out")
    assert converter.options_recues == {"qualite": 80}

    converter.run(fichier_txt, tmp_path / "resultat.out", {"qualite": 30})
    assert converter.options_recues == {"qualite": 30}


def test_report_progress_borne_la_fraction(
    evenements: list[Evenement], fichier_txt: Path, tmp_path: Path
) -> None:
    """La fraction de progression est bornée à l'intervalle 0.0..1.0."""

    class ConverterHorsBornes(FakeConverter):
        def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
            self.report_progress(-0.5)
            self.report_progress(1.5)

    ConverterHorsBornes().run(fichier_txt, tmp_path / "resultat.out")

    fractions = [data["fraction"] for event_type, data in evenements
                 if event_type is EventType.CONVERSION_PROGRESS]
    assert fractions == [0.0, 1.0]


def test_run_groupe_succes_emet_started_completed(
    evenements: list[Evenement], tmp_path: Path
) -> None:
    """En cas de succès : STARTED (input_path = premier fichier) puis COMPLETED."""
    fichier1 = tmp_path / "un.txt"
    fichier2 = tmp_path / "deux.txt"
    fichier1.write_text("un", encoding="utf-8")
    fichier2.write_text("deux", encoding="utf-8")
    sortie = tmp_path / "resultat.out"
    converter = FakeConverterGroupe()

    converter.run_groupe([fichier1, fichier2], sortie, {"qualite": 30})

    assert types(evenements) == [
        EventType.CONVERSION_STARTED,
        EventType.CONVERSION_COMPLETED,
    ]
    assert evenements[0][1] == {"converter": "TXT → OUT", "input_path": str(fichier1)}
    assert evenements[1][1] == {"output_path": str(sortie)}
    assert converter.input_paths_recus == [fichier1, fichier2]
    assert converter.options_recues == {"qualite": 30}


def test_run_groupe_liste_vide_emet_failed(evenements: list[Evenement], tmp_path: Path) -> None:
    """Une liste d'entrées vide échoue sans appeler convert_groupe()."""
    converter = FakeConverterGroupe()

    converter.run_groupe([], tmp_path / "resultat.out")

    assert types(evenements) == [EventType.CONVERSION_STARTED, EventType.CONVERSION_FAILED]
    assert evenements[0][1] == {"converter": "TXT → OUT", "input_path": ""}
    assert "Aucun fichier source à regrouper." in str(evenements[1][1]["message"])
    assert converter.input_paths_recus is None


def test_run_groupe_fichier_manquant_emet_failed(
    evenements: list[Evenement], fichier_txt: Path, tmp_path: Path
) -> None:
    """Un fichier manquant dans le lot échoue sans appeler convert_groupe()."""
    converter = FakeConverterGroupe()

    converter.run_groupe([fichier_txt, tmp_path / "absent.txt"], tmp_path / "resultat.out")

    assert types(evenements) == [EventType.CONVERSION_STARTED, EventType.CONVERSION_FAILED]
    assert converter.input_paths_recus is None


def test_run_groupe_mauvaise_extension_emet_failed(
    evenements: list[Evenement], fichier_txt: Path, tmp_path: Path
) -> None:
    """Un fichier de mauvaise extension dans le lot échoue sans appeler convert_groupe()."""
    fichier_wav = tmp_path / "source.wav"
    fichier_wav.write_text("x", encoding="utf-8")
    converter = FakeConverterGroupe()

    converter.run_groupe([fichier_txt, fichier_wav], tmp_path / "resultat.out")

    assert types(evenements) == [EventType.CONVERSION_STARTED, EventType.CONVERSION_FAILED]
    assert converter.input_paths_recus is None


def test_run_groupe_sans_implementation_emet_failed(
    evenements: list[Evenement], fichier_txt: Path, tmp_path: Path
) -> None:
    """Un converter avec regroupe_lot = True mais sans convert_groupe() échoue proprement."""
    converter = FakeConverter()

    converter.run_groupe([fichier_txt], tmp_path / "resultat.out")

    assert types(evenements) == [EventType.CONVERSION_STARTED, EventType.CONVERSION_FAILED]
    message = str(evenements[1][1]["message"])
    assert "Erreur inattendue" in message


def test_regroupe_lot_faux_par_defaut() -> None:
    """regroupe_lot vaut False par défaut sur les converters existants."""
    assert FakeConverter().regroupe_lot is False
    assert PdfToJpgConverter().regroupe_lot is False
    assert WavToMp3Converter().regroupe_lot is False


def test_exception_inattendue_emet_failed(
    evenements: list[Evenement], fichier_txt: Path, tmp_path: Path
) -> None:
    """Une exception hors ConversionError (bug) est signalée par CONVERSION_FAILED.

    run() tourne dans un thread worker : une exception qui remonterait y serait
    perdue et laisserait le GUI figé « en cours… » sans aucun événement.
    """

    class ConverterBogue(FakeConverter):
        def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
            raise ValueError("bug")

    ConverterBogue().run(fichier_txt, tmp_path / "resultat.out")

    assert types(evenements) == [EventType.CONVERSION_STARTED, EventType.CONVERSION_FAILED]
    message = str(evenements[1][1]["message"])
    assert "Erreur inattendue" in message
    assert "bug" in message
