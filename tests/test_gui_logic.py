"""Tests headless de la logique pure du GUI (app/gui/logic.py)."""

from pathlib import Path

import pytest

from app.core.registry import ConverterRegistry
from app.gui.logic import (
    EtatApplication,
    SpecSlider,
    SuiviLot,
    converter_inverse,
    converters_pour_source,
    correspond_au_converter,
    detecter_collisions_sorties,
    extensions_homogenes,
    filetypes_pour_converter,
    filetypes_pour_sources,
    formater_progression_batch,
    formater_progression_groupe,
    formater_recap_batch,
    normaliser_specs,
    resumer_selection,
    source_ext_depuis_fichiers,
    sources_disponibles,
    trier_naturel,
)


@pytest.fixture(scope="module")
def registre() -> ConverterRegistry:
    """Registre réel : les converters sont toujours obtenus via lui."""
    registre = ConverterRegistry()
    registre.discover()
    return registre


# --- filetypes_pour_converter ------------------------------------------------


def test_filetypes_pour_converter_pdf(registre: ConverterRegistry) -> None:
    """Filtre nommé d'après l'extension source, en majuscules, puis « Tous les fichiers »."""
    filtres = filetypes_pour_converter(registre.get("PDF → JPG"))
    assert filtres == [
        ("Fichiers PDF", "*.pdf"),
        ("Tous les fichiers", "*.*"),
    ]


def test_filetypes_pour_converter_wav(registre: ConverterRegistry) -> None:
    """Le filtre s'adapte au converter passé en argument."""
    filtres = filetypes_pour_converter(registre.get("WAV → MP3"))
    assert filtres == [
        ("Fichiers WAV", "*.wav"),
        ("Tous les fichiers", "*.*"),
    ]


# --- filetypes_pour_sources --------------------------------------------------


def test_filetypes_pour_sources_regroupe_et_trie(registre: ConverterRegistry) -> None:
    """Une entrée « Tous les formats », une par extension triée, puis « Tous les fichiers »."""
    filtres = filetypes_pour_sources(registre.all())
    sources = sources_disponibles(registre.all())

    assert filtres[0] == (
        "Tous les formats pris en charge",
        " ".join(f"*.{source}" for source in sources),
    )
    assert filtres[1:-1] == [
        (f"Fichiers {source.upper()}", f"*.{source}") for source in sources
    ]
    assert filtres[-1] == ("Tous les fichiers", "*.*")


# --- sources_disponibles / converters_pour_source -----------------------------


def test_sources_disponibles_distinctes_et_triees(registre: ConverterRegistry) -> None:
    """Les sources distinctes (PDF et DOCX partagés par plusieurs converters) sont triées alphabétiquement."""
    assert sources_disponibles(registre.all()) == [
        "bmp",
        "docx",
        "flac",
        "gif",
        "heic",
        "jpeg",
        "jpg",
        "m4a",
        "md",
        "mp3",
        "pdf",
        "png",
        "svg",
        "tif",
        "tiff",
        "txt",
        "wav",
        "webp",
    ]


def test_converters_pour_source_filtre_et_trie_par_cible(
    registre: ConverterRegistry,
) -> None:
    """Les converters PDF → * sont retournés triés par extension cible."""
    resultat = converters_pour_source(registre.all(), "pdf")
    assert [c.target_ext for c in resultat] == ["docx", "jpg", "png", "txt"]


def test_converters_pour_source_source_unique(registre: ConverterRegistry) -> None:
    """Une source n'ayant qu'un seul converter renvoie une liste à un élément."""
    resultat = converters_pour_source(registre.all(), "svg")
    assert [c.label for c in resultat] == ["SVG → PNG"]


def test_converters_pour_source_insensible_a_la_casse(registre: ConverterRegistry) -> None:
    """La comparaison ignore la casse, avec ou sans point."""
    resultat = converters_pour_source(registre.all(), "PDF")
    assert [c.target_ext for c in resultat] == ["docx", "jpg", "png", "txt"]
    resultat_point = converters_pour_source(registre.all(), ".Pdf")
    assert resultat_point == resultat


