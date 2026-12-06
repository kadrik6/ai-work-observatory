"""Avalehe ajarajad (Kadri 1.12.2026, katselehe variant B): neli sündmuste rada ühel ajateljel.

Täpitelg kadus avalehelt 28.11.2026, sest täpi sisu nägi ainult hiirega. Need testid hoiavad, et uus joonis ei tee sama
viga: iga täpp on link loendi reale, loend on lehel olemas ja plokk ütleb ise, et samale ajale langemine ei ole seos.
"""
import datetime
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import ajarajad  # noqa: E402
import andmekiht  # noqa: E402

# tests/kuld/ehita.py on sama nimega moodul; saidi ehitaja laaditakse oma nime all, et nad segi ei läheks
_spec = importlib.util.spec_from_file_location("sait_ehita_ajarajad", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="module")
def avaleht(A, tmp_path_factory):
    out = tmp_path_factory.mktemp("ajarajad")
    ehita.ehita(out, A)
    # 2.12.2026 (ring 11, uus ülesehitus): „Mis viimati juhtus“ koos ajaradadega on analüüsilaua vaates „Eesti“
    return (out / "uudised.html").read_text(encoding="utf-8")


def test_vahemik_on_kuus_kuud_tagasi_ja_kaks_edasi():
    assert ajarajad.vahemik(datetime.date(2026, 12, 1)) == (datetime.date(2026, 6, 1), datetime.date(2027, 2, 28))
    assert ajarajad.vahemik(datetime.date(2027, 3, 15)) == (datetime.date(2026, 9, 1), datetime.date(2027, 5, 31))
    assert ajarajad.vahemik(datetime.date(2028, 1, 31))[1] == datetime.date(2028, 3, 31)


def test_sundmused_neljal_rajal_ja_koondamise_kordus_jaab_valja(A):
    tana = datetime.date.today()
    S = ajarajad.koik_sundmused(A, tana)
    assert [s["p"] for s in S] == sorted(s["p"] for s in S)
    assert {s["liik"] for s in S} == {k for k, _ in ajarajad.RAJAD}
    jj = A["koondamised"]["juhtumid"]
    yksik = {j["ettevote"] for j in jj if "; " not in j["ettevote"]}
    ootus = sum(1 for j in jj if "; " not in j["ettevote"] or not set(j["ettevote"].split("; ")) <= yksik)
    assert sum(1 for s in S if s["liik"] == "too") == ootus
    assert len([s for s in S if s["liik"] == "reg"]) >= len(A["otsused"])
    for s in S:
        assert s["seos"] in ("ava", "muu", "lig", "reg", "num") and s["tekst"] and (s["lisa"] or s["liik"] == "too")
    # keeletoimetus 29.11.2026: tehisaru roll on lause, mitte silt „tehisaru: kaudne“
    assert not any(s["lisa"].startswith("tehisaru: ") for s in S)


def test_tundmatu_ligipaasu_liik_peatab_ehituse(A):
    B = {**A, "ligipaas": {"sundmused": [{"kuupaev": "2026-11-01", "ettevote": "X", "ligipaas": "midagi_uut", "piirkond": "EE"}]}}
    with pytest.raises(andmekiht.AndmeViga, match="tundmatu ligipääsu liik"):
        ajarajad.koik_sundmused(B, datetime.date(2026, 12, 1))


