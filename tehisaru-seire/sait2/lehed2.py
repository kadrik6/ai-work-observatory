"""Prototüübi lehed: avaleht „Täna“, viis küsimust ning „Uudised“ ja „Numbrid ja allikad“.

Iga küsimuse leht on sama malliga (andmesaidi ülesehitus, 11.12.2026):
  1. vastus (h1 numbriga, kuni 80 märki), kuni kaks lauset, üks allikarida;
  2. „Viimase 30 päeva jooksul“: uued uudised ja otsused sellel teemal ning see, kas statistika neid juba katab;
  3. 3–4 alamküsimust: küsimus, vastuse lause, üks joonis või number, „Mida see ei näita“, üksikasjad klõpsu taga;
  4. „Vaidlus“: kui asjatundjad vaidlevad, on vaidlus küsimus ja vastus tuleb Eesti andmetest (arvamus ei ole fakt).
Suur number on ainult oma kodulehel (register.Nr.kodu). Mujal on lause ja link.
"""
import datetime
import re
import sys
from pathlib import Path

SIIN = Path(__file__).resolve().parent
sys.path.insert(0, str(SIIN.parent / "sait"))
sys.path.insert(0, str(SIIN))

import joonised as J  # noqa: E402
import mudelid  # noqa: E402
from andmekiht import AndmeViga  # noqa: E402
from komponendid import e, kp, pr  # noqa: E402
from register import LIIGID, REPO, TT2109_URL, _csv, arv, mtekst, oskuste_kaart, tuhat, wef  # noqa: E402
import lae_logod  # noqa: E402
import json as _json  # noqa: E402

# Uudiste allikate logod: sama nimekiri mis praegusel saidil (sait/pilt/logod, laeb sait/lae_logod.py).
_LOGOD_FAIL = SIIN.parent / "sait" / "pilt" / "logod" / "logod.json"
LOGOD = _json.loads(_LOGOD_FAIL.read_text(encoding="utf-8")) if _LOGOD_FAIL.exists() else {}


def allikas_logoga(nimi, url):
    """Allika logo ja nimi. Kui logot pole, ainult nimi."""
    fail = lae_logod.logo_fail(LOGOD, url) if url else None
    img = (f'<img src="pilt/logod/{e(fail)}" alt="" width="16" height="16" loading="lazy">' if fail else "")
    return f'<span class="u-src">{img}{e(nimi)}</span>'

KYSIMUSED = [
    # id, fail, menüü (lühike küsimus), täis küsimus
    ("too", "too.html", "Kas töö kaob?", "Kas tehisaru võtab mu töö?"),
    ("kasutus", "kasutus.html", "Kuidas töö muutub?", "Kuidas tehisaru tööd muudab?"),
    ("suund", "suund.html", "Mida õppida?", "Mida õppida ja kuhu liikuda?"),
    ("suudab", "suudab.html", "Mida see suudab?", "Mida tehisaru suudab ja kas seda saab usaldada?"),
    ("reeglid", "reeglid.html", "Mida riik otsustab?", "Mida riik ja EL otsustavad?"),
]
ABI = [("uudised.html", "Uudised"), ("toolaud.html", "Töölaud"), ("numbrid.html", "Numbrid ja allikad")]
# Uudise teema → küsimus. „andmed“ (andmepoliitika, avaandmed) ei vasta ühelegi viiest küsimusest ja on ainult uudiste lehel.
TEEMA_KYS = {"koondamine": "too", "ai_too": "kasutus", "uuring": "kasutus", "riik": "reeglid", "strateegia": "reeglid",
             "ai_uldine": "suudab", "eksitav": "suudab"}
LIIK_SILT = {"uudis": "uudis", "arvamus": "arvamus", "uuring": "uuring", "aruanne": "aruanne", "eksitav": "eksitav väide"}
KUULA_URL = "https://www.tehisaruseire.ee/kuula-ja-vaata.html"
OMA_ETTEVOTE_URL = "https://www.tehisaruseire.ee/voimalus-oma-ettevote.html"
EESTIAI_KOKKUVOTE = "https://eesti.ai/sites/default/files/documents/2026-12/Eesti.ai%20projektide%20kokkuv%C3%B5te%2010.12.2026.pdf"
PIIR_HOIVE_PR = 5  # sama piir mis praegusel saidil (too_tahvel.PIIR_HOIVE_PR): väiksemat vahet Eesti kohta ei tõlgendata
H1_MAX = 80


def kys(i):
    return next(k for k in KYSIMUSED if k[0] == i)


# ---------------------------------------------------------------- komponendid

def pea(h1, lause, allikad, kysimus=""):
    """h1 ¦ kuni kaks lauset ¶ üks allikarida. h1 kuni 80 märki ja numbriga (Kadri 9.12.2026)."""
    puhas = re.sub(r"<[^>]+>", "", h1)
    if len(puhas) > H1_MAX:
        raise AndmeViga(f"h1 on {len(puhas)} märki (lubatud {H1_MAX}): {puhas}")
    if not re.search(r"\d", puhas):
        raise AndmeViga(f"h1-s pole numbrit: {puhas}")
    if len(re.findall(r"[.!?](?=\s+[A-ZÕÄÖÜŠŽ]|\s*$)", re.sub(r"<[^>]+>", "", lause))) > 2:
        raise AndmeViga(f"Pealkirja all on üle kahe lause: {lause}")
    q = f'<p class="kys">{e(kysimus)}</p>' if kysimus else ""
    all_ = "; ".join(f'<a href="{e(u)}">{e(t)}</a>' + (f" ({e(l)})" if l else "") for t, u, l in allikad)
    return f'<div class="pea">{q}<h1>{h1}</h1><p class="lead">{lause}</p><p class="allikas">Allikas: {all_}.</p></div>'


def nr_kast(n, fookus=False):
    """Number oma kodus: suur väärtus, mida mõõdeti, periood ja võrdlus, liik, allikas, uuenemine."""
    upd = kp(n.uuendatud) if len(n.uuendatud) > 4 else n.uuendatud
    return (f'<div class="nr{" f" if fookus else ""}" id="nr-{e(n.id)}" data-nr="{e(n.id)}">'
            f'<div class="arv">{e(n.tekst)}</div><p class="mis">{e(n.mis)}</p>'
            f'<p class="per">{e(n.periood)}{" · " + e(n.vordlus) if n.vordlus else ""}'
            f'<span class="liik {e(n.liik)}">{e(LIIGID[n.liik])}</span></p>'
            + (f'<p class="mrk">{e(n.margus)}</p>' if n.margus else "")
            + f'<p class="all"><a href="{e(n.url)}">{e(n.allikas)}</a> · uuendatud {e(upd)} · uueneb {e(n.sagedus)}</p></div>')


def viide(n, tekst):
    """Number teisel lehel: lause ja link koju, mitte uus kast."""
    return f'<a class="viide" href="{e(n.kodu)}#{e(n.ankur)}" data-viide="{e(n.id)}">{tekst}</a>'


def jaotis(id_, kysimus, vastus, sisu, ei_naita="", lisa="", lisa_pealkiri="Üksikasjad"):
    """Alamküsimus ja vastus, siis tõend. vastus on h2 (lause), kysimus väike rida selle kohal."""
    ei = f'<p class="ei"><b>Mida see ei näita.</b> {ei_naita}</p>' if ei_naita else ""
    det = f"<details><summary>{e(lisa_pealkiri)}</summary>{lisa}</details>" if lisa else ""
    return (f'<section class="jaotis" id="{e(id_)}" aria-labelledby="h-{e(id_)}">'
            f'<h2 id="h-{e(id_)}"><span class="q">{e(kysimus)}</span>{vastus}</h2>{sisu}{ei}{det}</section>')


def vaidlus(kusimus, kes, vastus):
    """Asjatundjad vaidlevad: vaidlus on küsimus, vastus on Eesti number. Arvamuse sisu on lehel „Kuula ja vaata“."""
    return (f'<div class="vaidlus"><p><span class="m">Vaidlus</span><b>{e(kusimus)}</b> {kes} '
            f'<a href="{KUULA_URL}">Saated lehel „Kuula ja vaata“</a></p><p>{vastus}</p></div>')


def figuur(pealkiri, alam, joonis, allikad):
    all_ = "; ".join(f'<a href="{e(u)}">{e(t)}</a>' + (f" ({e(l)})" if l else "") for t, u, l in allikad)
    return (f'<figure><figcaption><span class="gt">{e(pealkiri)}</span><span class="gs">{e(alam)}</span></figcaption>'
            f'{joonis}<p class="allikas">Allikas: {all_}.</p></figure>')


