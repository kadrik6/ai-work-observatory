"""Uudiste valikureegel saidil (Kadri 22.12.2026, otsusekaart „Jah, nii nagu dokumendis“).

Koguja kirjutab uudise reale välja `tase`: „sait“, „arhiiv“ või „välja“ (puuduv = „sait“). Sait näitab vaikimisi ainult
„sait“ ridu, „arhiiv“ on uudiste lehel valiku „Koos arhiiviga“ taga ja „välja“ ei jõua kuhugi. Suur uudis, voog, menüü
värskuse täpp, valdkonna arvud ning riigi otsused ja tähtajad võtavad ainult „sait“ read. Uuringu ja aruande silt ütleb
tõendi liigi, kui andmed seda ütlevad. Testid katavad mõlemad andmeseisud: fail ilma väljata `tase` ja fail koos sellega.
Testid ei käi võrgus.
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
import kaart  # noqa: E402
import lehed2  # noqa: E402
import uudisteleht  # noqa: E402
import vota_kaasa  # noqa: E402

# tests/kuld/ehita.py kannab sama moodulinime, seepärast laaditakse vana saidi generaator failiteelt
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_valik", JUUR / "sait" / "ehita.py")
vana_ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vana_ehita)

TANA = datetime.date(2026, 12, 22)
HILJEM = datetime.date(2027, 1, 5)  # näidise arhiiviread on vanemad kui 7 päeva
ARHIIVI_POHJUS = "taust: üksik juhtum või plaan välismaal"


def _rida(pealkiri, kuupaev, tase=None, **muu):
    r = {"kuupaev": kuupaev, "pealkiri": pealkiri, "pealkiri_et": pealkiri, "url": "https://example.org/" + pealkiri.replace(" ", "-"),
         "allikas": "Näidisallikas", "piirkond": "EE", "teema": "ai_too", "liik": "uudis", "kontrollitud": True}
    if tase is not None:
        r["tase"] = tase
    r.update(muu)
    return r


def _read_tasemega():
    return [
        _rida("Valitud uudis tarkvaraarendajatest", "2026-12-20", "sait", sektor="IT", suur=True, suur_pohjus="Eesti oma arv"),
        _rida("Valitud riigi otsus tähtajaga", "2026-12-18", "sait", teema="riik", tahtaeg="2027-01-15", asutus="Näidisministeerium"),
        _rida("Arhiivi uudis tarkvarafirmast", "2026-12-21", "arhiiv", sektor="IT", suur=True, valiku_pohjus=ARHIIVI_POHJUS + "."),
        _rida("Arhiivi riigi tähtaeg", "2026-12-19", "arhiiv", teema="riik", tahtaeg="2027-01-10", asutus="Teine asutus",
              valiku_pohjus="tööturu uudis ilma tehisaru seoseta"),
        _rida("Arhiivi õppimise uudis koolitusest", "2026-12-17", "arhiiv", valiku_pohjus="prognoos või ootuste küsitlus, mitte mõõtmine"),
        _rida("Välja jäetud arvamus", "2026-12-22", "välja", liik="arvamus", valiku_pohjus="arvamus ilma uue faktita"),
        _rida("Välja jäetud kordus", "2026-12-22", "valja"),
        _rida("Tasemeta uudis", "2026-12-16"),
        _rida("Tühja tasemega uudis", "2026-12-15", ""),
    ]


@pytest.fixture(scope="module")
def paris():
    return andmekiht.lae()


def _A(paris, read):
    """Päris andmekiht, mille uudised on asendatud näidisridadega (sama tee, mida käib andmekiht.lae)."""
    A = dict(paris)
    A["uudised"] = [dict(r) for r in read]
    A.pop("uudised_arhiiviga", None)
    # Näidisread ei ole kontrollija failis; test ei tohi sõltuda sellest, kas päris saidil on värav sees (23.12.2026)
    A["kontroll"] = {"varav": False, "korras": set(), "ootel": 0}
    andmekiht.jaga_tasemed(A)
    andmekiht.lisa_uuringu_sildid(A)
    return A


@pytest.fixture(scope="module")
def tasemega(paris):
    return _A(paris, _read_tasemega())


@pytest.fixture(scope="module")
def tasemeta(paris):
    return _A(paris, [{k: v for k, v in r.items() if k not in ("tase", "valiku_pohjus")} for r in _read_tasemega()])


def _read_lehel(leht):
    return re.findall(r"<li data-k=.*?</li>", leht[leht.index('<ul id="u-loend"'):leht.index('id="u-tyhi"')], flags=re.S)


# ---------------------------------------------------------------- andmekiht

def test_tasemed_jagunevad_ja_valja_ei_joua_kuhugi(tasemega):
    nimed = lambda v: [r["pealkiri"] for r in v]  # noqa: E731
    assert nimed(tasemega["uudised"]) == ["Valitud uudis tarkvaraarendajatest", "Valitud riigi otsus tähtajaga",
                                          "Tasemeta uudis", "Tühja tasemega uudis"]
    # „sait“ ja „arhiiv“ koos jäävad faili järjekorda (koondamisteadete loend võtab ettevõtte esimese rea)
    assert nimed(tasemega["uudised_arhiiviga"]) == [r["pealkiri"] for r in _read_tasemega() if "Välja" not in r["pealkiri"]]
    assert {r["tase"] for r in tasemega["uudised"]} == {"sait"}
    assert not any("Välja" in r["pealkiri"] for v in ("uudised", "uudised_arhiiviga") for r in tasemega[v])


def test_tasemeta_fail_naitab_koiki_ridu(tasemeta):
    """Repo fail enne esimest andmeuuendust: väli puudub, kõik read on „sait“ ja arhiivi ei ole."""
    assert len(tasemeta["uudised"]) == len(_read_tasemega()) == len(tasemeta["uudised_arhiiviga"])


@pytest.mark.parametrize("vigane", ["saidile", "ARHIVE", 1, True])
def test_tundmatu_tase_peatab_ehituse(paris, vigane):
    with pytest.raises(andmekiht.AndmeViga, match="tundmatu tase"):
        _A(paris, [_rida("Vigase tasemega uudis", "2026-12-20", vigane)])


def test_suur_uudis_on_ainult_valitud_real(tasemega):
    suured = [r["pealkiri"] for r in tasemega["uudised_arhiiviga"] if r.get("suur")]
    assert suured == ["Valitud uudis tarkvaraarendajatest"]


def test_ettevotte_valjajatmine_kehtib_ka_arhiivis(paris):
    nimi = next(iter(andmekiht.VALJA_ETTEVOTTED))
    A = _A(paris, [_rida("Arhiivi koondamine", "2026-12-01", "arhiiv", ettevote=nimi.upper()), _rida("Muu uudis", "2026-12-02", "sait")])
    andmekiht.jata_valja(A)
    assert [r["pealkiri"] for r in A["uudised_arhiiviga"]] == ["Muu uudis"]


def test_koondamisteated_loevad_arhiivi_aga_mitte_valja():
    """Eesti koondamisteadete loend on faktiloend, mitte uudiste valik: arhiivi rida loeb, välja jäetud rida mitte."""
    koond = lambda nimi, kuupaev, tase, arv: _rida(f"{nimi} koondab", kuupaev, tase, teema="koondamine",  # noqa: E731
                                                   ettevote=nimi, arv_eestis=arv, ai_roll="ei_maini")
    A = {"koondamised": {"rollid": {"ei_maini": "ei maini"}, "juhtumid": []},
         "uudised": [koond("Valitud AS", "2026-12-01", "sait", 30), koond("Arhiivi OÜ", "2026-12-02", "arhiiv", 5),
                     koond("Välja MTÜ", "2026-12-03", "välja", 7), koond("Arhiivi OÜ", "2026-12-10", "arhiiv", 9)]}
    andmekiht.jaga_tasemed(A)
    andmekiht.lisa_uudiste_koondamised(A)
    andmekiht.uuenda_koondamiste_arvud(A)
    J = {j["ettevote"]: j["arv_eestis"] for j in A["koondamised"]["juhtumid"]}
    assert J == {"Valitud AS": 30, "Arhiivi OÜ": 9}  # arhiivi jätku-uudis uuendab arvu nagu seni


# ---------------------------------------------------------------- uudiste leht

def test_uudiste_leht_tasemeta_andmetega_on_ilma_arhiivita(tasemeta):
    leht, h1 = uudisteleht.uudised_leht(tasemeta, None, TANA)
    assert 'id="u-arh"' not in leht and "data-tase" not in leht and "Kuidas seire uudiseid valib" not in leht
    assert "silt arhiiv" not in leht and "u-miks" not in leht and "u-arh-lisa" not in leht and "taust on arhiivis" not in leht
    assert "klõps avab kokkuvõtte täies pikkuses" in leht  # senine juhtlause jääb, kuni andmetes arhiivi ei ole
    assert len(_read_lehel(leht)) == len(_read_tasemega())
    assert "uusim <b>22.12.2026</b>" in h1


def test_pealkirja_kuupaev_ei_vaheta_kui_arhiivis_ei_ole_uuemat_rida(paris):
    read = [r for r in _read_tasemega() if not (r.get("tase") == "arhiiv" and r["kuupaev"] > "2026-12-20")]
    assert any(r.get("tase") == "arhiiv" for r in read)
    leht, h1 = uudisteleht.uudised_leht(_A(paris, read), None, TANA)
    assert "uusim <b>20.12.2026</b>" in h1 and "u-uusim" not in leht


def test_uudiste_leht_naitab_valitud_ridu_ja_hoiab_arhiivi_peidus(tasemega):
    leht, h1 = uudisteleht.uudised_leht(tasemega, None, HILJEM)
    read = _read_lehel(leht)
    arh = [r for r in read if 'data-tase="arhiiv"' in r]
    assert len(read) == 7 and len(arh) == 3
    assert "Välja jäetud" not in leht
    # pealkirja kuupäev on uusima VALITUD uudise oma; arhiivi uuem kuupäev on kaasas, et skript saaks selle vahetada,
    # kui lugeja lülitab sisse valiku „Koos arhiiviga“ (pealkiri ja loendi esimene rida peavad ütlema sama)
    assert 'uusim <b id="u-uusim" data-valik="20.12.2026" data-arh="21.12.2026">20.12.2026</b>' in h1  # 22.12 read on „välja“
    for r in arh:
        assert re.match(r'<li data-k="[a-z]+"(?: data-ala="[a-z ]+")? data-tase="arhiiv" hidden>', r), r[:120]
        assert '<span class="silt arhiiv">arhiiv</span>' in r
        assert 'class="silt suur"' not in r and 'class="tapp"' not in r and "suur" not in re.match(r"<li[^>]*>", r).group(0)
    for r in read:
        if r not in arh:
            assert "hidden" not in re.match(r"<li[^>]*>", r).group(0) and "silt arhiiv" not in r and "u-miks" not in r
    # arhiivi rea all on põhjus sõnadega (mitte ainult vihjena) ja lause lõpus on üks punkt
    assert '<small class="u-miks">Taust: üksik juhtum või plaan välismaal.</small>' in leht
    assert "Arhiivis: " not in leht  # märk „arhiiv“ on juba pealkirja kõrval
    assert "välismaal..<" not in leht
    assert '<label class="u-arh"><input type="checkbox" id="u-arh"> Koos arhiiviga</label>' in leht
    assert "<summary>Kuidas seire uudiseid valib?</summary>" in leht
    assert "Praegu on loendis 4 valitud uudist ning arhiivis 3." in leht
    # selgitus ei väida, et koondamise põhjus on tehisaru (ring 8: ettevõtte enda põhjendus ei ole tõend)
    selgitus = leht[leht.index('<details class="u-valik">'):leht.index("</details>", leht.index('<details class="u-valik">'))]
    assert "milles on juttu tehisarust" in selgitus and "tehisaru pärast" not in selgitus and "tehisaru tõttu" not in selgitus
    assert "Valikus on Eesti arvud, koondamised ja riigi otsused" in leht  # sõnastus muutus 24.12.2026 (ring 5)


def test_viimase_nadala_taust_on_naha_margiga_taust(paris):
    """Kadri 24.12.2026: kontrollitud taustauudis on 7 päeva vaikimisi loendis, siis läheb arhiivi."""
    read_sisse = [r for r in _read_tasemega() if not r["pealkiri"].startswith("Tasemeta") and r["pealkiri"] != "Tühja tasemega uudis"]
    read_sisse.append(_rida("Vana arhiivi lugu", "2026-12-15", "arhiiv", valiku_pohjus=ARHIIVI_POHJUS))
    leht, h1 = uudisteleht.uudised_leht(_A(paris, read_sisse), None, TANA)
    read = {re.search(r'<a href="[^"]*">([^<]*)', r).group(1): r for r in _read_lehel(leht)}
    varske = read["Arhiivi uudis tarkvarafirmast"]
    assert 'data-tase="taust"' in varske and "hidden" not in re.match(r"<li[^>]*>", varske).group(0)
    assert '<span class="silt arhiiv">taust</span>' in varske and "suur" not in varske and 'class="tapp"' not in varske
    assert '<small class="u-miks">Üksik juhtum või plaan välismaal.</small>' in varske  # „taust“ ei kordu
    assert 'data-tase="arhiiv" hidden' in read["Vana arhiivi lugu"]
    assert "uusim <b>21.12.2026</b>" in h1  # kuupäev on uusima nähtava uudise oma, ka siis, kui see on taust
    assert "muud lood kannavad märki „taust“" in leht and "2 valitud ja 3 taustauudist ning arhiivis 1." in leht
    piir = datetime.date(2026, 12, 15) + datetime.timedelta(days=lehed2.TAUST_PAEVI)
    vana = _rida("x", "2026-12-15", "arhiiv")
    assert not lehed2.varske_taust(vana, piir) and lehed2.varske_taust(vana, piir - datetime.timedelta(days=1))
    # algallikat ei ole loetud: rida jääb arhiivi ka esimese nädala jooksul
    lugemata = dict(vana, valiku_pohjus="algallikat ei avatud, lugu on teise väljaande vahendusel")
    assert not lehed2.varske_taust(lugemata, piir - datetime.timedelta(days=1))


def test_teemanupud_ja_valdkonna_arvud_tulevad_valitud_ridadest(tasemega):
    leht, _ = uudisteleht.uudised_leht(tasemega, None, HILJEM)
    nupud = re.findall(r'<button type="button" class="u-f" data-k="([a-z]*)"([^>]*)>', leht)
    # „Oskused ja õppimine“ on ainult arhiivis: nupp on rea lõpus, hoiab oma koha nähtamatuna ja on välja lülitatud
    assert [k for k, _ in nupud] == ["", "kasutus", "reeglid", "suund"]
    assert ['data-arh="1"' in m for _, m in nupud] == [False, False, False, True]
    assert 'style="visibility:hidden" disabled' in nupud[-1][1]
    it = re.search(r'<p class="u-ala" data-ala="it" hidden>(.*?)</p>', leht).group(1)
    assert "<b>1 uudis</b>, neist 1 viimase" in it
    assert '<span class="u-arh-lisa" hidden> Arhiivis on veel 1.</span>' in it
    assert kaart.uudiste_arv(tasemega["uudised"], TANA)["it"] == 1


def test_tahtajad_ja_riigi_otsused_ainult_valitud_ridadest(tasemega):
    leht, _ = uudisteleht.uudised_leht(tasemega, None, TANA)
    tulekul = leht[leht.index('id="kuula-tulekul"'):]
    assert "Valitud riigi otsus tähtajaga" in tulekul and "Arhiivi riigi tähtaeg" not in tulekul
    otsused = lehed2.eesti_otsused(tasemega, TANA)
    assert "Eesolevad tähtajad (1)" in otsused and "Arhiivi riigi tähtaeg" not in otsused


def test_voog_ja_menuu_tapp_ainult_valitud_ridadest(tmp_path, tasemega, paris):
    v, _ = ehita2.ehita(tmp_path / "s", tana=TANA, A=tasemega)
    voog = (v / "uudised.xml").read_text(encoding="utf-8")
    assert "Valitud uudis tarkvaraarendajatest" in voog and "Arhiivi" not in voog and "Välja jäetud" not in voog
    # värske on ainult arhiivi rida (21.12): menüü täppi ei tule, sest vaikimisi loendis värsket uudist ei ole
    assert not any(lehed2.varske(u, TANA) for u in tasemega["uudised"])
    assert any(lehed2.varske(u, TANA) for u in tasemega["uudised_arhiiviga"])
    avaleht = (v / "index.html").read_text(encoding="utf-8")
    assert "Arhiivi uudis" not in avaleht and "Välja jäetud" not in avaleht
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "data-tase" in js and "+arhiiv" in js and "u-tyhi" in js


def test_eksitavate_vaidete_arvu_saidil_ei_ole(tmp_path, paris):
    """Kogutud väidete arv („Uudiste loendis on N väidet …“) ei vasta lugeja küsimusele; lause võeti 23.12.2026 maha."""
    A = _A(paris, _read_tasemega() + [_rida("Eksitav väide arhiivis", "2026-12-01", "arhiiv", teema="eksitav", liik="eksitav")])
    v, _ = ehita2.ehita(tmp_path / "s", tana=TANA, A=A)
    for p in v.glob("*.html"):
        assert "mille seire hindas eksitavaks" not in p.read_text(encoding="utf-8"), p.name


def test_paris_andmed_ehituvad_ja_arhiiv_ei_ole_suur(paris):
    """Kehtib mõlema päris andmeseisuga: fail ilma väljata `tase` (kõik read loendis) ja fail koos sellega."""
    koos = paris["uudised_arhiiviga"]
    assert paris["uudised"] and {r["tase"] for r in koos} <= {"sait", "arhiiv"}
    assert not any(r.get("suur") for r in koos if r["tase"] == "arhiiv")
    leht, _ = uudisteleht.uudised_leht(paris, None, TANA)
    arhiivis = sum(1 for r in koos if r["tase"] == "arhiiv")
    taust = sum(1 for r in koos if lehed2.varske_taust(r, TANA))
    assert leht.count('data-tase="arhiiv"') == arhiivis - taust and leht.count('data-tase="taust"') == taust
    assert ('id="u-arh"' in leht) == bool(arhiivis - taust)


# ---------------------------------------------------------------- uuringu silt

def test_uuringu_liik_tuleb_valjast_ja_tundmatu_vaartus_peatab_ehituse():
    f = andmekiht.uuringu_liik
    assert f({"uuringu_liik": "Töödokument "}) == "töödokument"
    assert f({"liik": "uuring"}, {"uuringu_liik": "ametlik aruanne", "retsenseeritud": True}) == "ametlik aruanne"
    assert f({"retsenseeritud": True, "meetod": "katse"}) == "eelretsenseeritud"
    assert f({"retsenseeritud": False, "meetod": "prognoos"}) == "prognoos"
    # töödokumenti ja ametlikku aruannet kanali nimest ei arvata
    assert f({"retsenseeritud": False, "meetod": "kusitlus", "kanal": "OECD töödokument"}) is None
    assert f({"liik": "uuring"}, None) is None
    with pytest.raises(andmekiht.AndmeViga, match="tundmatu uuringu_liik"):
        f({"id": "x2026", "uuringu_liik": "eeltrükk"})
    assert set(andmekiht.UURINGU_LIIGID) == {"eelretsenseeritud", "töödokument", "ametlik aruanne", "prognoos"}


def test_uudise_silt_utleb_toendi_liigi(paris):
    uuring = next(u for u in paris["uuringud"].values() if u.get("url") and u.get("retsenseeritud") is True)
    A = _A(paris, [
        _rida("Uuring oma väljaga", "2026-12-20", "sait", liik="uuring", uuringu_liik="töödokument"),
        _rida("Aruanne oma väljaga", "2026-12-19", "sait", liik="aruanne", uuringu_liik="ametlik aruanne"),
        _rida("Uuring kogumikust", "2026-12-18", "sait", liik="uuring", url=uuring["url"]),
        _rida("Uuring ilma liigita", "2026-12-17", "sait", liik="uuring"),
        _rida("Tavaline uudis", "2026-12-16", "sait", uuringu_liik="prognoos"),
    ])
    silt = {r["pealkiri"]: re.sub(r"<[^>]+>", "", lehed2.uudise_silt(r)) for r in A["uudised"]}
    assert silt == {"Uuring oma väljaga": "uuring · töödokument", "Aruanne oma väljaga": "ametlik aruanne",
                    "Uuring kogumikust": "uuring · eelretsenseeritud", "Uuring ilma liigita": "uuring", "Tavaline uudis": ""}


def test_uuringute_tabelis_on_igal_real_toendi_liik(tmp_path, paris):
    """Vana saidi leht „Kuidas lugeda“ (ei ole avaldatud): varem oli märge ainult eelretsenseeritud uuringul."""
    kaust = tmp_path / "vana"
    vana_ehita.ehita(kaust, paris)
    leht = (kaust / "kuidas-lugeda.html").read_text(encoding="utf-8")
    jaotis = leht[leht.index('id="uuringud"'):]
    jaotis = jaotis[:jaotis.index("</section>")]
    margid = re.findall(r"<small>\d{4} · [^<]*? · ([^<·]+)</small>", jaotis)
    assert len(margid) == len(paris["uuringud"]) > 30
    assert set(margid) <= set(andmekiht.UURINGU_LIIGID) | {"eelretsenseerimata"}
    assert "eelretsenseerimata" in margid and "eelretsenseeritud" in margid and "prognoos" in margid


def test_uuringu_liik_jouab_projekti_kaustast_saidi_faili():
    assert "uuringu_liik" in vota_kaasa.UURINGU_VALJAD
    lisa = vota_kaasa.kinnitatud_uuringud([{"id": "u1", "seire_olek": "kinnitatud", "uuringu_liik": "töödokument", "kandidaat": True}])
    assert lisa == [{"id": "u1", "uuringu_liik": "töödokument"}]
