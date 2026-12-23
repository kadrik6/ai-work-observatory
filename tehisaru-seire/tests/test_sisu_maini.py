"""Andmete saatmine main'i: kui keegi teine jõuab ette, algab ring uue main'i pealt otsast (24.12.2026)."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

SKRIPT = Path(__file__).resolve().parents[1] / "sait" / "sisu_maini.sh"
KESKKOND = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
                GIT_AUTHOR_NAME="proov", GIT_AUTHOR_EMAIL="proov@example.com",
                GIT_COMMITTER_NAME="proov", GIT_COMMITTER_EMAIL="proov@example.com")

# Koguja asendaja: kirjutab andmed ja lükkab esimesel N korral teise koopia kaudu main'i võõra commit'i ette.
KOGUJA = """import pathlib, subprocess, sys
kaust = pathlib.Path(sys.argv[1])
loendur = kaust / "loendur"
n = int(loendur.read_text()) + 1
loendur.write_text(str(n))
pathlib.Path("tehisaru-seire/sait/sisu/uudised.jsonl").write_text("uus\\n")
if n <= int((kaust / "ette").read_text()):
    teine = kaust / "teine"
    (teine / f"teine-{n}.txt").write_text("x")
    for k in (["pull", "-q", "origin", "main"], ["add", "."], ["commit", "-q", "-m", f"teine {n}"],
              ["push", "-q", "origin", "HEAD:main"]):
        subprocess.run(["git", "-C", str(teine), *k], check=True)
"""


def git(kaust, *k):
    return subprocess.run(["git", "-C", str(kaust), *k], check=True, env=KESKKOND,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture
def ladu(tmp_path):
    main, too = tmp_path / "main.git", tmp_path / "too"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(main)], check=True, env=KESKKOND)
    subprocess.run(["git", "clone", "-q", str(main), str(too)], check=True, env=KESKKOND, capture_output=True)
    failid = {"tehisaru-seire/sait/vota_kaasa.py": KOGUJA,
              "tehisaru-seire/sait/ehita.py": "",
              "tehisaru-seire/sait/sisu/uudised.jsonl": "vana\n",
              "tehisaru-seire/tests/test_a.py": "def test_a():\n    pass\n",
              "turvakontroll/kontrolli.py": "",
              ".gitignore": "__pycache__/\n"}
    for tee, sisu in failid.items():
        (too / tee).parent.mkdir(parents=True, exist_ok=True)
        (too / tee).write_text(sisu, encoding="utf-8")
    shutil.copy(SKRIPT, too / "tehisaru-seire/sait/sisu_maini.sh")
    git(too, "add", ".")
    git(too, "commit", "-q", "-m", "algus")
    git(too, "push", "-q", "origin", "HEAD:main")
    subprocess.run(["git", "clone", "-q", str(main), str(tmp_path / "teine")], check=True, env=KESKKOND)
    (tmp_path / "loendur").write_text("0")

    def kaivita(ette):
        (tmp_path / "ette").write_text(str(ette))
        return subprocess.run(["bash", "tehisaru-seire/sait/sisu_maini.sh", str(tmp_path)], cwd=too,
                              env=KESKKOND, capture_output=True, text=True)
    return tmp_path, main, kaivita


def test_andmed_jouavad_maini_ka_siis_kui_keegi_jouab_ette(ladu):
    kaust, main, kaivita = ladu
    r = kaivita(1)
    assert r.returncode == 0, r.stderr
    assert (kaust / "loendur").read_text() == "2"          # kogu ring käis uue main'i pealt uuesti
    assert git(main, "show", "main:tehisaru-seire/sait/sisu/uudised.jsonl") == "uus"
    assert git(main, "show", "main:teine-1.txt") == "x"    # teise töö jäi alles
    assert git(main, "rev-list", "--count", "main") == "3"


def test_kolme_katse_jarel_loppeb_veaga(ladu):
    kaust, main, kaivita = ladu
    r = kaivita(9)
    assert r.returncode == 1
    assert "andmed jäid saatmata" in r.stderr
    assert (kaust / "loendur").read_text() == "3"
    assert git(main, "show", "main:tehisaru-seire/sait/sisu/uudised.jsonl") == "vana"


def test_punane_test_peatab_saatmise(ladu):
    kaust, main, kaivita = ladu
    teine = kaust / "teine"
    (teine / "tehisaru-seire/tests/test_a.py").write_text("def test_a():\n    assert False\n", encoding="utf-8")
    git(teine, "commit", "-qam", "punane")
    git(teine, "push", "-q", "origin", "HEAD:main")
    r = kaivita(0)
    assert r.returncode != 0
    assert git(main, "show", "main:tehisaru-seire/sait/sisu/uudised.jsonl") == "vana"
