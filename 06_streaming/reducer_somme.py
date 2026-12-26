#!/usr/bin/env python3
"""Reducer commun aux deux jobs : additionne, position par position, les entiers d'une meme cle."""
import sys

cle_courante = None
totaux = []

for ligne in sys.stdin:
    cle, valeur = ligne.rstrip("\n").split("\t", 1)
    nombres = [int(v) for v in valeur.split(",")]
    if cle != cle_courante:
        if cle_courante is not None:
            print(cle_courante, *totaux, sep="\t")
        cle_courante = cle
        totaux = [0] * len(nombres)
    totaux = [t + n for t, n in zip(totaux, nombres)]

if cle_courante is not None:
    print(cle_courante, *totaux, sep="\t")
