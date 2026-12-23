"""Mis tööd kasvavad ja mis oskusi kuulutused küsivad (Kadri 30.11.2026).

Kontrollib viit asja: laadijad loevad allikat õigesti ega kirjuta vana rida üle; „selge muutus“ ja „ühe aasta hüpe“
tulevad reeglist, mitte silmast; portaalide hinnang tuleb samast täisprotsendist, mida lugeja näeb; oskuste plokk on
olemas ainult siis, kui koguja on oskused lugenud; osakaalu lugeja ja jagaja on samast hulgast (loetava tekstiga kuulutused).
"""
import copy
import csv
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(JUUR / "sait"))
import andmekiht  # noqa: E402
import avaleht_tehniline as at  # noqa: E402
import kasvavad as kv  # noqa: E402
import lae_ametid  # noqa: E402
import lae_valdkonnad  # noqa: E402
import toovahendid as tv  # noqa: E402
import voimalus  # noqa: E402
from komponendid import AndmeViga, pr  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_kasvavad", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

SAMAS, TEINE = voimalus.F_SAMAS, voimalus.F_TEINE


def tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h).replace(" ", " "))


def arv(n):
    return kv._arvt(n).replace("\u00a0", " ")


def _jaotis(h, hid):
    return re.search(rf'<section[^>]*id="{hid}".*?</section>', h, re.S).group(0)


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


def _oskustega(A):
    """Andmed sellisel kujul, nagu uus koguja need kirjutab (tooelu-seire/uuendus/ai_tood.py, 30.11.2026)."""
    B = copy.deepcopy(A)
    K = B["ai_kuulutused"]
    kokku = K["kuulutusi_kokku"]
    loetav = kokku - 100
    K["tekstiga_kokku"] = loetav
    for g in K["ruhmad"].values():
        g["tekstiga"] = g["arv"]
    osk = lambda *rr: [{"nimi": n, "ruhm": r, "kuulutusi": k, "tooandjaid": t} for n, r, k, t in rr]  # noqa: E731
    K["oskused"] = {
        "kuupaev": K["uuendatud"][:10], "kuulutusi": kokku, "loetavaid": loetav, "tooandjaid": 150, "valdkonna_miinimum": 25,
        "oskused": osk(("Inglise keel", "keeled", 300, 90), ("Juhiluba", "muu", 200, 30), ("Keevitus", "tehnika", 90, 2), ("Tehisaru", "tehisaru", 120, 30),
                       ("Excel", "andmed", 60, 25), ("SQL", "andmed", 50, 15), ("Python", "andmed", 40, 9), ("Figma", "disain ja turundus", 0, 0)),
        "valdkonniti": [
            {"nimi": "Infotehnoloogia", "kuulutusi": 200, "loetavaid": 130, "tooandjaid": 36,
             "oskused": osk(("Inglise keel", "keeled", 70, 20), ("Tehisaru", "tehisaru", 80, 21), ("SQL", "andmed", 40, 12), ("Python", "andmed", 35, 9))},
            {"nimi": "Teenindus", "kuulutusi": 600, "loetavaid": 500, "tooandjaid": 31,
             "oskused": osk(("Vene keel", "keeled", 58, 10), ("Keevitus", "tehnika", 30, 2), ("Excel", "andmed", 12, 4))}],
        "ajalugu": [{"kuupaev": K["uuendatud"][:10], "kuulutusi": kokku, "loetavaid": loetav}],
    }
    T = K["it_toovahendid"]
    T.update(it_loetavaid=T["it_kuulutusi"] - 10, it_loetavate_tooandjaid=T["it_tooandjaid"] - 5,
             # Sama reegliga koguja (ai_reegel 3) annab IT tehisaru arvuks sama arvu mis oskuste rida (80, vt üleval); muidu
             # peatab kooskõla kontroll ehituse päeval, mil päris faili kuupäevad klapivad (sisu_maini.sh 15.12.2026)
             ai_mainib_loetav={"kuulutusi": 80, "tooandjaid": T["ai_mainib"]["tooandjaid"] - 1},
             ai_toovahend_nimega_loetav=dict(T["ai_toovahend_nimega"]))
    for k in T.get("kuulutused", []):
        k["loetav"] = True
    return B


