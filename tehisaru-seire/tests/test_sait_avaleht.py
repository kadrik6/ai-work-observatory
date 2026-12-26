"""Saidi (sait/) avaleht ja tervet saiti katnud läbivaatuste parandused."""

import re
from pathlib import Path

from sait_abi import INIM, INIM_A, JUUR, OMA, _jaotis, ehita, tekst
import andmekiht
import lehed_ulevaade


def test_avaleht_on_signaalitahvel(A, sait):
    """Kadri 14.11.2026 valis avalehe näidise C: teemade tahvel ja ajajoon; telefonis neli veergu ja avanev rida."""
    h = sait["uudised.html"]
    main = h[h.index("<main"):h.index("</main>")]
    # Kadri 27.11.2026 („Täna“, kaks osa): mis muutus on enne teemade seisu
    assert main.index('id="muutus"') < main.index('id="teemad"')
    # Kadri 27.11.2026 eelvaade: koondamisteated on loendis üks rida, iga firma üks kord, link Töö koondamistele
    loend = _jaotis(sait["uudised.html"], "muutus").split("Kahe kuu kokkuvõte")[1]
    assert loend.count("Koondamine:") == 0 and loend.count("teatas koondamisest") <= 1
    if "teatas koondamisest" in loend:
        rida = tekst(loend.split("teatas koondamisest")[1].split("</li>")[0])
        assert 'href="too.html#koondamised"' in loend and rida.count("Barona Eesti") <= 1
    laud = sait["analuusilaud.html"]
    assert 'class="plaadid' not in laud and 'id="el"' not in laud and 'aria-label="Sellel lehel"' not in laud
    # ring 13 (Kadri 2.12.2026): teemade tabel ja „Mis viimati juhtus“ on uudiste lehel, mitte IT analüüsilaual
    assert 'id="teemad"' not in laud and 'id="muutus"' not in laud
    jao = _jaotis(h, "teemad")
    laud = jao[jao.index('class="tbl tv-laud"'):jao.index('class="tv-tel"')]
    # 27.11.2026: veeru nime all võib olla väike märk (mõõdetud / eesmärk / väide), nimi ise ei muutu
    assert re.findall(r'<th scope="col">([^<]+)(?:<small>[^<]*</small>)?</th>', laud) == ["Teema", "Praegu", "Kulg", "Muutus", "Koht ELis", "Siht ja reeglid", "Värskus"]  # Kadri 2.12.2026: väidete veerg on ära
    read = re.findall(r'<th scope="row"><a href="([^"#]+)', laud)
    # Kadri 27.11.2026: tabel on osa A teemad, Töö esimesena; avalik sektor ja hanked on rida „Riik ja Eesti“ tabeli all
    assert read == ["too.html", INIM, "ettevotted.html"]  # 1.12.2026: Inimeste rida viib lehe „Kes mida teeb?“ plokki
    assert laud.count("<tr>") == 4 and laud.count('class="tv-riba"') == 2  # ELi koht ainult seal, kus on 27 riigi andmed
    tel = jao[jao.index('class="tv-tel"'):jao.index('class="ps tv-riik"')]
    assert tel.count('<details class="tv-r">') == 3 and tel.count("<summary>") == 3
    riik = jao.split('class="ps tv-riik"')[1].split("</p>")[0]
    assert 'href="avalik-sektor.html"' in riik and 'href="hanked.html"' in riik and "Kolm teemat" in jao
    assert all(f'href="{INIM_A if f == INIM else f}">Ava teema' in tel for f in read)
    css = (ehita.SIIN / "stiil.css").read_text(encoding="utf-8")
    assert ".tv-laud { display: none; }" in css and ".tv-tel { display: block; }" in css
    assert "min-height: 56px" in css.split("Avalehe signaalitahvel")[1]


