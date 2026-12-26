#!/usr/bin/env python3
"""Job 1 : cle = ligne|heure, valeur = 1,retard (retard vaut 1 si le trajet arrive avec au moins 10 min)."""
import csv
import sys

for champs in csv.reader(sys.stdin):
    if len(champs) != 12 or champs[0] == "service_date":
        continue
    ligne, heure, en_retard = champs[2], int(champs[5]), champs[11]
    print(f"{ligne}|{heure:02d}\t1,{en_retard}")