def test_joonisel_on_ainult_telje_sundmused_ja_iga_tapp_viib_loendi_reale(A):
    tana = datetime.date(2026, 12, 1)
    t0, t1 = ajarajad.vahemik(tana)
    h = ajarajad.jaotis(A, tana)
    S = [s for s in ajarajad.koik_sundmused(A, tana) if t0 <= s["p"] <= t1]
    lai = h.split('class="ar-lai">')[1].split("</svg>")[0]
    kitsas = h.split('class="ar-kitsas">')[1].split("</svg>")[0]
    assert 'viewBox="0 0 1160 ' in lai and 'viewBox="0 0 358 ' in kitsas  # telefonis oma joonis, kiri jääb loetavaks
    read = re.findall(r'<li id="ar-(\d+)">', h)
    assert sorted(map(int, read)) == list(range(len(S))) and [int(x) for x in read] == sorted(map(int, read), reverse=True)
    for joonis in (lai, kitsas):
        tapid = re.findall(r'<a class="ar-t" href="#ar-(\d+)" data-ar="(\d+)" aria-label="([^"]+)">', joonis)
        assert len(tapid) == len(S) and all(a == b for a, b, _ in tapid) and all(silt.strip() for _, _, silt in tapid)
        for _, nimi in ajarajad.RAJAD:
            assert f"{nimi} (" in joonis
        assert "täna 1.12" in joonis
    assert f"Näita ajatelje sündmusi loendina ({len(S)})" in h
    assert "juuni 2026 kuni veebruar 2027" in h and "Samale ajale langemine ei tähenda seost." in h
    hiljem = [s for s in ajarajad.koik_sundmused(A, tana) if s["liik"] == "reg" and s["p"] > t1]
    assert ("Teljest paremale jäävad:" in h) == bool(hiljem)
    # vaikimisi on joonise all sõnadega uusim teade, mis koondab tehisarule väga avatud ametikohti. Ring 10 (Kadri 2.12.2026
    # 00:54): ettevõtte enda öeldud põhjus ei anna värvi ega silti.
    valik = h.split('class="ar-valik" aria-live="polite">')[1].split("</p>")[0]
    ava = [s for s in S if s["seos"] == "ava" and s["p"] <= tana]
    assert (ava[-1]["tekst"].split(":")[0] in valik) if ava else ("Klõpsa täpil" in valik)
    assert not any(s["seos"] == "nim" for s in S) and "nimetab tehisaru põhjusena" not in h and "ar-nim" not in h


def test_tuhi_telg_ei_jata_tuhja_plokki(A):
    B = {**A, "koondamised": {"juhtumid": []}, "ligipaas": {"sundmused": []}, "otsused": [], "uudised": []}
    import lehed_ulevaade
    vana = lehed_ulevaade.tabelite_uuendused
    lehed_ulevaade.tabelite_uuendused = lambda: {}
    try:
        assert ajarajad.jaotis(B, datetime.date(2026, 12, 1)) == ""
    finally:
        lehed_ulevaade.tabelite_uuendused = vana


def test_avalehel_on_ajarajad_enne_loendeid_ja_klops_on_skriptis(avaleht):
    plokk = avaleht.split('id="muutus"')[1].split("</section>")[0]
    assert plokk.index('class="ar"') < plokk.index("<h3>Mis viimati juhtus</h3>") < plokk.index("<h3>Mis tuleb</h3>")
    assert plokk.count('class="ar-valik"') == 1 and plokk.count('<details class="ar-koik">') == 1
    js = (JUUR / "sait" / "sait.js").read_text(encoding="utf-8")
    assert "getAttribute('data-ar')" in js and "ev.preventDefault()" in js
    css = (JUUR / "sait" / "stiil.css").read_text(encoding="utf-8")
    assert ".ar-lai { display: none; } .ar-kitsas { display: block; }" in css


def test_koondamisteate_ringi_suurus_tuleb_tookohtade_arvust(A):
    """Kadri 1.12.2026: suurem koondamine on suurem ring. Arv, mida pole teada, ei tohi paista väikese koondamisena."""
    for kitsas in (False, True):
        r = [ajarajad._raadius(n, 343, kitsas) for n in (22, 100, 236, 343)]
        assert r == sorted(r) and len(set(r)) == 4 and r[-1] <= 17
        assert ajarajad._raadius(None, 343, kitsas) == ajarajad._raadius(0, 343, kitsas) < r[0]
    # ringid ei kattu ka siis, kui mitu teadet on samal päeval
    punktid = [(100.0, 17.0), (100.0, 12.0), (103.0, 9.0), (100.0, 5.0), (140.0, 17.0)]
    nihe = ajarajad._paki(punktid)
    kohad = [(x, dy, r) for (x, r), dy in zip(punktid, nihe)]
    for i, (x1, y1, r1) in enumerate(kohad):
        for x2, y2, r2 in kohad[i + 1:]:
            assert (x1 - x2) ** 2 + (y1 - y2) ** 2 >= (r1 + r2) ** 2
    assert nihe[0] == 0 and nihe[4] == 0  # suurimad jäävad joonele

    tana = datetime.date(2026, 12, 1)
    t0, t1 = ajarajad.vahemik(tana)
    h = ajarajad.jaotis(A, tana)
    too = [s for s in ajarajad.koik_sundmused(A, tana) if s["liik"] == "too" and t0 <= s["p"] <= t1]
    teada = [s for s in too if s.get("arv")]
    assert teada, "testi eeldus: teljel on vähemalt üks arvuga koondamisteade"
    suurim = max(teada, key=lambda s: s["arv"])
    for osa in ("ar-lai", "ar-kitsas"):
        joonis = h.split(f'class="{osa}">')[1].split("</svg>")[0]
        # arv pole teada = ruut, mitte väike ring
        assert joonis.count("ar-teadmata") == len(too) - len(teada)
        sees = [int(n) for n in re.findall(r'<text class="ar-arv ar-arv-\w+"[^>]*>(\d+)</text>', joonis)]
        assert suurim["arv"] in sees and set(sees) <= {s["arv"] for s in teada}
        # arv on ringi sees ainult siis, kui see mahub; väikesesse ringi mahub ühekohaline arv (6.12.2026: koondamine 3
        # töökohaga joonistati õigesti ringi sisse, vana kontroll eeldas, et väikseim arv ei mahu kunagi)
        kitsas = osa == "ar-kitsas"
        for s in teada:
            rr = ajarajad._raadius(s["arv"], suurim["arv"], kitsas)
            mahub = 2 * rr >= len(str(s["arv"])) * 6.4 + 5.5
            assert (s["arv"] in sees) == mahub, (osa, s["arv"], rr)
        # iga koondamisteate arv on ka märgi nimes, mida loeb ekraanilugeja
        for s in teada:
            assert f'{s["arv"]} töökohta' in joonis
    seletus = h.split('class="ar-leg">')[1].split("</p>")[0]
    assert "ringi suurus näitab töökohtade arvu" in seletus
    for s in sorted(teada, key=lambda s: -s["arv"])[:ajarajad.SUURIMAID]:
        assert f'{s["nimi"].split(" (")[0]} {s["arv"]}' in seletus
    assert ("ruut tähendab, et arv pole teada" in seletus) == (len(teada) < len(too))