def test_avaleht_viis_vastust(A, sait):
    """Esmakülastaja teekonnad 28.11.2026 (Kadri „Olgu, proovime seda teed, jätka.“, T1–T3): avaleht vastab lugeja
    küsimustele lugeja järjekorras. Täpitelg kadus (T2), sest täpi sisu nägi ainult hiirega."""
    import datetime
    import avaleht_tahvel as at
    import avaleht_vastused as av
    # Ring 10 (Kadri 2.12.2026 01:59 „fookus peab olema ikka tehnilisem“ ja kaart „A: töö tehnika ette“): Eesti kuulutuste
    # tööriistad ja agendid, kuidas tööriistad vahetuvad, mida mudelid suudavad, kes kasutab (üks rida)
    # Ring 11 (Kadri 2.12.2026 09:45 „rakenda nüüd uus kujundus ja ülesehitus“, laborivariant A): avalehel on pealkiri,
    # nupp analüüsilauale, foto, rida „Täna“ (neli numbrit samas järjekorras) ja neli ust. Mis viimati juhtus, ameti otsing,
    # teemade tabel ja ajalugu on analüüsilaua vaates „Eesti“.
    i = sait["index.html"]
    im = i[i.index("<main"):i.index("</main>")]
    kohad = [im.index(x) for x in ('id="kuulutused"', 'href="analuusilaud.html"', 'class="foto"', 'id="tana"', 'id="tooriistad"',
                                   'id="mudelid"', 'id="kasutajad"', 'id="uksed"')]
    assert kohad == sorted(kohad)
    assert all(f'id="{x}"' not in im for x in ("harjumused", "oppimine", "koondajad", "muutus", "teemad", "ajalugu"))
    # kes kasutab: üks number kahe aastaga, allikas Statistikaamet; mudelid: METRi number ja aastate võrdlus
    kas = im.split('id="kasutajad"')[1].split("</div>")[0]
    assert "<figure" not in kas and "Statistikaamet IT71" in kas and "aasta varem" in kas
    assert "METR" in im.split('id="mudelid"')[1].split("</div>")[0]
    # Ring 13 (Kadri 2.12.2026): analüüsilaual on ainult IT; mis viimati juhtus, teemad ja ajalugu on uudiste lehel.
    # 10:47 „võta see osa maha: Mis sind puudutab? Vaata oma ametit“: ameti otsingut pole üheski kohas peale lehe „Minu amet“.
    h = sait["uudised.html"]
    main = h[h.index("<main"):h.index("</main>")]
    kohad = [main.index(x) for x in ('id="uudised-paevad"', 'id="muutus"', 'id="h-uksikasjad"', 'id="teemad"', 'id="ajalugu"')]
    assert kohad == sorted(kohad)
    assert 'id="kuulutused"' in sait["too-toovahendid.html"] and 'id="koondajad"' in sait["too.html"]
    yks = main[main.index('id="h-uksikasjad"'):]
    assert all(f'id="{x}"' in yks for x in ("teemad", "ajalugu"))
    assert "Kuidas neid numbreid lugeda" in main and "valimivea piiri sisse" in main
    # statistika ulatus on koondajate juures (Kadri 29.11.2026: kas koondamised on statistikas sees)
    from too_tahvel import Andmed, statistikast_valjas
    if statistikast_valjas(Andmed(A))["valjas"]:
        assert "pole selles veel sees" in tekst(_jaotis(h, "muutus")) and "pole selles veel sees" in tekst(_jaotis(sait["too.html"], "koondajad"))
    for f, s in sait.items():
        if f != "too-minu-amet.html":
            assert 'id="puudutab"' not in s and 'id="ao-andmed"' not in s and "Mis sind puudutab?" not in s, f
    js = (ehita.SIIN / "sait.js").read_text(encoding="utf-8")
    assert "'too-minu-amet.html#amet-' + x[0]" in js and js.count("function ametiVasted(") == 1
    # mis viimati juhtus: kuni viis, uuem üleval, ükski rühm üle kahe. Vana täpitelg (tv-ks, sisu ainult hiirega) on
    # läinud; selle asemel on ajarajad (Kadri 1.12.2026), kus täpp on link ja sündmused on ka loendis (test_ajarajad.py)
    aeg = _jaotis(h, "muutus")
    assert 'class="tv-ks"' not in aeg and "<h3>Mis viimati juhtus</h3>" in aeg and "<h3>Mis tuleb</h3>" in aeg
    assert aeg.count("<svg") == 2 and aeg.index('class="ar"') < aeg.index("<h3>Mis viimati juhtus</h3>")
    tana = datetime.date.today()
    vj = av.viimati(A, tana)
    assert len(vj) <= av.VIIMATI_N and [r[0] for r in vj] == sorted((r[0] for r in vj), reverse=True)
    assert all(sum(r[1] == g for r in vj) <= av.RUHMA_PIIR for g in av.RUHMAD)
    assert aeg.count("<time") >= len(vj) and 'href="uudised.html">Kõik uudised' in aeg
    # mis tuleb: link reeglitele (T4)
    assert 'href="tehisaru-maarus.html#tahtajad"' in aeg
    # kahe kuu kokkuvõte klõpsu taga, laused nagu enne (otsus O2: seos ei ole põhjus)
    kokku = aeg.split('<details class="tv-kokku">')[1].split("</details>")[0]
    assert re.findall(r'<li class="tv-lause"><b>([^<]+)</b>', kokku) == ["Koondamised", "Numbrid"]  # Kadri 2.12.2026: väidete rida on ära
    assert "Avatud ametid ei tõenda, et tehisaru oli koondamise põhjus" in kokku and "nimetab põhjusena" not in aeg and "Number ei näita, kas muutuse põhjus on tehisaru" in kokku
    _, lause, n, _ = at.koondamiste_rida(A, tana, tana - datetime.timedelta(days=at.AJA_PAEVI))
    pea = tekst(aeg.split('<div class="tv-loendid">')[0])  # h2 ja selle alapealkiri (¦ järel)
    if n:
        assert "Kahe kuuga teatas koondamisest" in pea and lause.split(".")[0] in tekst(aeg)
    # kuidas siia jõudsime: aastad uuemast vanemani, Eurostati ja Statistikaameti ettevõtete numbrid eraldi lausetes
    aj = _jaotis(h, "ajalugu")
    aastad = [int(x) for x in re.findall(r'<b class="aj-a">(\d{4})</b>', aj)]
    assert aastad == sorted(aastad, reverse=True) and aastad[-1] >= av.ALGUS
    assert "Eurostati numbritega seda otse ei võrrelda" in aj and "ELi tehisintellekti määrus jõustus" in aj
    assert "jõustub" not in aj.split('class="aj-l"')[1]  # möödunud tähtaeg on minevikus


