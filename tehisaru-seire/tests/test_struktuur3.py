"""3. ring (Kadri 23.12.2026: „Kogu struktuur tuleb üle vaadata …“). Igal lugeja otsusel on üks leht:
„Kuhu liikuda?“ (kas vahetada ametit) ja „Oma ettevõte?“; vanad jagatud lingid viivad uude kohta."""
import copy
import datetime
import json
import re
import sys
from pathlib import Path

import pytest

ALUS = Path(__file__).resolve().parents[1]
for k in (ALUS / "sait", ALUS / "sait2"):
    if str(k) not in sys.path:
        sys.path.insert(0, str(k))

import aadressid  # noqa: E402
import andmekiht  # noqa: E402
import ehita2  # noqa: E402
import ettevote  # noqa: E402
import lehed2 as L  # noqa: E402
import liikuda  # noqa: E402
import register  # noqa: E402

TANA = datetime.date(2026, 12, 23)


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    A = andmekiht.lae()
    v, N = ehita2.ehita(tmp_path_factory.mktemp("s3") / "sait2", tana=TANA, A=A)
    return A, N, {p.name: p.read_text(encoding="utf-8") for p in Path(v).glob("*.html")}, (Path(v) / "v2.js").read_text(encoding="utf-8")


def _jaotis(html, ank):
    m = re.search(rf'<section[^>]*id="{ank}".*?</section>', html, re.S)
    assert m, ank
    return m.group(0)


def _tekst(html):
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def test_menuu_on_viis_kysimust_ja_kolm_abilehte(sait):
    _, _, lehed, _ = sait
    assert [k[1] for k in L.KYSIMUSED] == ["too.html", "kasutus.html", "suund.html", "liikuda.html", "ettevote.html"]
    assert "suudab.html" not in lehed
    for nimi, h in lehed.items():
        pais = h[h.index("<header"):h.index("</header>")]
        kohad = [pais.index(f'href="{f}"') for _, f, _, _ in L.KYSIMUSED]
        assert kohad == sorted(kohad), nimi
        assert all(f'href="{f}"' in pais for f in ("uudised.html", "reeglid.html", "toolaud.html")), nimi
        assert 'href="numbrid.html"' not in pais and 'href="numbrid.html"' in h, nimi  # allikate leht on jaluses


def test_kolinud_ankrud_viivad_uude_kohta_ja_skript_teab_sama(sait):
    _, _, lehed, js = sait
    plokk = js[js.index("var KOLIS = {"):js.index("};", js.index("var KOLIS = {"))]
    assert dict(re.findall(r"'([^']+)': '([^']+)'", plokk)) == aadressid.KOLIS
    for vana, uus in aadressid.KOLIS.items():
        leht, ank = vana.split("#")
        assert f'id="{ank}"' not in lehed[leht], vana
        leht, ank = uus.split("#")
        assert f'id="{ank}"' in lehed[leht], uus
    suunad = {r["source"]: r["destination"] for r in json.loads((ALUS.parent / "vercel.json").read_text(encoding="utf-8"))["redirects"]}
    assert suunad["/suudab"] == "/kasutus#mudelid" and suunad["/voimalus-oma-ettevote"] == "/ettevote"


