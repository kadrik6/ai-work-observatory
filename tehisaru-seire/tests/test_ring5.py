"""Ring 5 (Kadri 1.12.2026 „jah“ ja kaart „Avatud allikad ja link AA-le“): kasu, mudelite võimekus ja AI 2027.

1. Ettevõtete tahvel „Kasutab või saab ka kasu?“: kasutus on mõõdetud, kasu kohta Statistikaameti tabelis näitajat ei ole.
2. Leht „Mudelid“: METR-i ajahorisont (CC BY 4.0, ei uuene alates 8.09.2026) ja Epoch AI koondindeks (CC BY, laetakse iga päev);
   Artificial Analysisele ainult link, ühtki numbrit.
3. Lehe „Kas see on tõsi?“ jaotis „AI 2027“: stsenaariumi laused Eesti andmete kõrval, hinnanguta ja uute numbriteta.
"""
import copy
import datetime
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
import kasu_rida  # noqa: E402
import lae_it_naitajad  # noqa: E402
import lae_mudelid  # noqa: E402
import mudelid  # noqa: E402
import stsenaarium  # noqa: E402
import too_tahvel  # noqa: E402
from komponendid import AndmeViga  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_ring5", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)


def tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h).replace(" ", " "))


def jaotis(h, ank):
    return h.split(f'id="{ank}"')[1].split("</section>")[0]


def lingib(h, url, silt=None):
    """Kas html-is on link sellele aadressile (ehitus lisab välislingile target ja rel)."""
    return bool(re.search(rf'<a href="{re.escape(url)}"[^>]*>' + (re.escape(silt) + "</a>" if silt else ""), h))


def read(tahvel):
    """Tahvli read: [(küsimus, sõna, number, kogu rea html)]."""
    out = []
    for r in tahvel.split('<details class="vt-r">')[1:]:
        kys = re.search(r'class="vt-k">(.*?)</span>', r).group(1)
        sona, arv = re.search(r'<span class="vt-s"><b>(.*?)</b><span class="vt-n">(.*?)</span>', r, re.S).groups()
        out.append((kys, sona, arv, r))
    return out


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="module")
def sait(A, tmp_path_factory):
    k = tmp_path_factory.mktemp("ring5")
    ehita.ehita(k, A)
    return {f.name: f.read_text(encoding="utf-8") for f in k.glob("*.html")}


# ------------------------------------------------------------------ 1. Kasutab või saab ka kasu?

def test_naitajate_loend_tuleb_tabeli_metaandmetest():
    meta = {"variables": [{"text": "Näitaja", "valueTexts": [" A kasutanud ettevõtted ", "B", "C", "D", "E", ""]},
                          {"text": "Vaatlusperiood", "valueTexts": ["2026"]}]}
    assert lae_it_naitajad.naitajad(meta) == (["A kasutanud ettevõtted", "B", "C", "D", "E"], ["2026"])
    for vigane in ({}, {"variables": [{"text": "Näitaja", "valueTexts": ["A", "B"]}, {"text": "Vaatlusperiood", "valueTexts": ["2026"]}]},
                   {"variables": [{"text": "Näitaja", "valueTexts": list("ABCDE")}]}):
        with pytest.raises(ValueError):
            lae_it_naitajad.naitajad(vigane)


def test_naitajate_laadimine_ei_kirjuta_faili_kui_vork_ei_vasta(monkeypatch, tmp_path, capsys):
    fail = tmp_path / "it-naitajad.json"
    fail.write_text('{"naitajad": ["vana"], "aastad": ["2025"]}', encoding="utf-8")
    monkeypatch.setattr(lae_it_naitajad, "FAIL", fail)

    def katki(*a, **k):
        raise OSError("võrku ei ole")
    monkeypatch.setattr(lae_it_naitajad.urllib.request, "urlopen", katki)
    assert lae_it_naitajad.main() == 1 and "HOIATUS" in capsys.readouterr().out
    assert json.loads(fail.read_text(encoding="utf-8"))["naitajad"] == ["vana"]