def test_ulevaade_ja_avalik_sektor_viitavad_uutele_vaadetele(sait):
    assert 'href="uudised.html"' in sait["index.html"] and 'href="hanked.html"' in sait["index.html"]
    assert 'href="hanked.html"' in sait["avalik-sektor.html"]


def test_avaleht_viib_lahknevusteni_ja_plaadid_on_lingid(sait):
    h = sait["uudised.html"]
    assert 'href="lahknevused.html#lahknevused"' in h
    assert 'href="lahknevused.html#lahknevused"' in sait["ettevotted.html"]
    assert ">Allikas</a>" not in sait["kuidas-lugeda.html"]


def test_avalehe_voos_on_ainult_esimene_lause():
    assert lehed_ulevaade._esimene_lause("Esimene lause on siin. Teine lause.") == "Esimene lause on siin."
    assert lehed_ulevaade._esimene_lause("2026. aastal kasvas 5%.") == "2026. aastal kasvas 5%."


def test_neli_vaiteparandust_8_11(sait):
    """Sisuloogika ülevaatus 8.11.2026: ELi kohtadel aasta, kasvu võrreldavus, Töö h1 USA kohta, hangete üks number."""
    h1 = lambda f: tekst(re.search(r"<h1>(.*?)</h1>", sait[f], re.S).group(1))  # noqa: E731
    # 27.11.2026 („Täna“): avalehe h1 on töö kohta; ELi kohad (koos aastaga) on Inimeste ja Ettevõtete real
    # 29.11.2026: avalehe h1 on agentide kohta; hõivatute number on üldnäitajate real
    # 30.11.2026: hõivatute number on avalehe kolme numbri real (üldnäitajate rida kadus koos arendajate tahvliga)
    # 2.12.2026 (ring 9): kolme numbri rida kadus; hõivatute number on lehel „Kes mida teeb?“
    assert "hõivatutest" in tekst(sait["kes-mida-teeb.html"]) and re.search(r"\d+\. 27st · 20\d\d", tekst(_jaotis(sait["uudised.html"], "teemad")))
    # 28.11.2026: Statistikaamet võrdleb 2025 ja 2026 ise („ühtse metoodika alusel“, IT71), hoiatus „küsimus võib erineda“ kadus
    assert "Statistikaamet võrdleb" in sait[INIM] and "Statistikaamet võrdleb ise" in sait["uudised.html"]
    assert all("küsimus võib erineda" not in sait[f] and "küsimus võis muutuda" not in sait[f] for f in ("index.html", INIM, "too.html"))
    # 8.11 õhtu: h1 algab Eestist (läbivaatus P4). 26.11.2026 Kadri: „ei selgu, kas vähendab“ jättis mulje, et mõju pole;
    # uus h1 ütleb mõõdetud mõju (tööalane kasutus, IT71 hõivatud) ja jätab lahtiseks ainult koondamiste põhjuse.
    # 9.12.2026 (pealkirjade läbivaatus): sama väide, lisaks muutus (aasta varem kolmandik); protsendid on lauses pealkirja all
    assert h1("too.html") == "Tehisaru muudab juba tööd: seda kasutab pool hõivatutest, aasta varem kolmandik"
    hanked = _jaotis(sait["hanked.html"], "tahvel")  # 19.11.2026: hangete arv on tahvli esimesel real
    avaleht = tekst(_jaotis(sait["uudised.html"], "teemad").split('class="ps tv-riik"')[1].split("</p>")[0])
    assert re.search(r"Hanked: (\d+) ", avaleht).group(1) == re.search(r'class="vt-n"[^>]*>umbes (\d+)<', hanked).group(1)
    assert "jaan" not in avaleht


