"""Leht „Mida õppida?“: oskuste kaart, õppimisvõimalused, kuulutuste oskused ja tööandjate ootused (kuni 28.12.2026 failis lehed2.py)."""
import joonised as J
import kasvavad
from andmekiht import AndmeViga
from komponendid import e, kp, pr
from lehed2 import ARV_OM, EESTIAI_KOKKUVOTE, WEF_EI, kys, wef_allikas
from osad import figuur, jaotis, loendi_link, nr_kast, pea
from register import oskuste_kaart, wef


def _allikalink(K, a):
    nimi, url = K["allikad"][a]
    return f'<a href="{e(url)}">{e(nimi)}</a>' if url else e(nimi)


def loenduse_oskused(O):
    """Kuulutustes kõige sagedamini nimetatud oskused kaardi lausetesse. Kuni 28.12.2026 olid need laused käsitsi kirjas ja
    vananesid: „Power BI“ ja „pilv“ olid lehel sagedased, kuigi sama lehe tabelis neid enam ei olnud."""
    def kolm(oskused, ruhmad):
        n = [s["nimi"] for s in sorted(oskused, key=lambda s: -s["kuulutusi"]) if s["ruhm"] in ruhmad and s["kuulutusi"]][:3]
        if len(n) < 3:
            raise AndmeViga(f"Oskuste kaart: rühmades {ruhmad} on kuulutustes alla kolme oskuse")
        return f"{n[0]}, {n[1]} ja {n[2]}"
    it = next((v["oskused"] for v in O.get("valdkonniti") or [] if v["nimi"] == "Infotehnoloogia"), O["oskused"])
    return {"andmeoskused": kolm(O["oskused"], ("andmed",)), "it_oskused": kolm(it, ("andmed", "programmeerimine"))}


def kihid_html(K, loendus):
    """Kolm veergu: kõigile, sinu rollis, arendajale. Fookus esimesel kihil, sest see puudutab peaaegu kõiki."""
    veerud = []
    for i, kiht in enumerate(K["kihid"]):
        read = "".join(
            f'<li><b>{e(o["nimi"])}</b><span class="liik tm">{e(K["toend"][o["toend"]])}</span>'
            f'<small>{e(o["mis"].format(**loendus))} {"; ".join(_allikalink(K, a) for a in o["allikad"])}</small></li>'
            for o in kiht["oskused"])
        veerud.append(f'<div class="kiht{" f" if i == 0 else ""}" id="kiht-{e(kiht["id"])}"><h3>{e(kiht["nimi"])}</h3>'
                      f'<p class="kellele">{e(kiht["kellele"])}</p><ul class="loend">{read}</ul></div>')
    return f'<div class="kihid">{"".join(veerud)}</div>'


def _uuring_arvuga(uuringud, tekst):
    """Uuring, mille tulemus sisaldab juhtlause arvu. Kui seda ei ole täpselt üks, ei tohi arv lausesse jääda."""
    sobib = [u for u in uuringud if tekst in u["tulemus"]]
    if len(sobib) != 1:
        raise AndmeViga(f"Arendaja jaotise juhtlause: arvu „{tekst}“ toetab {len(sobib)} uuringut, peab olema üks")
    return sobib[0]