def test_converters_pour_source_inconnue_liste_vide(registre: ConverterRegistry) -> None:
    """Une source qu'aucun converter ne propose renvoie une liste vide."""
    assert converters_pour_source(registre.all(), "avi") == []


# --- converter_inverse --------------------------------------------------------


def test_converter_inverse_couple_symetrique(registre: ConverterRegistry) -> None:
    """WAV → MP3 et MP3 → WAV sont bien l'inverse l'un de l'autre."""
    wav_vers_mp3 = registre.get("WAV → MP3")
    mp3_vers_wav = registre.get("MP3 → WAV")
    assert converter_inverse(registre.all(), wav_vers_mp3) is mp3_vers_wav
    assert converter_inverse(registre.all(), mp3_vers_wav) is wav_vers_mp3


def test_converter_inverse_sans_inverse(registre: ConverterRegistry) -> None:
    """DOCX → JPG n'a pas d'inverse (jpg → docx hors périmètre) : ``None``."""
    docx_vers_jpg = registre.get("DOCX → JPG")
    assert converter_inverse(registre.all(), docx_vers_jpg) is None


def test_converter_inverse_png_svg_symetrique(registre: ConverterRegistry) -> None:
    """PNG → SVG et SVG → PNG sont désormais l'inverse l'un de l'autre."""
    png_vers_svg = registre.get("PNG → SVG")
    svg_vers_png = registre.get("SVG → PNG")
    assert converter_inverse(registre.all(), png_vers_svg) is svg_vers_png
    assert converter_inverse(registre.all(), svg_vers_png) is png_vers_svg


# --- correspond_au_converter --------------------------------------------------


def test_correspond_au_converter_vraie() -> None:
    """Tous les chemins partagent l'extension du converter : correspondance."""
    chemins = [Path("a.pdf"), Path("b.pdf")]
    assert correspond_au_converter(chemins, "pdf") is True


def test_correspond_au_converter_insensible_a_la_casse() -> None:
    """La comparaison ignore la casse, côté extension comme côté fichiers."""
    chemins = [Path("a.PDF"), Path("b.Pdf")]
    assert correspond_au_converter(chemins, "PDF") is True


def test_correspond_au_converter_extension_differente() -> None:
    """Un fichier d'une autre extension : pas de correspondance."""
    chemins = [Path("a.pdf"), Path("b.wav")]
    assert correspond_au_converter(chemins, "pdf") is False


def test_correspond_au_converter_liste_vide() -> None:
    """Liste vide : jamais de correspondance."""
    assert correspond_au_converter([], "pdf") is False


# --- detecter_collisions_sorties ---------------------------------------------


def test_detecter_collisions_sorties_noms_distincts() -> None:
    """Des sorties toutes distinctes : aucune collision."""
    sorties = [Path("C:/out/a.jpg"), Path("C:/out/b.jpg"), Path("C:/out/c.jpg")]
    assert detecter_collisions_sorties(sorties) == []


def test_detecter_collisions_sorties_liste_vide() -> None:
    """Liste vide : liste vide."""
    assert detecter_collisions_sorties([]) == []


def test_detecter_collisions_sorties_meme_nom_dossiers_differents() -> None:
    """Deux sources de dossiers différents produisant la même sortie : signalées une seule fois."""
    sorties = [Path("C:/out/son.wav"), Path("C:/out/son.wav")]
    assert detecter_collisions_sorties(sorties) == [Path("C:/out/son.wav")]


def test_detecter_collisions_sorties_insensible_a_la_casse() -> None:
    """La comparaison ignore la casse (système de fichiers Windows)."""
    sorties = [Path("C:/out/Son.wav"), Path("C:/out/son.wav")]
    assert detecter_collisions_sorties(sorties) == [Path("C:/out/Son.wav")]