def test_avalehe_tahvel_numbrid_ja_skaalad(A, sait):
    """Kadri 14.11.2026 (näidis C): iga rida on oma skaalal; ettevõtete kulg on Eurostati rida ja öeldakse nii."""
    jao = _jaotis(sait["uudised.html"], "teemad")
    rida = lambda f: jao.split(f'<th scope="row"><a href="{f}')[1].split("</tr>")[0]  # noqa: E731
    assert f'<th scope="row"><a href="{INIM_A}">Inimesed</a>' in jao  # 1.12.2026 (O3)
    assert "Iga rida on oma skaalal" in jao and "ELi keskmine" in jao
    assert "Eurostat" in rida("ettevotted.html") and "aastaga ei võrrelda" in rida("ettevotted.html")
    assert "Statistikaamet võrdleb ise" in rida(INIM) and "ELi siht 80%" in rida(INIM)
    assert "siht 75%" in rida("ettevotted.html") and 'class="tv-siht"' in rida("ettevotted.html")
    assert "kõrgeim töötus" in rida("too.html") and "põhjust kuunumber ei ütle" in rida("too.html")
    # 27.11.2026: avalik sektor ja hanked on tabeli all real „Riik ja Eesti“ (test_avaleht_on_signaalitahvel)
    for f in (INIM, "ettevotted.html", "too.html"):
        assert 'class="v-tapp' in rida(f), f


def test_iga_vaide_on_avalehe_tabelis_teemaga(A):
    for v in A["vaited"]:
        assert lehed_ulevaade.vaite_teema(v) in {"inimesed", "ettevotted", "too", "avalik-sektor", "hanked"}


