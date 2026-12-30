"""Ring 6 (Kadri 1.12.2026: „kui on eri näitajad siis kõik peaks olema esindatud“): ettevõtluse näitajad lehel „Oma ettevõte“.

Katselehe neli varianti on lehel: A (e-residentide ettevõtted kõigi registreerimiste kõrval), B (sama kvartali kaupa),
C (kolm joonist jaotises „Kes alustab?“) ja D (kodakondsus ja tegevusala). E-residentide arvud tulevad algallikast
(e-residentsuse programmi andmelaud), mitte uudisest.
"""
import copy
import datetime
import importlib.util
import inspect
import json
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
import eresidendid  # noqa: E402
import ettevotlus  # noqa: E402
import lae_e_residentsus as laadija  # noqa: E402
from komponendid import AndmeViga, kp  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_ring6", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

OMA = "voimalus-oma-ettevote.html"
RIIGID = ("ELis", "Soome", "Läti", "Leedu")


def tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h).replace(" ", " ").replace(" ", " "))


def jaotis(h, ank):
    return h.split(f'id="{ank}"')[1].split("</section>")[0]


def ilma_klopsuta(h):
    """Nähtav osa: kokkupandud plokkide sisu välja arvatud (pealkiri jääb)."""
    return re.sub(r"(<summary>.*?</summary>).*?</details>", r"\1", h, flags=re.S)


def arv(n):
    return eresidendid._arvt(n).replace(" ", " ")


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    k = tmp_path_factory.mktemp("ring6")
    ehita.ehita(k, andmekiht.lae())
    return {f.name: f.read_text(encoding="utf-8") for f in k.glob("*.html")}


@pytest.fixture(scope="module")
def R():
    return eresidendid.lae()


@pytest.fixture(scope="module")
def T():
    return ettevotlus.lae()


# ------------------------------------------------------------------ laadija: e-residentsuse andmelaud

def _leht(kuud, pais_kokku=None, pais_kuu=None, alad=None):
    """Sünteetiline andmelaua leht samal kujul nagu päris: Next.js-i voog kahes tükis."""
    viimane = kuud[-1][1]
    S = {"update_time": "2026-10-27T11:04:39+00:00", "entries": {
        laadija.P_KUUD: [{"date": k + "-01", "nr of companies": v, "_timestamp": 1} for k, v in kuud],
        laadija.P_PAIS: [{"names": laadija.PAISE_RIDA, "values": viimane if pais_kokku is None else pais_kokku},
                         {"names": laadija.PAISE_KUU, "values": (viimane - kuud[-2][1]) if pais_kuu is None else pais_kuu}],
        laadija.P_RIIGID: [{"citizenship": f"Riik {i}", "e-residents": 10 + i, "number of companies": 60 - i} for i in range(55)]
        + [{"citizenship": "Ettevõtteta riik", "e-residents": 3}],
        laadija.P_ALAD: alad or ([{"value": viimane - 190, "Description": "Computer programming, consultancy and related activities"}, {"value": 91}, {"value": 0}]
                                 + [{"value": 5, "Description": f"Ala {i}"} for i in range(19)] + [{"value": 4, "Description": "Viimane"}]),
    }}
    voog = json.dumps({"props": {"statistics": S}}, separators=(",", ":"))
    pool = len(voog) // 2
    tykid = "".join(f'<script>self.__next_f.push([1,{json.dumps(t)}])</script>' for t in (voog[:pool], voog[pool:]))
    return f"<html><body><h1>Dashboard</h1>{tykid}</body></html>"


def _kuud(n=120, algus=(2016, 11), samm=100):
    out, (a, m), v = [], algus, 500
    for _ in range(n):
        out.append((f"{a}-{m:02d}", v))
        v += samm
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    return out


