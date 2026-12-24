"""Avaleht näitab, mis muutub (Kadri 24.12.2026: „tahaks näidata just, mis on muutumises … kohtadel, mis muutuvad väga
kiiresti ja on samas olulised“). Testid kasutavad loendi loogika jaoks oma ridu, et igapäevased andmed neid ei murraks."""
import datetime
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(JUUR / "sait"), str(JUUR / "sait2")]
import andmekiht  # noqa: E402
import ehita2  # noqa: E402
import lehed2 as L  # noqa: E402

TANA = datetime.date(2026, 12, 24)


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    A = andmekiht.lae()
    v, N = ehita2.ehita(tmp_path_factory.mktemp("muutub"), tana=TANA, A=A)
    return A, N, {f.name: f.read_text(encoding="utf-8") for f in v.glob("*.html")}


def _u(paev, pealkiri, **k):
    return {"kuupaev": paev, "pealkiri": pealkiri, "url": "https://err.ee/" + re.sub(r"\W", "", pealkiri), "allikas": "ERR",
            "piirkond": "EE", "teema": "ai_too", "tase": "sait", **k}


def test_avalehe_jarjekord_on_sundmused_arvud_ja_siis_oma_amet(sait):
    h = sait[2]["index.html"]
    kohad = [h.index(x) for x in ('id="nadal"', 'id="liikuvad"', 'class="uksed"', 'id="minu-amet"', 'id="ettevotja"')]
    assert kohad == sorted(kohad)
    kohe = re.search(r'<p class="kohe">.*?</p>', h).group(0)  # oma ameti juurde pääseb kohe lehe algusest
    assert 'href="#minu-amet"' in kohe and 'href="#ettevotja"' in kohe
    assert "24.12.2026" in re.search(r"<h1>.*?</h1>", h).group(0)


def test_nadala_pealugu_on_suur_ja_loend_ajajarjekorras():
    U = [_u("2026-12-23", "Väike lugu"), _u("2026-12-20", "Suur Eesti lugu", suur=True),
         _u("2026-12-22", "Suur maailma lugu", suur=True, piirkond="maailm"), _u("2026-12-19", "Teine väike"), _u("2026-12-10", "Vana", suur=True)]
    paevi, lugu, muud = L.nadala_uudised({"uudised": U}, TANA)
    assert (paevi, lugu["pealkiri"]) == (7, "Suur Eesti lugu")
    assert [u["pealkiri"] for u in muud] == ["Väike lugu", "Suur maailma lugu", "Teine väike"]


def test_vaiksel_nadalal_laieneb_aken_ja_lause_utleb_seda():
    U = [_u("2026-12-20", "Üks"), _u("2026-12-14", "Kaks"), _u("2026-12-12", "Kolm")]
    assert L.nadala_uudised({"uudised": U}, TANA)[0] == 14
    assert "viimase 14 päeva jooksul" in L.nadal_jaotis({"uudised": U}, TANA)
    assert L.nadal_jaotis({"uudised": []}, TANA) == ""


def test_liikuvatel_arvudel_on_varasem_vaartus_allikas_ja_nad_tulevad_registrist(sait):
    _, N, lehed = sait
    j = re.search(r'<section class="jaotis" id="liikuvad".*?</section>', lehed["index.html"], re.S).group(0)
    read = re.findall(r"<li>.*?</li>", j, re.S)
    ids = [i for _, r in L.LIIKUVAD for i, _ in r]
    assert len(read) >= len(ids) + 1
    for r in read:
        assert r.count('class="mu-t') == 2 and 'href="https://' in r, r[:120]
    for i in ids:
        assert L.e(N[i].tekst) in j and L.e(L.eelmine(N[i])[1]) in j, i
        n = N[i]  # reegel: uueneb vähemalt kord kvartalis või muutus aastaga vähemalt viiendiku võrra
        v0, v1 = L.eelmine(n)[2], L._arvuks(n.tekst)
        assert re.search(r"iga (kuu|päev)|kvartalis", n.sagedus) or abs(v1 / v0 - 1) >= 0.2, i
    assert "Tulbad on võrreldavad ainult sama rea sees" in j and 'data-nr="' not in j


