"""Etape 3 - Creer les variables connues avant le depart d'un trajet."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import FEATURES, TRAJETS


def ajouter_variables(t):
    date = pd.to_datetime(t["service_date"])
    t = t.assign(
        jour=date.dt.isocalendar().day.astype(int),            # 1 = lundi
        mois=date.dt.month,                                    # constant : un seul mois charge
        est_weekend=(date.dt.day_of_week >= 5).astype(int),
        est_pointe=(t["heure_depart"].isin([7, 8, 9, 16, 17, 18]) & (date.dt.day_of_week < 5)).astype(int),
    )
    return t


if __name__ == "__main__":
    t = ajouter_variables(pd.read_csv(TRAJETS, dtype={"ligne_id": str, "half_trip_id": str}))
    # Le retard au depart n'est pas une variable d'entree : il n'est connu qu'une fois le bus parti.
    t.drop(columns=["retard_depart_s"]).to_csv(FEATURES, index=False, lineterminator="\n")
    print(f"{len(t):,} trajets ; variables : ligne_id, direction, heure_depart, jour, mois, duree_prevue_min, nb_arrets, est_weekend, est_pointe")
    print(t.groupby("est_pointe")["en_retard"].mean().round(4).to_dict())
