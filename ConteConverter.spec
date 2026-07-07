# -*- mode: python ; coding: utf-8 -*-
"""Spec PyInstaller de ConteConverter — exécutable standalone Windows.

Build : ``pyinstaller --noconfirm ConteConverter.spec`` (depuis la racine,
.venv activé). Produit ``dist/ConteConverter.exe`` (onefile, sans console).

Le dossier ``assets/`` est embarqué tel quel : si ``assets/ffmpeg/ffmpeg.exe``
est présent au moment du build (voir README), les conversions audio
fonctionneront dans l'exécutable ; sinon l'application démarre quand même
mais les signale comme indisponibles. Les modèles ONNX de RapidOCR
(~30 Mo) sont embarqués via ``collect_all("rapidocr")``, ce qui rend
l'OCR JPG → TXT fonctionnel hors ligne dans l'exécutable.
"""

from PyInstaller.utils.hooks import collect_all

# Les thèmes de customtkinter sont des fichiers JSON chargés à l'exécution :
# l'analyse d'imports ne les voit pas, il faut collecter le paquet entier.
ctk_datas, ctk_binaries, ctk_hiddenimports = collect_all("customtkinter")

# RapidOCR charge ses modèles ONNX et ses configs YAML comme données de
# paquet via Path(__file__) : invisibles à l'analyse d'imports, il faut
# collecter le paquet entier (même piège que customtkinter). Ses moteurs
# (onnxruntime, cv2, shapely) sont importés statiquement et couverts par
# les hooks contrib.
ocr_datas, ocr_binaries, ocr_hiddenimports = collect_all("rapidocr")

# pillow-heif embarque des binaires natifs (libheif/libde265) invisibles à
# l'analyse statique : même piège que customtkinter et rapidocr.
heif_datas, heif_binaries, heif_hiddenimports = collect_all("pillow_heif")

datas = [("assets", "assets")] + ctk_datas + ocr_datas + heif_datas
binaries = ctk_binaries + ocr_binaries + heif_binaries
# Le registre charge ``app.converters`` via ``importlib.import_module`` :
# invisible pour l'analyse statique, à déclarer ici. Son ``__init__.py``
# important explicitement chaque converter, le reste (dont PyMuPDF) suit.
hiddenimports = ["app.converters"] + ctk_hiddenimports + ocr_hiddenimports + heif_hiddenimports

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ConteConverter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
