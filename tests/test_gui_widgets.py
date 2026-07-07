"""Smoke tests Tk des widgets du GUI (marker « gui » : affichage requis).

Une seule racine CTk cachée (``withdraw``) par module : multiplier les cycles
création/destruction de racines customtkinter dans un même process déclenche
des ``TclError`` intermittents (ses ``after`` internes — check_dpi_scaling,
_windows_set_titlebar_icon — survivent au ``destroy``). Aucun ``mainloop``
n'est lancé ; chaque test crée ses propres widgets dans la racine partagée.
"""

import tkinter as tk
from collections.abc import Callable, Iterator
from pathlib import Path

import customtkinter as ctk
import fitz  # PyMuPDF
import pytest

from app.core.registry import ConverterRegistry
from app.gui.logic import filetypes_pour_sources
from app.gui.main_window import MainWindow, PLACEHOLDER_CIBLE, PLACEHOLDER_SOURCE
from app.gui.widgets import FileSelector, OptionsPanel, ProgressBar

pytestmark = pytest.mark.gui


def _detruire_proprement(fenetre: ctk.CTk) -> None:
    """Annule les ``after`` internes de customtkinter puis détruit la racine.

    Une ``MainWindow`` est fermée par ``_sur_fermeture`` pour la désabonner
    de l'``event_bus`` global (les tests suivants émettent des événements).
    """
    for id_after in fenetre.tk.call("after", "info"):
        fenetre.after_cancel(id_after)
    if isinstance(fenetre, MainWindow):
        fenetre._sur_fermeture()
    else:
        fenetre.destroy()


def _creer_racine(fabrique: Callable[[], ctk.CTk]) -> ctk.CTk:
    """Crée une racine CTk en tolérant un ``TclError`` transitoire.

    Un ``after`` interne de customtkinter appartenant à une racine précédente
    peut se déclencher pendant l'``__init__`` d'une nouvelle racine et le
    faire échouer ; un second essai suffit alors. Skip si l'échec persiste
    (pas d'affichage disponible).
    """
    for _ in range(2):
        try:
            return fabrique()
        except tk.TclError:
            continue
    pytest.skip("Pas d'affichage Tk disponible")


@pytest.fixture(scope="module")
def racine() -> Iterator[ctk.CTk]:
    """Racine CTk cachée partagée par les tests de widgets du module."""
    fenetre = _creer_racine(ctk.CTk)
    fenetre.withdraw()
    yield fenetre
    _detruire_proprement(fenetre)


@pytest.fixture(scope="module")
def fenetre_principale() -> Iterator[MainWindow]:
    """MainWindow réelle (registre découvert), cachée, partagée par le module.

    Flux « format d'abord » : chaque test repart d'un ``_choisir_converter``
    (source puis cible) puis ``_sur_fichiers_choisis`` (fichiers ensuite), qui
    reconstruisent tout l'état affiché : le partage de la fenêtre est sans
    effet de bord. ``_sur_source_choisie`` remet toujours
    ``_source_figee_par_fichiers`` à ``False``, donc un test « format
    d'abord » qui suit un test « fichiers d'abord » (flux unifié) repart
    proprement. Un test qui a besoin d'un état vraiment vierge (aucune source
    déduite ni choisie) appelle explicitement ``_sur_clic_reinitialiser``
    avant de commencer.
    """
    registre = ConverterRegistry()
    registre.discover()
    fenetre = _creer_racine(lambda: MainWindow(registre))
    fenetre.withdraw()
    yield fenetre
    _detruire_proprement(fenetre)


def _choisir_converter(fenetre: MainWindow, label: str) -> None:
    """Reproduit le choix utilisateur d'un converter via les deux menus en cascade.

    ``label`` est au format ``"SRC → DST"`` (même format que ``BaseConverter.label``) ;
    déclenche successivement ``_sur_source_choisie`` et ``_sur_cible_choisie``,
    comme le ferait un utilisateur choisissant d'abord « Depuis » puis « Vers ».
    """
    source, cible = (partie.strip() for partie in label.split("→"))
    fenetre._sur_source_choisie(source)
    fenetre._sur_cible_choisie(cible)