def test_labivaatus_8_11_parandused(sait):
    """Läbivaatus 8.11.2026 õhtul (doc 8BK9uy4sZcCP8Qvvjm34NW), parandused P1–P8 ja kopeeritav fakt."""
    h1 = lambda f: tekst(re.search(r"<h1>(.*?)</h1>", sait[f], re.S).group(1))  # noqa: E731
    h2 = lambda f, i: tekst(re.search(rf'id="h-{i}">(.*?)</h[23]>', sait[f], re.S).group(1))  # noqa: E731
    # P1: sihte ei järjestata
    assert "kõige kaugemal" not in sait["uudised.html"]
    # P2: iga „viimati“ ütleb, mille kohta see on
    # ring 11: plokk on analüüsilaua paneel (h3)
    assert h2("uudised.html", "muutus").startswith("Mis viimati juhtus ja mis tuleb? ") and "kahe nädalaga" in h2("uudised.html", "muutus")
    assert h2("lahknevused.html", "muutused").startswith("Mis allikates viimati muutus? Viimane logikanne on")
    # P3: alamlehtede h1 on vastus, mitte teema nimi
    for f, nimi in [("too-kirjandus.html", "Mida maailmas ja Eestis tehisarust ja tööst kirjutatakse")]:
        assert h1(f) != nimi and len(h1(f)) > len(nimi) and "<b>" in re.search(r"<h1>(.*?)</h1>", sait[f], re.S).group(1), f
    # P5: saidikaardil pole sisemärkmeid ega olekuveergu
    # Autori nimi on saidil teadlikult (Kadri 11.11.2026); sisemärkmeid („Kadri 8.11 …“) ei tohi olla
    assert "Kadri" not in sait["saidikaart.html"] and "Eelvaate" not in sait["saidikaart.html"]
    assert ">Olek<" not in sait["saidikaart.html"]
    # P6, P7, P8
    assert h2("hanked.html", "tapsus").endswith("masinmärgendite järgi")
    assert "hindamata" not in h2("uudised.html", "teemad")
    assert "kolm puhul" not in sait["lahknevused.html"]
    # Kopeeritav fakt: ainult välise allika lingiga plaatidel, lause sisaldab allika lingi
    for f, h in sait.items():
        for m in re.finditer(r'<div class="plaat kp" data-kpi="([^"]+)">(.*?)</div>', h, re.S):
            nupp = re.search(r'data-fakt="([^"]+)"', m.group(2))
            valine = re.search(r'<span class="src">.*?href="https?://', m.group(2), re.S)
            assert bool(nupp) == bool(valine and not m.group(1).startswith("tk-")), (f, m.group(1))
            if nupp:
                assert "Allikas: " in nupp.group(1) and "https://" in nupp.group(1), (f, m.group(1))
                # Kadri 8.11 20:18: nupp on ikoon, sõna tuleb hõljudes (data-silt), ekraanilugejale aria-label
                b = re.search(r'<button[^>]*class="kopeeri".*?</button>', m.group(2), re.S).group(0)
                assert "<svg" in b and 'data-silt="' in b and 'aria-label="' in b, (f, m.group(1))
                assert re.sub(r"<[^>]+>", "", b).strip() == "", (f, m.group(1))
    # Esmakordne lugeja (kolleeg lingiga): avalehel ütleb üks lause, mis sait see on, ja viitab lugemisjuhendile
    tut = re.search(r'<p class="tutvus">(.*?)</p>', sait["index.html"], re.S)
    assert tut and "allikaga" in tut.group(1)
    # Kadri 8.11.2026: allikad ja lugemisjuhend on ühe lühikese lingi taga, mitte päises paremal
    allikad = re.search(r'<details class="allikad-l"><summary>Kuidas neid numbreid lugeda</summary>(.*?)</details>', sait["uudised.html"], re.S)
    assert allikad and "kuidas-lugeda.html" in allikad.group(1) and "Statistikaamet" in allikad.group(1)
    assert 'class="seis-t"' not in sait["uudised.html"]
    js = (Path(__file__).resolve().parents[1] / "sait" / "sait.js").read_text(encoding="utf-8")
    assert "button.kopeeri" in js and "navigator.clipboard" in js and "execCommand('copy')" in js


def test_tutvustuse_leht_uuele_lugejale(A, sait):
    # Kadri 9.11.2026: leht uuele lugejale, kes tahab aru saada, mis see sait on
    h = sait["saidist.html"]
    for jaotis in ("kellele", "teemad", "sisuliigid", "kuidas-tootab", "mida-ei-ole"):
        assert f'id="{jaotis}"' in h
    # 1.12.2026 (O3): link „Kõik inimesed“ viib lehe „Kes mida teeb?“ plokki
    for f in (INIM_A, "ettevotted.html", "too.html", "hanked.html", "lahknevused.html", "kuidas-lugeda.html#uuendused"):
        assert f'href="{f}"' in h
    assert 'href="saidist.html">Mis see sait on?</a>' in sait["index.html"]  # avalehelt leitav
    assert 'href="saidist.html">Mis see sait on</a>' in sait["ettevotted.html"]  # jaluses igal lehel
    assert "Kadri" not in h  # sisemärkmeid ega nime pole (nimi võeti ära 27.11.2026)


