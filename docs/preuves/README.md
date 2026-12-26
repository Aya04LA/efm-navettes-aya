# Preuves d'exécution (partie d'Aya)

Fichiers produits pendant l'exécution réelle du 26 décembre 2026, sur les données complètes d'avril 2024.

| Critère du cahier des charges | Preuve | Ce qu'elle montre |
|---|---|---|
| F3. Somme des trajets égale aux paires du mapper | [log_creneaux.txt](log_creneaux.txt), [resultat_retards.tsv](resultat_retards.tsv) | 282 301 paires émises, 282 301 trajets comptés |
| F6. MongoDB d'abord, Redis ensuite | [redis.txt](redis.txt) | Lecture 1 depuis MongoDB, lecture 2 depuis Redis, puis expiration |
| Étape 4. Visualisation | [Heures et jours](04_heure_jour.png), [lignes et heures](04_carte.png) | Où et quand les retards se concentrent |
| Étape 6. Hadoop Streaming | [journal du job 1](log_creneaux.txt), [journal du job 2](log_jours.txt), [graphique](06_streaming.png) | Deux jobs réussis |
| Jobs YARN | [yarn_jobs.png](yarn_jobs.png) | Les trois jobs terminés avec succès |
| Étape 11. Gradient boosting | [Nombre d'arbres et taux d'apprentissage](11_boosting_reglage.png) | Point étudié par Aya |
