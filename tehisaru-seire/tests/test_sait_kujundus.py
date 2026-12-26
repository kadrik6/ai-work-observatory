"""Saidi (sait/) kujundus, telefonivaade, menüü, lingid ja ülesehitus."""

import json
import re
from pathlib import Path
from urllib.parse import urlparse

import pytest

from sait_abi import INIM, JUUR, KV, OMA, SAMAS, TEINE, _TELEFONIS_OMA_KUJU, _kontrast, _tabelid, _tokenid, ehita, tekst
import abi
import komponendid
import lehed_ulevaade
import lehed_uudised


def test_uks_h1_ja_iga_valmis_vaade_on_ehitatud(sait):
    for f, h in sait.items():
        assert h.count("<h1") == 1, f
    for v in ehita.lae_vaated():
        if v["olek"] == "valmis":
            assert v["fail"] in sait, v["id"]


def test_ehitamata_teema_pole_link():
    vaated = [{"id": "x", "fail": "x.html", "olek": "kavas"}, {"id": "y", "fail": "y.html", "olek": "valmis"}]
    assert "href" not in abi.link(vaated, "x", "X")
    assert 'href="y.html#a"' in abi.link(vaated, "y", "Y", "a")


def test_kontroll_leiab_katkise_lingi():
    with pytest.raises(ehita.EhitusViga):
        ehita.kontrolli("x.html", '<h1>a</h1><a href="puudub.html">x</a>', {"x.html"})
    with pytest.raises(ehita.EhitusViga):
        ehita.kontrolli("x.html", "<h1>a</h1><h3>b</h3>", {"x.html"})


def test_hoive_muutuse_jaotis_on_kirjeldus_mitte_pohjus(A, sait):
    s = sait["too.html"]
    jaotis = s[s.index('id="hoive"'):s.index('class="teema-lopp"')]
    assert "kirjeldus, mitte põhjus" in jaotis
    g = A["kokkupuude"]["aeg"][("EE", "T")]
    assert g[2025]["avatud"] / g[2022]["avatud"] < g[2025]["muud"] / g[2022]["muud"]


def test_menuu_on_neli_lugeja_kusimust(sait):
    # Uus ülesehitus (Kadri 30.11.2026 „hakkame soovituste järgi ehitama“): menüü on lugeja küsimuste järgi.
    # Varem (6.–27.11.2026) oli seitse teemat: Inimesed, Ettevõtted, Töö, Riik ja Eesti, Uudised, Usaldus.
    menuu = re.search(r'<ul class="menu">(.*?)</ul>', sait["index.html"], re.S).group(1)
    # 1.12.2026 (otsus O1): lugeja otsus on „mis oskust arendada“, seega on „Kus on võimalus?“ esimene küsimus
    assert re.findall(r">([^<>]+)</a>", menuu) == ["Avaleht", "Kus on võimalus?", "Mis muutub?", "Kes mida teeb?", "Mida riik ja EL otsustavad?"]
    assert "tulekul" not in menuu  # 30.11.2026 (2. samm): leht „Kus on võimalus?“ on valmis
    voim = [SAMAS, TEINE, OMA]  # 2.12.2026: ülevaateleht kadus, menüü avab esimese suuna lehe
    for f in voim:
        assert f'<a href="{SAMAS}" aria-current="page">Kus on võimalus?</a>' in sait[f], f
        assert re.findall(r'href="([^"]+)"', re.search(r'<ul class="alamlehed">(.*?)</ul>', sait[f]).group(1)) == voim, f
    # Teine ring (30.11.2026): „Inimesed“ asemel kaks rühmalehte. 1.12.2026 (O3): kõigi 16–74-aastaste plokid on ülevaate
    # lehe üksikasjades, oma lehte neil ei ole
    kes = ["kes-mida-teeb.html", "too-minu-amet.html", "kontoritoo.html", "too-toovahendid.html", "oppijad.html", "ettevotted.html",
           "avalik-sektor.html", "hanked.html"]
    for f in kes + ["hanked-naited.html"]:
        assert '<a href="kes-mida-teeb.html" aria-current="page">Kes mida teeb?</a>' in sait[f], f
        alam = re.search(r'<ul class="alamlehed">(.*?)</ul>', sait[f]).group(1)
        assert re.findall(r'href="([^"]+)"', alam) == kes, f
        assert re.findall(r">([^<>]+)</a>", alam) == ["Ülevaade", "Minu amet", "Kontoritöö ja spetsialistid", "Arendajad ja IT", "Õppijad ja tööotsijad",
                                                         "Ettevõtted", "Avalik sektor", "Riigihanked"], f
        # hangete näited on rea „Riigihanked“ all
        oma = {"hanked-naited.html": "hanked.html"}.get(f, f)
        assert alam.count('aria-current="page"') == 1 and f'href="{oma}" aria-current="page"' in alam, f
    assert '<ul class="sellel"></ul>' not in "".join(sait.values())
    muutub = ["uudised.html", "too.html", "mudelid.html", "ennustused.html", KV]  # 5.12.2026: „Kristallkuul“  # 2.12.2026: „Kas see on tõsi?“ on ära  # ring 5 (1.12.2026): leht „Mudelid“
    for f in muutub:
        assert '<a href="uudised.html" aria-current="page">Mis muutub?</a>' in sait[f], f
        alam = re.search(r'<ul class="alamlehed">(.*?)</ul>', sait[f]).group(1)
        assert re.findall(r'href="([^"]+)"', alam) == muutub and f'href="{f}" aria-current="page"' in alam, f
    assert '<a href="tehisaru-maarus.html" aria-current="page">Mida riik ja EL otsustavad?</a>' in sait["tehisaru-maarus.html"]
    assert 'class="alamlehed"' not in sait["tehisaru-maarus.html"]
    # Jaluse lehed: menüüs ei ole ühtki punkti märgitud, teist rida ei ole, jaluses on leht ise märgitud
    for f in ("too-kirjandus.html", "lahknevused.html", "kuidas-lugeda.html"):
        assert 'aria-current="page"' not in re.search(r'<ul class="menu">(.*?)</ul>', sait[f], re.S).group(1), f
        assert 'class="alamlehed"' not in sait[f], f
        jalus = re.search(r'<footer class="jalus">.*?</footer>', sait[f], re.S).group(0)
        assert f'<a href="{f}" aria-current="page">' in jalus, f
        assert re.findall(r'<p><a href="([^"]+)"', jalus) == ["kuidas-lugeda.html"]  # jalus algab lugemisjuhisega


def test_leht_ilma_menuupunktita_peatab_ehituse():
    # Leht, mis ei ole ühegi menüüpunkti all ega jaluses, oleks orb: ehitus peab kukkuma
    import kest
    vaated = [{"id": "a", "fail": "a.html", "menuu": "A", "olek": "valmis"},
              {"id": "b", "fail": "b.html", "menuu": "B", "olek": "valmis", "teema": "a", "alamlehed": [{"fail": "b2.html", "nimi": "B2"}]}]
    assert kest.lehe_teema(vaated, vaated[0], "a.html")["id"] == "a"
    with pytest.raises(ValueError):
        kest.lehe_teema(vaated, vaated[1], "b2.html")
    vaated[1]["alamlehed"][0]["jalus"] = True
    assert kest.lehe_teema(vaated, vaated[1], "b2.html") is None
    vaated[0]["alamlehed"] = [{"vaade": "b", "fail": "b.html", "nimi": "B", "ka": ["b2.html"]}]
    assert kest.lehe_teema(vaated, vaated[1], "b2.html")["id"] == "a"


