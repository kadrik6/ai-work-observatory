"""Saidi (sait/) põhireeglid: pealkirjade arvud tulevad andmetest ja eri klassid ei ole ühel teljel."""

import csv
import re
from pathlib import Path

import pytest

from sait_abi import EB, INIM, JUUR, _jaotis, _muudetud, ehita, tekst
import andmekiht
import komponendid
import lehed_teemad
import lehed_ulevaade
import lehed_usaldus
import lehed_uudised
import pealkiri


def test_igal_vaatlusel_on_klass_ja_allikas(A):
    assert A["vaatlused"]
    for v in A["vaatlused"]:
        assert v["klass"] in andmekiht.KLASSID
        assert v["url"].startswith("http")


def test_iga_2026_number_saab_moodiku_kataloogist(A):
    uued = [r for r in csv.DictReader(open(JUUR / "allikad" / "numbrid-2026.csv", encoding="utf-8")) if r["vaartus"]]
    for r in uued:
        v = [x for x in A["vaatlused"] if x["naitaja"] == r["naitaja"] and x["geo"] == r["riik"] and x["aasta"] == int(r["aasta"])
             and x["klass"] != "alus"]
        assert v, f"{r['naitaja']} {r['riik']} {r['aasta']} puudub vaatlustest"


def test_skaala_keeldub_eri_klassidest(A):
    segu = [andmekiht.leia(A, EB, "EE", 2025), andmekiht.leia(A, EB, "EE", 2026)]
    with pytest.raises(komponendid.VorreldavusViga):
        komponendid.ribad(segu, 50)
    skaalal, muud = komponendid.jaga_klassid(segu)
    assert [v["aasta"] for v in skaalal] == [2025] and [v["aasta"] for v in muud] == [2026]


def test_mall_kukub_kui_vaatlust_pole(A):
    with pytest.raises(andmekiht.AndmeViga):
        pealkiri.taida("{ettevotete-tehisaru-kasutus|XX|2025|p1}", A)


def test_ummardus_pooled_ules():
    assert komponendid.pr(19.95) == "20,0"
    assert pealkiri.pr(34.1, 0) == "34"


def test_h1_numbrid_on_samad_mis_andmetes(A, sait):
    vaated = ehita.lae_vaated()
    for v in vaated:
        if v["olek"] != "valmis" or v["id"] in ("avaleht", "lahknevused"):  # nende h1 arvutatakse andmetest (ehita.ehita)
            continue
        if v.get("plokid_lehele"):  # 1.12.2026: vaatel pole oma lehte ega pealkirja, plokid on teise vaate lehel
            continue
        # Kadri 10.11.2026: pikk mall jaguneb „ ¦ “ kohalt lühikeseks h1-ks ja lead-iks; numbrid peavad olema nende kahe sees
        h1 = re.search(r'<h1>(.*?)</h1>(?:\s*<p class="lead">(.*?)</p>)?', sait[v["fail"]], re.S)
        h1 = h1.group(1) + " " + (h1.group(2) or "")
        for naitaja, geo, aasta, vorm in pealkiri.viited(v["h1"]):
            oodatud = pealkiri.vaartus(A, naitaja, geo, aasta, vorm)
            assert oodatud in tekst(h1), f"{v['fail']}: {naitaja} {geo} {aasta} = {oodatud} puudub pealkirjast"


def test_eurostati_skaalal_on_ainult_el_riigid(A, sait):
    h = sait["ettevotted.html"]
    graafik = h.split('id="g-kasutus"')[1].split("</figure>")[0]
    for riik in ("Norra", "Ühendkuningriik", "Kanada"):
        assert riik not in graafik


def test_alus_ja_sama_tohivad_olla_uhel_teljel_osaliselt_mitte():
    alus = {"klass": "alus", "naitaja": "n", "geo": "EE", "aasta": 2025}
    komponendid.uks_klass([alus, dict(alus, klass="sama", geo="NO")])
    with pytest.raises(komponendid.VorreldavusViga):
        komponendid.uks_klass([alus, dict(alus, klass="osaliselt", geo="DK")])


@pytest.mark.parametrize("vid, vana, uus, ehitaja", [
    ("avalik-sektor", "Iga neljas", "Iga kolmas", lehed_teemad.avalik_sektor),
    ("lahknevused", "Eurostati ja Statistikaameti", "Eurostati ja OECD", lehed_usaldus.lahknevused),
    ("reeglid", "2.12.2027", "2.08.2027", lehed_teemad.reeglid),
    ("kuidas", "21 allikast", "20 allikast", lehed_usaldus.kuidas),
])
def test_pealkiri_mida_mall_ei_kata_kontrollitakse_andmetest(A, vid, vana, uus, ehitaja):
    with pytest.raises(andmekiht.AndmeViga):
        ehitaja(A, _muudetud(vid, vana, uus), ehita.lae_vaated())


def test_kuu_seesytlev_on_eesti_keeles():
    assert [lehed_ulevaade.kuu_seesytlev(f"2026-{k:02d}") for k in (3, 5, 9)] == ["märtsis", "mais", "septembris"]


