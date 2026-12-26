#!/usr/bin/env python3
"""Job 2 : cle = ligne|heure|jour (1 = lundi), valeur = 1,retard,secondes de retard,depart tardif."""
import csv
import sys
from datetime import date

for champs in csv.reader(sys.stdin):
    if len(champs) != 12 or champs[0] == "service_date":
        continue
    jour = date.fromisoformat(champs[0]).isoweekday()
    ligne, heure, en_retard = champs[2], int(champs[5]), champs[11]
    # Depart tardif : le bus part deja avec au moins 10 min. Un depart non mesure compte pour 0.
    depart_tardif = 1 if champs[9] and int(champs[9]) >= 600 else 0
    print(f"{ligne}|{heure:02d}|{jour}\t1,{en_retard},{champs[10]},{depart_tardif}")