def test_laadija_loeb_andmelaua_ja_kontrollib_kuu_sildi_tahendust():
    kuud = _kuud()
    X = laadija.teisenda(laadija.lahti(_leht(kuud)), tana=datetime.date(2026, 12, 1))
    laadija.kontroll(X)
    assert X["uuendatud"] == "2026-10-27" and X["loetud"] == "2026-12-01" and X["kokku"] == kuud[-1][1] and X["eelmisel_kuul"] == 100
    assert list(X["kuud"].items())[:2] == kuud[:2] and len(X["riigid"]) == 55  # ettevõtteta riik jääb välja
    assert {"nimi": "", "arv": 91} in X["alad"] and all(r["arv"] for r in X["alad"])  # nimeta rida jääb, et summa klapiks
    assert sum(r["arv"] for r in X["alad"]) == X["kokku"]
    # päise arvud peavad võrduma rea lõpuga: muidu ei tähenda kuu silt enam kuu algust ja eelmine fail jääb alles
    for viga, leht in (("koguarv ei võrdu", _leht(kuud, pais_kokku=1)), ("eelmisel kuul", _leht(kuud, pais_kuu=7)),
                       ("auk", _leht(kuud[:50] + kuud[51:])), ("väheneb", _leht(kuud[:-1] + [(kuud[-1][0], 3)], pais_kokku=3, pais_kuu=3 - kuud[-2][1])),
                       ("tegevusalade summa", _leht(kuud, alad=[{"value": 5, "Description": f"Ala {i}"} for i in range(25)]))):
        with pytest.raises(ValueError, match=viga):
            laadija.kontroll(laadija.teisenda(laadija.lahti(leht)))
    with pytest.raises(ValueError, match="andmevoogu"):
        laadija.lahti("<html><body>Hooldus</body></html>")
    # projekti reegel: kasutajaagenti ei seata
    kood = inspect.getsource(laadija)
    assert "add_header" not in kood and "headers=" not in kood


def test_salvestatud_fail_labib_laadija_kontrolli(R):
    laadija.kontroll(R)
    assert R["url"] == "https://www.e-resident.gov.ee/dashboard/"
    # kuu silt = kuu algus: 2025. aasta jaanuarist jaanuarini on 5560, programmi enda arv 5556 (teade 6.02.2026).
    # Kuu võrra nihkes arv erineks sadades; mõne ettevõtte suurune parandus andmelaual ei ole viga.
    aastaga = R["kuud"]["2026-01"] - R["kuud"]["2025-01"]
    assert abs(aastaga - 5556) <= 25
    assert sum(eresidendid.kvartalis(R["kuud"], 2025, q) for q in (1, 2, 3, 4)) == aastaga


# ------------------------------------------------------------------ arvutus: ühine ajavahemik ja hinnang

def test_vorreldakse_ainult_yhist_ajavahemikku(R, T):
    # Kindel seis (andmelaud kuni 1.10.2026, Statistikaamet kuni 2026. aasta III kvartal), et test ei sõltuks sellest, millal
    # allikad uuenevad: 29.12.2026 lisandus andmelauale kaks kuud ja kogu igapäevane andmeuuendus jäi seisma.
    R = dict(R, kuud={k: v for k, v in R["kuud"].items() if k <= "2026-10"})
    T = copy.deepcopy(T)
    T["er033"]["kvartalid"] = {k: v for k, v in T["er033"]["kvartalid"].items() if k <= "2026Q3"}
    X = eresidendid.andmed(R, T)
    assert (X["aasta"], X["n"]) == (2026, 3) and [r["a"] for r in X["read"]] == [2024, 2025, 2026]
    # Üheksa kuu arv on 1. oktoobri ja 1. jaanuari koguarvu vahe; andmelaud parandab varasemaid kuid mõne ettevõtte võrra
    assert [r["eres"] for r in X["read"]] == [R["kuud"][f"{a}-10"] - R["kuud"][f"{a}-01"] for a in (2024, 2025, 2026)]
    assert [r["eres"] for r in X["read"]] == pytest.approx([3549, 4101, 5238], rel=0.01)
    assert X["read"][-1]["koik"] == sum(
        T["er033"]["kvartalid"][f"2026Q{q}"]["TOTAL"] for q in (1, 2, 3))
    # Statistikaamet avaldab IV kvartali enne, kui andmelaud uueneb: võrdlus jääb üheksa kuu peale
    T2 = copy.deepcopy(T)
    T2["er033"]["kvartalid"]["2026Q4"] = {"TOTAL": 6000, "J": 1500, "J62": 900}
    assert eresidendid.yhine_aeg(R["kuud"], T2["er033"]["kvartalid"]) == (2026, 3)
    # uue aasta I kvartal on Statistikaametis, andmelaual veel mitte: võrdlus on eelmise aasta kohta
    T2["er033"]["kvartalid"]["2027Q1"] = {"TOTAL": 7000, "J": 1500, "J62": 900}
    aasta, n = eresidendid.yhine_aeg(R["kuud"], T2["er033"]["kvartalid"])
    assert (aasta, n) == (2026, 3)
    # e-residentide ettevõtteid ei saa olla rohkem kui kõiki registreerimisi
    R2 = copy.deepcopy(R)
    R2["kuud"]["2026-10"] += 30000
    with pytest.raises(AndmeViga, match="peab olema vähem"):
        eresidendid.andmed(R2, T)


# ------------------------------------------------------------------ leht: variandid A, B ja D jaotises „vaide“

