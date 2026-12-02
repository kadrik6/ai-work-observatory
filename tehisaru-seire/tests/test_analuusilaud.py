"""Analüüsilaud ja uus avaleht (ring 11, Kadri 2.12.2026).

09:45 „rakenda nüüd uus kujundus ja ülesehitus“ (laborivariant A ja analüüsilaud) ja 09:46 „seal peaks saama analüüsilaual
valida nii eesti kui ka maailma vaadet ja ka neid võrrelda“. Võrdlus näitab ainult sama küsimuse ja sama aasta numbreid.
Ring 13 (Kadri 2.12.2026 10:44): „analüüsilaual näita statistikat ainult infotehnoloogia valdkonna kohta“.
"""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_laud", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

ALAD = ("eesti", "maailm", "vordlus")


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    k = tmp_path_factory.mktemp("laud")
    ehita.ehita(k, andmekiht.lae())
    return {f.name: f.read_text(encoding="utf-8") for f in k.glob("*.html")}


def _main(h):
    return h[h.index("<main"):h.index("</main>")]


def _ala(h, aid):
    m = _main(h)
    algus = m.index(f'<section class="ala" id="{aid}"')
    jargmised = [m.index(f'<section class="ala" id="{x}"') for x in ALAD if f'<section class="ala" id="{x}"' in m[algus + 1:]]
    lopp = min([j for j in jargmised if j > algus] or [len(m)])
    return m[algus:lopp]


def _tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


def test_kolm_vaadet_ja_valik_tootab_ka_ilma_skriptita(sait):
    h = sait["analuusilaud.html"]
    m = _main(h)
    assert [x for x in re.findall(r'<section class="ala" id="([^"]+)"', m)] == list(ALAD)
    # nupud on peidus, kuni skript need avab; ilma skriptita on kõik kolm vaadet üksteise all ja külgmenüü viib nendeni
    seg = re.search(r'<div class="lseg"[^>]*>', m).group(0)
    assert "hidden" in seg and 'role="group"' in seg
    assert re.findall(r'<button type="button" data-ala="(\w+)" aria-pressed="(true|false)"', m) == [
        ("eesti", "true"), ("maailm", "false"), ("vordlus", "false")]
    kylg = re.search(r'<nav class="kylg".*?</nav>', m, re.S).group(0)
    for aid in ALAD:
        assert f'<a href="#{aid}">' in kylg
    # iga külgmenüü link viib paneelile, mis on õige vaate sees
    for ankur, aid in re.findall(r'<a href="#([\w-]+)" data-ala="(\w+)">', kylg):
        assert f'id="{ankur}"' in _ala(h, aid), (ankur, aid)
    js = (JUUR / "sait" / "sait.js").read_text(encoding="utf-8")
    assert "history.replaceState" in js and "hashchange" in js and "aria-pressed" in js
    css = (JUUR / "sait" / "stiil.css").read_text(encoding="utf-8")
    assert ".laud [hidden] { display: none !important; }" in css


def test_paises_on_nupp_ja_jaluses_link(sait):
    for f in ("index.html", "too.html", "analuusilaud.html"):
        assert 'class="nupp laud-nupp" href="analuusilaud.html"' in sait[f], f
        jalus = re.search(r'<footer class="jalus">.*?</footer>', sait[f], re.S).group(0)
        assert 'href="analuusilaud.html"' in jalus, f
    assert '<a class="nupp" href="analuusilaud.html">Ava analüüsilaud</a>' in sait["index.html"]


def test_eesti_vaade_on_eesti_numbrid(sait):
    """Eesti ees (Kadri 30.11.2026): Eesti vaate nähtavates ridades ja pealkirjades ei ole teise riigi numbrit."""
    ee = _ala(sait["analuusilaud.html"], "eesti")
    kpi = re.search(r'<div class="lkpi">(.*?)</div></div><div class="lgrid">', ee, re.S).group(1)
    assert kpi.count('<p class="n">') == 4 and kpi.count("class=fk") == 1
    for h3 in re.findall(r"<h3[^>]*>(.*?)</h3>", ee, re.S):
        assert not re.search(r"\b(EL|Soome|Läti|Leedu|Saksamaa|USA)\b", _tekst(h3)), h3


def test_maailma_vaade_utleb_et_on_maailm(sait):
    mm = _ala(sait["analuusilaud.html"], "maailm")
    assert {"l-tooriistad", "l-metr", "l-hn"} == set(re.findall(r'<section class="lp[^"]*" id="([^"]+)"', mm))
    assert "METR" in mm and "Hacker News" in mm and "tarkvaraarenduse" in mm
    assert "Artificial Analysis" not in _tekst(mm).replace("artificialanalysis", "")  # kasutustingimused: numbreid ei näita


