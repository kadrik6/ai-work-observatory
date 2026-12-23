"""Kogu saidi sisu ja keele ülevaatus 24.12.2026 (Kadri: „käi sisuloogika ja keeletoimetajaga kogu leht korralikult ka üle“).
Iga test hoiab ära ühe leitud vea tagasituleku."""
import datetime
import pathlib
import re
import sys

import pytest

JUUR = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(JUUR / "sait2"), str(JUUR / "sait"), str(JUUR)]
import ehita2  # noqa: E402
import kasvavad  # noqa: E402
import lehed2  # noqa: E402


def nahtav(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S)))


@pytest.fixture(scope="module")
def ehitatud(tmp_path_factory):
    v = tmp_path_factory.mktemp("ulevaatus7")
    v, N = ehita2.ehita(v, tana=datetime.date(2026, 12, 24))
    return N, {p.name: p.read_text(encoding="utf-8") for p in v.glob("*.html")}


def test_hinnangust_arvutatud_hoive_ei_ole_ametlik_statistika(ehitatud):
    # 218 400: hõive on Eurostatist, aga avatus on ILO hinnang ja jaotuse arvutab seire
    N, lehed = ehitatud
    assert N["hoive-avatud"].liik == "hinnang"


def test_numbrite_lehel_ei_ole_arendaja_markmeid(ehitatud):
    t = nahtav(ehitatud[1]["numbrid.html"])
    for sona in (".csv", ".py", "töövoog", "HTTP", "API-kontroll", "vundament", "Lahknevused ja värskus"):
        assert sona not in t, sona
    assert "Kus kaks allikat lahku lähevad?" in t


def test_ikt_number_ei_kata_teisi_hoivatuid(ehitatud):
    for nimi in ("index.html", "numbrid.html"):
        assert "IKT-spetsialistid ja teised hõivatud: 8" not in nahtav(ehitatud[1][nimi])


def test_iga_mida_see_ei_naita_loetleb_seda_mida_ei_naita(ehitatud):
    # „Väikeettevõtte omanik maksab …“ ei öelnud, mida leht ei näita
    t = nahtav(ehitatud[1]["ettevote.html"])
    assert not re.search(r"Mida see ei näita\s*\.?\s*Väikeettevõtte", t)


def test_uudise_pealkirja_lopus_ei_ole_punkti():
    f = lehed2.pealkirja_tekst
    assert f({"pealkiri": "Valitsus kiitis eelnõu heaks."}) == "Valitsus kiitis eelnõu heaks"
    assert f({"pealkiri": "Mis saab edasi…"}).endswith("…")


def test_paljas_aadress_markuses_on_domeeni_nimega_link():
    s = lehed2.lingi_tekstis("Kõne (https://www.gov.cy/en/speeches/pikk-aadress); tekst <b>")
    assert '<a href="https://www.gov.cy/en/speeches/pikk-aadress">gov.cy</a>); tekst &lt;b&gt;' in s


def test_vaiksem_valdkond_kus_tehisaru_nimetatakse_sageli_on_nimetatud():
    v = lambda n, a, l: {"nimi": n, "loetavaid": l, "oskused": [{"nimi": "Tehisaru", "kuulutusi": a}]}  # noqa: E731,E741
    O = {"valdkonniti": [v("Infotehnoloogia", 66, 100), v("Müük", 7, 200), v("Finants", 13, 52), v("Pank", 8, 30), v("Kultuur", 4, 10), v("Ehitus", 1, 60)]}
    AV = kasvavad.ai_valdkonniti(O)
    s = kasvavad.vaiksemad_valdkonnad(O, AV)
    assert "valdkondades „Finants“ (13 kuulutust 52-st) ja „Pank“ (8 kuulutust 30-st)" in s and "Kultuur" not in s and "Ehitus" not in s
    assert kasvavad.vaiksemad_valdkonnad(O, AV, luhike=True) == "Väiksemas valdkonnas „Finants“ nimetas tehisaru 13 kuulutust 52-st."
    O["valdkonniti"] = O["valdkonniti"][:2]
    assert kasvavad.vaiksemad_valdkonnad(O, AV, luhike=True) == "" and "väiksematest" not in kasvavad.vaiksemad_valdkonnad(O, AV)


def test_kontrollija_nimekirjas_on_lehel_olev_koondamiste_arv(tmp_path):
    # Nimekiri arvutati väravata andmetest: kontrollija sai 19, lugeja nägi 16
    import json
    import subprocess
    import andmekiht
    import register
    ehita2.ehita(tmp_path)
    v = subprocess.run([sys.executable, str(JUUR / "sait2" / "kontroll.py"), str(tmp_path)], capture_output=True, text=True, cwd=JUUR, check=True)
    rida = next(d for d in map(json.loads, v.stdout.splitlines()) if d["id"] == "nr:koondamisteated")
    assert f': {register.koosta(andmekiht.lae())["koondamisteated"].tekst} |' in rida["vaide_tekst"]
