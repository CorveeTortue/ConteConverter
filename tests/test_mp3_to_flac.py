"""Tests du converter MP3 → FLAC (app/converters/mp3_to_flac.py)."""

import subprocess
from pathlib import Path

import pytest

from app.converters.mp3_to_flac import Mp3ToFlacConverter
from app.converters.wav_to_mp3 import WavToMp3Converter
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
def fichier_mp3(fichier_wav: Path, tmp_path: Path) -> Path:
    """Encode le WAV de test en MP3, pour servir de source à MP3 → FLAC."""
    sortie = tmp_path / "source.mp3"
    WavToMp3Converter().convert(fichier_wav, sortie, {"bitrate_kbps": 192})
    return sortie


def _est_un_flux_flac_lisible(fichier: Path) -> bool:
    """Re-décode ``fichier`` avec le FFmpeg embarqué pour confirmer un flux FLAC valide."""
    resultat = subprocess.run(
        [str(get_ffmpeg_path()), "-hide_banner", "-y", "-i", str(fichier), "-f", "null", "-"],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return resultat.returncode == 0


def test_instanciation_et_attributs() -> None:
    """Le converter expose les attributs attendus."""
    converter = Mp3ToFlacConverter()

    assert converter.label == "MP3 → FLAC"
    assert converter.description
    assert Mp3ToFlacConverter.supported_options == []


def test_extensions_source_et_cible() -> None:
    """Les extensions source et cible sont correctement déclarées."""
    converter = Mp3ToFlacConverter()

    assert converter.source_ext == "mp3"
    assert converter.target_ext == "flac"


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("MP3 → FLAC")

    assert converter.source_ext == "mp3"
    assert converter.target_ext == "flac"


@ffmpeg_requis
def test_produit_un_flac_valide(fichier_mp3: Path, tmp_path: Path) -> None:
    """La conversion produit un fichier FLAC valide (signature + flux décodable)."""
    sortie = tmp_path / "resultat.flac"

    Mp3ToFlacConverter().convert(fichier_mp3, sortie, OPTIONS)

    assert sortie.is_file()
    assert sortie.read_bytes()[:4] == b"fLaC"
    assert _est_un_flux_flac_lisible(sortie)


@ffmpeg_requis
def test_entree_corrompue_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .mp3 illisible (vide) est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.mp3"
    fichier.write_bytes(b"")

    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        Mp3ToFlacConverter().convert(fichier, tmp_path / "resultat.flac", OPTIONS)


@ffmpeg_requis
def test_dossier_de_sortie_inexistant_leve_conversion_error(
    fichier_mp3: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, pas un bug."""
    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        Mp3ToFlacConverter().convert(
            fichier_mp3, tmp_path / "inexistant" / "resultat.flac", OPTIONS
        )


@ffmpeg_requis
def test_progression_atteint_un(fichier_mp3: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        Mp3ToFlacConverter().convert(fichier_mp3, tmp_path / "resultat.flac", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
