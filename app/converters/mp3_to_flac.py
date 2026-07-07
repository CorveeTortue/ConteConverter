"""Converter MP3 → FLAC via le FFmpeg embarqué."""

from pathlib import Path

from app.core.base import BaseConverter
from app.utils.ffmpeg import run_ffmpeg_with_progress


class Mp3ToFlacConverter(BaseConverter):
    """Décode un fichier audio MP3 puis l'encode en FLAC (compression sans perte).

    Aucune option n'est proposée : FLAC est un codec sans perte, la notion
    de débit (bitrate) n'a donc pas de sens ici, à l'image du WAV en sortie
    de ``mp3_to_wav.py`` ou du FLAC en sortie de ``wav_to_flac.py``. Le
    décodage MP3 est géré automatiquement par FFmpeg. La progression suit le
    temps encodé rapporté par FFmpeg. Les échecs (FFmpeg absent, fichier
    invalide, dossier de sortie manquant) remontent en ``ConversionError``
    via ``run_ffmpeg_with_progress``.
    """

    label = "MP3 → FLAC"
    description = "Convertit un fichier audio MP3 en FLAC (sans perte)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("mp3", "flac")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Décode ``input_path`` (MP3) et l'encode en FLAC (encodeur natif FFmpeg)."""
        run_ffmpeg_with_progress(
            [
                "-i", str(input_path),
                "-codec:a", "flac",
                str(output_path),
            ],
            on_progress=self.report_progress,
        )