def test_uus_margid_on_oranzid(sait):
    # Kadri 7.11.2026: „värvi kõik uus märgid oranziks“; „suur uudis“ jääb siniseks
    assert '<span class="u-l suur">uus</span>' not in sait["uudised.html"]
    assert '<span class="t uus">uus number</span>' not in "".join(sait.values())  # Kadri 8.11: ainult „uus“
    css = (ehita.SIIN / "stiil.css").read_text(encoding="utf-8")
    assert ".u-l.uus, .voog .t.uus { background: #f2a65e; color: #2b1a05; }" in css  # U8, Kadri 8.11.2026


def test_pikad_teemad_on_alamlehtedeks_jagatud(sait):
    # Kadri 6.11.2026: Töö, Inimesed ja Uudised eraldi alamlehtedeks; alamlehtede rida igal alamlehel
    vaated = ehita.lae_vaated()
    import kest
    for v in vaated:
        for s in v.get("alamlehed", []):
            if "vaade" in s:  # teise vaate leht sama menüüpunkti all; kontrollitakse selle vaate juures
                continue
            h = sait[s["fail"]]
            # 30.11.2026: menüüpunkt leitakse lehe, mitte vaate järgi (Töö lehed on kahe küsimuse all, Kirjandus jaluses)
            t = kest.lehe_teema(vaated, v, s["fail"])
            if t is None:
                assert s.get("jalus") and f'<a href="{s["fail"]}" aria-current="page">' in h, s["fail"]
                continue
            rida = re.search(r'<ul class="alamlehed">(.*?)</ul>', h).group(1)
            assert rida.count('aria-current="page"') == 1, s["fail"]
            assert all(f'href="{x["fail"]}"' in rida for x in t["alamlehed"] if not x.get("jalus"))
            assert f'<a href="{t["fail"]}" aria-current="page">{t["menuu"]}</a>' in h  # küsimus jääb menüüs valituks
    assert 'id="hoive"' in sait["too.html"] and 'id="uuritakse"' in sait["too-kirjandus.html"] and 'id="uuritakse"' not in sait["too.html"]


def test_ankurlink_teisele_lehele_peab_olemas_olema():
    with pytest.raises(ehita.EhitusViga):
        ehita.kontrolli_ankrud({"a.html": '<a href="b.html#x">x</a>', "b.html": '<p id="y"></p>'})


def test_saidi_ulesehitus_orbude_tupikute_ja_menuu_kontroll(sait):
    # Oskus andmesaidi-ulesehitus (Kadri 6.11.2026: „pidevad kontrollid on olulised“): iga ehitus kontrollib struktuuri
    import struktuur
    M = struktuur.moodik(sait)
    assert struktuur.vead(M) == []
    assert not [h for h in struktuur.hoiatused(M) if "tükeldamise piir ületatud" in h]


def test_struktuuri_kontroll_leiab_orvu_ja_tupiku():
    import struktuur
    leht = lambda keha: f'<title>{keha}</title><ul class="menu"><a aria-current="page">x</a></ul><main><h1>{keha}</h1>{keha}</main>'  # noqa: E731
    M = struktuur.moodik({"index.html": leht('<a href="a.html">a</a>'), "a.html": leht("tupik"), "b.html": leht('<a href="index.html">i</a>')})
    v = struktuur.vead(M)
    assert "a.html: tupik, siit ei pääse edasi" in v and "b.html: orb, ükski leht ei vii siia" in v


def test_vana_aadress_suunab_uuele(tmp_path, A):
    ehita.ehita(tmp_path, A)
    for vana, uus in ehita.VANAD_AADRESSID.items():
        assert f'url={uus}"' in (tmp_path / vana).read_text(encoding="utf-8")


def test_kasutusloogika_kontroll_leiab_puuduva_oleku():
    # Oskus kasutusloogika (6.11.2026): igal tasandil üks aktiivne märge, nupurühmas üks valitud, igal nupul nimi
    import struktuur
    leht = ('<title>t</title><ul class="menu"><a aria-current="page">x</a></ul><main><h1>t</h1><a href="index.html">i</a>'
            '<ul class="alamlehed"><a href="a.html">a</a></ul><div class="u-f" role="group"><button type="button">k</button></div>'
            '<button type="button"></button></main>')
    M = struktuur.moodik({"index.html": leht.replace("<title>t", "<title>i") + '<a href="a.html">a</a>', "a.html": leht})
    v = " ".join(struktuur.vead(M))
    assert "aktiivne märge" in v and "valitud nupp" in v and "ilma nimeta" in v


def test_navigatsioon_b_koik_teemad_sakid_ja_sellel_lehel(sait):
    # Kadri 6.11.2026 22:51 valis navigatsiooni B: „Kõik teemad“ paneel päises, alamlehed sakkidena pealkirja all
    # (mitte päises), „Sellel lehel“ paremal veerus; telefonis „Menüü“ ainult teemade linkidega (22:52).
    vaated = ehita.lae_vaated()
    teemad = [v for v in vaated if v["menuu"] and not v.get("teema") and v["olek"] == "valmis"]
    for f, h in sait.items():
        if not f.endswith(".html"):
            continue
        paneel = re.search(r'<nav class="mega-paneel".*?</nav>', h, re.S).group(0)
        assert all(f'href="{v["fail"]}"' in paneel for v in teemad), f
        pais = re.search(r'<header class="top">.*?</header>', h, re.S).group(0)
        assert 'class="alamlehed"' not in pais, f  # sakid on sisus, mitte päises
    for v in vaated:
        for s in v.get("alamlehed", []):
            h = sait[s["fail"]]
            main = re.search(r"<main.*?</main>", h, re.S).group(0)
            if s.get("jalus"):  # jaluse lehel teist rida ei ole (30.11.2026)
                assert 'class="alamlehed"' not in main and '<nav class="rada"' in main
                continue
            assert main.index('class="alamlehed"') > main.index("</h1>"), s["fail"]  # sakid pealkirja all
            assert '<nav class="rada"' in main
    # R1 (Kadri 8.11.2026 21:24): ainult rida sakkide all, paremat veergu pole ja sisu saab kogu laiuse
    assert 'class="lehel lehel-parem"' not in sait["too.html"] and 'class="lehel lehel-rida"' in sait["too.html"]
    assert ' raamiga' not in re.search(r"<main[^>]*>", sait["too.html"]).group(0)
    # Kleepuv rida on <main> otsene laps, muidu ei jää see kerimisel nähtavale
    for f, s in sait.items():
        if 'lehel-rida' not in s:
            continue
        enne = s[s.index("<main"):s.index('class="lehel lehel-rida"')]
        assert enne.count("<div") == enne.count("</div"), f'{f}: „Sellel lehel“ rida on div-i sees'

    assert '<nav class="rada"' not in sait["index.html"]