def test_vordlus_on_ainult_sama_kusimus_ja_sama_aasta(sait):
    v = _ala(sait["analuusilaud.html"], "vordlus")
    assert "Kõrvuti on ainult sama küsimuse ja sama aasta numbrid" in v
    # võrdluses on ainult Eurostati ELi võrdlused; Eesti kuulutusi ja maailma küsitlusi ei panda kõrvale
    assert "CV.ee" not in v and "Stack Overflow" not in v and "JetBrains" not in v and "GitHub" not in v
    for rida in re.findall(r'<small>(\d{4}): Eesti [^<]*, EL [^<]*</small>', v):
        assert rida.isdigit()
    assert "Hacker News" not in v
    # ELi pingeread (Kadri 2.12.2026 10:54 „euroopa riikide võrdluse visuaalid ranking osas … tahaks neid tagasi“):
    # kõik 27 riiki samast Eurostati tabelist ja samast aastast, Eesti koht pealkirjas klapib järjestusega
    tool = v.split('id="l-tool"')[1].split("</section>")[0]
    riigid = re.findall(r'<div class="jrj-r( fookus)?" role="listitem" data-n="[^"]+"><span class="n">(\d+)\. ([^<]+)', tool)
    assert len(riigid) == 27 and [int(n) for _, n, _ in riigid] == list(range(1, 28))
    ee = next(int(n) for f, n, _ in riigid if f)
    assert f"Eesti {ee}. kohal ELis" in tool and "isoc_ai_iaiu" in tool
    ikt = v.split('id="l-ikt-el"')[1].split("</section>")[0]
    assert 'class="el-bump yksi"' in ikt and "isoc_sks_itspt" in ikt and "Näita andmetabelit" in ikt
    assert "IT-spetsialistid" in v and "Teised töötajad" not in v


def test_eli_pingeread_tulevad_otse_eurostatist():
    """lae_el_jarjestus.py laeb IT pingeread kõigi riikide kohta ja hoiab Eurostati märke (u, e, b) alles."""
    import csv
    R = list(csv.DictReader((JUUR / "sait" / "sisu" / "el-jarjestus.csv").open(encoding="utf-8")))
    assert "margis" in R[0]
    el = set(andmekiht.lae()["el_riigid"])
    for nid in ("it-spetsialistid-tool", "ikt-spetsialistid"):
        rr = [r for r in R if r["naitaja"] == nid]
        y = max(r["aasta"] for r in rr)
        assert {r["geo"] for r in rr if r["aasta"] == y} == el, nid
    src = (JUUR / "sait" / "lae_el_jarjestus.py").read_text(encoding="utf-8")
    assert "ind_type=ISCO_ICT" in src and "isoc_sks_itspt" in src


def test_laual_on_ainult_it_valdkond(sait):
    """Ring 13: igal paneelil on IT valdkonna number. Üldised plokid (vanused, töötus, hanked, kõigi valdkondade kuulutused,
    teemade tabel, sündmused, ameti otsing) on teistel lehtedel."""
    h = sait["analuusilaud.html"]
    # Kadri 10:59 kaart „IT ees, üldised all“: Võrdluse lõpus on eraldi plokk kõigi inimeste ja ettevõtete pingeridadega
    m, uld = _main(h).split('id="l-uldised"')
    assert "Kõik inimesed ja ettevõtted." in uld.split("</p>")[0]
    assert set(re.findall(r'<section class="lp[^"]*" id="([^"]+)"', uld)) == {"l-kohad", "l-inimesed-el", "l-ettevotted-el", "l-tootus-el"}
    paneelid = re.findall(r'<section class="lp[^"]*" id="([^"]+)"', m)
    assert set(paneelid) == {"l-mainib", "l-oskused", "l-kuulutused", "l-margid", "l-ruhmad", "l-ikt", "l-koond",
                             "l-tooriistad", "l-metr", "l-hn", "l-tool", "l-ikt-el"}
    for vana in ("l-vanused", "l-tooturg", "l-hanked", "l-kohad", "l-tootus", "l-epoch", "koondajad", "muutus", "teemad",
                 "ajalugu", "puudutab", "l-lisa"):
        assert f'id="{vana}"' not in m, vana
    t = _tekst(m)
    assert "16–74" not in t and "Töötus" not in t and "riigihank" not in t.lower()
    # Eesti vaate CV.ee numbrid on valdkonna „Infotehnoloogia“ omad
    ee = _ala(h, "eesti")
    for pid in ("l-mainib", "l-oskused", "l-kuulutused", "l-ruhmad"):
        assert "Infotehnoloogia" in ee.split(f'id="{pid}"')[1].split("</section>")[0], pid
    # koondamisteated: ainult info ja side (EMTAK J)
    import analuusilaud as L
    KJ = L.it_koondamised(andmekiht.lae())
    koond = ee.split('id="l-koond"')[1].split("</section>")[0]
    assert koond.count("<tr>") == len(KJ) + 1
    for j in KJ:
        assert j["ettevote"].split(" (")[0] in _tekst(koond)
    # üldised plokid on uudiste lehel, ameti otsing ainult lehel „Minu amet“
    u = sait["uudised.html"]
    assert all(f'id="{x}"' in u for x in ("muutus", "teemad", "ajalugu"))


def test_avalehe_taana_rida_iga_number_uks_kord(sait):
    """Avalehel on iga number üks kord (pealkirja numbrit „Täna“ reas ei korrata) ja fookus on ühel numbril."""
    h = sait["index.html"]
    m = _main(h)
    tana = m.split('id="tana"')[1].split("</section>")[0]
    nrid = re.findall(r'<p class="n">([^<]+)</p>', tana)
    assert len(nrid) == 4 and tana.count("class=fk") == 1
    h1 = _tekst(re.search(r"<h1>(.*?)</h1>", m, re.S).group(1))
    for n in nrid:
        assert n not in h1
    numbrid = re.findall(r"\d+(?:,\d+)?%", _tekst(m))
    assert len(numbrid) == len(set(numbrid)), numbrid
