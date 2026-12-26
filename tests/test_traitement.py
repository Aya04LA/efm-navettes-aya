"""Etapes 3, 4 et 6 : variables, figures et jobs Hadoop Streaming."""
import os
import shutil
import subprocess
import sys

import pandas as pd
import pytest
from conftest import charger_script

ajouter_variables = charger_script("03_features/features.py").ajouter_variables


def lancer(racine, script, entree=None, donnees=None):
    env = {**os.environ, **({"EFM_DONNEES": str(donnees)} if donnees else {})}
    r = subprocess.run([sys.executable, str(racine / script)], input=entree, capture_output=True, text=True, encoding="utf-8", env=env, timeout=120)
    assert r.returncode == 0, r.stderr
    return r.stdout


def job(racine, nom, entree):
    """Meme chaine que Hadoop : mapper, tri par cle, reducer."""
    paires = lancer(racine, f"06_streaming/mapper_{nom}.py", entree).splitlines(keepends=True)
    return lancer(racine, "06_streaming/reducer_somme.py", "".join(sorted(paires)))


def test_variables_de_calendrier():
    # 1er avril 2024 : lundi ; 6 avril : samedi
    t = ajouter_variables(pd.DataFrame({"service_date": ["2024-04-01", "2024-04-01", "2024-04-06"], "heure_depart": [8, 12, 8]}))
    assert t["jour"].tolist() == [1, 1, 6] and t["mois"].tolist() == [4, 4, 4]
    assert t["est_weekend"].tolist() == [0, 0, 1] and t["est_pointe"].tolist() == [1, 0, 0]


@pytest.mark.parametrize("nom", ["creneaux", "jours"])
def test_streaming_cas_calcule_a_la_main(racine, nom):
    entree = (racine / "06_streaming/cas_test.csv").read_text(encoding="utf-8")
    assert job(racine, nom, entree) == (racine / f"06_streaming/attendu_{nom}.tsv").read_text(encoding="utf-8")


def test_streaming_les_deux_jobs_ont_les_memes_totaux(racine):
    entree = (racine / "echantillon/trajets_clean.csv").read_text(encoding="utf-8")
    t = pd.read_csv(racine / "echantillon/trajets_clean.csv")
    for nom in ("creneaux", "jours"):
        sortie = [ligne.split("\t") for ligne in job(racine, nom, entree).splitlines()]
        assert (sum(int(x[1]) for x in sortie), sum(int(x[2]) for x in sortie)) == (len(t), int(t["en_retard"].sum()))


def test_chaine_locale_jusqu_au_modele(racine, tmp_path):
    """Echantillon reel : variables, figures, puis entrainement complet du gradient boosting."""
    (tmp_path / "nettoye").mkdir()
    shutil.copy(racine / "echantillon/trajets_clean.csv", tmp_path / "nettoye")
    lancer(racine, "03_features/features.py", donnees=tmp_path)
    f = pd.read_csv(tmp_path / "nettoye/trajets_features.csv")
    assert len(f) == 1000 and "retard_depart_s" not in f  # connu seulement apres le depart
    lancer(racine, "04_visualisation/explorer.py", donnees=tmp_path)
    lancer(racine, "11_modeles/boosting.py", donnees=tmp_path)
    assert {x.name for x in (tmp_path / "figures").iterdir()} == {"04_heure_jour.png", "04_carte.png", "11_boosting_reglage.png"}
    assert (tmp_path / "resultats/modele_gradient_boosting.json").stat().st_size > 500