def test_avalehe_pilt_on_lehe_taust(sait):
    """Kadri 25.11.2026: avalehe pilt oli kogu ülaosa nõrk taust. 2.12.2026 (ring 11, laborivariant A, „rakenda nüüd uus
    kujundus ja ülesehitus“): sama pilt on pealkirja all täislaiuses hall riba; tumedas teemas tume pilt. Pilt on kaunistus:
    tühi alt ja aria-hidden. Vana taustapilt avalehel ja alamlehtede päises on välja lülitatud.
    2.12.2026 10:31 (Kadri laborivalik „kasuta täpselt neid seadistusi“): foto „Männid rannal“ on hall kahvatu taust
    pealkirja taga (nähtavus 30%), alt hajub lehe taustaks; sama pilt mõlemas teemas.
    2.12.2026 12:45 (Kadri „Pilt on endiselt teine kui tahtsin“, rannapilt): pilt on laborifoto „Rand“ (Pirita rand ja
    Tallinna siluett), mitte „Männid rannal“."""
    css = (Path(__file__).resolve().parent.parent / "sait" / "stiil.css").read_text(encoding="utf-8")
    tok = (Path(__file__).resolve().parent.parent / "sait" / "tokenid.css").read_text(encoding="utf-8")
    h = sait["index.html"]
    hf = re.search(r'<div class="hf">(.*?)</figure>\s*</div>', h, re.S).group(1)
    assert hf.index('<div class="hero" id="kuulutused">') < hf.index("</h1>") < hf.index('<figure class="foto" aria-hidden="true"><img src="pilt/avaleht.jpg" alt=""')
    assert h.index('class="foto"') < h.index('id="tana"')
    assert "filter: var(--foto-filter)" in css and "--foto-filter: grayscale(1)" in tok and "--foto-op: .3;" in tok
    assert "opacity: var(--foto-op)" in css and "mask-image: linear-gradient(180deg, #000 35%, transparent 100%)" in css
    from PIL import Image
    pilt = Image.open(Path(__file__).resolve().parent.parent / "sait" / "pilt" / "avaleht.jpg")
    assert not pilt.getexif() and pilt.mode == "L"  # isiklik foto: asukoha- ja kaameraandmeid pole, juba hall
    import hashlib
    for nimi in ("avaleht.jpg", "avaleht-tume.jpg"):  # laborifoto „Rand“, 1680 × 700, hall
        b = (Path(__file__).resolve().parent.parent / "sait" / "pilt" / nimi).read_bytes()
        assert hashlib.sha256(b).hexdigest().startswith("c517037251b26c3a"), nimi
    # Kadri 2.12.2026 12:15 „Taustaks peaks olema rannapilt“: alamlehtede päis ja analüüsilaud on jälle pildiga
    assert "html[data-t] main > .pea::before, html[data-t] .pea-rahu.pilt::before { content: none;" not in css
    assert all("pea-rahu pilt" not in sait[f] for f in ("index.html", "too.html"))


def test_norgad_numbrid_26_11(A, sait):
    """Kadri 26.11.2026 („We can't compare it like that“): tahvlite nõrgad numbrid. Jagaja sobib küsimusega, uudistest
    kogutud teateid ei näidata osakaaluna ja Eesti hõive väikest muutust ei tõlgendata suunana."""
    import too_tahvel as tt_
    D = tt_.Andmed(A)
    too = sait["too.html"]
    # 1. Hõive: alla valimivea piiri ei ütle pealkiri suunda (ei „vähenes“ ega „kasvas vähem kui teistes“)
    astmed = tekst(too.split('id="h-astmed">')[1].split("</h2>")[0])
    hoive = tekst(too.split('id="h-hoive">')[1].split("</h2>")[0])
    # 28.11.2026 (O3): pealkiri võrdleb avatud ja teisi ameteid; alla piiri öeldakse mõlemad numbrid ja et vahe on piiri sees
    if abs(D.ee_av - D.ee_mu) < tt_.PIIR_HOIVE_PR:
        assert "vahe jääb valimivea piiri sisse" in astmed and "vähenes Eesti hõive" not in astmed
        juht = tekst(too.split('id="h-hoive">')[1].split("</header>")[0])  # pealkiri ja juhtlause
        assert "vahe jääb valimivea piiri sisse" in juht and "vähem kui teistes" not in hoive
    assert "seire hinnang" in _jaotis(too, "astmed") and "usalduspiire pole kontrollitud" in _jaotis(too, "astmed")
    # 2. Koondamised: tõendikaardil ei ole „N juhtum M-st“
    tk = _jaotis(too, "toendid")
    assert "juhtum" not in tk and "Kas koondamise põhjus on tehisaru?" not in tk  # Kadri 2.12.2026: rida on ära
    # 3. Hõivatute mõõdik on kataloogis oma klassiga ja laadija küsib sama rühma
    m = A["moodikud"][andmekiht.HOIVATUD]
    assert m["vorreldavus"] == "osaliselt" and "SAL_SELF_FAM" in m["filtrid"] and not m["naitaja"]
    lae_p = (JUUR / "kataloog" / "lae.py").read_text(encoding="utf-8")
    assert f'("{andmekiht.HOIVATUD}"' in lae_p and '"Isikute rühm": ["SAL_SELF_FAM"]' in lae_p
    th0, th = andmekiht.tooalane_hoivatutest(A)
    assert th0 and th0["aasta"] == th["aasta"] - 1 and th["vaartus"] > andmekiht.tooalane_kasutus(A)[1]["vaartus"]
    # 4. Avalik sektor: korra rea jagaja on valmislahendusi kasutanud asutused ja aasta on vastuses näha
    import avalik_tahvel
    DA = avalik_tahvel.Andmed(A)
    kord = _jaotis(sait["avalik-sektor.html"], "tahvel").split("Kas asutustel on tehisaru kord?")[1].split("</details>")[0]
    assert f'<span class="vt-n">{DA.k - DA.kr} / {DA.k}</span>' in kord and f'{DA.rk["aasta"]}. aastal' in kord and "võib olla muutunud" in kord
    moju = _jaotis(sait["avalik-sektor.html"], "tahvel").split("Kas uuenduste mõju mõõdetakse?")[1].split("</details>")[0]
    assert "hindamistest" in moju.split("</summary>")[0] and "koondhinnang, mitte osakaal" in moju