def test_eemaldatud_joonised_ei_ole_saidil(sait):
    """Kadri 2.12.2026: need joonised on saidilt ära (maakonnad, tööpakkumised portaalides, Harjumaa ja üks tööandja)."""
    for f, h in sait.items():
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))
        for vana_h in ("Kus: osa kõigist vabadest ametikohtadest", "Mitu tööpakkumist on portaalides",
                         "valdkonna ja asukoha järgi", "oli CV Keskuses", "on ühelt tööandjalt", "kõigist töökuulutustest"):
            assert vana_h not in t, (f, vana_h)
        for ank in ("toopakkumised", "tk-kus", "tk-yks"):
            assert f'id="{ank}"' not in h, (f, ank)


# ---- Lihtsustamine (Kadri 7.11.2026: „liiga palju infot ühel valgel taustal … teksti on liiga palju“) ----

def test_faktid_peidavad_neutraalsed_taepsustused():
    h = komponendid.faktid([("Piirang", "", "p"), ("Kontrollimata", "risk", "k"), ("Ümardus", "", "u")])
    nahtav, peidus = h.split("<details", 1)
    assert "Kontrollimata" in nahtav and "Piirang" not in nahtav
    assert "<summary>Täpsustused: piirang, ümardus</summary>" in peidus
    ainult_neutraalne = komponendid.faktid([("EL", "", "x"), ("Siht", "", "y")])
    assert ainult_neutraalne.startswith('<ul class="faktid"><li><span class="mark-l ">EL</span>')
    assert "Täpsustused: siht" in ainult_neutraalne
    assert "<details" not in komponendid.faktid([("Piirang", "", "p")], koik_lahti=True)


def test_allikad_ja_kuupaevad_iga_tabel_eraldi(sait):
    # Kadri 26.11.2026: avalehel on iga numbri allikas, tabel ja allika viimane uuendus, uusim üleval; hiline uuendus
    # (IT1490 avaldati 16.09, uuendati 21.10) on näha. Päise kuupäevarida („Numbrid … · uudised …“) on kõigilt lehtedelt ära.
    import csv as _csv
    from datetime import date as _d
    for f, h in sait.items():
        if f.endswith(".html"):
            assert 'class="seis"' not in h and "Numbrid " not in re.search(r"<header.*?</header>", h, re.S).group(0), f
    p = re.search(r'<details class="allikad-l">.*?</details>', sait["uudised.html"], re.S).group(0)
    kp_ = re.findall(r'<li><time datetime="(\d{4}-\d{2}-\d{2})">', p)
    assert len(kp_) >= 9 and kp_ == sorted(kp_, reverse=True), kp_
    U = {(r["allikas"], r["tabel"]): r["uuendatud"]
         for r in _csv.DictReader(open(Path(__file__).resolve().parents[1] / "sait" / "sisu" / "tabelite-uuendused.csv", encoding="utf-8"))}
    for (allikas, tabel), k in U.items():
        li = re.search(rf'<li><time datetime="{k}">[^<]*</time>(?:(?!</li>).)*>{tabel}</a>', p, re.S)
        assert li, (allikas, tabel, k)
    assert "une_rt_m</a> · Eesti uusim kuu: " in p
    # 15:21: iga rea nimi viib saidil selle numbri juurde (leht ja ankur on olemas)
    for leht, ank in re.findall(r'<li><time[^>]*>[^<]*</time><span><b><a href="([a-z-]+\.html)#([a-z0-9-]+)">', p):
        assert f'id="{ank}"' in sait[leht], (leht, ank)
    assert len(re.findall(r'<li><time[^>]*>[^<]*</time><span><b><a href="[a-z-]+\.html#', p)) == len(kp_)
    for k in kp_:
        assert _d.fromisoformat(k) <= _d.today()
    if U[("Statistikaamet", "IT1490")] > "2026-09-16":
        assert "uuendati hiljem, esmalt 16.09.2026" in p


def test_sait_ei_tee_ise_vigu_mille_eest_hoiatab(sait):
    # Sisuloogika läbivaatus 9.11.2026 (Kadri „jah“): sait ei tohi teha samu vigu, mida ta väidete kontrollis parandab
    avaleht, ettevotted = (tekst(sait[f]) for f in ("index.html", "ettevotted.html"))
    # 2025 ja 2026 on eri klassifikaatoriga: ettevõtete kasvu ei arvutata
    assert "aastaga ei võrrelda" in tekst(_jaotis(sait["uudised.html"], "teemad").split('href="ettevotted.html"')[1].split("</tr>")[0])
    assert "aastaga ei võrrelda" in tekst(_jaotis(sait["ettevotted.html"], "tahvel").split("Kui paljud kasutavad?")[1].split("</tr>")[0])
    # number on vähemalt 10 hõivatuga ettevõtete kohta
    assert "vähemalt 10 hõivatuga Eesti ettevõtetest" in tekst(re.search(r"<h1[^>]*>(.*?)</h1>", sait["ettevotted.html"], re.S).group(1))
    # registriandmete seos, mitte põhjus
    assert "tõstab tootlikkust" not in avaleht
    # tööl kasutamine on kõigi 16–74-aastaste osa
    assert "16–74-aastastest" in tekst(_jaotis(sait[INIM], "sada"))  # 1.12.2026 (O3): Inimeste plokk on lehe „Kes mida teeb?“ üksikasjades
    # hangete aastaid veel ei võrrelda
    assert "2025 kokku" not in avaleht


