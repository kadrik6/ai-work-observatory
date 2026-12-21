"""Analüüsilaud ja uus avaleht (ring 11, Kadri 2.12.2026).

09:45 „rakenda nüüd uus kujundus ja ülesehitus“ (laborivariant A ja analüüsilaud) ja 09:46 „seal peaks saama analüüsilaual
valida nii eesti kui ka maailma vaadet ja ka neid võrrelda“. Võrdlus näitab ainult sama küsimuse ja sama aasta numbreid.
Ring 13 (Kadri 2.12.2026 10:44): „analüüsilaual näita statistikat ainult infotehnoloogia valdkonna kohta“.
Ring 14 (Kadri 11:15): „kasutab tehisaru on plönn … tahan tööriistu näha ja kui maailmas selle kohta info olemas siis näita kohe,
eestit ja maailma pole siis eraldi vaja hoida“. 11:22: ELi pingeread aastate joontega.
Ring 17 (Kadri 10:16–10:19 maailma vaade ja „kui info ei anna suurt midagi juurde, võta see maha“; kaart „Jah, kõik koos“):
tarkvaratööd suurtel turgudel (Indeed), tööriistade tõus ja langus, PwC palgalisa; kordused ja ühe aasta kasutuse % maas.
"""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
from html import escape as _esc  # noqa: E402


def e_(x):
    return _esc(x, quote=True)

