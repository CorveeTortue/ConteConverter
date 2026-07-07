# Conteconverter

Application desktop Windows de conversion de fichiers (audio, image,
document) en Python / `customtkinter`.

## Télécharger (utilisateurs)

Aucun prérequis : télécharger `ConteConverter.exe` depuis la page
**[Releases](https://github.com/CorveeTortue/ConteConverter/releases)**
et le lancer — tout est embarqué (FFmpeg et modèles OCR compris).

Au premier lancement, Windows SmartScreen peut afficher « Windows a
protégé votre ordinateur » (exécutable non signé) : cliquer
« Informations complémentaires » puis « Exécuter quand même ».

## Installation (depuis les sources)

```bash
python -m venv .venv
source .venv/Scripts/activate   # Git Bash
pip install -r requirements.txt
```

### FFmpeg (requis pour les conversions audio)

`ffmpeg.exe` n'est pas versionné dans ce dépôt (binaire trop volumineux).
Le converter WAV → MP3 s'attend à le trouver dans `assets/ffmpeg/ffmpeg.exe`.

1. Télécharger le build « essentials » de gyan.dev, au choix :
   - miroir GitHub (rapide) : dernier `ffmpeg-*-essentials_build.zip` sur
     <https://github.com/GyanD/codexffmpeg/releases/latest>
   - site d'origine :
     <https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip>
2. Extraire `bin/ffmpeg.exe` de l'archive vers `assets/ffmpeg/ffmpeg.exe`.

Sans lui, l'application fonctionne mais les conversions audio échouent
avec un message explicite, et les tests correspondants sont sautés.

## Utilisation

```bash
python main.py        # lancer l'application
python -m pytest      # lancer les tests
```

## Packaging (exécutable Windows standalone)

```bash
pyinstaller --noconfirm ConteConverter.spec
```

Produit `dist/ConteConverter.exe` (onefile, sans console). Le spec embarque
le dossier `assets/` tel quel : installer `assets/ffmpeg/ffmpeg.exe`
**avant** le build (voir ci-dessus) pour que les conversions audio
fonctionnent dans l'exécutable.

Les exécutables de la page Releases sont compilés automatiquement par
GitHub Actions (`.github/workflows/release.yml`) à chaque tag `vX.Y.Z` :
mêmes étapes (dépendances, FFmpeg, tests, PyInstaller), aucun build manuel.

## Licence

ConteConverter est distribué sous licence **AGPL-3.0** (voir `LICENSE`).
Copyright (C) 2026 CorveeTortue.

Ce choix est contraint par PyMuPDF, publié en double licence AGPL-3.0 /
commerciale Artifex : toute distribution de l'application (code source ou
exécutable) doit rester compatible AGPL tant que PyMuPDF est utilisé.

### Licences tierces

| Bibliothèque | Licence |
|---|---|
| PyMuPDF | AGPL-3.0 (ou commerciale Artifex) |
| pdf2docx, python-docx, onnxruntime | MIT |
| customtkinter | CC0-1.0 |
| Pillow | MIT-CMU |
| numpy, markdown | BSD-3-Clause |
| rapidocr | Apache-2.0 |
| pillow-heif | BSD-3-Clause (codecs natifs embarqués LGPL/GPL : libheif, libde265, x265) |
| PyInstaller | GPL-2.0+ avec exception — n'impose rien à l'exécutable produit |

FFmpeg n'est **pas** inclus dans ce dépôt : chaque utilisateur télécharge
le build « essentials » de gyan.dev (licence GPL, sources sur
<https://ffmpeg.org>). Un exécutable standalone construit avec
`assets/ffmpeg/ffmpeg.exe` en place redistribue FFmpeg : conserver la
mention de sa licence et le lien vers ses sources dans toute distribution.