def test_options_panel_valeurs_par_defaut(racine: ctk.CTk) -> None:
    """Les valeurs initiales sont les défauts des specs (slider.set est muet)."""
    registre = ConverterRegistry()
    registre.discover()
    panneau = OptionsPanel(racine)

    panneau.afficher_options(registre.get("PDF → JPG").supported_options)

    assert panneau.get_valeurs() == {"dpi": 150, "qualite": 90}


def test_options_panel_arrondit_en_entier(racine: ctk.CTk) -> None:
    """Une valeur flottante venue du slider est arrondie à l'entier."""
    panneau = OptionsPanel(racine)
    panneau.afficher_options(
        [{"name": "dpi", "label": "DPI", "type": "slider", "min": 72, "max": 300, "default": 150}]
    )

    panneau._enregistrer_valeur("dpi", 151.7)

    assert panneau.get_valeurs() == {"dpi": 152}


def test_options_panel_vider(racine: ctk.CTk) -> None:
    """Vider le panneau détruit les lignes et oublie les valeurs."""
    registre = ConverterRegistry()
    registre.discover()
    panneau = OptionsPanel(racine)
    panneau.afficher_options(registre.get("WAV → MP3").supported_options)

    panneau.vider()

    assert panneau.get_valeurs() == {}
    assert panneau.winfo_children() == []


def test_file_selector_set_get_paths(racine: ctk.CTk) -> None:
    """set_paths affiche le résumé et get_paths restitue la sélection."""
    selecteur = FileSelector(
        racine,
        filetypes=[("Tous les fichiers", "*.*")],
        on_fichiers_choisis=lambda p: None,
    )

    selecteur.set_paths([Path("C:/docs/a.pdf"), Path("C:/docs/b.pdf")])

    assert selecteur.get_paths() == [Path("C:/docs/a.pdf"), Path("C:/docs/b.pdf")]


def test_progress_bar_bouton_ouvrir_desactive_a_la_construction(racine: ctk.CTk) -> None:
    """Le bouton « Ouvrir le dossier » démarre désactivé."""
    progress = ProgressBar(racine, on_ouvrir_dossier=lambda: None)

    assert progress._bouton_ouvrir.cget("state") == "disabled"


def test_progress_bar_set_ouvrir_actif_active_et_desactive(racine: ctk.CTk) -> None:
    """set_ouvrir_actif bascule l'état du bouton dans les deux sens."""
    progress = ProgressBar(racine, on_ouvrir_dossier=lambda: None)

    progress.set_ouvrir_actif(True)
    assert progress._bouton_ouvrir.cget("state") == "normal"

    progress.set_ouvrir_actif(False)
    assert progress._bouton_ouvrir.cget("state") == "disabled"


def test_progress_bar_reinitialiser_ne_desactive_pas_le_bouton(racine: ctk.CTk) -> None:
    """reinitialiser() ne touche pas au bouton dossier : il reste actif d'un lot à l'autre."""
    progress = ProgressBar(racine, on_ouvrir_dossier=lambda: None)
    progress.set_ouvrir_actif(True)

    progress.reinitialiser()

    assert progress._bouton_ouvrir.cget("state") == "normal"


def test_progress_bar_clic_bouton_ouvrir_appelle_le_callback(racine: ctk.CTk) -> None:
    """Un clic sur le bouton actif invoque bien on_ouvrir_dossier."""
    appels: list[None] = []
    progress = ProgressBar(racine, on_ouvrir_dossier=lambda: appels.append(None))
    progress.set_ouvrir_actif(True)

    progress._bouton_ouvrir.invoke()

    assert len(appels) == 1


def test_main_window_choix_converter_puis_fichier_pdf(fenetre_principale: MainWindow) -> None:
    """Choisir PDF → JPG affiche ses options ; ajouter un fichier active le bouton."""
    _choisir_converter(fenetre_principale, "PDF → JPG")

    assert fenetre_principale._bouton_convertir.cget("state") == "disabled"
    assert fenetre_principale._options_panel.get_valeurs() == {"dpi": 150, "qualite": 90}

    fenetre_principale._sur_fichiers_choisis([Path("x.pdf")])

    assert fenetre_principale._bouton_convertir.cget("state") == "normal"