def test_kpi_plaadid_jargivad_lukustatud_valikut_ver1(sait):
    # Kadri 7.11.2026 21:46 „lukusta ver1“ (KPI-labor): kontekst plaatide kaupa, lugeja seda ei muuda
    h = sait["uudised.html"]
    assert "data-kiht" not in h and "pl-lyl" not in h  # 14.11.2026: avalehel plaate pole (signaalitahvel)
    for pid, osad in lehed_ulevaade.KPI_VER1.items():
        # 8.11.2026: ver1 laiendati alamlehtede päisele; iga plaat on täpselt ühel lehel
        lehed = [f for f, s in sait.items() if f'data-kpi="{pid}"' in s]
        assert len(lehed) == 1, (pid, lehed)
        pl = sait[lehed[0]].split(f'data-kpi="{pid}"')[1].split('</div>')[0].split('<span class="src">')[0]
        assert ('class="muut"' in pl) == ("muutus" in osad), pid
        assert ('class="kriba' in pl) == ("riba" in osad), pid
        assert ('class="tekst"' in pl) == ("tekst" in osad), pid
    # 8.11.2026 (Kadri: vähem teksti): legend on märk + sõna, mitte „oranž/tume kriips:“
    assert "ELi siht 80% (2030)" in h  # tahvli siht
    assert 'aria-label="keskvalitsus 28%, kohalik omavalitsus 27%"' in sait["avalik-sektor.html"]  # 17.11.2026: plaadi asemel tahvli rida
    assert "kriips:" not in "".join(sait.values())


def test_alamlehtede_paise_numbrid_on_ver1_plaadid(sait):
    # Kadri 8.11.2026: teiste lehtede päise numbrid ver1 kujule, iga plaat käsitsi valitud kontekstiga
    for f, h in sait.items():
        assert '<aside class="vastus"' not in h, f
        for pl in h.split('class="plaat kp"')[1:]:
            pl = pl.split('<span class="src">')[0]
            assert '<span class="lbl">' in pl and '<span class="ctx">' in pl, f


def test_struktuur_loeb_ainult_nahtavat_sakki():
    import struktuur
    s = '<main><p>yks kaks</p><div role="tabpanel" id="a" hidden><div><p>peidus tekst siin</p></div><h2>x</h2></div><h2>y</h2></main>'
    m = struktuur.moodik({"x.html": s})["x.html"]
    assert m["sonu"] == 3 and m["h2"] == 1


def test_uus_leht_avaneb_ulevalt():
    # Kadri MKUS-i kommentaar 8.11.2026: „suuna navigeerimisel alati lehe ülaossa, isegi kui olen eelmises vaates
    # alla scrollinud“. Brauseri kerimise taastamine on välja lülitatud; erand on #ankur ja tagasi-nupp.
    js = (Path(__file__).resolve().parents[1] / "sait" / "sait.js").read_text(encoding="utf-8")
    assert "history.scrollRestoration = 'manual'" in js
    assert "n.type === 'back_forward'" in js and "sessionStorage.setItem(VOTI" in js
    assert "if (location.hash || liigutas) return;" in js
    assert "}, true); // püüdefaasis" in js


def test_eksitav_silt_on_heleroosa(sait):
    # Kadri 8.11.2026 22:02: „eksitav silt võiks olla heleroosades toonides“
    # Silt kontrollitakse näidisreal: valikureegli (22.12.2026) järgi võivad kõik eksitavad väited olla arhiivis
    import lehed_uudised
    rida = lehed_uudised._uudis({"kuupaev": "2026-11-03", "piirkond": "maailm", "teema": "eksitav", "liik": "eksitav",
                                 "pealkiri": "Näidisväide", "url": "https://example.org/v", "allikas": "Näidisallikas"})
    assert '<span class="u-l risk">eksitav</span>' in rida
    css = (ehita.SIIN / "stiil.css").read_text(encoding="utf-8")
    assert ".u-l.risk { background: var(--eksitav-bg); color: var(--eksitav-ink); box-shadow: var(--eksitav-aar); }" in css
    assert "--eksitav-bg: #fce4ee; --eksitav-ink: #a3184f;" in css
    # tume teema: variant C punakam (Kadri 8.11.2026 22:14)
    assert ':root[data-seire-teema="dark"] { --eksitav-bg: transparent; --eksitav-ink: #ffa8b4; --eksitav-aar: inset 0 0 0 1px #e86a78; }' in css


def test_vaiketeema_on_pehme_ka_tumedas_seadmes():
    # Kadri 8.11.2026: Vercelis avanes tume teema, sest seade oli tumedas režiimis; vaikimisi peab olema Pehme.
    from sait import kest
    assert "prefers-color-scheme" not in kest.TEEMA_JS
    assert "t='soft'" in kest.TEEMA_JS


def test_kaks_teemat_hele_ja_tume():
    # Kadri 8.11.2026 22:15: Pehme on nüüd Hele (vaikimisi) ja senine valge Hele eemaldati.
    js = (ehita.SIIN / "sait.js").read_text(encoding="utf-8")
    assert "var JARG = ['soft', 'dark'];" in js and "soft: 'Hele', dark: 'Tume'" in js
    assert "'light'" not in js.split("var JARG")[1].split(";")[0]


def test_pohimenuu_on_m2_keskel_ilma_joonteta(sait):
    # Kadri 8.11.2026 22:50 „kasuta M2 riba“: hallid jooned läbipaistvad; 9.11 tavakirjas.
    # 2.12.2026 (ring 11, „Seire labor“): päis on üks rida: logo, neli küsimust, nupp „Analüüsilaud“, menüü ja teema.
    # Teemad on tavakirjas ilma vahejoonteta; valitud teema on paks ja sinise joonega all.
    css = (ehita.SIIN / "stiil.css").read_text(encoding="utf-8")
    pais = css.split("/* Päis: logo, neli küsimust", 1)[1].split("/* Jaotised:", 1)[0]
    assert "border-left" not in pais and "justify-content: center" not in pais
    assert "html[data-t] .menu a, html[data-t] .menu span { height: 40px; padding: 0; font-size: 14px; color: var(--ink-2);" in pais
    assert 'html[data-t] .menu a[aria-current="page"] { color: var(--ink); font-weight: 600; box-shadow: inset 0 -2px 0 var(--signal); }' in pais
    for f in ("index.html", "too.html", "analuusilaud.html"):
        top = re.search(r'<div class="top-1">(.*?)</header>', sait[f], re.S).group(1)
        assert top.index('class="mark"') < top.index('class="menu"') < top.index('class="nupp laud-nupp"') < top.index('class="teema"'), f
        assert 'class="top-2"' not in sait[f], f
    assert '<a class="nupp laud-nupp" href="analuusilaud.html" aria-current="page">' in sait["analuusilaud.html"]


def test_sait_ei_loe_teiste_lehtede_faile():
    # Kadri 8.11.2026: sait ei võta infot Kadri teistelt lehtedelt; kõik tuleb otse allikatest
    from pathlib import Path
    sait_kaust = Path(__file__).resolve().parent.parent / "sait"
    for p in sait_kaust.glob("*.py"):
        t = p.read_text(encoding="utf-8")
        for keelatud in ("analuus-andmed.csv", "digiriik-2027", "jagatav-", "Tehisaru 2027 lehe"):
            assert keelatud not in t, (p.name, keelatud)
    for p in (sait_kaust / "sisu").glob("*.csv"):
        assert "Tehisaru 2027" not in p.read_text(encoding="utf-8"), p.name