def test_varasem_vaartus_loetakse_registri_vordlusest():
    from register import Nr
    n = lambda v: Nr(id="x", kodu="too.html", ankur="a", mis="m", tekst="1", periood="p", vordlus=v, liik="statistika",  # noqa: E731
                     allikas="a", url="https://stat.ee/", uuendatud="2026", sagedus="iga kuu")
    assert L.eelmine(n("aasta varem 43\u202f273 (−12%)")) == ("aasta varem", "43\u202f273", 43273.0)
    assert L.eelmine(n("märtsis 17%"))[1:] == ("17%", 17.0)
    with pytest.raises(andmekiht.AndmeViga):
        L.eelmine(n("teistes ametites 3%"))


def test_kas_too_kaob_algab_arvust_mis_uueneb_iga_kuu(sait):
    h = sait[2]["too.html"]
    assert "Töötuse määr" in re.search(r"<h1>.*?</h1>", h).group(0)
    kohad = [h.index(f'id="{x}"') for x in ("tootus", "koondamised", "hoive", "ennustused")]
    assert kohad == sorted(kohad)


def test_avalehe_uudised_ei_oota_iga_paev_uut_kontrolli():
    """Nädala read on samad uudised, mis on andmetest juba kontrolli all; muu lingiga rida avalehel jääb kontrollijale."""
    import kontroll
    leht = ('<main><div class="pea"><h1>Seis 24.12.2026</h1></div><section id="nadal"><h2>Pealugu</h2><ul>'
            '<li><a href="https://naide.example/uudis">Uudis</a></li><li><a href="https://muu.example/">Muu</a></li></ul></section>'
            '<section id="liikuvad"><h2>Arv 5</h2><ul><li><a href="https://stat.example/">Rida 7</a></li></ul></section></main>')
    ids = [v["id"] for v in kontroll.lehe_vaited(leht, "index.html", {"https://naide.example/uudis"})]
    assert ids == ["rida:index.html#nadal:https://muu.example/", "rida:index.html#liikuvad:https://stat.example/", "jaotis:index.html#liikuvad"]


def test_tootuse_maara_uuendus_on_tabeli_viimane_uuendus(sait):
    """Kontrollija leid 24.12.2026: lehel oli andmete viimase muutuse päev, aga Eurostat oli tabelit hiljem uuendanud."""
    tabel = [r["uuendatud"] for r in andmekiht.loe_csv(JUUR / "sait" / "sisu" / "tabelite-uuendused.csv") if r["tabel"] == "une_rt_m"]
    assert tabel and sait[1]["tootuse-maar"].uuendatud >= max(tabel)


def test_kuhu_liikuda_ja_oma_ettevote_algavad_kiirema_andmega(sait):
    """Kadri 24.12.2026: ees on see, mis muutub kiiresti; kord aastas uuenev hõive ja käive on allpool."""
    lehed = sait[2]
    jrk = lambda h: re.findall(r'<section class="jaotis"[^>]*id="([^"]+)"', h)  # noqa: E731
    assert jrk(lehed["liikuda.html"]) == ["vabad", "it", "ametid", "tooandjad"]
    assert jrk(lehed["ettevote.html"]) == ["uued", "suurus", "korval"]
    pea = lehed["ettevote.html"].split('<section class="jaotis"')[0]
    if sait[1]["uued-ettevotted"].lisa["X"]["kasvu_osa"]:
        assert "e-residentide ettevõtted" in pea  # kasvu ei näidata ilma selle põhjuseta


def test_vabade_kohtade_pealkirja_suund_tuleb_andmetest(sait):
    import copy
    A, N = sait[0], sait[1]
    for kordaja, sona in ((1.2, "kasvas"), (0.8, "vähenes"), (1, "sama palju")):
        vk = copy.deepcopy(N["vabad-kohad"])
        eel = L._arvuks(L.eelmine(vk)[1])
        vk.vaartus = eel * kordaja
        for r in vk.lisa["alad"]:
            r["arv"] = 1
        assert sona in L.liikuda(A, {**N, "vabad-kohad": vk}, datetime.date(2026, 12, 24))[1]
