"""Imports, demarrage reel de Streamlit et affichage de la page Decision."""
import importlib
import socket
import subprocess
import sys
import time
import urllib.request

import pytest
from conftest import RACINE
from streamlit.testing.v1 import AppTest


def test_tous_les_fichiers_se_compilent():
    for f in RACINE.rglob("*.py"):
        if ".venv" not in f.parts: compile(f.read_text(encoding="utf-8"), str(f), "exec")


@pytest.mark.parametrize("module", ["commun.config", "commun.acces", "commun.protocole", "cache", "recommander"])
def test_imports(module):
    importlib.import_module(module)


def test_page_decision_en_ligne():
    a = AppTest.from_file(str(RACINE / "10_dashboard/en_ligne.py"), default_timeout=60).run()
    # Version lue au premier affichage : AppTest perd ce texte au second, pas un vrai navigateur (verifie par la CD).
    commit = subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], cwd=RACINE, capture_output=True, text=True)
    if commit.returncode == 0: assert any(f"Version {commit.stdout.strip()}" in c.value for c in a.caption)
    for _ in range(2):  # le second passage reproduit une action de l'utilisateur
        assert not a.exception, [e.message for e in a.exception]
        assert not a.error and "ligne 28, entre 17 h et 18 h" in a.success[0].value
        assert [m.value for m in a.metric] == ["175 sur 293", "59,7 %", "50,8 %", "54,8 %"]
        a.run()


def test_demarrage_du_serveur():
    """Meme commande que Streamlit Community Cloud : depuis la racine du depot."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    p = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "10_dashboard/en_ligne.py", "--server.port", str(port), "--server.address", "127.0.0.1", "--server.headless", "true"], cwd=RACINE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            assert p.poll() is None, p.stdout.read().decode(errors="replace")
            try:
                if urllib.request.urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2).read() == b"ok": break
            except OSError: time.sleep(.5)
        else: pytest.fail("Streamlit ne repond pas apres 30 secondes")
    finally:
        p.terminate(); p.wait(15)
