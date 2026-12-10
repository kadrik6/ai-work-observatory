"""Rühmalehed „Kontoritöö ja spetsialistid“ ning „Õppijad ja tööotsijad“ (uus ülesehitus, teine ring, 30.11.2026).

Kontrollib: numbrid ja pealkirjade sõnad tulevad failist sisu/ryhmad.csv; leht on Eesti kohta ja teised riigid on ainult
ELi võrdluses klõpsu taga; jagaja sobib küsimusega; mittekasutamise põhjuseid ei liideta ja avaldamata lahtrit ei tuletata.
"""
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(JUUR / "sait"))
import andmekiht  # noqa: E402
import kes_mida_teeb as kmt  # noqa: E402
import lae_ryhmad  # noqa: E402
import ryhmalehed as rl  # noqa: E402
from andmekiht import AndmeViga  # noqa: E402
from komponendid import pr  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_ryhm", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

KONTOR, OPPIJAD = "kontoritoo.html", "oppijad.html"


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="module")
def sait(A, tmp_path_factory):
    kaust = tmp_path_factory.mktemp("ryhm")
    return {f: (kaust / f).read_text(encoding="utf-8") for f in ehita.ehita(kaust, A)}


def tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


def jaotis(h, sid):
    return h.split(f'id="{sid}"')[1].split("</section>")[0]


def h1(h):
    return tekst(re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S).group(1)).strip()


def ilma_klopsuta(h):
    """Vaate „Kokkuvõte“ nähtav sisu: ilma kokkupandud plokkide, analüüsivaate tabeli ja allikate loendita."""
    m = h.split("<main")[1].split("</main>")[0].split('id="t-allikad"')[0]
    m = re.sub(r'<div class="v-analuus">.*?</section>', "</section>", m, flags=re.S)
    return re.sub(r"<details.*?</details>", "", m, flags=re.S)


# ---------------------------------------------------------------- laadija

def test_laadija_votab_mittekasutamise_pohjused_ja_jatab_avaldamata_lahtri_valja():
    d = {"id": ["Näitaja", "Isikute rühm", "Tehisintellekti mittekasutamise põhjus", "Vaatlusperiood"], "size": [1, 2, 2, 2],
         "dimension": {"Näitaja": {"category": {"index": {"PC_IND": 0}}},
                       "Isikute rühm": {"category": {"index": {"SAL_SELF_FAM": 0, "UNE": 1}}},
                       "Tehisintellekti mittekasutamise põhjus": {"category": {"index": {"II_IUAIR_0": 0, "II_IUAIR_2": 1}}},
                       "Vaatlusperiood": {"category": {"index": {"2025": 0, "2026": 1}}}},
         "value": [40.6, 21.7, 11.3, 5.7, 39.5, 19.0, 14.6, None]}
    read = lae_ryhmad.sa_inimesed("IT72", d, "2026-09-10", "Tehisintellekti mittekasutamise põhjus")
    x = {(r["ryhm"], r["naitaja"], r["aasta"]): r["vaartus"] for r in read}
    assert x[("SAL_SELF_FAM", "I_IUAIR_0", 2026)] == 21.7 and x[("UNE", "I_IUAIR_2", 2025)] == 14.6
    assert ("UNE", "I_IUAIR_2", 2026) not in x and len(read) == 7  # avaldamata lahter ei ole null ega tühi rida
    assert {r["tabel"] for r in read} == {"IT72"} and {r["liik"] for r in read} == {"inimesed"}
    assert ("IT72", 2, "Tehisintellekti mittekasutamise põhjus") in lae_ryhmad.SA_INIMESED


def test_failis_on_hoivatute_pohjused_kahe_aasta_kohta(A):
    R = kmt.Ryhmad(A)
    assert R.aasta["IT72"] == R.aasta["IT71"]
    for kood in ("I_IUAIR_0", "I_IUAIR_2"):
        v0, v1 = rl._vaja(R, "IT72", kood, "SAL_SELF_FAM")
        assert 0 < v1 < v0 < 100, kood


# ---------------------------------------------------------------- menüü ja pealkirjad