def test_iga_naitaja_on_uhes_ruhmas_ja_ukski_ei_kusi_tulemust(A):
    nimed = A["it_naitajad"]["naitajad"]
    R = kasu_rida.ruhmita(nimed)
    assert [v for v, _, _ in R] == [v for v, _, _ in kasu_rida.RUHMAD] and sum(n for _, _, n in R) == len(nimed)
    assert all(n > 0 for _, _, n in R)
    # Kui Statistikaamet lisab näitaja kasu või mõju kohta, ei ole rea vastus enam tõsi: ehitus peatub
    for uus in ("Tehisintellekti kasutamine tõi ettevõttele kasu", "Tootlikkus kasvas tehisintellekti kasutamise tõttu",
                "Ettevõtted, kelle käive tehisintellekti tõttu kasvas"):
        with pytest.raises(AndmeViga, match="tulemuse kohta"):
            kasu_rida.ruhmita(nimed + [uus])
    with pytest.raises(AndmeViga, match="ei sobi täpselt ühte rühma"):
        kasu_rida.ruhmita(nimed + ["Täiesti uus näitaja"])
    with pytest.raises(AndmeViga, match="pole enam rühma"):
        kasu_rida.ruhmita([n for n in nimed if "kaalunud" not in n])
    # sõnad „kasutanud“ ja „kasutamine“ ei ole „kasu“
    assert not kasu_rida.TULEMUS.search("Tehisintellekti kasutamine turunduses") and kasu_rida.TULEMUS.search("sai kasu")


def test_kasu_rida_peatab_ehituse_kui_loend_ei_ole_samast_tabelist_ja_aastast(A):
    kasutus = {"allikas": "Statistikaamet, tabel IT1490", "aasta": 2026}
    r = kasu_rida.statistika_rida(A, kasutus)
    n = len(A["it_naitajad"]["naitajad"])
    assert r["arv"] == f"0 / {n}" and r["sona"] == "Statistika seda ei näita" and r["liik"] == "näitajate loend"
    assert r["pilt"].count('class="tt-r9 maas"') == n
    assert "see ei tähenda, et kasu ei ole" in r["mrk"]
    with pytest.raises(AndmeViga, match="it-naitajad.json"):
        kasu_rida.statistika_rida(dict(A, it_naitajad=None), kasutus)
    with pytest.raises(AndmeViga, match="samast tabelist"):
        kasu_rida.statistika_rida(A, dict(kasutus, allikas="Eurostat isoc_eb_ai"))
    with pytest.raises(AndmeViga, match="aastast 2027"):
        kasu_rida.statistika_rida(A, dict(kasutus, aasta=2027))


def test_eesti_uuringu_rida_utleb_et_seos_on_ainult_koos_tookorralduse_muutusega(A):
    r = kasu_rida.eesti_rida(A)
    assert r["sona"] == "Ainult koos töökorralduse muutusega" and r["liik"] == "registriandmed"
    assert "see ei tähenda, et mõju oli null" in r["mrk"] and "üks uuring" in r["all"]
    B = dict(A, leiud_arvud=[dict(x, vaartus="5") if x["silt"] == kasu_rida.YKSI else x for x in A["leiud_arvud"]])
    with pytest.raises(AndmeViga, match="tehisaru üksi on nüüd numbriga"):
        kasu_rida.eesti_rida(B)


def test_ettevotete_lehel_on_eesti_ees_ja_kasu_kohta_ei_ole_osakaalu(sait):
    h = sait["ettevotted.html"]
    tv, vd = jaotis(h, "tahvel"), jaotis(h, "vordlus")
    assert "Kasutab või saab ka kasu?" in tv and "Kasutus on statistikas mõõdetud, kasu mitte" in tekst(tv)
    R = {k: (s, a, r) for k, s, a, r in read(tv)}
    assert list(R) == ["Kui paljud kasutavad?", "Kui paljud saavad kasu?", "Kas kasu on Eesti ettevõtetes näha?", "Mida näitavad katsed?"]
    # ükski nähtav rida ei anna numbrit „nii paljud said kasu“: kasu real on näitajate arv, mitte protsent
    assert "%" not in R["Kui paljud saavad kasu?"][1] and re.fullmatch(r"0 / \d+", R["Kui paljud saavad kasu?"][1])
    # teised riigid on ainult võrdlustahvlil
    nahtav = tekst("".join(r.split("</summary>")[0] for _, _, _, r in read(tv)))
    assert not re.search(r"Soome|Taani|Rootsi|ELi|EL ", nahtav), nahtav
    assert [k for k, _, _, _ in read(vd)] == ["Kus on Eesti ELis?", "Kas vahe Põhjamaadega kahaneb?", "Kas võimekus on Põhjamaade tasemel?"]
    assert 'href="#vordlus"' in h  # „Sellel lehel“ viib võrdluse juurde
    assert "pole mõju näha" not in tekst(h) and "ei ole mõju näha" not in tekst(h)


