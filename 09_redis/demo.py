"""Demonstration : premiere lecture depuis MongoDB, deuxieme depuis Redis, puis expiration."""
import sys
import time
from pathlib import Path

from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from commun.config import MONGO_BASE, MONGO_URI, RESULTATS
import cache

base = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)[MONGO_BASE]
source = lambda ligne: list(base.creneaux.find({"ligne_id": ligne}).sort("heure", 1))
sortie = []


def noter(texte):
    print(texte)
    sortie.append(texte)


def lecture(nom):
    debut = time.perf_counter()
    creneaux, origine = cache.lire_creneaux("28", source)
    noter(f"{nom} : {len(creneaux)} creneaux depuis {origine} en {(time.perf_counter() - debut) * 1000:.2f} ms ; TTL = {cache.client.ttl(cache.cle('28'))} s")
    return creneaux, origine


cache.DUREE_S = 5  # duree courte, seulement pour voir l'expiration
cache.client.delete(cache.cle("28"))
noter(f"Cle : {cache.cle('28')}")
a, o1 = lecture("Lecture 1")
b, o2 = lecture("Lecture 2")
time.sleep(6)
noter(f"Apres 6 s : EXISTS = {cache.client.exists(cache.cle('28'))}, TTL = {cache.client.ttl(cache.cle('28'))}")
_, o3 = lecture("Lecture 3")
assert (o1, o2, o3) == ("MongoDB", "Redis", "MongoDB") and a == b == source("28")
noter("Controle F6 : OK, la copie Redis est identique aux documents MongoDB")
(RESULTATS / "redis.txt").write_text("\n".join(sortie) + "\n", encoding="utf-8")
