"""Ameti kaart töövooks (ring A1–A5, Kadri otsus 21.12.2026): kolm nuppu ja üks plokk korraga, „Mis praegu toimub?“
(kuulutused valdkonniti, uudiste arv), „Kuhu liikuda?“ (ESCO oskuste kattuvus), uudiste lehe valdkonnafilter ja plokk
„Kas IT-d tasub õppida?“ koos oma laadijaga. Testid ei käi võrgus.
"""
import csv
import datetime
import json
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))
sys.path.insert(0, str(JUUR / "sait2"))

import andmekiht  # noqa: E402
import ehita2  # noqa: E402
import kaart  # noqa: E402
import kasvavad  # noqa: E402
import lae_ikt_ope  # noqa: E402
import ametikaart  # noqa: E402
import liikuda as liikuda_leht  # noqa: E402
import register  # noqa: E402

TANA = datetime.date(2026, 12, 21)


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="module")
def ehitatud(tmp_path_factory, A):
    v, N = ehita2.ehita(tmp_path_factory.mktemp("kaart"), tana=TANA, A=A)
    return v, N, {f.name: f.read_text(encoding="utf-8") for f in v.glob("*.html")}


def _jaotis(s, id_):
    m = re.search(rf'<section class="(?:uus )?jaotis" id="{id_}".*?</section>', s, re.S)
    assert m, id_
    return m.group(0)


def _tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


# ---------------------------------------------------------------- A1: kolm nuppu, üks plokk korraga

def test_kaardil_on_kolm_nuppu_ja_iga_nupp_avab_oma_ploki(ehitatud):
    _, _, lehed = ehitatud
    for leht in ("too.html",):
        sec = _jaotis(lehed[leht], "minu-amet")
        k = sec[sec.index('id="ma-kaart"'):sec.index("</article>")]
        nupud = re.findall(r'<button type="button" class="ma-n" data-p="(\w+)" aria-expanded="false" aria-controls="([\w-]+)">([^<]+)</button>', k)
        assert [(p, t) for p, _, t in nupud] == list(ametikaart.KAARDI_PLOKID), leht
        for p, paneel, _ in nupud:
            assert paneel == f"ma-p-{p}" and re.search(rf'<div class="ma-paneel" id="{paneel}"[^>]* hidden', k), (leht, p)
        # kaart on jooniste all (valik ei lükka midagi allapoole) ja otsingu all on rida, mis kaardini viib
        assert sec.index('class="ma-yla"') < sec.index('id="ma-kaart"') and sec.index('id="ma-alla" hidden') < sec.index('class="ma-vastus"')
        assert "Signaal, mitte statistika." in k and "see seos on seire oma" in k
        assert "Aste ei ütle, kui palju tehisaru selles töös kasutatakse" in k


def test_otsingu_vastus_tuleb_otsingu_alla_ja_esimene_plokk_on_lahti(ehitatud):
    """23.12.2026: otsingust valides oli kaart 1240 px allpool ja plokk kinni; vastuseni läks kolm klõpsu ja kerimine."""
    v, _, _ = ehitatud
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "getElementById('ma-koht')" in js or "$('ma-koht')" in js
    assert "avaPlokk(plokk || 'oppida', true)" in js


def test_aadress_hoiab_ametit_ja_plokki_ning_tagasi_nupp_tootab(ehitatud):
    v, _, _ = ehitatud
    js = (v / "v2.js").read_text(encoding="utf-8")
    i = js.index("(function minuAmet()")
    ma = js[i:js.index("\n(function", i + 10)]
    assert "history.pushState(null, '', h)" in ma and "window.addEventListener('popstate'" in ma
    assert "var PLOKID = ['oppida', 'praegu', 'liikuda']" in ma
    # tühi aadress sulgeb kaardi, muu ankur (#koondamised) jätab selle alles
    assert "if (!location.hash && !kaart.hidden) { sulgeKaart(); sis.value = ''; }" in ma
    # naabri klõps hoiab ploki lahti ja viib fookuse uue ameti nimele
    assert "var pk = document.getElementById('ma-nimi'); if (pk.focus) pk.focus({ preventScroll: true });" in ma


def test_a5_tase_annab_esimesena_valdkonnad_ja_pealkiri_utleb_avatuma_osa(ehitatud):
    v, _, _ = ehitatud
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "valdkonnadEes" in js and "Vali oma valdkond:" in js and "Või vali ametinimetus:" in js
    assert "'Sinu ametist avatumates ametites töötab ' + nf(yle, 0) + '% Eesti palgatöötajatest.'" in js
    assert "Tehisaru ja andmetega seotud oskused on loendis ees." in js


