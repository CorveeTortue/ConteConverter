"""Tests du converter FLAC → WAV (app/converters/flac_to_wav.py)."""

from pathlib import Path

import pytest

from app.converters.flac_to_wav import FlacToWavConverter
from app.converters.wav_to_flac import WavToFlacConverter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry
from app.utils.ffmpeg import get_ffmpeg_path

ffmpeg_requis = pytest.mark.skipif(
    not get_ffmpeg_path().is_file(),
    reason="ffmpeg.exe absent de assets/ffmpeg/ (voir README)",
)

#: Aucune option supportée par ce converter.
OPTIONS: dict[str, object] = {}


@pytest.fixture
def fichier_flac(fichier_wav: Path, tmp_path: Path) -> Path:
    """Encode le WAV de test en FLAC, pour servir de source à FLAC → WAV."""
    sortie = tmp_path / "source.flac"
    WavToFlacConverter().convert(fichier_wav, sortie, OPTIONS)
    return sortie


@ffmpeg_requis
def test_produit_un_wav(fichier_flac: Path, tmp_path: Path) -> None:
    """La conversion produit un fichier WAV valide (signature RIFF/WAVE)."""
    sortie = tmp_path / "resultat.wav"

    FlacToWavConverter().convert(fichier_flac, sortie, OPTIONS)

    assert sortie.is_file()
    entete = sortie.read_bytes()
    assert entete[:4] == b"RIFF"
    assert entete[8:12] == b"WAVE"


def test_aucune_option_supportee() -> None:
    """Le WAV cible est un flux PCM : aucun bitrate ni option n'est pertinent."""
    assert FlacToWavConverter.supported_options == []


@ffmpeg_requis
def test_entree_corrompue_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .flac illisible (vide) est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.flac"
    fichier.write_bytes(b"")

    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        FlacToWavConverter().convert(fichier, tmp_path / "resultat.wav", OPTIONS)


@ffmpeg_requis
def test_dossier_de_sortie_inexistant_leve_conversion_error(
    fichier_flac: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, pas un bug."""
    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        FlacToWavConverter().convert(
            fichier_flac, tmp_path / "inexistant" / "resultat.wav", OPTIONS
        )


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("FLAC → WAV")

    assert converter.source_ext == "flac"
    assert converter.target_ext == "wav"


@ffmpeg_requis
def test_progression_atteint_un(fichier_flac: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        FlacToWavConverter().convert(fichier_flac, tmp_path / "resultat.wav", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