@pytest.fixture(scope="module")
def sait(A, tmp_path_factory):
    kaust = tmp_path_factory.mktemp("kasvavad")
    return {f: (kaust / f).read_text(encoding="utf-8") for f in ehita.ehita(kaust, A)}


@pytest.fixture(scope="module")
def sait_oskustega(A, tmp_path_factory):
    kaust = tmp_path_factory.mktemp("kasvavad-oskused")
    return {f: (kaust / f).read_text(encoding="utf-8") for f in ehita.ehita(kaust, _oskustega(A))}


# ------------------------------------------------------------------ laadijad

def _jsonstat(koodid, aastad, vaartus):
    return {"id": ["Näitaja", "Ametiala", "Vaatlusperiood"], "size": [1, len(koodid), len(aastad)],
            "dimension": {"Ametiala": {"category": {"index": {k: i for i, k in enumerate(koodid)}, "label": {k: f"Rühm {k}" for k in koodid}}},
                          "Vaatlusperiood": {"category": {"index": {str(y): j for j, y in enumerate(aastad)}}}},
            "value": [vaartus(k, y) for k in koodid for y in aastad]}


def test_ametite_laadija_votab_ainult_kahekohalised_ryhmad():
    koodid = ["TOTAL", "OC2", "OC95_96"] + [f"OC{n}" for n in range(11, 45)] + ["OC0"]
    aastad = [2014, 2015, 2016]
    read = lae_ametid.read_vastusest(_jsonstat(koodid, aastad, lambda k, y: None if k == "OC44" else (None if (k, y) == ("OC11", 2015) else 10.5)))
    ryhmad = {r[0] for r in read}
    assert "OC95_96" in ryhmad and "OC11" in ryhmad
    assert not ryhmad & {"TOTAL", "OC2", "OC0", "OC44"}  # pearühm, kogusumma ja rühm, mida pole üheski aastas avaldatud
    assert {r[2] for r in read} == {2015, 2016}  # aastad enne algust jäävad välja
    assert ("OC11", "Rühm OC11", 2015, None) in read  # avaldamata lahter jääb tühjaks, seda ei tuletata
    with pytest.raises(ValueError):
        lae_ametid.read_vastusest(_jsonstat(["OC11", "OC12"], aastad, lambda k, y: 1.0))
    d = _jsonstat(koodid, aastad, lambda k, y: 1.0)
    d["id"] = ["Ametiala", "Näitaja", "Vaatlusperiood"]
    with pytest.raises(ValueError):
        lae_ametid.read_vastusest(d)


def test_ametite_fail_on_statistikaameti_tabelist():
    read = kv._csv("ee-hoive-ametid-aastad.csv")
    assert set(read[0]) == set(lae_ametid.VALJAD)
    assert len({r["isco"] for r in read}) >= 30 and {r["uuendatud"] for r in read} == {read[0]["uuendatud"]}
    assert all(re.fullmatch(r"OC\d\d(_\d\d)?", r["isco"]) for r in read)


def test_portaalide_aegrida_ei_kirjuta_vana_paeva_yle():
    j = {"portaalid": [
        {"portaal": "CV.ee", "kontrollitud": "2026-12-01", "kuulutusi_kokku": 100, "ametivaldkond": [{"nimi": "Müük", "arv": 7}, {"nimi": "", "arv": 1}, "katki"]},
        {"portaal": "Kontrollimata", "kuulutusi_kokku": 5, "ametivaldkond": [{"nimi": "Müük", "arv": 1}]}]}
    uued = lae_valdkonnad.tanased_read(j)
    assert uued == [("2026-12-01", "CV.ee", "KOKKU", 100), ("2026-12-01", "CV.ee", "Müük", 7)]
    vanad = [("2026-11-30", "CV.ee", "Müük", 5)]
    read, n = lae_valdkonnad.lisa(vanad, uued)
    assert n == 2 and vanad[0] in read
    read2, n2 = lae_valdkonnad.lisa(read, [("2026-12-01", "CV.ee", "Müük", 999)])
    assert n2 == 0 and read2 == read  # sama päeva ja portaali rida teist korda ei lisata ega muudeta