def test_variant_a_arvud_algallikast_ja_osakaal_ainult_hinnanguna(sait, R, T):
    X = eresidendid.andmed(R, T)
    v = jaotis(sait[OMA], "vaide")
    nahtav = tekst(ilma_klopsuta(v))
    eel, uus = X["read"][-2], X["read"][-1]
    pealkiri = tekst(re.search(r'<figure class="er-a".*?<h3 class="gt">(.*?)</h3>', v, re.S).group(1))
    for n in (uus["koik"], eel["koik"], uus["eres"], eel["eres"]):
        assert arv(n) in pealkiri
    assert "%" not in pealkiri  # osakaalu joonise pealkirjas ei ole: kaks allikat loevad eri moodi
    hinnang = tekst(re.search(r'<p class="ev-hoiatus">(.*?)</p>', v, re.S).group(1))
    assert hinnang.strip().startswith("Seire hinnang:") and "suurusjärk, mitte täpne osakaal" in hinnang
    assert f'umbes {uus["osa"]:.0f}%' in hinnang and not re.search(r"\d,\d%", hinnang)  # täisarv sõnaga „umbes“
    assert "iga viienda" in hinnang and 'href="https://www.e-resident.gov.ee/blog/' in v
    # allikas on andmelaud koos seisu ja uuendamise kuupäevaga; uudise vahendatud arvu enam ei ole
    assert 'href="https://www.e-resident.gov.ee/dashboard/"' in v and f'seis {kp(max(R["kuud"]) + "-01")}' in nahtav and "news.err.ee" not in sait[OMA]
    assert "üle 4200" not in tekst(sait[OMA])
    # tulbad on kõrvuti kolme aasta kohta; fookuses on üks rida
    a = v.split('<figure class="er-a"')[1].split("</figure>")[0]
    assert a.count('<div class="rida') == 6 and a.count('class="rida fookus') == 1


def test_variandid_b_ja_d_on_klopsu_taga(sait, R, T):
    X = eresidendid.andmed(R, T)
    v = jaotis(sait[OMA], "vaide")
    b = re.search(r'<details class="ev-uks er-b">(.*?)</details>', v, re.S).group(1)
    d = re.search(r'<details class="ev-uks er-d"[^>]*>(.*?)</details>', v, re.S).group(1)
    viimane = X["kv"][-1]
    assert (X["kv"][0]["a"], X["kv"][0]["q"]) == (2021, 1) and arv(viimane["eres"]) in tekst(b) and arv(viimane["koik"]) in tekst(b)
    assert b.count("<svg") == 2 and 'class="mv-lai"' in b and 'class="mv-kitsas"' in b  # lai ja kitsas joonis, tekst jääb loetavaks
    assert b.count('class="er-j f"') == 2 and 'role="img" aria-label="Uued ettevõtted kvartalis' in b
    # D: seis kogu programmi aja kohta, kümme riiki ja kaheksa tegevusala, eesti keeles
    assert "kogu programmi aja kohta" in tekst(d) and arv(X["kokku"]) in tekst(d)
    riik, ala = d.split("er-riik")[1].split("</figure>")[0], d.split("er-ala")[1].split("</figure>")[0]
    assert riik.count('<div class="rida') == 10 and ala.count('<div class="rida') == 8
    assert eresidendid.RIIK[X["riigid"][0]["riik"]] in tekst(riik) and "Programmeerimine ja IT-nõustamine" in tekst(ala)
    assert 'lang="en"' not in d  # praegune esikümme ja kaheksa tegevusala on tõlgitud
    assert "summa" in tekst(riik) and arv(X["riikide_summa"]) in tekst(riik)  # miks riikide arvud ei anna koguarvu
    assert "90 päeva jooksul" in tekst(d) and "andmelaud oma määratlust ei kirjelda" in tekst(d)
    # kokkupandult neid arve nähtaval ei ole
    assert arv(X["riigid"][0]["ettevotteid"]) not in tekst(ilma_klopsuta(v))


def test_tundmatu_riik_ei_peata_ehitust():
    assert eresidendid._nimi(eresidendid.RIIK, "Spain") == "Hispaania"
    assert eresidendid._nimi(eresidendid.RIIK, "Atlantis & Co") == '<span lang="en">Atlantis &amp; Co</span>'


# ------------------------------------------------------------------ leht: variant C jaotises „Kes alustab?“

