"""Imports, demarrage reel de Streamlit et affichage de chaque page."""
import importlib
import json
import socket
import subprocess
import sys
import time
import urllib.request

import mongomock
import pytest
import streamlit as st
from coeur import version
from conftest import RACINE
from streamlit.testing.v1 import AppTest

APP = RACINE / "plateforme/app.py"
PAGES = ["apercu", "reseau", "creneaux", "ia", "decision", "systeme"]


@pytest.fixture
def ouvrir(monkeypatch):
    origine = st.Page

    def lancer(page, theme="sombre"):
        monkeypatch.setattr(st, "Page", lambda f, **k: origine(f, **{**k, "default": str(f).endswith(f"{page}.py")}))
        a = AppTest.from_file(str(APP), default_timeout=90)
        a.session_state["theme"] = theme
        return sans_erreur(a.run())
    return lancer


def sans_erreur(a):
    assert not a.exception, [e.message for e in a.exception]
    return a


def html(a):
    return " ".join(x.proto.body for x in a.get("html"))


def test_tous_les_fichiers_se_compilent():
    for f in RACINE.rglob("*.py"):
        if ".venv" not in f.parts: compile(f.read_text(encoding="utf-8"), str(f), "exec")


@pytest.mark.parametrize("module", ["commun.config", "commun.acces", "commun.protocole", "cache", "recommander", "coeur.donnees", "coeur.services", "coeur.version", "composants.theme", "composants.ui", "composants.carte", "composants.rejeu", "coeur.rejeu"])
def test_imports(module):
    importlib.import_module(module)


@pytest.mark.parametrize("theme", ["sombre", "clair"])
@pytest.mark.parametrize("page", PAGES)
def test_pages(ouvrir, page, theme):
    a = ouvrir(page, theme); h = html(a)
    assert "<h1>" in h and "Données non préparées" not in h and "MongoDB ne répond pas" not in h
    assert not [m.value for m in a.markdown if m.value.strip("`* ") == "None"]  # valeur affichee par erreur
    assert "Résultats enregistrés" in h  # aucun service : l'application le dit


def test_les_graphiques_suivent_le_theme_de_chaque_visiteur(ouvrir):
    """Un visiteur en sombre ne doit pas changer les couleurs d'un autre en clair."""
    import plotly.io as pio
    from composants.theme import JETONS
    avant = pio.templates.default
    for theme in ("clair", "sombre"):
        figures = [json.loads(x.proto.spec) for x in ouvrir("apercu", theme).get("plotly_chart")]
        assert figures and {f["layout"]["template"]["layout"]["yaxis"]["gridcolor"] for f in figures} == {JETONS[theme]["grille"]}
    assert pio.templates.default == avant


def test_recommandation_affichee(ouvrir):
    h = html(ouvrir("decision"))
    assert "ligne 28, entre 17 h et 18 h" in h and "175 trajets sur 293" in h


def test_repartition_du_travail(ouvrir):
    h = html(ouvrir("systeme"))
    assert "Qui a fait quoi ?" in h and "Gradient boosting</td><td class=\"\">Aya" in h and "Forêt aléatoire et référence</td><td class=\"\">Kaoutar" in h


def retards_du_mois(a):
    return sans_erreur(a.segmented_control(key="f_ca_vue").set_value("Retards du mois").run())


def test_filtres_de_la_carte(ouvrir):
    a = retards_du_mois(ouvrir("reseau"))
    sans_erreur(a.multiselect(key="f_ca_lignes").set_value(["191"]).run())  # ligne sans trace officiel
    a.multiselect(key="f_ca_lignes").set_value(["28", "01"]).run()
    sans_erreur(a.selectbox(key="f_ca_couleur").set_value("Ligne").run())


def test_aucun_trajet_donne_un_message(ouvrir):
    a = retards_du_mois(ouvrir("reseau")); a.multiselect(key="f_ca_lignes").set_value(["191"]).run()
    assert "Aucun trajet" in html(sans_erreur(a.slider(key="f_ca_heures").set_value((13, 13)).run()))


def test_bus_en_mouvement(ouvrir):
    a = ouvrir("reseau")
    assert "D'où viennent ces positions ?" in [e.label for e in a.expander]
    a = sans_erreur(a.multiselect(key="f_ca_lignes").set_value(["191"]).run())  # sans trace officiel : un message, pas une carte vide
    assert "Aucun bus à montrer" in html(a)


def test_de_la_decision_a_la_carte(ouvrir):
    a = ouvrir("decision"); b = next(x for x in a.button if "en mouvement" in x.label)
    assert "17 h" in b.label
    sans_erreur(b.click().run())
    assert a.session_state["f_ca_lignes"] == ["28"] and a.session_state["heure_film"] == 17 * 60


def test_tableau_de_bord_de_l_etape_10(monkeypatch):
    """La page Decision d'origine fonctionne toujours."""
    import recommander

    from commun import acces, config
    base = mongomock.MongoClient()["test"]
    for nom in ("creneaux", "modeles"):
        base[nom].insert_many([json.loads(ligne) for ligne in (config.RESULTATS / f"{nom}.jsonl").read_text(encoding="utf-8").splitlines()])
    monkeypatch.setattr(acces, "base", lambda: base); monkeypatch.setattr(recommander, "base", lambda: base)
    a = sans_erreur(AppTest.from_file(str(RACINE / "10_dashboard/app.py"), default_timeout=60).run())
    assert "ligne 28, entre 17 h et 18 h" in a.success[0].value and a.metric[0].value == "175 sur 293"


def test_version_deployee():
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=RACINE, capture_output=True, text=True)
    if git.returncode: pytest.skip("hors d'un depot Git")
    assert version.commit() == git.stdout[:7]


def test_demarrage_du_serveur():
    """Meme commande que Streamlit Community Cloud : depuis la racine du depot."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    p = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "plateforme/app.py", "--server.port", str(port), "--server.address", "127.0.0.1", "--server.headless", "true"], cwd=RACINE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            assert p.poll() is None, p.stdout.read().decode(errors="replace")
            try:
                if urllib.request.urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2).read() == b"ok": break
            except OSError: time.sleep(.5)
        else: pytest.fail("Streamlit ne repond pas apres 30 secondes")
        assert urllib.request.urlopen(f"http://127.0.0.1:{port}/app/static/manrope.woff2", timeout=5).read(4) == b"wOF2"
    finally:
        p.terminate(); p.wait(15)
