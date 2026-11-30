"""Leht „Kes mida teeb?“ ja rühmade laadija (uus ülesehitus, Kadri 30.11.2026).

Kontrollib kolme asja: laadija loeb mõlema allika vastuse õigesti; lehe numbrid ja pealkirjade sõnad tulevad failist
sisu/ryhmad.csv; ettevõtete 2026. aasta numbrit (EMTAK 2025) ei võrrelda 2025. aastaga (EMTAK 2008).
"""
import copy
import csv
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(JUUR / "sait"))
import andmekiht  # noqa: E402
import kes_mida_teeb as kmt  # noqa: E402
import lae_ryhmad  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_kmt", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="module")
def sait(A, tmp_path_factory):
    kaust = tmp_path_factory.mktemp("kmt")
    return {f: (kaust / f).read_text(encoding="utf-8") for f in ehita.ehita(kaust, A)}


def tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


def jaotis(h, sid):
    return h.split(f'id="{sid}"')[1].split("</section>")[0]


# ---------------------------------------------------------------- laadija

def eurostati_vastus():
    # Hõre json-stat nagu Eurostatil: 2 rühma × 2 riiki × 1 aasta; ühel lahtril märk „u“ ja väärtust ei ole
    return {"id": ["indic_is", "ind_type", "geo", "time"], "size": [1, 2, 2, 1], "updated": "2026-06-05T11:00:00+0200",
            "dimension": {"indic_is": {"category": {"index": {"I_IUAIWP": 0}}},
                          "ind_type": {"category": {"index": {"ISCO_ICT": 0, "UNE": 1}}},
                          "geo": {"category": {"index": {"EE": 0, "FI": 1}}},
                          "time": {"category": {"index": {"2025": 0}}}},
            "value": {"0": 79.03, "1": 76.72, "2": 18.95}, "status": {"3": "u"}}


def test_eurostati_vastus_loetakse_ridadeks_ja_tuhi_lahter_jaab_valja():
    read = lae_ryhmad.eurostat("isoc_ai_iaiu", "", "inimesed", "ind_type", d=eurostati_vastus())
    assert [(r["ryhm"], r["geo"], r["vaartus"]) for r in read] == [("ISCO_ICT", "EE", 79.03), ("ISCO_ICT", "FI", 76.72), ("UNE", "EE", 18.95)]
    assert {r["aasta"] for r in read} == {2025} and {r["uuendatud"] for r in read} == {"2026-06-05"}
    assert all(r["allikas"] == "Eurostat" and r["liik"] == "inimesed" for r in read)


def test_statistikaameti_vastusest_jaavad_tegevusala_ja_suuruse_read():
    # Tihe json-stat: tegevusala × suurus; ristlõige (ala ja suurus korraga) jääb välja, puuduv väärtus samuti
    d = {"id": ["Näitaja", "Tegevusala", "Tööga hõivatud isikute arv", "Vaatlusperiood"], "size": [1, 2, 2, 1],
         "dimension": {"Näitaja": {"category": {"index": {"E_AI_TANY": 0}}},
                       "Tegevusala": {"category": {"index": {"TOTAL": 0, "C": 1}}},
                       "Tööga hõivatud isikute arv": {"category": {"index": {"TOTAL": 0, "GE250": 1}}},
                       "Vaatlusperiood": {"category": {"index": {"2025": 0}}}},
         "value": [22.2, 53.4, 21.2, None]}
    read = lae_ryhmad.statistikaamet("IT149", d, "2026-09-03")
    assert sorted((r["liik"], r["ryhm"], r["vaartus"]) for r in read) == [("suurus", "GE250", 53.4), ("tegevusala", "C", 21.2), ("tegevusala", "TOTAL", 22.2)]
    assert {r["uuendatud"] for r in read} == {"2026-09-03"} and {r["geo"] for r in read} == {"EE"}


def test_laadija_kukub_kui_pohirida_puudub_ja_ei_kirjuta_sama_seisu():
    with pytest.raises(ValueError):
        lae_ryhmad.kontrolli([{"tabel": "isoc_eb_ai", "ryhm": "GE250", "geo": "EE", "naitaja": "E_AI_TANY", "liik": "suurus"}])
    with open(lae_ryhmad.FAIL, encoding="utf-8") as f:
        read = list(csv.DictReader(f))
    assert lae_ryhmad.kontrolli(read) is read  # hoidlas olev fail läbib sama kontrolli
    uus = [dict(r, uuendatud="2027-01-01") for r in read]
    assert lae_ryhmad.sama(read, uus)  # ainult allika kuupäev muutus: faili ei kirjutata
    uus[0] = dict(uus[0], vaartus="1")
    assert not lae_ryhmad.sama(read, uus)