def test_a1_kujundus_kogu_saidil(A, sait):
    # Kadri 8.11.2026 23:41: „A1 teema sobib kõige paremini“ (katseleht kirjeldused/stiilid/t2027-seire)
    import kest
    css = (ehita.SIIN / "stiil.css").read_text(encoding="utf-8")
    assert "html[data-t] .plaat" in css and ".pea-rahu" in css
    assert "setAttribute('data-t','1')" in kest.TEEMA_JS  # artefaktis kirjutatakse <html> üle
    # 26.11.2026 V9 hele teema; 2.12.2026 (ring 11) „Seire labor“: kõik värvid ja vahed on failis tokenid.css (test_tokenid_uhes_failis)
    assert "--page:" not in css and "--signal:" not in css
    h1 = re.sub(r'</?span[^>]*>', "", re.search(r"<h1>(.*?)</h1>", sait["index.html"], re.S).group(1))  # span.nw: rida ei murdu „IT-“ järel
    # 28.11.2026 (Kadri: avalehe ja Töö pealkiri räägivad vastu): sama väide mis Töö lehel, fookus on number
    # 28.11.2026 (läbivaatus O1): avaleht ütleb laiema numbri (kõik inimesed), Töö leht tööalase; mõlemad ütlevad sama suuna
    # 29.11.2026 (Kadri valis „IT-lugejad ja värbajad“): avaleht ütleb agentide kohta; Töö leht ei räägi sellele vastu
    # 30.11.2026 (uus ülesehitus, O9): avaleht ütleb jälle tänase seisu kõigi kohta; agentide pealkiri on lehel „Arendajad ja IT“
    # 1.12.2026 (otsus O1): lugeja otsus on „mis oskust arendada“, seega algab avaleht oskustest; kasutuse number on lead-is.
    # Kui koguja oskusi ei loe, jääb varasem pealkiri.
    lead = tekst(re.search(r'<p class="tutvus">(.*?)</p>', sait["index.html"], re.S).group(1))
    # 2.12.2026 (ring 9, Kadri „A: harjumused ees“): avaleht algab sellest, kui paljud kasutavad ja kus harjumus muutus
    # ring 10 (Kadri 2.12.2026, „A: töö tehnika ette“): pealkiri on Eesti IT-kuulutustest; jagaja on loetava tekstiga kuulutuste tööandjad
    import avaleht_tehniline as atn
    n, N, _ = atn.kuulutused(A)["osa"]
    assert re.fullmatch(rf"<b>{n} Eesti IT-tööandjat {N}\u2011st</b> mainib kuulutustes tehisaru vahendeid, ka agente", h1), h1
    # ring 11: allikarida on pealkirja all (.hero-a), lead on saidi tutvustus
    allikas = tekst(re.search(r'<p class="hero-a">(.*?)</p>', sait["index.html"], re.S).group(1))
    assert "CV.ee Infotehnoloogia kuulutused" in allikas and "LinkedIn ei ole sees" in allikas, allikas
    assert "koondamise põhjusena" not in lead and "juhilu" not in lead
    h1_too = re.search(r"<h1>(.*?)</h1>", sait["too.html"], re.S).group(1)
    assert h1 != h1_too and "muudab juba tööd" in h1_too
    assert "pole mõju" not in tekst(sait["index.html"]).split("Mis muutus")[0]


def test_liikumine_l2_aeglane_ja_vahendatud_liikumise_austus():
    """Kadri 9.11.2026 „use L2 + aeglane“: ainult lehe üleminek ja ribade kasv, kõik reduced-motion kaitse all."""
    css = (ehita.SIIN / "stiil.css").read_text(encoding="utf-8")
    osa = css.split("Liikumine L2")[1]
    plokk = osa.split("@media (prefers-reduced-motion: no-preference) {", 1)[1]
    assert "@view-transition { navigation: auto; }" in plokk and "l-riba 1050ms" in plokk
    assert "@view-transition" not in css.split("Liikumine L2")[0]  # liikumist pole mujal kaitseta


def test_paise_pilt_teema_jargi():
    # Kadri 9.11.2026 07:18: „tumedas A ja heledas B“ – tumedal teemal oma pilt, ka telefonis
    css = (Path(__file__).resolve().parent.parent / "sait" / "stiil.css").read_text(encoding="utf-8")
    tume = [r for r in css.split("}") if 'data-seire-teema="dark"] .pea-rahu.pilt::before' in r]
    assert len(tume) == 2 and all("pilt/avaleht-tume.jpg" in r for r in tume)
    # avalehe päis: hele pilt kahes reeglis (arvuti, telefon); alamlehtede päis (27.11.2026) kasutab sama pilti eraldi
    avaleht = [r for r in css.split("}") if ".pea-rahu.pilt::before" in r]
    assert sum(r.count('url("pilt/avaleht.jpg")') for r in avaleht) == 2


def test_paise_pilt_ei_tee_saiti_laiemaks():
    # Kadri 9.11.2026 07:30: „ära tee saiti piltide pärast laiemaks“ – 100vw pilt ei tohi tekitada rõhtsat kerimisriba
    css = (Path(__file__).resolve().parent.parent / "sait" / "stiil.css").read_text(encoding="utf-8")
    assert "html[data-t] body { overflow-x: clip; }" in css


def test_kasutusloogika_klaviatuur_puude_jagatud_link(sait):
    """Kasutusloogika 11.11.2026, uus nurk (klaviatuur, puude, jagatud link, tühi olek)."""
    # 1. Järjestusgraafikus on üks Tab-peatus SVG kohta, mitte iga joon (enne 76 avalehel, 148 Töö lehel).
    for leht in ("index.html", "too.html", "ettevotted.html"):
        for svg in re.findall(r'<svg class="bump.*?</svg>', sait[leht], re.S):
            assert svg.count('class="bs') > 1
            assert svg.count('tabindex="0"') == 1, leht
    js = (Path(__file__).resolve().parents[1] / "sait" / "sait.js").read_text(encoding="utf-8")
    assert "ArrowDown" in js and "koik[j].focus()" in js  # nooled liiguvad joonte vahel
    # 2. Kaart reageerib ka koputusele, mitte ainult hiirele.
    kaart = js[js.index("document.querySelectorAll('.kaart')"):js.index("// Kaart ja kõrvaltabel")]
    assert "addEventListener('click'" in kaart
    # 3. Filtri link saab jaotise ankru, et saadetud link avaneks filtri juures.
    assert "function jaotis(el)" in js and "sea(k, v, el)" in js.replace("function sea(k, v, el)", "sea(k, v, el)")
    # 4. Tühi otsing ütleb, mida teha.
    assert "Ei leitud ühtegi" in js


def test_ulesehituse_kontroll_a_b_c_e(sait):
    """Kadri 11.11.2026 „kõigile jah“ (ülesehituse kontroll): vähem nupuridu ja selgem roll igal real."""
    import kest
    # A: „Sellel lehel“ rida ainult siis, kui linke on vähemalt neli
    for f, h in sait.items():
        m = re.search(r'aria-label="Sellel lehel">(.*?)</nav>', h, re.S)
        if m:
            assert m.group(1).count("<li>") >= kest.LEHEL_MIN, f
    assert 'aria-label="Sellel lehel"' not in sait[KV] and 'aria-label="Valdkonnad"' in sait[KV]
    # B: avalehe kiibid ei kanna teemalehtede nimesid
    m = re.search(r'aria-label="Sellel lehel">(.*?)</nav>', sait["index.html"], re.S)  # 14.11.2026: avalehel kaks plokki, rida puudub
    if m:
        kiibid = re.findall(r">([^<>]+)</a>", m.group(1))
        menuu = re.findall(r">([^<>]+)</a>", re.search(r'<ul class="menu">(.*?)</ul>', sait["index.html"], re.S).group(1))
        assert not set(kiibid) & set(menuu), set(kiibid) & set(menuu)
    # C: alamlehtede rida on menüürida teema nimega, mitte sakk
    assert '<span class="alam-silt">Kes mida teeb?</span>' in sait["too-minu-amet.html"]  # 30.11.2026: küsimuse järel koolonit ei ole
    css = (ehita.SIIN / "stiil.css").read_text(encoding="utf-8").split("Alamlehtede rida on menüü, mitte sakk")[1]
    assert "border-bottom: 0" in css and "overflow-x: auto" in css
    # E: väidete leht ütleb, mida see näitab ja kust leiab lahknevused (30.11.2026: „Usaldus“ ei ole enam menüüpunkt)
    # 2.12.2026: väidete leht on ära; vana aadress viib uudistele ja lahknevused on jaluse lehel
    assert "Leht on kolinud" in sait.get("kas-see-on-tosi.html", "Leht on kolinud") and 'id="lahknevused"' in sait["lahknevused.html"]
    # F: vanad lingid hangete loendile viivad uuele lehele
    assert not any('href="hanked.html#loend"' in h for h in sait.values())


