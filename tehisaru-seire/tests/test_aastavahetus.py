"""Sait peab ehituma ka uue aasta esimestel päevadel (27.12.2026): „2027. aasta koondamisteated“ oli 1. jaanuaril tühi
loend ja kogu ehitus jäi seisma. Teiseks: jaotise „Kes koondab?“ vastus on koondatute arv, mitte seire loendi pikkus."""
import datetime
import html
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

SEIRE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(SEIRE / "sait"), str(SEIRE / "sait2")]
import andmekiht  # noqa: E402
import ehita2  # noqa: E402
import lehed2  # noqa: E402
import register  # noqa: E402

RIDA = {"kuupaev": "2026-12-24", "allikas": "Ärileht (Delfi)", "url": "https://arileht.delfi.ee/x",
        "pealkiri_et": "Kollektiivsed koondamised puudutasid 2026. aastal 15. detsembrini 3088 töötajat, mullu samal ajal 2018 töötajat"}


@pytest.mark.parametrize("paev", ["2027-01-01", "2028-02-29"])
def test_sait_ehitub_ka_siis_kui_aasta_vahetub(tmp_path, paev):
    ehita2.ehita(tmp_path / "s", tana=datetime.date.fromisoformat(paev), avalik=True)
    too = (tmp_path / "s" / "too.html").read_text(encoding="utf-8")
    assert 'id="koondamised"' in too


def test_koondamisteated_on_viimase_12_kuu_kohta():
    A = andmekiht.lae()
    paevad = [j["kuupaev"] for j in A["koondamised"]["juhtumid"]]
    tana = datetime.date(2027, 1, 1)
    ko = register.koosta(A, tana)["koondamisteated"]
    assert int(ko.vaartus) == sum(p >= "2026-01-02" for p in paevad) > 0
    assert ko.periood == "2.01.2026–1.01.2027"


@pytest.mark.parametrize("enne", ["mullu", "2025. aastal"])
def test_kes_koondab_vastus_on_koondatute_arv_ja_aasta_on_nimega(enne):
    rida = dict(RIDA, pealkiri_et=RIDA["pealkiri_et"].replace("mullu", enne))
    vastus, selgitus = lehed2.koondamiste_vastus([rida], SimpleNamespace(tekst="16"))
    assert vastus == ("Kollektiivsed koondamised puudutasid 2026. aastal 15. detsembrini <b>3088 töötajat</b>, "
                      "2025. aastal samal ajal 2018 töötajat.")
    assert "mullu" not in vastus, "„mullu“ muutub 1. jaanuaril valeks"
    assert RIDA["url"] in selgitus and "24.12.2026" in selgitus and "Loendis on 16 juhtumit" in selgitus


def test_kes_koondab_vastus_tuleb_uusimast_uudisest_ka_siis_kui_sonastus_on_teine():
    """29.12.2026: uudistes oli 28. detsembri arv 3137, aga leht näitas veel 15. detsembri oma, sest sobis ainult üks sõnastus."""
    uus = {"kuupaev": "2026-12-28", "allikas": "ERR", "url": "https://www.err.ee/x",
           "pealkiri_et": "Töötukassa: 2026. aastal kinnitati 3137 inimese kollektiivne koondamine, 2025. aastal samal ajal 2062; töötus on madalaim"}
    muu = dict(uus, kuupaev="2026-12-29", pealkiri_et="Pank teatas 80 inimese kollektiivsest koondamisest")
    vastus, selgitus = lehed2.koondamiste_vastus([RIDA, muu, uus], SimpleNamespace(tekst="16"))
    assert vastus == ("Töötukassa: 2026. aastal kinnitati <b>3137 inimese</b> kollektiivne koondamine, 2025. aastal samal ajal 2062.")
    assert uus["url"] in selgitus and "ERR, 28.12.2026" in selgitus


def test_kes_koondab_ilma_ametliku_arvuta_utleb_et_tegu_on_loendiga():
    vastus, selgitus = lehed2.koondamiste_vastus([], SimpleNamespace(tekst="16"))
    puhas = html.unescape(re.sub(r"<[^>]+>", "", vastus))
    assert puhas == "Loendis on 16 juhtumit, millest on viimase 12 kuu jooksul kirjutanud meedia." and not selgitus


def test_uue_aasta_esimesed_hanked_ei_peata_ehitust_ega_lahe_pealkirja(tmp_path, monkeypatch):
    """30.12.2026: „2027. aastal 1 hange 12-st“ on 8,3% ja pealkirja kontroll („umbes 1%“) oleks saidi ehituse peatanud."""
    paris = andmekiht.loe_json

    def jaanuar(tee):
        d = paris(tee)
        if Path(tee).name == "hanked-leht.json":
            d["aastad"] = [r for r in d["aastad"] if r["aasta"] <= 2026]
            d["aastad"].append(dict(d["aastad"][-1], aasta=2027, hankeid=12, ai_andmed=1, ai_marksonaga=1, ai_andmed_osakaal=8.3))
            d["seis"] = dict(d["seis"], kuupaev="2027-01-05")
        return d
    monkeypatch.setattr(andmekiht, "loe_json", jaanuar)
    H = andmekiht.lae()["hanked_leht"]
    assert H["aastad"][-1]["aasta"] == 2026 and H["algav_aasta"]["aasta"] == 2027
    ehita2.ehita(tmp_path / "s", tana=datetime.date(2027, 1, 5), avalik=True)
    reeglid = (tmp_path / "s" / "reeglid.html").read_text(encoding="utf-8")
    assert "Riigihangetest oli 2026. aastal" in reeglid and "2027. aastal seni 1" in reeglid


def test_uus_aasta_laheb_pealkirja_kui_pool_aastat_on_koos():
    H = {"aastad": [{"aasta": 2026, "hankeid": 8000}, {"aasta": 2027, "hankeid": 4100}]}
    andmekiht.eralda_algav_aasta(H)
    assert [r["aasta"] for r in H["aastad"]] == [2026, 2027] and "algav_aasta" not in H
