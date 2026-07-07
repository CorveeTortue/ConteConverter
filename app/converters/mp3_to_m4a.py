"""Converter MP3 → M4A via le FFmpeg embarqué."""

from pathlib import Path

from app.converters._options import option_bitrate
from app.core.base import BaseConverter
from app.utils.ffmpeg import run_ffmpeg_with_progress


class Mp3ToM4aConverter(BaseConverter):
    """Ré-encode un fichier audio MP3 en M4A (encodeur AAC, conteneur MP4).

    La progression suit le temps encodé rapporté par FFmpeg. Les échecs
    (FFmpeg absent, fichier invalide, dossier de sortie manquant) remontent
    en ``ConversionError`` via ``run_ffmpeg_with_progress``.
    """

    label = "MP3 → M4A"
    description = "Convertit un fichier audio MP3 en M4A (AAC)"
    supported_options = [option_bitrate()]

    def __init__(self) -> None:
        super().__init__("mp3", "m4a")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Encode ``input_path`` en M4A (AAC) au débit ``bitrate_kbps``."""
        bitrate = self._option_int(options, "bitrate_kbps")
        run_ffmpeg_with_progress(
            [
                "-i", str(input_path),
                "-c:a", "aac",
                "-b:a", f"{bitrate}k",
                str(output_path),
            ],
            on_progress=self.report_progress,
        )