def test_koondamisteadete_rajal_on_statistika_piir(A, monkeypatch):
    """Kadri 29.11.2026 „praegu, mitte ainult 2025“ ja 1.12.2026 „jah“ statistika piiri joonele: joonis näitab, kuhu maani
    töötuse statistika ulatub. Päev tuleb samast kohast mis Töö lehe lause ja liigub ise, kui statistika järele jõuab."""
    import too_tahvel
    tana = datetime.date(2026, 12, 1)
    t0, t1 = ajarajad.vahemik(tana)
    stat = too_tahvel.statistika_ulatus(too_tahvel.Andmed(A))["tootus"][1]
    assert t0 <= stat <= tana, "testi eeldus: töötuse statistika viimane päev on teljel"
    h = ajarajad.jaotis(A, tana)
    too = [s for s in ajarajad.koik_sundmused(A, tana) if s["liik"] == "too" and t0 <= s["p"] <= t1]
    hiljem = [s for s in too if s["p"] > stat]
    seletus = h.split('class="ar-leg">')[1].split("</p>")[0]
    assert f"töötuse statistika ulatub {too_tahvel.lopuni(stat)}" in seletus
    assert ("pole selles veel sees" in seletus) == bool(hiljem)
    for osa in ("ar-lai", "ar-kitsas"):
        joonis = h.split(f'class="{osa}">')[1].split("</svg>")[0]
        riba = re.findall(r'<line class="ar-stat" x1="([\d.]+)" x2="([\d.]+)"', joonis)
        assert len(riba) == 1 and float(riba[0][0]) < float(riba[0][1])
        assert joonis.count('class="ar-statp"') == 1 and f"statistika kuni {stat.day}.{stat.month:02d}" in joonis
        # iga hilisem teade on piirist paremal: ringi keskpunkt või ruudu vasak serv
        xs = float(riba[0][1])
        for s in hiljem:
            mark = joonis.split(f'aria-label="{ajarajad._kp(s)} {ajarajad.e(s["tekst"])}"')[1].split("</a>")[0]
            assert float(re.search(r'class="ar-h" cx="([\d.]+)"', mark).group(1)) > xs

    # statistika jõuab järele: piir liigub ja lause „pole selles veel sees“ kaob
    hiline = max(s["p"] for s in too)
    monkeypatch.setattr(too_tahvel, "statistika_ulatus", lambda D: {"tootus": ("", hiline)})
    h2 = ajarajad.jaotis(A, tana)
    assert "pole selles veel sees" not in h2 and f"töötuse statistika ulatub {too_tahvel.lopuni(hiline)}" in h2
    # piir väljaspool telge: joonisel pole riba ega seletust
    monkeypatch.setattr(too_tahvel, "statistika_ulatus", lambda D: {"tootus": ("", datetime.date(2025, 12, 31))})
    h3 = ajarajad.jaotis(A, tana)
    assert "ar-stat" not in h3 and "töötuse statistika" not in h3
