"""„Uuendatud“ on sama kuupäev, mida lugeja näeb lingitud Statistikaameti tabelilehel (kontrollija leid 24.12.2026)."""
import datetime
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(JUUR / "sait"), str(JUUR / "sait2")]
import andmekiht  # noqa: E402
import ehita2  # noqa: E402
import ettevotlus  # noqa: E402
import lae_stat_lehed as S  # noqa: E402
import register  # noqa: E402
from komponendid import kp  # noqa: E402


def test_kuupaev_loetakse_tabelilehelt_ja_vale_leht_kukub():
    h = "<h1>ER033: Registreeritud</h1><span>Viimane&nbsp;uuendus</span> <b>09.11.2026</b>"
    assert S.lehe_kuupaev(h, "ER033") == "2026-11-09"
    for vale, tabel in ((h, "ER03"), ("<title>Viga</title>", "ER033"), ("ER033 Viimane uuendus", "ER033")):
        with pytest.raises(ValueError):
            S.lehe_kuupaev(vale, tabel)


def test_registri_statistikaameti_kuupaevad_on_tabelilehe_omad():
    leht = {r["tabel"]: r for r in andmekiht.loe_csv(S.FAIL)}
    assert {t: r["url"] for t, r in leht.items()} == S.LEHED
    kontrollitud = 0
    for n in register.koosta(andmekiht.lae()).values():
        m = re.match(r"Statistikaamet, ([A-Z]+\d+)", n.allikas)
        if m:
            kontrollitud += 1
            assert n.uuendatud == leht[m.group(1)]["uuendatud"], n.id
            assert n.url.lower() == leht[m.group(1)]["url"].lower(), n.id  # kuupäev on samalt lehelt, kuhu link viib
    assert kontrollitud
    assert ettevotlus.lae()["er033"]["uuendatud"] == leht["ER033"]["uuendatud"]


def test_puuduv_tabel_peatab_ehituse():
    with pytest.raises(andmekiht.AndmeViga):
        andmekiht.stat_lehe_kp("XX999")


def test_igapaevane_too_loeb_ja_salvestab_kuupaevad():
    yml = (JUUR.parent / ".github" / "workflows" / "sait-andmed.yml").read_text(encoding="utf-8")
    assert "python sait/lae_stat_lehed.py" in yml
    assert "sait/sisu/stat-lehtede-kuupaevad.csv" in yml.split("git add")[1].split("git diff")[0]


def test_ehitatud_lehel_on_tabeli_korval_tabelilehe_kuupaev(tmp_path):
    """Kontrollija leid 26.12.2026: ettevõtete tabeli (IT1490) juures oli „avaldatud 21.10.2026“ (API ajatempel), aga lingitud
    lehel on „Viimane uuendus 15.09.2026“. Test loeb kõik kuupäevad, mis on saidil Statistikaameti tabeli lingi järel."""
    v, _ = ehita2.ehita(tmp_path / "sait2", tana=datetime.date(2026, 12, 26), A=andmekiht.lae())
    kuupaevad, leitud = andmekiht.stat_lehtede_kuupaevad(), 0
    for f in v.glob("*.html"):
        h = f.read_text(encoding="utf-8")
        for tabel, paev in re.findall(r"\b([A-Z]{2,3}\d{2,4})</a>[^<]{0,80}?(?:avaldatud|uuendatud) (\d{1,2}\.\d{2}\.\d{4})", h):
            if tabel in kuupaevad:
                leitud += 1
                assert paev == kp(kuupaevad[tabel]), (f.name, tabel, paev)
    assert leitud >= 10
