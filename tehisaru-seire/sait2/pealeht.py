"""Avaleht „Paku ja vaata“ (Kadri kaart „Jah, kogu leht nii“, 26.12.2026): lugeja pakub enne, siis näeb päris arvu.

Järjekord: küsimused arvudest, mis muutuvad kiiresti → nädala uudised → oma ameti ülesanded (ILO hinnang) → mudelite
ajajoon → neli liikuvat arvu. Ametite kaart on lehel „Kas töö kaob?“ ja ettevõtete tabel lehel „Oma ettevõte?“.

Iga arv tuleb registrist või andmefailist ja lause suund (rohkem, vähem) arvutatakse, nii et leht jääb uute andmetega õigeks.
Kogu tekst on HTML-is ja loetav ka ilma skriptita; pealeht.js peidab vastuse seniks, kuni lugeja on pakkunud.
Pakkumine enne vastust aitab arvu mõista ja meelde jätta (Kim, Reinecke ja Hullman, CHI 2017, 10.1145/3025453.3025592).
"""
import datetime
import json
import math
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import mudelid
from andmekiht import AndmeViga
from komponendid import e, kp, pr
from lehed2 import (SISULEHED, _arvuks, algallika_link, eelmine, kysimus_uudisele, kys, pealkirja_tekst, suur_algus,
                    uudise_kokkuvote, uudise_rida)
from osad import jaotis, viide
from register import LIIGID, _ryhm, oskuste_kaart

SIIN = Path(__file__).resolve().parent


