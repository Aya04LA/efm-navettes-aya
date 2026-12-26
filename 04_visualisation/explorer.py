"""Etape 4 - Etudier les retards par heure, par jour et par ligne."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import BLEU, FEATURES, FIGURES, GRIS, HEURES_CLASSEES, MIN_TRAJETS, ORANGE, PERIODE

t = pd.read_csv(FEATURES, dtype={"ligne_id": str})
moyenne = t["en_retard"].mean() * 100
jours = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]

fig, (g, d) = plt.subplots(1, 2, figsize=(13, 4.2))
h = t.groupby("heure_depart")["en_retard"].mean() * 100
g.bar(h.index, h, color=[GRIS if x < HEURES_CLASSEES[0] else BLEU for x in h.index]); g.set_xticks(range(24))
g.set_title("Par heure de départ (gris : heures non classées)"); g.set_xlabel("Heure")
j = t.groupby("jour")["en_retard"].mean() * 100
d.bar(jours, j, color=BLEU); d.set_title("Par jour de la semaine")
for a in (g, d):
    a.axhline(moyenne, color=ORANGE, ls="--", lw=1.2); a.set_ylabel("Trajets en retard (%)"); a.spines[["top", "right"]].set_visible(False)
d.set_xlabel(f"Tirets : moyenne du mois, {moyenne:.1f} %")
fig.suptitle(f"Taux de trajets arrivés avec au moins 10 min de retard - {PERIODE}"); fig.tight_layout()
fig.savefig(FIGURES / "04_heure_jour.png", dpi=150); plt.close(fig)

# Carte ligne x heure : les 20 lignes qui cumulent le plus de retards
u = t[t["heure_depart"].between(*HEURES_CLASSEES)]
top = u.groupby("ligne_id")["en_retard"].sum().nlargest(20).index
c = u[u["ligne_id"].isin(top)].groupby(["ligne_id", "heure_depart"])["en_retard"].agg(["mean", "size"])
carte = c["mean"].where(c["size"] >= MIN_TRAJETS).unstack().loc[top] * 100
fig, a = plt.subplots(figsize=(12, 6.5))
cmap = plt.get_cmap("Blues").copy(); cmap.set_bad("#eeeeee")
im = a.imshow(carte, aspect="auto", cmap=cmap)
a.set_xticks(range(carte.shape[1]), carte.columns); a.set_yticks(range(len(top)), top)
a.set_xlabel("Heure de départ"); a.set_ylabel("Ligne (de la plus à la moins touchée)")
fig.colorbar(im, label="Trajets en retard (%)")
a.set_title(f"Taux de retard par ligne et heure - {PERIODE} (gris clair : moins de {MIN_TRAJETS} trajets)")
fig.tight_layout(); fig.savefig(FIGURES / "04_carte.png", dpi=150); plt.close(fig)

# Sens et jours du creneau qui cumule le plus de retards
ligne, heure = u.groupby(["ligne_id", "heure_depart"])["en_retard"].sum().idxmax()
s = u[(u["ligne_id"] == ligne) & (u["heure_depart"] == heure)]
print(f"Creneau le plus charge en retards : ligne {ligne}, {heure} h")
print(s.groupby("direction")["en_retard"].agg(["size", "sum", "mean"]).round(3))
print(s.groupby("jour")["en_retard"].agg(["size", "sum", "mean"]).round(3))
