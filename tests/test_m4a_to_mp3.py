"""Tests du converter M4A → MP3 (app/converters/m4a_to_mp3.py)."""

import subprocess
from pathlib import Path

import pytest

from app.converters.m4a_to_mp3 import M4aToMp3Converter
from app.converters.mp3_to_m4a import Mp3ToM4aConverter
from app.converters.wav_to_mp3 import WavToMp3Converter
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
def fichier_m4a(fichier_wav: Path, tmp_path: Path) -> Path:
    """Chaîne WAV → MP3 → M4A (via les converters existants) pour obtenir une source M4A."""
    mp3_intermediaire = tmp_path / "intermediaire.mp3"
    WavToMp3Converter().convert(fichier_wav, mp3_intermediaire, {"bitrate_kbps": 192})
    sortie = tmp_path / "source.m4a"
    Mp3ToM4aConverter().convert(mp3_intermediaire, sortie, {"bitrate_kbps": 192})
    return sortie


@pytest.fixture
def fichier_m4a_hifi(tmp_path: Path) -> Path:
    """Encode un M4A échantillonné à 44100 Hz (sinusoïde 440 Hz, 2 s).

    Le WAV partagé du conftest (fixture ``fichier_wav``) est échantillonné à
    8000 Hz : comme pour MP3→M4A, un taux d'échantillonnage trop faible peut
    fausser la divergence de taille attendue entre deux débits. Cette source
    à 44100 Hz laisse le débit demandé réellement s'exprimer côté MP3 (encodeur
    ``libmp3lame``).
    """
    sortie = tmp_path / "source_hifi.m4a"
    subprocess.run(
        [
            str(get_ffmpeg_path()),
            "-y",
            "-f", "lavfi",
            "-i", "sine=frequency=440:duration=2:sample_rate=44100",
            "-c:a", "aac",
            "-b:a", "192k",
            str(sortie),
        ],
        capture_output=True,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return sortie


@ffmpeg_requis
def test_produit_un_mp3_valide(fichier_m4a: Path, tmp_path: Path) -> None:
    """La conversion produit un fichier MP3 valide."""
    sortie = tmp_path / "resultat.mp3"

    M4aToMp3Converter().convert(fichier_m4a, sortie, OPTIONS)

    assert sortie.is_file()
    assert est_un_mp3(sortie)


@ffmpeg_requis
def test_le_bitrate_controle_la_taille(fichier_m4a_hifi: Path, tmp_path: Path) -> None:
    """Un débit plus élevé produit un fichier plus gros.

    Utilise ``fichier_m4a_hifi`` (44100 Hz) plutôt que ``fichier_m4a`` (dérivée
    du WAV 8000 Hz du conftest) pour laisser la divergence de débit s'exprimer.
    """
    M4aToMp3Converter().convert(fichier_m4a_hifi, tmp_path / "bas.mp3", {"bitrate_kbps": 64})
    M4aToMp3Converter().convert(fichier_m4a_hifi, tmp_path / "haut.mp3", {"bitrate_kbps": 320})

    assert (tmp_path / "haut.mp3").stat().st_size > (tmp_path / "bas.mp3").stat().st_size


@ffmpeg_requis
def test_entree_corrompue_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .m4a illisible (vide) est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.m4a"
    fichier.write_bytes(b"")

    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        M4aToMp3Converter().convert(fichier, tmp_path / "resultat.mp3", OPTIONS)


@ffmpeg_requis
def test_dossier_de_sortie_inexistant_leve_conversion_error(
    fichier_m4a: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, pas un bug."""
    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        M4aToMp3Converter().convert(
            fichier_m4a, tmp_path / "inexistant" / "resultat.mp3", OPTIONS
        )


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("M4A → MP3")

    assert converter.source_ext == "m4a"
    assert converter.target_ext == "mp3"


@ffmpeg_requis
def test_progression_atteint_un(fichier_m4a: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        M4aToMp3Converter().convert(fichier_m4a, tmp_path / "resultat.mp3", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0