def arendajale(A, O, K, loend=()):
    """Tehniline pool: IT-kuulutuste oskused ja tehisarusüsteemide märksõnad ning arendajate uuringud."""
    it = next((v for v in O.get("valdkonniti", []) if v["nimi"] == "Infotehnoloogia"), None)
    tipp = [s for s in sorted(it["oskused"], key=lambda r: -r["kuulutusi"])
            if s["ruhm"] not in ("üldoskused", "tehisaru")][:6] if it else []
    rows = "".join(f'<tr><td>{e(s["nimi"])}<small>{e(s["ruhm"])}</small></td><td class="v">{s["kuulutusi"]}</td></tr>' for s in tipp)
    syst = [s for s in ((A.get("ai_kuulutused") or {}).get("it_toovahendid") or {}).get("susteemid", []) if s["kuulutusi"]]
    syst_t = ", ".join(f'{e(s["nimi"])} {s["kuulutusi"]}' for s in sorted(syst, key=lambda r: -r["kuulutusi"]))
    vasak = ""
    if it:
        vasak = (f'<div class="tbl"><table><thead><tr><th>Oskus IT-kuulutustes</th><th class="v">Kuulutusi</th></tr></thead>'
                 f'<tbody>{rows}</tbody></table></div>'
                 + (f'<p>Tehisarusüsteemide märksõnu oli üksikutes kuulutustes: {syst_t}.</p>' if syst_t else "")
                 + f'<p class="allikas">Allikas: <a href="{e(K["allikad"]["cv"][1])}">CV.ee kuulutused</a>, seire loendus '
                   f'{kp(O["kuupaev"])}; {it["loetavaid"]} loetava tekstiga IT-kuulutust{loendi_link(loend)}.</p>')
    # Loendis on ainult uuring, mille algallikale saab linkida (register.oskuste_kaart kontrollib). 23.12.2026 jäid välja
    # kolm lingita uuringut; juhtlause ütleb ainult seda, mida loend ja tabel näitavad.
    uu = "".join(f'<li><b><a href="{e(u["url"])}">{e(u["kes"])}</a></b>: {e(u["tulemus"])}<small>{e(u["valim"])}</small></li>'
                 for u in K["uuringud_arendajad"])
    parem = f'<p>Mida katsed näitavad:</p><ul class="loend">{uu}</ul>'
    # Juhtlause kaks protsenti lingivad oma uuringule (kontrollija leid 23.12.2026: lausel oli ainult CV.ee link)
    rohkem, aeglasem = (_uuring_arvuga(K["uuringud_arendajad"], t) for t in ("26% rohkem", "19% aeglasem"))
    return jaotis("arendajale", "Mis muutub arendaja oskustes?",
                  f'Katsed annavad eri tulemuse: ühes valmis tehisaruga <a href="{e(rohkem["url"])}"><b>26% rohkem ülesandeid</b></a>, '
                  f'teises töötasid kogenud arendajad <a href="{e(aeglasem["url"])}">19% aeglasemalt</a>. '
                  'SQL ja Python on kuulutustes endiselt sagedased.',
                  f'<div class="kaks"><div>{vasak}</div><div>{parem}</div></div>'
                  f'<p class="viide">Arendajate tehisaru kasutus on lehel <a href="kasutus.html#it">„Kuidas töö muutub?“</a>, '
                  f'IT töökohtade ja lõpetajate arvud lehel <a href="liikuda.html#it">„{kys("liikuda")[2]}“</a>, '
                  f'töövahendite üksikasjad <a href="toolaud.html">Töölaual</a>.</p>',
                  ei_naita="Eesti arendajate tootlikkust. Eestis ei ole katset tehtud; katsed on USA ja rahvusvaheliste ettevõtete kohta. "
                           "Kuulutuste loendus otsib märksõnu ega tea, kas oskus on nõue või eelis.")


def oppida(K):
    """Ainult avalikud võimalused; seire ei hinda koolituste kvaliteeti. Sõna „tasuta“ allikates ei ole (kontrollija 23.12.2026)."""
    rr = "".join(f'<li><a href="{e(o["url"])}"><b>{e(o["nimi"])}</b></a>, {e(o["kes"])}<small>{e(o["mis"])}</small></li>'
                 for o in K["oppida"])
    return jaotis("oppida", "Kust alustada?",
                  'Oma taset saad hinnata <b>Eesti.ai pädevusmudeliga</b>, praktilisi töötube korraldab Riigikantselei.',
                  f'<ul class="loend">{rr}</ul>'
                  f'<p>Riigikantselei töötubade eesmärk on jõuda 2027. aasta lõpuks 100 000 elanikuni.</p>'
                  f'<p class="allikas">Allikas: <a href="{EESTIAI_KOKKUVOTE}">Eesti.ai projektide kokkuvõte, 10.12.2026</a>.</p>',
                  ei_naita="Koolituste kvaliteeti. Seire ei ole neid hinnanud; nimekirjas on ainult avalikud võimalused.")


