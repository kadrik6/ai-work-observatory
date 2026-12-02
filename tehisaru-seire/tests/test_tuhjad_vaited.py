"""Pealkiri ei tohi olla tühi väide (Kadri 2.12.2026 11:44).

„Selline pealkiri ei anna tegelikult mingit olulist infot. Selliseid kasutuid väiteid ei tohiks lehele lasta“ oli öeldud
pealkirja „Kuulutustes on 31 jälgitud oskusest sagedasemad tehisaru ja automatiseerimine“ kohta. Tühi väide on pealkiri,
mis tuleneb seire enda valikust (järjestus enda koostatud nimestikus, kogutud kirjete arv) või viitab tingimustele,
mida pealkiri ise ei nimeta. Test loeb iga lehe h1 ja h2 nähtava osa (juhtlõik ¦ järel ei ole pealkiri).
"""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_tyhjad", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

TUHI = [
    (r"jälgitud \w+st\b.*\bsagedasem", "järjestus seire enda nimestikus"),
    (r"\b\d[\d\s]* (kirjet|kokkuvõtet|kokkuvõte|arvulist sihti)\b", "kogutud kirjete arv"),
    (r"vastab (kõigile )?\w+ tingimusele", "tingimused, mida pealkiri ei nimeta"),
]


@pytest.fixture(scope="module")
def lehed(tmp_path_factory):
    k = tmp_path_factory.mktemp("tyhjad")
    ehita.ehita(k, andmekiht.lae())
    return {f.name: f.read_text(encoding="utf-8") for f in k.glob("*.html")}


def _pealkirjad(h):
    if "<main" not in h:
        return []
    m = h[h.index("<main"):h.index("</main>")]
    return [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip() for t in re.findall(r"<h[12][^>]*>(.*?)</h[12]>", m, re.S)]


def test_pealkirjad_ei_ole_tuhjad_vaited(lehed):
    vead = []
    for f, h in sorted(lehed.items()):
        for t in _pealkirjad(h):
            for muster, miks in TUHI:
                if re.search(muster, t, re.I):
                    vead.append(f"{f}: „{t}“ ({miks})")
    assert not vead, "\n".join(vead)


def test_muster_puuab_kadri_leitud_pealkirja():
    t = "Kuulutustes on 31 jälgitud oskusest sagedasemad tehisaru ja automatiseerimine"
    assert re.search(TUHI[0][0], t, re.I)
    assert re.search(TUHI[1][0], "Kuula ja vaata: 30 kokkuvõtet ettekannetest", re.I)
    assert re.search(TUHI[2][0], "108 hanget 442-st vastab kolmele tingimusele", re.I)