_spec = importlib.util.spec_from_file_location("sait_ehita_laud", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

ALAD = ("tooriistad", "vordlus")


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


def test_kaks_vaadet_ja_valik_tootab_ka_ilma_skriptita(sait):
    h = sait["analuusilaud.html"]
    m = _main(h)
    assert [x for x in re.findall(r'<section class="ala" id="([^"]+)"', m)] == list(ALAD)
    # nupud on peidus, kuni skript need avab; ilma skriptita on mõlemad vaated üksteise all ja külgmenüü viib nendeni
    seg = re.search(r'<div class="lseg"[^>]*>', m).group(0)
    assert "hidden" in seg and 'role="group"' in seg
    assert re.findall(r'<button type="button" data-ala="(\w+)" aria-pressed="(true|false)"', m) == [
        ("tooriistad", "true"), ("vordlus", "false")]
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


def test_tooriistade_vaade_maailm_ja_eesti_kohe_korvuti(sait):
    """Ring 14: üks vaade. Iga tööriista real on maailma osakaal (Stack Overflow 2026) ja Eesti IT-tööandjate arv (CV.ee)
    eri veerus; neid ei liideta. Kasutuse protsente (% inimestest, kes kasutavad tehisaru) laual ei ole."""
    import oskused_maailm as om
    tr = _ala(sait["analuusilaud.html"], "tooriistad")
    assert re.findall(r'<section class="lp[^"]*" id="([^"]+)"', tr) == [
        "l-ryhmad", "l-muutus", "l-turud", "l-nimetavad", "l-metr"]
    kpi = re.search(r'<div class="lkpi">(.*?)</div></div><div class="lgrid">', tr, re.S).group(1)
    assert kpi.count('<p class="n">') == 3 and kpi.count("class=fk") == 1
    # PwC palgalisa: üks number koos piiranguga (ring 17)
    assert "PwC AI Jobs Barometer 2026" in kpi and "Haridust, kogemust ega asukohta ei arvesta" in kpi
    ry = tr.split('id="l-ryhmad"')[1].split("</section>")[0]
    S = om.so()
    for g in S["ryhmad"]:
        assert e_(om.RYHMA_NIMI.get(g["ryhm"], g["ryhm"])) in ry, g["ryhm"]  # kuvatav rühmanimi (keeletoimetus 20.12.2026)
        for nimi, _ in g["top"]:
            assert f'<span class="n">{e_(nimi)}</span>' in ry, nimi
    # iga rida: nimi, maailma tulp või kriipsjoon, maailma %, Eesti arv
    for r in re.findall(r'<div class="tr-r">(.*?)</div>', ry):
        assert r.count('class="rada') == 1 and '<span class="v">' in r and '<span class="ee">' in r, r
    assert ry.count('class="tulp fk"') == 1  # üks fookus
    assert "Ridu ega veerge ei liideta" in ry
    nm = tr.split('id="l-nimetavad"')[1].split("</section>")[0]
    assert nm.count("<span>Eesti</span>") == nm.count("<span>Maailm</span>") > 5
    t = _tekst(_main(sait["analuusilaud.html"]))
    assert "kasutab tehisaru" not in t.lower()
    assert "METR" in tr and "Hacker News" in tr and "tarkvaraarenduse" in tr
    # maha võetud (ring 17): uusimate kuulutuste loend ja agentide number, mis kordas paneeli „Mida tööandjad nimetavad“
    assert "Tehnoloogiafirmad, kes nimetavad värbamisel agente" not in tr and 'id="l-kuulutused"' not in tr
    assert "Artificial Analysis" not in _tekst(tr).replace("artificialanalysis", "")  # kasutustingimused: numbreid ei näita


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
    # Kadri 11:22 „see kus on need jooned näha eelmiste aastate tulemustega“: aastate joontega pingeread on ees
    paneelid = re.findall(r'<section class="lp[^"]*" id="([^"]+)"', v)
    assert paneelid[0] == "l-ikt-el"
    for pid in ("l-ikt-el", "l-ettevotted-el", "l-tootus-el"):
        p = v.split(f'id="{pid}"')[1].split("</section>")[0]
        assert 'class="el-bump yksi"' in p and "koht aastate kaupa" in p, pid
        # Kadri 5.12.2026 22:29 „tee sama analüüsilaua ELi pingeridadega“: vasakul kaart (27 riiki, Eesti piirjoonega),
        # paremal kitsam pingerida 20 px ridadega, avaneb esikümnega
        k = p.split('<div class="ekb-kaart">')[1].split('<div class="ekb-bump">')[0]
        assert len(re.findall(r'<path class="k\d', k)) == 27 and " fookus" in k, pid
        assert '<svg class="bump lai" viewBox="0 0 640 252"' in p, pid  # 40 + 10·20 + 12
        assert re.search(r'<div class="bump-v" data-n="(\d+)"(?! hidden)', p).group(1) == "10", pid
    # ring 17 (kaart „Jah, kõik koos“): ainult aastate joontega pingeread; ühe aasta kasutuse % ja kohariba on maas
    assert paneelid == ["l-ikt-el", "l-ettevotted-el", "l-tootus-el"]
    assert "eelmiste aastate joont veel pole" not in v and 'class="koht-rida' not in v
    ikt = v.split('id="l-ikt-el"')[1].split("</section>")[0]
    assert 'class="el-bump yksi"' in ikt and "isoc_sks_itspt" in ikt and "Näita andmetabelit" in ikt
    assert "IKT-spetsialistid" in v and "Teised töötajad" not in v


def test_eli_pingeread_tulevad_otse_eurostatist():
    """lae_el_jarjestus.py laeb IT pingeread kõigi riikide kohta ja hoiab Eurostati märke (u, e, b) alles."""
    import csv
    R = list(csv.DictReader((JUUR / "sait" / "sisu" / "el-jarjestus.csv").open(encoding="utf-8")))
    assert "margis" in R[0]
    el = set(andmekiht.lae()["el_riigid"])
    for nid in ("it-spetsialistid-tool", "ikt-spetsialistid"):
        rr = [r for r in R if r["naitaja"] == nid]
        y = max(r["aasta"] for r in rr)
        riigid = {r["geo"] for r in rr if r["aasta"] == y}
        if nid == "ikt-spetsialistid":  # laual on kaart ja pingerida: uusimal aastal peavad olema kõik 27 riiki
            assert riigid == el, nid
        else:
            # 17.12.2026: Eurostat ei avaldanud Itaalia 2026. aasta numbrit (IT-spetsialistide tööalane kasutus). Näitajat
            # lehtedel ei ole (ring 17), fail on töölaual allalaaditav. Auk allikas ei tohi igapäevast uuendust peatada:
            # uusimal aastal võib puududa kuni kaks riiki, aga iga ELi riik peab failis vähemalt ühel aastal olemas olema.
            assert riigid <= el and len(el - riigid) <= 2, (nid, sorted(el - riigid))
            assert {r["geo"] for r in rr} == el, nid
    src = (JUUR / "sait" / "lae_el_jarjestus.py").read_text(encoding="utf-8")
    assert "ind_type=ISCO_ICT" in src and "isoc_sks_itspt" in src


def test_laual_on_ainult_it_valdkond(sait):
    """Ring 13: igal paneelil on IT valdkonna number. Üldised plokid (vanused, töötus, hanked, kõigi valdkondade kuulutused,
    teemade tabel, sündmused, ameti otsing) on teistel lehtedel."""
    h = sait["analuusilaud.html"]
    # Kadri 10:59 kaart „IT ees, üldised all“: Võrdluse lõpus on eraldi plokk kõigi inimeste ja ettevõtete pingeridadega
    m, uld = _main(h).split('id="l-uldised"')
    assert "Kogu Eesti: ettevõtted ja töötus." in uld.split("</p>")[0]
    assert set(re.findall(r'<section class="lp[^"]*" id="([^"]+)"', uld)) == {"l-ettevotted-el", "l-tootus-el"}
    paneelid = re.findall(r'<section class="lp[^"]*" id="([^"]+)"', m)
    assert set(paneelid) == {"l-ryhmad", "l-muutus", "l-turud", "l-nimetavad", "l-metr", "l-ikt-el"}
    for vana in ("l-vanused", "l-tooturg", "l-hanked", "l-kohad", "l-tootus", "l-epoch", "koondajad", "muutus", "teemad",
                 "ajalugu", "puudutab", "l-lisa", "l-mainib", "l-koond", "l-hn"):
        assert f'id="{vana}"' not in m, vana
    t = _tekst(m)
    assert "16–74" not in t and "Töötus" not in t and "riigihank" not in t.lower()
    # Eesti CV.ee numbrid on valdkonna „Infotehnoloogia“ omad
    tr = _ala(h, "tooriistad")
    for pid in ("l-ryhmad", "l-nimetavad"):
        assert "Infotehnoloogia" in tr.split(f'id="{pid}"')[1].split("</section>")[0], pid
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


def test_tooriistade_muutus_igas_ruhmas_uks_allikas(sait):
    """Ring 17: „Mis tõuseb, mis langeb“. Iga rühm on ühest allikast ja oma skaalal; Stack Overflow 2026 jääb välja,
    sest küsimus muutus. Pealkiri ütleb, mis tõusis ja mis langes, ja arvutatakse andmetest."""
    tr = _ala(sait["analuusilaud.html"], "tooriistad")
    p = tr.split('id="l-muutus"')[1].split("</section>")[0]
    pais = re.findall(r'<p class="mt-h">.*?<small>([^<]+)</small></p>', p)
    assert pais == ["JetBrains", "GitHub", "npm", "Stack Overflow"]
    h3 = _tekst(re.search(r"<h3[^>]*>(.*?)</h3>", p, re.S).group(1))
    assert re.match(r"Tööriista \S.* kasutajate osa tööl tõusis \d+%-lt \d+%-le, tööriista .* oma langes \d+%-lt \d+%-le", h3), h3
    assert "2018 → 2025" in _tekst(p) and "2026 jääb välja" in p
    # iga rida: algus ja lõpp, lõpp on tõusu korral fookusvärvis
    for r in re.findall(r'<div class="mt-r">(.*?)</div>', p):
        assert r.count('class="mt-a"') == 1 and r.count('class="mt-b ') == 1, r


def test_tarkvaratood_turgudel_indeedist(sait):
    """Ring 17: Indeed Hiring Lab Job Postings Index (CC BY 4.0), kuus turgu, ühine telg, pealkiri arvutatakse andmetest."""
    import analuusilaud as al
    D, _ = al.indeed_tarkvara()
    tr = _ala(sait["analuusilaud.html"], "tooriistad")
    p = tr.split('id="l-turud"')[1].split("</section>")[0]
    assert p.count('<figure class="it-m">') == 6 and "CC BY 4.0" in p and "Indeed Hiring Lab" in p
    alla = [g for g in al.INDEED_RIIK if D[g]["tarkvara"][-1][1] < 100]
    h3 = _tekst(re.search(r"<h3[^>]*>(.*?)</h3>", p, re.S).group(1))
    assert h3.startswith("Tarkvaraarenduse kuulutusi on")
    assert ("välja arvatud" in h3) == (len(alla) < 6)
    # järjestus: madalaim tarkvaraarenduse indeks ees
    nimed = re.findall(r"<figcaption>([^<]+)</figcaption>", p)
    assert nimed == [al.INDEED_RIIK[g] for g in sorted(al.INDEED_RIIK, key=lambda g: D[g]["tarkvara"][-1][1])]
    assert "Näita andmetabelit" in p


def test_lae_indeed_tarkvara_kontrollib_sisendit(tmp_path):
    import datetime
    import lae_indeed_tarkvara as lit

    def agg(g, lopp="2026-11-13"):
        return ("date,jobcountry,indeed_job_postings_index_SA,indeed_job_postings_index_NSA,variable\n"
                f"2025-11-13,{g},100,100,total postings\n2026-11-01,{g},101,100,total postings\n{lopp},{g},104.5,100,total postings\n"
                f"{lopp},{g},90,90,new postings\n")

    def sek(g):
        return ("date,jobcountry,indeed_job_postings_index,variable,display_name\n"
                f"2025-11-13,{g},60,total postings,Software Development\n2026-11-01,{g},50,total postings,Software Development\n"
                f"2026-11-13,{g},48.1,total postings,Software Development\n2026-11-13,{g},150,total postings,Nursing\n")
    T = {(g, s): (agg(g) if s == "koik" else sek(g)) for g in lit.RIIGID for s in lit.SARJAD}
    S = lit.seis(T)
    de = [r for r in S if r["riik"] == "DE"]
    assert [(r["kuupaev"], r["sari"], r["indeks"]) for r in de] == [
        ("2025-11-13", "koik", 100.0), ("2026-11-01", "koik", 101.0), ("2026-11-13", "koik", 104.5),
        ("2025-11-13", "tarkvara", 60.0), ("2026-11-01", "tarkvara", 50.0), ("2026-11-13", "tarkvara", 48.1)]
    with pytest.raises(ValueError):
        lit.seis({k: v for k, v in T.items() if k != ("FR", "tarkvara")})
    with pytest.raises(ValueError):  # sarjad lõpevad eri päeval
        lit.seis({**T, ("US", "koik"): agg("US", "2026-11-14")})
    f = tmp_path / "x.csv"
    assert lit.uuenda(T, f, datetime.date(2026, 12, 2)) is True
    assert lit.uuenda(T, f, datetime.date(2026, 12, 3)) is False