def test_avalehe_tabel_eristab_moodetud_eesmargi_ja_vaite(sait):
    """Kadri 27.11.2026 plaan (samm 1): lugeja näeb, mis on mõõdetud, mis eesmärk ja mis meedia väide."""
    pea = _jaotis(sait["uudised.html"], "teemad").split("</thead>")[0]
    assert "Praegu<small>mõõdetud</small>" in pea and "eesmärk, mitte tulemus" in pea and "Väited" not in pea  # väidete veerg ära 2.12.2026


def test_avalehe_tahtaeg_on_eesti_keeles():
    import avaleht_tahvel as at
    r = {"pealkiri": "European Parliament approves AI Act delays and bans AI nudifier apps",
         "arv_tekst": "Euroopa Parlament kiitis heaks tehisarumääruse muudatused (423 poolt): kõrge riskiga süsteemid"}
    assert at._eesti_pealkiri(r) == "Euroopa Parlament kiitis heaks tehisarumääruse muudatused"
    assert at._eesti_pealkiri({"pealkiri": "Euroopa digikukkur peab jõudma kõigisse riikidesse", "arv_tekst": "x"}).startswith("Euroopa digikukkur")


def test_avalehel_pole_sisekoode_ega_kordust(sait):
    """B7: lahknevuse link ei näita sisekoode (C5, C6); O1: avalehe h1 ei korda sõna „töö“ kaks korda."""
    h = sait["index.html"]
    assert not re.search(r"\bC\d+\b", tekst(h.split("</main>")[0]))
    # ring 11: lahknevuse rida on analüüsilaua teemade tabelis; ka seal pole sisekoode
    laud = sait["uudised.html"]
    assert "põhjus selgitamata" in tekst(laud) and not re.search(r"\bC\d+\b", tekst(laud.split("</main>")[0]))
    h1 = tekst(re.search(r"<h1>(.*?)</h1>", h, re.S).group(1))
    assert "tööd" not in h1 and h1.count("töö") <= 1


# ---- Läbivaatus, ring 2, 28.11.2026 (dokument CZuTFxTDvSZ6Y1oCru976L; Kadri valis „Jah, kõik soovitused“) ----

def test_ring2_teemalehed(sait):
    """Inimesed, Ettevõtted, Avalik sektor: üks number ühe raamiga, aasta pealkirjas, ilma sisekoodideta."""
    av = sait["avalik-sektor.html"]
    r = re.search(r'<section class="pn" id="t-viited".*?</section>', av, re.S).group(0)
    assert "tehisaru kirjaoskus" in tekst(r) and "Suure riskiga kasutus" in tekst(r)  # A1
    assert "48-st puudus kord" not in tekst(av) and "oli oma kord" in tekst(_jaotis(av, "asutused"))  # A2
    assert av.count("Kus uuendus") == 1 and "Kus uuendused pidama jäävad" not in av  # B7
    assert "„piiratud võimalustega enamus“" in av  # K7
    ev = sait["ettevotted.html"]
    juht = tekst(ev.split("</h1>")[1][:1500])
    assert "retsenseerimata" in juht and "Eesti andmetel on tehisaru seotud" not in ev  # A4
    assert "aeglasem" in _jaotis(ev, "tahvel") and "% ajakulu" not in ev  # A5
    assert "Soomest, Rootsist ja Taanist" in ev and "Soome, Rootsi, Taani ja Norra" in tekst(_jaotis(ev, "pohjamaad"))  # B5/O2
    assert "Kas Eesti on Põhjamaade tasemel?" in ev and "Kus jääb Eesti Põhjamaadest maha?" not in ev  # B6
    assert "Kasu on päris" not in ev and any(f"skaalal „{t}“" in ev for t in ("piisav", "suurepärane", "ebapiisav"))  # K2, K6
    inim = sait[INIM]  # 1.12.2026 (O3): Inimeste plokid on lehe „Kes mida teeb?“ üksikasjades
    main = tekst(re.sub(r"<script.*?</script>", "", inim.split("<main")[1].split("</main>")[0], flags=re.S))
    assert not re.search(r"\bC\d\b", main)  # B4
    assert re.search(r"\d{4}\. aastal kasutas tehisaru \d+, ELis \d+", tekst(_jaotis(inim, "sada")))  # B1
    rida1 = tekst(_jaotis(inim, "i-tahvel").split('<details class="vt-r">')[1].split("</summary>")[0])
    assert "Kui paljud kasutavad?" in rida1 and re.search(r"\d+%\s*\d{4}, 16–74-aastased", rida1)  # K1: number on tahvli esimesel real
    assert "selle järgi oli Eesti" not in inim  # B2


