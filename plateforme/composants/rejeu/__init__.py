"""Carte animee : les bus d'une journee reelle avancent sur leur trace. Tout le mouvement se fait dans le navigateur."""
from pathlib import Path

from streamlit.components.v1 import declare_component

_carte = declare_component("rejeu", path=str(Path(__file__).parent))


def afficher(journee, date, titre, debut, jetons, cle):
    """debut : minute de la journee ou commence le film. jetons : couleurs du theme."""
    couleurs = {k: jetons[k] for k in ("fond", "surface", "surface2", "bord", "bord2", "texte", "doux", "faible", "accent", "accent_fonce", "accent2", "neutre", "total", "Faible", "Modéré", "Critique", "carte", "schema")}
    return _carte(journee=journee, date=date, titre=titre, debut=debut, couleurs=couleurs, key=cle, default=None)
