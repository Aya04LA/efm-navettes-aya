#!/usr/bin/env bash
# Test local : 7 trajets dont le resultat a ete calcule a la main (attendu_*.tsv).
set -euo pipefail
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python3}
for job in creneaux jours; do
  "$PYTHON" mapper_$job.py < cas_test.csv | tr -d '\r' | LC_ALL=C sort | "$PYTHON" reducer_somme.py | tr -d '\r' | diff - attendu_$job.tsv
  echo "Job $job : sortie identique au calcul a la main"
done
