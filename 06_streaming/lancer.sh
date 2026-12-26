#!/usr/bin/env bash
# Etape 6 - Lancer les deux jobs Hadoop Streaming (dans la VM, HDFS et YARN demarres).
set -euo pipefail
cd "$(dirname "$0")"
DONNEES=${EFM_DONNEES:-$(cd ../.. && pwd)/donnees}
HDFS=/user/$USER/efm_navettes
ENTREE=$HDFS/nettoye/trajets_clean.csv
JAR=$(find "$HADOOP_HOME/share/hadoop/tools/lib" -name 'hadoop-streaming-*.jar' -print -quit)

bash tester.sh
hdfs dfs -test -e "$ENTREE" || { hdfs dfs -mkdir -p "$HDFS/nettoye"; hdfs dfs -put "$DONNEES/nettoye/trajets_clean.csv" "$ENTREE"; }

job() {  # $1 = mapper, $2 = dossier de sortie HDFS, $3 = fichier local
  hdfs dfs -rm -r -f -skipTrash "$HDFS/resultats/$2"
  hadoop jar "$JAR" \
    -D mapreduce.job.name="efm_$2" \
    -files "$1,reducer_somme.py" \
    -mapper "python3 $1" -reducer "python3 reducer_somme.py" \
    -input "$ENTREE" -output "$HDFS/resultats/$2" 2>&1 | tee "$DONNEES/resultats/log_$2.txt"
  hdfs dfs -cat "$HDFS/resultats/$2/part-*" | LC_ALL=C sort > "$DONNEES/resultats/$3"
  # Critere F3 : la somme des trajets en sortie egale le nombre de paires emises par le mapper.
  emises=$(grep -oP 'Map output records=\K[0-9]+' "$DONNEES/resultats/log_$2.txt")
  somme=$(awk -F'\t' '{s += $2} END {print s}' "$DONNEES/resultats/$3")
  echo "$3 : $(wc -l < "$DONNEES/resultats/$3") cles ; paires emises=$emises ; somme des trajets=$somme"
  [ "$emises" = "$somme" ] && echo "Controle F3 : OK" || { echo "Controle F3 : ECART"; exit 1; }
}

job mapper_creneaux.py creneaux resultat_retards.tsv
job mapper_jours.py jours resultat_jours.tsv
yarn application -list -appStates FINISHED 2>/dev/null | grep efm_ || true