def test_main_window_choix_converter_puis_plusieurs_fichiers_pdf(
    fenetre_principale: MainWindow,
) -> None:
    """Choisir plusieurs .pdf homogènes pour PDF → JPG active le bouton."""
    # Repart d'une sélection vide, indépendamment de celle laissée par le test précédent.
    fenetre_principale._etat.vider_fichiers()
    fenetre_principale._file_selector.set_paths([])
    _choisir_converter(fenetre_principale, "PDF → JPG")

    assert fenetre_principale._bouton_convertir.cget("state") == "disabled"

    fenetre_principale._sur_fichiers_choisis([Path("a.pdf"), Path("b.pdf")])

    assert fenetre_principale._bouton_convertir.cget("state") == "normal"
    assert fenetre_principale._etat.fichiers_source == [Path("a.pdf"), Path("b.pdf")]


def test_main_window_selection_mixte_refusee(
    fenetre_principale: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Une sélection d'extensions mixtes est refusée sans changer l'état."""
    appels: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        "app.gui.main_window.messagebox.showerror",
        lambda *args, **kwargs: appels.append(args),
    )
    _choisir_converter(fenetre_principale, "PDF → JPG")
    fenetre_principale._sur_fichiers_choisis([Path("bon.pdf")])  # état valide d'abord

    fenetre_principale._sur_fichiers_choisis([Path("a.pdf"), Path("b.wav")])

    assert appels, "un message d'erreur doit être affiché"
    # L'état reste sur la sélection valide précédente.
    assert fenetre_principale._etat.fichiers_source == [Path("bon.pdf")]


def test_main_window_fichiers_incompatibles_refuses(
    fenetre_principale: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Un .txt refusé pour PDF → JPG : showerror appelé, état inchangé."""
    appels: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        "app.gui.main_window.messagebox.showerror",
        lambda *args, **kwargs: appels.append(args),
    )
    _choisir_converter(fenetre_principale, "PDF → JPG")
    fenetre_principale._sur_fichiers_choisis([Path("x.pdf")])  # état valide d'abord

    fenetre_principale._sur_fichiers_choisis([Path("x.txt")])

    assert appels, "un message d'erreur doit être affiché"
    assert fenetre_principale._etat.fichiers_source == [Path("x.pdf")]
    assert fenetre_principale._bouton_convertir.cget("state") == "normal"


def test_main_window_changement_de_converter_reconstruit_options_et_vide_selection_incompatible(
    fenetre_principale: MainWindow,
) -> None:
    """Passer de PDF → JPG à WAV → MP3 reconstruit les options et vide la sélection pdf incompatible."""
    _choisir_converter(fenetre_principale, "PDF → JPG")
    fenetre_principale._sur_fichiers_choisis([Path("x.pdf")])

    _choisir_converter(fenetre_principale, "WAV → MP3")

    assert fenetre_principale._options_panel.get_valeurs() == {"bitrate_kbps": 192}
    assert fenetre_principale._etat.fichiers_source == []
    assert fenetre_principale._file_selector.get_paths() == []
    assert fenetre_principale._bouton_convertir.cget("state") == "disabled"


# --- Flux unifié : fichiers d'abord, Réinitialiser ----------------------------


def test_main_window_etat_initial_selection_ouverte(
    fenetre_principale: MainWindow,
) -> None:
    """Flux unifié : le sélecteur de fichiers est actif d'emblée, filtré sur toutes les sources.

    ``_sur_clic_reinitialiser`` reproduit exactement l'état de construction
    (la fenêtre est partagée par le module et déjà mutée par les tests
    précédents ; c'est le point de vérité pour « repartir de zéro »).
    """
    fenetre_principale._sur_clic_reinitialiser()

    assert fenetre_principale._file_selector._bouton_parcourir.cget("state") == "normal"
    assert fenetre_principale._file_selector._filetypes == filetypes_pour_sources(
        fenetre_principale._registre.all()
    )
    assert fenetre_principale._bouton_inverser.cget("state") == "disabled"
    assert fenetre_principale._bouton_reinitialiser.cget("state") == "disabled"