def test_keeletoimetus_29_11(sait):
    """Kadri 29.11.2026: „nägin pealehel halba eesti keele kasutust“. Need vead ei tohi tagasi tulla."""
    avaleht = tekst(sait["uudised.html"])
    koik = " ".join(tekst(h) for h in sait.values())
    # vale väljend („jääb maha“) ja inglispärane „kõrgelt avatud“ (highly exposed)
    assert "jõuab muutusest maha" not in koik and "kõrgelt avatud" not in koik
    assert "Ametite statistika ulatub" in avaleht or "Ametite statistika jääb muutustest maha" in avaleht
    # väidete arv ei ütle „kõik vastavad allikale“, kui väited vajavad täpsustust
    assert "kõik vastavad allikale" not in avaleht or "vajab täpsustust" not in avaleht.split("kõik vastavad allikale")[0][-200:]
    assert "tehisaru: kaudne" not in koik and "tehisaru: pole põhjus" not in koik
    # neljakohaline arv tekstis ei ole liigendatud (R36): ettevõtluse plokk
    ev = tekst(sait[OMA].split('id="ettevotlus"')[1].split("</section>")[0])
    assert not re.search(r"(?<![\d \xa0 ])\d[ \xa0 ]\d{3}(?![\d \xa0 ])", ev.replace(" (", "(")), ev
    assert "firma" not in ev


def test_avaleht_tehnilisele_lugejale(A, sait):
    """Kadri 29.11.2026: avaleht on tehnilisele lugejale, aga ei ütle seda („ei ole vaja öelda, et IT“); Eesti kuulutuste
    loend ei veni pikaks (6 rida nähtaval, ülejäänu klõpsu taga); arvud tulevad andmetest."""
    import avaleht_tehniline as at
    h = sait["index.html"]
    main = tekst(re.sub(r"<script.*?</script>", "", h[h.index("<main"):h.index("</main>")], flags=re.S))
    assert not re.search(r"IT-lugeja|IT-inimes|tehnilis(?:ele|tele) (?:lugeja|inimes)", main)
    h = sait["too-toovahendid.html"]  # 30.11.2026 (uus ülesehitus, O9): kuulutuste loend on lehel „Arendajad ja IT“
    T = at.kuulutused(A)
    if not T:
        assert 'id="kuulutused"' not in h
        return
    k = _jaotis(h, "kuulutused").split('<details class="ev-vrd om-vrd"')[0]  # ring 7: maailma võrdlus on loendist eraldi
    nahtav = k.split('<details class="ik-veel">')[0]
    assert nahtav.count("<li>") == min(at.NAHTAV, k.count("<li>"))
    paarid = {(r["tooandja"], r["pealkiri"]) for r in T["kuulutused"]}
    assert k.count("<li>") == len(paarid)  # sama tööandja ja pealkiri on üks rida
    assert f'{T["it_kuulutusi"]} kuulutust, {T["it_tooandjaid"]} tööandjat' in tekst(k)
    lingid = re.findall(r'<li>.*?href="([^"]+)"', k, re.S)
    assert len(lingid) == len(paarid) and all(u.startswith("https://www.cv.ee/") for u in lingid)
    assert set(T["margid_tooandjaid"]) <= set(at.OSASTAV)
    assert f'{len(T["kuulutused"])} kuulutust {T["tooandjaid_nimega"]} tööandjalt' in tekst(k)
    # ilma loendita (vana andmefail) jääb plokk ära, ehitus ei peatu
    A2 = {**A, "ai_kuulutused": {**A["ai_kuulutused"], "it_toovahendid": {k_: v for k_, v in T.items() if k_ != "kuulutused"}}}
    assert at.kuulutused(A2) is None