# Õppimise ja oskuste uudised lähevad küsimuse „Mida õppida?“ alla (teemaväljas sellist teemat pole).
TOO = re.compile(r"koonda|layoff|lay off|job cuts|cuts? \d+ ?%? ?(of )?jobs|hõive|töötu|unemploy", re.I)
OPPE = re.compile(r"oskus|koolitu|ümberõpp|õppi|õpe\b|haridus|ülikool|skill|training|upskill|reskill|course|educat|learn|curricul", re.I)
VARSKE_H = 48  # „värske“ märk: uudis on viimase 48 tunni seest (ehituse päeva järgi)


def kysimus_uudisele(u):
    """Mis küsimuse alla uudis käib. Koondamine ja riik jäävad oma kohale; muu õppimise teema läheb „Mida õppida?“ alla."""
    k = TEEMA_KYS.get(u.get("teema"))
    tekst = f'{u.get("pealkiri", "")} {u.get("pealkiri_et", "")}'
    if k in (None, "kasutus", "suudab") and TOO.search(tekst):
        return "too"
    if k in (None, "kasutus", "suudab") and OPPE.search(tekst):
        return "suund"
    return k


def varske(u, tana):
    return (tana - datetime.date.fromisoformat(u["kuupaev"])).days * 24 < VARSKE_H


def uudised_kysimusele(A, kid, tana, paevi=30, n=5):
    piir = (tana - datetime.timedelta(days=paevi)).isoformat()
    U = [u for u in A["uudised"] if kysimus_uudisele(u) == kid and u["kuupaev"] >= piir]
    U.sort(key=lambda u: (u["kuupaev"], bool(u.get("suur"))), reverse=True)
    return U[:n], len(U)


def uudise_rida(u, kysimusega=False, tana=None):
    """Üks uudis. Silt ainult siis, kui see pole tavaline uudis (arvamus, uuring, aruanne, eksitav väide).
    Värske (viimased 48 h) saab uudisvärvi täpi; võõrkeelne pealkiri saab lang-märke."""
    pk = u.get("pealkiri_et") or u["pealkiri"]
    lang = "" if u.get("pealkiri_et") or u.get("piirkond") == "EE" else ' lang="en"'
    liik = u.get("liik", "uudis")
    silt = "" if liik == "uudis" else f'<span class="silt {e(liik)}">{e(LIIK_SILT.get(liik, liik))}</span>'
    v = tana is not None and varske(u, tana)
    k = ""
    kid = kysimus_uudisele(u)
    if kysimusega and kid:
        kk = kys(kid)
        k = f' · <a href="{kk[1]}">{e(kk[2])}</a>'
    return (f'<li{" class=varske" if v else ""}><time datetime="{u["kuupaev"]}">{kp(u["kuupaev"])}</time><span>'
            + ('<span class="tapp" title="viimase 48 tunni uudis" aria-label="värske"></span>' if v else "")
            + f'<a href="{e(u["url"])}"{lang}>{e(pk)}</a>{silt}'
            f'<small class="u-rida">{allikas_logoga(u.get("allikas", ""), u.get("url", ""))}{k}</small></span></li>')


def uus_plokk(A, kid, tana, katvus="", lisa_read=()):
    """„Viimase 30 päeva jooksul“: teema uudised ja otsused; katvus = kas statistika neid juba katab."""
    U, kokku = uudised_kysimusele(A, kid, tana)
    read = list(lisa_read) + [(u["kuupaev"], uudise_rida(u, tana=tana)) for u in U]
    read.sort(key=lambda r: r[0], reverse=True)
    if not read:
        sisu = '<p class="katvus">Selle teema kohta pole viimase 30 päeva jooksul uudiseid ega otsuseid.</p>'
    else:
        sisu = f'<ul>{"".join(r[1] for r in read)}</ul>'
    rohkem = f' <a href="uudised.html#{kid}">Kõik selle teema uudised →</a>' if kokku > len(U) else ""
    kat = f'<p class="katvus">{katvus}{rohkem}</p>' if katvus or rohkem else ""
    return f'<section class="uus" aria-labelledby="h-uus"><h2 id="h-uus"><span class="uv-mark" aria-hidden="true"></span>Uudised ja otsused, viimased 30 päeva</h2>{sisu}{kat}</section>'


def otsuse_rida(o):
    return (o["kuupaev"], f'<li><time datetime="{o["kuupaev"]}">{kp(o["kuupaev"])}</time><span><a href="{e(o["url"])}">'
                          f'{e(o["nimi"])}</a><span class="silt otsus">otsus</span></span></li>')


# ---------------------------------------------------------------- WEF Future of Jobs 2027 (Eesti profiil)

WEF_EI = ("Kas see juhtub. Need on ootused aastaks 2032, mitte mõõtmine. Eesti osa põhineb vähemalt 20 vastusel "
          "vähemalt 500 töötajaga ettevõtetelt, kes Eestis tegutsevad; paljud neist on rahvusvahelised. "
          "Väiksemate ettevõtete ootusi see ei kirjelda.")


def wef_allikas(W, lk=True):
    return [(f"WEF, Future of Jobs Report 2027" + (f", lk {W['eesti']['lk']}" if lk else ""), W["pdf"], kp(W["avaldatud"]))]


def wef_vordlus(W):
    """Eesti ja maailma võrdlus ühes tabelis (ainult siin, klõpsu taga)."""
    we, wm = W["eesti"], W["maailm"]
    read = [("Ootab oma valdkonnas töötajate arvu kasvu", we["kasvu_ootab_pr"], wm["kasvu_ootab_pr"], "%"),
            ("Peab tööjõu piirangut oluliseks", we["inimkapitali_piirang_pr"], wm["inimkapitali_piirang_pr"], "%"),
            ("Ametitest muutub struktuurselt", we["struktuurne_muutus_pr"], wm["struktuurne_muutus_pr"], "%"),
            ("Põhioskustest muutub", we["oskuste_muutus_pr"], wm["oskuste_muutus_pr"], "%"),
            ("Saab tehisarust kasu eelkõige automatiseerides", we["automatiseerib_pr"], wm["automatiseerib_pr"], "%"),
            ("Kasvatab väljasttellimist", we["valjasttellimine_pr"], wm["valjasttellimine_pr"], "%"),
            ("Vajab koolitust (töötajat 100-st)", 100 - we["koolitus_100"]["ei_vaja"], 100 - wm["koolitus_100"]["ei_vaja"], ""),
            ("Jääb koolituseta (töötajat 100-st)", we["koolitus_100"]["jaab_ilma"], wm["koolitus_100"]["jaab_ilma"], "")]
    rows = "".join(f'<tr><td>{e(n)}</td><td class="v">{a}{u}</td><td class="v">{b}{u}</td></tr>' for n, a, b, u in read)
    return (f'<div class="tbl"><table><thead><tr><th>Suurettevõtete ootus aastaks 2032</th><th class="v">Eesti</th>'
            f'<th class="v">Maailm</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p>Maailmas ootavad {wm["vastajaid"]} suurettevõtet 55 riigist, et aastaks 2032 tekib {wm["loodavad_mln"]} miljonit '
            f'ja kaob {wm["kaovad_mln"]} miljonit töökohta. Tehisaru loob nende hinnangul umbes {wm["tehisaru_loob_mln"]} ja kaotab '
            f'{wm["tehisaru_kaotab_mln"]} miljonit. Kõige rohkem kahanevad kontori- ja klienditööd, aga ka veebiarendajate '
            f'({mtekst(wm["veebiarendajad_pr"])}) ja tarkvaratestijate ({mtekst(wm["tarkvaratestijad_pr"])}) töökohad.</p>'
            f'<p>WEF ise märgib, et seni mõõdetud mõju on segane: Taani registriandmetes ei leitud mõju palgale ega töötundidele '
            f'ja USA-s ei ole tehisarule kõige avatumates ametites töötus süstemaatiliselt tõusnud.</p>'
            f'<p class="allikas">Allikas: <a href="{e(W["url"])}">WEF, Future of Jobs Report 2027</a> ({kp(W["avaldatud"])}), '
            f'Eesti profiil lk {W["eesti"]["lk"]}. Küsitlus {W["kusitlus"]}.</p>')


# ---------------------------------------------------------------- Kas töö kaob?