def suund(A, N, tana):
    kk = N.get("it-kuulutused-ai") or N["kuulutused-ai"]
    V, O = kk.lisa["V"], kk.lisa["O"]
    K = oskuste_kaart()
    # Pealkiri vastab küsimusele „Mida õppida?“. OECD arvu „alla 1% töötajatest“ siin ei ole (Kadri 23.12.2026: „see on
    # täielik absurdikas“): see käib programmeerimise ja mudelite arendamise kohta, lugeja aga mõistis seda kui tehisaru kasutamist.
    h1 = 'OECD 2026: enamik töötajaid vajab <b>digi- ja andmeoskusi</b>'
    lause = 'Andmeoskus tähendab siin andmete tõlgendamist. Tehisaruoskused on jagatud kolmeks: kõigile, oma rollis ja arendajale.'
    out = [pea(h1, lause, [(*K["allikad"]["oecd"], "")], kys("suund")[3])]
    out.append(jaotis("kaart", "Milliseid oskusi on vaja?",
                      f'Kes tehisaru tööl kasutab, vajab {ARV_OM[len(K["kihid"][0]["oskused"])]} põhioskust; esimene neist on <b>{e(K["kihid"][0]["oskused"][0]["nimi"].lower())}</b>.',
                      kihid_html(K, loenduse_oskused(O)),
                      ei_naita=("Seda, kui palju iga oskust vaja on. Märk oskuse juures ütleb, mis liiki tõend seda toetab; "
                                "ekspertide hinnang ja kuulutuste loendus ei ole mõõtmine."),
                      lisa=('<p>Kolm kihti on samad mis Eesti.ai pädevusmudelis (baas-, rakendus- ja eksperttase) ja OSKA tehisaru uuringus '
                            '(lõppkasutaja, tark tellija, juht). OSKA jättis IKT-spetsialistide oskused uuringust välja; kiht „Arendajale“ '
                            'tugineb kuulutustele ja arendajate katsetele. DigComp 3.0 seob tehisaru kõigi 21 digipädevusega ja kasutab nelja taset.</p>'
                            f'<p class="allikas">Allikad: {"; ".join(_allikalink(K, a) for a in ("oska", "eestiai", "digcomp", "oecd"))}.</p>'),
                      lisa_pealkiri="Kust kaart tuleb"))
    out.append(oppida(K))

    if V:
        valdk = [(V["it"] and "Infotehnoloogia", V["it_pr"], f'{V["it"][0]} / {V["it"][1]}')] + \
                sorted(((n, a / b * 100, f"{a} / {b}") for n, a, b in V["muud"]), key=lambda r: -r[1])
        min_n = V["min_n"]
        k_vastus = f'IT-kuulutustest <b>{pr(V["it_pr"], 0)}%</b> nimetab tehisaru, teistes suurtes valdkondades {pr(V["min_pr"], 0)}–{pr(V["max_pr"], 0)}%.'
    else:
        min_n = kasvavad.SUUR_VALDKOND
        ai = lambda f: next((r["kuulutusi"] for r in f["oskused"] if r["nimi"] == "Tehisaru"), 0)  # noqa: E731
        suured = [f for f in O.get("valdkonniti") or [] if f.get("loetavaid", 0) >= min_n]
        valdk = sorted(((f["nimi"], ai(f) / f["loetavaid"] * 100, f'{ai(f)} / {f["loetavaid"]}') for f in suured), key=lambda r: -r[1])
        osad = [r[1] for r in valdk] or [0]
        k_vastus = (f'IT-kuulutustest nimetas tehisaru <b>{kk.lisa["n_it_ai"]} kuulutust {kk.lisa["n_it"]}-st</b>, '
                    f'teistes suurtes valdkondades {pr(min(osad), 0)}–{pr(max(osad), 0)}% kuulutustest.')
    out.append(jaotis("kuulutused", "Kas minu valdkonna kuulutused nimetavad tehisaru?",
                      k_vastus,
                      f'<div class="kaks">{figuur("Kuulutused, mis nimetavad tehisaru, %", f"CV.ee, valdkonnad, kus on vähemalt {min_n} loetavat kuulutust", J.ribad(valdk, 100, "Tehisaru nimetavate kuulutuste osa valdkonniti", fookus=0), [(kk.allikas, kk.url, kp(O["kuupaev"]))])}'
                      f'<div>{nr_kast(kk, True)}{"<p>" + e(kasvavad.vaiksemad_valdkonnad(O, V)) + "</p>" if V else ""}</div></div>',
                      ei_naita="Seda, kas tööandja päriselt eeldab tehisaruoskust. Loendus otsib märksõnu; „tehisaru“ võib olla ka ettevõtte tutvustuses."))

    tipp = [s for s in sorted(O["oskused"], key=lambda r: -r["kuulutusi"]) if s["ruhm"] != "üldoskused"][:10]
    rows = "".join(f'<tr{" class=f" if s["ruhm"] == "tehisaru" else ""}><td>{e(s["nimi"])}{"" if s["ruhm"].lower() == s["nimi"].lower() else "<small>" + e(s["ruhm"]) + "</small>"}</td>'
                   f'<td class="v">{s["kuulutusi"]}</td><td class="v">{pr(s["kuulutusi"] / O["loetavaid"] * 100)}%</td><td class="v">{s["tooandjaid"]}</td></tr>'
                   for s in tipp)
    yld = [s for s in O["oskused"] if s["ruhm"] == "üldoskused"]
    out.append(jaotis("oskused", "Milliseid oskusi kuulutused nimetavad?",
                      f'Tööoskustest on kõige sagedamini nimetatud <b>{e(tipp[0]["nimi"].lower() if tipp[0]["nimi"] == "Tehisaru" else tipp[0]["nimi"])}</b>: {tipp[0]["kuulutusi"]} kuulutust {O["loetavaid"]}-st.',
                      f'<div class="tbl"><table><thead><tr><th>Oskus</th><th class="v">Kuulutusi</th><th class="v">% loetavatest</th><th class="v">Tööandjaid</th></tr></thead><tbody>{rows}</tbody></table></div>'
                      f'<p class="allikas">Allikas: <a href="{e(kk.url)}">CV.ee kuulutused</a>, seire loendus {kp(O["kuupaev"])}; {O["loetavaid"]} loetavat kuulutust {O["kuulutusi"]}-st{loendi_link(kk.lisaallikas)}.</p>',
                      ei_naita=f'Üldoskusi ({", ".join(e(s["nimi"].lower()) for s in yld[:3])} jt). Need kirjeldavad sageli tööd, mitte nõuet, ja neid loendatakse eraldi. Nimestik on seire koostatud: oskus, mida nimestikus pole, jääb loendamata.'))

    out.append(arendajale(A, O, K, kk.lisaallikas))

    W = wef()
    we, wm = W["eesti"], W["maailm"]
    k100 = we["koolitus_100"]
    kr = [("Ei vaja koolitust", k100["ei_vaja"], ""), ("Õpib praeguses ametis", k100["ametis"], ""),
          ("Õpib ja liigub uude rolli", k100["uude_rolli"], ""), ("Jääb tõenäoliselt koolituseta", k100["jaab_ilma"], "")]
    po = "; ".join(e(x.lower()) for x in we["pohioskused"][:3])
    ka = "; ".join(e(x.lower()) for x in we["kasvavad_oskused"][2:])
    out.append(jaotis("tooandjad", "Mida tööandjad oskustest ootavad?",
                      f'Eestis tegutsevate suurettevõtete hinnangul vajab 2032. aastaks koolitust <b>{we["koolitust_vajab_pr"]} töötajat 100-st</b>.',
                      f'<div class="kaks">{figuur("Sajast töötajast aastaks 2032", "Eestis tegutsevate suurettevõtete hinnang", J.ribad(kr, 100, "Koolitusvajadus sajast töötajast", uhik="", fookus=3), wef_allikas(W))}'
                      f'<div>{nr_kast(N["wef-ee-koolitus"], True)}'
                      f'<p>Kõige sagedamini nimetatud põhioskused on {po} (WEF-i kokkuvõttes {we["pohioskused_pr"]}% tööandjatest). '
                      f'Lisaks tehisaruoskustele on nende hinnangul üha rohkem vaja järgmist: {ka}.</p>'
                      f'<p>Koos Keeniaga näevad Eestis tegutsevad tööandjad 55 riigist kõige suuremat võimalust riigi pakutavas ümberõppes.</p></div></div>',
                      ei_naita=WEF_EI + " Ka seda, kas koolitus aitab ja kes selle eest maksab.",
                      lisa=(f'<p>Maailmas: tehisaru kirjaoskuse algtaseme saab Coursera hinnangul umbes {wm["tehisaru_kirjaoskus_tundi"]} tunniga, '
                            f'tehisaru, automatiseerimise ja andmete rakendamise algtaseme umbes {wm["tehisaru_rakendamine_tundi"]} tunniga. '
                            f'Kümnest põhioskusest seitse ei ole tehnilised.</p>'
                            f'<p class="allikas">Allikas: <a href="{e(W["url"])}">WEF, Future of Jobs Report 2027</a>, 3. peatükk. '
                            f'Teised võrdlused on lehel <a href="liikuda.html#tooandjad">„{kys("liikuda")[2]}“</a>.</p>'),
                      lisa_pealkiri="Võrdlus maailmaga"))

    return "".join(out), h1
