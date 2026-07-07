"""Tests du converter MP3 → WAV (app/converters/mp3_to_wav.py)."""

from pathlib import Path

import pytest

from app.converters.mp3_to_wav import Mp3ToWavConverter
from app.converters.wav_to_mp3 import WavToMp3Converter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.utils.ffmpeg import get_ffmpeg_path

ffmpeg_requis = pytest.mark.skipif(
    not get_ffmpeg_path().is_file(),
    reason="ffmpeg.exe absent de assets/ffmpeg/ (voir README)",
)

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}


@pytest.fixture
def fichier_mp3(fichier_wav: Path, tmp_path: Path) -> Path:
    """Encode le WAV de test en MP3, pour servir de source à MP3 → WAV."""
    sortie = tmp_path / "source.mp3"
    WavToMp3Converter().convert(fichier_wav, sortie, {"bitrate_kbps": 192})
    return sortie


@ffmpeg_requis
def test_produit_un_wav(fichier_mp3: Path, tmp_path: Path) -> None:
    """La conversion produit un fichier WAV valide (signature RIFF/WAVE)."""
    sortie = tmp_path / "resultat.wav"

    Mp3ToWavConverter().convert(fichier_mp3, sortie, OPTIONS)

    assert sortie.is_file()
    entete = sortie.read_bytes()
    assert entete[:4] == b"RIFF"
    assert entete[8:12] == b"WAVE"


@ffmpeg_requis
def test_progression_emise_sur_le_bus(fichier_mp3: Path, tmp_path: Path) -> None:
    """La progression FFmpeg est relayée sur le bus d'événements."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        Mp3ToWavConverter().convert(fichier_mp3, tmp_path / "resultat.wav", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions, "aucune progression émise"
    assert all(0.0 <= f <= 1.0 for f in fractions)


@ffmpeg_requis
def test_dossier_de_sortie_inexistant_leve_conversion_error(
    fichier_mp3: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, pas un bug."""
    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        Mp3ToWavConverter().convert(
            fichier_mp3, tmp_path / "inexistant" / "resultat.wav", OPTIONS
        )