def too(A, N, tana):
    h, it, reg, une, vab, ko = (N[i] for i in ("hoive-avatud", "ikt-spetsialistid", "reg-tootud", "tootuse-maar", "vabad-kohad", "koondamisteated"))
    L = h.lisa
    sama = abs(L["av"]) < PIIR_HOIVE_PR
    h1 = (f'Tehisarule avatud ametites töötab <b>{h.tekst} inimest</b>, '
          + (f"sama palju kui {L['a0']}. aastal" if sama else f"{mtekst(L['av'])} võrreldes {L['a0']}. aastaga"))
    lause = (f'Avatud amet tähendab, et ILO hinnangul saab tehisaru teha osa selle ülesandeid; neis töötab {pr(L["osa"], 0)}% hõivatutest. '
             f'Statistika lõpeb {L["a1"]}. aastaga, selle aasta {ko.tekst} koondamisteadet ei ole selles veel sees.')
    out = [pea(h1, lause, [("Eurostat, lfsa_egai2d", h.url, f"uuendatud {kp(h.uuendatud)}"),
                           ("ILO 2025", "https://webapps.ilo.org/static/english/intserv/working-papers/wp140/index.html", "")],
               kys("too")[3])]
    J_ = ko.lisa["juhtumid"]
    out.append(uus_plokk(A, "too", tana,
                         katvus=f'Tööjõu-uuringu viimane aasta on {L["a1"]}; aastanumbrid ilmuvad veebruaris. '
                                f'Registreeritud töötute arv ja vabad ametikohad on värskemad ning neid näitab jaotis „Kas töötuid on rohkem?“.'))

    # 1. Hõive avatud ja teistes ametites
    a0, a1 = L["a0"], L["a1"]
    rida = [("Avatud ametid", L["av"], "ILO aste 1–4"), ("Teised ametid", L["mu"], "tehisaru ei puuduta või puudutab vähe")]
    vahe = abs(L["av"] - L["mu"])
    vastus = (f'Hõive muutus {L["a0"]}–{L["a1"]} avatud ametites <b>{mtekst(L["av"], 1)}</b> ja teistes {mtekst(L["mu"], 1)}. '
              + ("Vahe jääb valimivea piiri sisse." if vahe < PIIR_HOIVE_PR else "Vahe on suurem kui valimivea piir."))
    out.append(jaotis("hoive", "Kas avatud ametites on tööd vähem?", vastus,
                      f'<div class="kaks">{figuur(f"Hõivatute arvu muutus {a0}–{a1}, %", "Eesti, 15–74-aastased hõivatud. ChatGPT tuli 2022. aasta lõpus.", J.muutus(rida, -6, 6, "Hõive muutus avatud ja teistes ametites", fookus=0), [("Eurostat, lfsa_egai2d", h.url, ""), ("ILO 2025", "https://webapps.ilo.org/static/english/intserv/working-papers/wp140/index.html", "")])}'
                      f'<div>{nr_kast(h, True)}</div></div>',
                      ei_naita="Põhjust. Eesti majandus oli 2023–2024 langusel ja see mõjutas harusid eri moodi. Avatus ütleb, mida tehisaru suudab teha, mitte seda, kas töö kaob.",
                      lisa=f'<p>Kõige avatumates ametites (aste 3–4) töötab {pr(L["korge"], 0)}% hõivatutest. Ameti avatus on ILO hinnang ülesannete kaupa '
                           f'Poola ametiklassifikaatori järgi; Eesti ametite sisu võib erineda. Alla {PIIR_HOIVE_PR}% vahet seire Eesti kohta ei tõlgenda, '
                           f'sest tööjõu-uuring on valim ja Statistikaamet ametirühmade usalduspiire selles tabelis ei avalda.</p>'))

    # 2. Töötus ja vabad kohad
    rr = reg.lisa["rida"]
    out.append(jaotis("tootus", "Kas töötuid on rohkem?",
                      f'Registreeritud töötuid oli {reg.periood.lower()} <b>{reg.tekst}</b>, aasta varem {arv(next(n for k, n in rr if k == rr[-13][0]))}. Töötuse määr oli {une.tekst}.',
                      f'<div class="kaks">{figuur("Registreeritud töötud kuu lõpus", f"{kp(rr[0][0])} – {kp(rr[-1][0])}", J.joon(rr, f"Registreeritud töötuid {reg.tekst}, aasta varem vähem/rohkem", x_silt=kp, y_silt=arv), [(reg.allikas, reg.url, "")])}'
                      f'<div>{nr_kast(reg, True)}{nr_kast(une)}{nr_kast(vab)}</div></div>',
                      ei_naita="Seda, kas keegi kaotas töö tehisaru tõttu. Töötus sõltub kogu majandusest."))

    # 3. Koondamised
    kr = [f'<li><b>{e(j["ettevote"])}</b> · {e(j.get("sektor", ""))}<small>{kp(j["kuupaev"])} · '
          f'{e(j.get("arv_tekst") or (arv(j["arv_eestis"]) if j.get("arv_eestis") else ""))} · <a href="{e(j["url"])}">{e(j.get("kes_utles", "allikas"))}</a></small></li>'
          for j in sorted(J_, key=lambda j: j["kuupaev"], reverse=True)]
    rows = "".join(kr[:12]) + (f'<li class="lisa"><details><summary>Näita kõiki ({len(kr)})</summary><ul class="loend">{"".join(kr[12:])}</ul></details></li>' if len(kr) > 12 else "")
    out.append(jaotis("koondamised", "Kes koondab?",
                      f'Meedias teatati {tana.year}. aastal <b>{ko.tekst} Eesti koondamisest</b>. Statistikas need veel ei ole.',
                      f'<div class="kaks"><ul class="loend">{rows}</ul><div>{nr_kast(ko)}</div></div>',
                      ei_naita="Koondamise põhjust. Ettevõtted ei ütle tehisaru rolli usaldusväärselt, seepärast seire seda ei loe ega näita."))

    # 4. Suurettevõtete ootused (WEF)
    W = wef()
    we = W["eesti"]
    rr_ = [(a["nimi"], a["neto"], "") for a in sorted(we["ametid"], key=lambda a: -a["neto"])]
    kl = {int(r["aasta"]): float(r["tuhat"]) for r in _csv("ee-hoive-ametid-aastad.csv") if r["isco"] == "OC42"}
    kl_y = max(kl)
    kt = next(a for a in we["ametid"] if a["en"] == "Customer service workers")
    out.append(jaotis("tooandjad", "Mida suurettevõtted Eestis ootavad?",
                      f'Eestis tegutsevatest suurettevõtetest ootab oma valdkonnas töötajate arvu kasvu aastaks 2032 <b>{we["kasvu_ootab_pr"]}%</b>. '
                      f'Klienditeenindajaid ootavad nad {abs(kt["neto"])}% vähem.',
                      f'<div class="kaks">{figuur("Oodatav töökohtade netomuutus 2027–2032, %", "Eestis tegutsevad suurettevõtted; ametid, mida nad kõige sagedamini nimetasid", J.muutus(rr_, -30, 40, "Ametite oodatav netomuutus Eestis", k=0, fookus=len(rr_) - 1), wef_allikas(W))}'
                      f'<div>{nr_kast(N["wef-ee-kasv"], True)}'
                      f'<p class="viide">Statistika seni: klienditeenindajaid (ISCO 42) oli Eestis 2022. aastal {pr(kl[2022])}, 2023. aastal {pr(kl[2023])} '
                      f'ja {kl_y}. aastal {pr(kl[kl_y])} tuhat (<a href="{e(TT2109_URL)}">Statistikaamet, TT2109</a>). '
                      f'Nii väikese rühma aastamuutusi tööjõu-uuring täpselt ei mõõda, seepärast seire suunda ei tõlgenda.</p></div></div>',
                      ei_naita=WEF_EI + " Statistikaameti klienditeenindajate rühm ei ole täpselt sama mis WEF-i „customer service workers“.",
                      lisa=wef_vordlus(W), lisa_pealkiri="Võrdlus maailmaga"))

    # 5. IT ja algajad
    ir = [(str(y), v * 1000) for y, v in it.lisa["rida"] if y >= 2022]
    out.append(jaotis("it", "Kas programmeerijaid jääb vähemaks?",
                      f'IKT tippspetsialiste oli {it.periood}. aastal <b>{it.tekst}</b>, 2022. aastal {tuhat(dict(it.lisa["rida"])[2022])}. Muutus jääb valimivea piiri sisse.',
                      f'<div class="kaks">{figuur("IKT tippspetsialistid Eestis", "Hõivatud, 2022–" + it.periood, J.joon(ir, "IKT tippspetsialistide arv 2022–2025", y_silt=arv), [(it.allikas, it.url, "")])}'
                      f'<div>{nr_kast(it)}</div></div>'
                      + vaidlus("Kas programmeerijaid tuleb juurde või jääb vähemaks?",
                                "Lex Fridmani saadetes 2025–2026 ütlesid Jensen Huang, Sundar Pichai ja DHH (2026), et juurde; Nathan Lambert ja Daniel Kokotajlo, et ei kasva. DHH muutis 13 kuuga meelt.",
                                f"Eesti andmed: {it.tekst} IKT tippspetsialisti {it.periood}. aastal; 2022. aastaga võrreldes {it.vordlus.split('muutus ')[-1]}. Suunda veel ei ole."),
                      ei_naita=("Noorte ja algajate eraldi arvu: tööjõu-uuringu valim on selle ametirühma vanuserühmade jaoks väike. "
                                "OSKA avaldas 10.12.2026 IKT-hõive ülevaate, kus on ka alla 25-aastased "
                                '(<a href="https://oska.kutsekoda.ee/ikt-spetsialistide-hoive-valjaspool-ikt-sektorit-veidi-kasvab/">OSKA</a>); '
                                "seire pole selle numbreid veel algallikast kontrollinud.")))
    return "".join(out), h1


