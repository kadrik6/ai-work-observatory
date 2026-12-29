"""Leht „Oma ettevõte?“: uued registreerimised, tehisaru kasutus tegevusala järgi, ettevõtete suurus ja kõrvaltöö
(kuni 29.12.2026 failis lehed2.py)."""
import json

import joonised as J
from ettevotluslaud import EESTIAI_KOKKUVOTE, minu_ala_andmed
from kes_mida_teeb import SA
from komponendid import e, kp, pr
from lehed2 import kys
from osad import figuur, jaotis, nr_kast, pea
from register import arv, tuhat

# Maksu- ja Tolliameti leht „Ettevõtluskonto“, avatud ja loetud 23.12.2026. Tingimused muutuvad seadusega, mitte iga päev;
# test_struktuur3 hoiab kuupäeva nähtaval.
KONTO = {"url": "https://www.emta.ee/ettevotluskonto", "loetud": "2026-12-23"}


def korval_jaotis(n):
    """Palgatöö kõrvalt ettevõtja (Eurostat lfsa_e2gps) ja ettevõtluskonto tingimused."""
    rida = n.lisa["rida"]
    a0, a1 = min(rida), max(rida)
    return jaotis("korval", "Kas alustada saab palgatöö kõrvalt?",
                  f'<b>{n.tekst} palgatöötajat</b> oli {a1}. aastal teise tööna ettevõtja, {pr(n.lisa["osa"])}% hõivatutest.',
                  f'<div class="kaks"><div>{nr_kast(n, True)}'
                  + figuur("Palgatöötajad, kelle teine töö on ettevõtja", f"Eesti, {a0}–{a1}, aasta keskmine",
                           J.joon([(str(y), v * 1000) for y, v in sorted(rida.items())],
                                  f"{a0}. aastal {tuhat(rida[a0])}, {a1}. aastal {tuhat(rida[a1])}", y_silt=arv, h=170, y0=0),
                           [(n.allikas, n.url, "")])
                  + f'</div><div><p><b>Ettevõtluskonto</b> on eraisikule: ettevõtet registreerima ei pea ja raamatupidamist ei ole.</p>'
                  f'<ul class="loend"><li><b>Maks on 20% laekunud summast.</b> Kogumispensioniga liitunul on see 22%, 24% või 26%.</li>'
                  f'<li><b>Kulusid maha arvata ei saa.</b> Seega sobib konto töödele, kus materjalikulu on väike.</li>'
                  f'<li><b>Piir on 40 000 eurot aastas.</b> Suurema summa korral tuleb end ettevõtjana registreerida.</li>'
                  f'<li><b>Konto omanik ei saa end töötuna arvele võtta.</b> Ettevõtluskonto omamine on võrdsustatud töötamisega.</li></ul>'
                  f'<p class="allikas">Allikas: <a href="{KONTO["url"]}">Maksu- ja Tolliamet, ettevõtluskonto</a>, loetud {kp(KONTO["loetud"])}.</p></div></div>',
                  ei_naita="Seda, kui palju kõrvaltööga teenitakse. Rühm on tööjõu-uuringus väike, seepärast võib ühe aasta muutus olla valimi kõikumine.")


