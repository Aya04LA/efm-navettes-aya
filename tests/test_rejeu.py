"""La carte animee montre les departs et arrivees reels, sans rien inventer."""
import pandas as pd
import pytest
from coeur import donnees as d
from coeur import rejeu


@pytest.fixture(scope="module")
def jour():
    return rejeu.journee(pd.Timestamp("2024-04-17").date())


def test_chaque_trajet_est_montre_ou_compte(jour):
    n = int((d.trajets()["date"] == "2024-04-17").sum())
    assert jour["total"] == n and len(jour["l"]) + jour["ecartes"] == n
    assert jour["ecartes"] / n < .05
    assert {len(jour[k]) for k in "lspmda"} == {len(jour["l"])}


def test_les_heures_sont_celles_du_fichier(jour):
    """Un trajet pris au hasard dans le fichier se retrouve avec les memes heures et les memes retards."""
    t = d.trajets(); t = t[(t["date"] == "2024-04-17") & (t["ligne_id"] == "28") & (t["heure_depart"] == 17) & t["retard_depart_s"].notna()]
    vus = {(jour["lignes"][a]["n"], rejeu.SENS[s], p, m, r, x) for a, s, p, m, r, x in zip(*(jour[k] for k in "lspmda"))}
    assert len(t)
    for x in t.itertuples():
        h, m = map(int, x.depart_prevu.split(":"))
        assert ("28", x.direction, h * 60 + m, x.duree_prevue_min, int(x.retard_depart_s), x.retard_s) in vus


def test_un_depart_non_mesure_reste_signale(jour):
    t = d.trajets(); assert t.loc[t["date"] == "2024-04-17", "retard_depart_s"].isna().any()
    assert None in jour["d"]


def test_chaque_bus_a_un_trace_et_une_vitesse_possible(jour):
    for a, s, p, m, r, x in zip(*(jour[k] for k in "lspmda")):
        trace = jour["lignes"][a]["traces"][s]; duree = m * 60 + x - (r or 0)
        assert trace and duree > 0 and p >= rejeu.PREMIERE_HEURE * 60
        assert rejeu.longueur(trace) / (duree / 3600) <= rejeu.VITESSE_MAX


def test_filtre_par_ligne():
    x = rejeu.journee(pd.Timestamp("2024-04-17").date(), ("28",))
    assert [ligne["n"] for ligne in x["lignes"]] == ["28"] and x["lignes"][0]["vers"] == ["Mattapan", "Ruggles"]
