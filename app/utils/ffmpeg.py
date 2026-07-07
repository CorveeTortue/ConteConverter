"""Exécution du FFmpeg embarqué avec suivi de progression via stderr."""

import re
import subprocess
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import IO

from app.core.exceptions import ConversionError
from app.utils.paths import get_asset_path

#: Motif « Duration: HH:MM:SS.cc » du préambule stderr de FFmpeg.
_MOTIF_DUREE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
#: Motif « time=HH:MM:SS.cc » des lignes de progression.
_MOTIF_TEMPS = re.compile(r"time=\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
#: Nombre de lignes stderr conservées pour le message d'erreur.
_LIGNES_ERREUR = 10
#: Délai d'INACTIVITÉ (sans AUCUNE ligne stderr) au bout duquel FFmpeg est
#: considéré comme suspendu et tué de force. Un FFmpeg sain émet des lignes
#: stderr en continu (progression) : cette garde ne borne donc PAS la durée
#: totale d'une conversion légitime, même très longue — seule une absence
#: totale d'activité pendant ce délai déclenche la garde, ce qui sinon
#: bloquerait le thread worker pour toujours et, avec lui, le verrou « une
#: conversion à la fois » du GUI.
INACTIVITE_FFMPEG_SECONDES = 600.0


def get_ffmpeg_path() -> Path:
    """Chemin du ``ffmpeg.exe`` embarqué dans ``assets/ffmpeg/``."""
    return get_asset_path("ffmpeg", "ffmpeg.exe")


def _en_secondes(correspondance: re.Match[str]) -> float:
    """Convertit un motif horaire capturé (H, M, S) en secondes."""
    heures, minutes, secondes = correspondance.groups()
    return int(heures) * 3600 + int(minutes) * 60 + float(secondes)


def _iter_lignes(flux: IO[bytes]) -> Iterator[str]:
    """Itère les lignes de ``flux`` terminées par ``\\n`` ou ``\\r``.

    FFmpeg termine ses lignes de progression par ``\\r`` (réécriture sur
    place) : une lecture ligne à ligne classique ne les verrait qu'à la fin.
    """
    tampon = bytearray()
    while True:
        octet = flux.read(1)
        if not octet:
            if tampon:
                yield tampon.decode("utf-8", errors="replace").strip()
            return
        if octet in (b"\r", b"\n"):
            if tampon:
                yield tampon.decode("utf-8", errors="replace").strip()
                tampon.clear()
        else:
            tampon.extend(octet)


def run_ffmpeg_with_progress(
    args: list[str],
    on_progress: Callable[[float], None] | None = None,
    timeout_secondes: float = INACTIVITE_FFMPEG_SECONDES,
) -> None:
    """Exécute FFmpeg et convertit ses lignes stderr en progression ``0.0..1.0``.

    ``args`` sont les arguments passés après l'exécutable (« ffmpeg » exclu) ;
    ``-hide_banner`` et ``-y`` (écrasement de la sortie) sont ajoutés d'office.
    La durée totale est lue dans le préambule (« Duration: … ») puis chaque
    ligne « time=… » produit un appel ``on_progress(fraction)``.

    Un ``threading.Timer`` réarmé à chaque ligne stderr fait office de garde
    anti-blocage PAR INACTIVITÉ : si aucune ligne n'est reçue pendant
    ``timeout_secondes``, le processus est considéré comme suspendu et tué de
    force (``kill()``), ce qui ferme son stderr et débloque la lecture en
    cours. Une conversion légitime qui continue d'émettre des lignes n'est
    donc jamais interrompue, même si elle dure plus longtemps que
    ``timeout_secondes``. ``timeout_secondes`` est exposé surtout pour la
    testabilité (une vraie conversion utilise ``INACTIVITE_FFMPEG_SECONDES``).

    Lève ``ConversionError`` si l'exécutable est introuvable, si FFmpeg
    termine avec un code non nul, ou si la garde anti-blocage a dû tuer le
    processus par inactivité (dans les deux derniers cas, les dernières
    lignes stderr sont incluses).
    """
    executable = get_ffmpeg_path()
    if not executable.is_file():
        raise ConversionError(
            f"FFmpeg introuvable : {executable} — voir le README pour l'installer."
        )
    commande = [str(executable), "-hide_banner", "-y", *args]
    processus = subprocess.Popen(
        commande,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        # Évite l'apparition d'une console dans l'exécutable PyInstaller fenêtré.
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    #: Horodatage (liste à un élément, mutable depuis la boucle stderr) de la
    #: dernière ligne reçue ; ré-évalué par le watchdog à chaque réveil.
    derniere_activite = [time.monotonic()]
    termine = threading.Event()
    minuterie_declenchee = threading.Event()
    verrou_minuterie = threading.Lock()
    minuterie_courante: threading.Timer

    def _surveiller() -> None:
        """Watchdog d'inactivité : réarme tant qu'il reste du temps, sinon tue."""
        nonlocal minuterie_courante
        if termine.is_set():
            return
        restant = derniere_activite[0] + timeout_secondes - time.monotonic()
        if restant > 0:
            with verrou_minuterie:
                if termine.is_set():
                    return
                minuterie_courante = threading.Timer(restant, _surveiller)
                minuterie_courante.daemon = True
                minuterie_courante.start()
        else:
            minuterie_declenchee.set()
            processus.kill()

    with verrou_minuterie:
        minuterie_courante = threading.Timer(timeout_secondes, _surveiller)
        minuterie_courante.daemon = True
        minuterie_courante.start()

    duree_totale: float | None = None
    dernieres_lignes: deque[str] = deque(maxlen=_LIGNES_ERREUR)
    try:
        assert processus.stderr is not None  # stderr=PIPE ci-dessus
        for ligne in _iter_lignes(processus.stderr):
            derniere_activite[0] = time.monotonic()
            dernieres_lignes.append(ligne)
            if duree_totale is None:
                correspondance = _MOTIF_DUREE.search(ligne)
                if correspondance:
                    duree_totale = _en_secondes(correspondance)
            if on_progress is not None and duree_totale is not None and duree_totale > 0:
                correspondance = _MOTIF_TEMPS.search(ligne)
                if correspondance:
                    on_progress(min(_en_secondes(correspondance) / duree_totale, 1.0))
        code = processus.wait()
    finally:
        # Ordre et verrou déterminants : poser `termine` AVANT d'annuler,
        # sous le même verrou que `_surveiller`, ferme la course avec un
        # réarmement concurrent (sinon un nouveau Timer pourrait être armé
        # juste après ce `cancel()` et ne plus jamais être annulé).
        termine.set()
        with verrou_minuterie:
            minuterie_courante.cancel()

    # Course bénigne : si la garde se déclenche au moment exact où FFmpeg
    # vient de terminer normalement, kill() est un no-op mais le drapeau reste
    # levé. Dans ce cas, le succès (code == 0) prime sur la garde anti-blocage.
    if minuterie_declenchee.is_set() and code != 0:
        raise ConversionError(
            f"FFmpeg interrompu après {timeout_secondes:.0f} s sans activité "
            "(garde anti-blocage) : " + " | ".join(dernieres_lignes)
        )
    if code != 0:
        raise ConversionError(
            f"FFmpeg a échoué (code {code}) : " + " | ".join(dernieres_lignes)
        )