def test_tehisaru_ja_andmeoskused_on_loendis_ees():
    O, _ = ametikaart.oskused_saidile()
    S = O["s"]
    assert ametikaart.ta_oskus("andmeanalüüs") and ametikaart.ta_oskus("tehisintellekti põhimõtted") and not ametikaart.ta_oskus("projektijuhtimine")
    assert all((len(s) == 3) == ametikaart.ta_oskus(s[0]) for s in S)
    margitud = 0
    for loendid in list(O["a"]) + [g[:2] for g in O["g"].values()]:
        for ii in loendid:
            lipud = [len(S[i]) == 3 for i in ii]
            assert lipud == sorted(lipud, reverse=True)  # märgitud oskused enne teisi
            margitud += any(lipud)
    assert margitud > 50


# ---------------------------------------------------------------- A2: mis praegu toimub

def _rida(paevi, it=(200, 200), vaike=(8, 8), kokku=(5000, 5000), algus=datetime.date(2026, 11, 1)):
    """Kahe portaali päevarida: esimesel poolel esimene arv, viimasel nädalal teine."""
    read = []
    for i in range(paevi):
        d = (algus + datetime.timedelta(days=i)).isoformat()
        uus = i >= paevi - 7
        for portaal, v, (a, b) in (("CV.ee", "Infotehnoloogia", it), ("CV Keskus", "Infotehnoloogia", it),
                                    ("CV.ee", "Kultuur / meelelahutus", vaike), ("CV.ee", "KOKKU", kokku)):
            read.append({"kuupaev": d, "portaal": portaal, "valdkond": v, "arv": str(b if uus else a)})
    return read


def test_kuulutuste_lause_utleb_ainult_suuna_kuni_rida_on_kolm_kuud_pikk():
    K = kaart.kuulutused_valdkonniti(read=_rida(45, it=(200, 150)))
    it = K["valdkonnad"]["Infotehnoloogia"]["k"]
    assert "<b>150 kuulutust</b>" in it and "Nelja nädalaga on neid jäänud vähemaks." in it and "%" not in it
    assert "CV Keskuse samas valdkonnas on neid jäänud vähemaks." in it and "kokku on nende arv jäänud umbes samaks" in it
    # väike valdkond: suunda ei öelda
    assert "Kuulutusi on nii vähe, et muutuse suunda ei saa öelda." in K["valdkonnad"]["Kultuur / meelelahutus"]["k"]
    # kolm kuud pikk rida: protsent tuleb juurde
    pikk = kaart.kuulutused_valdkonniti(read=_rida(100, it=(200, 150)))["valdkonnad"]["Infotehnoloogia"]["k"]
    assert "Nelja nädalaga on neid jäänud vähemaks (muutus −25%)." in pikk
    # sama arv: „umbes samaks“ ja protsenti ei ole ka pika rea korral
    sama = kaart.kuulutused_valdkonniti(read=_rida(100))["valdkonnad"]["Infotehnoloogia"]["k"]
    assert "on nende arv jäänud umbes samaks." in sama and "muutus" not in sama
    # liiga lühike rida: kaart ei näita midagi, ehitus ei kuku
    assert kaart.kuulutused_valdkonniti(read=_rida(10)) == {"seis": "", "valdkonnad": {}}


def test_igal_ametil_on_cv_valdkond_ja_valdkond_on_portaalis_olemas():
    import minu_amet as M
    aknad = kasvavad.portaalide_aknad()
    assert aknad is not None
    olemas = {v for (p, v) in aknad[0] if p == kaart.PORTAAL}
    for a in M.ametid():
        assert kaart.cv_valdkond(a["kood"]) in olemas, a["kood"]
    assert kaart.cv_valdkond("2512") == "Infotehnoloogia"


