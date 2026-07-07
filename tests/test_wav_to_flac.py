"""Tests du converter WAV → FLAC (app/converters/wav_to_flac.py)."""

import subprocess
from pathlib import Path

import pytest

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


def _est_un_flux_flac_lisible(fichier: Path) -> bool:
    """Re-décode ``fichier`` avec le FFmpeg embarqué pour confirmer un flux FLAC valide."""
    resultat = subprocess.run(
        [str(get_ffmpeg_path()), "-hide_banner", "-y", "-i", str(fichier), "-f", "null", "-"],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return resultat.returncode == 0


@ffmpeg_requis
def test_produit_un_flac_valide(fichier_wav: Path, tmp_path: Path) -> None:
    """La conversion produit un fichier FLAC valide (signature + flux décodable)."""
    sortie = tmp_path / "resultat.flac"

    WavToFlacConverter().convert(fichier_wav, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:4] == b"fLaC"
    assert _est_un_flux_flac_lisible(sortie)


def test_aucune_option_supportee() -> None:
    """FLAC est sans perte : aucun bitrate ni option n'est pertinent."""
    assert WavToFlacConverter.supported_options == []


@ffmpeg_requis
def test_entree_corrompue_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .wav illisible (vide) est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.wav"
    fichier.write_bytes(b"")

    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        WavToFlacConverter().convert(fichier, tmp_path / "resultat.flac", OPTIONS)


@ffmpeg_requis
def test_dossier_de_sortie_inexistant_leve_conversion_error(
    fichier_wav: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, pas un bug."""
    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        WavToFlacConverter().convert(
            fichier_wav, tmp_path / "inexistant" / "resultat.flac", OPTIONS
        )


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("WAV → FLAC")

    assert converter.source_ext == "wav"
    assert converter.target_ext == "flac"


@ffmpeg_requis
def test_progression_atteint_un(fichier_wav: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        WavToFlacConverter().convert(fichier_wav, tmp_path / "resultat.flac", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