def test_main_window_choix_source_resserre_le_filtre_sans_desactiver(
    fenetre_principale: MainWindow,
) -> None:
    """Choisir « Depuis » resserre le filtre du sélecteur sans jamais le désactiver."""
    fenetre_principale._sur_clic_reinitialiser()

    fenetre_principale._sur_source_choisie("PDF")

    assert fenetre_principale._file_selector._bouton_parcourir.cget("state") == "normal"
    motifs = [motif for _, motif in fenetre_principale._file_selector._filetypes]
    assert "*.pdf" in motifs
    assert ("Tous les fichiers", "*.*") in fenetre_principale._file_selector._filetypes


def test_main_window_fichiers_dabord_figent_la_source_et_filtrent_vers(
    fenetre_principale: MainWindow,
) -> None:
    """Choisir des .pdf sans passer par « Depuis » déduit et fige la source, filtre « Vers »."""
    fenetre_principale._sur_clic_reinitialiser()

    fenetre_principale._sur_fichiers_choisis([Path("a.pdf"), Path("b.pdf")])

    assert fenetre_principale._source_courante == "PDF"
    assert fenetre_principale._menu_sources.get() == "PDF"
    assert fenetre_principale._menu_sources.cget("state") == "disabled"
    assert fenetre_principale._menu_cibles.cget("values") == ["DOCX", "JPG", "PNG", "TXT"]
    assert fenetre_principale._menu_cibles.get() == PLACEHOLDER_CIBLE
    assert fenetre_principale._etat.fichiers_source == [Path("a.pdf"), Path("b.pdf")]
    assert fenetre_principale._etat.label_converter is None
    assert fenetre_principale._bouton_convertir.cget("state") == "disabled"


def test_main_window_fichiers_dabord_cible_unique_auto_selectionnee(
    fenetre_principale: MainWindow,
) -> None:
    """Une source à cible unique (svg → png) résout directement le converter."""
    fenetre_principale._sur_clic_reinitialiser()

    fenetre_principale._sur_fichiers_choisis([Path("x.svg")])

    assert fenetre_principale._etat.label_converter == "SVG → PNG"
    assert fenetre_principale._menu_cibles.get() == "PNG"
    assert fenetre_principale._bouton_convertir.cget("state") == "normal"


def test_main_window_fichiers_dabord_extension_inconnue_refusee(
    fenetre_principale: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Une extension qu'aucun converter ne prend en source est refusée, sélection inchangée."""
    fenetre_principale._sur_clic_reinitialiser()
    appels: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        "app.gui.main_window.messagebox.showerror",
        lambda *args, **kwargs: appels.append(args),
    )

    fenetre_principale._sur_fichiers_choisis([Path("f.xyz")])

    assert appels, "un message d'erreur doit être affiché"
    assert fenetre_principale._etat.fichiers_source == []
    assert fenetre_principale._source_courante is None


def test_main_window_rechoix_fichiers_destination_conservee_si_compatible(
    fenetre_principale: MainWindow,
) -> None:
    """Une destination déjà choisie est conservée si la nouvelle source la propose aussi."""
    fenetre_principale._sur_clic_reinitialiser()
    fenetre_principale._sur_fichiers_choisis([Path("a.pdf")])
    # Simule le choix manuel de « JPG » dans le menu « Vers » déjà peuplé.
    fenetre_principale._menu_cibles.set("JPG")
    fenetre_principale._sur_cible_choisie("JPG")

    fenetre_principale._sur_fichiers_choisis([Path("b.docx")])

    assert fenetre_principale._source_courante == "DOCX"
    assert fenetre_principale._menu_cibles.get() == "JPG"
    assert fenetre_principale._etat.label_converter == "DOCX → JPG"
    assert fenetre_principale._etat.fichiers_source == [Path("b.docx")]


