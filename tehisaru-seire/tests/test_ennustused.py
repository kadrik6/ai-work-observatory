"""Leht „Kristallkuul“ (ennustused.html, Kadri 5.12.2026, variant E1).

Ennustused on teadlik erand reeglist „fakt, mitte arvamus“. Seepärast kontrollib test, et iga ennustus on kontrollitav:
kuupäev, tähtaeg, tõenäosus, põhjendus, originaali sõnad ja allika link. Möödunud tähtajaga rida ei tohi jääda olekusse
„tähtaeg ees“, tähtajata riskihinnangud on eraldi ja pealkirjade numbrid tulevad andmefailist.
"""
import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
import ennustused  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_ennustused", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

D = json.loads((JUUR / "sait" / "sisu" / "ennustused.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    k = tmp_path_factory.mktemp("ennustused")
    ehita.ehita(k, andmekiht.lae())
    return {f.name: f.read_text(encoding="utf-8") for f in k.glob("*.html")}


def test_leht_on_menuus_mis_muutub_mudelite_jarel(sait):
    h = sait["ennustused.html"]
    assert '<a href="uudised.html" aria-current="page">Mis muutub?</a>' in h
    alam = re.search(r'<ul class="alamlehed">(.*?)</ul>', h).group(1)
    lingid = re.findall(r'href="([^"]+)"', alam)
    assert lingid.index("ennustused.html") == lingid.index("mudelid.html") + 1
    assert 'href="ennustused.html" aria-current="page">Kristallkuul</a>' in alam
    assert "ennustused.html" in sait["saidikaart.html"]


def test_iga_ennustus_on_kontrollitav():
    for r in D["ennustused"]:
        for v in ennustused.VALJAD:
            assert r.get(v), (r["id"], v)
        assert r["url"].startswith("https://"), r["id"]
        assert r["olek"] in ennustused.OLEKUD, r["id"]
        if r["olek"] != "ees":
            assert r.get("oleku_selgitus"), r["id"]
        assert abs(ennustused.aasta(r["tahtaeg"]) - r["tahtaeg_y"]) < 1 / 12, r["id"]


def test_kaardil_on_pohjendus_toenaosus_tsitaat_ja_allikas(sait):
    sec = sait["ennustused.html"].split('id="ennustused"')[1].split("</section>")[0]
    kaardid = re.findall(r'<article class="en-k" id="e-([^"]+)">(.*?)</article>', sec, re.S)
    assert {k for k, _ in kaardid} == {r["id"] for r in D["ennustused"]}
    for k, h in kaardid:
        assert "Põhjendus" in h and "<dt>Tõenäosus</dt>" in h and "Originaali sõnad" in h and 'href="https://' in h, k


def test_moodunud_tahtaeg_ei_jaa_olekusse_ees():
    d = copy.deepcopy(D)
    r = next(x for x in d["ennustused"] if x["olek"] == "ees")
    r["tahtaeg"], r["tahtaeg_y"] = "2025-01", ennustused.aasta("2025-01")
    with pytest.raises(andmekiht.AndmeViga, match="olek vajab uuendamist"):
        ennustused.kokkuvote(d)


def test_moodunud_real_on_oleku_selgitus():
    d = copy.deepcopy(D)
    r = next(x for x in d["ennustused"] if x["olek"] == "taitus")
    r.pop("oleku_selgitus")
    with pytest.raises(andmekiht.AndmeViga, match="oleku selgitus"):
        ennustused.kokkuvote(d)


def test_nihete_pealkiri_tuleb_andmetest(sait):
    K = ennustused.kokkuvote(D)
    h2 = re.sub(r"<[^>]+>", " ", sait["ennustused.html"].split('id="h-nihked"')[1].split("</h2>")[0])
    assert f'{K["nihe_aeg"]} kuuga {K["nihe_kuud"]} kuu võrra' in h2
    assert K["korgeim"]["silt"] in h2 and K["viimane"]["silt"] in h2
    # detsember 2030 → september 2027: 39 kuud, 2026. aasta jaanuarist novembrini: 10 kuud
    assert (K["nihe_kuud"], K["nihe_aeg"]) == (39, 10)


def test_h1_aastad_tulevad_andmetest():
    v = json.loads((JUUR / "sait" / "vaated.json").read_text(encoding="utf-8"))
    leht = next(s for x in v["vaated"] for s in x.get("alamlehed", []) if s.get("fail") == "ennustused.html")
    E = {r["id"]: r for r in D["ennustused"]}
    assert E["kokotajlo-ted"]["tahtaeg"].startswith("2027") and E["grace-hlmi"]["tahtaeg"] == "2047"
    assert "2027. aastast 2047. aastani" in leht["h1"]


def test_riskihinnangud_on_eraldi_ja_markega(sait):
    sec = sait["ennustused.html"].split('id="riskid"')[1].split("</section>")[0]
    assert "ei saa neid kunagi kontrollida" in sec
    assert all(r["url"] in sec for r in D["riskid"])
    # tähtajata hinnang ei ole ennustuste ajateljel
    assert not {r["id"] for r in D["riskid"]} & {r["id"] for r in D["ennustused"]}


def test_ring8_reeglid_kehtivad(sait):
    h = sait["ennustused.html"]
    assert 'id="stsenaarium"' not in h and 'class="vaide ' not in h and "kas-see-on-tosi.html" not in h


def test_ajatelje_rida_on_link_markussona_ja_paneeliga(sait):
    """Kadri 5.12.2026: „detailsem põhjendus võiks peale klõpsates avaneda paremal. Joonisel võiks olla lühem
    märksõna ka sisu osas“. Iga rida (lai ja kitsas joonis) on link oma kaardile, sildis on sisu märksõna ja
    kaardid on joonise kõrval paneelis, mis avaneb järgmise tähtajaga ennustusega."""
    sec = sait["ennustused.html"].split('id="ennustused"')[1].split("</section>")[0]
    laud = sec.split('<div class="en-laud"')[1]
    paneel = laud.split('<aside class="en-paneel"')[1].split("</aside>")[0]
    for r in D["ennustused"]:
        assert len(r["marksona"]) <= 34, r["id"]
        assert laud.count(f'href="#e-{r["id"]}" data-en="{r["id"]}"') == 2, r["id"]
        assert laud.count(f'<tspan class="en-mks">{r["marksona"]}</tspan>') == 2, r["id"]
        assert f'id="e-{r["id"]}"' in paneel, r["id"]
    K = ennustused.kokkuvote(D)
    jargmine = next(r for r in K["E"] if r["olek"] == "ees")
    assert f'data-algus="{jargmine["id"]}"' in sec
    assert 'role="img"' not in laud.split("<aside")[0]  # lingid peavad olema klaviatuuriga kättesaadavad


def test_plaanid_a_e_riskide_all_ilma_liigse_tahelepanuta(sait):
    """Kadri 6.12.2026 kaart „Jaotis Kristallkuulis“ ja 14:44 „ei ole ju vaja liigselt tähelepanu sellele juhtida, kuigi on
    hea põhipunktid välja tuua“: Greenblatti plaanid A–E on riskihinnangute jaotises alajaotisena (h3, mitte oma jaotis ega
    menüürida), üks tabel, numbrid failist, originaali sõnad klõpsu taga ja märge, et ei saa kontrollida."""
    P = D["plaanid"]
    assert sum(r["toenaosus"] for r in P["read"]) == 100
    leht = sait["ennustused.html"]
    sec = leht.split('id="riskid"')[1].split("</section>")[0]
    pl = sec.split('<div class="en-plaanid" id="plaanid">')[1]
    assert "<h3" in pl and 'id="h-plaanid"' not in leht and 'href="#plaanid"' not in leht
    for r in P["read"]:
        assert f'<b>{r["plaan"]}</b> {r["mis"]}' in pl and f'>{r["toenaosus"]}%<' in pl and f'>{r["risk"]}%<' in pl, r["plaan"]
    assert "2035" in pl and "ei saa hinnangut kunagi kontrollida" in pl and P["url"] in pl
    assert pl.index("<table") < pl.index("Originaali sõnad") and "<details" in pl
    lo, hi = min(r["risk"] for r in P["read"]), max(r["risk"] for r in P["read"])
    assert f"{lo}%, kui riigid lepivad kokku, ja {hi}%" in pl