def test_portaalide_fail_on_paevade_kaupa():
    with open(kv.SISU / "toopakkumised-valdkonnad.csv", encoding="utf-8", newline="") as f:
        read = list(csv.DictReader(f))
    assert set(read[0]) == set(lae_valdkonnad.VALJAD)
    voti = [(r["kuupaev"], r["portaal"], r["valdkond"]) for r in read]
    assert len(voti) == len(set(voti))
    assert all(re.fullmatch(r"\d{4}-\d\d-\d\d", r["kuupaev"]) and int(r["arv"]) >= 0 for r in read)


# ------------------------------------------------------------------ ametirühmad: reegel

def _ryhmad(monkeypatch, erilised, alus=2022, uusim=2025):
    """30 tavalist rühma (muutuseta) ja testi enda rühmad; rida = {aasta: tuhat}."""
    read = []
    koik = {f"OC{n}": {y: 20.0 for y in range(alus, uusim + 1)} for n in range(40, 70)}
    koik.update(erilised)
    for k, rida in koik.items():
        for y, v in rida.items():
            read.append({"isco": k, "nimi": f"Rühm {k}", "aasta": str(y), "tuhat": "" if v is None else str(v), "uuendatud": "2026-02-11"})
    monkeypatch.setattr(kv, "_csv", lambda nimi: read)
    monkeypatch.setattr(kv, "avatus", lambda: {"11": [80, 100], "12": [10, 100]})
    return {r["isco"]: r for r in kv.ametiryhmad()["read"]}, kv.ametiryhmad()


def test_selge_muutus_vajab_nii_inimesi_kui_protsenti(monkeypatch):
    R, _ = _ryhmad(monkeypatch, {
        "OC11": {2022: 10.0, 2023: 11.0, 2024: 12.0, 2025: 13.0},    # +3,0 tuhat, +30%: selge
        "OC12": {2022: 100.0, 2023: 101, 2024: 103, 2025: 105.0},    # +5,0 tuhat, aga +5%: väike
        "OC13": {2022: 5.0, 2023: 5.5, 2024: 6.0, 2025: 6.5},        # +30%, aga 1,5 tuhat: väike
        "OC14": {2022: 30.0, 2023: 29.0, 2024: 27.0, 2025: 25.0},    # −5,0 tuhat, −17%: selge langus
        "OC15": {2022: 10.0, 2023: 10.1, 2024: 10.2, 2025: 13.0},    # +3,0, aga 2,8 tuli viimase aastaga: hüpe
    })
    assert (R["OC11"]["selge"], R["OC11"]["hype"]) == (True, False) and kv._hinnang(R["OC11"]) == "kasv"
    assert not R["OC12"]["selge"] and not R["OC13"]["selge"] and kv._hinnang(R["OC12"]) == "väike muutus"
    assert R["OC14"]["selge"] and kv._hinnang(R["OC14"]) == "langus"
    assert R["OC15"]["hype"] and kv._hinnang(R["OC15"]) == "kasv, ühe aastaga"
    assert R["OC11"]["avatud"] == 80 and R["OC13"]["avatud"] is None


def test_viigi_korral_on_suurem_ryhm_ees_ja_avaldamata_lahter_jaab_valja(monkeypatch):
    _, R = _ryhmad(monkeypatch, {
        "OC11": {2022: 3.4, 2023: 4.5, 2024: 5.7, 2025: 6.94},      # +3,54 → näidatakse +3,5
        "OC12": {2022: 17.5, 2023: 18.6, 2024: 19.8, 2025: 20.96},  # +3,46 → näidatakse +3,5; suurem rühm
        "OC13": {2022: 10.0, 2023: 12.0, 2024: 14.0, 2025: 16.0},
        "OC14": {2022: None, 2023: 3.0, 2024: 3.0, 2025: 9.0},
    })
    assert [r["isco"] for r in R["read"][:3]] == ["OC13", "OC12", "OC11"]
    assert R["puudu"] == ["Rühm OC14"] and "OC14" not in {r["isco"] for r in R["read"]}
    V = kv.kasvavad_vastus(R)
    assert V["lause"].startswith("Suurim kasv: rühm OC13, rühm OC12 ning rühm OC11.")
    # avatud rühmadest (OC11: 80% avatud ametites) on selge püsiv kasv olemas
    assert "Tehisarule avatud rühmadest on selge kasv: rühm OC11" in V["lause"]