def test_uudiste_allika_logo(A, tmp_path, monkeypatch):
    """Kadri 11.11.2026: allikad logodena uudise kõrval, nimi hõljudes; logota allikas jääb tekstiks."""
    import json
    import lae_logod
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 200
    laetud = set()

    def laadija(url):  # aadress on kas https://<domeen>/favicon.ico või ikooniteenuse …/ip3/<domeen>.ico
        osad = urlparse(url)
        d = Path(osad.path).stem if osad.path.startswith("/ip3/") else osad.hostname
        laetud.add(d)
        if d in ("news.err.ee", "doi.org"):
            raise OSError("pole")
        if d in ("err.ee", "theguardian.com"):
            return png
        return b"<html>404</html>"
    (tmp_path / "u.jsonl").write_text("\n".join(json.dumps({"url": u}) for u in (
        "https://news.err.ee/1", "https://www.err.ee/2", "https://www.theguardian.com/x", "https://doi.org/10.1/x",
        "https://tundmatu.example/y")), encoding="utf-8")
    assert lae_logod.main(laadija, tmp_path / "logod", tmp_path / "u.jsonl") == 2
    logod = json.loads((tmp_path / "logod" / "logod.json").read_text(encoding="utf-8"))
    assert logod == {"err.ee": "err.ee.png", "theguardian.com": "theguardian.com.png"}  # news.err.ee → err.ee
    # doi.org-i ei küsita ja news.err.ee saab logo põhidomeenilt
    assert laetud == {"err.ee", "theguardian.com", "tundmatu.example"}
    assert lae_logod.main(laadija, tmp_path / "logod", tmp_path / "u.jsonl") == 0  # olemasolevat uuesti ei laeta
    assert lae_logod.logo_fail(logod, "https://news.err.ee/a") == "err.ee.png"
    assert lae_logod.logo_fail(logod, "https://tundmatu.example/y") is None
    monkeypatch.setattr(lehed_uudised, "LOGOD", logod)
    r = dict(A["uudised"][0], url="https://news.err.ee/1", allikas="ERR News")
    h = lehed_uudised._uudis(r)
    assert '<span class="u-a u-logo" title="ERR News"><img src="pilt/logod/err.ee.png" alt="ERR News"' in h
    h = lehed_uudised._uudis(dict(r, url="https://tundmatu.example/y", allikas="Tundmatu"))
    assert '<span class="u-a">Tundmatu</span>' in h
    tk = (ehita.SIIN.parents[1] / "turvakontroll" / "kontrolli.py").read_text(encoding="utf-8")
    assert '"tehisaru-seire/sait/pilt/logod/*"' in tk


def test_valislingid_avanevad_uues_vahelehes(sait):
    """Kadri 11.11.2026: uudis (ja iga välislink) avaneb uues vahelehes, et sait jääks lahti. Saidi enda lingid mitte."""
    valis = sise = 0
    for f, h in sait.items():
        for a in re.findall(r"<a [^>]*>", h):
            href = re.search(r'href="([^"]*)"', a)
            if not href:
                continue
            if re.match(r"https?://", href.group(1)):
                valis += 1
                assert 'target="_blank"' in a and 'rel="noopener"' in a, (f, a)
            else:
                sise += 1
                assert 'target="_blank"' not in a, (f, a)
    assert valis > 100 and sise > 100
    u = sait["uudised.html"]
    assert re.search(r'<a [^>]*href="https?://[^"]*"[^>]*target="_blank"', u.split('id="eesti-uudised"')[1])


def test_autor_on_igal_lehel(sait):
    """Kadri 11.11.2026: autoriinfo saidile. Kadri 27.11.2026: „palun võta lehelt viide minu nimele ka ära“:
    © märge ja „Autor“ lõik jäävad, aga nime asemel on saidi nimi ja meta author on ära."""
    import kest
    assert kest.AUTOR == "Tehisaru seire" and kest.autori_aastad(2026) == "2026" and kest.autori_aastad(2028) == "2026–2028"
    for f, h in sait.items():
        if 'http-equiv="refresh"' in h:
            continue  # kolinud lehe suunamine
        assert '<meta name="author"' not in h, f
        assert re.search(r'<p class="autor">© 20\d\d(–20\d\d)? <a href="saidist.html#autor">Tehisaru seire</a></p>', h), f
    s = sait["saidist.html"]
    assert 'id="autor"' in s and "kuuluvad oma allikatele" in s
    assert "tehisaru (Claude) abiga" in s and "on autori otsused" in s  # Kadri 12.11.2026: ava, mida tegi tehisaru
    # Kadri 12.11.2026: märge lühike nagu teistel saitidel, ilma „küsi luba“ ja kordamiseta
    assert "luba" not in s.split('id="autor"')[1].split("</section>")[0]


def test_saidil_pole_kadri_nime(A, tmp_path):
    """Kadri 27.11.2026: nime ei ole ühelgi avaldataval lehel ega failis; CSS ja JS lähevad välja ilma märkmeteta,
    sest märkmetes on „Kadri 8.11.2026 …“. Kadrioru on kohanimi ja on lubatud."""
    ehita.ehita(tmp_path, A)  # ehitus ise kukub nime korral (nime_kontroll); siin kontrollitakse veel kord
    for f in sorted(tmp_path.rglob("*")):
        if f.suffix in (".html", ".css", ".js", ".txt", ".xml", ".json", ".csv"):
            t = f.read_text(encoding="utf-8")
            assert not ehita.NIME_KONTROLL.search(t), f
    css = (tmp_path / "stiil.css").read_text(encoding="utf-8")
    js = (tmp_path / "sait.js").read_text(encoding="utf-8")
    assert "/*" not in css and "/*" not in js and not re.search(r"(?m)^\s*//", js)
    assert ehita.ilma_markmeteta("a.js", "var u = 'https://x.ee/a'; // märge\n  // rida\nf();") == "var u = 'https://x.ee/a';\nf();"
    assert ehita.NIME_KONTROLL.search("Kadrioru park") is None and ehita.NIME_KONTROLL.search("Kadri K")


def test_jarjestuse_joon_on_lihtne_tabada_ja_kaardi_vihje_luhike(sait):
    """Kadri 12.11.2026: järjestusgraafiku joont oli raske hõljudes tabada; kaardi vihje lõpus olev allikas kordus igal riigil."""
    h = sait["ettevotted.html"]
    assert h.count('<path class="bh"') == h.count('<path class="bj')
    css = (ehita.SIIN / "stiil.css").read_text(encoding="utf-8")
    m = re.search(r"\.bs \.bh \{[^}]*stroke-width: (\d+)px; pointer-events: stroke; \}", css)
    assert m and 12 <= int(m.group(1)) < 28  # laiem kui joon, kitsam kui ridade vahe
    vihjed = re.findall(r' data-a="([^"]*)"', h)
    assert vihjed and all(re.fullmatch(r"(20\d\d)?", v) for v in vihjed), set(vihjed)


