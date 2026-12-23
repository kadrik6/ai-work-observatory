"""Kontrollija 23.12.2026 leiud lehe koodis: iga parandus on siin testina, et sama viga tagasi ei tuleks.

Testid ei sõltu päevaste arvude väärtusest, vaid reeglist: arv peab tulema samast reeglist, mis on lehel kirjas.
"""
import datetime
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))
sys.path.insert(0, str(JUUR / "sait2"))

import andmekiht  # noqa: E402
import ehita2  # noqa: E402
import kontroll  # noqa: E402
import lehed2  # noqa: E402
import register  # noqa: E402

TANA = datetime.date(2026, 12, 23)


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    A = andmekiht.lae()
    v, N = ehita2.ehita(tmp_path_factory.mktemp("leiud") / "sait2", tana=TANA, A=A)
    return A, N, {p.name: p.read_text(encoding="utf-8") for p in Path(v).glob("*.html")}


def test_kasvavate_ametiryhmade_arv_jargib_kirjas_reeglit(sait):
    _, N, lehed = sait
    am = N["kasvavad-ametid"]
    R = am.lisa["R"]
    piiri_yle = [r for r in R["read"] if r["d"] > 0 and abs(r["d"]) >= 2 and abs(r["p"]) >= 10]
    assert int(am.vaartus) == len(piiri_yle), "arv peab olema kõik rühmad, mis ületavad rea nimes kirjas piiri"
    jaotis = re.search(r'<section[^>]*id="ametid".*?</section>', lehed["liikuda.html"], re.S).group(0)
    for r in piiri_yle:
        assert r["nimi"] in jaotis, f"joonisel puudub piiri ületanud rühm {r['nimi']}"
    if am.lisa["hype"]:
        assert "ühe aastaga" in jaotis and "ühe aastaga" not in am.mis


def test_avatud_ametite_vordluse_reegel_ja_ilo_link_on_numbri_all(sait):
    A, N, lehed = sait
    h = N["hoive-avatud"]
    assert "avaldab mõlemal aastal" in h.margus and "Kõigi hõivatute arvu järgi" in h.margus
    kogu = A["kokkupuude"]["aeg_kokku"][("EE", "T")]
    assert kogu[h.lisa["a1"]] > A["kokkupuude"]["aeg"][("EE", "T")][h.lisa["a1"]]["kokku"] * 0.99
    assert h.lisaallikas and "ilo.org" in h.lisaallikas[1]
    assert h.lisaallikas[1] in kontroll.numbri_vaide(h)["lingid"], "kontrollija peab nägema ka teist allikat"
    assert h.lisaallikas[1] in re.search(r'id="nr-hoive-avatud".*?</p></div>', lehed["too.html"], re.S).group(0)


def test_koondamisteadete_arvu_link_viib_failile_millest_arv_tuleb(sait):
    _, N, _ = sait
    ko = N["koondamisteated"]
    assert ko.url.endswith("tehisaru-seire/sait/sisu/uudised.jsonl")
    assert "45 päeva" in ko.margus and "arhiivist" in ko.margus


def test_statistikaameti_lingid_on_tootavad_aadressid(sait):
    """TT065 ja IT1490 vana aadress andis vea 500 (kontrollitud 23.12.2026). Võrku test ei kasuta: ta hoiab aadressi kuju."""
    _, _, lehed = sait
    koik = "\n".join(lehed.values())
    assert "registreeritud-tootus/TT065" not in koik and "infotehnoloogia-ettevottes" not in koik
    assert "sotsiaalelu__tooturg__tootud__luhiajastatistika/TT065" in register.TT065_URL
    assert "ettev%C3%B5tluses_lyhiraport_final.pdf" not in koik  # Arenguseire fail on aadressil, kus õ on kahest märgist


def test_tootubade_kohta_ei_ole_sona_tasuta(sait):
    """Eesti.ai projektide leht ega kokkuvõte ei ütle, et töötoad on tasuta (kontrollitud 23.12.2026)."""
    _, _, lehed = sait
    oppida = re.search(r'<section[^>]*id="oppida".*?</section>', lehed["suund.html"], re.S).group(0)
    assert "asuta" not in re.sub(r"<[^>]+>", " ", oppida)


def test_kuulutuse_silt_uus_tuleb_avaldamise_kuupaevast(sait):
    A, _, lehed = sait
    K = A["ai_kuulutused"]
    nadal = (datetime.date.fromisoformat(K["uuendatud"][:10]) - datetime.timedelta(days=6)).isoformat()
    uusi = sum(1 for r in K["kuulutused"] if (r.get("avaldatud") or "") >= nadal)
    jaotis = re.search(r'id="ai-kuulutused".*?</section>', lehed["laud-oskused.html"], re.S).group(0)
    assert "avaldatud viimase 7 päeva jooksul" in jaotis
    assert jaotis.count('class="u-l uus">uus<') == uusi


def test_saidist_ei_luba_linki_iga_numbri_juurde(sait):
    """Lause „link on iga numbri juures“ ei pidanud paika (kontrollija 23.12.2026). Tagasi tohib see tulla alles siis,
    kui inventuuris ei ole ühtki jaotist, kus on arv, aga allikareal linki ei ole."""
    A, N, lehed = sait
    for leht in lehed.values():
        assert "link on iga numbri juures" not in leht and "koos lingi ja kuupäevaga" not in leht