def test_detecter_collisions_sorties_ordre_de_premiere_apparition() -> None:
    """Plusieurs groupes en collision : ordre de première apparition préservé."""
    sorties = [
        Path("C:/out/a.jpg"),
        Path("C:/out/b.jpg"),
        Path("C:/out/a.jpg"),
        Path("C:/out/b.jpg"),
    ]
    assert detecter_collisions_sorties(sorties) == [Path("C:/out/a.jpg"), Path("C:/out/b.jpg")]


# --- normaliser_specs -------------------------------------------------------


def test_normaliser_specs_pdf(registre: ConverterRegistry) -> None:
    """Les specs de PDF → JPG sont converties en SpecSlider typées."""
    converter = registre.get("PDF → JPG")
    specs = normaliser_specs(converter.supported_options)
    assert specs == [
        SpecSlider(name="dpi", label="Résolution (DPI)", minimum=72, maximum=300, default=150),
        SpecSlider(name="qualite", label="Qualité JPEG", minimum=10, maximum=100, default=90),
    ]
    assert specs[0].nombre_de_pas == 228


def test_normaliser_specs_ignore_type_inconnu() -> None:
    """Une spec d'un type non géré est ignorée sans erreur."""
    specs = normaliser_specs(
        [
            {"name": "mystere", "type": "checkbox", "default": True},
            {"name": "dpi", "label": "DPI", "type": "slider", "min": 1, "max": 10, "default": 5},
        ]
    )
    assert [s.name for s in specs] == ["dpi"]


def test_normaliser_specs_label_par_defaut() -> None:
    """Sans libellé, le nom de l'option sert de libellé."""
    specs = normaliser_specs(
        [{"name": "dpi", "type": "slider", "min": 1, "max": 10, "default": 5}]
    )
    assert specs[0].label == "dpi"


# --- resumer_selection ------------------------------------------------------


def test_resumer_selection_vide() -> None:
    """Aucun fichier : chaîne vide."""
    assert resumer_selection([]) == ""


def test_resumer_selection_unique() -> None:
    """Un seul fichier : chemin complet affiché."""
    assert resumer_selection([Path(r"C:\docs\rapport.pdf")]) == r"C:\docs\rapport.pdf"


def test_resumer_selection_multiple() -> None:
    """Plusieurs fichiers : résumé compact du nombre."""
    chemins = [Path("a.pdf"), Path("b.pdf"), Path("c.pdf")]
    assert resumer_selection(chemins) == "3 fichiers sélectionnés"


# --- extensions_homogenes ---------------------------------------------------


def test_extensions_homogenes_vraie() -> None:
    """Même extension pour tous : homogène."""
    assert extensions_homogenes([Path("a.pdf"), Path("b.PDF")]) is True


def test_extensions_homogenes_mixte() -> None:
    """Extensions différentes : non homogène."""
    assert extensions_homogenes([Path("a.pdf"), Path("b.wav")]) is False


def test_extensions_homogenes_liste_vide() -> None:
    """Liste vide : non homogène."""
    assert extensions_homogenes([]) is False


def test_extensions_homogenes_sans_extension() -> None:
    """Un fichier sans extension n'est jamais homogène."""
    assert extensions_homogenes([Path("Makefile"), Path("README")]) is False


# --- source_ext_depuis_fichiers -----------------------------------------------


def test_source_ext_depuis_fichiers_selection_homogene() -> None:
    """Une sélection homogène déduit son extension, normalisée (sans point, minuscules)."""
    chemins = [Path("a.PDF"), Path("b.Pdf")]
    assert source_ext_depuis_fichiers(chemins) == "pdf"


def test_source_ext_depuis_fichiers_selection_heterogene() -> None:
    """Une sélection d'extensions différentes ne permet aucune déduction."""
    chemins = [Path("a.pdf"), Path("b.wav")]
    assert source_ext_depuis_fichiers(chemins) is None