# ------------------------------------------------------------------ 2. Mudelid

def _csv(read_):
    pais = "Display name,eci,eci_ci_low,eci_ci_high,date,Organization"
    return "\n".join([pais] + [",".join(str(x) for x in r) for r in read_]) + "\n"


def _mudelid(n=60):
    p0 = datetime.date(2023, 1, 1)
    return [[f"Mudel {i}", 100 + (i if i % 3 else i - 5), 99 + i, 101 + i, (p0 + datetime.timedelta(days=10 * i)).isoformat(), "Arendaja"]
            for i in range(n)]


def test_epochi_rekordid_on_ainult_mudelid_mis_uletasid_koik_varasemad():
    R = _mudelid() + [["Kuupäevata", 500, 1, 2, "", "X"], ["Vahemikuta", 180, "", "", "2025-01-01", " Y "]]
    rek, n = lae_mudelid.rekordid(_csv(R))
    assert n == 61  # kuupäevata rida jääb välja
    assert [r["eci"] for r in rek] == sorted(r["eci"] for r in rek) and len({r["eci"] for r in rek}) == len(rek)
    assert [r["ilmus"] for r in rek] == sorted(r["ilmus"] for r in rek)
    v = next(r for r in rek if r["nimi"] == "Vahemikuta")
    assert v == {"nimi": "Vahemikuta", "ilmus": "2025-01-01", "eci": 180.0, "alumine": None, "ulemine": None, "arendaja": "Y"}
    assert rek[-1] == v and "Kuupäevata" not in {r["nimi"] for r in rek}  # hilisemad madalama indeksiga mudelid ei ole rekordid
    with pytest.raises(ValueError, match="veerge"):
        lae_mudelid.rekordid("nimi,skoor\na,1\n")
    with pytest.raises(ValueError, match="ainult 10"):
        lae_mudelid.rekordid(_csv(_mudelid(10)))


def test_epochi_laadimine_kirjutab_ainult_muutuse_ja_jatab_metri_puutumata(tmp_path, monkeypatch, capsys):
    fail = tmp_path / "mudelite-voimekus.json"
    alg = {"metr": {"mudelid": [{"nimi": "käsitsi"}]}, "epoch": {"allikas": "Epoch AI", "loetud": "2026-01-01", "mudeleid": 0, "rekordid": []},
           "hinnavordlus": {"nimi": "Artificial Analysis"}}
    fail.write_text(json.dumps(alg), encoding="utf-8")
    tekst_ = _csv(_mudelid())
    assert lae_mudelid.uuenda(tekst_, fail, datetime.date(2026, 12, 2)) is True
    D = json.loads(fail.read_text(encoding="utf-8"))
    assert D["metr"] == alg["metr"] and D["hinnavordlus"] == alg["hinnavordlus"]
    assert D["epoch"]["loetud"] == "2026-12-02" and D["epoch"]["mudeleid"] == 60 and D["epoch"]["allikas"] == "Epoch AI"
    enne = fail.read_text(encoding="utf-8")
    assert lae_mudelid.uuenda(tekst_, fail, datetime.date(2026, 12, 9)) is False and fail.read_text(encoding="utf-8") == enne
    # võrk ei vasta: hoiatus, veakood 1, fail jääb samaks; skript ei sea oma User-Agenti
    monkeypatch.setattr(lae_mudelid, "FAIL", fail)

    def katki(*a, **k):
        raise OSError("403")
    monkeypatch.setattr(lae_mudelid.urllib.request, "urlopen", katki)
    assert lae_mudelid.main() == 1 and "HOIATUS" in capsys.readouterr().out and fail.read_text(encoding="utf-8") == enne
    assert "User-Agent" not in (JUUR / "sait" / "lae_mudelid.py").read_text(encoding="utf-8")