def test_uudise_valdkond_tuleb_sektorist():
    assert kaart.uudise_alad({"sektor": "IKT"}) == ["it"]
    assert kaart.uudise_alad({"sektor": "pangandus ja kindlustus"}) == ["finants"]
    assert "oigus" in kaart.uudise_alad({"sektor": "avalik sektor"})
    assert kaart.uudise_alad({"sektor": "tööturg"}) == [] and kaart.uudise_alad({}) == []
    assert kaart.uudise_alad({"sektor": "kapital"}) == []  # „it“ peab olema terve sõna, mitte sõna osa
    uu = [{"kuupaev": "2026-12-20", "sektor": "IKT"}, {"kuupaev": "2026-11-21", "sektor": "IKT"},
          {"kuupaev": "2026-11-22", "sektor": "tarkvara"}, {"kuupaev": "2026-12-22", "sektor": "IKT"}]
    arv = kaart.uudiste_arv(uu, TANA)
    assert arv["it"] == 2 and arv["finants"] == 0  # 30 päeva: 21.11 jääb välja, homne ka


def test_kaardi_uudiste_arv_on_sama_mis_uudiste_lehe_filtri_real(ehitatud):
    v, _, lehed = ehitatud
    P = json.loads((v / "oskused.json").read_text(encoding="utf-8"))["p"]
    u = lehed["uudised.html"]
    read = dict(re.findall(r'<p class="u-ala" data-ala="(\w+)" hidden>(.*?)</p>', u, re.S))
    assert read and u.index('class="u-filter"') < u.index('class="u-ala"')
    for t, (nimi, n) in P["u"].items():
        if n is None:  # tööliigil ei ole uudiste valdkonda
            assert t not in read
            continue
        # valdkonna arv loeb vaikimisi loendi ridu; arhiivi ja tausta read on rea lõpus eraldi arvuna
        koik = len(re.findall(rf'<li[^>]* data-ala="[^"]*\b{t}\b[^"]*"(?! data-tase=)', u))
        if not koik:
            assert n == 0 and t not in read
            continue
        tekst = _tekst(read[t])
        assert f"Valdkond „{nimi}“" in tekst and re.search(rf"{koik} uudis(t)? ?,", tekst), t
        assert f"neist {n} viimase {P['paevi']} päeva jooksul" in tekst, (t, tekst)
        assert "Näita kõiki uudiseid" in tekst
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "h.match(/^ala-([a-z]+)(?:\\/([a-z]+))?$/)" in js and '<a href="uudised.html#ala-\' + t' in js


def test_kaardi_andmed_on_failis_oskused_json(ehitatud):
    v, _, _ = ehitatud
    import minu_amet as M
    O = json.loads((v / "oskused.json").read_text(encoding="utf-8"))
    koodid = {a["kood"] for a in M.ametid()}
    P = O["p"]
    assert set(P["a"]) == koodid == set(P["ua"]) and all(-1 <= i < len(P["v"]) for i in P["a"].values())
    assert P["paevi"] == kaart.UUDISTE_PAEVI and P["tana"] == "21.12.2026" and P["seis"]
    assert all(len(r) == 3 and "CV.ee valdkonnas" in r[1] for r in P["v"])
    assert all(t in P["u"] for t in P["ua"].values())
    assert re.fullmatch(r"\d{4}–\d{4}", O["hp"]) and all(len(x) == 2 for x in O["h"].values())
    assert (v / "oskused.json").stat().st_size < 700_000  # laetakse alles kaardi avamisel, aga telefonis peab see olema kiire


# ---------------------------------------------------------------- A3: kuhu liikuda

def test_sarnased_ametid_on_teised_ametid_ja_suurim_kattuvus_on_ees(ehitatud):
    v, _, lehed = ehitatud
    import minu_amet as M
    O = json.loads((v / "oskused.json").read_text(encoding="utf-8"))
    koodid = {a["kood"] for a in M.ametid()}
    assert len(O["l"]) > 150
    for k, naabrid in O["l"].items():
        assert k in koodid and 1 <= len(naabrid) <= kaart.SARNASEID
        assert all(k2 in koodid and k2 != k for k2, _ in naabrid)
        pr_ = [p for _, p in naabrid]
        assert pr_ == sorted(pr_, reverse=True) and pr_[-1] >= round(kaart.MIN_KATTUVUS * 100)
    # tarkvaraarendaja naabrid on teised IT-ametid
    assert O["l"]["2512"] and all(k2.startswith(("25", "35", "13")) for k2, _ in O["l"]["2512"][:3])
    # plokk ütleb, et see on seire arvutus, ja ei luba lihtsat üleminekut
    k = _jaotis(lehed["too.html"], "minu-amet")
    liikuda = k[k.index('id="ma-p-liikuda"'):k.index('class="ma-kasutus"')]
    assert "Kuidas see on arvutatud?" in liikuda and "Seire arvutus ESCO põhioskustest" in _tekst(liikuda)
    assert "Seda, kas üleminek on lihtne või kas seal on vabu töökohti." in liikuda
    assert 'href="liikuda.html#ametid"' in liikuda