def uued_jaotis(n):
    """Uued registreerimised (ER033) ja kust kasv tuli; e-residentide osa on seire hinnang kahest allikast."""
    L = n.lisa
    X = L["X"]
    read = [(nimi, (b / a - 1) * 100, f"{arv(a)} → {arv(b)}") for nimi, a, b in L["ryhmad"]]
    suurim = max(abs(r[1]) for r in read)
    lopp = (int(suurim) // 10 + 1) * 10
    alla = -10 if min(r[1] for r in read) >= -10 else -lopp
    eres = ""
    if X["kasvu_osa"]:
        eres = (f'<p>Seire hinnangul andsid e-residentide ettevõtted umbes {pr(X["kasvu_osa"], 0)}% kasvust ja olid umbes '
                f'{pr(X["read"][-1]["osa"], 0)}% registreerimistest. Hinnang võrdleb kahte allikat, mis loendavad ettevõtteid eri moodi.</p>'
                f'<p class="allikas">Allikas: <a href="{e(L["R"]["url"])}">e-residentsuse andmelaud</a>, uuendatud {kp(L["R"]["uuendatud"])}.</p>')
    (pn, pa, pb), (_, ta_, tb) = L["ryhmad"][0], L["ryhmad"][2]
    return jaotis("uued", "Mis alal uusi ettevõtteid tekib?",
                  f'Alal „{pn}“ registreeriti <b>{arv(pb)} ettevõtet</b>, aasta varem {arv(pa)}. '
                  f'Väljaspool info ja side ala muutus arv vähem: {arv(ta_)} → {arv(tb)}.',
                  f'<div class="kaks">{figuur("Uute registreerimiste arvu muutus aastaga, %", f"{n.periood} võrreldes aasta varasemaga; „programmeerimine“ on EMTAK-i jagu 62", J.muutus(read, alla, lopp, "Registreerimiste muutus alade kaupa", fookus=0), [(n.allikas, n.url, "")])}'
                  f'<div>{nr_kast(n, True)}{eres}</div></div>',
                  ei_naita="Seda, kui paljud uued ettevõtted tegutsema hakkavad või ellu jäävad. Tegevusala märgib asutaja ise ja "
                           "tehisaru jaoks eraldi tegevusala ei ole.")


def ettevotja_ala(A):
    """Oma tegevusala ettevõtted ja tehisaru (15.12.2026; kuni 26.12.2026 avalehe teine uks): tegevusala ja suurus,
    vastus kahe lausega, siis „Mida edasi?“. Andmed ja valikud on samad mis töölaua paneelil „Sinu tegevusala“
    (sait/ettevotluslaud.minu_ala_andmed). Ilma skriptita on näha tabel."""
    R, y, kokku, alad_, suur = minu_ala_andmed(A)
    lo, hi = min(alad_, key=lambda r: r[2]), max(alad_, key=lambda r: r[2])
    andmed = {"alad": {g: [n, v] for g, n, v in alad_}, "suurus": {g: [n, v] for g, n, v in suur}, "kokku": kokku, "aasta": y}
    js = json.dumps(andmed, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    read = "".join(f'<tr><td>{e(n)}</td><td class="v">{pr(v)}%</td></tr>' for _, n, v in sorted(alad_, key=lambda r: -r[2]))
    sread = "".join(f'<tr><td>{e(n)}</td><td class="v">{pr(v)}%</td></tr>' for _, n, v in suur)
    # Joonis kõigist tegevusaladest ja suurusklassidest (Kadri 15.12.2026: „we should add some kind of visualization as
    # well as we do under roles … we can already see the data“). Andmed on näha ilma valikuta; klõps real valib selle.
    # Rida „Töötlev tööstus kokku“ on alaharude kokkuvõte, see on valikus, aga joonisel on alaharud.
    def ev_rida(liik, g, n, v):
        return (f'<button type="button" class="ev-r" data-{liik}="{e(g)}" aria-pressed="false"><span class="ev-s">{e(n)}</span>'
                f'<span class="ev-rada"><i style="width:{v:.1f}%"></i><b class="ev-k" style="left:{kokku:.1f}%"></b></span>'
                f'<span class="ev-v">{pr(v)}%</span></button>')
    jalad = "".join(ev_rida("ala", g, n, v) for g, n, v in sorted(alad_, key=lambda r: -r[2]) if g != "C")
    jsuur = "".join(ev_rida("suurus", g, n, v) for g, n, v in suur)
    joonis = (f'<figure class="ev-joonis"><figcaption><span class="gt">Kui suur osa ettevõtetest kasutas tehisaru, {y}</span>'
              f'<span class="gs">Tulp: selle rea ettevõtete osa. Kriips: kõigi ettevõtete keskmine ({pr(kokku)}%).</span></figcaption>'
              f'<h4 class="ev-alap">Tegevusala järgi</h4><div class="ev-read">{jalad}</div>'
              f'<h4 class="ev-alap">Ettevõtte suuruse järgi</h4><div class="ev-read">{jsuur}</div></figure>')
    sisu = (f'{joonis}<script type="application/json" id="ev-andmed">{js}</script>'
            f'<ul class="ma-edasi ev-edasi"><li><a href="kasutus.html#tooandjad">Kuidas tööandjad tehisaru kasutada kavatsevad ja EIS-i toetus</a></li>'
            f'<li>{y}. aasta EIS-i toetusvooru raha on jagatud; <a href="{EESTIAI_KOKKUVOTE}">Eesti.ai kokkuvõtte</a> järgi kaalutakse 2027. aastal uusi voore.</li></ul>'
            f'<details><summary>Kõik tegevusalad ja suurusklassid tabelina</summary><div class="tbl"><table><thead><tr><th>Tegevusala</th>'
            f'<th class="v">Kasutas, %</th></tr></thead><tbody>{read}</tbody></table></div>'
            f'<div class="tbl"><table><thead><tr><th>Suurus</th><th class="v">Kasutas, %</th></tr></thead><tbody>{sread}</tbody></table></div></details>'
            f'<p class="allikas">Allikas: <a href="{SA.format("IT1490")}">Statistikaamet, IT1490</a> (EMTAK 2025), uuendatud {kp(R.kuup["IT1490"])}; '
            f'vähemalt 10 hõivatuga ettevõtted. Küsitluses loetakse kasutajaks iga ettevõte, kes tehisaru kuidagi kasutas. Tegevusala ja suuruse koosmõju ei näidata, '
            f'sest valim läheb liiga väikeseks.</p>')
    return jaotis("ettevotja", "Kas minu ala ettevõtted kasutavad tehisaru?",
                  f'Tehisaru kasutas {y}. aastal <b>{pr(kokku)}% ettevõtetest</b>, alal „{e(lo[1])}“ {pr(lo[2])}%, '
                  f'alal „{e(hi[1])}“ {pr(hi[2])}%.',
                  sisu,
                  ei_naita=f"Seda, milleks ettevõtted tehisaru kasutavad: Statistikaamet ei ole {y}. aasta andmeid selle kohta veel avaldanud. "
                           "Alla 10 hõivatuga ettevõtteid küsitluses ei ole.")


def ettevotete_suurus(n):
    """Kui palju ja kui suuri ettevõtteid on, ka ühe inimese firmad (Kadri 15.12.2026: „I want to see small companies as
    well, even if it's only one person …“ ja „how many and how big companies we have in Estonia“). Andmed:
    sait/lae_ariregister.py → sisu/ettevotete-suurus.json (äriregistri majandusaasta aruanded). Statistikaamet ühe inimese
    klassi ei avalda. Rida on nupp: klõps paneb vastuse pealkirja, teine klõps tühistab."""
    D = n.lisa["D"]
    y, teg, kaive = D["aasta"], D["tegutsevad"], D["kaive"]
    ta = lambda n: f"{n:,}".replace(",", " ")  # noqa: E731
    osa = lambda x: pr(x, 1) if x < 10 else pr(x, 0)  # noqa: E731
    euro = lambda m: f"{pr(m / 1e6, 1)} mln euro" if m >= 1e6 else f"{ta(int(round(m, -2)))} euro"  # noqa: E731
    S = D["suurus"]
    s1 = S[0]
    p1, pk1 = 100 * s1["tegutsevad"] / teg, 100 * s1["kaive"] / kaive
    h2algne = (f'Müügituluga ettevõtteid oli {y}. aastal {ta(teg)}. <b>Neist {osa(p1)}% on kuni ühe töötajaga</b>, '
               f'aga nende käes on {osa(pk1)}% kogu käibest.')
    h = {}
    rida1 = []
    for r in S:
        pf, pk = 100 * r["tegutsevad"] / teg, 100 * r["kaive"] / kaive
        h["s" + r["g"]] = (f'{e(r["n"])}: {ta(r["tegutsevad"])} müügituluga ettevõtet ehk <b>{osa(pf)}% ettevõtetest</b> '
                           f'ja {osa(pk)}% kogu käibest. Pooltel neist on käive alla {euro(r["mediaan_kaive"])}.')
        rida1.append(f'<button type="button" class="es-r es-r2" data-es="s{e(r["g"])}" aria-pressed="false">'
                     f'<span class="ev-s">{e(r["n"])}</span>'
                     f'<span class="ev-rada"><i style="width:{pf:.1f}%"></i></span><span class="ev-v">{osa(pf)}%</span>'
                     f'<span class="ev-rada es-k"><i style="width:{pk:.1f}%"></i></span><span class="ev-v">{osa(pk)}%</span></button>')
    def alad(r):
        a = r["alad"]
        if len(a) < 3:
            return ""
        return f' Suurimad alad: {e(a[0][0])} {a[0][2]}%, {e(a[1][0])} {a[1][2]}%, {e(a[2][0])} {a[2][2]}%.'
    def solo(liik, read, fraas):
        mx = max(r["firmad"] for r in read)
        out = []
        for r in read:
            h[liik + r["g"]] = fraas(r) + alad(r)
            out.append(f'<button type="button" class="es-r" data-es="{liik}{e(r["g"])}" aria-pressed="false">'
                       f'<span class="ev-s">{e(r["n"])}</span><span class="ev-rada"><i style="width:{100 * r["firmad"] / mx:.1f}%"></i></span>'
                       f'<span class="ev-v">{ta(r["firmad"])}</span></button>')
        return "".join(out)
    jk = solo("k", D["solo_kaive"], lambda r: f'<b>{ta(r["firmad"])} kuni ühe töötajaga ettevõttel</b> oli käive {e(r["n"][0].lower() + r["n"][1:])}.')
    ja = solo("a", D["solo_kasum"], lambda r: (f'<b>{ta(r["firmad"])} kuni ühe töötajaga ettevõtet</b> oli kahjumis.' if r["g"] == "kahjum"
                                              else f'<b>{ta(r["firmad"])} kuni ühe töötajaga ettevõttel</b> oli ärikasum {e(r["n"][0].lower() + r["n"][1:])}.'))
    solo_teg = s1["tegutsevad"]
    kast = f'<div class="es-nr">{nr_kast(n, True)}</div>'
    js = json.dumps({"h": h}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    joonis1 = (f'<figure class="ev-joonis"><figcaption><span class="gt">Ettevõtted ja käive suuruse järgi, {y}</span>'
               f'<span class="gs">Müügituluga ettevõtted. Suurus on töötajate keskmine arv täistööajale taandatult. Klõpsa rida.</span></figcaption>'
               f'<div class="es-pais" aria-hidden="true"><span></span><span><i class="es-m"></i>Osa ettevõtetest</span><span><i class="es-m k"></i>Osa käibest</span></div>'
               f'<div class="ev-read">{"".join(rida1)}</div></figure>')
    joonis2 = (f'<figure class="ev-joonis"><figcaption><span class="gt">Kuni ühe töötajaga ettevõtted käibe ja ärikasumi järgi, {y}</span>'
               f'<span class="gs">{ta(solo_teg)} müügituluga ettevõtet; veel {ta(D["solo_kaiveta"])} kuni ühe töötajaga ettevõttel müügitulu ei olnud. Ettevõte, kelle aruandes töötajate arvu ei ole, on arvestusest väljas. '
               f'Klõpsa rida, et näha, millistel aladel neid on.</span></figcaption>'
               f'<h4 class="ev-alap">Käive</h4><div class="ev-read">{jk}</div>'
               f'<h4 class="ev-alap">Ärikasum</h4><div class="ev-read">{ja}</div></figure>')
    tab = "".join(f'<tr><td>{e(r["n"])}</td><td class="v">{ta(r["firmad"])}</td><td class="v">{ta(r["tegutsevad"])}</td>'
                  f'<td class="v">{pr(r["kaive"] / 1e9, 1)}</td><td class="v">{pr(r["arikasum"] / 1e9, 2)}</td>'
                  f'<td class="v">{ta(r["mediaan_kaive"])}</td></tr>' for r in S)
    sisu = (f'{kast}{joonis1}{joonis2}<script type="application/json" id="es-andmed">{js}</script>'
            f'<details><summary>Suurusklassid tabelina</summary><div class="tbl"><table><thead><tr><th>Suurus</th>'
            f'<th class="v">Aruande esitanud</th><th class="v">Müügituluga</th><th class="v">Käive, mld €</th>'
            f'<th class="v">Ärikasum, mld €</th><th class="v">Mediaankäive, €</th></tr></thead><tbody>{tab}</tbody></table></div></details>'
            f'<p class="allikas">Allikas: <a href="{e(D["allikas"])}">äriregistri avaandmed</a>, {y}. majandusaasta aruanded '
            f'(seis {kp(D["seis"])}). Osaühingud, aktsiaseltsid, usaldus- ja täisühingud, konsolideerimata aruanne. '
            f'Tegevusala on aruandes märgitud põhitegevusala.</p>')
    return jaotis("suurus", "Kui palju ja kui suuri ettevõtteid on?", h2algne, sisu,
                  ei_naita="Seda, kui palju ühe inimese äri omanikule sisse toob. Väikeettevõtte omanik maksab endale sageli dividendi, mitte palka. Siis on tema töötasu ärikasumi sees "
                           "ja ta ise ei ole töötajate arvus. Arvestuses on ka kinnisvara- ja valdusfirmad; need hoiavad vara ja see ei ole sama mis "
                           "ühe inimese äri. Tehisaru kasutust alla 10 töötajaga ettevõtetes Statistikaamet ei mõõda.")


def ettevote(A, N, tana):
    """Oma ettevõtte kaalujale (projekti juhise teine lugeja). Ainult allikad, mis saidil juba olid, ja MTA konto tingimused."""
    m, u = N["vaikefirma-kaive"], N["uued-ettevotted"]
    # Ees on kvartaliarv, mis muutub kõige kiiremini (Kadri 24.12.2026). E-residentide osa on kohe selle all, sest muidu
    # loeb lugeja kasvu ainult Eesti elanike alustamisena.
    X = u.lisa["X"]
    h1 = f'Uusi ettevõtteid registreeriti <b>{u.lisa["vrd"]}</b>'
    lause = (f'{u.periood.replace("kvartal", "kvartalis")} lisandus neid {u.tekst}'
             + (f'; seire hinnangul andsid e-residentide ettevõtted kasvust umbes {pr(X["kasvu_osa"], 0)}%' if X["kasvu_osa"] else "") + '. '
             f'Pooltel müügituluga ettevõtetel, kus on kuni üks töötaja, oli {m.lisa["aasta"]}. aastal käive alla {arv(m.lisa["piir"])} euro.')
    alus = [(u.allikas, u.url, f"uuendatud {kp(u.uuendatud)}")]
    if X["kasvu_osa"]:
        alus.append(("e-residentsuse andmelaud", u.lisa["R"]["url"], ""))
    alus.append((m.allikas, m.url, f"seis {kp(m.uuendatud)}"))
    out = [pea(h1, lause, alus, kys("ettevote")[3]),
           uued_jaotis(u), ettevotja_ala(A), ettevotete_suurus(m), korval_jaotis(N["korval-ettevotjad"])]
    return "".join(out), h1
