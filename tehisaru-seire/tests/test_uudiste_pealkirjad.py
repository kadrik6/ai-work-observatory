"""Lühiloendite pealkiri ütleb sisu (Kadri 6.12.2026 13:08).

„Pealkirjad on siin kuidagi liiga mitte midagi ütlevad, need peaks olema paremini selgitama sisu ja olema nagu koheselt
arusaadavad ja informeerivad.“ Plokis „Mis oli nädala tähtsam?“ olid ingliskeelsed pealkirjad („The Future of Jobs
Report 2027“), lauselõigud („aastaks 2032“) ja üldised nimed („Valitsuse 26.11.26 istungi kommenteeritud päevakord“).
Nüüd kirjutab uudiste koguja igale suurele uudisele välja `pealkiri_et`: eestikeelne lause, mis ütleb, mis juhtus,
kellega ja mis number. Kui head pealkirja pole, jääb uudis lühiloendist välja (täisloendis on ta alles).
Test kontrollib reeglit näidetega ja renderdatud lehe kõiki lühiloendeid (`ol.vj`).
"""
import html
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
from avaleht_tahvel import _eesti_pealkiri, hea_pealkiri  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_pealkirjad", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

HALVAD = [
    "aastaks 2032",  # lauselõik, väike algustäht
    "üle 8000 tööandja küsitluse järgi",  # lauselõik
    "The Future of Jobs Report 2027",  # inglise keeles
    "SAP reportedly plans to cut at least 10,000 jobs",
    "Fed Chair Kevin Warsh warned AI could cause job losses",
    "Valitsuse 3.12.26 istungi kommenteeritud päevakord",  # nimi, mitte sisu
    "Santander koondab Hispaanias kuni 2308 töötajat, sest…",  # lõigatud
    "Uus raport",  # liiga lühike
    "",
    None,
]
HEAD = [
    "USA tööandjad teatasid novembris 75 321 koondamisest, 71% rohkem kui oktoobris",
    "Santander koondab Hispaania tehnoloogiaüksusest kuni 2308 töötajat ehk umbes 35%",
    "Pipedrive koondab Eestis 236 inimest",
    "Keskmine palk oli kolmandas kvartalis 2196 eurot",
]


@pytest.mark.parametrize("t", HALVAD)
def test_halb_pealkiri_ei_lahe_labi(t):
    assert not hea_pealkiri(t)


@pytest.mark.parametrize("t", HEAD)
def test_hea_pealkiri_laheb_labi(t):
    assert hea_pealkiri(t)


def test_eestikeelne_pealkiri_on_eelistatud():
    r = {"pealkiri": "The Future of Jobs Report 2027", "arv_tekst": "aastaks 2032 tekib 217 miljonit töökohta",
         "pealkiri_et": "Maailma Majandusfoorum: tööandjate hinnangul tekib 217 miljonit töökohta ja kaob 128 miljonit aastaks 2032"}
    assert _eesti_pealkiri(r) == r["pealkiri_et"]
    r.pop("pealkiri_et")
    assert _eesti_pealkiri(r) is None  # lõiku arv_tekst'ist pealkirjaks ei võeta


@pytest.fixture(scope="module")
def uudised_html(tmp_path_factory):
    k = tmp_path_factory.mktemp("pealkirjad")
    ehita.ehita(k, andmekiht.lae())
    return (k / "uudised.html").read_text(encoding="utf-8")


def test_luhiloendite_pealkirjad_on_head(uudised_html):
    """Plokid „Mis oli nädala tähtsam?“ ja „Mis viimati juhtus“."""
    vead, n = [], 0
    for ol in re.findall(r'<ol class="vj">(.*?)</ol>', uudised_html, re.S):
        for li in re.findall(r"<li>(.*?)</li>", ol, re.S):
            m = re.search(r"</span><span>(.*?)<small>", li, re.S)
            t = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip().rstrip(".")
            n += 1
            if not hea_pealkiri(t):
                vead.append(t)
    assert not vead, "Pealkiri ei ütle sisu:\n" + "\n".join(vead)
    assert 'id="nadala-tahtsamad"' in uudised_html


def test_marge_ei_katke_ega_korda_pealkirja():
    from lehed_uudised import marge
    pk = "USA tööandjad teatasid novembris 75 321 koondamisest, 71% rohkem kui oktoobris"
    assert marge("USA november: 75 321 koondamisteadet; tehisaru nimetati 20 992 puhul (28%), oktoobris 1265", pk) == ""
    t = ("üle 8000 tööandja ja 22 000 töötaja 13 OECD riigist + Jaapan; tehisaru kasutavatest tööandjatest 11% vähendas "
         "aastaga töötajaid ja vaid 1% ütleb, et tehisaru oli selles peamine põhjus; 39% suurendas töötajate arvu")
    m = marge(t, "OECD küsitlus: tehisaru kasutavatest tööandjatest 39% suurendas aastaga töötajate arvu, 11% vähendas")
    assert m == "üle 8000 tööandja ja 22 000 töötaja 13 OECD riigist + Jaapan"
    pikk = "; ".join(f"osa number {i} ja veel mõned sõnad siia juurde" for i in range(10))
    assert not marge(pikk, "Pealkiri").endswith("…") and len(marge(pikk, "Pealkiri")) <= 140


def test_lehel_pole_katkenud_margeid(uudised_html):
    m = re.search(r'id="nadala-tahtsamad".*?</section>', uudised_html, re.S).group(0)
    assert "…" not in m