def test_kattuvus_on_kaalutud_ja_juhuslik_uhisosa_jaab_valja():
    esco = {"ametid": [[["a"], "1111", list(range(10))], [["b"], "2222", list(range(10))],
                       [["c"], "3333", [0, 1, 2, 3, 20, 21, 22, 23, 24, 25]], [["d"], "4444", [50, 51, 52, 53, 54, 55]]]}
    L = kaart.sarnased_ametid(esco, {"1111", "2222", "3333", "4444"})
    assert L["1111"][0] == ["2222", 100]
    assert "3333" not in [k for k, _ in L["1111"]]  # ainult neli ühist oskust: alla MIN_YHISEID
    assert "4444" not in L


# ---------------------------------------------------------------- A4: kas IT-d tasub õppida (3. ringist: lehel „Kuhu liikuda?“)

def test_it_plokk_on_lehel_kuhu_liikuda_ja_teised_numbrid_on_viited(ehitatud):
    _, N, lehed = ehitatud
    lp = N["ikt-lopetajad"]
    assert (lp.kodu, lp.ankur, lp.liik) == ("liikuda.html", "it", "statistika") and lp.allikas == "Statistikaamet, HT301"
    sec = _jaotis(lehed["liikuda.html"], "it")
    assert '<span class="q">Kas IT-sse tasub liikuda?</span>' in sec
    # töökohtade ja lõpetajate arv elavad siin; mujal elav number on lause ja link koju, mitte uus kast
    assert 'data-nr="ikt-lopetajad"' in sec and 'data-nr="ikt-spetsialistid"' in sec and 'data-nr="ikt-tool"' not in sec
    n = N["ikt-tool"]
    m = re.search(rf'<a class="viide" href="{n.kodu}#{n.ankur}" data-viide="ikt-tool">([^<]+)</a>', sec)
    assert m and n.tekst in m.group(1)
    t = _tekst(sec)
    assert "Mida see ei näita. Seda, kas algajaid võetakse tööle." in t
    assert 'href="suund.html#arendajale"' in sec and "CV.ee valdkonnas „Infotehnoloogia“" in t and "Signaal, mitte statistika" in t
    # plokk ei anna soovitust ega arvamust
    assert not re.search(r"soovita|peaks|tasub (kindlasti|siiski)|ei tasu|parem on", t.split("Kas IT-sse tasub liikuda?", 1)[1], re.I)
    # teistelt lehtedelt viib siia link
    assert 'href="liikuda.html#it"' in _jaotis(lehed["suund.html"], "arendajale") and 'href="liikuda.html#it"' in _jaotis(lehed["too.html"], "minu-amet")
    assert all('id="it"' not in lehed[x] for x in ("too.html", "suund.html"))  # üks vastus, üks koht


def test_it_ploki_arvud_tulevad_failist_ja_kahte_allikat_ei_segata(ehitatud):
    _, N, lehed = ehitatud
    with open(register.SISU / "ikt-ope.csv", encoding="utf-8") as f:
        read = list(csv.DictReader(f))
    lop = {int(r["aasta"]): int(r["vaartus"]) for r in read if (r["naitaja"], r["ryhm"], r["tase"]) == ("lopetajad", "ikt", "kokku")}
    y = max(lop)
    lp = N["ikt-lopetajad"]
    assert lp.vaartus == lop[y] and lp.periood == f"{y - 1}/{y}. õppeaasta" and f"aasta varem {lop[y - 1]}" in lp.vordlus
    assert lp.uuendatud == andmekiht.stat_lehe_kp("HT301")
    sec = _jaotis(lehed["liikuda.html"], "it")
    det = sec[sec.index("<details>"):]
    t = _tekst(det)
    # Eurostati vanuserühmad on ainult klõpsu taga, oma tabelis, ja lause ütleb, et neid ei võrrelda TT2109 arvuga
    assert "Eurostati järgi" not in _tekst(sec[:sec.index("<details>")]) and "isoc_sks_itspa" in det
    assert "seepärast ei võrrelda neid arve" in t and "See ei näita värbamist" in t
    es = {(r["ryhm"], int(r["aasta"])): float(r["vaartus"]) for r in read if r["naitaja"] == "hoivatud"}
    e1 = max(a for _, a in es)
    for ryhm in ("Y15-34", "Y35-74"):
        assert register.tuhat(es[(ryhm, e1)]) in det
    # õppetasemed annavad kokku lõpetajate arvu
    tasemed = [int(r["vaartus"]) for r in read if (r["naitaja"], r["ryhm"], r["aasta"]) == ("lopetajad", "ikt", str(y)) and r["tase"] != "kokku"]
    assert sum(tasemed) == lop[y]
    assert "alates 2023/2024. õppeaastast loetakse vastuvõetuks ka need, kes ei alusta esimeselt kursuselt" in t


