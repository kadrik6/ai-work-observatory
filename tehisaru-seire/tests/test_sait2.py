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


def test_lehtede_loend(ehitatud):
    _, _, lehed = ehitatud
    assert {f for f in lehed if not f.startswith("laud-")} == {"index.html", "too.html", "kasutus.html", "suund.html",
                                                              "liikuda.html", "ettevote.html", "reeglid.html", "uudised.html",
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
                # „#amet-2512“ avab skript ametite kaardi andmetest, mitte ankur
                assert ankur in idd[leht] or (leht == "too.html" and f'["{ankur[5:]}",' in lehed[leht]), (f, href)


def test_autori_nime_pole(ehitatud):
    v, _, lehed = ehitatud
    tekstid = list(lehed.values()) + [c.read_text(encoding="utf-8") for c in v.glob("*.css")]
    assert not any(ehita2.NIMI.search(t) for t in tekstid)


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


def test_uudised_on_ainult_uudiste_lehel_uusimad_ees_kokkuvottega(ehitatud):
    """Kadri 15.12.2026: uudised ühes kohas (uudiste leht), uusimad ees, suur uudis märgitud, kokkuvõte kahel real ja
    klõpsuga lahti; sama asja ei näidata vaates kaks korda (ka menüü loeb)."""
    import lehed2 as L
    v, _, lehed = ehitatud
    A = andmekiht.lae()
    for f, s in lehed.items():
        # Kadri 24.12.2026: ka avaleht näitab viimase nädala olulisemaid uudiseid („mis on muutunud“), ilma kokkuvõteteta
        if f in ("uudised.html", "index.html") or f.startswith("laud-"):
            continue
        assert 'class="u-rida"' not in s and "Uudised ja otsused" not in s and "Kõik uudised" not in s, f
        # uudiserida (uudise_rida) on ainult uudiste lehel; koondamisteadete register ja riigi otsuste loend on
        # oma lehe sisu (andmed), mitte uudisvoog
        assert '<li data-k="' not in s and 'class="uudisvoog"' not in s, f
    s = lehed["uudised.html"]
    loend = s[s.index('id="u-loend"'):s.index("</ul>", s.index('id="u-loend"'))]
    read = re.findall(r"<li[^>]*>.*?</li>", loend, re.S)
    # Valikureegel (22.12.2026): loendis on valitud read ja peidetuna arhiivi read; välja jäetud ridu lehel ei ole.
    # Kehtib mõlema andmeseisuga: kui failis välja `tase` ei ole, on kõik read valitud ja arhiivi ridu ei ole.
    koos = sorted(andmekiht.faktiread(A), key=lambda u: (u["kuupaev"], bool(u.get("suur")), u.get("tase") != "arhiiv"), reverse=True)
    assert len(read) == len(koos) and sum('data-tase=' not in li for li in read) == len(A["uudised"]) > 0
    kuup = [re.search(r'datetime="([\d-]+)"', li).group(1) for li in read]
    assert kuup == sorted(kuup, reverse=True)  # uusimad ees
    for li, u in zip(read, koos):
        arh = u.get("tase") == "arhiiv"
        taust = L.varske_taust(u, TANA)  # viimase 7 päeva taust on näha (Kadri 24.12.2026)
        assert ('data-tase="arhiiv" hidden' in li) == (arh and not taust) and ('data-tase="taust">' in li or 'data-tase="taust" ' in li) == taust
        assert ("suur uudis</span>" in li) == (bool(u.get("suur")) and not arh)
        assert ('class="tapp"' in li) == (not arh and (TANA - datetime.date.fromisoformat(u["kuupaev"])).days * 24 < 48)
    assert sum('class="u-k"' in li for li in read) >= 0.9 * len(read)  # kokkuvõte peaaegu igal real
    assert not re.search(r"tehisaru nimetati|nimetas tehisaru", loend, re.I)  # ring 8
    assert 'class="silt">uudis<' not in s  # tavaline uudis ei saa silti
    filtrid = re.findall(r'class="u-f" data-k="([^"]*)"', s)
    assert filtrid[0] == "" and {"too", "suudab"} <= set(filtrid)
    nupud = re.findall(r'class="u-f"[^>]*>([^<]+)<', s)
    assert not set(nupud) & {k[2] for k in L.KYSIMUSED}  # filtri nimed ei korda menüüd
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "getElementById('u-loend')" in js and "aria-expanded" in js and "'Näita veel ('" in js
    css = (v / "v2.css").read_text(encoding="utf-8")
    assert ".uudised li[hidden] { display: none; }" in css and "-webkit-line-clamp: 2" in css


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
    # Kadri 15.12.2026: brauseris avatud voog tundus katkine; lehel nähtavat linki pole, voolugeja leiab voo päisest
    assert not any('<a href="uudised.xml"' in s for s in lehed.values())
    kokk = [k.find("a:summary", ns).text or "" for k in kirjed]
    assert sum(len(x) > 60 for x in kokk) >= len(kokk) * 0.8  # kokkuvõte ütleb sisu, mitte ainult allika nime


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
    ainult klõpsu taga („Võrdlus maailmaga“); lehel „Kes kasutab?“ on ploki asemel link (24.12.2026: plokk oli tühi). Iga jaotis ütleb, et need on suurettevõtete ootused, mitte mõõtmine."""
    _, _, lehed = ehitatud
    W = register.wef()
    assert W["eesti"]["lk"] == "141–142" and W["pdf"].startswith("https://")
    for leht in ("liikuda.html", "kasutus.html", "suund.html"):
        m = re.search(r'<section class="jaotis" id="tooandjad".*?</section>', lehed[leht], re.S)
        assert m, leht
        jaotis = m.group(0)
        nahtav, _, peidus = jaotis.partition("<details>")
        assert "Võrdlus maailmaga" in peidus or (leht == "kasutus.html" and not peidus and "<a href" in nahtav), leht
        assert "Eestis tegutsevate" in nahtav or "Eestis tegutsevatest" in nahtav
        viiteta = re.sub(r'<p class="viide">Võrdlus maailmaga on lehel .*?</p>', "", nahtav)  # link, mitte maailma number
        assert "maailm" not in re.sub(r"<[^>]+>", " ", viiteta).lower(), leht
        assert "mitte mõõtmine" in jaotis
    liikuda = lehed["liikuda.html"]
    assert f'{W["eesti"]["kasvu_ootab_pr"]}%' in liikuda and "ISCO 42" in liikuda
    assert f'{W["eesti"]["koolitust_vajab_pr"]} töötajat 100-st' in lehed["suund.html"]
    assert "eis.ee/teenused/tehisaru-toetus" in lehed["kasutus.html"]


def test_mida_oppida_oskuste_kaart_ja_tehniline_pool(ehitatud):
    """Kadri 13.12.2026: oskuste vajadus kõigiti kaetud, tehniline pool ka, ja lihtne jälgida. Lehel „Mida õppida?“ on
    oskuste kaart kolmes kihis (iga oskuse juures tõendi märk ja allikas), arendaja jaotis, ametlikud õppimisvõimalused
    ja jaotiste järjekord: kaart, kus õppida, alles siis kuulutused."""
    _, _, lehed = ehitatud
    K = register.oskuste_kaart()
    assert [k["id"] for k in K["kihid"]] == ["koik", "roll", "tehniline"]
    s = lehed["suund.html"]
    kaart = re.search(r'<section class="jaotis" id="kaart".*?</section>', s, re.S).group(0)
    for kiht in K["kihid"]:
        assert f'id="kiht-{kiht["id"]}"' in kaart
        for o in kiht["oskused"]:
            assert o["nimi"] in kaart and K["toend"][o["toend"]] in kaart
    assert "{" not in kaart, "loenduse oskused peavad olema lausesse pandud"
    assert kaart.count('class="kiht f"') == 1  # üks fookus
    jrk = [m for m in re.findall(r'<section class="jaotis" id="([a-z]+)"', s)]
    assert jrk[0] == "kaart" and jrk.index("oppida") < jrk.index("kuulutused") < jrk.index("arendajale") and "ametid" not in jrk
    assert "oppida" in jrk and "eesti.ai/padevusmudel" in s
    assert "Mida see ei näita" in re.search(r'id="arendajale".*?</section>', s, re.S).group(0)
    # EIS-i toetus: ametlik arv (Eesti.ai kokkuvõte 10.12.2026), mitte „üle 200“
    k = lehed["kasutus.html"]
    assert "Taotlusi tuli 223 ja toetuse sai 100 projekti" in k and "üle 200" not in k


# ---------------------------------------------------------------- Asendus päris saidiga (Kadri „jah kõik“ 13.12.2026)

def _jaotis(s, id_):
    m = re.search(rf'<section class="(?:uus )?jaotis" id="{id_}".*?</section>', s, re.S)
    assert m, id_
    return m.group(0)


def test_oppijad_ja_tootud_on_kasutuse_lehel(ehitatud):
    from kes_mida_teeb import KASUTAS, Ryhmad
    from komponendid import pr
    _, _, lehed = ehitatud
    R = Ryhmad(andmekiht.lae())
    kes = _jaotis(lehed["kasutus.html"], "kes")
    for ryhm in ("STUD", "UNE"):
        v0, v1 = R.eesti_vaja(KASUTAS, ryhm)
        assert f"{pr(v1, 0)}%" in kes and f"aasta varem {pr(v0, 0)}%" in kes, ryhm
    assert "Statistikaamet, IT71" in kes and "töö otsimiseks" in kes
    assert kes.count('class="r f"') <= 1, "üks fookus vaate kohta: jaotise fookus on h2 number"


def test_ameti_otsing_on_ainult_lehel_kas_too_kaob(ehitatud):
    """Üks kodu, mujalt viib link (23.12.2026). Alates 26.12.2026 on kodu leht „Kas töö kaob?“ (Kadri kaart „Jah, kogu leht nii“)."""
    import json
    v, _, lehed = ehitatud
    assert [f for f, h in lehed.items() if 'id="ma-andmed"' in h or 'id="minu-amet"' in h] == ["too.html"]
    assert 'href="too.html#minu-amet"' in lehed["index.html"] and '<a href="too.html#minu-amet">„Kas töö kaob?“</a>' in lehed["laud-oskused.html"]
    sec = _jaotis(lehed["too.html"], "minu-amet")
    D = json.loads(re.search(r'<script type="application/json" id="ma-andmed">(.*?)</script>', sec, re.S).group(1))
    assert len(D["ametid"]) > 300 and set(D["ryhmad"]) == set("123456789")
    assert all(a[3] in D["astmed"] for a in D["ametid"])
    assert 'id="ma-sisend"' in sec and "<noscript>" in sec and "<table>" in sec  # ilma skriptita jääb tabel
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "ma-andmed" in js and "#amet-" in js
    assert "uus = 'too.html' + location.hash" in js  # varem jagatud index.html#amet-… link jääb tööle
    assert re.search(r'href="(?:too\.html)?#koondamised"', sec) and 'id="koondamised"' in lehed["too.html"]


def test_ameti_otsing_leiab_ametinimetuse_ja_on_lehe_alguses(ehitatud):
    """Kadri 14.12.2026: „projektijuht“ ei leidnud, kolm tähte ei andnud midagi, „õpetaja“ andis pika segase loendi;
    otsing ja ametirühmade pilt peavad olema lehe alguses kõrvuti."""
    import json
    v, _, lehed = ehitatud
    sec = _jaotis(lehed["too.html"], "minu-amet")
    D = json.loads(re.search(r'<script type="application/json" id="ma-andmed">(.*?)</script>', sec, re.S).group(1))
    koodid = {a[0] for a in D["ametid"]}
    nimed = json.loads((v / "ametinimed.json").read_text(encoding="utf-8"))
    assert all(x[1] in koodid for x in nimed)  # iga ametinimetus viib ametile, millel on kaart
    assert [x[1] for x in nimed if x[0] == "projektijuht"]
    assert len({x[1] for x in nimed if "õpetaja" in x[0]}) >= 3  # õpetajad on mitu ametit: otsing näitab kimpu
    # otsingu tulemus tuleb kohe otsingu alla (#ma-koht), rühmade pilt on selle järel (23.12.2026)
    assert sec.index('id="ma-sisend"') < sec.index('<div id="ma-koht"></div>') < sec.index('class="ma-ryhmad"') < sec.index('class="ma-vastus"') and 'class="ma-ala"' in sec
    assert 'class="v2-ribad ma-12"' in sec and sec.count('class="t k"') == 12  # 12 tööliiki, jagatud riba
    assert sec.count('data-t="') == 12 and 'class="r f"' not in sec  # 12 tööliiki (otsus O2); sinine on ainult lugeja valik
    import ametikaart
    am = [{"kood": a[0], "nimi": a[1], "fte": a[2], "aste": a[3]} for a in D["ametid"]]
    assert sum(len(t["koodid"]) for t in D["tooliigid"].values()) == len(koodid)  # iga amet täpselt ühes tööliigis
    assert {ametikaart.tooliik_koodile(k) for k in ("2422", "2421", "2512", "1112", "2341")} == {"oigus", "finants", "it", "juhid", "haridus"}
    TL = ametikaart.tooliigid(am)
    assert [t["avatud"] for t in TL] == sorted((t["avatud"] for t in TL), reverse=True)
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "Math.min(3, viimane.length)" in js and "Math.max(4" not in js  # kolm tähte otsib
    assert "ametinimed.json" in js and "ma-kimp" in js


def test_ameti_redel_naitab_koiki_ameteid_ja_leht_ei_hyppa(ehitatud):
    """Kadri 15.12.2026: „Professor 1 984“ oli vale (see on kogu õppejõudude rühm), visuaale oli vähe, otsing võttis liiga
    palju ruumi ja navigatsioon läks paigast (päis läks laiemal ekraanil üle, valik keris lehte, aadressi ankur keris uuesti
    laadides). Redel: rida = ILO aste, lõik = amet; iga amet on täpselt üks lõik."""
    import json
    v, _, lehed = ehitatud
    for leht in ("too.html",):
        sec = _jaotis(lehed[leht], "minu-amet")
        D = json.loads(re.search(r'<script type="application/json" id="ma-andmed">(.*?)</script>', sec, re.S).group(1))
        assert sec.count('class="rd-r"') == 6
        lõigud = re.findall(r'<i data-k="(\d{4})"', sec)
        assert sorted(lõigud) == sorted(a[0] for a in D["ametid"])  # iga amet üks lõik
        h2 = re.search(r"<h2[^>]*>(.*?)</h2>", sec, re.S).group(1)
        assert "aste 3–4" in h2 and "hõivatutest" not in h2  # ei korda avalehe h1-te
    js = (v / "v2.js").read_text(encoding="utf-8")
    i = js.index("(function minuAmet()")
    ma = js[i:js.index("\n(function", i + 10)]
    # Valik ei keri lehte. Kaardini kerib ainult lugeja enda klõps real „Ameti kaart …“ otsingu all (ring A1, 21.12.2026)
    # ja jagatud lingi esimene avamine; uuesti laadides ja tagasi tulles ei kerita.
    assert "replaceState" not in ma and "tul.scrollIntoView" not in ma
    assert ma.count("kaart.scrollIntoView") == 1 and ma.index("alla.addEventListener('click'") < ma.index("kaart.scrollIntoView")
    naita = ma[ma.index("  function naita("):ma.index("\n  function ", ma.index("  function naita(") + 10)]
    assert "scroll" not in naita and "nav.type !== 'reload' && nav.type !== 'back_forward'" in ma
    assert "statistika eraldi ei loenda" in ma  # ametinimetuse arv ei ole rühma arv
    css = (v / "v2.css").read_text(encoding="utf-8")
    assert re.search(r"\.ma-valikud \{ position: absolute;", css)  # valikud ei lükka lehte alla


def test_ameti_otsing_pakub_valikuid_ja_avaliku_sektori_nimetusi(ehitatud):
    """Kadri 15.12.2026: avaliku sektori nõunike rollid ei olnud leitavad; otsing peab kolmandast tähest pakkuma valikuid,
    mitte tulemusi. Nimed tulevad ka Statistikaameti ametite klassifikaatorist; taseme („nõunik“) puhul pakub valdkondi."""
    import json
    v, _, lehed = ehitatud
    sec = _jaotis(lehed["too.html"], "minu-amet")
    D = json.loads(re.search(r'<script type="application/json" id="ma-andmed">(.*?)</script>', sec, re.S).group(1))
    koodid = {a[0] for a in D["ametid"]}
    nimed = {x[0]: x[1] for x in json.loads((v / "ametinimed.json").read_text(encoding="utf-8"))}
    for n, k in (("õigusnõunik", "2619"), ("poliitikanõunik", "2422"), ("referent", "3343"), ("eelarve peaspetsialist", "2411")):
        assert nimed.get(n) == k, n
    assert sum("nõunik" in n for n in nimed) >= 30
    assert "analüütikud" not in nimed and "analüütik" in nimed  # mitmus ei korda ainsust
    assert "nõunik" in D["tasemed"] and "peaspetsialist" in D["tasemed"]
    assert len(D["valdkonnad"]) >= 10 and all(vk[2] in koodid and vk[1] for vk in D["valdkonnad"])
    # valikute loend: combobox + listbox, kaart avaneb alles valikul
    assert 'role="combobox"' in sec and 'id="ma-valikud"' in sec and 'role="listbox"' in sec
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "naitaValikud" in js and "aria-activedescendant" in js and "ArrowDown" in js
    assert "sis.addEventListener('input', function () {" in js and "naitaValikud();\n  });" in js


def test_ameti_kaart_naitab_esco_pohioskusi(ehitatud):
    """Kadri otsused O1 ja O2 (15.12.2026): ESCO põhioskused erialased ja üldised, nimed muutmata; ESCO nime valikul selle
    ameti oskused, ametirühma valikul rühma sagedasemad; link jätab ESCO nime alles. Kaardi kolm nuppu ja plokid (ring A1,
    21.12.2026) on failis test_ameti_kaart.py."""
    import json
    v, _, lehed = ehitatud
    sec = _jaotis(lehed["too.html"], "minu-amet")
    kaart = sec[sec.index('id="ma-kaart"'):sec.index("</article>")]
    assert "Mida see töö nõuab" in kaart and "ESCO" in kaart
    nimed = json.loads((v / "ametinimed.json").read_text(encoding="utf-8"))
    O = json.loads((v / "oskused.json").read_text(encoding="utf-8"))
    assert all(len(x) == 3 and -1 <= x[2] < len(O["a"]) for x in nimed)
    pm = next(x for x in nimed if x[0] == "projektijuht")
    e_, u_ = O["a"][pm[2]]
    assert e_ and u_ and all(O["s"][i][1] == "e" for i in e_) and all(O["s"][i][1] == "u" for i in u_)
    assert pm[1] in O["g"] and O["g"][pm[1]][2] >= 1
    assert all(len(g[0]) <= 10 and len(g[1]) <= 10 for g in O["g"].values())
    # kaardi lingid viivad olemasolevatele ankrutele
    for leht, ankur in (("suund.html", "kiht-koik"), ("suund.html", "kiht-roll"), ("suund.html", "kiht-tehniline"),
                        ("laud-ettevotlus.html", "l-minu-ala")):
        assert f'id="{ankur}"' in lehed[leht], ankur
    assert 'href="laud-ettevotlus.html#l-minu-ala"' not in kaart  # ettevõtja uks on samal lehel (23.12.2026)
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "oskused.json" in js and "encodeURIComponent(silt)" in js
    assert "/^#amet-(\\d{4})(?:-([^\\/]+))?(?:\\/(oppida|praegu|liikuda))?$/" in js  # nimi ja lahtine plokk on aadressis


def test_ettevotja_vaade_toolaual(ehitatud):
    """Kadri otsus O4 (15.12.2026): töölaual tegevusala ja suuruse valik, ilma firmapõhise otsinguta."""
    import json
    v, _, lehed = ehitatud
    L = lehed["laud-ettevotlus.html"]
    D = json.loads(re.search(r'<script type="application/json" id="ev-andmed">(.*?)</script>', L, re.S).group(1))
    rr = {(r["liik"], r["ryhm"]): float(r["vaartus"]) for r in andmekiht.lae()["ryhmad"]
          if r["tabel"] == "IT1490" and r["naitaja"] == "E_AI_TANY"}
    assert D["kokku"] == rr[("tegevusala", "TOTAL")]
    assert len(D["alad"]) >= 15 and len(D["suurus"]) == 5 and "ICT" not in D["alad"]
    assert all(D["alad"][g][1] == rr[("tegevusala", g)] for g in D["alad"])
    assert 'id="ev-ala"' in L and 'id="ev-suurus"' in L and "<table>" in L  # ilma skriptita jääb tabel
    assert L.index('id="l-minu-ala"') < L.index('id="l-uued"')
    assert "ev-andmed" in (v / "sait.js").read_text(encoding="utf-8")  # töölaual on ainult sait.js
    # töölaua link vanale lehele viib uue saidi samale kohale, mitte päris saidi suunamisele
    assert 'href="kasutus.html#ettevotted"' in L and "tehisaruseire.ee/ettevotted" not in L


def test_ettevotete_tegevusalad_on_emtak_2025_nimedega(ehitatud):
    """15.12.2026: joonisel olid EMTAK 2008 nimed EMTAK 2025 koodidel (K = „Finants ja kindlustus“, tegelikult side ja
    programmeerimine)."""
    _, _, lehed = ehitatud
    sec = _jaotis(lehed["kasutus.html"], "ettevotted")
    assert "Finants" not in sec and "finants" not in sec and "Avalik haldus" not in sec
    assert "Side, programmeerimine" in sec


def test_hangete_head_naited_on_reeglite_lehel(ehitatud):
    _, _, lehed = ehitatud
    H = andmekiht.lae()["hanked_leht"]
    hea = [r for r in H["loend"] if r.get("hea") == 3]
    sec = _jaotis(lehed["reeglid.html"], "hanked")
    assert f"{len(hea)} hanget {len(H['loend'])}-st" in sec
    assert sec.count("pakkumust · kvaliteedi kaal") == len(hea)
    assert 'href="None"' not in sec


def test_strateegiad_ja_eesti_otsused_on_reeglite_lehel(ehitatud):
    _, _, lehed = ehitatud
    A = andmekiht.lae()
    st = _jaotis(lehed["reeglid.html"], "strateegiad")
    for x in A["strateegiad"]["strateegiad"]:
        assert x["url"].replace("&", "&amp;") in st, x["riik"]
    assert "ei võrrelda" in st
    riik = [u for u in A["uudised"] if u.get("teema") == "riik"]
    leht = lehed["reeglid.html"]
    eesti = _jaotis(leht, "eesti")
    # Kadri 24.12.2026: ees on see, mis muutub. Eesti otsused on enne ELi määruse ajajoont ja uusim on nähtaval
    assert leht.index('id="eesti"') < leht.index('id="maarus"')
    uusim = max((u for u in riik if u.get("riigi_liik") == "otsus"), key=lambda u: u["kuupaev"])
    ees = eesti.split("<details>")[0]
    assert uusim["url"].replace("&", "&amp;") in ees
    assert 1 <= ees.count("<li><a href=") <= 4
    # iga rida on jaotises täpselt üks kord: uusim vastuses, ülejäänud loendites
    assert eesti.count("<li><a href=") == len(riik) - 1


def test_ametliku_lehe_kuupaev_ei_ole_ehituse_paev():
    """Kuni 25.12.2026 näitas ELi määruse number „uuendatud“ juures saidi ehitamise päeva."""
    o = {"id": "x", "allikas": "Euroopa Komisjon, tehisintellekti määruse leht (uuendatud 7.11.2026), artikkel 4"}
    assert register._lehe_kuupaev(o) == "2026-11-07"
    with pytest.raises(andmekiht.AndmeViga):
        register._lehe_kuupaev({"id": "x", "allikas": "Euroopa Komisjon"})
    N = register.koosta(andmekiht.lae(), datetime.date(2026, 12, 25))
    assert N["jargmine-tahtaeg"].uuendatud < "2026-12-25"


def test_kuula_ja_vaata_on_uudiste_lehel(ehitatud):
    _, _, lehed = ehitatud
    E = andmekiht.lae()["ettekanded"]["ettekanded"]
    sec = _jaotis(lehed["uudised.html"], "kuula")
    for r in E:
        assert r["video"].replace("&", "&amp;") in sec, r["id"]
    assert "ei ole mõõtmistulemus" in sec
    # vaikimisi vähe ridu: rühmades on nähtaval kuni 2 rida, kokku umbes 12; ülejäänud on „Näita kõiki“ taga
    ruhmad = sec.split('id="kuula-tulekul"')[0]
    nahtav = re.sub(r"<details>.*?</details>", "", ruhmad, flags=re.S).count("<li>")
    assert nahtav <= 14, nahtav
    assert ruhmad.count("<li>") == len(E)
    for f, s in lehed.items():
        assert "kuula-ja-vaata.html" not in s, f  # kõik viited on prototüübi enda rühmale


def test_plaanid_on_ennustuste_juures(ehitatud):
    _, _, lehed = ehitatud
    P = andmekiht.lae()["ennustused"]["plaanid"]
    sec = _jaotis(lehed["too.html"], "ennustused")
    assert "plaanid A–E" in sec and P["url"] in sec
    for r in P["read"]:
        assert f'<b>{r["plaan"]}</b>' in sec


def test_varskuse_tabel_on_numbrite_lehel(ehitatud):
    _, _, lehed = ehitatud
    A = andmekiht.lae()
    sec = _jaotis(lehed["numbrid.html"], "varskus")
    assert sec.count("<tr><td>") == len(A["naitajad"])
    assert "Järgmine oodatav" in sec


def test_saidist_lehte_ei_ole_ja_jalus_utleb_olulise(ehitatud):
    """Kadri 24.12.2026: lehte „Saidist“ ei ole. Jaluses on see, mida lugeja vajab: tagasiside koht, tehisaru abi ja see,
    et sait ei ole ametlik statistika. Vana aadress suunatakse lehele „Numbrid ja allikad“."""
    import aadressid
    _, _, lehed = ehitatud
    assert aadressid.VANAD["saidist.html"] == "numbrid.html"
    for f, t in lehed.items():
        assert "saidist.html" not in t, f
        jalus = t.split('<footer class="jalus">')[1]
        assert "github.com/kadrik6/ai-work-observatory/issues" in jalus and "ega ole ametlik statistika" in jalus, f
        assert "tehisaru abiga" in jalus and 'href="numbrid.html"' in jalus, f


def _praegused_aadressid():
    """Päris saidi kõik aadressid: valmis vaadete lehed ja alamlehed (sait/vaated.json) ning vanad aadressid, mis
    juba praegu suunavad edasi (sait/ehita.VANAD_AADRESSID; moodul laetakse failitee järgi, nimi „ehita“ on testides teine)."""
    import importlib.util
    import json
    spec = importlib.util.spec_from_file_location("seire_praegune_ehita_t", JUUR / "sait" / "ehita.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    V = json.loads((JUUR / "sait" / "vaated.json").read_text(encoding="utf-8"))
    vv = V["vaated"] if isinstance(V, dict) else V
    lehed = {v["fail"] for v in vv if v["olek"] == "valmis" and not v.get("plokid_lehele")}
    lehed |= {s["fail"] for v in vv if v["olek"] == "valmis" for s in v.get("alamlehed", [])}
    return lehed | set(m.VANAD_AADRESSID)


def test_iga_praegune_aadress_viib_uude_kohta(ehitatud):
    import aadressid
    _, _, lehed = ehitatud
    praegu = _praegused_aadressid()
    assert len(praegu) >= 40
    katmata = praegu - set(aadressid.VANAD) - set(aadressid.SAMA)
    assert not katmata, katmata
    for f in aadressid.SAMA:
        assert f in lehed and f not in aadressid.VANAD
    for vana, uus in aadressid.VANAD.items():
        leht, _, ankur = uus.partition("#")
        assert vana not in lehed and leht in lehed, vana
        assert not ankur or f'id="{ankur}"' in lehed[leht], uus


def test_vercel_suunad_on_puhtad_ja_pusivad():
    import aadressid
    S = aadressid.vercel_suunad()
    assert len(S) == 2 * len(aadressid.VANAD)
    assert len({s["source"] for s in S}) == len(S)
    assert all(s["permanent"] is True and ".html" not in s["destination"] for s in S)
    assert {"source": "/too-minu-amet", "destination": "/too", "permanent": True} in S
    assert {"source": "/saidikaart.html", "destination": "/", "permanent": True} in S


def test_otsingumootorid_ja_kulastuste_loendur(ehitatud):
    import json
    v, N, lehed = ehitatud
    kaart = (v / "sitemap.xml").read_text(encoding="utf-8")
    assert kaart.count("<loc>") == len(lehed) and "<loc>https://www.tehisaruseire.ee/</loc>" in kaart
    assert "Sitemap: https://www.tehisaruseire.ee/sitemap.xml" in (v / "robots.txt").read_text(encoding="utf-8")
    for f, s in lehed.items():
        assert "noindex" not in s, f
        assert '<link rel="canonical" href="https://www.tehisaruseire.ee/' in s, f
        assert "/_vercel/insights/script.js" in s, f
        assert 'type="application/atom+xml"' in s, f
        assert '<meta name="description" content="' in s, f
    for f in {n.kodu for n in N.values()} | {"index.html"}:
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', lehed[f], re.S)
        o = json.loads(m.group(1).replace("<\\/", "</"))
        ds = o["@graph"] if f != "index.html" else o["@graph"][1]["dataset"]
        assert all(d["@type"] == "Dataset" and len(d["description"]) >= 50 and d["isBasedOn"].startswith("https://") for d in ds), f
    assert len(re.findall(r'"@type":"Dataset"', lehed["index.html"])) == len(N)


def test_avalik_ehitus_on_ilma_prototuubi_markega(tmp_path):
    A = andmekiht.lae()
    v, _ = ehita2.ehita(tmp_path / "s", tana=TANA, A=A, avalik=True)
    s = (v / "index.html").read_text(encoding="utf-8")
    assert 'class="proto"' not in s and "Prototüüp uuest ülesehitusest" not in s


def test_kest_tuleb_mallist(ehitatud):
    """Kadri 13.12.2026 „jah“: kest on Jinja2 mallis;
    puuduv mallimuutuja peatab ehituse (StrictUndefined) ja andmed lähevad läbi automaatse escape'i."""
    import mall  # enne jinja2: mall lisab teele repo kausta sait2/kaasas
    import jinja2
    mallid = Path(mall.__file__).parent / "mallid"
    assert (mallid / "kest.html").exists()
    assert mall.MALLID.autoescape and mall.MALLID.undefined is jinja2.StrictUndefined
    with pytest.raises(jinja2.UndefinedError):
        mall.renderda("kest.html", fail="index.html")
    kood = (Path(mall.__file__).parent / "ehita2.py").read_text(encoding="utf-8")
    assert "<!doctype html>" not in kood, "kest peab tulema mallist, mitte Pythoni stringist"
    # escape: & andmetes läheb lehele kujul &amp; (mallis pole käsitsi escape'i vaja)
    assert mall.MALLID.from_string("{{ x }}").render(x="A & B <i>") == "A &amp; B &lt;i&gt;"


def test_pohivaade_ei_viita_vanale_lehele_mis_suunatakse_tagasi(ehitatud):
    """13.12.2026: kui põhivaade viitab üksikasjade jaoks päris saidi lehele, mille aadress vahetuse järel suunatakse
    prototüüpi tagasi, kaob see sisu. Täis sisu on töölaual (laud-hanked, laud-avalik, laud-ettevotlus)."""
    import aadressid
    _, _, lehed = ehitatud
    for f, s in lehed.items():
        if f.startswith("laud-"):
            continue  # töölaua lauad on päris saidi lehtede koopiad; nende lingid lähevad suunamise kaudu õigesse kohta
        for vana in re.findall(r'href="https://www\.tehisaruseire\.ee/([a-z0-9-]+\.html)', s):
            assert vana not in aadressid.VANAD, (f, vana)
    for uus in ("laud-hanked.html", "laud-avalik.html"):
        assert uus in lehed and lehed[uus].count("<h1") == 1, uus
    assert aadressid.VANAD["hanked.html"] == "laud-hanked.html" and aadressid.VANAD["avalik-sektor.html"] == "laud-avalik.html"


def test_litsents_on_repos_ja_jaluses(ehitatud):
    """Kadri 13.12.2026 kaardil: kood MIT, saidi sisu CC BY 4.0. Litsents katab ainult seire enda sisu."""
    _, _, lehed = ehitatud
    juur = JUUR.parent
    assert (juur / "LICENSE").read_text(encoding="utf-8").startswith("MIT License")
    assert "Kadri" not in (juur / "LICENSE").read_text(encoding="utf-8")  # nimi on saidilt ja litsentsist ära (27.11.2026)
    sisu = (juur / "SISU-LITSENTS.md").read_text(encoding="utf-8")
    assert "CC BY 4.0" in sisu and "Algallikate andmed" in sisu
    for f, s in lehed.items():
        assert 'rel="license"' in s and "CC BY 4.0" in s, f


def test_toolaua_sellel_lehel_rida_kleepub_paise_alla(ehitatud):
    """Kadri 14.12.2026: töölaua „Sellel lehel“ rida liikus kaasa, aga eristav taust puudus. Skript peab leidma ka
    prototüübi päise (header.v2top), muidu jääb --top-h seadmata, klass „kleepub“ ei tule ja taust on läbipaistev."""
    v, _, lehed = ehitatud
    js = (v / "sait.js").read_text(encoding="utf-8")
    assert "querySelector('header.top, header.v2top')" in js and "querySelector('header.top')" not in js
    laud = lehed["laud-arendajad.html"]
    assert '<header class="v2top">' in laud and 'class="lehel lehel-rida"' in laud


def test_ettevotja_vaade_on_lehel_oma_ettevote(ehitatud):
    """Kadri kaart „Ainult eelvaade O1+O2“ (15.12.2026): lugeja leiab tegevusala ja suuruse järgi, kus ta seisab.
    26.12.2026 kolis vaade avalehelt siia (Kadri kaart „Jah, kogu leht nii“)."""
    import json
    v, _, lehed = ehitatud
    s = lehed["ettevote.html"]
    assert 'class="kysimused"' not in lehed["index.html"]  # menüü küsimusi teist korda ei ole
    D = json.loads(re.search(r'<script type="application/json" id="ev-andmed">(.*?)</script>', s, re.S).group(1))
    assert len(D["alad"]) >= 15 and len(D["suurus"]) == 5
    # joonis: iga tegevusala (v.a kokkuvõte „Töötlev tööstus kokku“) ja suurus on rida-nupp, valik ilma rippmenüüta
    sev = _jaotis(s, "ettevotja")
    assert sev.count('class="ev-r" data-ala=') == len(D["alad"]) - 1 and 'data-ala="C"' not in sev
    assert sev.count('class="ev-r" data-suurus=') == 5 and 'id="ev-ala"' not in sev
    assert "Vali oma tegevusala" not in sev  # pealkirjas ei ole juhist
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "data-uks" not in js and "#ettevotja" in js and "D.tooliigid[t]" in js and "ev-andmed" in js



def test_kontrolli_ring_a_vead_on_parandatud(ehitatud):
    import json
    """Põhjalik kontroll 15.12.2026: koondamiste vale seos, otsingu järjestus, uudiste negatiivne arv, surnud link,
    vana kaart, ainsus/mitmus ja pearühma rida."""
    v, _, lehed = ehitatud
    for leht, link in (("too.html", '#koondamised"'),):
        sec = _jaotis(lehed[leht], "minu-amet")
        assert link in sec, leht
        D = json.loads(re.search(r'<script type="application/json" id="ma-andmed">(.*?)</script>', sec, re.S).group(1))
        assert "koondajad" not in D  # firma nime ei seota ametiga
        assert 'id="ma-ryhm"' not in sec and 'id="ma-koond"' not in sec
    assert 'id="koondamised"' in lehed["too.html"]
    js = (v / "v2.js").read_text(encoding="utf-8")
    i = js.index("(function minuAmet()")
    ma = js[i:js.index("\n(function", i + 10)]
    assert "koondajad" not in ma and "'ma-ryhm'" not in ma
    assert "function samaNimi" in ma and "!samaNimi(silt, r[1])" in ma
    assert "function ryhmas" in ma and "eraldi(o.n, q, true)" in ma  # nimi algab sõnaga, siis rühma nimi, siis suurus
    # uus otsing peidab vana kaardi ja rea, mis kaardini viib
    assert "function sulgeKaart() { kaart.hidden = true; alla.hidden = true; kaart.removeAttribute('data-kood');" in ma
    assert "if (!kaart.hidden || kaart.getAttribute('data-kood')) sulgeKaart();" in ma
    assert "scrollIntoView()" not in ma
    # ametinimetuse kõrval ei ole rühma arvu kui selle nimetuse arvu (15.12.2026: professor ja pea 2000 inimest)
    assert "(hinnang ametirühmale)" in ma and "Kogu rühmas töötab" in ma and "'Kogu rühm: ' + nf(r[2])" in ma
    assert "esile(o, viimaneNoot)" in ma  # akna suuruse muutus ei kirjuta märget vanaks
    # aste ei ole kasutus: kasutus sõltub inimesest (15.12.2026)
    assert "Aste ei ütle, kui palju tehisaru selles töös kasutatakse" in _jaotis(lehed["too.html"], "minu-amet")
    assert "Math.max(0, kokku - piir)" in js
    css = (v / "v2.css").read_text(encoding="utf-8")
    assert "[hidden] { display: none !important; }" in css


def test_ettevotete_suurus_ja_uhe_inimese_firmad(ehitatud):
    """15.12.2026: lehel „Oma ettevõte?“ (kuni 23.12.2026 avalehel) on firmade arv ja käive suuruse järgi ning ühe inimese firmad käibe ja kasumi
    järgi (äriregistri aruanded). Rida on nupp, vastus on pealkirjas; firmade nimesid ega registrikoode lehel ei ole."""
    import json
    v, _, lehed = ehitatud
    h = lehed["ettevote.html"]
    assert 'id="suurus"' not in lehed["index.html"] and 'href="ettevote.html"' in lehed["index.html"]
    D = json.loads((Path(__file__).resolve().parents[1] / "sait" / "sisu" / "ettevotete-suurus.json").read_text(encoding="utf-8"))
    assert [r["g"] for r in D["suurus"]] == ["1", "2-9", "10-49", "50-249", "250"]
    assert sum(r["tegutsevad"] for r in D["suurus"]) == D["tegutsevad"]
    assert sum(r["firmad"] for r in D["solo_kaive"]) == D["suurus"][0]["tegutsevad"]
    assert sum(r["firmad"] for r in D["solo_kasum"]) == D["suurus"][0]["tegutsevad"]
    assert 'id="suurus"' in h and 'id="es-andmed"' in h
    assert h.count('class="es-r es-r2"') == 5
    assert h.count('class="es-r"') == len(D["solo_kaive"]) + len(D["solo_kasum"])
    andmed = json.loads(re.search(r'<script type="application/json" id="es-andmed">(.*?)</script>', h, re.S).group(1))
    assert set(andmed["h"]) == {"s" + r["g"] for r in D["suurus"]} | {"k" + r["g"] for r in D["solo_kaive"]} | {"a" + r["g"] for r in D["solo_kasum"]}
    assert "registrikood" not in json.dumps(D)
    js = (v / "v2.js").read_text(encoding="utf-8")
    assert "#ettevotja .ev-r" in js and "#suurus .es-r" in js


def test_kuu_nimi_lauses_kaandub_ja_kui_lause_ees_on_koma(ehitatud):
    """Keeletoimetus 16.12.2026: „Registreeritud töötuid oli oktoober 2026 37 567“ oli käändeviga (kuu nimi lauses
    nimetavas) ja allikarida „uueneb kui EL muudab“ jättis kõrvallause koma ära. Sildis jääb „oktoober 2026“ õigeks."""
    from komponendid import kuu_om, kuus
    assert kuus("oktoober 2026") == "2026. aasta oktoobris" and kuus("2026-05") == "2026. aasta mais"
    assert kuu_om("2026-11") == "2026. aasta novembri"
    _, _, lehed = ehitatud
    kuud = "jaanuar|veebruar|märts|aprill|mai|juuni|juuli|august|september|oktoober|november|detsember"
    for nimi, html in lehed.items():
        tekst = re.sub(r"<[^>]+>", "", html)
        assert not re.search(rf"\b(?:oli|lõim on) (?:{kuud}) 20\d\d\b", tekst, re.I), nimi
        assert not re.search(r"uueneb kui\b|uueneb ühekordne|Küsitlus oli (?:" + kuud + ")", tekst), nimi
    assert re.search(r"\d{4}\. aasta \w+s oli Töötukassas arvel", re.sub(r"<[^>]+>", "", lehed["too.html"]))


def test_uuenemise_rida_vastab_allikale(ehitatud):
    """Sisuparandus 21.12.2026. METR-i leht ütleb alates 8.09.2026, et seda enam ei uuendata, aga registri rida lubas
    „uueneb, kui METR uue mudeli mõõdab“. Statistikaameti tabelite real oli „uueneb kord aastas (septembris)“ kohe
    oktoobri kuupäeva järel; nüüd on real avaldamiskalendri päev, kuni see on ees."""
    v, N, lehed = ehitatud
    metr = N["metr-kahekordistub"]
    assert metr.sagedus == "ei uuene (METR-i teade 8.09.2026)" and metr.uuendatud == "2026-05-08"
    for nimi in ("kasutus.html", "numbrid.html", "laud-mudelid.html"):
        tekst = re.sub(r"<[^>]+>", "", lehed[nimi])
        assert "kui METR uue mudeli mõõdab" not in tekst and "uueneb ei uuene" not in tekst, nimi
    assert "uuendatud 8.05.2026 · ei uuene (METR-i teade 8.09.2026)" in re.sub(r"<[^>]+>", "", lehed["kasutus.html"])
    # Kalendri päev on real ainult seni, kuni see on ees; pärast jääb üldine kuu.
    enne, parast = datetime.date(2026, 12, 21), datetime.date(2027, 9, 15)
    assert register.kord_aastas("IT1490", enne) == "kord aastas, uued andmed 15.09.2027"
    assert register.kord_aastas("IT71", enne) == register.kord_aastas("IT72", enne) == "kord aastas, uued andmed 16.09.2027"
    assert register.kord_aastas("IT1490", parast) == "kord aastas (septembris)"
    assert register.kord_aastas("TT2109", enne) == "kord aastas (septembris)"
    ett = N["ettevotted"]
    assert ett.allikas == "Statistikaamet, IT1490" and ett.sagedus == "kord aastas, uued andmed 15.09.2027"
    assert "uueneb kord aastas, uued andmed 15.09.2027" in re.sub(r"<[^>]+>", "", lehed["kasutus.html"])


def test_keeletoimetuse_majareeglid(ehitatud):
    """Keeletoimetus 20.12.2026, majareeglid: neljakohaline arv lauses on rühmitamata (rühmitus algab viiekohalisest),
    „Mida see ei näita“ algab sõnaga „Seda, …“ ja Töölaua leht kasutab pealkirjas ning lingitekstis lehe praegust nime.
    Kontrollitakse ainult malli teksti: uudiste pealkirjad tulevad kogujast ja neid see test ei puuduta."""
    assert register.arv(8595) == "8595" and register.arv(9999) == "9999"
    assert register.arv(37893) == "37\u202f893" and register.arv(158800) == "158\u202f800"
    _, _, lehed = ehitatud
    for nimi, html in lehed.items():
        tekst = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
        m = re.search(r"Mida see ei näita\.\s*(?:Kas|Kui|Mis|Kes|Kuidas|Miks|Milleks) |töölauas\b", tekst)
        assert not m, (nimi, m.group(0))
    for nimi in ("laud-tooriistad.html", "laud-ettevotlus.html", "laud-oskused.html"):
        m = re.search(r">(?:Minu amet|Kes mida teeb\?|Analüüsilaud|Ettevõtluse laud)<", lehed[nimi])
        assert not m, (nimi, m.group(0))
    assert "<h1>Tööriistad ja ELi pingeread</h1>" in lehed["laud-tooriistad.html"]
    assert "<h1>Ettevõtlus</h1>" in lehed["laud-ettevotlus.html"]
    assert '<a href="too.html#minu-amet">„Kas töö kaob?“</a>' in lehed["laud-oskused.html"]
    # leht ei lingi vana nimega iseendale
    assert 'href="laud-ettevotlus.html">Oma ettevõte<' not in lehed["laud-ettevotlus.html"]


def test_oskuste_kaardi_laused_kuulutuste_kohta_tulevad_paeva_andmetest():
    """28.12.2026: käsitsi kirjutatud lause nimetas sagedaseks oskusi (Power BI, pilv), mida samal päeval nimetas 7 ja 6 kuulutust."""
    import suund
    r = lambda nimi, ruhm, n: {"nimi": nimi, "ruhm": ruhm, "kuulutusi": n}  # noqa: E731
    koik = [r("Power BI", "andmed", 7), r("Python", "andmed", 20), r("Tehisaru", "tehisaru", 103), r("Excel", "andmed", 36), r("SQL", "andmed", 25)]
    it = [r("Java", "programmeerimine", 5), r("SQL", "andmed", 19), r("Tehisaru", "tehisaru", 63), r("Python", "andmed", 16)]
    v = suund.loenduse_oskused({"oskused": koik, "valdkonniti": [{"nimi": "Infotehnoloogia", "oskused": it}]})
    assert v == {"andmeoskused": "Excel, SQL ja Python", "it_oskused": "SQL, Python ja Java"}
    K = register.oskuste_kaart()
    loendus = [o["mis"] for k in K["kihid"] for o in k["oskused"] if o["toend"] == "loendus" and "sagedam" in o["mis"]]
    assert len(loendus) == 2 and all("{" in m for m in loendus)


def test_suund_ehitub_ka_siis_kui_it_kuulutusi_on_liiga_vahe(tmp_path):
    """20.12.2026: pühapäeval oli loetavaid IT-kuulutusi 99 (piir 100) ja igapäevane ehitus kukkus register.py-s.
    Piir jääb samaks; leht näitab siis kõigi kuulutuste osa ja ütleb, et IT-kuulutusi oli eraldi osakaaluks liiga vähe."""
    import copy
    import kasvavad
    A = copy.deepcopy(andmekiht.lae())
    O = A["ai_kuulutused"]["oskused"]
    it = next(f for f in O["valdkonniti"] if f["nimi"] == "Infotehnoloogia")
    it["loetavaid"] = kasvavad.SUUR_VALDKOND - 1
    for r in it["oskused"]:
        r["kuulutusi"] = min(r["kuulutusi"], it["loetavaid"])
    v, N = ehita2.ehita(tmp_path / "s", tana=TANA, A=A)
    assert "it-kuulutused-ai" not in N and "ka IT-le, protsenti ei arvutata" in N["kuulutused-ai"].vordlus
    s = (v / "suund.html").read_text(encoding="utf-8")
    assert 'data-nr="kuulutused-ai"' in s and re.search(r"valdkondades \d+–\d+% kuulutustest", s.split('id="kuulutused"')[1])
    # 28.12.2026: arv ilma protsendita on lehel ka alla piiri, muidu jääks mulje, et tehisaru küsitakse ainult 0–2% kuulutustest
    n_ai = next(r["kuulutusi"] for r in it["oskused"] if r["nimi"] == "Tehisaru")
    assert f"IT-kuulutustest nimetas tehisaru <b>{n_ai} kuulutust {it['loetavaid']}-st</b>, teistes suurtes valdkondades" in s
    assert ">Infotehnoloogia<" not in s.split('id="kuulutused"')[1].split("</section>")[0]