# ---------------------------------------------------------------- Kuidas töö muutub?

VANUS = {"Y16_24": "16–24", "Y25_34": "25–34", "Y35_44": "35–44", "Y45_54": "45–54", "Y55_64": "55–64", "Y65_74": "65–74"}
ALAD = {"K": "Finants ja kindlustus", "ICT": "Info ja side (IKT)", "N": "Haldus- ja abitegevused", "J": "Kirjastamine, ringhääling",
        "M": "Kutse-, teadus- ja tehnikaalane", "I": "Majutus ja toitlustus", "O": "Avalik haldus"}


def kasutus(A, N, tana):
    t, k, ikt, ett, gh = (N[i] for i in ("tooalane-kasutus", "kasutus-koik", "ikt-tool", "ettevotted", "github-agendid"))
    rida = dict(t.lisa["rida"])
    y1 = max(rida)
    h1 = f'Tööl kasutab tehisaru <b>{pr(rida[y1], 0)}% Eesti hõivatutest</b>, aasta varem {pr(rida[y1 - 1], 0)}%'
    lause = (f'IKT-spetsialistidest kasutas tehisaru tööl {ikt.tekst} ja teistest {pr(ikt.lisa["muu"], 0)}% ({ikt.periood}). '
             f'Ettevõtetest kasutab tehisaru {pr(ett.vaartus, 0)}%.')
    out = [pea(h1, lause, [(t.allikas, t.url, f"uuendatud {kp(t.uuendatud)}")], kys("kasutus")[3])]
    out.append(uus_plokk(A, "kasutus", tana, katvus=f'Järgmine Statistikaameti aastanumber tuleb {y1 + 1}. aasta septembris.'))

    out.append(jaotis("tool", "Kui paljud kasutavad tehisaru tööl?",
                      f'Aastaga kasvas tööl kasutajate osa <b>{pr(rida[y1 - 1], 0)}%-lt {pr(rida[y1], 0)}%-le</b>.',
                      f'<div class="kaks">{figuur("Kasutas tööl tehisaru, % hõivatutest", "Eesti, 16–74-aastased hõivatud, II kvartal", J.ribad([(str(y), v, "") for y, v in sorted(rida.items())], 100, f"{y1 - 1}: {pr(rida[y1 - 1])}%, {y1}: {pr(rida[y1])}%", k=1, fookus=len(rida) - 1), [(t.allikas, t.url, "")])}'
                      f'<div>{nr_kast(t, True)}</div></div>',
                      ei_naita="Kui palju ja milleks inimene tehisaru kasutab. Üks kord kolme kuu jooksul loeb sama palju kui iga päev."))

    v = k.lisa["vanus"]
    out.append(jaotis("kes", "Kes kasutab ja kes jääb kõrvale?",
                      f'Noortest kasutab tehisaru <b>{pr(v["Y16_24"], 0)}%</b>, 65–74-aastastest {pr(v["Y65_74"], 0)}%.',
                      f'<div class="kaks">{figuur("Kasutas tehisaru, % vanuserühmast", f"Eesti, {k.periood}, igasugune kasutus", J.ribad([(VANUS[r], x, "") for r, x in v.items()], 100, "Kasutus vanuserühmiti", fookus=0), [(k.allikas, k.url, "")])}'
                      f'<div>{nr_kast(k)}</div></div>',
                      ei_naita="Miks vanemad kasutavad vähem. Mittekasutamise põhjused on lehel „Mida see suudab?“."))

    alad = sorted(((ALAD[a], x) for a, x in ett.lisa["alad"].items() if a in ALAD), key=lambda r: -r[1])
    out.append(jaotis("ettevotted", "Kas ettevõtted kasutavad?",
                      f'Vähemalt 10 hõivatuga ettevõtetest kasutas tehisaru <b>{ett.tekst}</b>; kõige rohkem finants- ja IKT-ettevõtted.',
                      f'<div class="kaks">{figuur("Kasutas tehisaru, % ettevõtetest", f"Eesti, {ett.periood}, tegevusala järgi (valik)", J.ribad([(n, x, "") for n, x in alad] + [("Kõik ettevõtted", ett.vaartus, "")], 100, "Ettevõtete kasutus tegevusalati", fookus=len(alad)), [(ett.allikas, ett.url, "")])}'
                      f'<div>{nr_kast(ett)}</div></div>',
                      ei_naita="Kas kasutus on tootmises või katsetuses. Küsitlus loeb igasuguse kasutuse."))

    W = wef()
    we = W["eesti"]
    wa = N["wef-ee-automatiseerib"]
    strat = "".join(f"<li>{e(x)}</li>" for x in we["strateegiad"])
    out.append(jaotis("tooandjad", "Kuidas tööandjad tehisaru kasutada kavatsevad?",
                      f'Eestis tegutsevatest suurettevõtetest kavatseb tehisarust kasu saada eelkõige olemasolevaid ülesandeid automatiseerides <b>{wa.tekst}</b>.',
                      f'<div class="kaks"><div>{nr_kast(wa, True)}</div><div>'
                      f'<p>Töötajate kohta plaanivad nad kõige sagedamini:</p><ol class="loend">{strat}</ol>'
                      f'<p>Väljasttellimist kavatseb suurendada {we["valjasttellimine_pr"]}%, mis on 55 riigi kõrgeim osa.</p>'
                      f'<p class="allikas">Allikas: <a href="{e(W["pdf"])}">WEF, Future of Jobs Report 2027</a>, lk {we["lk"]} ja 5. peatükk.</p>'
                      f'<p>Väiksemate ettevõtete huvi näitab EIS-i tehisaru kasutuselevõtu toetus: 20 000 eurot projektile, eelarve 2 miljonit eurot, '
                      f'Taotlemine suleti 24.08.2026 samal päeval kell 16. Taotlusi tuli 223 ja toetuse sai 100 projekti.</p>'
                      f'<p class="allikas">Allikas: <a href="https://eis.ee/teenused/tehisaru-toetus/">EIS</a>; '
                      f'<a href="{EESTIAI_KOKKUVOTE}">Eesti.ai projektide kokkuvõte, 10.12.2026</a>.</p>'
                      f'</div></div>',
                      ei_naita=("Mis juhtub töötajatega. Automatiseerimine võib tähendada vähem tööd või teisi ülesandeid, küsitlus seda ei erista. "
                                "EIS-i toetus nõuab ettevõttelt prototüüpi ja mõõdetud mõju, töötajate koolitust see ei nõua."),
                      lisa=f'<p>Maailma võrdlus on lehel <a href="too.html#tooandjad">„Kas töö kaob?“</a>.</p>', lisa_pealkiri="Võrdlus maailmaga"))

    out.append(jaotis("it", "Mis muutub arendajate töös?",
                      f'IKT-spetsialistidest kasutas tehisaru tööl <b>{ikt.tekst}</b>. GitHubis alustas agent septembris {gh.tekst} koodimuudatustest.',
                      f'<div class="kaks"><div>{nr_kast(ikt, True)}</div><div>{nr_kast(gh)}</div></div>'
                      + vaidlus("Kui palju koodi tehisaru kirjutab ja kas töö läheb kiiremaks?",
                                "Sundar Pichai (Lex Fridman #471) eristab kahte asja: tehisaru kirjutatud koodi osa (Google'is umbes 30%) ja inseneritöö kiirenemist (umbes 10%).",
                                "Need on eri mõõdikud ja ettevõtte enda hinnangud. Seire näitab ainult GitHubi platvormi mõõtmist ja Eurostati küsitlust."),
                      ei_naita="Eesti arendajate eraldi numbrit. Eurostat avaldab IKT-spetsialistide kasutuse riigi kaupa; GitHubi number on kogu maailma kohta."))
    return "".join(out), h1


