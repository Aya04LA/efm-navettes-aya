"""Etape 6b - Visualiser les sorties des deux jobs Hadoop Streaming."""
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import BLEU, FIGURES, HEURES_CLASSEES, MIN_TRAJETS, ORANGE, PERIODE, RESULTATS

lire = lambda nom: [l.split("\t") for l in (RESULTATS / nom).read_text(encoding="utf-8").splitlines()]

# Job 1 : creneaux qui cumulent le plus de retards
c = [(cle.split("|"), int(n), int(r)) for cle, n, r in lire("resultat_retards.tsv")]
c = [x for x in c if x[1] >= MIN_TRAJETS and HEURES_CLASSEES[0] <= int(x[0][1]) <= HEURES_CLASSEES[1]]
top = sorted(c, key=lambda x: (-x[2], x[0]))[:12][::-1]

# Job 2 : semaine et week-end, part des retards par heure (toutes lignes)
total = defaultdict(lambda: [0, 0])
for cle, n, r, *_ in lire("resultat_jours.tsv"):
    _, heure, jour = cle.split("|")
    t = total[(int(jour) >= 6, int(heure))]
    t[0] += int(n); t[1] += int(r)

fig, (g, d) = plt.subplots(1, 2, figsize=(13, 5))
b = g.barh([f"{l} à {int(h)} h" for (l, h), _, _ in top], [r for _, _, r in top], color=BLEU)
g.bar_label(b, [f"{r} sur {n}" for _, n, r in top], padding=3, fontsize=8); g.margins(x=.16)
g.set_title("Job 1 : créneaux avec le plus de retards"); g.set_xlabel("Trajets en retard")
for we, nom, coul in ((False, "Lundi à vendredi", BLEU), (True, "Samedi et dimanche", ORANGE)):
    h = [x for x in range(HEURES_CLASSEES[0], HEURES_CLASSEES[1] + 1)]
    d.plot(h, [100 * total[(we, x)][1] / total[(we, x)][0] for x in h], color=coul, lw=2, label=nom)
d.set_title("Job 2 : taux de retard en semaine et le week-end"); d.set_xlabel("Heure de départ"); d.set_ylabel("Trajets en retard (%)")
d.set_xticks(range(5, 24, 2)); d.set_ylim(0); d.legend(frameon=False)
for a in (g, d): a.spines[["top", "right"]].set_visible(False)
fig.suptitle(f"Sorties Hadoop Streaming - {PERIODE}"); fig.tight_layout()
fig.savefig(FIGURES / "06_streaming.png", dpi=150)