def test_kuni_yhe_tootajaga_ettevotete_lause_utleb_reegli(sait):
    _, _, lehed = sait
    assert "kuni ühe töötajaga ettevõttel müügitulu ei olnud" in lehed["ettevote.html"]
    assert "töötajate arvu ei ole, on arvestusest väljas" in lehed["ettevote.html"]


# ---------------------------------------------------------------- lõpptabeli leiud (23.12.2026 õhtu)

def _jaotis(lehed, leht, ank):
    return re.search(rf'<section[^>]*id="{ank}".*?</section>', lehed[leht], re.S).group(0)


def test_arendaja_juhtlause_arvud_lingivad_oma_uuringule(sait):
    A, _, lehed = sait
    s = _jaotis(lehed, "suund.html", "arendajale")
    lause = s.split('<div class="kaks">')[0]
    for arv, url in (("26% rohkem", "10.1287/mnsc.2025.00535"), ("19% aeglasemalt", "2507.09089")):
        assert re.search(rf'<a href="[^"]*{re.escape(url)}">(<b>)?{arv}', lause), f"{arv} ei lingi oma uuringule"
    with pytest.raises(andmekiht.AndmeViga):
        lehed2._uuring_arvuga([{"tulemus": "muu tulemus"}], "26% rohkem")


def test_oecd_vastuolus_hindamismeetodeid_ei_naidata(sait):
    _, _, lehed = sait
    h = lehed["laud-avalik.html"]
    assert "Protsess" in _jaotis(lehed, "laud-avalik.html", "teekond")
    assert "uhuslikustatud katse" not in h and "vaasikatse" not in h, "raporti tekst ja joonis on vastuolus (9% või 5%)"


def test_strateegia_vastus_ei_vaida_kes_on_uusim(sait):
    A, _, lehed = sait
    s = _jaotis(lehed, "reeglid.html", "strateegiad")
    assert "Uusima strateegia avaldas" not in s
    ee = {"aasta": "2030"}
    S = [{"riik": "Näidismaa", "url": "https://naide.ee/s", "sihid": [
        {"liik": "kasutus", "eesti": "tehisaru kasutavad ettevõtted (2025: 20%)", "vaartus": "60%", "aasta": 2030, "lk": 4}]}]
    assert "Näidismaa tahab, et <b>60% ettevõtetest</b>" in lehed2.strateegia_vastus(S, ee)
    assert "60%" not in lehed2.strateegia_vastus(S, {"aasta": "2035"})


def test_avatud_ametite_arvu_juures_on_arvutuskaik(sait):
    """Arv arvutatakse siin allikafailidest uuesti kirjas oleva reegliga; saidi arv peab sama tulema."""
    _, N, _ = sait
    h = N["hoive-avatud"]
    assert "ligikaudne" in h.margus and "ILO loendis" in h.margus
    sisu = JUUR / "sait" / "sisu"
    ryhm = {}
    for r in andmekiht.loe_csv(sisu / "ilo-kokkupuude-2025.csv"):
        ryhm.setdefault(r["isco4"][:2], []).append(r["aste"] in ("1", "2", "3", "4"))
    y = str(h.lisa["a1"])
    summa = sum(float(r[y]) * sum(ryhm[r["isco"][2:]]) / len(ryhm[r["isco"][2:]])
                for r in andmekiht.loe_csv(sisu / "eurostat-hoive-ametid-2021-2025.csv")
                if r["geo"] == "EE" and r["sugu"] == "T" and r[y] and r["isco"][2:] in ryhm)
    assert abs(summa - h.vaartus) < 0.05


def test_mudelipakkujate_arvudel_on_oma_allikaleht(sait):
    _, _, lehed = sait
    for leht, ank in (("laud-arendajad.html", "maailm-tooriistad"), ("laud-tooriistad.html", "l-ryhmad")):
        for rada in ("technology/data", "methodology"):
            assert f"survey.stackoverflow.co/2026/{rada}" in _jaotis(lehed, leht, ank)


# ---------------------------------------------------------------- 3. ringi leiud (PR 181, 23.12.2026)

def test_saidist_nimetab_ka_teise_allika_asutuse(sait):
    t = re.sub(r"<[^>]+>", "", _jaotis(sait[2], "saidist.html", "andmed"))
    loend = re.search(r"Allikad: ([^.]*(?:\.ee[^.]*)?)\.", t).group(1)
    assert "ILO" in loend.split(", ") and "juhtumid" not in loend


def test_mida_oppida_ei_vaida_et_baasoskustest_piisab(sait):
    """OECD ei ütle, et teistele „piisab“; raport ütleb, et enamik vajab digioskusi ja oskust andmeid kasutada."""
    pea = sait[2]["suund.html"].split('<section class="jaotis"')[0]
    assert "piisab" not in pea and "enamik töötajaid vajab" in pea


def test_mida_oppida_ei_naita_eksitavat_uhte_protsenti(sait):
    """Kadri 23.12.2026: „Alla 1% töötajatest, see on täielik absurdikas“. Arv on OECD raportis, aga käib programmeerimise ja
    mudelite arendamise kohta. Ilma selle selgituseta mõistab lugeja, et tehisaruoskusi pole peaaegu kellelgi vaja."""
    t = re.sub(r"<[^>]+>", "", sait[2]["suund.html"])
    assert not re.search(r"alla 1% töötaja|Edasijõudnud tehisaruoskus", t)
