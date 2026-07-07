"""Tests d'hygiène transverses sur app/converters/ (zéro dépendance externe).

Ces trois tests verrouillent, à l'écriture et à chaque passe qualité, trois
familles de problèmes qui se sont accumulées silencieusement entre deux
audits successifs (v0.2.1 puis suivant) et n'étaient jusque-là attrapées qu'a
posteriori : la duplication verbatim entre converters, un import lourd
remonté par erreur au niveau module (payé au démarrage par
``registry.discover()``), et un converter livré sans son test dédié. Décision
assumée : pas de vulture ni d'autre outil externe (cohérent avec « pas de
ruff/mypy » du projet) — uniquement ``ast``, ``subprocess`` et la stdlib.
"""

import ast
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

#: Dossier des converters et helpers, cible de l'anti-duplication et de la
#: couverture.
_DOSSIER_CONVERTERS = Path(__file__).resolve().parents[1] / "app" / "converters"
#: Dossier des tests, cible de la couverture.
_DOSSIER_TESTS = Path(__file__).resolve().parent

#: Nombre minimal d'instructions d'un corps de fonction/méthode à partir
#: duquel une duplication verbatim entre DEUX MODULES différents est un
#: signal fort de copie-collé à mutualiser dans un helper ``_*.py``. En
#: dessous de ce seuil, les petits corps délégants (ex. les ``convert()``
#: identiques de ``wav_to_mp3.py``/``flac_to_mp3.py``, 2 instructions ; ou de
#: ``docx_to_jpg.py``/``docx_to_jpeg.py``, 3 instructions) sont un DRY assumé
#: — factoriser 1 à 3 lignes coûterait plus cher (indirection) que le
#: bénéfice. Calibré sur l'état actuel du dépôt : la plus longue duplication
#: existante fait 3 instructions.
SEUIL_DUPLICATION = 4

#: Modules qu'``import app.converters`` ne doit JAMAIS tirer au chargement
#: (cf. docs/pieges.md, section « Imports & dépendances lourdes ») : ce sont
#: des dépendances lourdes destinées à rester paresseuses (importées en corps
#: de fonction), sous peine de ralentir `registry.discover()` donc le
#: démarrage de l'application.
LISTE_NOIRE_IMPORTS_LOURDS = [
    "numpy",
    "cv2",
    "onnxruntime",
    "rapidocr",
    "pdf2docx",
    "pillow_heif",
]


def _corps_sans_docstring(corps: list[ast.stmt]) -> list[ast.stmt]:
    """Retire la docstring (première instruction, si c'en est une) d'un corps."""
    premiere = corps[0] if corps else None
    if (
        isinstance(premiere, ast.Expr)
        and isinstance(premiere.value, ast.Constant)
        and isinstance(premiere.value.value, str)
    ):
        return corps[1:]
    return corps


def test_aucune_duplication_entre_modules_converters() -> None:
    """Aucun corps de fonction/méthode de ``SEUIL_DUPLICATION`` instructions ou plus n'est dupliqué mot pour mot entre deux modules différents.

    Parse chaque ``.py`` de ``app/converters/`` (converters ET helpers
    ``_*``), retire la docstring de chaque fonction/méthode puis normalise
    son corps via ``ast.dump(..., include_attributes=False)`` (ignore les
    positions de ligne/colonne, sensible au nom des variables — une copie
    verbatim, comme celles corrigées aux audits, garde les mêmes noms). Deux
    corps identiques dans le MÊME module (ex. ``convert`` qui délègue à
    ``convert_groupe``) ne sont pas un problème : seule une duplication
    inter-modules l'est.
    """
    corps_par_cle: dict[tuple[str, ...], list[tuple[str, str]]] = defaultdict(list)
    for chemin in sorted(_DOSSIER_CONVERTERS.glob("*.py")):
        if chemin.name == "__init__.py":
            continue
        arbre = ast.parse(chemin.read_text(encoding="utf-8"), filename=str(chemin))
        for noeud in ast.walk(arbre):
            if not isinstance(noeud, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            corps = _corps_sans_docstring(noeud.body)
            if len(corps) < SEUIL_DUPLICATION:
                continue
            cle = tuple(ast.dump(instruction, include_attributes=False) for instruction in corps)
            corps_par_cle[cle].append((chemin.name, noeud.name))

    paires_fautives = [
        occurrences
        for occurrences in corps_par_cle.values()
        if len({module for module, _ in occurrences}) > 1
    ]
    assert not paires_fautives, (
        f"Corps de fonction identique (>= {SEUIL_DUPLICATION} instructions) entre modules "
        f"différents : {paires_fautives} — mutualiser dans un helper _*.py "
        "(cf. docs/pieges.md, Registre & converters jumeaux)."
    )


def test_import_converters_sans_dependances_lourdes() -> None:
    """``import app.converters`` ne tire aucun module de ``LISTE_NOIRE_IMPORTS_LOURDS`` au chargement.

    Lancé dans un SOUS-PROCESSUS : le process pytest a déjà chargé numpy (et
    potentiellement d'autres membres de la liste noire) via d'autres tests,
    donc inspecter ``sys.modules`` du process courant donnerait un faux
    positif systématique.
    """
    racine_projet = Path(__file__).resolve().parents[1]
    code = (
        "import sys\n"
        "import app.converters\n"
        f"charges = sorted(set(sys.modules) & set({LISTE_NOIRE_IMPORTS_LOURDS!r}))\n"
        "print(','.join(charges))\n"
    )
    resultat = subprocess.run(
        [sys.executable, "-c", code],
        cwd=racine_projet,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert resultat.returncode == 0, f"Sous-processus en échec : {resultat.stderr}"
    modules_charges = [m for m in resultat.stdout.strip().split(",") if m]
    assert not modules_charges, (
        f"Import lourd chargé par app.converters : {modules_charges} — import paresseux "
        "requis (cf. docs/pieges.md, Imports & dépendances lourdes)."
    )


def test_chaque_converter_a_son_module_de_test() -> None:
    """Chaque ``app/converters/<nom>.py`` (hors ``__init__`` et helpers ``_*``) a son ``tests/test_<nom>.py``.

    Un converter livré sans son test dédié échapperait à la grille des 6
    tests (cf. ``.claude/skills/qualite/SKILL.md``) sans qu'aucun signal
    n'apparaisse ailleurs dans la suite.
    """
    manquants = [
        chemin.stem
        for chemin in sorted(_DOSSIER_CONVERTERS.glob("*.py"))
        if chemin.stem != "__init__"
        and not chemin.stem.startswith("_")
        and not (_DOSSIER_TESTS / f"test_{chemin.stem}.py").is_file()
    ]
    assert not manquants, f"Converter(s) sans test dédié (tests/test_<nom>.py manquant) : {manquants}"
