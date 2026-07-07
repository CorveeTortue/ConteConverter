"""Tests du converter WAV → MP3 (app/converters/wav_to_mp3.py)."""

from pathlib import Path

import pytest

from app.converters.wav_to_mp3 import WavToMp3Converter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.utils.ffmpeg import get_ffmpeg_path
from tests.conftest import est_un_mp3

ffmpeg_requis = pytest.mark.skipif(
    not get_ffmpeg_path().is_file(),
    reason="ffmpeg.exe absent de assets/ffmpeg/ (voir README)",
)

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"bitrate_kbps": 192}


@ffmpeg_requis
def test_produit_un_mp3(fichier_wav: Path, tmp_path: Path) -> None:
    """La conversion produit un fichier MP3 valide."""
    sortie = tmp_path / "resultat.mp3"

    WavToMp3Converter().convert(fichier_wav, sortie, OPTIONS)

    assert sortie.is_file()
    assert est_un_mp3(sortie)


@ffmpeg_requis
def test_progression_emise_sur_le_bus(fichier_wav: Path, tmp_path: Path) -> None:
    """La progression FFmpeg est relayée sur le bus d'événements."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        WavToMp3Converter().convert(fichier_wav, tmp_path / "resultat.mp3", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions, "aucune progression émise"
    assert all(0.0 <= f <= 1.0 for f in fractions)


@ffmpeg_requis
def test_le_bitrate_controle_la_taille(fichier_wav: Path, tmp_path: Path) -> None:
    """Un débit plus élevé produit un fichier plus gros."""
    WavToMp3Converter().convert(fichier_wav, tmp_path / "bas.mp3", {"bitrate_kbps": 64})
    WavToMp3Converter().convert(fichier_wav, tmp_path / "haut.mp3", {"bitrate_kbps": 320})

    assert (tmp_path / "haut.mp3").stat().st_size > (tmp_path / "bas.mp3").stat().st_size


@ffmpeg_requis
def test_dossier_de_sortie_inexistant_leve_conversion_error(
    fichier_wav: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, pas un bug."""
    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        WavToMp3Converter().convert(
            fichier_wav, tmp_path / "inexistant" / "resultat.mp3", OPTIONS
        )