def test_variant_c_kolm_joonist_eesti_ees(sait, T):
    D = ettevotlus.andmed(T)
    j = jaotis(sait[OMA], "ettevotlus")
    pealkirjad = [tekst(x) for x in re.findall(r'<h3 class="gt">(.*?)</h3>', j, re.S)]
    assert len(pealkirjad) == 3
    # nähtavas osas on ainult Eesti; teised riigid on plokis „Võrdlus ELiga“ (Kadri 30.11.2026)
    nahtav = tekst(ilma_klopsuta(j))
    assert not any(r in nahtav for r in RIIGID), [r for r in RIIGID if r in nahtav]
    vrd = re.findall(r'<details class="ev-vrd"><summary>Võrdlus ELiga</summary>(.*?)</details>', j, re.S)
    assert len(vrd) == 2 and "EL" in tekst(vrd[0]) and "Soome" in tekst(vrd[0]) and "ELis" in tekst(vrd[1])
    # üksi töötavad ettevõtjad: arv ja osa on jaotise pealkirjas koos
    h2 = tekst(re.search(r'<h2 id="h-ettevotlus">(.*?)</h2>', j, re.S).group(1))
    tt = T["tt217"]["aastad"]
    assert f'{arv(tt[D["a1"]]["SELF_NS_nr"] * 1000)} ehk' in h2 and "hõivatutest" in h2
    assert "e-resident" not in h2  # registreerimiste lugu on jaotises „vaide“
    # iga joonise pealkiri nimetab oma aasta
    assert D["nyyd"]["aasta"] in pealkirjad[0] and f'({D["s1"]})' in pealkirjad[1] and f'({D["t1"]})' in pealkirjad[2]
    # registreerimiste arv on lehel ühes jaotises
    assert arv(D["k_uus"]) not in tekst(j) and arv(D["k_uus"]) in tekst(jaotis(sait[OMA], "vaide"))


def test_varske_signaal_vordleb_sama_ajavahemikku(T):
    N = ettevotlus.kvartalid(T)
    Q = T["tt2170"]["kvartalid"]
    kv = N["kv"]
    assert N["aasta"] == max(Q)[:4] and kv == [q for q in (1, 2, 3, 4) if f'{N["aasta"]}Q{q}' in Q]
    # võrdlus on eelmise aasta sama ajavahemikuga, mitte aasta keskmisega (IV kvartal on väiksem)
    eel = str(int(N["aasta"]) - 1)
    assert N["osa_eel"] == pytest.approx(sum(Q[f"{eel}Q{q}"]["SELF_NS"] for q in kv) / sum(Q[f"{eel}Q{q}"]["EMP"] for q in kv) * 100)
    assert N["iv_vaiksem"] == (len(kv) < 4)  # täis aasta kohta märkust „osa aastast“ ei ole
    if len(kv) < 4:
        assert N["osa_eel"] > T["tt217"]["aastad"][eel]["SELF_NS_pc"]
    # kui aastatabel on kvartalitele järele jõudnud, eraldi signaali ei ole
    T2 = copy.deepcopy(T)
    T2["tt217"]["aastad"][N["aasta"]] = T2["tt217"]["aastad"][eel]
    assert ettevotlus.kvartalid(T2) is None
    # auk kvartalites peatab ehituse
    T3 = copy.deepcopy(T)
    del T3["tt2170"]["kvartalid"][f'{N["aasta"]}Q2']
    with pytest.raises(AndmeViga, match="TT2170"):
        ettevotlus.kvartalid(T3)


def test_pealkiri_ei_vaida_muutust_kui_osa_on_sama(sait, T):
    N = ettevotlus.kvartalid(T)
    j = jaotis(sait[OMA], "ettevotlus")
    p = tekst(re.findall(r'<h3 class="gt">(.*?)</h3>', j, re.S)[0])
    if abs(N["osa"] - N["osa_eel"]) < 0.05:
        assert "oli osa sama" in p
    else:
        assert f'{N["osa_eel"]:.1f}'.replace(".", ",") + "%" in p
    assert "kasvas" not in p and "tõusis" not in p  # tööjõu-uuringu väike vahe võib olla valimiviga


# ------------------------------------------------------------------ seosed mujal

def test_ylevaate_tahvli_rida_viib_registreerimiste_juurde(sait, R, T):
    X = eresidendid.andmed(R, T)
    # 2.12.2026: ülevaate tahvel kadus (Kadri: „väga õnnetu“); e-residentide arv on suuna lehel
    assert 'id="vaide"' in sait[OMA] and str(X["read"][-1]["eres"]) in tekst(sait[OMA])  # neljakohaline arv tühikuta


def test_toovoog_laeb_ja_salvestab_andmelaua():
    yml = (JUUR.parent / ".github" / "workflows" / "sait-andmed.yml").read_text(encoding="utf-8")
    assert 'python sait/lae_e_residentsus.py || echo "HOIATUS' in yml and "tehisaru-seire/sait/sisu/e-residentsus.json" in yml
