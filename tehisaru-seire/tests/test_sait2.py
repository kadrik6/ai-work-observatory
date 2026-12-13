"""Uue ülesehituse prototüüp (sait2): ehitus ja andmete vundamendi reeglid.

Prototüüp ei muuda praegust saiti. Need testid kontrollivad, et iga suur number elab ühes kohas,
lingid viivad olemas olevale lehele, pealkirjad on lühikesed ja lehtedel pole autori nime.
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
import register  # noqa: E402

TANA = datetime.date(2026, 12, 11)


@pytest.fixture(scope="module")
def ehitatud(tmp_path_factory):
    A = andmekiht.lae()
    v, N = ehita2.ehita(tmp_path_factory.mktemp("sait2"), tana=TANA, A=A)
    return v, N, {f.name: f.read_text(encoding="utf-8") for f in v.glob("*.html")}


def test_kaheksa_lehte(ehitatud):
    _, _, lehed = ehitatud
    assert {f for f in lehed if not f.startswith("laud-")} == {"index.html", "too.html", "kasutus.html", "suund.html",
                                                              "suudab.html", "reeglid.html", "uudised.html",
                                                              "numbrid.html", "toolaud.html"}


def test_igal_lehel_uks_luhike_h1_numbriga(ehitatud):
    _, _, lehed = ehitatud
    for nimi, s in lehed.items():
        if nimi == "toolaud.html" or nimi.startswith("laud-"):
            continue  # töölaud: lauad on praeguse saidi lehed oma pealkirjadega
        h1 = re.findall(r"<h1[^>]*>(.*?)</h1>", s, re.S)
        assert len(h1) == 1, nimi
        puhas = re.sub(r"<[^>]+>", "", h1[0])
        assert len(puhas) <= 80, (nimi, puhas)
        assert re.search(r"\d", puhas), (nimi, puhas)


def test_suur_number_elab_uhes_kohas(ehitatud):
    _, N, lehed = ehitatud
    for i, n in N.items():
        kus = [f for f, s in lehed.items() if f'data-nr="{i}"' in s]
        assert kus == [n.kodu], (i, kus)


def test_numbril_on_allikas_ja_kuupaev(ehitatud):
    _, N, _ = ehitatud
    for n in N.values():
        assert n.url.startswith("https://") and n.allikas and n.uuendatud and n.periood


def test_registri_kontroll_ei_lase_vigast_numbrit_labi():
    with pytest.raises(Exception):
        register.Nr(id="x", kodu="too.html", ankur="hoive", mis="m", tekst="1", periood="2025", vordlus="",
                    liik="arvamus", allikas="a", url="https://a.ee", uuendatud="2026", sagedus="s")
    with pytest.raises(Exception):
        register.Nr(id="x", kodu="too.html", ankur="hoive", mis="m", tekst="1", periood="2025", vordlus="",
                    liik="statistika", allikas="a", url="http://a.ee", uuendatud="2026", sagedus="s")


def test_ehitus_kukub_kui_number_on_kahes_kohas(ehitatud, tmp_path):
    v, N, lehed = ehitatud
    for f, s in lehed.items():
        (tmp_path / f).write_text(s, encoding="utf-8")
    i = next(iter(N))
    vale = next(f for f in lehed if f != N[i].kodu)
    (tmp_path / vale).write_text(lehed[vale].replace("</main>", f'<div data-nr="{i}"></div></main>'), encoding="utf-8")
    with pytest.raises(ehita2.EhitusViga):
        ehita2.kontrolli(tmp_path, N)


def test_sisemised_lingid_viivad_olemas_olevale_ankrule(ehitatud):
    _, _, lehed = ehitatud
    idd = {f: set(re.findall(r'\sid="([^"]+)"', s)) for f, s in lehed.items()}
    for f, s in lehed.items():
        for href in re.findall(r'href="([^"#:]*\.html)?(?:#([^"]*))?"', s):
            leht, ankur = href[0] or f, href[1]
            if not href[0] and not ankur:
                continue
            assert leht in lehed, (f, href)
            if ankur:
                assert ankur in idd[leht], (f, href)


def test_autori_nime_pole(ehitatud):
    v, _, lehed = ehitatud
    tekstid = list(lehed.values()) + [c.read_text(encoding="utf-8") for c in v.glob("*.css")]
    assert not any(ehita2.NIMI.search(t) for t in tekstid)


def test_prototuup_ei_lahe_otsingusse(ehitatud):
    _, _, lehed = ehitatud
    assert all('name="robots" content="noindex' in s for s in lehed.values())


def test_koondamise_pohjus_pole_tehisaru(ehitatud):
    """Ring 8: ettevõtted ei ütle seda ausalt, seega saidil pole „tehisaru kui koondamise põhjus“."""
    _, _, lehed = ehitatud
    tekst = re.sub(r"<[^>]+>", " ", lehed["too.html"])
    assert not re.search(r"koonda\w* (põhjus|põhjuseks)\w* (on |oli )?tehisaru", tekst, re.I)


def test_pealkirjas_pole_kogutud_kirjete_arvu(ehitatud):
    """Kadri 2.12: h1 ja h2 ei loe kokku seire enda kogutud kirjeid (uudiseid, ennustusi)."""
    _, _, lehed = ehitatud
    for f, s in lehed.items():
        for h in re.findall(r"<h[12][^>]*>(.*?)</h[12]>", s, re.S):
            puhas = re.sub(r"<[^>]+>", "", h)
            assert not re.search(r"\d+ (uudis|ennustus|kirjet)", puhas), (f, puhas)


def test_pildid_logod_ja_teemaluliti_nagu_praegusel_saidil(ehitatud):
    """Kadri 11.12.2026: prototüübil samad visuaalid mis praegusel saidil (taustapilt, uudiste logod, disainisüsteem)."""
    v, _, lehed = ehitatud
    assert (v / "pilt" / "avaleht.jpg").exists() and (v / "pilt" / "avaleht-tume.jpg").exists()
    assert 'src="pilt/logod/' in lehed["uudised.html"]
    for f in re.findall(r'src="(pilt/logod/[^"]+)"', lehed["uudised.html"]):
        assert (v / f).exists(), f
    assert all('class="teema"' in s and 'href="tokenid.css"' in s for s in lehed.values())
    css = (v / "v2.css").read_text(encoding="utf-8")
    assert 'url("pilt/avaleht.jpg")' in css and 'url("pilt/avaleht-tume.jpg")' in css


def test_uudised_on_avalehe_esimesel_ekraanil_ja_igal_kusimusel(ehitatud):
    """Kadri 11.12.2026: uudised on saidi tõmbenumber. Avalehel on uudisvoog vastuste kõrval; värske täpp ainult 48 h uudistel."""
    _, _, lehed = ehitatud
    s = lehed["index.html"]
    assert s.index('class="uudisvoog"') < s.index('id="h-uus"')
    voog = s[s.index('class="uudisvoog"'):s.index("</section>", s.index('class="uudisvoog"'))]
    for li in re.findall(r"<li[^>]*>.*?</li>", voog, re.S):
        d = re.search(r'datetime="([\d-]+)"', li).group(1)
        varske = (TANA - datetime.date.fromisoformat(d)).days * 24 < 48
        assert ('class="tapp"' in li) == varske, d
    assert 'class="silt">uudis<' not in s  # tavaline uudis ei saa silti
    for f in ("too.html", "kasutus.html", "suund.html", "suudab.html", "reeglid.html"):
        assert "Uudised ja otsused, viimased 30 päeva" in lehed[f]


def test_toolaud_hoiab_tehnilise_pildi_alles(ehitatud):
    """Kadri 11.12.2026 kaardil „Töölaud samal saidil“: põhivaade on viis küsimust, praeguse saidi lauad on ühe
    alamlehe all, igal laual on link küsimusele ja küsimuse lehel link lauale."""
    import toolaud as T
    v, _, lehed = ehitatud
    for uus, vana, nimi, kys in T.LAUAD:
        s = lehed[uus]
        assert 'href="stiil.css"' in s and 'src="sait.js"' in s and 'class="v2top"' in s
        assert 'aria-current=page>Töölaud' in s.replace('"', "")  # menüüs on Töölaud märgitud
        assert f'href="{kys}"' in s and 'href="toolaud.html"' in s
        assert f'href="{uus}"' in lehed[kys]  # küsimuse lehelt lauale
        assert f'href="{uus}"' in lehed["toolaud.html"]
        # praeguse saidi lingid, mida töölauas pole, viivad päris saidile; sisemised lingid on olemas
        assert all(h in lehed for h in re.findall(r'href="(?!https?:|mailto:)([^"#]+\.html)', s)), uus
    for f in ("stiil.css", "sait.js", "paise.css"):
        assert (v / f).exists()
    assert ".v2top" in (v / "paise.css").read_text(encoding="utf-8")
    assert all('href="toolaud.html"' in s for s in lehed.values())  # menüüs igal lehel


def test_uudiste_voog_on_korrektne_atom(ehitatud):
    """Uurimus 12.12.2026: Atom-voog, uusimad ees, ilma üldiste päevakordadeta ja autori nimeta; igal lehel link voole."""
    import xml.etree.ElementTree as ET
    v, _, lehed = ehitatud
    tekst = (v / "uudised.xml").read_text(encoding="utf-8")
    juur = ET.fromstring(tekst)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    kirjed = juur.findall("a:entry", ns)
    assert 10 <= len(kirjed) <= 40
    ajad = [k.find("a:updated", ns).text for k in kirjed]
    assert ajad == sorted(ajad, reverse=True)
    assert juur.find("a:updated", ns).text == ajad[0]
    assert all(k.find("a:link", ns).get("href").startswith("http") for k in kirjed)
    assert not any("päevakord" in k.find("a:title", ns).text.lower() for k in kirjed)
    assert not ehita2.NIMI.search(tekst)
    assert all('type="application/atom+xml"' in s for s in lehed.values())
    assert 'href="uudised.xml"' in lehed["uudised.html"]


def test_laudade_andmed_csv_na(ehitatud):
    """Uurimus 12.12.2026: laua all on lingid CSV-failidele, failid on samad mis andmekihis ja töölauas on nende tabel."""
    import toolaud as T
    v, _, lehed = ehitatud
    for laud, failid in T.ANDMED.items():
        for f in failid:
            assert f'href="andmed/{f}"' in lehed[laud]
            assert (v / "andmed" / f).read_bytes() == (JUUR / "sait" / "sisu" / f).read_bytes()
            assert f'href="andmed/{f}"' in lehed["toolaud.html"]
        assert "algallika tingimused" in lehed[laud]


def test_wef_eesti_profiil_on_kolmel_lehel_eesti_ees(ehitatud):
    """Kadri 13.12.2026: WEF Future of Jobs 2027. Eesti number (lk 141–142) on jaotise vastuses, maailma number
    ainult klõpsu taga („Võrdlus maailmaga“), iga jaotis ütleb, et need on suurettevõtete ootused, mitte mõõtmine."""
    _, _, lehed = ehitatud
    W = register.wef()
    assert W["eesti"]["lk"] == "141–142" and W["pdf"].startswith("https://")
    for leht in ("too.html", "kasutus.html", "suund.html"):
        m = re.search(r'<section class="jaotis" id="tooandjad".*?</section>', lehed[leht], re.S)
        assert m, leht
        jaotis = m.group(0)
        nahtav, _, peidus = jaotis.partition("<details>")
        assert "Võrdlus maailmaga" in peidus
        assert "Eestis tegutsevate" in nahtav or "Eestis tegutsevatest" in nahtav
        assert "maailm" not in re.sub(r"<[^>]+>", " ", nahtav).lower(), leht
        assert "mitte mõõtmine" in jaotis
    too = lehed["too.html"]
    assert f'{W["eesti"]["kasvu_ootab_pr"]}%' in too and "ISCO 42" in too
    assert f'{W["eesti"]["koolitust_vajab_pr"]} töötajat 100-st' in lehed["suund.html"]
    assert "eis.ee/teenused/tehisaru-toetus" in lehed["kasutus.html"]


def test_mida_oppida_oskuste_kaart_ja_tehniline_pool(ehitatud):
    """Kadri 13.12.2026: oskuste vajadus kõigiti kaetud, tehniline pool ka, ja lihtne jälgida. Lehel „Mida õppida?“ on
    oskuste kaart kolmes kihis (iga oskuse juures tõendi märk ja allikas), arendaja jaotis, ametlikud õppimisvõimalused
    ja jaotiste järjekord: kaart enne kuulutusi, ametid lõpus."""
    _, _, lehed = ehitatud
    K = register.oskuste_kaart()
    assert [k["id"] for k in K["kihid"]] == ["koik", "roll", "tehniline"]
    s = lehed["suund.html"]
    kaart = re.search(r'<section class="jaotis" id="kaart".*?</section>', s, re.S).group(0)
    for kiht in K["kihid"]:
        assert f'id="kiht-{kiht["id"]}"' in kaart
        for o in kiht["oskused"]:
            assert o["nimi"] in kaart and K["toend"][o["toend"]] in kaart
    assert kaart.count('class="kiht f"') == 1  # üks fookus
    jrk = [m for m in re.findall(r'<section class="jaotis" id="([a-z]+)"', s)]
    assert jrk.index("kaart") < jrk.index("kuulutused") < jrk.index("arendajale") and jrk[-1] == "ametid"
    assert "oppida" in jrk and "eesti.ai/padevusmudel" in s
    assert "Mida see ei näita" in re.search(r'id="arendajale".*?</section>', s, re.S).group(0)
    # EIS-i toetus: ametlik arv (Eesti.ai kokkuvõte 10.12.2026), mitte „üle 200“
    k = lehed["kasutus.html"]
    assert "Taotlusi tuli 223 ja toetuse sai 100 projekti" in k and "üle 200" not in k