def test_lehed_on_menuus_kes_mida_teeb_ja_pealkiri_tuleb_failist(A, sait):
    R = kmt.Ryhmad(A)
    for f, nimi in ((KONTOR, "Kontoritöö ja spetsialistid"), (OPPIJAD, "Õppijad ja tööotsijad")):
        h = sait[f]
        assert '<a href="kes-mida-teeb.html" aria-current="page">Kes mida teeb?</a>' in h, f
        assert f'<a href="{f}" aria-current="page">{nimi}</a>' in h, f
        assert f"<title>{nimi} · Tehisaru seire</title>" in h and "pealkiri arvutatakse" not in h, f
        assert len(h1(h)) <= 80, f
    v = R.inimene(kmt.TOOL, "ISCO0_5")
    assert h1(sait[KONTOR]) == f"Kontori- ja teenindusametites kasutab tehisaru tööl {kmt.p0(v)}%"
    s1, u1 = R.eesti_vaja(kmt.KASUTAS, "STUD")[1], R.eesti_vaja(kmt.KASUTAS, "UNE")[1]
    s0, u0 = R.eesti_vaja(kmt.KASUTAS, "STUD")[0], R.eesti_vaja(kmt.KASUTAS, "UNE")[0]
    # 9.12.2026 (pealkirjade läbivaatus): aasta varasem tase on pealkirjas, sest töötute muutus on lehe suurim
    assert h1(sait[OPPIJAD]) == (f"Tehisaru kasutab {kmt.p0(s1)}% õppijatest ja {kmt.p0(u1)}% töötutest; "
                                 f"aasta varem {kmt.p0(s0)}% ja {kmt.p0(u0)}%")
    # ülevaatelt pääseb mõlemale lehele. 1.12.2026 (otsus O3): kõigi inimeste plokid on ülevaate lehe üksikasjades,
    # oma lehte neil ei ole; lingid viivad kokkupandud tahvli juurde, mille sait.js avab
    yle = sait["kes-mida-teeb.html"]
    for f in (KONTOR, OPPIJAD, "kes-mida-teeb.html#i-tahvel"):
        assert f'href="{f}' in yle.split("<main")[1], f
    assert "inimesed.html" not in sait and 'id="i-tahvel"' in yle and "inimesed.html" not in yle
    for f in (KONTOR, OPPIJAD):
        assert 'href="kes-mida-teeb.html#i-tahvel">kõik inimesed</a>' in sait[f].split("<main")[1], f
        assert "inimesed.html" not in sait[f], f


# ---------------------------------------------------------------- Eesti ees, teised riigid klõpsu taga

def test_eesti_on_ees_ja_teised_riigid_ainult_vordluses(sait):
    """Kadri 30.11.2026: leht on Eesti kohta; ELi keskmine ja Soome ainult plokis „Võrdlus ELiga“ klõpsu taga."""
    for f in (KONTOR, OPPIJAD):
        nahtav = tekst(ilma_klopsuta(sait[f]))
        assert "Soome" not in nahtav and "ELi keskmine" not in nahtav, f
        assert "ELi keskmine" in sait[f].split('<div class="v-analuus">')[1].split("</section>")[0], f  # analüüsivaates on võrdlus veeruna
        assert sait[f].count("Võrdlus ELiga, ") >= 1 and 'class="kmt-vrd"' in sait[f], f
        for m in re.finditer(r'<h3 class="kmt-vrd">', sait[f]):  # iga võrdlus on kokkupandud ploki sees
            enne = sait[f][:m.start()]
            assert enne.count("<details") > enne.count("</details>"), f
        assert h1(sait[f]).count("EL") == 0 and "Soome" not in h1(sait[f]), f


# ---------------------------------------------------------------- kontoritöö: kolm küsimust

