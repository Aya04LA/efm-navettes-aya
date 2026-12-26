"""Reglages communs. Les tests n'ont besoin ni de Hadoop, ni de MongoDB, ni de Redis."""
import importlib.util
import os
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
# Adresses volontairement fermees : meme resultat sur un PC relie a la VM et sur GitHub.
os.environ.update(EFM_MONGO="mongodb://127.0.0.1:9", EFM_REDIS_PORT="9", EFM_DONNEES=str(RACINE / "10_dashboard/ressources"), PYTHONUTF8="1")
for d in (RACINE, RACINE / "09_redis", RACINE / "10_dashboard"):
    sys.path.insert(0, str(d))


def charger_script(chemin):
    """Importe un script dont le dossier commence par un chiffre, comme 03_features."""
    spec = importlib.util.spec_from_file_location(Path(chemin).stem, RACINE / chemin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="session")
def racine():
    return RACINE