def test_main_window_rechoix_fichiers_destination_remise_a_zero_si_incompatible(
    fenetre_principale: MainWindow,
) -> None:
    """Une destination devenue incompatible est remise à « choisir », options vidées."""
    fenetre_principale._sur_clic_reinitialiser()
    fenetre_principale._sur_fichiers_choisis([Path("a.pdf")])
    # Simule le choix manuel de « DOCX » dans le menu « Vers » déjà peuplé.
    fenetre_principale._menu_cibles.set("DOCX")
    fenetre_principale._sur_cible_choisie("DOCX")

    fenetre_principale._sur_fichiers_choisis([Path("b.docx")])

    assert fenetre_principale._source_courante == "DOCX"
    assert fenetre_principale._menu_cibles.get() == PLACEHOLDER_CIBLE
    assert fenetre_principale._etat.label_converter is None
    assert fenetre_principale._options_panel.get_valeurs() == {}
    assert fenetre_principale._bouton_convertir.cget("state") == "disabled"


def test_main_window_bouton_inverser_grise_des_qu_il_y_a_des_fichiers(
    fenetre_principale: MainWindow,
) -> None:
    """Le bouton ⇄ se grise dès qu'une sélection de fichiers existe."""
    fenetre_principale._sur_clic_reinitialiser()
    _choisir_converter(fenetre_principale, "WAV → MP3")
    assert fenetre_principale._bouton_inverser.cget("state") == "normal"

    fenetre_principale._sur_fichiers_choisis([Path("son.wav")])

    assert fenetre_principale._bouton_inverser.cget("state") == "disabled"


def test_main_window_reinitialiser_remet_tout_a_zero(
    fenetre_principale: MainWindow,
) -> None:
    """Réinitialiser vide fichiers, menus, options, description et redonne le flux complet."""
    fenetre_principale._sur_clic_reinitialiser()
    fenetre_principale._sur_fichiers_choisis([Path("c.pdf")])
    assert fenetre_principale._bouton_reinitialiser.cget("state") == "normal"

    fenetre_principale._sur_clic_reinitialiser()

    assert fenetre_principale._etat.fichiers_source == []
    assert fenetre_principale._etat.label_converter is None
    assert fenetre_principale._source_courante is None
    assert fenetre_principale._source_figee_par_fichiers is False
    assert fenetre_principale._file_selector.get_paths() == []
    assert fenetre_principale._menu_sources.get() == PLACEHOLDER_SOURCE
    assert fenetre_principale._menu_sources.cget("state") == "normal"
    assert fenetre_principale._menu_cibles.get() == PLACEHOLDER_CIBLE
    assert fenetre_principale._menu_cibles.cget("state") == "disabled"
    assert fenetre_principale._label_description.cget("text") == ""
    assert fenetre_principale._options_panel.get_valeurs() == {}
    assert fenetre_principale._bouton_convertir.cget("state") == "disabled"
    assert fenetre_principale._bouton_reinitialiser.cget("state") == "disabled"


def _convertir_via_mainloop(fenetre: MainWindow, delai_max_ms: int = 15000) -> None:
    """Clique Convertir puis fait tourner une vraie mainloop jusqu'à la fin.

    Indispensable : sans mainloop, un ``after()`` appelé depuis le thread
    worker lève ``RuntimeError: main thread is not in main loop`` (avalé par
    ``_planifier``) et la fin de conversion n'atteint jamais l'UI — pomper
    ``update()`` ne suffit pas. Le clic lui-même est planifié dans la
    mainloop pour que le worker ne démarre pas avant elle.
    """

    def surveiller() -> None:
        if fenetre._etat.en_cours:
            fenetre.after(50, surveiller)
        else:
            fenetre.quit()

    fenetre.after(0, fenetre._sur_clic_convertir)
    fenetre.after(100, surveiller)
    garde = fenetre.after(delai_max_ms, fenetre.quit)  # garde-fou anti-blocage
    fenetre.mainloop()
    fenetre.after_cancel(garde)
    fenetre.update()  # traite les éventuels derniers after planifiés


def _creer_pdf(chemin: Path) -> None:
    """Écrit un PDF minimal d'une page à ``chemin`` (pour les tests de bout en bout)."""
    with fitz.open() as document:
        document.new_page().insert_text((72, 72), "page de test")
        document.save(chemin)


def _creer_jpg(chemin: Path) -> None:
    """Écrit un JPG minimal uni à ``chemin`` (pour les tests de bout en bout)."""
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 20, 20))
    pixmap.set_rect(pixmap.irect, (120, 120, 120))
    pixmap.save(chemin)