# ---------------------------------------------------------------- Mida õppida?

def _allikalink(K, a):
    nimi, url = K["allikad"][a]
    return f'<a href="{e(url)}">{e(nimi)}</a>' if url else e(nimi)


def kihid_html(K):
    """Kolm veergu: kõigile, sinu rollis, arendajale. Fookus esimesel kihil, sest see puudutab peaaegu kõiki."""
    veerud = []
    for i, kiht in enumerate(K["kihid"]):
        read = "".join(
            f'<li><b>{e(o["nimi"])}</b><span class="liik tm">{e(K["toend"][o["toend"]])}</span>'
            f'<small>{e(o["mis"])} {"; ".join(_allikalink(K, a) for a in o["allikad"])}</small></li>'
            for o in kiht["oskused"])
        veerud.append(f'<div class="kiht{" f" if i == 0 else ""}" id="kiht-{e(kiht["id"])}"><h3>{e(kiht["nimi"])}</h3>'
                      f'<p class="kellele">{e(kiht["kellele"])}</p><ul class="loend">{read}</ul></div>')
    return f'<div class="kihid">{"".join(veerud)}</div>'


def arendajale(A, O, K):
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
                   f'{kp(O["kuupaev"])}; {it["loetavaid"]} loetava tekstiga IT-kuulutust.</p>')
    def kes(u):
        return f'<a href="{e(u["url"])}">{e(u["kes"])}</a>' if u.get("url") else e(u["kes"])
    uu = "".join(f'<li><b>{kes(u)}</b>: {e(u["tulemus"])}<small>{e(u["valim"])}</small></li>' for u in K["uuringud_arendajad"])
    parem = f'<p>Mida arendajate uuringud näitavad:</p><ul class="loend">{uu}</ul>'
    return jaotis("arendajale", "Mis muutub arendaja oskustes?",
                  'Kui kood tekib kiiremini, saab kitsaskohaks <b>ülevaatus ja testimine</b>; SQL ja Python on kuulutustes endiselt sagedased.',
                  f'<div class="kaks"><div>{vasak}</div><div>{parem}</div></div>'
                  f'<p class="viide">Arendajate tehisaru kasutus on lehel <a href="kasutus.html#it">„Kuidas töö muutub?“</a>, '
                  f'töövahendite üksikasjad <a href="toolaud.html">Töölaual</a>.</p>',
                  ei_naita="Eesti arendajate tootlikkust. Eestis ei ole katset tehtud; uuringud on USA ja rahvusvaheliste ettevõtete kohta. "
                           "Kuulutuste loendus otsib märksõnu ega tea, kas oskus on nõue või eelis.")


def oppida(K):
    """Ainult avalikud ja tasuta võimalused; seire ei hinda koolituste kvaliteeti."""
    rr = "".join(f'<li><a href="{e(o["url"])}"><b>{e(o["nimi"])}</b></a>, {e(o["kes"])}<small>{e(o["mis"])}</small></li>'
                 for o in K["oppida"])
    return jaotis("oppida", "Kust alustada?",
                  'Riigikantselei tasuta töötubade eesmärk on jõuda 2027. aasta lõpuks <b>100 000 elanikuni</b>.',
                  f'<ul class="loend">{rr}</ul>'
                  f'<p class="allikas">Allikas: <a href="{EESTIAI_KOKKUVOTE}">Eesti.ai projektide kokkuvõte, 10.12.2026</a>.</p>',
                  ei_naita="Koolituste kvaliteeti. Seire ei ole neid hinnanud; nimekirjas on ainult avalikud ja tasuta võimalused.")