def test_vabad_kohad_tegevusala_jargi_ja_kindel_lause(sait):
    _, N, lehed, _ = sait
    n = N["vabad-kohad"]
    alad = n.lisa["alad"]
    sec = _tekst(_jaotis(lehed["liikuda.html"], "vabad"))
    suurim = max(alad, key=lambda r: r["arv"])
    assert f'„{suurim["nimi"]}“' in sec and all(register.arv(r["arv"]) in sec for r in alad)
    juurde = [r for r in alad if r["eel"] is not None and r["arv"] > r["eel"]]
    if juurde:
        j = max(juurde, key=lambda r: r["arv"] - r["eel"])
        assert f'„{j["nimi"]}“: {register.arv(j["eel"])} → {register.arv(j["arv"])}'.replace("\u202f", " ").replace("\xa0", " ") in sec
    else:
        assert "Aastaga lisandus" not in sec
    for r in alad:  # „aasta varem 2025“ loeti aastaarvuks: arvu järel on alati „kohta“
        assert r["eel"] is None or " ".join(f'varem {register.arv(r["eel"])} kohta'.split()) in sec
    # kui avaldamata alad kokku on suuremad kui suurim avaldatud ala, ei tohi öelda „kõige rohkem“ ilma piiranguta
    peidus = copy.deepcopy(n)
    peidus.vaartus = sum(r["arv"] for r in alad) + suurim["arv"] + 1
    assert "avaldatud aladest kõige rohkem" in liikuda.vabad_kohad(peidus)
    vale = copy.deepcopy(n)
    vale.vaartus = sum(r["arv"] for r in alad) - 1
    with pytest.raises(L.AndmeViga):
        liikuda.vabad_kohad(vale)


def test_kuhu_liikuda_pealkiri_kukub_kui_kasv_ei_ole_vahe_avatud_ametites(sait):
    A, N, lehed, _ = sait
    kasv = N["kasvavad-ametid"].lisa["kasv"]
    vahe = sum(r["avatud"] < 50 for r in kasv)
    assert f"{N['kasvavad-ametid'].tekst} ametirühmas, neist {vahe} on tehisarule vähe avatud" in re.sub(r"</?b>", "", lehed["liikuda.html"])
    N2 = dict(N)
    N2["kasvavad-ametid"] = copy.deepcopy(N["kasvavad-ametid"])
    for r in N2["kasvavad-ametid"].lisa["kasv"]:
        r["avatud"] = 90
    with pytest.raises(L.AndmeViga):
        liikuda.liikuda(A, N2, TANA)


def test_oma_ettevotte_leht_vastab_failidele_ja_utleb_piirangu(sait):
    _, N, lehed, _ = sait
    h = lehed["ettevote.html"]
    m, k, u = N["vaikefirma-kaive"], N["korval-ettevotjad"], N["uued-ettevotted"]
    D = json.loads((ALUS / "sait" / "sisu" / "ettevotete-suurus.json").read_text(encoding="utf-8"))
    assert m.lisa["D"] == D and m.vaartus <= m.lisa["piir"] < m.vaartus + 100  # „alla 19 100“ ei ole mediaanist väiksem
    assert register.arv(m.lisa["piir"]) in h[h.index('<div class="pea">'):h.index('<section class="jaotis"')]
    assert "kinnisvara- ja valdusfirmad" in _tekst(h)
    rida = k.lisa["rida"]
    assert k.vaartus == rida[max(rida)] * 1000 or k.vaartus == rida[max(rida)]
    sec = _tekst(_jaotis(h, "uued"))
    assert u.lisa["vrd"] in h[h.index("<h1>"):h.index("</h1>")]
    assert " ".join(u.tekst.split()) in sec and "Hinnang võrdleb kahte allikat" in sec


def test_ettevotluskonto_tingimustel_on_allikas_ja_lugemise_paev(sait):
    """Maksu- ja Tolliameti leht avati ja loeti 23.12.2026. Kui tingimus muutub, muudetakse tekst ja kuupäev koos."""
    sec = _jaotis(sait[2]["ettevote.html"], "korval")
    assert f'<a href="{ettevote.KONTO["url"]}">Maksu- ja Tolliamet' in sec and "loetud 23.12.2026" in sec
    t = _tekst(sec)
    for x in ("20% laekunud summast", "22%, 24% või 26%", "40 000 eurot aastas", "ei saa end töötuna arvele võtta"):
        assert x in t, x


def test_ametikaardilt_ja_avalehelt_paaseb_molemale_uuele_lehele(sait):
    assert 'href="liikuda.html#ametid"' in _jaotis(sait[2]["too.html"], "minu-amet")
    h = sait[2]["index.html"]
    assert 'href="ettevote.html"' in h and 'href="ettevote.html#uued"' in h and 'href="too.html#minu-amet"' in h
    assert 'href="too.html#minu-amet"' in sait[2]["liikuda.html"]