def test_ryhmade_fail_on_iga_paeva_toovoos():
    yml = (JUUR.parent / ".github" / "workflows" / "sait-andmed.yml").read_text(encoding="utf-8")
    assert "python sait/lae_ryhmad.py" in yml and "sait/sisu/ryhmad.csv" in yml


# ---------------------------------------------------------------- leht „Kes mida teeb?“

def test_pealkirja_numbrid_tulevad_failist(A, sait):
    R = kmt.Ryhmad(A)
    ict, muud = R.inimene(kmt.TOOL, "ISCO_ICT"), R.inimene(kmt.TOOL, "ISCO_ICTX")
    h1 = tekst(re.search(r"<h1>(.*?)</h1>", sait["kes-mida-teeb.html"], re.S).group(1))
    assert f"{kmt.p0(ict)}% IT-spetsialistidest" in h1 and f"{kmt.p0(muud)}% teistest töötajatest" in h1
    # „igas rühmas ELi keskmisest ees“ on arvutatud: kui üks rühm jääb alla, muutub sõna
    read = kmt.inimeste_read(R, kmt.TOOL, ["ISCO_ICT", "ISCO_ICTX", "ISCO0_5", "ISCO6_9"])
    assert (kmt.ees_sona(read) == "igas rühmas") == all(r[2] > r[3] for r in read)
    assert kmt.ees_sona(read) + " ELi keskmisest ees" in tekst(sait["kes-mida-teeb.html"])
    alla = [(n, a, 1.0, 5.0, f) for n, a, _ee, _el, f in read[:1]] + read[1:]
    assert kmt.ees_sona(alla) == "kolmel rühmal neljast"
    assert kmt.ees_sona([(n, a, 1.0, 5.0, f) for n, a, _ee, _el, f in read]) == "mitte üheski rühmas"


def test_tahvli_sona_ja_number_klapivad(A, sait):
    R = kmt.Ryhmad(A)
    tahvel = jaotis(sait["kes-mida-teeb.html"], "tahvel")
    for ryhm, naitaja in (("ISCO_ICT", kmt.TOOL), ("ISCO_ICTX", kmt.TOOL), ("ISCO6_9", kmt.TOOL), ("STUD", kmt.OPPES), ("UNE", kmt.KASUTAS)):
        v = R.inimene(naitaja, ryhm)
        assert f"<b>{kmt._vaike(v)}</b><span class=\"vt-n\">{kmt.p0(v)}%</span>" in tahvel, ryhm
    assert kmt._vaike(7.9) == "Alla kümnendiku" and kmt._vaike(30.3) == "Umbes kolmandik"
    # Ettevõtete ja avaliku sektori rida ütleb, et see on teine küsitlus
    assert "eri küsitlusest" in tekst(tahvel) and "Teine küsitlus ja teine kogum" in tahvel


def test_eesti_el_ja_soome_on_samast_aastast(A, sait):
    with open(lae_ryhmad.FAIL, encoding="utf-8") as f:
        read = [r for r in csv.DictReader(f) if r["allikas"] == "Eurostat"]
    for tabel in {r["tabel"] for r in read}:
        assert len({r["aasta"] for r in read if r["tabel"] == tabel}) == 1, tabel  # üks aasta tabeli kohta, kõigil riikidel sama
    h = sait["kes-mida-teeb.html"]
    for sid in ("ametid", "seisund", "alad"):
        osa = jaotis(h, sid)
        assert "samast küsitlusest" in osa and "Näita andmetabelit" in osa and 'class="allikas"' in osa, sid
        assert osa.count('class="tapp ee"') >= 4, sid