def test_podcastide_kaaned_ja_ettekannete_logod(tmp_path):
    """Kadri 12.11.2026: „lisa podcastidele ka logod, otsi veebist“. Kaas tuleb saate RSS-voost, vähendatakse 64 px PNG-ks;
    ettekannete sarjade domeenid saavad logo samamoodi nagu uudiste allikad."""
    import io
    import lae_logod
    from PIL import Image
    v = io.BytesIO()
    Image.new("RGB", (300, 300), (20, 20, 20)).save(v, "JPEG")
    (tmp_path / "u.jsonl").write_text("", encoding="utf-8")
    (tmp_path / "e.json").write_text(json.dumps({"allikad": [{"id": "s", "url": "https://cs.ut.ee/x"}]}), encoding="utf-8")
    ico = b"\x00\x00\x01\x00" + b"0" * 200
    n = lae_logod.main(lambda u: ico, tmp_path / "logod", tmp_path / "u.jsonl", tmp_path / "e.json",
                       {"lexfridman.com": "https://x/kaas.jpg"}, lambda u: v.getvalue())
    logod = json.loads((tmp_path / "logod" / "logod.json").read_text(encoding="utf-8"))
    assert n == 2 and logod["lexfridman.com"] == "lexfridman.com.png" and "cs.ut.ee" in logod
    assert Image.open(tmp_path / "logod" / "lexfridman.com.png").size == (64, 64)
    assert set(lae_logod.KAANED) == {"lexfridman.com", "preposterousuniverse.com"}
    # Ettekande rida näitab sarja logo, kui see on olemas
    from sait import lehed_uudised
    rida = lehed_uudised._ek_allikas({"nimi": "Lex Fridman Podcast", "url": "https://lexfridman.com/podcast/"}, "")
    assert ('u-logo' in rida) == bool(lae_logod.logo_fail(lehed_uudised.LOGOD, "https://lexfridman.com/podcast/"))
    assert "Lex Fridman Podcast" in rida