def test_source_ext_depuis_fichiers_selection_vide() -> None:
    """Une sélection vide ne permet aucune déduction."""
    assert source_ext_depuis_fichiers([]) is None


# --- trier_naturel -----------------------------------------------------------


def test_trier_naturel_ordre_numerique() -> None:
    """Les suites de chiffres sont comparées numériquement, pas lexicalement."""
    chemins = [Path("page10.jpg"), Path("page2.jpg"), Path("Page1.jpg")]
    resultat = trier_naturel(chemins)
    assert [c.name for c in resultat] == ["Page1.jpg", "page2.jpg", "page10.jpg"]


def test_trier_naturel_insensible_a_la_casse() -> None:
    """La comparaison des morceaux textuels ignore la casse."""
    chemins = [Path("Banane.jpg"), Path("ananas.jpg"), Path("cerise.jpg")]
    resultat = trier_naturel(chemins)
    assert [c.name for c in resultat] == ["ananas.jpg", "Banane.jpg", "cerise.jpg"]


def test_trier_naturel_liste_vide() -> None:
    """Une liste vide reste vide."""
    assert trier_naturel([]) == []


def test_trier_naturel_ne_mute_pas_loriginal() -> None:
    """L'entrée n'est pas triée en place : une nouvelle liste est retournée."""
    chemins = [Path("b.jpg"), Path("a.jpg")]
    original = list(chemins)

    trier_naturel(chemins)

    assert chemins == original


# --- formater_progression_groupe ---------------------------------------------


def test_formater_progression_groupe_singulier() -> None:
    """Un seul fichier accorde le singulier."""
    assert formater_progression_groupe(1, 0.0) == "Regroupement de 1 fichier… 0 %"


def test_formater_progression_groupe_pluriel() -> None:
    """Plusieurs fichiers accordent le pluriel."""
    texte = formater_progression_groupe(5, 0.4)
    assert "5 fichiers" in texte
    assert "40 %" in texte


def test_formater_progression_groupe_arrondit_le_pourcentage() -> None:
    """Le pourcentage est arrondi à l'entier le plus proche."""
    assert "67 %" in formater_progression_groupe(3, 2 / 3)


# --- formater_progression_batch ---------------------------------------------


def test_formater_progression_batch_avec_nom() -> None:
    """Le statut de lot montre l'index, le total, le nom et le pourcentage."""
    texte = formater_progression_batch(2, 3, 0.42, "son.wav")
    assert "2/3" in texte
    assert "son.wav" in texte
    assert "42" in texte


def test_formater_progression_batch_sans_nom() -> None:
    """Sans nom, seul l'avancement est affiché."""
    texte = formater_progression_batch(1, 5, 0.0)
    assert "1/5" in texte
    assert "0 %" in texte


# --- formater_recap_batch ---------------------------------------------------


def test_formater_recap_batch_succes() -> None:
    """Tout réussi : nombre de fichiers convertis, sans mention d'échec."""
    texte = formater_recap_batch(3, 0)
    assert "3 fichiers convertis" in texte
    assert "échec" not in texte.lower()


def test_formater_recap_batch_singulier() -> None:
    """Un seul fichier réussi accorde le singulier."""
    assert formater_recap_batch(1, 0) == "1 fichier converti."


def test_formater_recap_batch_avec_echecs() -> None:
    """Des échecs sont comptés séparément dans le récapitulatif."""
    texte = formater_recap_batch(2, 1)
    assert "2 convertis sur 3" in texte
    assert "1 échec" in texte


# --- EtatApplication --------------------------------------------------------


def test_etat_initial_ne_peut_pas_convertir() -> None:
    """Sans fichier ni converter, la conversion est impossible."""
    assert EtatApplication().peut_convertir() is False


def test_etat_complet_peut_convertir() -> None:
    """Fichiers + converter choisis, rien en cours : conversion possible."""
    etat = EtatApplication()
    etat.choisir_fichiers([Path("a.pdf"), Path("b.pdf")])
    etat.label_converter = "PDF → JPG"
    assert etat.peut_convertir() is True