def test_pealkirjad_on_luhikesed(sait):
    """Kadri 10.11.2026: pealkirjad olid liiga pikad ja lärmakad. h1 on lühike vastus, detail on lead-is või h2 all."""
    for f, h in sait.items():
        if not f.endswith(".html"):
            continue
        assert "¦" not in h, f
        h1 = tekst(re.search(r"<h1>(.*?)</h1>", h, re.S).group(1)).strip()
        assert len(h1) <= 80, (f, len(h1), h1)
    import kest
    proov = kest.lyhenda_pealkirjad('<h1>Lühike ¦ detail</h1>\n<p class="lead">Lead.</p><h2 id="x">Kaks ¦ <b>teine</b></h2>')
    assert '<h1>Lühike</h1>\n<p class="lead">Detail. Lead.</p>' in proov and '<p class="h-lisa"><b>Teine</b>.</p>' in proov


def test_jaotusriba_ei_luba_ule_saja_protsendi():
    import too_tahvel
    with pytest.raises(andmekiht.AndmeViga):
        too_tahvel.jaotusriba([("s", 70), ("m", 40)], "liiga palju")


def test_tahvli_sonade_piirid():
    """Sõna tuleb numbrist kindla piiriga (piirid on Claude'i valik, kirjas failis UUENDUSED.md 26.11.2026)."""
    import avalik_tahvel
    import hanked_tahvel
    import teema_tahvel as tt_
    osa = {0.9: "Umbes iga 100.", 4.7: "Umbes iga 20.", 13: "Umbes iga 8.", 20: "Umbes iga viies", 24: "Umbes veerand", 28: "Umbes veerand",
           33: "Umbes kolmandik", 36.9: "Umbes kolmandik", 44: "Alla poole", 50: "Umbes pooled", 60: "Üle poole", 65: "Umbes kaks kolmandikku",
           75: "Umbes kolmveerand", 83: "Enamik", 97: "Peaaegu kõik", "28": "Umbes veerand"}
    assert {p: tt_.sona_osa(p) for p in osa} == osa
    for vale in (-1, 101, None, "palju"):
        with pytest.raises(andmekiht.AndmeViga):
            tt_.sona_osa(vale)
    assert [tt_.sona_koht(k, 27) for k in (2, 3, 4, 9, 10, 18, 19, 27)] == ["Esikolmikus"] * 2 + ["Esimeses kolmandikus"] * 2 + ["Keskmiste seas"] * 2 + ["Viimases kolmandikus"] * 2
    with pytest.raises(andmekiht.AndmeViga):
        tt_.sona_koht(28, 27)
    assert [tt_.sona_muutus(v, 1, "kasvab", "kahaneb", "sama") for v in (6.5, 0.9, -0.1, -1.0)] == ["kasvab", "sama", "sama", "kahaneb"]
    assert [avalik_tahvel.sona_kord(41, kr) for kr in (0, 8, 33)] == ["kõigil oli", "enamikul oli", "enamikul veel mitte"]
    with pytest.raises(andmekiht.AndmeViga):
        avalik_tahvel.sona_kord(41, 42)
    assert [avalik_tahvel.sona_raha(p) for p in (83, 55, 20)] == ["Peamiselt ELilt", "Üle poole ELilt", "Osaliselt ELilt"]
    assert [hanked_tahvel.sona_hankijad(p) for p in (60, 44, 20)] == ["Peamiselt mõni suur hankija", "Suur osa vähestelt hankijatelt", "Paljud eri hankijad"]


def test_pealkirjades_pole_moju_eitust(sait):
    """Kadri 28.11.2026: „Kuidas siin saab väita, et ei mõjuta?“ Statistiline mittetulemus ei ole tõend, et mõju pole.
    Ükski h1/h2 ei ütle „pole mõju“ ega „mõju … veel mitte“; öeldakse, mida andmed veel ei näita."""
    for f, h in sait.items():
        if not f.endswith(".html"):
            continue
        for t in re.findall(r"<h[12][^>]*>(.*?)</h[12]>", h, re.S):
            t = tekst(t)
            assert not re.search(r"pole mõju|mõju\w* (?:veel )?(?:pole|mitte)|mõju töökohtadele veel mitte", t, re.I), (f, t)


def test_terve_lause_ei_jata_poolikut_lauset():
    """A5: koguja lõikas kokkuvõtte kindla märgi kohalt („… kontrollitud. T“)."""
    assert lehed_uudised.terve_lause("Esimene lause. Teine lause on pikk. T") == "Esimene lause. Teine lause on pikk."
    assert lehed_uudised.terve_lause("Terve lause.") == "Terve lause."
    assert lehed_uudised.terve_lause("Ilma punktita lõpp") == "Ilma punktita lõpp…"
    assert lehed_uudised.terve_lause("") == ""
