"""Version en ligne du tableau de bord. Lancement, depuis la racine du depot : streamlit run 10_dashboard/en_ligne.py

MongoDB tourne dans la machine virtuelle : ici, ses documents exportes sont charges dans une base en memoire.
app.py, la page Decision et la regle de recommandation sont executes sans modification.
"""
import json
import os
import runpy
import sys
from pathlib import Path

import mongomock
import streamlit as st

ICI = Path(__file__).resolve().parent
if str(ICI.parent) not in sys.path: sys.path.insert(0, str(ICI.parent))
os.environ.setdefault("EFM_DONNEES", str(ICI / "ressources"))

from commun import acces, config  # noqa: E402


@st.cache_resource(show_spinner="Chargement des créneaux…")
def base_exportee():
    base = mongomock.MongoClient()[config.MONGO_BASE]
    for nom in ("creneaux", "modeles"):
        lignes = (config.RESULTATS / f"{nom}.jsonl").read_text(encoding="utf-8").splitlines()
        base[nom].insert_many([json.loads(ligne) for ligne in lignes if ligne.strip()])
    return base


def commit():
    """Version deployee, lue dans le dossier .git sans lancer git."""
    try:
        git = ICI.parent / ".git"
        tete = (git / "HEAD").read_text(encoding="utf-8").strip()
        if not tete.startswith("ref: "): return tete[:7]
        ref = tete[5:]
        if (git / ref).is_file(): return (git / ref).read_text(encoding="utf-8").strip()[:7]
        for ligne in (git / "packed-refs").read_text(encoding="utf-8").splitlines():
            if ligne.endswith(f" {ref}"): return ligne[:7]
    except OSError: pass
    return "inconnue"


acces.base = base_exportee
if "recommander" in sys.modules: sys.modules["recommander"].base = base_exportee
runpy.run_path(str(ICI / "app.py"), run_name="__main__")
st.caption(f"Données : export de MongoDB, avril 2024. Version {commit()}")