def suund(A, N, tana):
    kk, puud, am = N["it-kuulutused-ai"], N["oskuse-puudus"], N["kasvavad-ametid"]
    V, O = kk.lisa["V"], kk.lisa["O"]
    tehis = next(s for s in O["oskused"] if s["ruhm"] == "tehisaru")
    koik_pr = tehis["kuulutusi"] / O["loetavaid"] * 100
    h1 = f'Tehisaru nimetab <b>{pr(V["it_pr"], 0)}% IT-kuulutustest</b> ja {pr(koik_pr, 0)}% kõigist kuulutustest'
    lause = (f'Need on CV.ee kuulutused, mille teksti saab lugeda ({kp(O["kuupaev"])}). '
             f'Hõivatutest jättis tehisaru kasutamata oskuse puudumise tõttu {puud.tekst}.')
    out = [pea(h1, lause, [("CV.ee kuulutused, seire loendus", kk.url, kp(O["kuupaev"])), (puud.allikas, puud.url, "")], kys("suund")[3])]
    out.append(uus_plokk(A, "suund", tana, katvus="Kuulutuste loendus uueneb iga päev."))
    K = oskuste_kaart()
    out.append(jaotis("kaart", "Mis oskusi on vaja?",
                      'Edasijõudnud tehisaruoskusi vajab OECD hinnangul <b>alla 1% töötajatest</b>; teistele piisab baasoskustest ja oma rolli oskustest.',
                      kihid_html(K),
                      ei_naita=("Kui palju iga oskust vaja on. Märk oskuse juures ütleb, mis liiki tõend seda toetab; "
                                "ekspertide hinnang ja kuulutuste loendus ei ole mõõtmine."),
                      lisa=('<p>Kolm kihti on samad mis Eesti.ai pädevusmudelis (baas-, rakendus- ja eksperttase) ja OSKA tehisaru uuringus '
                            '(lõppkasutaja, tark tellija, juht). OSKA jättis IKT-spetsialistide oskused uuringust välja; kiht „Arendajale“ '
                            'tugineb kuulutustele ja arendajate katsetele. DigComp 3.0 seob tehisaru kõigi 21 digipädevusega ja kasutab nelja taset.</p>'
                            f'<p class="allikas">Allikad: {", ".join(_allikalink(K, a) for a in ("oska", "eestiai", "digcomp", "oecd"))}.</p>'),
                      lisa_pealkiri="Kust kaart tuleb"))

    valdk = [(V["it"] and "Infotehnoloogia", V["it_pr"], f'{V["it"][0]} / {V["it"][1]}')] + \
            sorted(((n, a / b * 100, f"{a} / {b}") for n, a, b in V["muud"]), key=lambda r: -r[1])
    min_n = V["min_n"]
    out.append(jaotis("kuulutused", "Kas minu valdkonnas küsitakse tehisaru?",
                      f'IT-s nimetab tehisaru <b>{pr(V["it_pr"], 0)}%</b> kuulutustest, teistes suurtes valdkondades {pr(V["min_pr"], 0)}–{pr(V["max_pr"], 0)}%.',
                      f'<div class="kaks">{figuur("Kuulutused, mis nimetavad tehisaru, %", f"CV.ee, valdkonnad, kus on vähemalt {min_n} loetavat kuulutust", J.ribad(valdk, 100, "Tehisaru nimetavate kuulutuste osa valdkonniti", fookus=0), [(kk.allikas, kk.url, kp(O["kuupaev"]))])}'
                      f'<div>{nr_kast(kk, True)}</div></div>',
                      ei_naita="Kas tööandja päriselt eeldab tehisaru oskust. Loendus otsib märksõnu; „tehisaru“ võib olla ka ettevõtte tutvustuses."))

    tipp = [s for s in sorted(O["oskused"], key=lambda r: -r["kuulutusi"]) if s["ruhm"] != "üldoskused"][:10]
    rows = "".join(f'<tr{" class=f" if s["ruhm"] == "tehisaru" else ""}><td>{e(s["nimi"])}<small>{e(s["ruhm"])}</small></td>'
                   f'<td class="v">{s["kuulutusi"]}</td><td class="v">{pr(s["kuulutusi"] / O["loetavaid"] * 100)}%</td><td class="v">{s["tooandjaid"]}</td></tr>'
                   for s in tipp)
    yld = [s for s in O["oskused"] if s["ruhm"] == "üldoskused"]
    out.append(jaotis("oskused", "Mis oskusi kuulutused nimetavad?",
                      f'Tööoskustest on kõige sagedamini nimetatud <b>{e(tipp[0]["nimi"].lower() if tipp[0]["nimi"] == "Tehisaru" else tipp[0]["nimi"])}</b>: {tipp[0]["kuulutusi"]} kuulutust {O["loetavaid"]}-st.',
                      f'<div class="tbl"><table><thead><tr><th>Oskus</th><th class="v">Kuulutusi</th><th class="v">% loetavatest</th><th class="v">Tööandjaid</th></tr></thead><tbody>{rows}</tbody></table></div>'
                      f'<p class="allikas">Allikas: <a href="{e(kk.url)}">CV.ee kuulutused</a>, seire loendus {kp(O["kuupaev"])}; {O["loetavaid"]} loetavat kuulutust {O["kuulutusi"]}-st.</p>',
                      ei_naita=f'Üldoskusi ({", ".join(e(s["nimi"].lower()) for s in yld[:3])} jt). Need kirjeldavad sageli tööd, mitte nõuet, ja on eraldi. Nimestik on seire koostatud: oskus, mida nimestikus pole, jääb lugemata.'))

    out.append(arendajale(A, O, K))

    kv = am.lisa["kv"]
    rr = sorted(kv["kasv"] + kv["langus"], key=lambda r: -r["p"])
    read = [(r["nimi"], r["p"], f'{"avatud" if r["avatud"] >= 50 else "vähe avatud"} · {pr(r["v1"])} tuh') for r in rr]
    ametid = (jaotis("ametid", "Kuhu liikuda: mis ametites on tööd juurde tulnud?",
                      f'{am.periood} kasvas hõive selgelt <b>{am.tekst} ametirühmas</b>; enamik neist on tehisarule vähe avatud.',
                      f'{figuur(f"Hõive muutus {am.periood}, %", "Ametirühmad, kus muutus oli vähemalt 2000 inimest ja 10%; „avatud“ = üle poole töötajatest on ILO astmega 1–4 ametites", J.muutus(read, -40, 45, "Selgelt kasvanud ja kahanenud ametirühmad", k=0), [(am.allikas, am.url, "")])}'
                      f'<p class="viide">Oma ettevõtte numbrid (registreerimised, e-residendid) on praegu <a href="{OMA_ETTEVOTE_URL}">päris saidi lehel „Oma ettevõte“</a>; prototüüpi need ei kolinud.</p>',
                      ei_naita="Kas kasv jätkub. Mõni rühm kasvas ühe aastaga (näiteks müügitöötajad 2025) ja see võib olla valimi kõikumine.",
                      lisa=f'<div style="margin-top:12px">{nr_kast(am)}</div>'))

    W = wef()
    we, wm = W["eesti"], W["maailm"]
    k100 = we["koolitus_100"]
    kr = [("Ei vaja koolitust", k100["ei_vaja"], ""), ("Õpib praeguses ametis", k100["ametis"], ""),
          ("Õpib ja liigub uude rolli", k100["uude_rolli"], ""), ("Jääb tõenäoliselt koolituseta", k100["jaab_ilma"], "")]
    po = ", ".join(e(x.lower()) for x in we["pohioskused"][:3])
    ka = ", ".join(e(x.lower()) for x in we["kasvavad_oskused"][2:])
    out.append(jaotis("tooandjad", "Mida tööandjad oskustest ootavad?",
                      f'Eestis tegutsevate suurettevõtete hinnangul vajab 2032. aastaks koolitust <b>{we["koolitust_vajab_pr"]} töötajat 100-st</b>.',
                      f'<div class="kaks">{figuur("Sajast töötajast aastaks 2032", "Eestis tegutsevate suurettevõtete hinnang", J.ribad(kr, 100, "Koolitusvajadus sajast töötajast", uhik="", fookus=3), wef_allikas(W))}'
                      f'<div>{nr_kast(N["wef-ee-koolitus"], True)}'
                      f'<p>Kõige sagedamini nimetatud põhioskused on {po} (WEF-i kokkuvõttes {we["pohioskused_pr"]}% tööandjatest). '
                      f'Lisaks tehisaruoskustele kasvab nende hinnangul vajadus: {ka}.</p>'
                      f'<p>Koos Keeniaga näevad Eestis tegutsevad tööandjad 55 riigist kõige suuremat võimalust riigi pakutavas ümberõppes.</p></div></div>',
                      ei_naita=WEF_EI + " Ka seda, kas koolitus aitab ja kes selle eest maksab.",
                      lisa=(f'<p>Maailmas: tehisaru kirjaoskuse algtaseme saab Coursera hinnangul umbes {wm["tehisaru_kirjaoskus_tundi"]} tunniga, '
                            f'tehisaru, automatiseerimise ja andmete rakendamise algtaseme umbes {wm["tehisaru_rakendamine_tundi"]} tunniga. '
                            f'Kümnest põhioskusest seitse ei ole tehnilised.</p>'
                            f'<p class="allikas">Allikas: <a href="{e(W["url"])}">WEF, Future of Jobs Report 2027</a>, 3. peatükk. '
                            f'Teised võrdlused on lehel <a href="too.html#tooandjad">„Kas töö kaob?“</a>.</p>'),
                      lisa_pealkiri="Võrdlus maailmaga"))

    out.append(oppida(K))

    out.append(jaotis("oskus", "Kas oskuse puudus takistab?",
                      f'Hõivatutest jättis tehisaru kasutamata oskuse puudumise tõttu <b>{puud.tekst}</b>, vajaduse puudumise tõttu {puud.vordlus.split()[-1]}.',
                      f'<div class="kaks"><div>{nr_kast(puud, True)}</div><div>'
                      + vaidlus("Kas tehisaru tuleb õppida nagu tööriista?",
                                "Lex Fridmani külalistest seitse (Steinberger, Huang, DHH, Hassabis, Sweeney, Tao, Andreessen) soovitavad õppida tööriistu ise kasutama ja harjutada.",
                                f"Eesti andmed: oskuse puudust nimetas {puud.tekst} hõivatutest; sagedasem põhjus oli, et vajadust ei olnud.")
                      + "</div></div>",
                      ei_naita="Kas kasutajad oskavad tehisaru hästi kasutada. Küsitlus küsib ainult mittekasutajatelt põhjust."))
    out.append(ametid)
    return "".join(out), h1


# ---------------------------------------------------------------- Mida tehisaru suudab?

POHJUS = {"I_IUAIR_0": "Puudus vajadus", "I_IUAIR_2": "Puudus oskus", "I_IUAIR_3": "Mure privaatsuse või turvalisuse pärast",
          "I_IUAIR_1": "Ei teadnud tööriistast", "I_IUAIR_4": "Muu põhjus"}


