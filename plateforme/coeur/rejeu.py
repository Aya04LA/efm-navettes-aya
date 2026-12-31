"""Prepare une journee reelle d'avril pour la carte animee : un depart et une arrivee mesures par trajet.

Le fichier du projet donne l'heure reelle au premier et au dernier arret. Entre les deux, la carte place le bus
sur le trace officiel a vitesse constante : cette position est estimee, et la page le dit.
"""
import numpy as np
import pandas as pd
import streamlit as st

from coeur import donnees as d

PREMIERE_HEURE = 4  # avant 4 h, le fichier ne dit pas si le trajet finit la veille ou commence le jour
VITESSE_MAX = 70  # km/h de moyenne : au-dela, le trajet mesure ne couvre pas tout le trace
SENS = ["Outbound", "Inbound"]


def longueur(trace):
    """Longueur d'un trace en kilometres, a la latitude de Boston."""
    p = np.diff(np.asarray(trace, float), axis=0) * [111.2, 82.2]
    return float(np.hypot(p[:, 0], p[:, 1]).sum())


@st.cache_resource(show_spinner=False)
def _longueurs():
    return {(l, s): longueur(p) for l, x in d.reseau()["lignes"].items() for s, p in x["traces"].items()}


@st.cache_data(show_spinner="Préparation de la journée…", max_entries=12)
def journee(date, lignes=()):
    """Trajets d'une date, en colonnes compactes, avec les traces utiles et le nombre de trajets laisses de cote."""
    t = d.trajets(); t = t[t["date"] == pd.Timestamp(date)]
    if lignes: t = t[t["ligne_id"].isin(lignes)]
    total, km = len(t), _longueurs()
    l, s = t["ligne_id"].astype(str), t["direction"].astype(str)
    prevu = t["heure_depart"] * 60 + t["depart_prevu"].str[3:5].astype(int)
    depart, arrivee = prevu * 60 + t["retard_depart_s"].fillna(0), (prevu + t["duree_prevue_min"]) * 60 + t["retard_s"]
    k = pd.Series([km.get(x, np.nan) for x in zip(l, s)], index=t.index, dtype=float)
    ok = (t["heure_depart"] >= PREMIERE_HEURE) & k.notna() & (arrivee - depart > k / VITESSE_MAX * 3600)
    t, l, s, prevu = t[ok], l[ok], s[ok], prevu[ok]
    noms = sorted(l.unique(), key=d.cle_ligne); rang = {n: i for i, n in enumerate(noms)}; R = d.reseau()["lignes"]
    return {"lignes": [{"n": n, "nom": R[n]["nom"] or "", "traces": [R[n]["traces"].get(x) for x in SENS], "vers": [d.vers(n, x) for x in SENS]} for n in noms],
            "l": l.map(rang).astype(int).tolist(), "s": s.map(SENS.index).astype(int).tolist(), "p": prevu.astype(int).tolist(), "m": t["duree_prevue_min"].astype(int).tolist(),
            "d": [None if pd.isna(x) else int(x) for x in t["retard_depart_s"]], "a": t["retard_s"].astype(int).tolist(), "total": total, "ecartes": total - len(t)}