def test_kontoritoo_tahvel_vastab_kolmele_kusimusele_oige_jagajaga(A, sait):
    R = kmt.Ryhmad(A)
    h = sait[KONTOR]
    tahvel = jaotis(h, "tahvel")
    assert re.findall(r'<span class="vt-k">([^<]+)</span>', tahvel) == ["Kui paljud kasutavad tehisaru tööl?", "Mis on aastaga muutunud?", "Mis takistab?"]
    t0, t1 = R.eesti_vaja(kmt.TOOL, "SAL_SELF_FAM")
    amet = R.inimene(kmt.TOOL, "ISCO0_5")
    kokku = R.inimene(kmt.KASUTAS, "ISCO0_5")
    assert f"<b>Kasv {kmt.p0(t1 - t0)} punkti</b>" in tahvel and f"kõik hõivatud tööl, {R.aasta['IT71']}; aasta varem {kmt.p0(t0)}%" in tahvel
    # muutus on hõivatute kohta ja leht ütleb, miks mitte ametirühma kohta
    assert "Ametirühmade lõiget Statistikaamet ei avalda" in tahvel and "ametirühmade kohta uuemat ei ole" in tekst(h)
    # tööl kasutajad on kasutajate osa: vahe on arvutatud samast rühmast ja küsitlusest
    assert f"{kmt.p0(amet)}%; veel {kmt.p0(kokku - amet)}% kasutab seda ainult väljaspool tööd" in tekst(jaotis(h, "ametis"))
    assert "IT-spetsialistid on selle rühma sees" in h and "it-spetsialistid" not in h
    assert "it-spetsialistid" not in sait["kes-mida-teeb.html"]  # sama viga oli ülevaate tahvli märkuses (str.capitalize)
    # takistus: suurim põhjus tuleb failist, jagaja on kõik hõivatud
    v0, v1 = rl._vaja(R, "IT72", "I_IUAIR_0", "SAL_SELF_FAM")
    mitte = 100 - R.eesti_vaja(kmt.KASUTAS, "SAL_SELF_FAM")[1]
    assert v1 > mitte / 2 and "<b>Enamasti puudub vajadus</b>" in tahvel and f'<span class="vt-n">{kmt.p0(v1)}%</span>' in tahvel
    tak = jaotis(h, "takistab")
    assert f"Tehisaru ei kasutanud {R.aasta['IT71']}. aastal {kmt.p0(mitte)}% hõivatutest" in tekst(tak)
    assert "% kõigist hõivatutest" in tak and "Jagaja on kõik hõivatud, mitte ainult mittekasutajad" in tak
    assert "osa inimesi on mitme põhjuse all" in tak and "lahknevus on selgitamata, seepärast neid kahte allikat ei võrrelda" in tekst(tak)
    assert "Kuna mittekasutajaid" not in tak  # kaks fakti kõrvuti, põhjust ei väideta
    assert f">{pr(v0)}<" in tak and f">{pr(v1)}<" in tak


def test_takistuse_sona_on_arvutatud(A):
    read = [("I_IUAIR_0", "Puudus vajadus", 40.0, 10.0), ("I_IUAIR_2", "Puudus oskus", 11.0, 9.0)]
    assert rl._takistuse_sona(read, 30)[0] == "Kõige sagedamini puudub vajadus"  # 10 ei ole üle poole 30-st
    assert rl._takistuse_sona(read, 18)[0] == "Enamasti puudub vajadus"
    read = [("I_IUAIR_0", "Puudus vajadus", 40.0, None), ("I_IUAIR_2", "Puudus oskus", 11.0, 9.0)]
    assert rl._takistuse_sona(read, 10) == ("Enamasti puudub oskus", "I_IUAIR_2", 9.0)  # avaldamata põhjust ei arvestata
    with pytest.raises(AndmeViga):
        rl._takistuse_sona([("I_IUAIR_0", "Puudus vajadus", 40.0, None)], 10)
    assert rl._muutuse_sona(33.1, 49.2) == "Kasv 16 punkti" and rl._muutuse_sona(50, 51) == "Peaaegu sama" and rl._muutuse_sona(50, 40) == "Langus 10 punkti"


# ---------------------------------------------------------------- õppijad ja tööotsijad