def test_kestus_ja_kokkuvote(A):
    assert [mudelid.kestus(m) for m in (4.0, 54, 59.7, 61, 204, 480, 1044.8)] == ["4 min", "54 min", "1 tund", "1 tund", "3,4 tundi", "8 tundi", "17 tundi"]
    D = A["mudelite_voimekus"]
    K = mudelid.kokkuvote(D)
    assert K["viimane"]["ilmus"] <= D["metr"]["viimane_mootmine_lisatud"] < D["metr"]["ei_uuene_alates"]
    assert all(r["ilmus"] > K["viimane"]["ilmus"] for r in K["parast"]) and K["nyyd"] == K["rek"][-1]
    assert K["kasv"] == pytest.approx(K["nyyd"]["eci"] - mudelid.rekord_paeval(K["rek"], mudelid.aasta_tagasi(K["loetud"]))["eci"])
    vale = copy.deepcopy(D)
    vale["epoch"]["rekordid"][-1]["eci"] = vale["epoch"]["rekordid"][-2]["eci"]
    with pytest.raises(AndmeViga, match="eelmisest kõrgem"):
        mudelid.kokkuvote(vale)
    vale = copy.deepcopy(D)
    vale["metr"]["mudelid"].reverse()
    with pytest.raises(AndmeViga, match="ilmumise järjekorras"):
        mudelid.kokkuvote(vale)
    with pytest.raises(AndmeViga, match="mudelite-voimekus.json"):
        mudelid.jaotis({})


def test_mudelite_leht_utleb_allika_litsentsi_ja_et_metr_enam_ei_uuene(A, sait):
    h = sait["mudelid.html"]
    D = A["mudelite_voimekus"]
    K = mudelid.kokkuvote(D)
    m, k, hind = jaotis(h, "horisont"), jaotis(h, "koondindeks"), jaotis(h, "hind")
    # CC BY: allikas, link ja litsents on iga joonise all
    for osa, S in ((m, D["metr"]), (k, D["epoch"])):
        assert lingib(osa, S["url"], S["allikas"]) and lingib(osa, S["litsentsi_url"], S["litsents"])
    assert D["metr"]["litsents"] == "CC BY 4.0" and D["epoch"]["litsents"] == "CC BY"
    # METR-i rida on külmunud ja leht ütleb seda kohe; värske signaal tuleb teisest testist, mida ei arvutata tundideks ümber
    assert "METR lõpetas selle rea uuendamise 8.09.2026" in tekst(m)
    assert f"uuenenud {len(K['parast'])} korda" in tekst(k) and "ei saa ümber arvutada tundideks" in tekst(k)
    assert not re.search(r"\d\s*(tund|min)\b", tekst(k).split("Näita andmetabelit")[0])
    # iga joonis on kahes laiuses ja mõlema juures on andmetabel; lai tabel ütleb, kuidas ta telefonis ära mahub
    for osa, n in ((m, len(K["mud"])), (k, len(K["rek"]))):
        assert osa.count('class="mv-lai"') == 1 and osa.count('class="mv-kitsas"') == 1 and osa.count("<svg") == 2
        assert osa.count("<tr>") - 1 == n and 'class="tbl tf ' in osa
    # mõlemad mõõdavad katset, mitte töökohta
    assert tekst(m).count("Mida see ei näita") == 1 and tekst(k).count("Mida see ei näita") == 1
    # Artificial Analysis: ainult link, ühtki numbrit (kasutustingimused ei luba kopeerida)
    AA = D["hinnavordlus"]
    assert lingib(hind, AA["url"], AA["nimi"]) and not re.search(r"\d", tekst(hind))
    assert set(AA) == {"nimi", "url", "markus"} and h.count("artificialanalysis.ai") == 1
    # leht ei anna nõu ega ütle, et mõju pole
    assert "tasub " not in tekst(h).lower() and "pole mõju näha" not in tekst(h)
    # leht on menüüs „Mis muutub?“ all; kolme jaotisega lehel rida „Sellel lehel“ ei ole (alla nelja ploki)
    assert '<a href="uudised.html" aria-current="page">Mis muutub?</a>' in h and 'href="mudelid.html" aria-current="page"' in h
    assert all(f'id="{a}"' in h for a in ("horisont", "koondindeks", "hind"))
    assert "mudelid.html" in sait["saidikaart.html"]


def test_andmete_toovoog_laeb_ja_salvestab_uued_failid():
    wf = (JUUR.parent / ".github" / "workflows" / "sait-andmed.yml").read_text(encoding="utf-8")
    for skript, fail in (("lae_it_naitajad.py", "it-naitajad.json"), ("lae_mudelid.py", "mudelite-voimekus.json")):
        assert re.search(rf'python sait/{re.escape(skript)} \|\| echo "HOIATUS ', wf), skript
        assert f"tehisaru-seire/sait/sisu/{fail}" in wf.split("git add")[1].split("git diff")[0], fail


