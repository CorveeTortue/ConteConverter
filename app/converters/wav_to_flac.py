"""Converter WAV → FLAC via le FFmpeg embarqué."""

from pathlib import Path

from app.core.base import BaseConverter
from app.utils.ffmpeg import run_ffmpeg_with_progress


class WavToFlacConverter(BaseConverter):
    """Encode un fichier audio WAV en FLAC (compression sans perte).

    Aucune option n'est proposée : FLAC est un codec sans perte, la notion
    de débit (bitrate) n'a donc pas de sens ici, à l'image du WAV en sortie
    de ``mp3_to_wav.py``. La progression suit le temps encodé rapporté par
    FFmpeg. Les échecs (FFmpeg absent, fichier invalide, dossier de sortie
    manquant) remontent en ``ConversionError`` via ``run_ffmpeg_with_progress``.
    """

    label = "WAV → FLAC"
    description = "Convertit un fichier audio WAV en FLAC (sans perte)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("wav", "flac")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Encode ``input_path`` en FLAC (encodeur natif FFmpeg)."""
        run_ffmpeg_with_progress(
            [
                "-i", str(input_path),
                "-codec:a", "flac",
                str(output_path),
            ],
            on_progress=self.report_progress,
        )
