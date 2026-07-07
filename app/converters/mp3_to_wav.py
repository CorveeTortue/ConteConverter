"""Converter MP3 → WAV via le FFmpeg embarqué."""

from pathlib import Path

from app.core.base import BaseConverter
from app.utils.ffmpeg import run_ffmpeg_with_progress


class Mp3ToWavConverter(BaseConverter):
    """Décode un fichier audio MP3 en WAV (PCM 16 bits).

    Aucune option n'est proposée : le WAV cible est un flux PCM non
    compressé, la notion de débit (bitrate) n'a donc pas de sens ici,
    contrairement à l'encodage MP3 de ``wav_to_mp3.py``. La progression
    suit le temps décodé rapporté par FFmpeg. Les échecs (FFmpeg absent,
    fichier invalide, dossier de sortie manquant) remontent en
    ``ConversionError`` via ``run_ffmpeg_with_progress``.
    """

    label = "MP3 → WAV"
    description = "Convertit un fichier audio MP3 en WAV (PCM 16 bits)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("mp3", "wav")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Décode ``input_path`` en WAV PCM 16 bits."""
        run_ffmpeg_with_progress(
            [
                "-i", str(input_path),
                "-codec:a", "pcm_s16le",
                str(output_path),
            ],
            on_progress=self.report_progress,
        )