# ------------------------------------------------------------------ 3. AI 2027 Eesti andmete kõrval

def test_stsenaarium_on_oma_jaotis_mitte_vaidete_loendi_rida(A, sait):
    h = sait["kas-see-on-tosi.html"]
    assert h.index('id="vaited"') < h.index('id="stsenaarium"') and 'id="stsenaarium"' not in sait["lahknevused.html"]
    assert not any("2027" in json.dumps(v, ensure_ascii=False) and "AI 2027" in json.dumps(v, ensure_ascii=False) for v in A["vaited"])
    s = jaotis(h, "stsenaarium")
    pea = tekst(s.split("</header>")[0])
    assert "on stsenaarium, mitte mõõtmine" in pea and "Ükski rida ei näita, et põhjus on tehisaru" in pea and "USA-s" in pea
    assert lingib(s, stsenaarium.URL, "AI 2027") and stsenaarium.PEATYKK in pea
    R = read(s)
    assert len(R) == 4 and all(k.startswith("„") and k.endswith("“") for k, _, _, _ in R)
    for k, sona, arv, r in R:
        # iga rida ütleb stsenaariumi lause algkeeles ja lingib lehele, kust number tuleb; hinnangut „tõsi“ või „vale“ ei ole
        assert 'Stsenaariumis: <span lang="en">„' in r, k
        leht, ank = re.search(r'class="vt-ava"><a href="([a-z0-9-]+\.html)#([a-z0-9-]+)"', r).groups()
        assert f'id="{ank}"' in sait[leht], (k, leht, ank)
        assert not re.search(r"\b(tõsi|vale|õige)\b", tekst(sona).lower()), sona
    assert "pole mõju näha" not in tekst(s) and "tasub " not in tekst(s).lower()


def test_stsenaariumi_numbrid_on_samad_mis_oma_lehel(A, sait):
    R = {k: (s, a, r) for k, s, a, r in read(jaotis(sait["kas-see-on-tosi.html"], "stsenaarium"))}
    too = {k: (s, a) for k, s, a, _ in read(jaotis(sait["too.html"], "tahvel"))}
    assert R["„Tehisaru on hakanud töökohti võtma“"][:2] == too["Kas koondatakse tehisaru tõttu?"]
    K = A["ai_kuulutused"]
    assert R["„…aga on loonud ka uusi“"][1] == str(K["ruhmad"]["ai_amet"]["arv"])
    assert "Kuulutus ei ole loodud töökoht" in R["„…aga on loonud ka uusi“"][2]
    alg = R["„Algajate tarkvaraarendajate tööturg on segaduses“"]
    assert alg[0] == "Algajaid Eesti statistika eraldi ei näita" and "vanust ega tööstaaži seal ei ole" in alg[2]
    assert "Eesti kohta need midagi ei ütle" in alg[2] and alg[2].count("retsenseerimata") == 2
    O = K["oskused"]
    ai = next(r for r in O["oskused"] if r["nimi"] == "Tehisaru")
    osk = R["„Tehisaruoskus on CV-s kõige tähtsam oskus“"]
    assert f'{ai["kuulutusi"]} kuulutust' in tekst(osk[2]) and "ainult seire nimestiku piires" in osk[2]


def test_stsenaariumi_read_muutuvad_andmetega_voi_peatavad_ehituse(A):
    D = too_tahvel.Andmed(A)
    B = copy.deepcopy(A)
    for r in B["ai_kuulutused"]["oskused"]["oskused"]:
        if r["nimi"] == "SQL":
            r["kuulutusi"] = B["ai_kuulutused"]["oskused"]["loetavaid"] - 1
    assert stsenaarium._oskus(B)["sona"].startswith("Ei ole ") and stsenaarium._oskus(A)["sona"].startswith("Esimene ")
    B = copy.deepcopy(A)
    B["ai_kuulutused"]["ruhmad"]["ai_amet"]["arv"] = 0
    with pytest.raises(AndmeViga, match="kuulutusi on 0"):
        stsenaarium._uued(B)
    B = copy.deepcopy(A)
    B["uuringud"]["canaries2026"]["leid"] = "Uus versioon ei leia vahet."
    with pytest.raises(AndmeViga, match="canaries2026"):
        stsenaarium._algajad(B, D)
    B = copy.deepcopy(A)
    B["ai_kuulutused"].pop("oskused")
    with pytest.raises(AndmeViga, match="oskuste loendust"):
        stsenaarium._oskus(B)