def _json_plokk(id_, andmed):
    js = json.dumps(andmed, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/json" id="{id_}">{js}</script>'


# ---------------------------------------------------------------- Paku ja vaata

def aasta_lause(enne, nyyd):
    """Võrdlus aasta varasemaga; suund ja suurus tulevad arvudest."""
    algus = f"Aasta varem oli neid {pr(enne, 0)}"
    if enne > 0 and nyyd / enne >= 2:
        return f"{algus}, seega on kasutajaid üle kahe korra rohkem."
    d = round(nyyd) - round(enne)
    if d == 0:
        return f"{algus}, seega ei ole osa muutunud."
    return f'{algus}, seega on neid nüüd {abs(d)} võrra {"rohkem" if d > 0 else "vähem"}.'


def kysimused(A, N):
    """Küsimuste loend. Võtmed: id, h (küsimus), t (keda või mida mõõdeti), o (arv), u (ühik), s (mida see tähendab),
    allikad, liik, kodu (link jaotisele, kus arv on pikemalt lahti seletatud)."""
    t, k = N["tooalane-kasutus"], N["kasutus-koik"]
    vanad, noored = _ryhm(A, "IT71", "I_IUAI", "Y65_74"), _ryhm(A, "IT71", "I_IUAI", "Y16_24")
    y = max(vanad)
    gh, ku = N["github-agendid"], N.get("it-kuulutused-ai") or N["kuulutused-ai"]
    it = ku.id == "it-kuulutused-ai"
    osa = A["kokkupuude"]["osa"]
    korge = osa["3"] + osa["4"]
    ilo = A["uuringud"]["ilo2025"]
    from andmekiht import PA633_URL
    uur = {u["url"]: u for u in oskuste_kaart()["uuringud_arendajad"]}
    metr, cui = uur["https://arxiv.org/abs/2507.09089"], uur["https://doi.org/10.1287/mnsc.2025.00535"]
    m = re.fullmatch(r"(\d+)% aeglasemalt, kuigi nad ise arvasid, et (\d+)% kiiremini", metr["tulemus"])
    c = re.match(r"(\d+)% rohkem valmis ülesandeid; vähem kogenud võitsid rohkem", cui["tulemus"])
    if not m or not c:
        raise AndmeViga("Avaleht: arendajate katsete tulemus on oskuste kaardil teises sõnastuses, küsimuse lause tuleb üle vaadata")
    return [
        dict(id="tool", h="Mitu töötavat inimest sajast kasutab Eestis tööl tehisaru?", t=f"Hõivatud vanuses 16–74, {t.periood}.",
             o=t.vaartus, u="inimest sajast", s=aasta_lause(eelmine(t)[2], t.vaartus),
             allikad=[(t.allikas, t.url)], liik=LIIGID[t.liik].lower(), kodu=(t, "Mis töös seda kasutatakse")),
        dict(id="kuulutused", h=f'Mitu {"IT-töökuulutust" if it else "töökuulutust"} sajast nimetab tehisaru?',
             t=f"CV.ee kuulutused, mille teksti saab lugeda, {ku.periood}.", o=ku.vaartus, u="kuulutust sajast", asi=True,
             s=(suur_algus(ku.vordlus) + ". " if it else "") + f'Tehisaru nimetas {ku.margus.split(",")[0]}. Seire loendab neid iga päev. Nimetamine ei tähenda alati, et oskust nõutakse.',
             allikad=[(ku.allikas, ku.url)], liik="märksõnade loendus, käsitsi kontrollimata", kodu=(ku, "Milliseid oskusi küsitakse")),
        dict(id="vanemad", h="Mitu 65–74-aastast sajast kasutab tehisaru?", t=f"Eestis, igasugune kasutus, ka kodus, {k.periood}.",
             o=vanad[y], u="inimest sajast",
             s=f"{aasta_lause(vanad[y - 1], vanad[y])} 16–24-aastastest kasutas tehisaru {pr(noored[y], 0)} sajast.",
             allikad=[(k.allikas, k.url)], liik=LIIGID[k.liik].lower(), kodu=(k, "Kasutus vanuse järgi")),
        dict(id="kiirus", h="Kui palju muutis tehisaru kogenud arendajate töö kiirust?",
             t="Katse 2025. aastal: 16 arendajat tegid oma tavalisi ülesandeid tehisaruga ja ilma.", o=-int(m[1]), u="aeglasemalt", kiirus=True,
             s=f"Pärast tööd arvasid arendajad ise, et said {m[2]}% kiiremini valmis. Kiiruse tunne võib petta, seega mõõda oma aega. "
               f"Teises katses, kus osales 4867 arendajat, valmis tehisaruga {c[1]}% rohkem ülesandeid. Katsed mõõtsid eri asju, "
               f"seepärast neid arve omavahel ei võrrelda.",
             allikad=[(f'{metr["kes"]} (eeltrükk, väike valim, 2025. aasta alguse tööriistad)', metr["url"]), (cui["kes"], cui["url"])], liik="", kodu=None),
        dict(id="github", h="Mitu koodimuudatust sajast algatab GitHubis tehisaruagent?", t=f"Kogu maailm, {gh.periood}.", o=gh.vaartus,
             u="muudatust sajast", asi=True, yle=True,
             s=f'{suur_algus(eelmine(gh)[0])} oli neid {pr(eelmine(gh)[2], 0)}. Arendaja töös kasvab seega osa, kus tuleb agendi tehtut üle vaadata.'
             if gh.vaartus > eelmine(gh)[2] else f"{suur_algus(eelmine(gh)[0])} oli neid {pr(eelmine(gh)[2], 0)}.",
             allikad=[(gh.allikas, gh.url)], liik="ettevõtte enda mõõtmine oma platvormil", kodu=(gh, "Kuidas IT-töö muutub")),
        dict(id="amet", h="Mitu palgatöötajat sajast on Eestis ametis, mida tehisaru puudutab kõige rohkem?",
             t="Ametid, mille ülesannetest saaks tehisaru ILO hinnangul teha suure osa (aste 3–4).", o=korge, u="palgatöötajat sajast",
             s=f'{pr(osa["ei"], 0)} sajast töötab ametis, mille ülesandeid generatiivne tehisaru ILO hinnangul ei puuduta. '
               "Ülejäänud jäävad nende kahe vahele.",
             allikad=[(f'ILO {ilo["aasta"]}, kokkupuute indeks', ilo["url"]), ("Statistikaamet, PA633", PA633_URL)],
             liik="hinnang; töötajate arv on 2022. aastast", kodu=("too.html#minu-amet", "Leia oma amet kaardilt")),
    ]


def paku_rida(i, q):
    o = q["o"]
    if q.get("kiirus"):
        vastus = f'<b>{abs(o)}%</b> {"aeglasemalt" if o < 0 else "kiiremini"}'
    else:
        arv_ = pr(o, 0 if q.get("yle") or q["id"] in ("amet", "kuulutused") else 1)
        vastus = f'<b>{"üle " if q.get("yle") else ""}{arv_}</b> {e(q["u"])}'
    lingid = "; ".join(f'<a href="{e(u)}">{e(n)}</a>' for n, u in q["allikad"])
    kodu = ""
    if q["kodu"]:
        siht, tekst = q["kodu"]
        kodu = f'<p class="pk-kodu">{f"""<a href="{siht}">{e(tekst)}</a>""" if isinstance(siht, str) else viide(siht, e(tekst))}</p>'
    liik = f' ({e(q["liik"])})' if q["liik"] else ""
    abi = "".join(f' data-{k}' for k in ("kiirus", "asi") if q.get(k))
    return (f'<li class="pk{" on" if i == 0 else ""}" id="paku-{q["id"]}" data-o="{o:.1f}" data-u="{e(q["u"])}"{abi}>'
            f'<h2>{e(q["h"])}</h2><p class="pk-t">{e(q["t"])}</p>'
            f'<div class="pk-vas"><p class="pk-o">{vastus}</p><p class="pk-s">{e(q["s"])}</p>{kodu}'
            f'<p class="allikas">Allikas: {lingid}{liik}.</p></div></li>')


def paku_jaotis(A, N, tana):
    Q = kysimused(A, N)
    h1 = f"Mis tehisaru ja tööga praegu muutub? Seis {kp(tana.isoformat())}"
    read = "".join(paku_rida(i, q) for i, q in enumerate(Q))
    # Juhtnupud on ilma skriptita peidus: siis on kõik küsimused ja vastused kohe lugeda
    juht = ('<div class="pk-juht" hidden><p class="pk-pakk"><b id="pk-v"></b> <span id="pk-u"></span></p>'
            '<input type="range" id="pk-s" aria-label="Sinu pakkumine"><p class="pk-vahe" id="pk-vahe" aria-live="polite"></p>'
            '<div class="pk-nupud"><button type="button" id="pk-n">Näita päris arvu</button>'
            '<button type="button" class="vaik" id="pk-j">Jäta vahele</button></div></div>')
    return (f'<section class="ava" id="paku" aria-label="Paku ja vaata"><div class="ava-vasak"><h1>{e(h1)}</h1>'
            f'<p class="pk-nr" id="pk-nr">Paku enne, siis vaata päris arvu.</p><ol class="pk-loend">{read}</ol>{juht}</div>'
            f'<div class="ava-parem" hidden><div id="pk-pilt"></div><p class="pk-selg" id="pk-selg"></p></div></section>'), h1


# ---------------------------------------------------------------- Nädala uudised

NADALA_AKNAD = (7, 14, 30)  # päevi; pikem aken ainult siis, kui lühemas on alla NADALA_VAHIM valitud uudise
NADALA_VAHIM = 3
NADALA_RIDU = 6  # ridu pealoo kõrval; ülejäänu on uudiste lehel


def nadala_uudised(A, tana):
    """(akna päevad, pealugu, muud read uuemast vanemani). Valik: suur uudis, siis lugeja otsust puudutav teema (töö, kasutus,
    oskused), siis Eesti, siis uuem. Loend ise on ajajärjekorras."""
    for paevi in NADALA_AKNAD:
        U = [u for u in A["uudised"] if 0 <= (tana - datetime.date.fromisoformat(u["kuupaev"])).days < paevi]
        if len(U) >= NADALA_VAHIM:
            break
    if not U:
        return paevi, None, []

    def kaal(u):
        return bool(u.get("suur")), kysimus_uudisele(u) in ("too", "kasutus", "suund"), u.get("piirkond") == "EE", u["kuupaev"]
    U = sorted(U, key=kaal, reverse=True)
    muud = sorted(U[1:NADALA_RIDU + 1], key=lambda u: (u["kuupaev"], u.get("piirkond") == "EE"), reverse=True)
    return paevi, U[0], muud


def otsuse_link(u):
    """Leht, kus uudise teemat selgitatakse, või tühi. Riigi teade tööjõuvajaduse kohta (Töötukassa baromeeter) aitab otsustada,
    kuhu liikuda, mitte reeglite kohta."""
    kid = kysimus_uudisele(u)
    if kid == "reeglid" and re.search(r"baromeeter|tööjõuvajadus|tööjõupuudus", pealkirja_tekst(u), re.I):
        kid = "liikuda"
    k = next((k for k in SISULEHED if k[0] == kid), None)
    return f' · <a href="{k[1]}">{e(k[2])}</a>' if k else ""


# Arv pealkirjas: protsent, rahasumma või hulk. Välja jäävad aastad („2026. aastal“, „2022–2025“), järgarvud („10. koht“),
# vanused ja liitsõnad („25-aastaste“).
_ARV = r"\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+(?:,\d+)?"
SUUR_ARV = re.compile(rf"(?<![\d,.–\w-])({_ARV})(?:\s?%| (?:miljon|miljard)\w*(?: euro\w*)?)?(?![\d–\w-]|,\d|\.(?=\s?[a-zõäöü\d]))")


def pealkirja_arv(t):
    """(enne, arv, pärast) või None. Eestis mõõdetud protsent enne muud protsenti, protsent enne hulka; muidu esimene arv."""
    leiud = [m for m in SUUR_ARV.finditer(t) if not re.fullmatch(r"(19|20)\d\d", m[0])]
    if not leiud:
        return None
    protsendid = [m for m in leiud if m[0].endswith("%")]
    eesti = [m for m in protsendid if re.search(r"\bEestis\s$", t[:m.start()])]
    m = (eesti or protsendid or leiud)[0]
    return t[:m.start()], m[0], t[m.end():]


def nadal_jaotis(A, tana):
    paevi, lugu, muud = nadala_uudised(A, tana)
    if not lugu:
        return ""
    lang = "" if lugu.get("pealkiri_et") or lugu.get("piirkond") == "EE" else ' lang="en"'
    t = pealkirja_tekst(lugu)
    osad = pealkirja_arv(t)
    pealkiri = f'{e(osad[0])}<b class="juht-arv">{e(osad[1])}</b>{e(osad[2])}' if osad else e(t)
    lugu_ = (f'<div class="juht"><h2 id="h-nadal"><span class="q">Mis juhtus viimase {paevi} päeva jooksul?</span>'
             f'<span class="juht-p"{lang}>{pealkiri}</span></h2>{uudise_kokkuvote(lugu)}'
             f'<p class="allikas"><time datetime="{lugu["kuupaev"]}">{kp(lugu["kuupaev"])}</time> · '
             f'<a href="{e(lugu["url"])}">{e(lugu.get("allikas", ""))}</a>{algallika_link(lugu)}{otsuse_link(lugu)}</p></div>')
    read = "".join(uudise_rida(u, tana=tana, lisa=otsuse_link(u)) for u in muud)
    return (f'<section class="jaotis nadal" id="nadal" aria-labelledby="h-nadal"><div class="nadal-kaks">{lugu_}<div>'
            + (f'<div class="uus uudised"><ul>{read}</ul></div>' if read else "")
            + '<p class="viide"><a href="uudised.html">Kõik uudised</a></p></div></div></section>')


# ---------------------------------------------------------------- Oma ameti ülesanded

def ylesanded():
    """ILO hinnang 8 ameti ülesannete kaupa (sait2/ulesanded.json): lühendatud tõlge, algtekst ja hinnang ühes failis."""
    D = json.loads((SIIN / "ulesanded.json").read_text(encoding="utf-8"))
    for a in D["ametid"]:
        if len(a["ulesanded"]) < 5 or any(not 0 <= y["hinnang"] <= 1 or not y["et"] or not y["en"] for y in a["ulesanded"]):
            raise AndmeViga(f"ulesanded.json: ameti {a['kood']} ülesanded on puudulikud")
    return D


def _hinnang(x):
    return str(Decimal(str(x)).quantize(Decimal("0.01"), ROUND_HALF_UP)).replace(".", ",")


def ylesannete_jaotis(D):
    nupud = "".join(f'<button type="button" data-amet="{a["kood"]}" aria-pressed="{"true" if i == 0 else "false"}">{e(a["nimi"])}</button>'
                    for i, a in enumerate(D["ametid"]))
    loendid = "".join(
        f'<div class="yl-amet{" on" if i == 0 else ""}" data-amet="{a["kood"]}"><h3>{e(a["nimi"])}</h3><ul class="yl">'
        + "".join(f'<li data-h="{y["hinnang"]}"><span class="yl-m" aria-hidden="true"></span><span class="yl-n">{e(y["et"])}</span>'
                  f'<span class="yl-t" aria-hidden="true"><i></i></span><span class="yl-v">{_hinnang(y["hinnang"])}</span></li>'
                  for y in a["ulesanded"])
        + f'</ul><p class="yl-kaart"><a href="too.html#amet-{a["kood"]}">Selle ameti kaart: mida õppida, mis toimub, kuhu liikuda</a></p></div>'
        for i, a in enumerate(D["ametid"]))
    sisu = (f'<p class="yl-sis">Vali amet ja märgi kolm ülesannet, millest saab tehisaru sinu arvates kõige rohkem ära teha. '
            f'Siis võrdle oma valikut ILO hinnanguga: 0 tähendab, et generatiivne tehisaru ei saa ülesannet teha, ja 1, et saab teha täielikult.</p>'
            f'<div class="yl-ametid" role="group" aria-label="Amet" hidden>{nupud}</div>'
            f'<div class="yl-juht" hidden><p id="yl-seis" aria-live="polite"></p><button type="button" id="yl-nupp">Võrdle</button></div>'
            f'{loendid}<div id="yl-tulemus"></div>'
            f'<p class="yl-muu">Sinu ametit siin ei ole? <a href="too.html#minu-amet">Otsi see ametite kaardilt</a>.</p>')
    allikas = (f'<p class="allikas">Allikas: ILO töödokument 140 (<a href="{e(D["doi"])}">Gmyrek jt, 2025</a>), '
               f'<a href="{e(D["url"])}">hinnangud ülesannete kaupa</a>, <a href="https://creativecommons.org/licenses/by/4.0/deed.et">{e(D["litsents"])}</a>. '
               'Ülesanded on seire lühendanud ja tõlkinud ILO autoriõigusega kaitstud teosest. ILO ei ole tõlget koostanud, üle vaadanud ega '
               'heaks kiitnud, see ei ole ILO ametlik tõlge ja ILO ei vastuta selle sisu ega täpsuse eest. Tõlke eest vastutab ainult seire.</p>')
    return (jaotis("ulesanded", "Mida tehisaru sinu tööst teha saab?",
                   'ILO hinnangul saab tehisaru <b>tarkvara testimisest teha palju</b>, klassis korra hoidmisest vähe', sisu,
                   ei_naita="Seda, kas töö kaob. Hinnang ütleb, mida generatiivne tehisaru võiks ülesandes teha, mitte seda, kas seda nii "
                            "kasutatakse. Hinnangud andsid 2025. aastal keelemudelid ja eksperdid, seega võib tegelik võimekus olla juba suurem.")
            .removesuffix("</section>") + allikas + "</section>")


# ---------------------------------------------------------------- Mudelite ajajoon

def _tundi(minuteid):
    return minuteid / 60


def mudeli_lause(m, K):
    """Rida mudeli all: mitu korda pikem või mitu tööpäeva; arvutatud, mitte käsitsi."""
    e0 = K["esimene"]
    if m["nimi"] == e0["nimi"]:
        return f'Sellest ajast on pikkus kahekordistunud umbes iga {pr(K["kuid"], 0)} kuu järel.'
    if m["min"] >= 480:
        paevi = f'Umbes {pr(m["min"] / 480, 1)} tööpäeva.'
        return paevi + (" Nii pikkade ülesannete mõõtmist peab METR ise ebakindlaks." if m["min"] > K["ebakindel"] else "")
    korda = round(m["min"] / e0["min"])
    return f'Umbes {korda} korda pikem kui mudelil {e0["nimi"]}.' if korda > 1 else f'Umbes sama pikk kui mudelil {e0["nimi"]}.'


def mudelite_jaotis(A, N):
    K = N["metr-kahekordistub"].lisa["K"]
    M = A["mudelite_voimekus"]["metr"]
    read = [[m["nimi"], kp(m["ilmus"][:7]), round(_tundi(m["min"]), 3), mudelid.kestus(m["min"]).replace(" min", " minutit"), mudeli_lause(m, K)]
            for m in K["mud"]]
    e0, v = K["esimene"], K["viimane"]
    n, paevi = read[-1], max(1, math.ceil(_tundi(v["min"]) / 8))
    ruudud = "".join(f'<div class="mp-paev"><span>{p + 1}. päev</span>'
                     + "".join(f'<i><b style="width:{max(0, min(1, n[2] - p * 8 - h)) * 100:.0f}%"></b></i>' for h in range(8)) + "</div>"
                     for p in range(paevi))
    aastad = f'{e0["ilmus"][:4]}–{v["ilmus"][:4]}'
    sisu = (f'<p class="yl-sis">Mõõdetud on tarkvaraülesandeid. Aeg näitab, kui kaua kuluks sama ülesandega asjatundjal; '
            f'mudel lahendab selle pooltel kordadel. Iga ruut on üks töötund.</p>'
            f'<div class="mp"><div><p class="mp-v" id="mp-v">{e(n[3])}</p><p class="mp-k"><b id="mp-k">{e(n[0])}</b>, <span id="mp-a">{e(n[1])}</span></p>'
            f'<p class="mp-l" id="mp-l">{e(n[4])}</p></div>'
            f'<div><div id="mp-pilt" aria-hidden="true">{ruudud}</div>'
            f'<div class="mp-juht" hidden><button type="button" id="mp-n" data-algne="Mängi {aastad}">Mängi {aastad}</button>'
            f'<div><input type="range" id="mp-s" min="0" max="{len(read) - 1}" step="1" value="{len(read) - 1}" aria-label="Mudel ilmumise järjekorras">'
            f'<p class="mp-otsad"><span>{e(read[0][1])}</span><span>{e(n[1])}</span></p></div></div></div></div>'
            f'{_json_plokk("mp-andmed", read)}')
    alates = f' ja METR teatas {kp(M["ei_uuene_alates"])}, et lehte enam ei uuendata' if M.get("ei_uuene_alates") else ""
    allikas = (f'<p class="allikas">Allikas: <a href="{e(M["url"])}">{e(M["allikas"])}</a>, CC BY 4.0. Viimane mõõtmine lisati '
               f'{kp(M["viimane_mootmine_lisatud"])}{alates}. Vahemikud ja uuemad mudelid on lehel '
               f'<a href="kasutus.html#mudelid">„{kys("kasutus")[2]}“</a>.</p>')
    return (jaotis("ajajoon", "Kui pika tööga saab tehisaru ise hakkama?",
                   f'Aastatel {aastad} kasvas mudeli lahendatava ülesande pikkus <b>{round(e0["min"])} minutist {round(_tundi(v["min"]))} tunnini</b>', sisu,
                   ei_naita="Seda, kas mudel teeb sama töö ära sinu töökohal. Test koosneb tarkvaraülesannetest.")
            .removesuffix("</section>") + allikas + "</section>")


# ---------------------------------------------------------------- Neli liikuvat arvu

# Reegel: arv uueneb vähemalt kord kvartalis, sellel on varasem väärtus samast mõõdikust ja see aitab otsustada. Kasutuse
# arvud on küsimustes; sama arv ei ole lehel kaks korda.
LIIKUVAD = (("reg-tootud", "Töötuid Töötukassas arvel"), ("tootuse-maar", "Töötuse määr tööjõu-uuringu järgi"),
            ("vabad-kohad", "Vabu ametikohti"), ("uued-ettevotted", "Uusi ettevõtteid (ka FIE-d)"))


def liikuva_arvu_joon(enne, nyyd):
    """Kaks punkti ja joon; kõrgus on mõõdetud nullist, et väike muutus ei paistaks suurena. enne ja nyyd on (tekst, väärtus)."""
    mx = max(enne[1], nyyd[1]) or 1
    y0, y1 = (96 - 66 * x[1] / mx for x in (enne, nyyd))
    return (f'<svg viewBox="0 0 220 98" aria-hidden="true"><path class="la-ala" d="M6 96V{y0:.1f}L214 {y1:.1f}V96Z"/>'
            f'<path class="la-null" d="M0 96H220"/><path class="la-joon" d="M6 {y0:.1f}L214 {y1:.1f}"/>'
            f'<circle class="la-e" cx="6" cy="{y0:.1f}" r="4.5"/><circle class="la-n" cx="214" cy="{y1:.1f}" r="5.5"/>'
            f'<text class="la-et" x="0" y="{y0 - 12:.1f}">{e(enne[0])}</text><text x="220" y="{y1 - 12:.1f}" text-anchor="end">{e(nyyd[0])}</text></svg>')


def liikuvad_jaotis(N):
    out = []
    for i, nimi in LIIKUVAD:
        n = N[i]
        millal, tekst, v0 = eelmine(n)
        out.append(f'<li><h3><a href="{n.kodu}#{n.ankur}">{e(nimi)}</a></h3>{liikuva_arvu_joon((tekst, v0), (n.tekst, _arvuks(n.tekst)))}'
                   f'<p>{e(suur_algus(n.periood))}: <b>{e(n.tekst)}</b>, {e(millal)} {e(tekst)}</p><p class="allikas"><a href="{e(n.url)}">{e(n.allikas)}</a></p></li>')
    m, v = N["tootuse-maar"], N["vabad-kohad"]
    vrd = lambda n: (_arvuks(n.tekst) > eelmine(n)[2]) - (_arvuks(n.tekst) < eelmine(n)[2])  # noqa: E731
    vastus = (f'Töötuse määr on {({1: "kõrgem", -1: "madalam", 0: "sama"})[vrd(m)]} ja vabu ametikohti on '
              f'<b>{({1: "rohkem", -1: "vähem", 0: "sama palju"})[vrd(v)]}</b> kui aasta varem')
    if vrd(m) == 0:
        vastus = vastus.replace("on sama ja", "ei muutunud ja")
    return jaotis("liikuvad", "Mis arvud praegu liiguvad?", vastus, f'<ul class="la">{"".join(out)}</ul>',
                  ei_naita="Seda, kas üks muutus põhjustas teise. Töötukassa register ja tööjõu-uuring loendavad töötuid eri moodi, seepärast "
                            "võivad need liikuda eri suunas. Iga joon algab oma skaala nullist, seepärast jooni omavahel ei võrrelda.")


def leht(A, N, tana):
    paku, h1 = paku_jaotis(A, N, tana)
    return paku + nadal_jaotis(A, tana) + ylesannete_jaotis(ylesanded()) + mudelite_jaotis(A, N) + liikuvad_jaotis(N), h1
