# Navettes du campus : où ajouter un départ ? (partie d'Aya)

[![CI](https://github.com/Aya04LA/efm-navettes-aya/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Aya04LA/efm-navettes-aya/actions/workflows/ci.yml)
[![CD](https://github.com/Aya04LA/efm-navettes-aya/actions/workflows/cd.yml/badge.svg)](https://github.com/Aya04LA/efm-navettes-aya/actions/workflows/cd.yml)
[![Application Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://navettes-du-campus-aya.streamlit.app)

Projet de fin de module, Big Data et bases de données NoSQL, ISMAGI 2026-2027.
Binôme : Aya Laajoul et Kaoutar Mezouahi. Encadrant : Pr AISSA Mohamed Khalil.

**Question.** Sur quelle ligne et à quelle heure ajouter un départ, là où les retards d'au moins 10 minutes sont les plus nombreux ?

**Données.** [MBTA Bus Arrival Departure Times 2024](https://gis.data.mass.gov/datasets/96c77138c3144906bce93d0257531b6a/about), licence CC0, mois d'avril 2024. Ce dépôt part de `trajets_clean.csv`, produit par le dépôt de Kaoutar : une ligne par trajet.

## Ce que contient ce dépôt

| Dossier | Étape | Résultat |
|---|---|---|
| `03_features` | Variables connues avant le départ | `trajets_features.csv` |
| `04_visualisation` | Retards par heure, par jour et par ligne | 2 figures |
| `06_streaming` | Deux mappers et un reducer commun (TP02) | `resultat_retards.tsv`, `resultat_jours.tsv` |
| `09_redis` | Cache devant MongoDB, durée de vie de 60 s (TP05) | `redis.txt` |
| `10_dashboard` | Page Décision et règle de recommandation | tableau de bord Streamlit |
| `11_modeles` | Gradient boosting | mesures et courbes de réglage |
| `commun` | Fichiers identiques dans les deux dépôts | chemins, protocole des modèles |
| `plateforme` | Application du binôme, sur six pages | [navettes-du-campus-aya.streamlit.app](https://navettes-du-campus-aya.streamlit.app) |
| `tests` | Tests automatiques, sans Hadoop, MongoDB ni Redis | lancés par la CI |

La partie de Kaoutar est dans [efm-navettes-kaoutar](https://github.com/K40ut4r/efm-navettes-kaoutar).

## Les deux jobs Hadoop Streaming

| Job | Clé | Valeur émise par trajet | Résultat |
|---|---|---|---|
| `mapper_creneaux.py` | `28\|17` (ligne, heure) | `1,retard` | trajets et retards par créneau |
| `mapper_jours.py` | `28\|17\|1` (ligne, heure, jour ; 1 = lundi) | `1,retard,secondes,départ tardif` | détail par jour, retard cumulé, départs tardifs |

`reducer_somme.py` additionne les valeurs position par position. Il ne connaît pas le sens de la clé, comme au TP02, et sert donc aux deux jobs.

`bash 06_streaming/tester.sh` compare les scripts à sept trajets calculés à la main, sans Hadoop. Le cas contient un retard de 599 s (pas en retard) et un de 600 s (en retard).

## Lancer les étapes

Placez les deux dépôts côte à côte ; `donnees` se crée à côté d'eux. Installez les modules avec `pip install -r requirements.txt`.

| Ordre | Commande | Où | Entrée nécessaire |
|---|---|---|---|
| 1 | `python 03_features/features.py` | PC | `trajets_clean.csv` (Kaoutar) |
| 2 | `python 04_visualisation/explorer.py` | PC | features |
| 3 | `python 11_modeles/boosting.py` | PC | features |
| 4 | `bash 06_streaming/lancer.sh`, puis `python 06_streaming/graphique.py` | VM, puis PC | `trajets_clean.csv` |
| 5 | `python 09_redis/demo.py` | PC ou VM | collection `creneaux` (Kaoutar) |
| 6 | `streamlit run 10_dashboard/app.py` | PC ou VM | collections `creneaux` et `modeles` |

Pour essayer sans le fichier complet, copiez `echantillon/trajets_clean.csv` (1 000 trajets) dans `donnees/nettoye/`.

## Application en ligne

La même application est publiée deux fois sur Streamlit Community Cloud, une fois par compte : [celle d'Aya](https://navettes-du-campus-aya.streamlit.app) et [celle de Kaoutar](https://navettes-du-campus.streamlit.app). Elle réunit le travail du binôme. La page « Données et services » indique qui a réalisé chaque étape.

Elle ne dépend ni du PC ni de la machine virtuelle : elle lit les fichiers de `plateforme/ressources` (45 Mo).

```
pip install -r plateforme/requirements.txt
streamlit run plateforme/app.py
```

| Réglage sur Streamlit Community Cloud | Valeur |
|---|---|
| Branche | `production` |
| Fichier principal | `plateforme/app.py` |
| Version de Python | 3.14 |
| Secrets | aucun |

Après 12 heures sans visite, l'application se met en veille. Le bouton « Yes, get this app back up! » la relance.

## CI/CD

```
push ou pull request  ->  CI : Ruff et tests
push sur main         ->  CI réussie  ->  CD : la branche production avance  ->  Community Cloud se met à jour  ->  vérification en ligne
```

| Workflow | Travail |
|---|---|
| [`ci.yml`](.github/workflows/ci.yml) | Ruff, puis tests des variables, des jobs Streaming, du cache, de la règle de décision, des modèles et des six pages |
| [`cd.yml`](.github/workflows/cd.yml) | avance `production` jusqu'au commit testé, puis ouvre le site public et vérifie sa version et ses six pages |

Ne modifiez pas `production` à la main. Pour annuler une version, faites un `git revert` sur `main`.

Lancer les mêmes contrôles sur son PC :

```
pip install -r tests/requirements.txt
ruff check .
python -m pytest
```