def test_liiga_luhike_aegrida_peatab_ehituse(monkeypatch):
    with pytest.raises(AndmeViga):
        _ryhmad(monkeypatch, {}, alus=2022, uusim=2023)


def test_alla_kolme_pysiva_kasvu_peatab_ehituse(monkeypatch):
    _, R = _ryhmad(monkeypatch, {"OC11": {2022: 10.0, 2023: 11.0, 2024: 12.0, 2025: 13.0}})
    with pytest.raises(AndmeViga):
        kv.kasvavad_vastus(R)


def test_ryhma_nimi_lause_sees():
    assert kv._nimi({"nimi": "Ehitustöölised, v.a elektrikud"}) == "ehitustöölised (v.a elektrikud)"
    assert kv._nimi({"nimi": "IKT tippspetsialistid"}) == "IKT tippspetsialistid"
    assert kv._tuh(6.5) == "+6,5 tuhat" and kv._tuh(-2.25).startswith("−")


# ------------------------------------------------------------------ ametirühmad: leht

def test_kasvavate_plokk_on_suuna_lehel_ja_numbrid_tulevad_failist(sait):
    R = kv.ametiryhmad()
    V = kv.kasvavad_vastus(R)
    h = sait[TEINE]
    k = _jaotis(h, "kasvavad")
    t = tekst(k)
    assert V["lause"] in t
    for r in R["read"]:  # tabelis on kõik rühmad oma numbritega
        assert f'<th scope="row">{r["nimi"]}</th><td class="v">{pr(r["v0"])}</td><td class="v">{pr(r["v1"])}</td>' in k, r["nimi"]
    assert k.count("<tr><th scope=\"row\">") == len(R["read"])
    assert f'{R["alus"]} → {R["uusim"]}' in t and "Statistikaamet, TT2109" in t
    # piirid on samas vaates: põhjust ei väideta, värsked koondamised pole sees, reegel on seire enda valik
    assert "Muutus ei näita põhjust" in t and "koondamised ei ole neis sees" in t and "seire enda valik" in t
    assert "usalduspiire ei avalda" in t
    assert 'href="too-minu-amet.html#ametiryhmad"' in k and 'id="ametiryhmad"' in sait["too-minu-amet.html"]
    # hüpe on graafikul tärniga ja selgitatud
    if any(r["hype"] for r in R["read"]):
        assert "Ühe aasta hüpe" in t
    # tahvli rida viib plokini
    assert 'id="kasvavad"' in sait[TEINE]  # 2.12.2026: ülevaate tahvel kadus, plokk on suuna lehel
    # Eesti ees: selles plokis ei ole teiste riikide ega Eurostati numbreid
    assert not re.search(r"Eurostat|Soome|ELi keskmi", t)


def test_kasvavate_plokk_ei_anna_nou(sait, sait_oskustega):
    for s in (sait, sait_oskustega):
        for f in (SAMAS, TEINE):
            t = tekst(s[f][s[f].index("<main"):s[f].index("</main>")])
            assert not re.search(r"\b(soovitame|peaksid|peaksite|õpi ära|tasub valida|parim valik)\b", t, re.I), f
    assert "mitte seda, mis oskused on aasta pärast olulised" in tekst(sait[SAMAS])


# ------------------------------------------------------------------ tööportaalid

