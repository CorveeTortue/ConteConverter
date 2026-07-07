"""Converter M4A → MP3 via le FFmpeg embarqué."""

from pathlib import Path

from app.converters._options import option_bitrate
from app.core.base import BaseConverter
from app.utils.ffmpeg import run_ffmpeg_with_progress


class M4aToMp3Converter(BaseConverter):
    """Ré-encode un fichier audio M4A (AAC) en MP3 (encodeur ``libmp3lame``).

    La progression suit le temps encodé rapporté par FFmpeg. Les échecs
    (FFmpeg absent, fichier invalide, dossier de sortie manquant) remontent
    en ``ConversionError`` via ``run_ffmpeg_with_progress``.
    """

    label = "M4A → MP3"
    description = "Convertit un fichier audio M4A en MP3"
    supported_options = [option_bitrate()]

    def __init__(self) -> None:
        super().__init__("m4a", "mp3")

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Encode ``input_path`` en MP3 au débit ``bitrate_kbps``."""
        bitrate = self._option_int(options, "bitrate_kbps")
        run_ffmpeg_with_progress(
            [
                "-i", str(input_path),
                "-codec:a", "libmp3lame",
                "-b:a", f"{bitrate}k",
                str(output_path),
            ],
            on_progress=self.report_progress,
        )