def suudab(A, N, tana):
    m, pv = N["metr-kahekordistub"], N["privaatsus"]
    K = m.lisa["K"]
    M = A["mudelite_voimekus"]["metr"]
    h1 = f'Mudeli lahendatava ülesande pikkus kahekordistub <b>umbes iga {pr(K["kuid"], 0)} kuu järel</b>'
    lause = ('Pikkus on aeg, mis kulub samale ülesandele asjatundjal; mudel lahendab selle pooltel kordadel. '
             'Test mõõdab tarkvaraülesandeid, mitte vastuste õigsust igapäevatöös.')
    out = [pea(h1, lause, [(M["allikas"], M["url"], f"viimane mõõtmine lisatud {kp(M['viimane_mootmine_lisatud'])}")], kys("suudab")[3])]
    eksitav = [u for u in A["uudised"] if u.get("teema") == "eksitav"]
    out.append(uus_plokk(A, "suudab", tana))

    v = K["viimane"]
    loetud = kp(M["loetud"])
    out.append(jaotis("mudelid", "Kui pikki ülesandeid mudel lahendab?",
                      f'{e(v["nimi"])} lahendas pooltel kordadel ülesande, mis võtab asjatundjal <b>{e(mudelid.kestus(v["min"]))}</b>.',
                      f'<div class="kaks">{figuur("Ülesande pikkus, mida mudel lahendab pooltel kordadel", "Iga punkt on mudel, mis oli ilmumisel METR-i mõõdetutest parim; logaritmiline skaala", J.metr(K["mud"], "Ülesande pikkus kasvab ühtlases tempos"), [(M["allikas"], M["url"], f"CC BY 4.0, loetud {loetud}")])}'
                      f'<div>{nr_kast(m, True)}</div></div>',
                      ei_naita=f'Kas mudel teeb sama töö töökohal. Üle {mudelid.kestus(K["ebakindel"])} pikkuste ülesannete mõõtmist peab METR ise ebakindlaks.'))

    p = pv.lisa["pohj"]
    read = sorted(((POHJUS[kk], x, "") for kk, x in p.items()), key=lambda r: -r[1])
    out.append(jaotis("usaldus", "Kas tehisaru vastuseid ja andmekaitset usaldatakse?",
                      f'Privaatsuse või turvalisuse mure pärast jättis tehisaru kasutamata <b>{pv.tekst}</b> 16–74-aastastest; sagedasem põhjus oli, et vajadust polnud.',
                      f'<div class="kaks">{figuur("Miks tehisaru ei kasutatud, % 16–74-aastastest", f"Eesti, {pv.periood}; küsiti mittekasutajatelt, mitu põhjust võis valida", J.ribad(read, 30, "Mittekasutamise põhjused", k=1, fookus=POHJUS["I_IUAIR_3"]), [(pv.allikas, pv.url, "")])}'
                      f'<div>{nr_kast(pv, True)}</div></div>',
                      ei_naita="Kas kasutajad usaldavad vastuseid. Seda Statistikaamet ei küsi. Eurobaromeeter 2026 küsis ebatäpsuse kohta, aga seda numbrit seire veel algallikast kontrollinud ei ole.",
                      lisa=(f'<p>Eksitavaks hinnatud väiteid on uudiste loendis {len(eksitav)}. Need on lehel <a href="uudised.html#suudab">Uudised</a>.</p>'
                            if eksitav else "")))

    E = A["ennustused"]
    ees = [x for x in E["ennustused"] if x.get("tahtaeg", "") >= tana.isoformat()[:7]]
    ees.sort(key=lambda x: x["tahtaeg"])
    rows = "".join(f'<li><b>{e(x["kes"])}</b>: {e(x["mida"])}<small>öeldud {kp(x["oeldud"])} · tähtaeg {kp(x["tahtaeg"])} · {e(x.get("toenaosus", ""))}</small></li>'
                   for x in ees[:8])
    out.append(jaotis("ennustused", "Mida ennustatakse?",
                      f'Esimese ennustuse tähtaeg on <b>{kp(ees[0]["tahtaeg"])}</b>: siis selgub, kas {e(ees[0]["kes"])} hinnang pidas.',
                      f'<ul class="loend">{rows}</ul>',
                      ei_naita="Mis juhtub. Ennustus on arvamus; seire kontrollib tähtaja möödudes, kas see täitus."))
    return "".join(out), h1


# ---------------------------------------------------------------- Mida riik otsustab?

def reeglid(A, N, tana):
    t, h, g = N["jargmine-tahtaeg"], N["ai-hanked"], N["avalik-genai"]
    o = t.lisa["o"]
    h1 = f'Värbamise ja hindamise tehisarule kehtivad ranged nõuded alates <b>{t.tekst}</b>'
    lause = e(o["mida_tahendab"].split(". ")[0].rstrip(".")) + "."
    out = [pea(h1, lause, [(o["allikas"], o["url"], "")], kys("reeglid")[3])]
    piir = (tana - datetime.timedelta(days=30)).isoformat()
    otsused = [otsuse_rida(x) for x in A["otsused"] if piir <= x["kuupaev"] <= tana.isoformat()]
    out.append(uus_plokk(A, "reeglid", tana, lisa_read=otsused))

    rows = []
    for x in sorted(A["otsused"], key=lambda x: x["kuupaev"]):
        kl = "moodas" if x["kuupaev"] <= tana.isoformat() else ("jargmine" if x["kuupaev"] == o["kuupaev"] else "")
        rows.append(f'<li class="{kl}"><time datetime="{x["kuupaev"]}">{kp(x["kuupaev"])}</time><span>{e(x["nimi"])}'
                    f'<small>{e(x["kelle_jaoks"])}</small></span></li>')
    out.append(jaotis("maarus", "Millal mis reegel kehtima hakkab?",
                      f'ELi tehisaru määruse järgmine tähtaeg on <b>{t.tekst}</b>: suure riskiga kasutus, sealhulgas töö ja haridus.',
                      f'<div class="kaks"><ul class="loend tahtajad">{"".join(rows)}</ul><div>{nr_kast(t, True)}</div></div>',
                      ei_naita="Kuidas Eesti järelevalvet korraldab. Eesti rakendusseadus on veel menetluses."))

    out.append(jaotis("hanked", "Mida riik ostab?",
                      f'Riigihangetest oli {h.periood.split(" ")[0]}. aastal <b>{h.tekst} tehisaru- või andmehanget</b>, {h.vordlus.split(";")[0]}.',
                      f'<div class="kaks"><div>{nr_kast(h, True)}</div><div><p class="viide">Hangete loend ja näited on praegu '
                      f'<a href="https://www.tehisaruseire.ee/hanked.html">päris saidi lehel „Riigihanked“</a>.</p></div></div>',
                      ei_naita="Hanke tulemust ega seda, kas tehisaru päriselt kasutusele võeti."))

    out.append(jaotis("riik", "Kas riik ise kasutab?",
                      f'Keskvalitsuse uuendajatest kasutas oma uuenduses generatiivset tehisaru <b>{g.tekst}</b>.',
                      f'<div class="kaks"><div>{nr_kast(g, True)}</div><div><p class="viide">Ametnike juhendid ja asutuste kord on praegu '
                      f'<a href="https://www.tehisaruseire.ee/avalik-sektor.html">päris saidi lehel „Avalik sektor“</a>.</p></div></div>',
                      ei_naita="Kõigi ametnike kasutust. Küsiti ainult neilt, kes tegid viimase 24 kuu jooksul uuenduse."))
    return "".join(out), h1


# ---------------------------------------------------------------- Täna (avaleht)

def tana_leht(A, N, tana, vastused):
    t, h = N["tooalane-kasutus"], N["hoive-avatud"]
    h1 = f'Tööl kasutab tehisaru <b>{pr(t.vaartus, 0)}% hõivatutest</b>, aga avatud ametites pole tööd vähem'
    lause = ('Tehisaru seire koondab Eesti ametliku statistika ja värsked märgid viie küsimuse alla. '
             'Iga number on ühes kohas, koos allika ja kuupäevaga.')
    out = [pea(h1, lause, [(t.allikas, t.url, kp(t.uuendatud)), (h.allikas.split(",")[0] + ", lfsa_egai2d", h.url, kp(h.uuendatud))])]
    kaardid = []
    for kid, fail, menuu, taisk in KYSIMUSED:
        kaardid.append(f'<li><a class="kysimus" href="{fail}"><span class="q">{e(taisk)}</span>'
                       f'<span class="a">{re.sub(r"</?b>", "", vastused[kid])}</span></a></li>')
    # Uudisvoog esimesel ekraanil (Kadri 11.12.2026: uudised on saidi tõmbenumber). Uusimad ees; pealkiri ütleb, mis juhtus.
    voog = sorted(A["uudised"], key=lambda u: (u["kuupaev"], bool(u.get("suur"))), reverse=True)[:8]
    naidatud = {u["url"] for u in voog}
    uusim = voog[0]["kuupaev"]
    n48 = sum(1 for u in A["uudised"] if varske(u, tana))
    out.append(f'<div class="avaleht"><section class="vastused" aria-labelledby="h-vastused"><h2 id="h-vastused">Viis küsimust ja vastused</h2>'
               f'<ul class="kysimused">{"".join(kaardid)}</ul></section>'
               f'<section class="uudisvoog" aria-labelledby="h-voog"><h2 id="h-voog"><span class="uv-mark" aria-hidden="true"></span>Uudised'
               f'<small>uusim {kp(uusim)}{f" · 48 tunniga {n48}" if n48 else ""}</small></h2>'
               f'<ul>{"".join(uudise_rida(u, kysimusega=True, tana=tana) for u in voog)}</ul>'
               f'<p class="katvus"><a href="uudised.html">Kõik uudised küsimuste kaupa →</a></p></section></div>')

    # Kaks rütmi: viimase 30 päeva olulised uudised, otsused ja statistika uuendused
    piir = (tana - datetime.timedelta(days=30)).isoformat()
    read = []
    for u in A["uudised"]:
        if u.get("suur") and u["kuupaev"] >= piir and u["url"] not in naidatud:
            read.append((u["kuupaev"], uudise_rida(u, kysimusega=True)))
    for x in A["otsused"]:
        if piir <= x["kuupaev"] <= tana.isoformat():
            read.append((x["kuupaev"], f'<li><time datetime="{x["kuupaev"]}">{kp(x["kuupaev"])}</time><span><a href="{e(x["url"])}">{e(x["nimi"])}</a>'
                                       f'<span class="silt otsus">otsus</span><small style="display:block;color:var(--ink-3);font-size:13.6px">'
                                       f'<a href="reeglid.html">{e(kys("reeglid")[2])}</a></small></span></li>'))
    for n in N.values():
        if n.liik == "statistika" and len(n.uuendatud) == 10 and n.uuendatud >= piir:
            k = next(k for k in KYSIMUSED if k[1] == n.kodu)
            read.append((n.uuendatud, f'<li><time datetime="{n.uuendatud}">{kp(n.uuendatud)}</time><span><a href="{n.kodu}#{n.ankur}">'
                                      f'{e(n.mis)}: {e(n.tekst)}</a><span class="silt">statistika</span><small style="display:block;color:var(--ink-3);font-size:13.6px">'
                                      f'{e(n.allikas)} · {e(n.periood)} · <a href="{k[1]}">{e(k[2])}</a></small></span></li>'))
    read.sort(key=lambda r: r[0], reverse=True)
    out.append(f'<section class="uus" aria-labelledby="h-uus"><h2 id="h-uus">Viimase 30 päeva olulisemad muutused</h2>'
               f'<ul>{"".join(r[1] for r in read[:12])}</ul>'
               f'<p class="katvus">Uudised valib inimene: suur muutus, mis puudutab Eestit või mõnda viiest küsimusest. '
               f'<a href="uudised.html">Kõik uudised →</a></p></section>')
    return "".join(out), h1