def _portaalid(tmp_path, monkeypatch, muutus, paevi=21, vahe=None):
    """Aegrida: iga paari kohta (CV.ee %, CV Keskus %) muutus esimese ja viimase nädala vahel."""
    import datetime
    monkeypatch.setattr(kv, "SISU", tmp_path)
    algus = datetime.date(2026, 11, 1)
    read = [("kuupaev", "portaal", "valdkond", "arv")]
    for i in range(paevi):
        d = (algus + datetime.timedelta(days=i)).isoformat()
        vana = i < paevi - 7
        for p in kv.PORTAALID:
            read.append((d, p, "KOKKU", 30000))
        for (nimi, a, b), (ma, mb) in zip(kv.PAARID, muutus):
            read.append((d, kv.PORTAALID[0], a, 2000 if vana else round(2000 * (1 + ma / 100))))
            read.append((d, kv.PORTAALID[1], b, 4000 if vana else round(4000 * (1 + mb / 100))))
    with open(tmp_path / "toopakkumised-valdkonnad.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(read)
    return kv.portaalide_muutus()


def test_portaalide_hinnang_tuleb_naidatud_protsendist(tmp_path, monkeypatch):
    muutus = [(8, 8), (4.6, 26), (-10, -6), (3, 22), (-9, 12), (2, -1), (0, 0), (0, 0), (0, 0), (0, 0)]
    P = _portaalid(tmp_path, monkeypatch, muutus)
    suund = {r["nimi"]: r["suund"] for r in P["read"]}
    nimed = [p[0] for p in kv.PAARID]
    assert suund[nimed[0]] == "kasv"
    assert suund[nimed[1]] == "kasv"  # 4,6% näidatakse 5% ja loeb piiri täitnuks
    assert suund[nimed[2]] == "langus" and suund[nimed[3]] == "ainult ühes"
    assert suund[nimed[4]] == "eri suunas" and suund[nimed[5]] == "selget muutust pole"
    h = kv.sec_portaalid_muutus(P)
    t = tekst(h)
    assert f"mõlemas portaalis kahes valdkonnas: {nimed[0].lower()}, {kv._vaike(nimed[1])}" in t
    assert "Ainult ühes portaalis" in t and "Eri suunas" in t and "Mõlemas kahanes" in t
    assert "värske märk, mitte statistika" in t and "Portaale ei liideta" in t
    assert "14 päevaga" not in t and "kahe nädalaga" in t  # 21 päeva: aknad on 14 päeva vahega


def test_portaalide_aeg_on_paevades_kui_vahe_pole_taisnadalates():
    assert kv._ajaga(17) == "17 päevaga" and kv._ajaga(28) == "nelja nädalaga" and kv._ajaga(35) == "35 päevaga"


def test_luhike_voi_puuduv_portaalide_rida_jatab_ploki_ara(tmp_path, monkeypatch):
    assert _portaalid(tmp_path, monkeypatch, [(8, 8)] * 10, paevi=20) is None
    (tmp_path / "toopakkumised-valdkonnad.csv").unlink()
    assert kv.portaalide_muutus() is None and kv.sec_portaalid_muutus() == ""


def test_portaalide_plokk_paris_andmetel(sait):
    P = kv.portaalide_muutus()
    h = sait[TEINE]
    if P is None:
        assert 'id="portaalid-muutus"' not in h
        return
    t = tekst(_jaotis(h, "portaalid-muutus"))
    assert kv._ajaga(P["paevi"]) in t
    for r in P["read"]:
        assert r["nimi"] in t
    assert "Töötukassa" not in t  # Töötukassa valdkonnajaotus tuleb CV.ee kaudu ega ole sõltumatu portaal


# ------------------------------------------------------------------ oskused kuulutustes

def test_oskuste_plokk_puudub_kuni_koguja_oskusi_ei_loe(A, sait):
    if kv.oskused(A) is not None:
        pytest.skip("koguja kirjutab juba oskused")
    assert kv.sec_oskused(A) == "" and kv.oskuste_rida(A) is None
    h = sait[SAMAS]
    assert 'id="oskused"' not in h and "#oskused" not in h
    ank, ids = set(re.findall(r'href="#([^"]+)"', h)), set(re.findall(r'id="([^"]+)"', h))
    assert ank <= ids, ank - ids


def test_oskuste_lause_jatab_keeled_ja_juhiloa_eraldi(A):
    O = kv.oskused(_oskustega(A))
    V = kv.oskuste_vastus(O)
    # 1.12.2026 (ring 4): lause ütleb, mitme jälgitud oskuse seast järjestus on. Varasem „keelte ja juhiloa järel on
    # sagedasemad“ väitis rohkem, kui loendus näitab: oskus, mida nimestikus pole (nt eesti keel), jääb lugemata.
    assert V["n"] == 5 and V["esimene"] == "tehisaru"  # viis oskust ja tööriista; keeli ja juhiluba ei loeta
    # Kadri 2.12.2026 11:44: järjestus seire nimestikus ei anna infot; lause ütleb osakaalu loetavatest kuulutustest
    n = O["loetavaid"]
    assert V["lause"] == (f"Tehisaru {pr(120 / n * 100, 0)}%, Excel {pr(60 / n * 100, 0)}% ja SQL {pr(50 / n * 100, 0)}% loetavatest "
                          f"kuulutustest; IT-kuulutustes tehisaru {pr(80 / 130 * 100, 0)}%, SQL {pr(40 / 130 * 100, 0)}% ja Python {pr(35 / 130 * 100, 0)}%")
    assert "jälgitud" not in V["lause"]
    assert not {"Inglise keel", "Vene keel", "Juhiluba", "Keevitus"} & {r["nimi"] for r in O["oskused"]}  # Kadri 2.12 ja 11.12.2026
    assert not {"Inglise keel", "Vene keel", "Keevitus"} & {r["nimi"] for f in O["valdkonniti"] for r in f["oskused"]}
    O2 = copy.deepcopy(O)
    O2["oskused"] = [r for r in O2["oskused"] if r["ruhm"] not in kv.YLDISED]
    assert kv.oskuste_vastus(O2)["lause"] == V["lause"]  # keelte olemasolu lauset ei muuda
    O3 = copy.deepcopy(O)
    O3["oskused"][2]["kuulutusi"] = O3["loetavaid"] + 1
    with pytest.raises(AndmeViga):
        kv.oskused({"ai_kuulutused": {"oskused": O3}})


def test_oskuste_plokk_ja_jagajad_uue_koguja_andmetel(A, sait_oskustega):
    B = _oskustega(A)
    O = kv.oskused(B)
    h = sait_oskustega[SAMAS]
    k = _jaotis(h, "oskused")
    t = tekst(k)
    n = O["loetavaid"]
    assert f"Jagaja on {arv(n)} kuulutust, mille teksti saab lugeda" in t
    assert f"{pr(120 / n * 100)}% (120)" in t  # tehisaru: osakaal loetavatest, sulgudes kuulutuste arv
    assert "Figma" not in t  # nulliga oskust ei näidata
    assert "Loendus on märksõna järgi" in t and "Nimetamine ei ole nõue" in t and "Üks portaal, üks päev" in t
    assert "80 kuulutust, aga need tulevad 21 nimega tööandjalt" in t
    # pealkiri ja tahvli esimene rida räägivad oskustest
    assert re.search(r"<h1>IT-kuulutustest <b>62% nimetab tehisaru</b>, teistes suurtes valdkondades 0%</h1>", h)
    assert "Seire loendab 5 oskust ja tööriista; üldoskusi" in t and "ainult nimestiku piires" in t
    # Kadri 2.12.2026: keeli ja juhiluba saidil ei ole, ka siis, kui koguja vanem väljund neid sisaldab
    assert not re.search(r"juhilu|keel(?:t|i|ed|te)\b|Inglise keel|Vene keel", t)
    # ring 10: avalehel on oskuste lause esimesel uksel („Kus on võimalus?“), sest samas ametis lehe pealkiri on see lause
    assert "IT-kuulutustest 62% nimetab tehisaru, teistes suurtes valdkondades 0%" in tekst(sait_oskustega["index.html"].split('id="uksed"')[1])
    ank, ids = set(re.findall(r'href="#([^"]+)"', h)), set(re.findall(r'id="([^"]+)"', h))
    assert ank <= ids, ank - ids
    # „Kui paljud kuulutused mainivad tehisaru?“: lugeja ja jagaja on loetava tekstiga kuulutused
    K = voimalus.kuulutused(B)
    assert K["tekstiga"] == n and f"Tehisaru mainimist saab otsida ainult {arv(n)} kuulutusest, mille teksti saab lugeda" in tekst(h).replace("\u00a0", " ")
    # IT-kuulutuste tööandjate osakaal: jagaja on tööandjad, kelle kuulutuse teksti saab lugeda
    T = tv.ee_kuulutused(B)
    T0 = B["ai_kuulutused"]["it_toovahendid"]
    assert T["osa"] == {"n": T0["it_loetavate_tooandjaid"], "ai": T0["ai_mainib_loetav"]["tooandjaid"],
                        "nim": T0["ai_toovahend_nimega_loetav"]["tooandjaid"], "loetav": True}
    tvh = tekst(sait_oskustega["too-toovahendid.html"])
    assert f'{T["osa"]["ai"]} tööandjat {T["osa"]["n"]}-st' in tvh and "mille teksti saab lugeda" in tvh
    assert at.kuulutused(B)["osa"][1:] == (T0["it_loetavate_tooandjaid"], True)
    # uudiste lehe kuulutuste plokk ütleb, mis hulgast tehisaru mainimist otsida saab
    assert f"ainult {arv(n)} kuulutusest, mille teksti saab lugeda" in " ".join(tekst(v) for v in sait_oskustega.values())


def test_vana_andmefail_kasutab_vanu_jagajaid(A):
    if "it_loetavate_tooandjaid" in A["ai_kuulutused"]["it_toovahendid"]:
        pytest.skip("koguja kirjutab juba loetava tekstiga jagajad")
    T = tv.ee_kuulutused(A)
    assert T["osa"]["loetav"] is False and T["osa"]["n"] == T["it_tooandjaid"]
    assert voimalus.kuulutused(A)["tekstiga"] is None
    assert at.kuulutused(A)["osa"][2] is False


def test_katkised_loetava_teksti_arvud_peatavad_ehituse(A):
    B = _oskustega(A)
    B["ai_kuulutused"]["it_toovahendid"]["ai_mainib_loetav"]["tooandjaid"] = 10 ** 6
    with pytest.raises(AndmeViga):
        tv.ee_kuulutused(B)
    C = _oskustega(A)
    C["ai_kuulutused"]["tekstiga_kokku"] = C["ai_kuulutused"]["kuulutusi_kokku"] + 1
    with pytest.raises(AndmeViga):
        voimalus.kuulutused(C)


def test_it_tehisaru_arv_peab_klappima_oskuste_reaga():
    # Kadri 13.12.2026: koguja AI_REEGEL 3 loeb IT-kuulutuste tehisaru sama reegliga mis oskuste rea.
    # Sama päeva lahknevus peatab ehituse; vanem reegel (2) ei peata, sest siis olid reeglid veel erinevad.
    import toovahendid
    from andmekiht import AndmeViga

    def andmed(reegel, ai, osk):
        T = {"kuupaev": "2026-12-13", "ai_reegel": reegel, "it_kuulutusi": 195, "it_tooandjaid": 75, "it_loetavaid": 108,
             "it_loetavate_tooandjaid": 33, "ai_mainib": {"kuulutusi": 80, "tooandjaid": 22},
             "ai_mainib_loetav": {"kuulutusi": ai, "tooandjaid": 20}, "ai_toovahend_nimega": {"kuulutusi": 7, "tooandjaid": 2},
             "ai_toovahend_nimega_loetav": {"kuulutusi": 7, "tooandjaid": 2}}
        O = {"kuupaev": "2026-12-13", "valdkonniti": [{"nimi": "Infotehnoloogia", "oskused": [
            {"nimi": "Tehisaru", "ruhm": "tehisaru", "kuulutusi": osk, "tooandjaid": 20}]}]}
        return {"ai_kuulutused": {"it_toovahendid": T, "oskused": O}}

    assert toovahendid.ee_kuulutused(andmed(3, 76, 76))["osa"]["ai"] == 20
    assert toovahendid.ee_kuulutused(andmed(2, 61, 76))  # vana reegel: lahknevus oli teada
    with pytest.raises(AndmeViga, match="IT tehisaru 61"):
        toovahendid.ee_kuulutused(andmed(3, 61, 76))


def test_prototuubi_lahtistes_otstes_ei_ole_enam_kahte_it_loendust():
    # Ühtlustatud 13.12.2026: prototüübi leht „Numbrid ja allikad“ ei tohi seda enam lahtiseks otsaks nimetada.
    sys.path.insert(0, str(JUUR / "sait2"))
    import lehed2
    assert not hasattr(lehed2, "LAHTISED")  # 24.12.2026: arendaja märkmete loend on saidilt väljas