def test_etat_sans_fichier_ne_peut_pas_convertir() -> None:
    """Un converter choisi mais aucune sélection : conversion impossible."""
    etat = EtatApplication()
    etat.label_converter = "PDF → JPG"
    assert etat.peut_convertir() is False


def test_choisir_fichiers_preserve_le_converter() -> None:
    """Changer de sélection ne touche plus au converter déjà choisi."""
    etat = EtatApplication()
    etat.choisir_fichiers([Path("document.pdf")])
    etat.label_converter = "PDF → JPG"
    etat.choisir_fichiers([Path("autre.pdf")])
    assert etat.label_converter == "PDF → JPG"
    assert etat.peut_convertir() is True


def test_choisir_converter_enregistre_le_label_sans_toucher_aux_fichiers() -> None:
    """Choisir un converter n'affecte pas la sélection de fichiers en place."""
    etat = EtatApplication()
    etat.choisir_fichiers([Path("document.pdf")])

    etat.choisir_converter("PDF → JPG")

    assert etat.label_converter == "PDF → JPG"
    assert etat.fichiers_source == [Path("document.pdf")]


def test_vider_fichiers_vide_la_selection() -> None:
    """``vider_fichiers`` vide la liste sans toucher au converter choisi."""
    etat = EtatApplication()
    etat.choisir_fichiers([Path("document.pdf")])
    etat.choisir_converter("PDF → JPG")

    etat.vider_fichiers()

    assert etat.fichiers_source == []
    assert etat.label_converter == "PDF → JPG"


def test_choisir_fichiers_remplace_la_selection() -> None:
    """Une nouvelle sélection remplace l'ancienne (pas de cumul)."""
    etat = EtatApplication()
    etat.choisir_fichiers([Path("a.pdf"), Path("b.pdf")])
    etat.choisir_fichiers([Path("c.pdf")])
    assert etat.fichiers_source == [Path("c.pdf")]


def test_demarrer_refuse_si_deja_en_cours() -> None:
    """Le verrou « une conversion à la fois » refuse un second démarrage."""
    etat = EtatApplication()
    assert etat.demarrer_conversion() is True
    assert etat.demarrer_conversion() is False


def test_terminer_reactive() -> None:
    """Terminer une conversion libère le verrou."""
    etat = EtatApplication()
    etat.choisir_fichiers([Path("document.pdf")])
    etat.label_converter = "PDF → JPG"
    etat.demarrer_conversion()
    assert etat.peut_convertir() is False
    etat.terminer_conversion()
    assert etat.peut_convertir() is True


def test_chemins_sortie_sans_dossier(registre: ConverterRegistry, tmp_path: Path) -> None:
    """Sans dossier choisi, chaque sortie est à côté de sa source."""
    etat = EtatApplication()
    etat.choisir_fichiers([tmp_path / "a.pdf", tmp_path / "b.pdf"])
    sorties = etat.chemins_sortie(registre.get("PDF → JPG"))
    assert sorties == [tmp_path / "a.jpg", tmp_path / "b.jpg"]


def test_chemins_sortie_avec_dossier(registre: ConverterRegistry, tmp_path: Path) -> None:
    """Avec un dossier choisi, toutes les sorties y sont placées."""
    etat = EtatApplication()
    etat.choisir_fichiers([tmp_path / "son.wav"])
    etat.dossier_sortie = tmp_path / "exports"
    sorties = etat.chemins_sortie(registre.get("WAV → MP3"))
    assert sorties == [tmp_path / "exports" / "son.mp3"]


def test_chemins_sortie_sans_fichier_leve(registre: ConverterRegistry) -> None:
    """Demander les sorties sans fichier source est une erreur de programmation."""
    with pytest.raises(ValueError):
        EtatApplication().chemins_sortie(registre.get("PDF → JPG"))


# --- EtatApplication.chemin_sortie_groupe ------------------------------------