def test_puuduv_soome_arv_jatab_margi_ara_ja_tuhja_rida_ei_tehta(A):
    B = dict(A, ryhmad=[r for r in A["ryhmad"] if not (r["tabel"] == "isoc_ai_iaiu" and r["ryhm"] == "ISCO6_9" and r["geo"] == "FI")
                        and not (r["tabel"] == "isoc_ai_iaiu" and r["ryhm"] == "ISCO0_5" and r["geo"] == "EU27_2020")])
    R = kmt.Ryhmad(B)
    read = kmt.inimeste_read(R, kmt.TOOL, ["ISCO_ICT", "ISCO0_5", "ISCO6_9"])
    assert [r[0] for r in read] == ["IT-spetsialistid", "Oskus- ja lihttööametid"]  # ELi arvuta rida jääb välja
    assert read[1][4] is None
    h = kmt.punktiread(read)
    assert h.count('class="tapp ee"') == 3 and h.count('class="tapp fi"') == 2  # 2 rida + legend; Soome märk ainult ühel real
    with pytest.raises(andmekiht.AndmeViga):
        kmt.Ryhmad(dict(A, ryhmad=[]))


def test_ettevotete_2026_arvu_ei_vorrelda_2025_aastaga(A, sait):
    R = kmt.Ryhmad(A)
    v25, v26 = R.vaja("IT149", "E_AI_TANY", "tegevusala", "TOTAL", aasta=2025), R.vaja("IT1490", "E_AI_TANY", "tegevusala", "TOTAL")
    h = sait["ettevotted.html"]
    muutus = jaotis(h, "muutus")
    hantel, uus = muutus.split('aria-labelledby="g-uus"')
    # Hantel on 2024 → 2025 tabeli IT149 sees; 2026. aasta number on ainult eraldi joonisel
    assert f"{komp(R.vaja('IT149', 'E_AI_TANY', 'tegevusala', 'TOTAL', aasta=2024))} → {komp(v25)}" in hantel
    assert "2024 → 2025" in hantel and "2026" not in re.search(r'<div class="ribad hantlid kmt".*?</div></div>', hantel, re.S).group(0)
    assert f"{komp(v26)}%" in uus and "Varasemate aastatega ei võrrelda" in uus and "IT1490" in uus
    # Kusagil lehel ei ole 2025 → 2026 muutust ega kasvu protsendipunktides nende kahe arvu vahel
    koik = tekst(h) + tekst(sait["kes-mida-teeb.html"])
    assert f"{komp(v25)} → {komp(v26)}" not in koik and komp(v26 - v25) + " protsendipunkti" not in koik
    assert "ei võrrelda" in tekst(jaotis(sait["kes-mida-teeb.html"], "alad"))


def komp(v):
    from komponendid import pr
    return pr(v)


def test_ettevotete_ploki_vastus_on_arvutatud(A):
    plokid = dict((k, h) for k, _l, h in kmt.ettevotete_plokid(A))
    assert set(plokid) == {"muutus", "milleks"}
    R = kmt.Ryhmad(A)
    # Kasvuks loetakse muutus üle piiri; arv pealkirjas tuleb samadest ridadest, mis on joonisel
    alad = [(g, R.v("IT149", "E_AI_TANY", "tegevusala", g, aasta=2024), R.v("IT149", "E_AI_TANY", "tegevusala", g, aasta=2025)) for g in kmt.POHIALAD + ["K"]]
    kasvas = sum(v1 - v0 > kmt.PIIR_MUUTUS for _, v0, v1 in alad)
    from abi import SEESTYTLEV, sonaga
    assert f"Kasutus kasvas {sonaga(kasvas, 'alaleytlev')} tegevusalal {SEESTYTLEV[len(alad)]}" in tekst(plokid["muutus"])
    # Otstarbe jagaja on kõik ettevõtted ja see on kirjas; takistuste juures on aasta ja kogum
    assert "mitte ainult tehisaru kasutajad" in plokid["milleks"] and "Uuemat aastat selle küsimuse kohta" in plokid["milleks"]
    # Kui otstarbe ridu ei ole, plokki ei tehta (tühja plokki ei näidata)
    B = dict(A, ryhmad=[r for r in A["ryhmad"] if not r["naitaja"].startswith("E_AI_P")])
    assert [k for k, *_ in kmt.ettevotete_plokid(B)] == ["muutus"]


def test_kaks_liigitust_on_eraldi_sonastikes():
    # Sama täht tähendab EMTAK 2008 ja EMTAK 2025 liigituses eri tegevusala: nimed ei tohi seguneda
    assert kmt.EMTAK2008["J"] == "Info ja side" and kmt.EMTAK2025["J"].startswith("Kirjastamine")
    assert kmt.EMTAK2008["M"].startswith("Kutse-") and kmt.EMTAK2025["M"] == "Kinnisvara" and kmt.EMTAK2025["N"].startswith("Kutse-")
