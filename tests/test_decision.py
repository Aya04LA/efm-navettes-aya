"""Etapes 9, 10 et 11 : cache, regle de decision, protocole d'evaluation."""
import json

import cache
import mongomock
import numpy as np
import pandas as pd
import pytest
import recommander
import redis
from coeur import donnees as d

from commun import acces, config, protocole


class FauxRedis:
    def __init__(self): self.d, self.durees = {}, {}
    def get(self, k): return self.d.get(k)
    def set(self, k, v, ex): self.d[k], self.durees[k] = v, ex


def test_cache_mongodb_puis_redis(monkeypatch):
    faux, appels = FauxRedis(), []
    monkeypatch.setattr(cache, "client", faux)
    source = lambda ligne: appels.append(ligne) or [{"_id": f"{ligne}_17", "heure": 17}]
    a, b = cache.lire_creneaux("28", source), cache.lire_creneaux("28", source)
    assert (a[1], b[1]) == ("MongoDB", "Redis") and a[0] == b[0] and appels == ["28"]
    assert faux.durees == {"navettes:cache:creneaux:28": 60}


def test_cache_sans_redis(monkeypatch):
    class Arrete:
        def get(self, k): raise redis.exceptions.ConnectionError
    monkeypatch.setattr(cache, "client", Arrete())
    assert cache.lire_creneaux("28", lambda ligne: [ligne]) == (["28"], "MongoDB (Redis indisponible)")


def test_la_plateforme_applique_la_meme_regle():
    """Sans MongoDB, l'application lit l'export et ne remplace pas la vraie base."""
    avant = acces.base, recommander.base
    d._decision_export.clear(); p = d.decision()[0][0]
    assert (p["ligne_id"], p["heure"], p["nb_retards"], p["nb_trajets"]) == ("28", 17, 175, 293)
    assert (acces.base, recommander.base) == avant


def installer(monkeypatch, creneaux, modeles):
    base = mongomock.MongoClient()["test"]
    base.creneaux.insert_many(creneaux); base.modeles.insert_many(modeles)
    monkeypatch.setattr(acces, "base", lambda: base); monkeypatch.setattr(recommander, "base", lambda: base)


def export(nom):
    return [json.loads(ligne) for ligne in (config.RESULTATS / f"{nom}.jsonl").read_text(encoding="utf-8").splitlines()]


def test_recommandation_du_projet(monkeypatch):
    installer(monkeypatch, export("creneaux"), export("modeles"))
    retenus, moyenne = recommander.candidats()
    p = retenus[0]
    assert (p["ligne_id"], p["heure"], p["nb_retards"], p["nb_trajets"]) == ("28", 17, 175, 293)
    assert moyenne == pytest.approx(40589 / 282301) and len(retenus) == 10
    assert [c["nb_retards"] for c in retenus] == sorted((c["nb_retards"] for c in retenus), reverse=True)


@pytest.mark.parametrize("changement, attendu", [({}, ["A_17"]), ({"nb_trajets": 29}, []), ({"heure": 4}, []), ({"taux_retard": .1}, []), ({"risque": .06}, [])],
                         ids=["retenu", "trop peu de trajets", "nuit", "taux trop faible", "un seul modele d'accord"])
def test_criteres(monkeypatch, changement, attendu):
    risque = changement.pop("risque", .5) if "risque" in changement else .5
    cible = {"_id": "A_17", "ligne_id": "A", "heure": 17, "nb_trajets": 100, "nb_retards": 60, "taux_retard": .6, "somme_retard_s": 0, **changement}
    autres = [{"_id": f"B_{h:02d}", "ligne_id": "B", "heure": h, "nb_trajets": 1000, "nb_retards": 50, "taux_retard": .05, "somme_retard_s": 0} for h in range(5, 23)]
    faible = {c["_id"]: .05 for c in autres}
    installer(monkeypatch, [cible, *autres], [{"_id": "foret_aleatoire", "risque_par_creneau": {**faible, "A_17": .5}}, {"_id": "gradient_boosting", "risque_par_creneau": {**faible, "A_17": risque}},
                                              {"_id": "reference", "risque_par_creneau": {}}])
    assert [c["_id"] for c in recommander.candidats()[0]] == attendu


def test_aucune_information_posterieure_au_depart():
    assert not {"retard_s", "retard_depart_s", "en_retard"} & set(protocole.VARIABLES)


def test_seuil_qui_maximise_f1():
    y, p = np.array([0, 0, 1, 1]), np.array([.1, .4, .6, .9])
    assert protocole.meilleur_seuil(y, p) == .6 and protocole.mesurer(y, p, .6)["f1"] == 1


def test_decoupage_dans_l_ordre_du_temps(tmp_path, monkeypatch):
    f = tmp_path / "features.csv"
    pd.DataFrame({"service_date": ["2024-04-16", "2024-04-17", "2024-04-22", "2024-04-23"], "ligne_id": ["01"] * 4, "direction": ["Inbound"] * 4, "en_retard": 0}).to_csv(f, index=False)
    monkeypatch.setattr(protocole, "FEATURES", f)
    assert [x["service_date"].tolist() for x in protocole.charger()] == [["2024-04-16"], ["2024-04-17", "2024-04-22"], ["2024-04-23"]]


def test_boosting_meilleur_que_la_reference():
    m = {x["_id"]: x["mesures"]["pr_auc"] for x in export("modeles")}
    assert m["gradient_boosting"] > m["reference"]
