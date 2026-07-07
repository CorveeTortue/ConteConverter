"""Tests du converter FLAC → MP3 (app/converters/flac_to_mp3.py)."""

from pathlib import Path

import pytest

from app.converters.flac_to_mp3 import FlacToMp3Converter
from app.converters.wav_to_flac import WavToFlacConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry
from app.utils.ffmpeg import get_ffmpeg_path
from tests.conftest import est_un_mp3

ffmpeg_requis = pytest.mark.skipif(
    not get_ffmpeg_path().is_file(),
    reason="ffmpeg.exe absent de assets/ffmpeg/ (voir README)",
)

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"bitrate_kbps": 192}


@pytest.fixture
def fichier_flac(fichier_wav: Path, tmp_path: Path) -> Path:
    """Encode le WAV de test en FLAC, pour servir de source à FLAC → MP3."""
    sortie = tmp_path / "source.flac"
    WavToFlacConverter().convert(fichier_wav, sortie, {})
    return sortie


@ffmpeg_requis
def test_produit_un_mp3(fichier_flac: Path, tmp_path: Path) -> None:
    """La conversion produit un fichier MP3 valide."""
    sortie = tmp_path / "resultat.mp3"

    FlacToMp3Converter().convert(fichier_flac, sortie, OPTIONS)

    assert sortie.is_file()
    assert est_un_mp3(sortie)


@ffmpeg_requis
def test_le_bitrate_controle_la_taille(fichier_flac: Path, tmp_path: Path) -> None:
    """Un débit plus élevé produit un fichier plus gros."""
    FlacToMp3Converter().convert(fichier_flac, tmp_path / "bas.mp3", {"bitrate_kbps": 64})
    FlacToMp3Converter().convert(fichier_flac, tmp_path / "haut.mp3", {"bitrate_kbps": 320})

    assert (tmp_path / "haut.mp3").stat().st_size > (tmp_path / "bas.mp3").stat().st_size


@ffmpeg_requis
def test_entree_corrompue_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .flac illisible (vide) est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.flac"
    fichier.write_bytes(b"")

    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        FlacToMp3Converter().convert(fichier, tmp_path / "resultat.mp3", OPTIONS)


@ffmpeg_requis
def test_dossier_de_sortie_inexistant_leve_conversion_error(
    fichier_flac: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, pas un bug."""
    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        FlacToMp3Converter().convert(
            fichier_flac, tmp_path / "inexistant" / "resultat.mp3", OPTIONS
        )


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("FLAC → MP3")

    assert converter.source_ext == "flac"
    assert converter.target_ext == "mp3"


@ffmpeg_requis
def test_progression_atteint_un(fichier_flac: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        FlacToMp3Converter().convert(fichier_flac, tmp_path / "resultat.mp3", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