def test_aripaeva_logo_on_kadri_antud():
    """Kadri 12.11.2026: Äripäeva uudistel on tema antud logo (punane Ä), mitte automaatselt laetud ikoon."""
    import lae_logod
    logod = json.loads((JUUR / "sait" / "pilt" / "logod" / "logod.json").read_text(encoding="utf-8"))
    assert lae_logod.logo_fail(logod, "https://www.aripaev.ee/uudised/2026/11/06/x") == "aripaev.ee.png"
    # Kadri 12.11.2026: Äritehnoloogia on Äripäeva väljaanne, sama logo
    assert lae_logod.logo_fail(logod, "https://www.aritehnoloogia.ee/uudised/2026/11/10/x") == "aripaev.ee.png"
    assert (JUUR / "sait" / "pilt" / "logod" / "aripaev.ee.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_postimehe_logo_on_kadri_antud():
    """Kadri 12.11.2026: Postimehe uudistel (ka majandus.postimees.ee) on tema antud logo (sinine Pm)."""
    import lae_logod
    logod = json.loads((JUUR / "sait" / "pilt" / "logod" / "logod.json").read_text(encoding="utf-8"))
    assert lae_logod.logo_fail(logod, "https://majandus.postimees.ee/8412345/x") == "postimees.ee.png"
    assert lae_logod.logo_fail(logod, "https://www.postimees.ee/8412345/x") == "postimees.ee.png"
    assert (JUUR / "sait" / "pilt" / "logod" / "postimees.ee.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_statistikaameti_logo_on_kadri_antud():
    """Kadri 12.11.2026: Statistikaameti uudistel on Eesti Statistika logo märk (9 punkti), mitte tekstina allikas."""
    import lae_logod
    logod = json.loads((JUUR / "sait" / "pilt" / "logod" / "logod.json").read_text(encoding="utf-8"))
    assert lae_logod.logo_fail(logod, "https://stat.ee/et/uudised/x") == "stat.ee.png"
    assert (JUUR / "sait" / "pilt" / "logod" / "stat.ee.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_telefonis_alamlehed_murduvad_ja_nupud_44px():
    """Kadri 14.11.2026 „muuda“: alamlehtede rida murdub telefonis ja nupud on puudutuseks vähemalt 44 px."""
    css = (JUUR / "sait" / "stiil.css").read_text(encoding="utf-8")
    osa = css[css.index("Kadri 14.11.2026 „muuda“"):]
    assert "html[data-t] .alamlehed { flex-wrap: wrap; overflow-x: visible;" in osa
    assert "html[data-t] .u-f button" in osa and "min-height: 44px" in osa


def test_ligipaasetavus_abitekst_graafik_ja_klopsualad(sait):
    """Ligipääsetavuse ülevaatus 14.11.2026 (Kadri „Jah, kõik viis“): WCAG 2.1 AA 1.4.3, 4.1.2 ja 2.5.8."""
    css = (JUUR / "sait" / "stiil.css").read_text(encoding="utf-8")
    # 1. Abitekst (--ink-3) on igas teemas igal taustal vähemalt 4,5:1. Ring 11: tokenid on failis tokenid.css
    # (hele, süsteemi tume ja teemalüliti tume)
    plokid = re.findall(r"\{([^{}]*--ink-3:[^{}]*)\}", (JUUR / "sait" / "tokenid.css").read_text(encoding="utf-8"))
    assert len(plokid) == 3
    for plokk in plokid:
        t = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", plokk))
        for taust in ("surface", "surface-2", "brand-soft", "panel", "page"):
            if taust in t:
                assert _kontrast(t["ink-3"], t[taust]) >= 4.5, (t["ink-3"], taust, t[taust])
    # 2. Järjestusgraafiku SVG sees on fookustatav joon, seega on SVG rühm, mitte pilt (pilt ei tohi sisaldada nuppe).
    for leht in ("index.html", "too.html"):
        for svg in re.findall(r'<svg class="bump[^>]*>', sait[leht]):
            assert 'role="group"' in svg and 'role="img"' not in svg
    # 3. Puuteala vähemalt 24 px: graafiku joone nähtamatu ala ja uudise kokkuvõte.
    assert int(re.search(r"\.bs \.bh \{[^}]*stroke-width: (\d+)px", css).group(1)) >= 24
    assert re.search(r"\.u-k\.voib \{[^}]*line-height: max\(1.5em, 24px\)", css)


def test_disainikriitika_fookus_skaala_ja_lehel_rida(sait):
    """Disainikriitika 14.11.2026 (Kadri: „tee soovituste põhjal before and after vaade“)."""
    css = (JUUR / "sait" / "stiil.css").read_text(encoding="utf-8")
    # 1. Sinine kaardinumber on ainult pealkirja fookus: avalehel ettevõtted, Töö lehel mitte ükski.
    assert '<span class="big s"' not in sait["index.html"]  # 14.11.2026: avalehel plaate pole, tahvli numbrid on tumedad
    assert 'class="vastus kpi-pais"' not in sait["too.html"]  # 17.11.2026: Töö lehel plaate pole, numbrid on tahvli ridadel
    assert ".vastus.kpi-pais > .plaat:first-child .big:not(.s) { color: var(--ink); }" in css
    # 2. Töötuse kuugraafikul on abijooned koos väärtustega (y-skaala).
    osa = sait["too.html"][sait["too.html"].index('id="tootus-kuud"'):]
    svg = osa[:osa.index("</svg>")]
    assert svg.count('<line class="v"') >= 3
    # 3. „Sellel lehel“ on tekstilingid sildiga, mitte kiibid.
    assert 'content: "Sellel lehel:" / ""' in css
    assert re.search(r"max-width: 680px\) \{[^}]*\n  nav\[aria-label=\"Sellel lehel\"\] \.sellel a \{ min-height: 44px", css)


def test_vaikesed_alamlehed_on_teemalehe_plokid_ja_vanad_aadressid_suunavad(sait, tmp_path):
    """Kadri 14.11.2026 („Jah, kõigil teemadel“): väike alamleht on teemalehe plokk; vana aadress viib ploki ankrule."""
    for f, ankrud in [(INIM, ("digi", "ei-oska")), ("ettevotted.html", ("kasu", "tootlikkus", "voimekus", "digi", "ta", "pohjamaad", "arenguseire")),
                      ("too.html", ("maailm", "eesti", "kokkupuude", "hoive")), (SAMAS, ("ulesanded",)),
                      ("tehisaru-maarus.html", ("tahtajad", "eesti-otsused", "strateegiad")), ("lahknevused.html", ("lahknevused", "varskus", "muutused"))]:
        for a in ankrud:
            assert f'id="{a}"' in sait[f], (f, a)
    # 30.11.2026: teine rida on nüüd küsimuse „Kes mida teeb?“ rühmad; vanu väikseid alamlehti seal ei ole
    assert "inimesed-oskused.html" not in sait[INIM] and "ettevotted-voimekus.html" not in sait["ettevotted.html"]
    ehita.ehita(tmp_path)
    for vana in ("inimesed-oskused.html", "ettevotted-voimekus.html", "too-uuringud.html", "too-ametid.html",
                 "eesti-otsused.html", "riikide-strateegiad.html", "varskus.html"):
        uus = ehita.VANAD_AADRESSID[vana]
        assert f'url={uus}"' in (tmp_path / vana).read_text(encoding="utf-8"), vana


def test_struktuur_ei_loe_telefonikoopiat_ega_kokkupandud_ploki_sisu():
    import struktuur
    s = ('<div class="tv-tel"><p>koopia koopia</p></div><details class="tt-pl" id="d-x"><summary><b>Plokk</b></summary>'
         '<section><h2>Sees</h2><p>peidus sõnad</p></section></details><details class="tt-pl" open><summary>Lahti</summary><h2>Näha</h2></details><p>pärast</p>')
    n = struktuur.nahtav(s)
    assert "koopia" not in n and "peidus" not in n and "Sees" not in n
    assert "Plokk" in n and "Näha" in n and "pärast" in n


def test_tbl_div_kirjutab_telefonireeglid_klassideks():
    assert komponendid.tbl_div() == '<div class="tbl">'
    assert komponendid.tbl_div("-3 -5 1:6em") == '<div class="tbl tf tp-3 tp-5" style="--t1:6em">'
    assert komponendid.tbl_div("v3 1:30%", "kaart") == '<div class="tbl tf kaart tv3" style="--t1:30%">'
    assert 'class="tbl tf tp-2"' in komponendid.tabel(["A", "B"], [["1", "2"]], tel="-2")


def test_lai_tabel_ei_jaa_telefonis_margita(sait):
    """Nelja ja enama veeruga tabel peab ütlema, kuidas ta telefonis ära mahub; muidu hakkab leht jälle külgsuunas kerima."""
    margita = sorted({(f, veerge) for f, kl, _, tabel, veerge in _tabelid(sait)
                      if veerge >= 4 and "tf" not in kl and not set(kl) & set(_TELEFONIS_OMA_KUJU)
                      and "Riikide tehisarustrateegiad" not in tabel})  # #strateegiad laotakse telefonis kaartideks
    assert not margita, margita


def test_telefonis_on_tabelis_kuni_viis_veergu_ja_reeglid_viitavad_olemasolevale_veerule(sait):
    naha = 0
    for f, kl, stiil, tabel, veerge in _tabelid(sait):
        if "tf" not in kl:
            continue
        naha += 1
        peidus = [int(k[3:]) for k in kl if k.startswith("tp-")]
        laiused = [int(n) for n in re.findall(r"--t(\d+):", stiil)]
        assert all(1 <= n <= veerge for n in peidus + laiused), (f, kl, stiil, veerge)
        assert not set(peidus) & set(laiused), (f, kl, stiil)  # peidetud veerule laiust ei anta
        jaab = 4 if "tv3" in kl else veerge - len(peidus)
        assert jaab <= 5 or 'class="lits-m"' in tabel, (f, kl, veerge)  # viis mahub ainult arvudega; litsentside maatriksis on telefonis ainult arvud
        assert 1 not in peidus or veerge - len(peidus) >= 2, (f, kl)
    assert naha >= 20


def test_telefoni_stiil_ei_keri_kylgsuunas_ja_nupp_toob_koik_veerud():
    css = (JUUR / "sait" / "stiil.css").read_text(encoding="utf-8")
    osa = css[css.index("Telefon: miski ei keri külgsuunas"):]
    assert "html[data-t] .lehel-rida .sellel, html[data-t] .top .sellel { flex-wrap: wrap; overflow-x: visible; }" in osa
    assert "html[data-t] .lehel-rida { position: static; }" in osa
    kitsas = osa[osa.index("@media (max-width: 560px)"):]
    assert "html[data-t] .tbl.tf:not(.koik) table { table-layout: fixed; width: 100%; min-width: 0; }" in kitsas
    for n in range(1, 7):  # iga veerunumber, mida tbl_div võib kirjutada, on stiilis olemas
        assert f"tr > :nth-child({n}) {{ width: var(--t{n}, auto); }}" in kitsas
        assert f"html[data-t] .tbl.tp-{n}:not(.koik) tr > :nth-child({n})" in kitsas
    assert "html[data-t] .tbl.tv3:not(.koik) tr > :not(:first-child):not(:nth-last-child(-n+3)) { display: none; }" in kitsas
    assert ".kogus.veerud { display: none; }" in osa  # arvutis nuppu ei ole
    js = (JUUR / "sait" / "sait.js").read_text(encoding="utf-8")
    assert "'.tbl.tf[class*=\" tp-\"], .tbl.tf.tv3, .tbl.tf.tl'" in js
    assert "Näita kõiki veerge" in js and "Näita ainult põhiveerge" in js and "classList.toggle('koik')" in js
    assert "getComputedStyle(r).position === 'sticky'" in js  # ankur ei arvesta rida, mis telefonis ei kleepu


def test_tagasi_nupp_viib_ankrult_tagasi():
    """Viga leitud 25.11.2026: tahvli realt plokki hüpates ei viinud tagasi-nupp tahvli juurde (kerimise taastamine on käsitsi
    ja saki avamine kirjutas lahkumise koha aadressi üle). Skript jätab koha meelde ja ankur ei kirjuta ?sakk=… aadressi."""
    js = (JUUR / "sait" / "sait.js").read_text(encoding="utf-8")
    assert "olek.keri = Math.round(window.scrollY)" in js and "window.addEventListener('popstate'" in js
    assert "if (!window.seireAnkurAvab) sea(" in js and "window.seireAnkurAvab = true" in js


def test_hele_teema_v9(sait):
    """Kadri 26.11.2026: laborist valis ta V9 sinise (#0f39c2). 2.12.2026 (ring 11, „Seire labor“): leht on valge ja
    analüüsilaua taust helehall. 2.12.2026 10:31–10:34 (ring 12, Kadri laborivalik „sama seire labori stiil ka ja see
    valitud värv“): kiri Hanken Grotesk. 5.12.2026 (Kadri: „muuda praegune fookusvärv sinise fookuse disainisüsteemile
    omase domineeriva sinisega“): fookus on disainisüsteemi „Sinine Fookus“ signal #0030de, tumedas teemas #8fa2ff."""
    t, tume = _tokenid(), _tokenid(':root[data-seire-teema="dark"] {')
    assert t["signal"] == "#0030de" and t["signal-soft"] == "#e6eafc" and t["bg"] == "#ffffff" and t["page"] == "#f5f6f8" and t["panel"] == "#ffffff"
    assert tume["signal"] == "#8fa2ff"
    assert _tokenid(":root:not([data-seire-teema]) {")["signal"] == tume["signal"]  # süsteemi teema ja lüliti samad
    assert t["k4"] == t["signal"]  # kaardi skaala lõpeb sama fookusvärviga
    tok = (JUUR / "sait" / "tokenid.css").read_text(encoding="utf-8")
    assert '--font-display: "Hanken Grotesk"' in tok and '--font-sans: "Hanken Grotesk"' in tok
    assert "family=Hanken+Grotesk:wght@400;500;600;700" in sait["index.html"] and "Inter+Tight" not in sait["index.html"]


def test_tokenid_uhes_failis(sait):
    """Kadri 2.12.2026 09:39: „jätame hetkel selle mis valikus on, hiljem võiks saada vajadusel muuta“. Kõik kujunduse
    valikud on failis tokenid.css, mis laaditakse enne stiil.css-i. Mõlemas teemas on tekst 4,5:1 ja graafikute hall 3:1."""
    css = (JUUR / "sait" / "tokenid.css").read_text(encoding="utf-8")
    stiil = (JUUR / "sait" / "stiil.css").read_text(encoding="utf-8")
    for nimi in ("--radius:", "--wrap:", "--font-display:", "--fs-hero:", "--gap-section:", "--ink-3:"):
        assert nimi in css and nimi not in stiil, nimi
    h = sait["index.html"]
    assert h.index('href="tokenid.css?v=') < h.index('href="stiil.css?v=')
    hele, tume = _tokenid(), _tokenid(':root[data-seire-teema="dark"] {')
    meedia = _tokenid(":root:not([data-seire-teema]) {")
    assert tume == meedia  # süsteemi teema ja teemalüliti annavad sama tumeda
    for t in (hele, tume):
        for taust in ("bg", "page", "panel", "signal-soft"):
            assert _kontrast(t["ink-3"], t[taust]) >= 4.5 and _kontrast(t["ink-2"], t[taust]) >= 4.5, taust
            assert _kontrast(t["signal"], t[taust]) >= 4.5, taust
        assert _kontrast(t["mark-strong"], t["page"]) >= 3 and _kontrast(t["on-btn"], t["btn"]) >= 4.5
        assert _kontrast(t["nav-ink"] if "nav-ink" in t else hele["ink"], t.get("nav-bg", hele["signal-soft"])) >= 4.5


def test_andmestiku_margendid(sait, A):
    """Kadri 27.11.2026 (nähtavus otsingus, punkt 2): teemalehtedel schema.org Dataset, avalehel DataCatalog.
    Iga kataloogi näitaja on mõnel lehel, märgend viitab olemasolevale ankrule ja kirjeldus vastab Google'i nõudele."""
    import margendid
    D = margendid.andmestikud(A)
    assert set(A["naitajad"]) <= set(margendid.KOHAD)
    assert len(D) >= len(A["naitajad"]) + 1  # + töötus (+ hanked, kui andmed on)
    for d in D:
        assert margendid.kirjeldus_on_piisav(d), d["name"]
        assert d["url"].startswith("https://www.tehisaruseire.ee/") and ".html" not in d["url"]
        assert re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?/\d{4}(-\d{2}(-\d{2})?)?", d["temporalCoverage"]), d["temporalCoverage"]
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", d["dateModified"]) and d["isBasedOn"] and d["creator"]
        assert f'id="{d["_ankur"]}"' in sait[d["_fail"]]
    for f, h in sait.items():
        for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
            o = json.loads(m)
            assert o["@context"] == "https://schema.org" and "_fail" not in m, f
    k = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', sait["index.html"], re.S).group(1))
    kat = next(x for x in k["@graph"] if x["@type"] == "DataCatalog")
    assert len(kat["dataset"]) == len(D)
    assert "Kadri" not in json.dumps(k, ensure_ascii=False)


def test_alamlehe_pais_pildiga(sait):
    """Kadri 27.11.2026: alamlehtedel sama pilt nagu avalehel, aga väiksemalt; „uudistele D, aga muudele A“.
    2.12.2026 (ring 11, „Seire labor“) oli päis pildita; Kadri 2.12.2026 12:15 „Taustaks peaks olema rannapilt“: pilt on tagasi,
    ka analüüsilaua päises."""
    css = (ehita.SIIN / "stiil.css").read_text(encoding="utf-8")
    assert "main > .pea::before, html[data-t] .pea-rahu.pilt::before { content: none;" not in css
    laud = re.search(r"\.laud-p::before \{([^}]*)\}", css).group(1)
    assert 'url("pilt/avaleht.jpg")' in laud and "filter: var(--foto-filter)" in laud
    a = re.search(r"html\[data-t\] main > \.pea::before \{([^}]*)\}", css).group(1)
    assert "height: 250px" in a and 'url("pilt/avaleht.jpg")' in a and "opacity: .3" in a
    assert 'main[data-teema="uudised"] > .pea::before { height: auto; bottom: 0;' in css  # D: täpselt päise ala
    assert 'main[data-teema="uudised"] > .pea::after' in css  # D: peenike joon all
    assert 'html[data-t][data-seire-teema="dark"] main > .pea::before' in css and "avaleht-tume.jpg" in css
    assert 'html[data-t][data-seire-teema="soft"] main > .pea::before { filter: none; background-color: #546ab6;' in css
    for f in (KV, "uudised.html"):
        assert '<main id="sisu" class="wrap" data-teema="uudised">' in sait[f], f
    assert '<main id="sisu" class="wrap" data-teema="too">' in sait["too.html"]
    assert 'class="pea' not in sait["index.html"].replace('class="pea-', "")  # avalehe päis (pea-rahu) ei muutu


def test_paises_on_toos_marge(sait):
    """Kadri 28.11.2026 valis: sait jääb korrastamise ajaks üles, päises on märge „Töös olev versioon“."""
    for f, h in sait.items():
        if f.endswith(".html") and '<header class="top">' in h:
            assert '<span class="toos"' in h.split("</header>")[0], f


def test_too_reeglid_nahtaval_ja_menuus_kordusi_pole(sait):
    """Esmakülastaja teekonnad 28.11.2026 (T4): reeglite rida on Töö tahvli all nähtaval; suures menüüs pole sama
    lehte kaks korda (Töö = Tööturg ja uuringud jne)."""
    h = sait["too.html"]
    tahvel = h[h.index('id="tahvel"'):h.index('id="koondamised"')]
    rida = tahvel.split('class="ps too-reegel"')[1].split("</p>")[0]
    assert "2.12.2027" in rida and 'href="tehisaru-maarus.html#tahtajad"' in rida
    for f, s in sait.items():
        m = re.search(r'<details class="mega">.*?</details>', s, re.S)
        if not m:
            continue
        for blk in re.findall(r'<div class="mega-t">(.*?)</div>', m.group(0), re.S):
            hrefid = re.findall(r'<a href="([^"]+)"', blk)
            assert len(hrefid) == len(set(hrefid)), (f, hrefid)