def test_it_ploki_pealkiri_ei_vaida_rekordit_kui_uusim_aasta_ei_ole_suurim(A, ehitatud):
    """Kaks seisu: praegu on uusim aasta rea suurim; kui järgmine aasta on väiksem, jääb rekordi lause pealkirjast ära."""
    _, N, _ = ehitatud
    O = kasvavad.oskused(A)
    praegu = liikuda_leht.it_liikuda(A, N, O)
    lp = N["ikt-lopetajad"]
    lop = lp.lisa["ope"]["lopetajad"]
    y = max(lop)
    assert lop[y] == max(lop.values()) and f"viimase {len(lop)} aasta suurim." in praegu
    import copy
    N2 = dict(N)
    N2["ikt-lopetajad"] = copy.deepcopy(lp)
    N2["ikt-lopetajad"].lisa["ope"]["lopetajad"][y - 1] = lop[y] + 50
    teine = liikuda_leht.it_liikuda(A, N2, O)
    assert "aasta suurim" not in teine
    # kui õppetasemete rida puudub, jääb lause ära ja ehitus ei kuku
    N2["ikt-lopetajad"].lisa["ope"]["tasemed"] = None
    assert "bakalaureuseõppest" not in liikuda_leht.it_liikuda(A, N2, O)


def test_oska_arvud_on_lehel_ainult_siis_kui_uudiste_kirjes_on_samad_arvud(A):
    u = next(x for x in A["uudised"] if x.get("url") == liikuda_leht.OSKA_IKT_URL)
    assert u.get("kontrollitud") is True
    taies = liikuda_leht.oska_ikt(A["uudised"])
    assert "23,5%" in taies and "ligi 48%" in taies and "7,7%" in taies and "seire ei ole neid algandmetest kontrollinud" in taies
    for muudetud in ([], [dict(u, arv_tekst="alla 25-aastaste hõive IKT-ametites −21,0%")], [dict(u, kontrollitud=False)]):
        rida = liikuda_leht.oska_ikt(muudetud)
        assert "%" not in rida and liikuda_leht.OSKA_IKT_URL in rida and rida.startswith("<li>")


# ---------------------------------------------------------------- A4 laadija (sait/lae_ikt_ope.py)

def _sa_vastus(aastad=range(2019, 2026), auk=None):
    """Statistikaameti json-stat2: väärtused loendina, viimane mõõde muutub kõige kiiremini."""
    mood = {"Näitaja": list(lae_ikt_ope.NAITAJAD), "Õppevaldkond/õppesuund": list(lae_ikt_ope.RYHMAD),
            "Vaatlusperiood": [str(a) for a in aastad if a != auk], "Õppetase": list(lae_ikt_ope.TASEMED)}
    suurus = [len(x) for x in mood.values()]
    n = 1
    for s in suurus:
        n *= s
    return {"id": list(mood), "size": suurus, "value": [100 + i for i in range(n)],
            "dimension": {k: {"category": {"index": {c: i for i, c in enumerate(v)}}} for k, v in mood.items()}}


def _es_vastus(viimane_noor=True):
    aastad = [str(a) for a in range(2019, 2026)]
    v = {str(i): 10.0 + i for i in range(2 * len(aastad))}
    if not viimane_noor:
        del v[str(len(aastad) - 1)]
    return {"updated": "2026-04-17T23:00:00+0200", "id": ["freq", "unit", "age", "geo", "time"], "size": [1, 1, 2, 1, len(aastad)],
            "value": v, "status": {"2": "e", "9": "b"},
            "dimension": {"freq": {"category": {"index": {"A": 0}}}, "unit": {"category": {"index": {"THS_PER": 0}}},
                          "age": {"category": {"index": {"Y15-34": 0, "Y35-74": 1}}}, "geo": {"category": {"index": {"EE": 0}}},
                          "time": {"category": {"index": {a: i for i, a in enumerate(aastad)}}}}}


