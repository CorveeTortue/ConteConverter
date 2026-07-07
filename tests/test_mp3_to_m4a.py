"""Tests du converter MP3 → M4A (app/converters/mp3_to_m4a.py)."""

import subprocess
from pathlib import Path

import pytest

from app.converters.mp3_to_m4a import Mp3ToM4aConverter
from app.converters.wav_to_mp3 import WavToMp3Converter
from app.core.events import EventType, event_bus
from app.core.exceptions import ConversionError
from app.core.registry import ConverterRegistry
from app.utils.ffmpeg import get_ffmpeg_path

ffmpeg_requis = pytest.mark.skipif(
    not get_ffmpeg_path().is_file(),
    reason="ffmpeg.exe absent de assets/ffmpeg/ (voir README)",
)

#: Options explicites : convert() est testé directement, sans la fusion de run().
OPTIONS = {"bitrate_kbps": 192}


@pytest.fixture
def fichier_mp3(fichier_wav: Path, tmp_path: Path) -> Path:
    """Encode le WAV de test en MP3, pour servir de source à MP3 → M4A."""
    sortie = tmp_path / "source.mp3"
    WavToMp3Converter().convert(fichier_wav, sortie, {"bitrate_kbps": 192})
    return sortie


@pytest.fixture
def fichier_mp3_hifi(tmp_path: Path) -> Path:
    """Encode un MP3 échantillonné à 44100 Hz (sinusoïde 440 Hz, 2 s).

    Le WAV partagé du conftest (fixture ``fichier_wav``) est échantillonné à
    8000 Hz : le budget de bits par trame de l'encodeur AAC natif de FFmpeg
    dépend du taux d'échantillonnage, si bien qu'à 8000 Hz les débits
    64 kbps et 320 kbps sont tous les deux clippés au même débit réel
    (~48 kb/s), produisant des fichiers de taille identique. Cette source à
    44100 Hz laisse le débit demandé réellement s'exprimer.
    """
    sortie = tmp_path / "source_hifi.mp3"
    subprocess.run(
        [
            str(get_ffmpeg_path()),
            "-y",
            "-f", "lavfi",
            "-i", "sine=frequency=440:duration=2:sample_rate=44100",
            "-c:a", "libmp3lame",
            "-b:a", "192k",
            str(sortie),
        ],
        capture_output=True,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return sortie


def _est_lisible_par_ffmpeg(fichier: Path) -> bool:
    """Confirme que FFmpeg parvient à décoder entièrement le fichier (parsing réel)."""
    resultat = subprocess.run(
        [str(get_ffmpeg_path()), "-v", "error", "-i", str(fichier), "-f", "null", "-"],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return resultat.returncode == 0


@ffmpeg_requis
def test_produit_un_m4a_valide(fichier_mp3: Path, tmp_path: Path) -> None:
    """La conversion produit un fichier M4A valide (boîte MP4 « ftyp » + décodage réel)."""
    sortie = tmp_path / "resultat.m4a"

    Mp3ToM4aConverter().convert(fichier_mp3, sortie, OPTIONS)

    assert sortie.is_file()
    entete = sortie.read_bytes()[:8]
    assert entete[4:8] == b"ftyp"
    assert _est_lisible_par_ffmpeg(sortie)


@ffmpeg_requis
def test_progression_emise_sur_le_bus(fichier_mp3: Path, tmp_path: Path) -> None:
    """La progression FFmpeg est relayée sur le bus d'événements."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        Mp3ToM4aConverter().convert(fichier_mp3, tmp_path / "resultat.m4a", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions, "aucune progression émise"
    assert all(0.0 <= f <= 1.0 for f in fractions)


@ffmpeg_requis
def test_progression_atteint_un(fichier_mp3: Path, tmp_path: Path) -> None:
    """La dernière fraction de progression émise est 1.0."""
    fractions: list[float] = []
    callback = lambda **data: fractions.append(data["fraction"])  # noqa: E731
    event_bus.subscribe(EventType.CONVERSION_PROGRESS, callback)
    try:
        Mp3ToM4aConverter().convert(fichier_mp3, tmp_path / "resultat.m4a", OPTIONS)
    finally:
        event_bus.unsubscribe(EventType.CONVERSION_PROGRESS, callback)

    assert fractions[-1] == 1.0


@ffmpeg_requis
def test_le_bitrate_controle_la_taille(fichier_mp3_hifi: Path, tmp_path: Path) -> None:
    """Un débit plus élevé produit un fichier plus gros.

    Utilise ``fichier_mp3_hifi`` (44100 Hz) plutôt que ``fichier_mp3``
    (dérivée du WAV 8000 Hz du conftest) : à 8000 Hz, l'encodeur AAC clippe
    64 kbps et 320 kbps au même débit réel, rendant la taille insensible à
    l'option demandée.
    """
    Mp3ToM4aConverter().convert(fichier_mp3_hifi, tmp_path / "bas.m4a", {"bitrate_kbps": 64})
    Mp3ToM4aConverter().convert(fichier_mp3_hifi, tmp_path / "haut.m4a", {"bitrate_kbps": 320})

    assert (tmp_path / "haut.m4a").stat().st_size > (tmp_path / "bas.m4a").stat().st_size


@ffmpeg_requis
def test_entree_corrompue_leve_conversion_error(tmp_path: Path) -> None:
    """Un fichier .mp3 illisible (vide) est un échec attendu, pas un bug."""
    fichier = tmp_path / "corrompu.mp3"
    fichier.write_bytes(b"")

    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        Mp3ToM4aConverter().convert(fichier, tmp_path / "resultat.m4a", OPTIONS)


@ffmpeg_requis
def test_dossier_de_sortie_inexistant_leve_conversion_error(
    fichier_mp3: Path, tmp_path: Path
) -> None:
    """Un dossier de sortie manquant est un échec attendu, pas un bug."""
    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        Mp3ToM4aConverter().convert(
            fichier_mp3, tmp_path / "inexistant" / "resultat.m4a", OPTIONS
        )


def test_decouvert_par_le_registre() -> None:
    """Le converter est découvert par le registre avec les bonnes extensions."""
    registre = ConverterRegistry()
    registre.discover()

    converter = registre.get("MP3 → M4A")

    assert converter.source_ext == "mp3"
    assert converter.target_ext == "m4a"