def test_main_window_conversion_pdf_de_bout_en_bout(
    fenetre_principale: MainWindow, tmp_path: Path
) -> None:
    """Le clic Convertir mène du thread worker aux JPG écrits et vide la sélection."""
    source = tmp_path / "document.pdf"
    _creer_pdf(source)
    _choisir_converter(fenetre_principale, "PDF → JPG")
    fenetre_principale._sur_fichiers_choisis([source])

    _convertir_via_mainloop(fenetre_principale)

    assert fenetre_principale._etat.en_cours is False
    assert (tmp_path / "document_page1.jpg").exists()
    assert fenetre_principale._etat.fichiers_source == []
    assert fenetre_principale._file_selector.get_paths() == []
    assert fenetre_principale._bouton_convertir.cget("state") == "disabled"
    assert fenetre_principale._progress._barre.get() == 1.0


def test_main_window_conversion_lot_de_bout_en_bout(
    fenetre_principale: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Un lot de deux PDF produit les deux JPG, le récapitulatif, et vide la sélection."""
    # Le récap de lot ouvre un showinfo bloquant : on le neutralise.
    monkeypatch.setattr(
        "app.gui.main_window.messagebox.showinfo", lambda *args, **kwargs: None
    )
    sources = [tmp_path / "a.pdf", tmp_path / "b.pdf"]
    for source in sources:
        _creer_pdf(source)
    _choisir_converter(fenetre_principale, "PDF → JPG")
    fenetre_principale._sur_fichiers_choisis(sources)

    _convertir_via_mainloop(fenetre_principale)

    assert fenetre_principale._etat.en_cours is False
    assert (tmp_path / "a_page1.jpg").exists()
    assert (tmp_path / "b_page1.jpg").exists()
    assert fenetre_principale._suivi.succes == 2
    assert fenetre_principale._suivi.echecs == 0
    assert fenetre_principale._etat.fichiers_source == []
    assert fenetre_principale._file_selector.get_paths() == []
    assert fenetre_principale._bouton_convertir.cget("state") == "disabled"
    assert fenetre_principale._progress._barre.get() == 1.0


def test_main_window_conversion_groupee_de_bout_en_bout(
    fenetre_principale: MainWindow, tmp_path: Path
) -> None:
    """Un lot JPG → PDF produit UN seul PDF, nommé d'après le premier fichier trié, puis vide la sélection."""
    sources = [tmp_path / "page2.jpg", tmp_path / "page10.jpg", tmp_path / "page1.jpg"]
    for source in sources:
        _creer_jpg(source)
    _choisir_converter(fenetre_principale, "JPG → PDF")
    fenetre_principale._sur_fichiers_choisis(sources)

    _convertir_via_mainloop(fenetre_principale)

    assert fenetre_principale._etat.en_cours is False
    with fitz.open(tmp_path / "page1.pdf") as document:
        assert document.page_count == 3
    assert not (tmp_path / "page2.pdf").exists()
    assert fenetre_principale._etat.fichiers_source == []
    assert fenetre_principale._file_selector.get_paths() == []
    assert fenetre_principale._bouton_convertir.cget("state") == "disabled"
    assert fenetre_principale._progress._barre.get() == 1.0


def test_main_window_echec_vide_la_selection(
    fenetre_principale: MainWindow, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Un échec (fichier disparu) vide quand même la sélection et affiche l'erreur en statut."""
    # Neutralise la boîte d'avertissement de récap, bloquante sans utilisateur.
    monkeypatch.setattr(
        "app.gui.main_window.messagebox.showwarning", lambda *args, **kwargs: None
    )
    _choisir_converter(fenetre_principale, "PDF → JPG")
    fenetre_principale._sur_fichiers_choisis([tmp_path / "fantome.pdf"])

    _convertir_via_mainloop(fenetre_principale)

    assert fenetre_principale._etat.en_cours is False
    assert fenetre_principale._suivi.echecs == 1
    assert fenetre_principale._etat.fichiers_source == []
    assert fenetre_principale._file_selector.get_paths() == []
    assert fenetre_principale._bouton_convertir.cget("state") == "disabled"
    assert "échec" in fenetre_principale._progress._label.cget("text").lower()