def test_laadija_loeb_molema_allika_vastuse():
    sa = lae_ikt_ope.sa_read(_sa_vastus())
    assert len(sa) == 3 * 2 * 6 * 7
    assert ("lopetajad", "ikt", "kokku", 2025) in {r[:4] for r in sa} and all(isinstance(r[4], int) for r in sa)
    q = {x["code"]: x["selection"]["values"] for x in lae_ikt_ope.sa_paring()["query"]}
    assert q["Õppevaldkond/õppesuund"] == ["F06", "TOTAL"] and q["Sugu"] == ["T"] and q["Emakeel"] == ["TOTAL"]
    with pytest.raises(ValueError):
        lae_ikt_ope.sa_read(_sa_vastus(auk=2022))
    with pytest.raises(ValueError):
        lae_ikt_ope.sa_read(_sa_vastus(aastad=range(2023, 2026)))
    es = lae_ikt_ope.es_read(_es_vastus())
    assert len(es) == 14 and es[2] == ("hoivatud", "Y15-34", "", 2021, 12.0, "e") and es[9][5] == "b"
    with pytest.raises(ValueError):
        lae_ikt_ope.es_read(_es_vastus(viimane_noor=False))  # rühmade uusim aasta peab olema sama
    assert lae_ikt_ope.es_kuupaev(_es_vastus()) == "2026-04-17"
    assert lae_ikt_ope.sa_kuupaev([{"id": "HT301.px", "updated": "2026-07-02T14:48:30"}]) == "2026-07-02"
    with pytest.raises(ValueError):
        lae_ikt_ope.sa_kuupaev([{"id": "HT30.px", "updated": "2026-07-02T14:48:30"}])


def test_laadija_muudab_faili_ainult_siis_kui_allika_arvud_muutusid():
    sa, es = lae_ikt_ope.sa_read(_sa_vastus()), lae_ikt_ope.es_read(_es_vastus())
    SA, ES = ("Statistikaamet", "HT301"), ("Eurostat", "isoc_sks_itspa")
    esimene = lae_ikt_ope.uus_seis([], {SA: (sa, "2026-07-02"), ES: (es, "2026-04-17")})
    assert len(esimene) == len(sa) + len(es) and set(esimene[0]) == set(lae_ikt_ope.VALJAD)
    vanad = [{k: str(v) for k, v in r.items()} for r in esimene]
    assert lae_ikt_ope.uus_seis(vanad, {SA: (sa, "2027-03-31"), ES: (es, "2027-04-20")}) is None  # samad arvud: kuupäev jääb
    assert lae_ikt_ope.uus_seis(vanad, {}) is None  # kumbki päring ei õnnestunud: fail jääb
    n, g, t, y, v_, m = es[-1]
    uus = lae_ikt_ope.uus_seis(vanad, {ES: (es[:-1] + [(n, g, t, y, v_ + 0.4, m)], "2027-04-20")})
    assert {r["uuendatud"] for r in uus if r["allikas"] == "Eurostat"} == {"2027-04-20"}
    assert {r["uuendatud"] for r in uus if r["allikas"] == "Statistikaamet"} == {"2026-07-02"}  # teise allika read jäävad


def test_repo_failis_on_molemad_allikad_ja_laadija_on_igapaevases_toovoos():
    with open(lae_ikt_ope.FAIL, encoding="utf-8") as f:
        read = list(csv.DictReader(f))
    assert {(r["allikas"], r["tabel"]) for r in read} == {("Statistikaamet", "HT301"), ("Eurostat", "isoc_sks_itspa")}
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["uuendatud"]) for r in read)
    ope = register.ikt_ope()
    assert max(ope["noored"]) == max(ope["vanemad"]) and len(ope["lopetajad"]) >= lae_ikt_ope.MIN_AASTAID
    assert ope["tasemed"] and round(sum(ope["tasemed"].values())) == round(ope["lopetajad"][max(ope["lopetajad"])])
    yml = (JUUR.parent / ".github" / "workflows" / "sait-andmed.yml").read_text(encoding="utf-8")
    assert 'python sait/lae_ikt_ope.py || echo "HOIATUS' in yml and "tehisaru-seire/sait/sisu/ikt-ope.csv" in yml