def test_oppijate_leht_naitab_kahte_aastat_ja_utleb_mida_ei_ole(A, sait):
    R = kmt.Ryhmad(A)
    h = sait[OPPIJAD]
    yn = R.aasta["IT71"]
    tahvel = jaotis(h, "tahvel")
    for ryhm, naitaja in (("STUD", kmt.KASUTAS), ("STUD", kmt.OPPES), ("UNE", kmt.KASUTAS)):
        v0, v1 = R.eesti_vaja(naitaja, ryhm)
        assert f'<span class="vt-n">{kmt.p0(v1)}%</span>' in tahvel and f"{yn}; aasta varem {kmt.p0(v0)}%" in tahvel, (ryhm, naitaja)
    milleks = jaotis(h, "milleks")
    for ryhm in ("STUD", "UNE"):
        for n in (kmt.KASUTAS, rl.ISIKLIK, kmt.TOOL, kmt.OPPES):
            v0, v1 = rl._vaja(R, "IT71", n, ryhm)
            assert f"{pr(v0)} → {pr(v1)}" in milleks, (ryhm, n)
    assert f"Töötutest {kmt.p0(rl._vaja(R, 'IT71', kmt.TOOL, 'UNE')[1])}% vastas, et kasutas tehisaru tööalaselt; küsitlus ei täpsusta" in milleks
    # avaldamata lahtrit ei tuletata: leht ütleb, et arvu ei ole
    tak = jaotis(h, "takistab")
    oskus = rl._paar(R, "IT72", "I_IUAIR_2", "UNE")
    if oskus[1] is None:
        assert "ei ole avaldatud" in tak and f"{yn}. aasta arvu Statistikaamet ei avaldanud" in tekst(tak)
    assert "% kõigist töötutest" in tak and "põhjuseid ei liideta" in tak
    piir = tekst(jaotis(h, "ei-naita"))
    assert "Küsitlus ei küsi, kas tehisaru kasutati töö otsimiseks" in piir and "Töötukassas arvel olijate arv on tööturu lehel" in piir
    assert 'href="too.html#reg-tootud"' in h and 'href="voimalus-teine-amet.html"' in h
    assert 'id="reg-tootud"' in sait["too.html"]


# ---------------------------------------------------------------- kaks vaadet

def test_kaks_vaadet_molemal_lehel_samade_numbritega(A, sait):
    R = kmt.Ryhmad(A)
    for f, paarid in ((KONTOR, [rl._vaja(R, "IT71", kmt.TOOL, "SAL_SELF_FAM"), rl._vaja(R, "IT72", "I_IUAIR_0", "SAL_SELF_FAM")]),
                      (OPPIJAD, [rl._vaja(R, "IT71", kmt.KASUTAS, "STUD"), rl._vaja(R, "IT71", kmt.KASUTAS, "UNE")])):
        tahvel = jaotis(sait[f], "tahvel")
        assert tahvel.count('data-vaade="kokku" aria-pressed="true"') == 1 and tahvel.count('<div class="v-analuus">') == 1, f
        kokku, analuus = tahvel.split('<div class="v-analuus">')
        for v0, v1 in paarid:
            assert f'<span class="vt-n">{kmt.p0(v1)}%</span>' in kokku and f">{pr(v1)}<" in analuus and f">{pr(v0)}<" in analuus, f
            assert f'{"▲" if v1 > v0 else "▼"}</span> {"+" if v1 >= v0 else "−"}{pr(abs(v1 - v0))}' in analuus, f
        assert "ei ole iseenesest hea ega halb" in analuus, f
    # analüüsivaade avab ka õppijate lehe võrdluse ELiga
    assert 'class="tt-pl v-ava"' in sait[OPPIJAD]
    assert "main details.v-ava" in (JUUR / "sait" / "sait.js").read_text(encoding="utf-8")


def test_puuduv_tabel_peatab_ehituse(A):
    B = dict(A, ryhmad=[r for r in A["ryhmad"] if not (r["tabel"] == "IT72" and r["ryhm"] == "SAL_SELF_FAM" and r["naitaja"] == "I_IUAIR_0")])
    R = kmt.Ryhmad(B)
    assert rl._paar(R, "IT72", "I_IUAIR_0", "SAL_SELF_FAM") == (None, None)
    with pytest.raises(AndmeViga):
        rl._vaja(R, "IT72", "I_IUAIR_0", "SAL_SELF_FAM")
