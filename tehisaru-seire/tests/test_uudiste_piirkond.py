"""Eesti uudised jõuavad Eesti loendisse ka siis, kui koguja kirjutab piirkonnaks „Eesti“ (Kadri 6.12.2026: „Miks
viimased Eesti uudised on 2. detsembrist? Kas midagi on katki, et see ei uuene?“)."""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
from andmekiht import AndmeViga, piirkond  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_piirkond", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)


def test_piirkonna_teisendid():
    assert piirkond({"piirkond": "EE"}) == "EE"
    assert piirkond({"piirkond": "Eesti"}) == "EE"
    assert piirkond({"piirkond": "maailm"}) == "maailm"
    with pytest.raises(AndmeViga):
        piirkond({"piirkond": "Läti", "pealkiri": "x"})


def test_koik_eesti_uudised_on_eesti_loendis(tmp_path):
    A = andmekiht.lae()
    ee = [r for r in A["uudised"] if r["piirkond"] == "EE"]
    assert ee and all(r["piirkond"] in ("EE", "maailm") for r in A["uudised"])
    ehita.ehita(tmp_path, A)
    h = (tmp_path / "uudised.html").read_text(encoding="utf-8")
    loend = re.search(r'id="eesti-uudised".*?</section>|id="eesti-uudised".*?id="maailma-uudised"', h, re.S).group(0)
    uusim = max(r["kuupaev"][:10] for r in ee)
    assert f'data-paev="{uusim}"' in loend, uusim
