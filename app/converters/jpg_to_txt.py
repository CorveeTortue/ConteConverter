"""Converter JPG → TXT : reconnaît le texte d'une image par OCR (RapidOCR)."""

from pathlib import Path
from typing import Any

from app.converters._ocr_engine import ocr_image_vers_txt
from app.core.base import BaseConverter


class JpgToTxtConverter(BaseConverter):
    """Reconnaît le texte présent dans une image JPG et l'écrit dans un .txt.

    Utilise RapidOCR (moteur ONNX embarqué, aucun réseau requis). Le moteur
    est coûteux à charger (import lourd d'onnxruntime) : l'import est donc
    différé jusqu'au premier appel à ``convert()`` et le moteur est ensuite
    mis en cache sur l'instance (``self._engine``) pour être réutilisé sur
    les conversions suivantes. Le traitement est délégué au helper partagé
    ``ocr_image_vers_txt`` (mutualisé avec PNG → TXT) ; ``self._engine``
    reste néanmoins déclaré ici, car c'est aussi le point d'injection des
    tests.
    """

    label = "JPG → TXT"
    description = "Reconnaît le texte d'une image JPG par OCR (TXT)"
    supported_options: list[dict[str, object]] = []

    def __init__(self) -> None:
        super().__init__("jpg", "txt")
        self._engine: Any = None

    def convert(self, input_path: Path, output_path: Path, options: dict[str, object]) -> None:
        """Exécute l'OCR sur l'image et écrit le texte reconnu dans un fichier TXT."""
        ocr_image_vers_txt(self, input_path, output_path)
