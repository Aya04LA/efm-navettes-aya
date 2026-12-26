"""Etape 11 (Aya) - Gradient boosting : effet du nombre d'arbres et du taux d'apprentissage."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import FIGURES
from commun.protocole import VARIABLES, charger, enregistrer, meilleur_seuil, mesurer

appr, valid, test = charger()
ARBRES, TAUX = 400, (0.02, 0.05, 0.1, 0.3)


def boosting(taux, arbres):
    return HistGradientBoostingClassifier(learning_rate=taux, max_iter=arbres, categorical_features="from_dtype",
                                          early_stopping=False, min_samples_leaf=50, l2_regularization=1.0, random_state=42)


essais, courbes = [], {}
for taux in TAUX:
    m = boosting(taux, ARBRES).fit(appr[VARIABLES], appr["en_retard"])
    etapes = [n for n in range(1, ARBRES + 1) if n % 10 == 0]
    scores = [average_precision_score(valid["en_retard"], p[:, 1])
              for n, p in enumerate(m.staged_predict_proba(valid[VARIABLES]), 1) if n % 10 == 0]
    courbes[taux] = (etapes, scores)
    i = max(range(len(scores)), key=scores.__getitem__)
    essais.append({"taux_apprentissage": taux, "arbres": etapes[i], "pr_auc_validation": round(scores[i], 4)})
    print(essais[-1])
choix = max(essais, key=lambda e: e["pr_auc_validation"])
taux, arbres = choix["taux_apprentissage"], choix["arbres"]

m = boosting(taux, arbres).fit(appr[VARIABLES], appr["en_retard"])
seuil = meilleur_seuil(valid["en_retard"], m.predict_proba(valid[VARIABLES])[:, 1])
passe = pd.concat([appr, valid])
p = boosting(taux, arbres).fit(passe[VARIABLES], passe["en_retard"]).predict_proba(test[VARIABLES])[:, 1]
enregistrer("gradient_boosting", mesurer(test["en_retard"], p, seuil), test, p, {"choix": choix, "essais": essais})

fig, a = plt.subplots(figsize=(8, 4.2))
for t, coul in zip(TAUX, ("#9cc3e6", "#4a90c8", "#1f4e79", "#d9822b")):
    a.plot(*courbes[t], label=f"taux {t}", color=coul)
a.scatter([arbres], [choix["pr_auc_validation"]], color="black", zorder=3, label="réglage retenu")
a.set_xlabel("Nombre d’arbres"); a.set_ylabel("PR-AUC (validation)"); a.spines[["top", "right"]].set_visible(False)
a.legend(frameon=False); a.set_title("Gradient boosting : nombre d’arbres et taux d’apprentissage")
fig.tight_layout(); fig.savefig(FIGURES / "11_boosting_reglage.png", dpi=150)
