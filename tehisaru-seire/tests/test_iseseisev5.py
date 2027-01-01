"""Iseseisev ring 5 (24.12.2026): uudiste leht ütleb, millal viimati otsiti; sama arv ei ole jaotises kaks korda suurelt."""
import datetime
import html
import re
import sys
from pathlib import Path

import pytest

SEIRE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(SEIRE / "sait"), str(SEIRE / "sait2")]
import andmekiht  # noqa: E402
import lehed2  # noqa: E402
import liikuda  # noqa: E402
import osad  # noqa: E402
import register  # noqa: E402
import uudisteleht  # noqa: E402


@pytest.fixture(scope="module")
def lehed():
    A = andmekiht.lae()
    tana = datetime.date.today()
    N = register.koosta(A, tana)
    return {"kasutus": lehed2.kasutus(A, N, tana)[0], "too": lehed2.too(A, N, tana)[0], "liikuda": liikuda.liikuda(A, N, tana)[0],
            "uudised": uudisteleht.uudised_leht(A, N, tana)[0]}


def test_otsingu_lause_utleb_miks_uuemat_uudist_ei_ole():
    f = uudisteleht.otsingu_lause
    assert f("2026-12-21", "2026-12-23T12:58:00+02:00", {}) == \
        "Seire otsis uudiseid viimati 23.12.2026 ja valikusse sobivat uuemat uudist ei leidnud."
    assert "1 uuem uudis ootab kinnitatud algallikat" in f("2026-12-21", "2026-12-23", {"ootel_paevad": ["2026-12-22", "2026-11-05"]})
    assert "2 uuemat uudist ootavad kinnitatud algallikat" in f("2026-12-21", "2026-12-23", {"ootel_paevad": ["2026-12-22", "2026-12-23"]})
    assert f("2026-12-23", "2026-12-23", {"ootel_paevad": ["2026-12-01"]}) == "Seire otsis uudiseid viimati 23.12.2026."


def test_uudiste_leht_naitab_viimast_otsingut(lehed):
    assert re.search(r'<p class="lead">Seire otsis uudiseid viimati \d{1,2}\.\d{2}\.\d{4}', lehed["uudised"])


def test_korduv_arv_kaob_ainult_joonise_korvalt():
    kast = '<div class="nr f" id="nr-x" data-nr="x"><div class="arv">15</div><p class="mis">m</p></div>'
    assert 'class="arv"' not in osad.korduv_arv("Teatati <b>15 koondamisest</b>.", "<figure></figure>" + kast)
    assert 'class="arv"' in osad.korduv_arv("Teatati <b>15 koondamisest</b>.", kast)          # kast on ainus tõend
    assert 'class="arv"' in osad.korduv_arv("Teatati 2015. aastal 15,4%.", "<figure></figure>" + kast)  # teine arv


def test_jaotise_suur_arv_ei_korda_pealkirja(lehed):
    for nimi, s in lehed.items():
        for sek in re.findall(r'<section class="jaotis".*?</section>', s, re.S):
            if "<figure" not in sek:
                continue
            h2 = html.unescape(re.sub(r"<[^>]+>", "", re.search(r"<h2.*?</h2>", sek, re.S).group(0)))
            for a in re.findall(r'<div class="arv">([^<]*)</div>', sek):
                assert not re.search(rf"(?<![\d.,\u202f\xa0]){re.escape(html.unescape(a))}(?![\d,.]\d|\d)", h2), (nimi, a, h2)


def test_koondamise_link_on_valjaande_nimi(lehed):
    sek = lehed["too"].split('id="koondamised"')[1].split("</section>")[0]
    lingid = re.findall(r'<a href="https[^"]*">([^<]*)</a>', sek)
    assert lingid and all(len(t) < 40 and "http" not in t for t in lingid), lingid
    assert "jätkulugu:" not in sek


def test_kasutus_vastab_ameti_kohta(lehed):
    sek = lehed["kasutus"].split('id="tool"')[1].split("</section>")[0]
    assert "Kontori- ja teenindusametid" in sek and "Oskus- ja lihttööametid" in sek and "isoc_ai_iaiu" in sek


def test_uue_arvu_juures_on_uue_teate_link():
    j = {"url": "https://a.ee/esimene", "allikas": "Firma"}
    assert lehed2.koondamise_lingid(j) == '<a href="https://a.ee/esimene">Firma</a>'
    j["arv_uuendus"] = {"kuupaev": "2026-11-23", "url": "https://uudis.ee/1", "allikas": "Uudis", "algallikas": "https://www.a.ee/lopp"}
    s = lehed2.koondamise_lingid(j)
    assert s.startswith('uus arv 23.11.2026: <a href="https://www.a.ee/lopp">a.ee</a>') and "https://a.ee/esimene" in s
    j["arv_uuendus"]["algallikas"] = ""
    assert "https://uudis.ee/1" in lehed2.koondamise_lingid(j)


def test_tootuse_maara_kuu_on_lauses_kui_see_erineb():
    from types import SimpleNamespace as S
    kuud = [(f"k{i}", n) for i, n in enumerate([43273] + [40000] * 11 + [37893])]
    reg = lambda p: S(periood=p, tekst="37 893", lisa={"rida": kuud})  # noqa: E731
    une = lambda p, eel: S(periood=p, tekst="8,2%", vaartus=8.2, lisa={"eel": eel})  # noqa: E731
    v = lehed2.tootuse_vastus(reg("november 2026"), une("oktoober 2026", 6.8))
    # register langes ja määr tõusis: vastus ütleb seda otse ja mõlemal arvul on aasta varasem väärtus
    assert v.startswith("Kaks allikat näitavad <b>eri suunda</b>.") and "töötuse määr oktoobris <b>8,2%</b>, aasta varem 6,8%" in v
    assert "aasta varem 43 273" in v.replace("\u00a0", " ").replace("\u202f", " ")
    assert "eri suunda" not in lehed2.tootuse_vastus(reg("november 2026"), une("oktoober 2026", 9.0))
    assert "2026. aasta detsembris" in lehed2.tootuse_vastus(reg("jaanuar 2027"), une("detsember 2026", 6.8))


def test_loendist_valjas_uudised_ei_ole_ainult_kontrollimata():
    """31.12.2026: kõik kuus väljas olnud uudist olid kontrollitud ja ootasid algallika linki, aga leht ütles „ootab kontrolli“."""
    f = uudisteleht.kontrolli_selgitus
    assert "väljas 6 valitud uudist, mis ootavad kontrolli või parandust." in f({"varav": True, "ootel": 6})
    assert "väljas 1 valitud uudis, mis ootab kontrolli või parandust." in f({"varav": True, "ootel": 1})
    assert "väljas" not in f({"varav": True, "ootel": 0}) and f({"varav": False, "ootel": 6}) == ""