# ---------------------------------------------------------------- Uudised

def uudised_leht(A, N, tana):
    U = sorted(A["uudised"], key=lambda u: u["kuupaev"], reverse=True)
    h1 = f'Uudised, uuringud ja otsused küsimuste kaupa, uusim <b>{kp(U[0]["kuupaev"])}</b>'
    lause = ('Iga rida on märgitud uudiseks, uuringuks, aruandeks, arvamuseks või eksitavaks väiteks ja rühmitatud viie küsimuse järgi. '
             'Uusimad uudised on ka <a href="uudised.xml">Atom-voona</a>, mida saab lugeda voolugejas.')
    out = [pea(h1, lause, [("Seire uudiste loendus", REPO + "tehisaru-seire/sait/sisu/uudised.jsonl", f"kontrollitud {kp(A['uudiste_olek']['viimane_kontroll'][:10])}")])]
    for kid, fail, menuu, taisk in KYSIMUSED + [("muu", "", "Andmed ja muu", "Andmed ja muu")]:
        rr = [u for u in U if (kysimus_uudisele(u) or "muu") == kid]
        if not rr:
            continue
        nah = "".join(uudise_rida(u, tana=tana) for u in rr[:10])
        peit = "".join(uudise_rida(u, tana=tana) for u in rr[10:])
        det = f"<details><summary>Näita kõiki ({len(rr)})</summary><ul>{peit}</ul></details>" if peit else ""
        link = f' <a href="{fail}">Vastus küsimusele →</a>' if fail else ""
        out.append(f'<section class="uus jaotis" id="{kid}" aria-labelledby="h-{kid}"><h2 id="h-{kid}">{e(taisk)} '
                   f'<small style="font-weight:400;color:var(--ink-3)">{len(rr)}</small></h2><p class="katvus" style="margin:0 0 8px">{link}</p>'
                   f'<ul>{nah}</ul>{det}</section>')
    return "".join(out), h1


# ---------------------------------------------------------------- Numbrid ja allikad

LAHTISED = [
    ("Kaks loendust annavad IT-kuulutuste kohta eri arvu.",
     "Oskuste loendus (kasvavad.py) leiab tehisaru 75 IT-kuulutuses 108-st, tööriistade loendus (ai_tood.py) 60 kuulutuses 108-st. "
     "Prototüüp kasutab esimest; märksõnade nimestikud tuleb ühtlustada."),
    ("Automaatne muutuste logi ei jõua lehele.",
     "andmed/muutused.csv uueneb, aga praegune leht „Lahknevused ja värskus“ näitab käsitsi logi, mille viimane kanne on 27.10.2026."),
    ("Ametliku statistika API-kontroll ei käivitu ise.",
     "kataloog/vaatlused-api.csv teeb skript kataloog/lae.py, mida ükski töövoog ei käivita (viimati 26.11.2026)."),
    ("Soome võrdlusmõõdik annab vea.", "Statistics Finland tk-icte vastab 24.11.2026 alates veaga (HTTP 400)."),
    ("Ettevõtete kasutus: kaks allikat, kaks numbrit.", "Statistikaamet (IT149) ja Eurostat annavad 2025. aasta kohta eri väärtuse; lahknevus C5 on selgitamata."),
]


def numbrid_leht(A, N, tana):
    stat = sum(n.liik == "statistika" for n in N.values())
    h1 = f'<b>{stat} numbrit {len(N)}-st</b> on ametlik statistika, ülejäänud loendus, küsitlus või hinnang'
    lause = 'See tabel on saidi andmete vundament: lehed loevad numbreid siit ja ehitus kukub, kui sama number on suurelt kahes kohas.'
    out = [pea(h1, lause, [("Lähtekood ja andmed", REPO + "tehisaru-seire/sait2/register.py", "")])]
    rows = []
    for n in sorted(N.values(), key=lambda n: ([k[1] for k in KYSIMUSED].index(n.kodu), n.id)):
        k = next(k for k in KYSIMUSED if k[1] == n.kodu)
        upd = kp(n.uuendatud) if len(n.uuendatud) > 4 else n.uuendatud
        rows.append(f'<tr><td>{e(n.mis)}<small>{e(n.periood)}</small></td><td class="v">{e(n.tekst)}</td>'
                    f'<td>{e(LIIGID[n.liik])}</td><td><a href="{e(n.url)}">{e(n.allikas)}</a><small>uuendatud {e(upd)} · {e(n.sagedus)}</small></td>'
                    f'<td><a href="{n.kodu}#{n.ankur}">{e(k[2])}</a></td></tr>')
    out.append(jaotis("register", "Kus iga number elab?", 'Igal numbril on <b>üks kodu</b>; mujal on sellele ainult viide.',
                      f'<div class="tbl"><table><thead><tr><th>Mida mõõdeti</th><th class="v">Number</th><th>Liik</th><th>Allikas</th><th>Kodu</th></tr></thead>'
                      f'<tbody>{"".join(rows)}</tbody></table></div>'))
    liigid = "".join(f'<li><b>{e(v)}</b><small>{e(s)}</small></li>' for v, s in (
        ("Ametlik statistika", "Statistikaamet või Eurostat; valim või register. Muutus, mis on väiksem kui valimiviga, ei saa sõnalist vastust."),
        ("Küsitlus", "Teise organisatsiooni küsitlus (näiteks OECD). Näitab küsitletute vastuseid, mitte kõiki inimesi."),
        ("Seire loendus", "Seire loeb avalikke kuulutusi, uudiseid või hankeid märksõnade järgi. See ei ole valim ega täielik loend."),
        ("Hinnang", "Mudelil või testil põhinev arv (ILO avatus, METR). Ütleb, mida tehisaru suudab, mitte mida see töökohal muudab."),
        ("Õigusakt", "Kuupäev seadusest või määrusest.")))
    out.append(jaotis("liigid", "Kuidas numbreid lugeda?", "Igal numbril on <b>liik</b>; eri liiki numbreid samale teljele ei panda.",
                      f'<ul class="loend">{liigid}</ul>'))
    lahtised = "".join(f"<li><b>{e(a)}</b><small>{e(b)}</small></li>" for a, b in LAHTISED)
    out.append(jaotis("lahtised", "Mis on andmetes veel lahti?", f'Suurim lahtine ots: <b>{e(LAHTISED[0][0].rstrip("."))}</b>.',
                      f'<ul class="loend">{lahtised}</ul>'))
    return "".join(out), h1
