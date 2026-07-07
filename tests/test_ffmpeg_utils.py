"""Tests de l'exécution FFmpeg (app/utils/ffmpeg.py)."""

import threading
from pathlib import Path

import pytest

from app.core.exceptions import ConversionError
from app.utils.ffmpeg import get_ffmpeg_path, run_ffmpeg_with_progress
from tests.conftest import est_un_mp3

ffmpeg_requis = pytest.mark.skipif(
    not get_ffmpeg_path().is_file(),
    reason="ffmpeg.exe absent de assets/ffmpeg/ (voir README)",
)


@ffmpeg_requis
def test_encode_et_signale_la_progression(fichier_wav: Path, tmp_path: Path) -> None:
    """L'encodage aboutit et la progression est signalée dans 0.0..1.0 croissant."""
    sortie = tmp_path / "resultat.mp3"
    fractions: list[float] = []

    run_ffmpeg_with_progress(
        ["-i", str(fichier_wav), "-codec:a", "libmp3lame", str(sortie)],
        on_progress=fractions.append,
    )

    assert sortie.is_file()
    assert est_un_mp3(sortie)
    assert fractions, "aucune progression signalée"
    assert all(0.0 <= f <= 1.0 for f in fractions)
    assert fractions == sorted(fractions)


@ffmpeg_requis
def test_sans_callback_reste_silencieux(fichier_wav: Path, tmp_path: Path) -> None:
    """on_progress est optionnel : l'encodage aboutit sans callback."""
    sortie = tmp_path / "resultat.mp3"
    run_ffmpeg_with_progress(["-i", str(fichier_wav), str(sortie)])
    assert sortie.is_file()


@ffmpeg_requis
def test_echec_ffmpeg_leve_conversion_error(tmp_path: Path) -> None:
    """Un code retour non nul lève ConversionError avec le stderr utile."""
    with pytest.raises(ConversionError, match="FFmpeg a échoué"):
        run_ffmpeg_with_progress(
            ["-i", str(tmp_path / "absent.wav"), str(tmp_path / "resultat.mp3")]
        )


def test_executable_introuvable_leve_conversion_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Sans ffmpeg.exe, l'échec est attendu et le message pointe le README."""
    monkeypatch.setattr(
        "app.utils.ffmpeg.get_ffmpeg_path", lambda: tmp_path / "ffmpeg.exe"
    )
    with pytest.raises(ConversionError, match="introuvable"):
        run_ffmpeg_with_progress(["-i", "x", "y"])


# --- Garde anti-blocage (watchdog) -------------------------------------------


class _FauxProcessusBloque:
    """Simule un ``Popen`` dont le stderr ne rend jamais la main tout seul.

    ``read(1)`` bloque sur un ``threading.Event`` interne, avec un garde-fou
    de quelques secondes pour ne jamais bloquer la suite en cas de régression
    du watchdog testé. ``kill()`` positionne cet événement (simule la
    fermeture du pipe stderr par un vrai ``kill()`` système) et mémorise
    qu'il a été appelé.
    """

    def __init__(self) -> None:
        self._debloque = threading.Event()
        self.tue = False
        self.stderr = self  # sert de flux : expose read() comme un vrai Popen.stderr

    def read(self, taille: int) -> bytes:
        """Bloque jusqu'au ``kill()`` (ou 5 s de garde-fou), puis rend EOF."""
        self._debloque.wait(timeout=5.0)
        return b""

    def kill(self) -> None:
        self.tue = True
        self._debloque.set()

    def wait(self) -> int:
        return -9  # code arbitraire non nul, comme un vrai processus tué


def test_timeout_tue_le_processus_bloque(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Un processus qui ne termine jamais est tué par la garde et lève une erreur explicite."""
    executable = tmp_path / "ffmpeg.exe"
    executable.write_bytes(b"")  # doit exister pour passer le contrôle is_file()
    monkeypatch.setattr("app.utils.ffmpeg.get_ffmpeg_path", lambda: executable)

    faux_processus = _FauxProcessusBloque()
    monkeypatch.setattr(
        "app.utils.ffmpeg.subprocess.Popen", lambda *args, **kwargs: faux_processus
    )

    with pytest.raises(ConversionError, match="interrompu"):
        run_ffmpeg_with_progress(["-i", "x", "y"], timeout_secondes=0.1)

    assert faux_processus.tue is True
