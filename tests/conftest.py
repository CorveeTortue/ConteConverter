"""Fixtures partagées des tests."""

import math
import struct
import wave
from pathlib import Path

import pytest

#: Durée du WAV de test, en secondes.
DUREE_WAV_SECONDES = 2.0


@pytest.fixture
def fichier_wav(tmp_path: Path) -> Path:
    """Crée un WAV mono 16 bits de 2 secondes (sinusoïde 440 Hz)."""
    fichier = tmp_path / "source.wav"
    frequence = 8000
    echantillons = b"".join(
        struct.pack("<h", int(20000 * math.sin(2 * math.pi * 440 * i / frequence)))
        for i in range(int(DUREE_WAV_SECONDES * frequence))
    )
    with wave.open(str(fichier), "wb") as flux:
        flux.setnchannels(1)
        flux.setsampwidth(2)
        flux.setframerate(frequence)
        flux.writeframes(echantillons)
    return fichier


def est_un_mp3(fichier: Path) -> bool:
    """Vérifie la signature MP3 : en-tête ID3 ou synchro de trame MPEG."""
    entete = fichier.read_bytes()[:3]
    return entete.startswith(b"ID3") or (
        len(entete) >= 2 and entete[0] == 0xFF and entete[1] & 0xE0 == 0xE0
    )


#: Squelettes OOXML minimaux d'un .docx : content-types, relations racine et
#: relations du document (MuPDF exige word/_rels/document.xml.rels, même vide).
_DOCX_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    '</Types>'
)
_DOCX_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    '</Relationships>'
)
_DOCX_DOC_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'
)


def creer_docx(chemin: Path, paragraphes: list[str]) -> Path:
    """Fabrique un .docx OOXML minimal contenant les paragraphes donnés.

    Aucune dépendance d'écriture DOCX : le paquet est un simple ZIP OOXML
    assemblé à la main, suffisant pour que PyMuPDF l'ouvre nativement.
    """
    import zipfile

    corps = "".join(
        f'<w:p><w:r><w:t xml:space="preserve">{p}</w:t></w:r></w:p>' for p in paragraphes
    )
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:body>{corps}<w:sectPr/></w:body></w:document>'
    )
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", _DOCX_CONTENT_TYPES)
        archive.writestr("_rels/.rels", _DOCX_RELS)
        archive.writestr("word/_rels/document.xml.rels", _DOCX_DOC_RELS)
        archive.writestr("word/document.xml", document_xml)
    return chemin


@pytest.fixture
def docx_simple(tmp_path: Path) -> Path:
    """Un .docx d'une page avec deux paragraphes, dont des accents."""
    return creer_docx(
        tmp_path / "source.docx",
        ["Bonjour le monde", "Résumé accentué : éàçùî"],
    )


@pytest.fixture
def docx_multipage(tmp_path: Path) -> Path:
    """Un .docx qui déborde sur plusieurs pages (60 paragraphes ~ 3 pages)."""
    return creer_docx(
        tmp_path / "multi.docx",
        [f"Ligne {i} de remplissage du document." for i in range(60)],
    )


@pytest.fixture
def docx_vide(tmp_path: Path) -> Path:
    """Un .docx sans aucun texte (corps vide)."""
    return creer_docx(tmp_path / "vide.docx", [])