def test_chemin_sortie_groupe_nom_du_premier_apres_tri(
    registre: ConverterRegistry, tmp_path: Path
) -> None:
    """Le nom de sortie vient du premier fichier après tri naturel, pas la sélection."""
    etat = EtatApplication()
    # Sélectionnés dans le désordre : page10 avant page2.
    etat.choisir_fichiers([tmp_path / "page10.jpg", tmp_path / "page2.jpg"])
    sortie = etat.chemin_sortie_groupe(registre.get("JPG → PDF"))
    assert sortie == tmp_path / "page2.pdf"


def test_chemin_sortie_groupe_avec_dossier(
    registre: ConverterRegistry, tmp_path: Path
) -> None:
    """Avec un dossier choisi, la sortie unique y est placée."""
    etat = EtatApplication()
    etat.choisir_fichiers([tmp_path / "b.jpg", tmp_path / "a.jpg"])
    etat.dossier_sortie = tmp_path / "exports"
    sortie = etat.chemin_sortie_groupe(registre.get("JPG → PDF"))
    assert sortie == tmp_path / "exports" / "a.pdf"


def test_chemin_sortie_groupe_sans_fichier_leve(registre: ConverterRegistry) -> None:
    """Demander la sortie groupée sans fichier source est une erreur de programmation."""
    with pytest.raises(ValueError):
        EtatApplication().chemin_sortie_groupe(registre.get("JPG → PDF"))


# --- SuiviLot -----------------------------------------------------------------


def test_suivi_lot_reinitialiser_remet_tout_a_zero() -> None:
    """``reinitialiser`` remet tous les compteurs à zéro et fixe le nouveau total."""
    suivi = SuiviLot()
    suivi.debuter_fichier("a.pdf")
    suivi.compter_succes()
    suivi.compter_echec("erreur")
    suivi.total_groupe = 3

    suivi.reinitialiser(5)

    assert suivi.total == 5
    assert suivi.index == 0
    assert suivi.succes == 0
    assert suivi.echecs == 0
    assert suivi.messages_echec == []
    assert suivi.nom_courant == ""
    assert suivi.total_groupe == 0


def test_suivi_lot_debuter_fichier_incremente_et_memorise_le_nom() -> None:
    """``debuter_fichier`` incrémente ``index`` et mémorise ``nom_courant``."""
    suivi = SuiviLot()
    suivi.debuter_fichier("a.pdf")
    assert suivi.index == 1
    assert suivi.nom_courant == "a.pdf"
    suivi.debuter_fichier("b.pdf")
    assert suivi.index == 2
    assert suivi.nom_courant == "b.pdf"


def test_suivi_lot_compter_succes() -> None:
    """``compter_succes`` incrémente le compteur de succès."""
    suivi = SuiviLot()
    suivi.compter_succes()
    suivi.compter_succes()
    assert suivi.succes == 2


def test_suivi_lot_compter_echec_accumule_les_messages() -> None:
    """``compter_echec`` incrémente le compteur et accumule les messages."""
    suivi = SuiviLot()
    suivi.compter_echec("premier échec")
    suivi.compter_echec("second échec")
    assert suivi.echecs == 2
    assert suivi.messages_echec == ["premier échec", "second échec"]


def test_suivi_lot_fraction_globale_cas_simple() -> None:
    """Progression globale : (index - 1 + fraction) / total."""
    suivi = SuiviLot()
    suivi.reinitialiser(4)
    suivi.debuter_fichier("b.pdf")
    suivi.debuter_fichier("c.pdf")  # index passe à 2
    assert suivi.fraction_globale(0.5) == pytest.approx(0.375)


def test_suivi_lot_fraction_globale_total_nul() -> None:
    """total = 0 ne divise pas par zéro (garde `total or 1`)."""
    suivi = SuiviLot()
    suivi.debuter_fichier("x")  # index -> 1, total reste 0
    assert suivi.fraction_globale(0.5) == pytest.approx(0.5)
