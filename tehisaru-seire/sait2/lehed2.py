"""Prototüübi lehed: avaleht „Täna“, viis küsimust ning „Uudised“ ja „Numbrid ja allikad“.

Iga küsimuse leht on sama malliga (andmesaidi ülesehitus, 11.12.2026):
  1. vastus (h1 numbriga, kuni 80 märki), kuni kaks lauset, üks allikarida;
  2. „Viimase 30 päeva jooksul“: uued uudised ja otsused sellel teemal ning see, kas statistika neid juba katab;
  3. 3–4 alamküsimust: küsimus, vastuse lause, üks joonis või number, „Mida see ei näita“, üksikasjad klõpsu taga.
Plokk „Vaidlus“ (podcastikülaliste arvamused) on maas alates 23.12.2026 (Kadri otsus): allikat ei saanud avada ja
projekti juhise järgi jääb kontrollimata väide välja.
Suur number on ainult oma kodulehel (register.Nr.kodu). Mujal on lause ja link.
"""
import datetime
import html
import re
import sys
from pathlib import Path

SIIN = Path(__file__).resolve().parent
sys.path.insert(0, str(SIIN.parent / "sait"))
sys.path.insert(0, str(SIIN))

import joonised as J  # noqa: E402
import mudelid  # noqa: E402
import kasvavad  # noqa: E402
import kaart  # noqa: E402
from andmekiht import AndmeViga, faktiread  # noqa: E402
from komponendid import e, kp, kuus, pr  # noqa: E402
from register import CV_URL, LIIGID, REPO, TT2109_URL, _csv, arv, mtekst, oskuste_kaart, tuhat, wef  # noqa: E402
import lae_logod  # noqa: E402
import json as _json  # noqa: E402

# Uudiste allikate logod: sama nimekiri mis praegusel saidil (sait/pilt/logod, laeb sait/lae_logod.py).
_LOGOD_FAIL = SIIN.parent / "sait" / "pilt" / "logod" / "logod.json"
LOGOD = _json.loads(_LOGOD_FAIL.read_text(encoding="utf-8")) if _LOGOD_FAIL.exists() else {}


def uueneb(sagedus):
    """Uuenemise rida allikarea lõpus: kõrvallause ette koma, ühekordne allikas ei uuene."""
    if sagedus == "ühekordne":
        return "ühekordne, ei uuene"
    if sagedus.startswith("ei uuene"):
        return sagedus
    if sagedus.startswith("kui "):
        return f"uueneb, {sagedus}"
    return f"uueneb {sagedus}"

def allikas_logoga(nimi, url):
    """Allika logo ja nimi. Kui logot pole, ainult nimi."""
    fail = lae_logod.logo_fail(LOGOD, url) if url else None
    img = (f'<img src="pilt/logod/{e(fail)}" alt="" width="16" height="16" loading="lazy">' if fail else "")
    return f'<span class="u-src">{img}{e(nimi)}</span>'

KYSIMUSED = [
    # id, fail, menüü (lühike küsimus), täis küsimus
    ("too", "too.html", "Kas töö kaob?", "Kas töö kaob?"),
    ("kasutus", "kasutus.html", "Kuidas töö muutub?", "Kuidas töö muutub?"),
    ("suund", "suund.html", "Mida õppida?", "Mida õppida?"),
    ("liikuda", "liikuda.html", "Kuhu liikuda?", "Kuhu liikuda?"),
    ("ettevote", "ettevote.html", "Oma ettevõte?", "Kas alustada oma ettevõttega?"),
]
# 3. ring, 23.12.2026: menüü viis küsimust on lugeja otsused (projekti juhis: mida õppida, kuhu end rakendada, kas ametit
# vahetada, kas teha oma ettevõte). „Mida see suudab?“ jagunes: mudelid ja mittekasutamise põhjused on lehel „Kuidas töö
# muutub?“, ennustused lehel „Kas töö kaob?“. Reeglid on abileht, sest see ei ole lugeja valik.
LISALEHED = [("reeglid", "reeglid.html", "Reeglid", "Mis reeglid kehtivad?")]
SISULEHED = KYSIMUSED + LISALEHED  # lehed, millel on numbrite kodu
ABI = [("uudised.html", "Uudised"), ("reeglid.html", "Reeglid"), ("toolaud.html", "Töölaud")]
KUULUTUSTE_ARVUD = REPO + "tehisaru-seire/sait/sisu/toopakkumised-valdkonnad.csv"  # kuulutuste arv päeva ja valdkonna järgi
NUMBRID = ("numbrid.html", "Numbrid ja allikad")  # jaluses igal lehel, mitte menüüs
# Väike arv lauses sõnaga, seesütlevas käändes („kuues ametirühmas“; keeletoimetus 20.12.2026). Suurem jääb numbriks.
ARV_OM = {2: "kahte", 3: "kolme", 4: "nelja", 5: "viit", 6: "kuut"}
# Uudise teema → küsimus. „andmed“ (andmepoliitika, avaandmed) ei vasta ühelegi viiest küsimusest ja on ainult uudiste lehel.
TEEMA_KYS = {"koondamine": "too", "ai_too": "kasutus", "uuring": "kasutus", "riik": "reeglid", "strateegia": "reeglid",
             "ai_uldine": "suudab", "eksitav": "suudab"}
LIIK_SILT = {"uudis": "uudis", "arvamus": "arvamus", "uuring": "uuring", "aruanne": "aruanne", "eksitav": "eksitav väide"}
KUULA_URL = "uudised.html#kuula"  # Kadri „jah kõik“ 13.12.2026: „Kuula ja vaata“ on uudiste lehe oma rühm
EESTIAI_KOKKUVOTE = "https://eesti.ai/sites/default/files/documents/2026-12/Eesti.ai%20projektide%20kokkuv%C3%B5te%2010.12.2026.pdf"
PIIR_HOIVE_PR = 5  # sama piir mis praegusel saidil (too_tahvel.PIIR_HOIVE_PR): väiksemat vahet Eesti kohta ei tõlgendata
H1_MAX = 80


def kys(i):
    return next(k for k in SISULEHED if k[0] == i)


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


def nr_kast(n, fookus=False, suur=True):
    """Number oma kodus: suur väärtus, mida mõõdeti, periood ja võrdlus, liik, allikas, uuenemine.
    suur=False: sama arv on juba lehe pealkirjas, seega on täpne väärtus kastis tavalises kirjas."""
    upd = kp(n.uuendatud) if len(n.uuendatud) > 4 else n.uuendatud
    return (f'<div class="nr{" f" if fookus else ""}{"" if suur else " vaikne"}" id="nr-{e(n.id)}" data-nr="{e(n.id)}">'
            + (f'<div class="arv">{e(n.tekst)}</div>' if suur else "") + f'<p class="mis">{"" if suur else f"<b>{e(n.tekst)}</b> · "}{e(n.mis)}</p>'
            f'<p class="per">{e(n.periood)}{" · " + e(n.vordlus) if n.vordlus else ""}'
            f'<span class="liik {e(n.liik)}">{e(LIIGID[n.liik])}</span></p>'
            + (f'<p class="mrk">{e(n.margus)}</p>' if n.margus else "")
            + f'<p class="all"><a href="{e(n.url)}">{e(n.allikas)}</a>{lisaallikas(n)} · uuendatud {e(upd)} · {e(uueneb(n.sagedus))}</p></div>')


ARV_KASTIS = re.compile(r'<div class="nr([^"]*)" (id="nr-[^"]*" data-nr="[^"]*">)<div class="arv">([^<]*)</div>')


def korduv_arv(vastus, sisu):
    """Kadri reegel: sama asi ei ole vaates kaks korda. Kui jaotises on joonis või loend ja kasti arv on juba pealkirjas,
    kaob suur arv kastist (jäävad mõõdiku nimi, periood, võrdlus, allikas). Kui kast on jaotise ainus tõend, jääb arv alles."""
    if not re.search(r'<figure|<svg|class="loend"', sisu):
        return sisu
    pealkiri = html.unescape(re.sub(r"<[^>]+>", "", vastus))

    def vahi(m):
        arv_ = html.unescape(m[3])
        if not re.search(rf"(?<![\d.,\u202f\xa0]){re.escape(arv_)}(?![\d,.]\d|\d)", pealkiri):
            return m[0]
        return f'<div class="nr{m[1]} vaikne" {m[2]}'
    return ARV_KASTIS.sub(vahi, sisu)


def lisaallikas(n):
    """Teine allikas numbri juures, kui arv tuleb kahest allikast (näiteks Eurostati hõive ja ILO avatuse astmed)."""
    return loendi_link(n.lisaallikas)


def loendi_link(paar):
    """Link loendile, millest arv on kokku loetud (kuulutuste_loend.allikas). Tühi paar = linki ei ole."""
    return f'; <a href="{e(paar[1])}">{e(paar[0])}</a>' if paar else ""


def viide(n, tekst):
    """Number teisel lehel: lause ja link koju, mitte uus kast."""
    return f'<a class="viide" href="{e(n.kodu)}#{e(n.ankur)}" data-viide="{e(n.id)}">{tekst}</a>'


def jaotis(id_, kysimus, vastus, sisu, ei_naita="", lisa="", lisa_pealkiri="Üksikasjad"):
    """Alamküsimus ja vastus, siis tõend. vastus on h2 (lause), kysimus väike rida selle kohal."""
    ei = f'<p class="ei"><b>Mida see ei näita.</b> {ei_naita}</p>' if ei_naita else ""
    det = f"<details><summary>{e(lisa_pealkiri)}</summary>{lisa}</details>" if lisa else ""
    sisu = korduv_arv(vastus, sisu)
    return (f'<section class="jaotis" id="{e(id_)}" aria-labelledby="h-{e(id_)}">'
            f'<h2 id="h-{e(id_)}"><span class="q">{e(kysimus)}</span>{vastus}</h2>{sisu}{ei}{det}</section>')


def figuur(pealkiri, alam, joonis, allikad):
    all_ = "; ".join(f'<a href="{e(u)}">{e(t)}</a>' + (f" ({e(l)})" if l else "") for t, u, l in allikad)
    return (f'<figure><figcaption><span class="gt">{e(pealkiri)}</span><span class="gs">{e(alam)}</span></figcaption>'
            f'{joonis}<p class="allikas">Allikas: {all_}.</p></figure>')


# Õppimise ja oskuste uudised lähevad küsimuse „Mida õppida?“ alla (teemaväljas sellist teemat pole).
TOO = re.compile(r"koonda|layoff|lay off|job cuts|cuts? \d+ ?%? ?(of )?jobs|hõive|töötu|unemploy", re.I)
OPPE = re.compile(r"oskus|koolitu|ümberõpp|õppi|õpe\b|haridus|ülikool|skill|training|upskill|reskill|course|educat|learn|curricul", re.I)
JATK = re.compile(r"^\s*jätkulugu:\s*", re.I)  # koguja märge rea alguses, mitte lugeja tekst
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


TAUST_PAEVI = 7  # nii mitu päeva on kontrollitud taustauudis vaikimisi loendis; vanem jääb arhiivi


def varske_taust(u, tana):
    """Arhiivi taseme uudis viimasest 7 päevast: uudiste lehel vaikimisi näha, märgiga „taust“ (Kadri otsus 24.12.2026).
    Rida, mille algallikat koguja ei avanud, jääb arhiivi: projekti juhise järgi on algallikas päriselt loetud."""
    if "algallikat ei avatud" in (u.get("valiku_pohjus") or "").lower():
        return False
    return u.get("tase") == "arhiiv" and tana is not None and 0 <= (tana - datetime.date.fromisoformat(u["kuupaev"])).days < TAUST_PAEVI


def tootuse_vastus(reg, une):
    """„Kas töötuid on rohkem?“ kahest allikast: Töötukassa register ja tööjõu-uuringu töötuse määr. Need võivad liikuda
    eri suunas (24.12.2026: register −12%, määr 6,8% → 8,2%); siis ütleb vastus seda otse. Kuni selle ajani oli määr lauses
    ilma võrdluseta ja lugeja sai aru, et töötuid on vähem. Iga arvu kuu on kirjas, sest allikad ilmuvad eri ajal."""
    rr = reg.lisa["rida"]
    n1, n0 = rr[-1][1], rr[-13][1]
    m1, m0 = une.vaartus, une.lisa["eel"]
    kuu = kuus(une.periood)
    if une.periood.split()[-1] == reg.periood.split()[-1]:  # sama aasta: kuu nimi ilma aastata
        kuu = kuu.split()[-1]
    suund = lambda x, y: (x > y) - (x < y)  # noqa: E731
    eri = suund(n1, n0) * suund(m1, m0) < 0
    return (("Kaks allikat näitavad <b>eri suunda</b>. " if eri else "")
            + f'{kuus(reg.periood)} oli Töötukassas arvel <b>{reg.tekst} töötut</b>, aasta varem {arv(n0)}. '
            f'Tööjõu-uuringu järgi oli töötuse määr {kuu} <b>{une.tekst}</b>, aasta varem {pr(m0)}%.')


def koondamise_lingid(j):
    """Koondamise rea allikas. Kui arv tuli hilisemast teatest (andmekiht.uuenda_koondamiste_arvud), on ka selle teate link:
    esimene teade ei tõenda lõplikku arvu (kontrollija leid 24.12.2026, Eesti Energia 343)."""
    esimene = f'<a href="{e(j["url"])}">{e(j.get("allikas") or "allikas")}</a>'
    uus = j.get("arv_uuendus")
    if not uus:
        return esimene
    url = uus.get("algallikas") or uus["url"]
    nimi = re.sub(r"^www\.", "", re.sub(r"^https?://([^/]+).*", r"\1", url))
    return f'uus arv {kp(uus["kuupaev"])}: <a href="{e(url)}">{e(nimi)}</a>; esimene teade: {esimene}'


def uudise_kokkuvote(u):
    """Uudise kokkuvõte meie sõnadega (väljad arv_tekst ja pohjus), mis näitab artikli sisu ka siis, kui artikkel on
    tasuline (Kadri 15.12.2026: „bring this function back“, nagu päris saidil). Koguja lõikab teksti kindla märgi kohalt,
    nii et näitame viimase terve lauseni. Ettevõtte nimetatud tehisaru põhjus jääb välja (ring 8, 2.12.2026)."""
    from lehed_uudised import POHJUS, terve_lause
    arv_t = "; ".join(o.strip(" .") for o in JATK.sub("", u.get("arv_tekst") or "").split(";") if o.strip(" .") and not POHJUS.search(o))
    laused = re.split(r"(?<=[.!?])\s+", JATK.sub("", u.get("pohjus") or "").strip())
    pohjus = terve_lause(" ".join(x for x in laused if x and not POHJUS.search(x)))
    arv = f"<b>{e(arv_t[:1].upper() + arv_t[1:])}.</b> " if arv_t else ""
    if not (arv or pohjus):
        return ""
    return f'<p class="u-k">{arv}{e(pohjus[:1].upper() + pohjus[1:])}</p>'


def uudise_kokkuvote_tekst(u):
    """Sama kokkuvõte ilma HTML-ita (uudiste voo jaoks)."""
    import html as _h
    return _h.unescape(re.sub(r"<[^>]+>", "", uudise_kokkuvote(u))).strip()


def uudise_silt(u):
    """Liigi silt. Tavalisel uudisel silti ei ole. Uuringu ja aruande silt ütleb ka tõendi liigi, kui andmed seda
    ütlevad (andmekiht.lisa_uuringu_sildid, valikureegel 22.12.2026): „uuring · töödokument“, „ametlik aruanne“."""
    liik = u.get("liik", "uudis")
    if liik == "uudis":
        return ""
    nimi = LIIK_SILT.get(liik, liik)
    toend = u.get("uuringu_silt") if liik in ("uuring", "aruanne") else None
    if toend:
        nimi = toend if nimi in toend else f"{nimi} · {toend}"
    return f'<span class="silt {e(liik)}">{e(nimi)}</span>'


def lingi_tekstis(t):
    """Andmete märkuses olev paljas aadress lingiks, mille tekst on allika domeen (pikk aadress lõhkus rea telefonis)."""
    osad = re.split(r"(https://[^\s);]+)", t)
    return "".join(f'<a href="{e(o)}">{e(re.sub(r"^www[.]", "", o.split("/")[2]))}</a>' if o.startswith("https://") else e(o) for o in osad)


def suur_algus(t):
    return t[:1].upper() + t[1:]


def pealkirja_tekst(u):
    """Uudise pealkiri loendis: eestikeelne, kui see on olemas, ja ilma lõpupunktita. Osa allikaid paneb pealkirja lõppu
    punkti ja osa mitte; kõrvuti ridades nägi see välja nagu viga (saidi ülevaatus 24.12.2026)."""
    t = (u.get("pealkiri_et") or u["pealkiri"]).strip()
    return t[:-1] if t.endswith(".") and not t.endswith("..") else t


def uudise_rida(u, tana=None, kokkuvote=False, lisa=""):
    """Üks uudis. Silt ainult siis, kui see pole tavaline uudis (arvamus, uuring, aruanne, eksitav väide).
    Suur uudis saab märgi „suur uudis“ (Kadri 15.12.2026: uusimad ees, suur uudis märgitud). Värske (viimased 48 h)
    saab uudisvärvi täpi; võõrkeelne pealkiri saab lang-märke. data-k = küsimus, mille järgi uudiste lehel filtreeritakse;
    data-ala = tööliigid, mille valdkonda uudis käib (kaart.uudise_alad; ameti kaardi link uudised.html#ala-it).
    Arhiivi rida (valikureegel 22.12.2026) on vaikimisi peidus, kannab märki „arhiiv“ ja ütleb, miks see arhiivis on;
    suure uudise märki ega värskuse täppi arhiivi rida ei saa. Viimase 7 päeva arhiivi rida on näha märgiga „taust“."""
    pk = pealkirja_tekst(u)
    lang = "" if u.get("pealkiri_et") or u.get("piirkond") == "EE" else ' lang="en"'
    arh = u.get("tase") == "arhiiv"
    suur = bool(u.get("suur")) and not arh
    silt = uudise_silt(u)
    if suur:
        silt += f'<span class="silt suur" title="{e(suur_algus(u.get("suur_pohjus") or "suur muutus"))}">suur uudis</span>'
    taust = varske_taust(u, tana)
    if arh:
        silt += f'<span class="silt arhiiv">{"taust" if taust else "arhiiv"}</span>'
    v = tana is not None and not arh and varske(u, tana)
    kl = " ".join(k for k in ("varske" if v else "", "suur" if suur else "") if k)
    kl = ' class="' + kl + '"' if kl else ""
    alad = " ".join(kaart.uudise_alad(u))
    # Arhiivi rea põhjus koguja sõnadega (lugejale sõnastatud, nt „taust: üksik firma välismaal“), suure algustähega.
    # Märk „arhiiv“ on pealkirja kõrval, seepärast rida sõna „arhiiv“ ei korda.
    miks = (u.get("valiku_pohjus") or "").strip().rstrip(".") if arh else ""
    if taust:
        miks = re.sub(r"^taust:\s*", "", miks, flags=re.I)  # märk „taust“ on juba pealkirja kõrval
    miks = miks[:1].upper() + miks[1:]
    return (f'<li data-k="{e(kysimus_uudisele(u) or "muu")}"' + (f' data-ala="{alad}"' if alad else "")
            + (' data-tase="taust"' if taust else ' data-tase="arhiiv" hidden' if arh else "") + f'{kl}>'
            f'<time datetime="{u["kuupaev"]}">{kp(u["kuupaev"])}</time><span>'
            + ('<span class="tapp" title="viimase 48 tunni uudis" aria-label="värske"></span>' if v else "")
            + f'<a href="{e(u["url"])}"{lang}>{e(pk)}</a>{silt}'
            + (uudise_kokkuvote(u) if kokkuvote else "")
            + (f'<small class="u-miks">{e(miks)}.</small>' if miks else "")
            + f'<small class="u-rida">{allikas_logoga(u.get("allikas", ""), u.get("url", ""))}{algallika_link(u)}{lisa}</small></span></li>')


def algallika_link(u):
    """Kui uudise link viib väljaande loole, mis jutustab ümber teise allika arvu või otsust, on real ka algallika link
    (väli `algallikas`, projekti juhis 23.12.2026: igal väitel on algallika link). Lingi tekst on allika aadressi nimi."""
    alg = (u.get("algallikas") or "").strip()
    if not alg or alg == u.get("url"):
        return ""
    if not alg.startswith("https://"):
        raise AndmeViga(f'uudised.jsonl: algallikas peab olema https-link, on {alg!r} ({u.get("url")})')
    nimi = re.sub(r"^www\.", "", alg.split("/")[2])
    return f' · <a class="u-alg" href="{e(alg)}">algallikas: {e(nimi)}</a>'


# ---------------------------------------------------------------- WEF Future of Jobs 2027 (Eesti profiil)

WEF_EI = ("Seda, kas see juhtub. Need on ootused aastaks 2032, mitte mõõtmine. Eesti osa põhineb vähemalt 20 vastusel "
          "vähemalt 500 töötajaga ettevõtetelt, kes Eestis tegutsevad; paljud neist on rahvusvahelised. "
          "Väiksemate ettevõtete ootusi see ei kirjelda.")


def wef_allikas(W, lk=True):
    return [("WEF, Future of Jobs Report 2027" + (f", lk {W['eesti']['lk']}" if lk else ""), W["pdf"], kp(W["avaldatud"]))]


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
            f'<p>Maailmas ootab {wm["vastajaid"]} suurettevõtet 55 riigist, et aastaks 2032 tekib {wm["loodavad_mln"]} miljonit '
            f'ja kaob {wm["kaovad_mln"]} miljonit töökohta. Tehisaru loob nende hinnangul umbes {wm["tehisaru_loob_mln"]} ja kaotab '
            f'{wm["tehisaru_kaotab_mln"]} miljonit. Kõige rohkem kahanevad kontori- ja klienditööd, aga ka veebiarendajate '
            f'({mtekst(wm["veebiarendajad_pr"])}) ja tarkvaratestijate ({mtekst(wm["tarkvaratestijad_pr"])}) töökohad.</p>'
            f'<p>WEF ise märgib, et seni mõõdetud mõju on vastuoluline: Taani registriandmetes ei leitud mõju palgale ega töötundidele '
            f'ja USA-s ei ole tehisarule kõige avatumates ametites töötus süstemaatiliselt tõusnud.</p>'
            f'<p class="allikas">Allikas: <a href="{e(W["url"])}">WEF, Future of Jobs Report 2027</a> ({kp(W["avaldatud"])}), '
            f'Eesti profiil lk {W["eesti"]["lk"]}. Küsitlus {W["kusitlus"]}.</p>')


# ---------------------------------------------------------------- Kas töö kaob?

def ametinimed_andmed():
    """ESCO eestikeelsed ametinimetused (sait/lae_esco_ametid.py). Kadri 14.12.2026: „projektijuht“ peab leitama."""
    import json
    return json.loads((Path(__file__).resolve().parent.parent / "sait" / "sisu" / "esco-ametinimetused.json").read_text(encoding="utf-8"))


def ak_ametinimed_andmed():
    """Statistikaameti ametite klassifikaatori (AK2008) eestikeelsed ametinimetused (sait/lae_ak_ametid.py).
    Kadri 15.12.2026: avaliku sektori nõunike ja spetsialistide nimetused peavad olema leitavad."""
    import json
    return json.loads((Path(__file__).resolve().parent.parent / "sait" / "sisu" / "ak-ametinimetused.json").read_text(encoding="utf-8"))


# Kadri 15.12.2026: „erinevad avaliku sektori nõuniku rollid ei ole absoluutselt leitavad“. Avalikus sektoris on nõunik,
# peaspetsialist jms ametikoha tase, mitte amet: ametirühm sõltub valdkonnast. Kui lugeja kirjutab ainult taseme
# („nõunik“, „ministri nõunik“), pakub otsing valdkondi; kui nimes on valdkond („õigusnõunik“, „IT-peaspetsialist“),
# seob otsing selle ametirühmaga. Iga valdkonna ametirühm on võetud Statistikaameti ametite klassifikaatori nimetusest,
# mis on toodud näiteks; ehitus peatub, kui näidet klassifikaatoris selle koodiga pole või koodi pole ametiloendis.
AMETIKOHA_TASEMED = ("nõunik", "peaspetsialist", "juhtivspetsialist", "vanemspetsialist", "spetsialist", "ekspert",
                     "vanemekspert", "juhtivekspert", "analüütik", "vanemanalüütik", "juhtivanalüütik", "peaanalüütik")
VALDKONNAD = (  # (valdkond, nime tüved, ISCO-08 kood, näide AK2008-st)
    ("poliitika ja strateegia", ("poliitika", "strateegia", "välissuhte", "rahvusvaheli", "kultuuri", "spordi"), "2422", "poliitikanõunik"),
    ("õigus", ("õigus", "jurii", "jurist"), "2619", "õigusnõunik"),
    ("riigihanked", ("hange", "hanke"), "2619", "riigihangete tippspetsialist"),
    ("arendus ja projektid", ("arendus", "projekti", "organisatsiooni", "protsessi", "andmekaits"), "2421", "arendusnõunik"),
    ("eelarve ja raamatupidamine", ("eelarve", "raamatupid"), "2411", "eelarve tippspetsialist"),
    ("finantsid", ("finants",), "2412", "finantsnõunik"),
    ("personal", ("personal", "värbami"), "2423", "personali tippspetsialist"),
    ("kommunikatsioon", ("kommunikatsioon", "avalike suhete", "pressi", "meedia"), "2432", "kommunikatsioonispetsialist"),
    ("andmed ja statistika", ("andme", "statisti"), "2120", "andmeanalüüsi tippspetsialist"),
    ("IT ja digi", ("it-", "ikt", "digi", "infosüsteemi", "tarkvara"), "2511", "ikt projektijuht"),
    ("infoturve", ("infoturbe", "küber", "turbe"), "2529", "infoturbeekspert"),
    ("haridus", ("haridus", "õppe"), "2351", "haridusnõunik"),
    ("sotsiaal ja lastekaitse", ("sotsiaal", "lastekaitse", "hoolekande"), "2635", "sotsiaalnõunik"),
    ("keskkond", ("keskkonna", "kliima", "looduskaitse"), "2133", "keskkonnanõunik"),
    ("järelevalve", ("järelevalve",), "3359", "kov järelevalvespetsialist"),
    ("asjaajamine", ("asjaajami", "dokumendi"), "3341", "asjaajamise peaspetsialist"),
)


def ametikoha_valdkonnad(koodid):
    """[[valdkond, [tüved], kood]] otsingu jaoks; kontrollib, et näide on klassifikaatoris sama koodiga ja kood ametiloendis."""
    ak = {(n, k) for n, k in ak_ametinimed_andmed()["nimed"]}
    for v, tyved, kood, naide in VALDKONNAD:
        if (naide, kood) not in ak:
            raise AndmeViga(f"Valdkond „{v}“: ametite klassifikaatoris pole nimetust „{naide}“ koodiga {kood}")
        if kood not in koodid:
            raise AndmeViga(f"Valdkond „{v}“: kood {kood} pole ametiloendis")
    return [[v, list(t), k] for v, t, k, _ in VALDKONNAD]


def esco_oskused_andmed():
    """ESCO ametite põhioskused ja oskuste taaskasutuse tase (sait/lae_esco_ametid.py; Kadri otsus O2 15.12.2026)."""
    import json
    return json.loads((Path(__file__).resolve().parent.parent / "sait" / "sisu" / "esco-oskused.json").read_text(encoding="utf-8"))


OSKUSI_RYHMAS = 10  # rühma vaates sagedasemad põhioskused kummaski liigis
OSKUSI_AMETIL = 10  # ameti vaates kummaski liigis kuni nii palju; fail oskused.json on siis umbes 490 KB (gzip 140 KB), laaditakse kaardi avamisel
ERIALANE = ("v", "a", "")  # ESCO tase: valdkonna- või ametipõhine (tundmatu tase loetakse erialaseks)
# Kadri otsus A5 (21.12.2026): tehisaru ja andmetega seotud oskused on loendis ees. ESCO-s on neid vähe („tehisintellekti
# põhimõtted“ kolmes ametis), seepärast loeb ka andmetöö: oskus on ees, kui selle nimes on üks neist tüvedest. Iga tüvi
# peab ESCO-s päriselt esinema (test), muidu on see surnud reegel.
TA_TYVED = ("tehisintellekt", "loomuliku keele töötl", "andme", "statisti", "äriintellekt", "analüütika")


def ta_oskus(nimi):
    """Kas ESCO oskuse nimi on tehisaru või andmetega seotud (TA_TYVED)."""
    n = nimi.lower()
    return any(t in n for t in TA_TYVED)


def oskused_saidile():
    """(oskused.json sisu, {(nimi, isco4): ameti indeks}). Ainult PA633 ametid. Ameti oskused on järjestatud nii:
    kõigepealt tehisaru ja andmetega seotud oskused (ta_oskus), siis selle järgi, kui paljudes sama ametirühma ESCO
    ametites oskus on põhioskus (rühma tuum enne ameti erioskusi); ESCO ise oskusi ei järjesta. Rühma vaade = rühma
    ametite sagedasemad põhioskused, kummaski liigis kuni OSKUSI_RYHMAS. Oskuse kirje: [nimi, liik, 1 kui toodi ette]."""
    from collections import Counter
    import minu_amet as M
    am = {a["kood"] for a in M.ametid()}
    O = esco_oskused_andmed()
    S = O["oskused"]
    ametid = [x for x in O["ametid"] if x[1] in am]
    sagedus = {}
    for _, k, ii in ametid:
        sagedus.setdefault(k, Counter()).update(set(ii))
    uus, kasut = {}, []

    def idx(i):
        if i not in uus:
            uus[i] = len(kasut)
            kasut.append([S[i][0], "e" if S[i][1] in ERIALANE else "u"] + ([1] if ta_oskus(S[i][0]) else []))
        return uus[i]

    def jaga(ii, c, n):
        jrk = sorted(set(ii), key=lambda i: (not ta_oskus(S[i][0]), -c[i], S[i][0]))
        return [[idx(i) for i in [i for i in jrk if S[i][1] in ERIALANE][:n]],
                [idx(i) for i in [i for i in jrk if S[i][1] not in ERIALANE][:n]]]

    a_, seos = [], {}
    for nn, k, ii in ametid:
        for n in nn:
            seos.setdefault((n, k), len(a_))
        a_.append(jaga(ii, sagedus[k], OSKUSI_AMETIL))
    g = {}
    for k, c in sagedus.items():
        # 15.12.2026 ülevaade (O2): rühma vaates tulid kitsa ESCO ameti oskused („jalatsi osad“ laoarvestuses, Freinet' põhimõtted
        # lasteaiaõpetajatel), kui oskus oli ainult ühes ametis. Vähemalt kolme ESCO ametiga rühmas peab oskus olema põhioskus
        # vähemalt kahes ja vähemalt viiendikus rühma ametitest.
        n_am = sum(1 for x in ametid if x[1] == k)
        piir = max(2, -(-n_am // 5)) if n_am >= 3 else 1
        e_, u_ = jaga([i for i in c if c[i] >= piir], c, OSKUSI_RYHMAS)
        g[k] = [e_, u_, n_am]
    pm = next((seos[("projektijuht", k)] for (n, k) in seos if n == "projektijuht"), None)
    if pm is None or not a_[pm][0] or not a_[pm][1]:
        raise AndmeViga("ESCO oskused: projektijuhil pole erialaseid ja üldiseid põhioskusi; käivita sait/lae_esco_ametid.py")
    return {"s": kasut, "a": a_, "g": g, "loetud": O["loetud"], "url": O["url"]}, seos


def ametinimed_json(seos=None):
    """Fail ametinimed.json, mille otsing laadib esimesel kasutusel: [[nimi, isco4, ESCO ameti indeks]] ainult ametitele,
    mis on Statistikaameti ametiloendis (PA633); nimi, mis kordab loendi enda nime, jääb välja. Indeks viitab faili
    oskused.json ametile (või -1)."""
    import json
    import minu_amet as M
    am = {a["kood"]: a["nimi"].lower() for a in M.ametid()}
    seos = seos if seos is not None else oskused_saidile()[1]
    # ESCO ja Statistikaameti ametite klassifikaatori nimed kokku (Kadri 15.12.2026: avaliku sektori nimetused).
    # ESCO mitmuse vorm jääb ära, kui sama ameti ainsus on olemas („analüütikud“ → „analüütik“).
    koik = {(n, k) for n, k in ametinimed_andmed()["nimed"]} | {(n, k) for n, k in ak_ametinimed_andmed()["nimed"]}
    ainsus = {}
    for n, k in koik:
        ainsus.setdefault((n[:-1], k), n)
    # „analüütikud“ (analüütik), „tarkvarajuhid“ (tarkvarajuht): mitmus = ainsuse tüvi + kuni 2 tähte, lõpus „d“
    mitmus = {(n, k) for n, k in koik if n.endswith("d") and any((n[:j], k) in ainsus and ainsus[(n[:j], k)] != n
                                                                  for j in (len(n) - 2, len(n) - 3))}
    nn = [[n, k, seos.get((n, k), -1)] for n, k in sorted(koik - mitmus) if k in am and n != am[k]]
    for vaja in ("projektijuht", "poliitikanõunik", "õigusnõunik", "referent"):
        if not any(x[0] == vaja for x in nn):
            raise AndmeViga(f"Ametinimed: „{vaja}“ ei seostu ühegi PA633 ametiga")
    return json.dumps(nn, ensure_ascii=False, separators=(",", ":"))


def oskused_json(A=None, tana=None):
    """(oskused.json, ametinimed.json). Kui A ja tana on antud, lisanduvad ameti kaardi plokkide „Mis praegu toimub?“ ja
    „Kuhu liikuda?“ andmed (kaart.kaardi_andmed): need sõltuvad päevast, ESCO oskused mitte."""
    import json
    o, seos = oskused_saidile()
    if A is not None:
        import kaart
        import minu_amet as M
        o.update(kaart.kaardi_andmed(A, tana, esco_oskused_andmed(), M.ametid(), tooliik_koodile,
                                     [(t, n) for t, n, _ in TOOLIIGID]))
    return json.dumps(o, ensure_ascii=False, separators=(",", ":")), ametinimed_json(seos)


# 12 tööliiki (Kadri valis 15.12.2026 kaardil „Ainult eelvaade O1+O2“; analüüs „Seire: kus ma seisan, klõpsuga
# sügavamale“, otsus O2): lugeja otsib „tehniline“ või „juhtiv“, mitte ISCO pearühma nime. Rühmitus on seire oma,
# ISCO-08 koodi alguse järgi; pikim sobiv algus võidab (nt 2422 poliitika on avaliku halduse all, mitte 242 äri all).
# Iga amet peab kuuluma täpselt ühte tööliiki, muidu peatub ehitus.
TOOLIIGID = [
    ("it", "IT ja tarkvara", ("25", "35", "2166")),
    ("finants", "Finants, raamatupidamine ja äri", ("241", "242", "243", "331", "332", "333")),
    ("kontor", "Kontor ja klienditeenindus", ("4", "334")),
    ("kommunikatsioon", "Kommunikatsioon, meedia ja loome", ("264", "265", "343", "2431", "2432")),
    ("myyk", "Müük ja teenindus", ("51", "52", "54", "342")),
    ("juhid", "Juhid", ("1",)),
    ("oigus", "Õigus, avalik haldus ja analüüs", ("261", "262", "263", "335", "2422", "3411", "3342")),
    ("insenerid", "Insenerid ja tehnikud", ("21", "31")),
    ("toostus", "Tööstus, ehitus ja transport", ("7", "8")),
    ("tervis", "Tervishoid ja sotsiaaltöö", ("22", "32", "53", "2634", "2635", "3412")),
    ("haridus", "Haridus", ("23", "5312")),
    ("pollumajandus", "Põllumajandus ja lihttöö", ("6", "9")),
]


def tooliik_koodile(kood):
    """Tööliigi id ametikoodile: pikim sobiv ISCO koodi algus."""
    parim = max(((len(p), t) for t, _, pp in TOOLIIGID for p in pp if kood.startswith(p)), default=None)
    if parim is None:
        raise AndmeViga(f"Tööliigid: amet {kood} ei kuulu ühtegi tööliiki")
    return parim[1]


def tooliigid(am):
    """Tööliigid avatud ametite osa järgi: [{id, nimi, fte, avatud, korge, koodid, suurimad}], kõige avatum ees."""
    from andmekiht import ASTMED  # noqa: F401  (astmete nimed: ei, minimaalne, 1–4)
    out = []
    for t, nimi, _ in TOOLIIGID:
        aa = sorted((a for a in am if tooliik_koodile(a["kood"]) == t), key=lambda a: -a["fte"])
        kokku = sum(a["fte"] for a in aa)
        if not aa or not kokku:
            raise AndmeViga(f"Tööliigid: tööliigis „{nimi}“ ei ole ühtegi ametit")
        out.append({"id": t, "nimi": nimi, "fte": kokku, "n": len(aa),
                    "avatud": sum(a["fte"] for a in aa if a["aste"] in ("1", "2", "3", "4")) / kokku * 100,
                    "korge": sum(a["fte"] for a in aa if a["aste"] in ("3", "4")) / kokku * 100,
                    "koodid": [a["kood"] for a in aa], "suurimad": [a["nimi"] for a in aa[:2]]})
    return sorted(out, key=lambda r: -r["avatud"])


# Ameti kaardi kolm plokki (A1): id on aadressi lõpus (index.html#amet-2411/praegu), nimi on nupul.
KAARDI_PLOKID = (("oppida", "Mida õppida?"), ("praegu", "Mis praegu toimub?"), ("liikuda", "Kuhu liikuda?"))

REDELI_SILT = {"4": "Kõige rohkem ülesandeid", "3": "Palju ülesandeid", "2": "Osa ülesandeid", "1": "Vähe ülesandeid",
               "minimaalne": "Üksikuid ülesandeid", "ei": "Ülesandeid ei puuduta"}


def minu_amet(A):
    """Ameti otsing avalehel, ainult ühes kohas. Kuni 23.12.2026 oli sama plokk ka lehel „Kas töö kaob?“ (iseseisev ring 2).
    Andmed ja arvutus on samad mis päris saidil (sait/minu_amet.py); otsing ja kaart on v2.js-is. Ilma skriptita jääb
    ametirühmade tabel. Link ametile on kujul index.html#amet-2411; vana link too.html#amet-2411 suunab avalehele (v2.js)."""
    import json
    import minu_amet as M
    from andmekiht import ASTMED, PA633_URL
    am = M.ametid()
    R = M.ryhmad(am)
    TL = tooliigid(am)
    ESCO = ametinimed_andmed()
    OSK = esco_oskused_andmed()
    K = A["kokkupuude"]
    ilo = A["uuringud"]["ilo2025"]
    portaalid = kasvavad.portaalide_aknad()
    andmed = {
        "ametid": [[a["kood"], a["nimi"], a["fte"], a["aste"]] for a in sorted(am, key=lambda a: -a["fte"])],
        "ryhmad": {g: {"nimi": r["nimi"], "avatud": round(r["avatud"], 1), "k0": round(r["k0"], 1), "k1": round(r["k1"], 1), "muutus": M._muutus(r["m"]),
                       "periood": r["periood"]} for g, r in R.items()},
        "astmed": {a: {"nimi": M.ASTE_NIMI[a], "osa": round(K["osa"][a], 1)} for a in ASTMED},
        "alus": M.ALUS,
        "tasemed": list(AMETIKOHA_TASEMED),
        "valdkonnad": ametikoha_valdkonnad({a["kood"] for a in am}),
        "tooliigid": {t["id"]: {"nimi": t["nimi"], "avatud": round(t["avatud"], 1), "korge": round(t["korge"], 1), "koodid": t["koodid"]}
                      for t in TL},
    }
    js = json.dumps(andmed, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    jr = sorted(R.values(), key=lambda r: -r["avatud"])
    read = "".join(f'<tr{" class=f" if i == 0 else ""}><td>{e(r["nimi"])}</td><td class="v">{pr(r["avatud"], 0)}%</td>'
                   f'<td class="v">{pr(r["k0"])}</td><td class="v">{pr(r["k1"])}</td><td>{e(M._muutus(r["m"]))}</td></tr>'
                   for i, r in enumerate(jr))
    per = jr[0]["periood"]
    # Kadri 15.12.2026 kaks korda: plokk peab olema pilt, mitte tekst, ja otsing ei tohi võtta kogu laiust. Eeskuju: ONS-i
    # automatiseerimise tõenäosuse joonis (kõik ametid ühel pildil, oma ameti valik tõstab selle esile). Vasakul otsing ja
    # 12 tööliiki, paremal „redel“: iga rida on ILO aste, rea pikkus = osa Eesti töötajatest, iga lõik = üks amet
    # (laius = töötajad). Valitud amet või tööliik on sinine; muu on hall (üks fookus).
    def _w(x):
        return max(0.0, min(x, 100))
    ryhm_nupud = "".join(
        f'<button type="button" class="r" data-t="{t["id"]}" aria-controls="ma-tulemused" '
        f'aria-label="{e(t["nimi"])}: {pr(t["avatud"], 0)}% töötajatest avatud ametis, {pr(t["korge"], 0)}% kõige avatumas">'
        f'<span class="s">{e(t["nimi"])}</span>'
        f'<span class="rada" aria-hidden="true"><span class="t k" style="width:{_w(t["korge"]):.1f}%"></span>'
        f'<span class="t o" style="left:{_w(t["korge"]):.1f}%;width:{_w(t["avatud"] - t["korge"]):.1f}%"></span></span>'
        f'<span class="v" aria-hidden="true">{pr(t["avatud"], 0)}%</span></button>'
        for t in TL)
    ryhmad_ = (f'<figure class="ma-ryhmad"><figcaption><span class="gt">või vali tööliik</span>'
               f'<span class="ma-legend" aria-hidden="true"><span><i class="k"></i>aste 3–4</span><span><i class="o"></i>aste 1–2</span>'
               f'<span>% = osa palgatöötajatest, kelle ametit tehisaru puudutab</span></span></figcaption>'
               f'<div class="v2-ribad ma-12" role="group" aria-label="Tööliigid: töötajate osa ametites, kus tehisaru saab teha osa tööst">{ryhm_nupud}</div>'
               f'</figure>')
    suurim = max(K["osa"][a] for a in ASTMED)
    redel_read = []
    for a in ASTMED:
        rea = sorted((x for x in am if x["aste"] == a), key=lambda x: -x["fte"])
        kokku_ = sum(x["fte"] for x in rea) or 1
        # Väga kitsas lõik (alla 0,4% reast) jääb ilma valge eraldusjooneta, muidu muutub rea saba triibuliseks
        lõigud = "".join(f'<i data-k="{x["kood"]}"{" class=p" if x["fte"] / kokku_ < 0.004 else ""} style="flex-grow:{x["fte"]}" '
                         f'title="{e(x["nimi"])}: {arv(x["fte"]) if x["fte"] >= 10000 else pr(x["fte"], 0)} töötajat"></i>' for x in rea)
        redel_read.append(
            f'<div class="rd-r" data-a="{a}"><span class="rd-s">{e(REDELI_SILT[a])}<small>{e(M.ASTE_NIMI[a])}</small></span>'
            f'<span class="rd-rada"><span class="rd-t" style="width:{100 * K["osa"][a] / suurim:.1f}%">{lõigud}</span></span>'
            f'<span class="rd-v">{pr(K["osa"][a], 0)}%</span><span class="rd-noot" aria-live="polite"></span></div>')
    redel = ('<figure class="ma-redel"><figcaption><span class="gt">Kui paljud töötavad ametis, mida tehisaru puudutab</span>'
             '<span class="gs">Rida on ILO aste, pikkus on osa Eesti palgatöötajatest (2022), iga lõik on üks amet. Klõpsa lõiku või otsi oma amet.</span></figcaption>'
             '<div class="rd" role="img" aria-label="Eesti töötajad ILO astmete järgi: '
             + "; ".join(f'{M.ASTE_NIMI[a]} {pr(K["osa"][a], 0)}%' for a in ASTMED) + f'">{"".join(redel_read)}</div></figure>')
    sisu = (f'<div class="ma-ala">'
            f'<div class="ma-otsi" hidden><label for="ma-sisend">Leia oma amet</label>'
            f'<div class="ma-kombo"><input id="ma-sisend" type="search" autocomplete="off" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="ma-valikud" placeholder="nt projektijuht, nõunik, õpetaja">'
            f'<ul id="ma-valikud" class="ma-valikud" role="listbox" aria-label="Ametinimetused" hidden></ul></div>'
            f'</div>'
            f'<noscript><p class="allikas">Ameti otsing vajab JavaScripti. Ametirühmade kokkuvõte on allpool jaotises „Ametirühmad tabelina“.</p></noscript>'
            # Otsingust valitud ameti kaart avaneb kohe otsingu all (23.12.2026): enne oli see 12 tööliigi ja redeli all,
            # 1240 px kõrgusel, ja vastuseni jõudis kahe klõpsuga. Leht ise endiselt ei keri (Kadri 15.12.2026).
            f'<div id="ma-koht"></div>'
            f'<div class="ma-yla">{ryhmad_}<div class="ma-parem">{redel}'
            # Redeli lõigu või tööliigi loendi valikul jääb kaart jooniste alla ja selleni juhatab see rida
            f'<p class="ma-alla"><button type="button" id="ma-alla" hidden>Ameti kaart: mida õppida, mis toimub, kuhu liikuda ↓</button></p></div></div>'
            f'<div class="ma-vastus"><ul id="ma-tulemused" class="ma-tul" aria-live="polite"></ul>'
            # Ring „Ameti kaart töövooks“ (Kadri 21.12.2026: „kõik sobib, jah.“; A1): kaardi ülaosas on avatuse lause ja
            # inimeste arv, selle all kolm nuppu. Korraga on lahti üks plokk ja valik jääb aadressi (v2.js), nii et
            # tagasi-nupp töötab. Enne oli kaart üks pikk plokk (947 px sülearvutis, 1461 px telefonis).
            f'<article class="ma-kaart" id="ma-kaart" hidden aria-live="polite">'
            f'<div class="ma-pea"><h3 id="ma-nimi" tabindex="-1">Vali amet</h3><p id="ma-tootajad"></p></div>'
            f'<div class="ma-nupud" role="group" aria-label="Vali, mida selle ameti kohta näha">'
            + "".join(f'<button type="button" class="ma-n" data-p="{pid}" aria-expanded="false" aria-controls="ma-p-{pid}">{e(pn)}</button>'
                      for pid, pn in KAARDI_PLOKID) + '</div>'
            # 1. „Mida õppida?“: ESCO põhioskused (otsus O2, 15.12.2026), tehisaru ja andmetega seotud oskused ees (A5)
            f'<div class="ma-paneel" id="ma-p-oppida" hidden><h4>Mida see töö nõuab</h4><p id="ma-osk-alam"></p>'
            f'<div id="ma-oskused" hidden>'
            f'<div class="ma-osk"><div><h5>Erialased oskused</h5><ul id="ma-osk-e"></ul></div><div><h5>Üldised oskused</h5><ul id="ma-osk-u"></ul></div></div>'
            f'<button type="button" class="ma-veel" id="ma-osk-veel" hidden></button>'
            f'<p class="allikas">Allikas: <a href="{ESCO["url"]}">ESCO</a> põhioskused, loetud {kp(OSK["loetud"])}, nimed muutmata. '
            f'Ekspertide loend, mitte tööandjate praegune ootus.</p></div>'
            f'<p class="ma-rida">Milliseid tehisaruoskusi on vaja, näitab oskuste kaart lehel '
            f'<a id="ma-oppida" href="suund.html#kiht-koik">„Mida õppida?“</a>.'
            f'<span id="ma-it" hidden> Arendajate töövahendid muutuvad kiiresti: vaata Töölaua lehte <a href="laud-arendajad.html">„Arendajad ja IT“</a>. '
            f'IKT õppe lõpetajate ja töökohtade arvud on jaotises <a href="liikuda.html#it">„Kas IT-sse tasub liikuda?“</a>.</span></p></div>'
            # 2. „Mis praegu toimub?“ (A2): laused tulevad failist oskused.json (kaart.kaardi_andmed). Koondamisteated
            # nimetavad ainult laia töö liiki (juhid, müük), mitte ametirühma, seega firma nime ei seota valitud ametiga
            # (15.12.2026 kontroll: „Kokk“ näitas RMK-d, „Arst-juht“ Pipedrive'i). Uudistest on kaardil ainult arv ja link (O3).
            f'<div class="ma-paneel" id="ma-p-praegu" hidden><div class="ma-kolm">'
            f'<div class="ma-plokk"><h4>Töökuulutused</h4><p id="ma-pr-k"></p></div>'
            f'<div class="ma-plokk"><h4>Tehisaru kuulutustes</h4><p id="ma-pr-t"></p></div>'
            f'<div class="ma-plokk"><h4>Uudised ja koondamised</h4><p id="ma-pr-u"></p>'
            f'<p>Koondamisteated nimetavad ainult laia tööliiki, mitte ametit. '
            f'<a href="too.html#koondamised">Vaata, kes on koondanud</a>.</p></div></div>'
            f'<p class="ma-signaal"><b>Signaal, mitte statistika.</b> Kuulutus ei ole töökoht'
            + (f' ja seire on portaale lugenud alates {kp(portaalid[1][0])}, nii et aastaaja mõju ei ole teada' if portaalid else '') +
            f'. Ametit ei saa kuulutusega siduda: näidatud on ametikoodile lähim CV.ee valdkond ja see seos on seire oma. '
            f'Uudise valdkond on koguja märge, mida osal uudistel ei ole.</p>'
            f'<p class="allikas">Allikad: <a href="https://www.cv.ee/et/categories">CV.ee</a> ja <a href="https://www.cvkeskus.ee/">CV Keskus</a> '
            f'(portaalide valdkonnad, <a href="{KUULUTUSTE_ARVUD}">iga päeva arvud</a>); kuulutuste tekstide ja uudiste loendus on seire oma.</p></div>'
            # 3. „Kuhu liikuda?“ (A3): seire arvutus ESCO oskuste kattuvusest; hõive muutus on sama mis lehel „Kuhu liikuda?“
            f'<div class="ma-paneel" id="ma-p-liikuda" hidden><h4>Lähedaste oskustega ametirühmad</h4><p id="ma-li-alam"></p>'
            f'<ul class="ma-li" id="ma-li-read"></ul>'
            f'<details class="ma-kuidas" id="ma-li-allikas"><summary>Kuidas see on arvutatud?</summary>'
            f'<p>Seire arvutus <a href="{ESCO["url"]}">ESCO</a> põhioskustest (loetud {kp(OSK["loetud"])}). Kattuvus näitab, kui suur osa kahe '
            f'ametirühma tüüpilistest oskustest on ühine; {pr(kaart.MIN_KATTUVUS * 100, 0)}%-st väiksemat kattuvust ei näidata. Hõive muutus on '
            f'<a href="{TT2109_URL}">Statistikaameti tööjõu-uuringust</a> ja käib laiema ametirühma kohta; selgeks loetakse muutus, mis on '
            f'vähemalt 2000 inimest ja 10%. Kõik ametirühmad on lehel <a href="liikuda.html#ametid">„Kuhu liikuda?“</a>.</p></details>'
            f'<p class="ei"><b>Mida see ei näita.</b> Seda, kas üleminek on lihtne või kas seal on vabu töökohti. Sarnased oskused ei tähenda '
            f'sama haridust ega kutsenõudeid.</p>'
            f'<p class="ma-edasi">Edasi: Töötukassa <a href="{M.TK_NOUSTAMINE}">karjäärinõustamine</a> (tasuta ka töötavale inimesele) · '
            f'<a href="{M.TK_KOONDAMINE}">Töötukassa juhend koondamise korral</a> · <a href="{M.OSKA_URL}">OSKA tööjõuvajaduse prognoos</a>'
            f'</p></div>'
            # Aste mõõdab, mida tehisaru suudab ise teha, mitte kasutust (Kadri 15.12.2026: „see sõltub täiesti inimesest“).
            # Märkus on kaardi jaluses, et lahtine plokk mahuks koos nuppudega sülearvuti ekraanile.
            f'<p class="ma-kasutus">Aste ei ütle, kui palju tehisaru selles töös kasutatakse. See sõltub inimesest ja töökohast: '
            f'abivahendina saab seda kasutada ka madala astmega ametis. <a id="ma-link" href="#minu-amet">Link sellele ametile</a></p></article>'
            f'</div></div>'
            f'<script type="application/json" id="ma-andmed">{js}</script>'
            f'<p class="allikas">Allikas: <a href="{e(ilo["url"])}">ILO {ilo["aasta"]}, kokkupuute indeks</a> (4-kohalised ametid); '
            f'<a href="{PA633_URL}">Statistikaamet, PA633</a> (töötajad ameti järgi, oktoober 2022); '
            f'<a href="{M.EUROSTAT_URL}">Eurostat, lfsq_eisn2</a> (hõivatud ametirühma järgi, uuendatud {kp(jr[0]["uuendatud"])}); '
            f'<a href="{ESCO["url"]}">ESCO</a> ja Statistikaameti ametite klassifikaator (ametinimetused ja nende ISCO-08 kood, loetud {kp(ESCO["loetud"])}). '
            f'Tööliigid on seire rühmitus ISCO-08 ametikoodide järgi.</p>')
    tabel_ = (f'<div class="tbl"><table><thead><tr><th>Ametirühm</th><th class="v">Avatud ametites</th><th class="v">Hõivatud {M.ALUS}, tuh</th>'
              f'<th class="v">{e(per)}, tuh</th><th>Hõive</th></tr></thead><tbody>{read}</tbody></table></div>'
              f'<p class="allikas">„Avatud ametites“ on rühma töötajate osa 2022. aastal ametites, mida ILO peab generatiivsele tehisarule avatuks (aste 1–4). '
              f'Hõive on nelja kvartali keskmine; alla 5% muutust ei tõlgendata, sest tööjõu-uuring on valikuuring.</p>')
    # Pealkiri on vastus (Kadri 2.12.2026) ja ei korda avalehe h1-te (aste 1–4): kõige avatumate astmete osa.
    # Valik muudab pealkirja (v2.js), et see räägiks valitud ametist või tööliigist.
    korge = K["osa"]["3"] + K["osa"]["4"]
    return jaotis("minu-amet", "Kui avatud on minu amet?",
                  f'Kõige avatumates ametites (aste 3–4) töötab <b>{pr(korge, 0)}% Eesti palgatöötajatest</b> (2022).',
                  sisu,
                  ei_naita="Seda, kas sinu töö kaob. Aste ütleb, kui suure osa ameti ülesannetest saab generatiivne tehisaru teha; sama nimega ametis on eri ülesandeid.",
                  lisa=tabel_, lisa_pealkiri="Ametirühmad tabelina")


def too(A, N, tana):
    h, reg, une, ko = (N[i] for i in ("hoive-avatud", "reg-tootud", "tootuse-maar", "koondamisteated"))
    L = h.lisa
    # Pealkiri on arv, mis uueneb iga kuu (Kadri 24.12.2026: ees on see, mis muutub); hõive avatud ametites (kord aastas) on allpool
    m1, m0, rr = une.vaartus, une.lisa["eel"], reg.lisa["rida"]
    reg_suund = "vähem" if rr[-1][1] < rr[-13][1] else "rohkem"
    h1 = (f'Töötuse määr {"tõusis" if m1 > m0 else "langes"} aastaga {pr(m0)}%-lt <b>{pr(m1)}%-ni</b>' if m1 != m0
          else f'Töötuse määr on <b>{pr(m1)}%</b>, sama suur kui aasta varem')
    lause = (f'Töötukassas on arvel {reg_suund} töötuid kui aasta tagasi. Tehisaru mõju nendest arvudest ei näe: ametite '
             f'statistika lõpeb {L["a1"]}. aastaga ja {tana.year}. aasta koondamised ei ole selles veel sees.')
    out = [pea(h1, lause, [(une.allikas, une.url, une.periood), (reg.allikas, reg.url, reg.periood)],
               kys("too")[3])]
    J_ = ko.lisa["juhtumid"]
    # Oma ameti otsing on avalehel (15.12.2026 kaks ust); siin oli sama plokk teist korda ja lehe enda vastus algas
    # alles 1540 px kõrguselt. Nüüd on siin üks rida lingiga (iseseisev ring 2, 23.12.2026).
    # Kadri 15.12.2026: uudised on ainult uudiste lehel, mitte küsimuste lehtedel.
    out.append('<p class="oma-amet">Otsid oma ametit? <a href="index.html#minu-amet">Vali see avalehel</a> ja näed, kui palju '
               'selle ülesandeid saab tehisaru teha, mida õppida ja kuhu liikuda.</p>')

    # 3. Hõive avatud ja teistes ametites (kord aastas); lisatakse töötuse ja koondamiste järel
    a0, a1 = L["a0"], L["a1"]
    rida = [("Avatud ametid", L["av"], "ILO aste 1–4"), ("Teised ametid", L["mu"], "tehisaru puudutab üksikuid ülesandeid või ei puuduta")]
    vahe = abs(L["av"] - L["mu"])
    if L["av"] >= 0 and L["mu"] >= 0:
        algus = f'Hõive kasvas {L["a0"]}–{L["a1"]} avatud ametites <b>{pr(L["av"], 1)}%</b> ja teistes {pr(L["mu"], 1)}%. '
    else:
        algus = f'Hõive muutus {L["a0"]}–{L["a1"]} avatud ametites <b>{mtekst(L["av"], 1)}</b> ja teistes {mtekst(L["mu"], 1)}. '
    vastus = (algus
              + ("Vahe jääb valimivea piiri sisse." if vahe < PIIR_HOIVE_PR else "Vahe on suurem kui valimivea piir."))
    hoive = (jaotis("hoive", "Kas avatud ametites on tööd vähem?", vastus,
                      f'<div class="kaks">{figuur(f"Hõivatute arvu muutus {a0}–{a1}, %", "Eesti, 15–74-aastased hõivatud; ametirühmad, mille arvu Eurostat avaldab mõlemal aastal. ChatGPT tuli 2022. aasta lõpus.", J.muutus(rida, -6, 6, "Hõive muutus avatud ja teistes ametites", fookus=0), [("Eurostat, lfsa_egai2d", h.url, ""), ("ILO 2025", "https://webapps.ilo.org/static/english/intserv/working-papers/wp140/index.html", "")])}'
                      f'<div>{nr_kast(h, True)}</div></div>',
                      ei_naita="Põhjust. Eesti majandus oli 2023–2024 langusel ja see mõjutas harusid eri moodi. Avatus ütleb, mida tehisaru suudab teha, mitte seda, kas töö kaob.",
                      lisa=f'<p>Kõige avatumates ametites (aste 3–4) töötas {a1}. aastal {pr(L["korge"], 0)}% hõivatutest (Eurostat, ametirühmade kaupa). '
                           f'Avalehel on sama näitaja {pr(A["kokkupuude"]["osa"]["3"] + A["kokkupuude"]["osa"]["4"], 0)}%: see on arvutatud '
                           f'Statistikaameti 2022. aasta palgastruktuuri andmetest ameti täpsusega ja hõlmab ainult palgatöötajaid. '
                           f'Ameti avatus on ILO hinnang ülesannete kaupa '
                           f'Poola ametiklassifikaatori järgi; Eesti ametite sisu võib erineda. Alla {PIIR_HOIVE_PR}% vahet seire Eesti kohta ei tõlgenda, '
                           f'sest tööjõu-uuring on valikuuring ja Statistikaamet ametirühmade usalduspiire selles tabelis ei avalda.</p>'))

    # 1. Töötus ja vabad kohad (iga kuu)
    out.append(jaotis("tootus", "Kas töötuid on rohkem?",
                      tootuse_vastus(reg, une),
                      f'<div class="kaks">{figuur("Registreeritud töötud kuu lõpus", f"{kp(rr[0][0])} – {kp(rr[-1][0])}", J.joon(rr, f"Registreeritud töötuid {reg.tekst}, aasta varem {arv(next(n for k, n in rr if k == rr[-13][0]))}", x_silt=kp, y_silt=arv), [(reg.allikas, reg.url, "")])}'
                      f'<div>{nr_kast(reg, True)}{nr_kast(une)}'
                      f'<p>Register loendab Töötukassas arvel olijaid. Tööjõu-uuring arvab töötuks ka need, kes otsivad tööd, aga arvel ei ole.</p>'
                      f'<p class="viide">Kus on praegu vabu kohti: <a href="liikuda.html#vabad">„{kys("liikuda")[2]}“</a>.</p></div></div>',
                      ei_naita="Seda, kas keegi kaotas töö tehisaru tõttu. Töötus sõltub kogu majandusest."))

    # 2. Koondamised (iga päev)
    kr = [f'<li><b>{e(j["ettevote"])}</b> · {e(j.get("sektor", ""))}<small>{kp(j["kuupaev"])} · '
          f'{e(JATK.sub("", j.get("arv_tekst") or "") or (arv(j["arv_eestis"]) if j.get("arv_eestis") else ""))} · {koondamise_lingid(j)}</small></li>'
          for j in sorted(J_, key=lambda j: j["kuupaev"], reverse=True)]
    rows = "".join(kr[:12]) + (f'<li class="lisa"><details><summary>Näita kõiki ({len(kr)})</summary><ul class="loend">{"".join(kr[12:])}</ul></details></li>' if len(kr) > 12 else "")
    out.append(jaotis("koondamised", "Kes koondab?",
                      f'Meedias teatati {tana.year}. aastal <b>{ko.tekst} Eesti koondamisest</b>. Ametite hõive statistikasse jõuavad need {tana.year + 1}. aastal; registreeritud töötute arvus võib osa juba olla.',
                      f'<div class="kaks"><ul class="loend">{rows}</ul><div>{nr_kast(ko)}</div></div>',
                      ei_naita="Koondamise põhjust. Ettevõtete selgitused tehisaru rolli kohta ei ole usaldusväärsed, seepärast seire neid ei loenda ega näita."))

    out.append(hoive)

    # 4. Dateeritud ennustused (enne 23.12.2026 lehel „Mida see suudab?“): enamik neist käib töökohtade kohta
    out.append(ennustused(A, tana))
    return "".join(out), h1


# ---------------------------------------------------------------- Kuidas töö muutub?

VANUS = {"Y16_24": "16–24", "Y25_34": "25–34", "Y35_44": "35–44", "Y45_54": "45–54", "Y55_64": "55–64", "Y65_74": "65–74"}
# Statistikaameti IT1490 tegevusalad (EMTAK 2025). 15.12.2026 parandus: siin olid EMTAK 2008 nimed (K = „Finants ja
# kindlustus“), aga EMTAK 2025 K on side ja programmeerimine, N kutse- ja teadustegevus, M kinnisvara, O haldus- ja
# abitegevused. Valik näitab vahemikku kõige suuremast kõige väiksemani; IKT kokku jääb välja, sest see liidab K, J jt.
ALAD = {"K": "Side, programmeerimine ja muu infoalane tegevus", "N": "Kutse-, teadus- ja tehnikaalane tegevus",
        "J": "Kirjastamine, ringhääling ja sisu tootmine", "M": "Kinnisvara", "G": "Hulgi- ja jaekaubandus", "F": "Ehitus",
        "E": "Vesi ja jäätmed"}


def oppijad_ja_tootud(A, k):
    """Õppijad ja töötud (Kadri „jah kõik“ 13.12.2026: päris saidi leht „Õppijad ja tööotsijad“ tuleb siia).
    Sama tabel IT71 ja sama aasta mis vanuserühmadel, seepärast on kõik 16–74-aastased võrdluseks samal joonisel.
    Mõlemad rühmad on küsitluses väikesed; väiksemat muutust kui 2 punkti ei nimetata (ryhmalehed.PIIR_MUUTUS)."""
    from kes_mida_teeb import KASUTAS, OPPES, SA_INIM, Ryhmad
    from ryhmalehed import PIIR_MUUTUS
    R = Ryhmad(A)
    y = R.aasta["IT71"]
    if str(y) not in k.periood:
        raise AndmeViga(f"Õppijad ja töötud: IT71 aasta {y} ei ole sama mis vanuserühmadel ({k.periood})")
    s0, s1 = R.eesti_vaja(KASUTAS, "STUD")
    u0, u1 = R.eesti_vaja(KASUTAS, "UNE")
    o0, o1 = R.eesti_vaja(OPPES, "STUD")
    if u1 - u0 < PIIR_MUUTUS:
        raise AndmeViga("Õppijad ja töötud: lause ütleb, et töötute kasutus kasvas, aga muutus on alla piiri")
    read = [("Õppijad", s1, f"aasta varem {pr(s0, 0)}%"), ("Töötud", u1, f"aasta varem {pr(u0, 0)}%"),
            ("Kõik 16–74-aastased", k.vaartus, "võrdluseks")]
    url = SA_INIM.format("IT71")
    # Joonisel fookusvärvi pole: jaotise fookus on h2 noorte number (üks fookus vaate kohta). Töötute arv on tekstis paksult.
    # Joonis eraldi muutujas: Python 3.10 ei luba f-stringi sees sama jutumärki ega pesastatud f-stringi (PR #152)
    joonis = figuur("Kasutas tehisaru, % rühmast", f"Eesti, {y}, mittetöötavad õppijad ja töötud",
                    J.ribad(read, 100, f"Õppijad {pr(s1, 0)}%, töötud {pr(u1, 0)}%"),
                    [("Statistikaamet, IT71", url, "avaldatud " + kp(R.kuup["IT71"]))])
    return (f'<div class="kaks" style="margin-top:24px">{joonis}'
            f'<div><p>Õpingutes kasutas tehisaru <b>{pr(o1, 0)}%</b> õppijatest, aasta varem {pr(o0, 0)}%.</p>'
            f'<p class="allikas">Õppijad on mittetöötavad õpilased ja üliõpilased; töötav õppija on hõivatute seas. '
            f'Töötud on need, kes küsitluses nii vastasid, mitte Töötukassas arvel olijad. Mõlemad rühmad on küsitluses väikesed, '
            f'seepärast on numbrid suurema veaga.</p></div></div>')


def kasutus(A, N, tana):
    t, k, ikt, ett, gh = (N[i] for i in ("tooalane-kasutus", "kasutus-koik", "ikt-tool", "ettevotted", "github-agendid"))
    rida = dict(t.lisa["rida"])
    y1 = max(rida)
    h1 = f'Tööl kasutab tehisaru <b>{pr(rida[y1], 0)}% Eesti hõivatutest</b>, aasta varem {pr(rida[y1 - 1], 0)}%'
    lause = (f'IKT-spetsialistidest kasutas tehisaru tööl {ikt.tekst} ja teistest {pr(ikt.lisa["muu"], 0)}% ({ikt.periood}). '
             f'Ettevõtetest kasutab tehisaru {pr(ett.vaartus, 0)}%.')
    # Lauses on kolme allika arvud; allikareal on kõik kolm (kontrollija leid 23.12.2026: 88% ja 47% ei ole IT71-s)
    out = [pea(h1, lause, [(t.allikas, t.url, f"uuendatud {kp(t.uuendatud)}"), (f"IKT-spetsialistid: {ikt.allikas}", ikt.url, ""),
                           (f"ettevõtted: {ett.allikas}", ett.url, "")], kys("kasutus")[3])]

    # Enne 24.12.2026 kordas see jaotis lehe pealkirja (33% → 49%). Lugeja küsib oma ameti kohta: Eurostat avaldab sama
    # küsitluse vastused ametirühma järgi. Rühmade nimed on samad mis Töölaual (kes_mida_teeb.INIMESED).
    am = ikt.lisa["ametid"]
    kontor, kasi, koik_h = (am[r] for r in ("ISCO0_5", "ISCO6_9", "SAL_SELF_FAM"))
    tulbad = J.ribad([("Kontori- ja teenindusametid", kontor, "juhid, spetsialistid, ametnikud, teenindajad"),
                      ("Oskus- ja lihttööametid", kasi, "oskustöölised, masinaoperaatorid, lihttöölised, põllumajandus"),
                      ("Kõik hõivatud", koik_h, "võrdluseks")], 100,
                     f"Kontori- ja teenindusametid {pr(kontor, 0)}%, oskus- ja lihttööametid {pr(kasi, 0)}%, kõik hõivatud {pr(koik_h, 0)}%",
                     k=0, fookus=0)
    joonis = figuur("Kasutas tööl tehisaru, % ametirühma hõivatutest", f"Eesti, {ikt.periood}, 16–74-aastased", tulbad,
                    [(ikt.allikas, ikt.url, f"uuendatud {kp(ikt.uuendatud)}")])
    out.append(jaotis("tool", "Kui palju minu ametis tehisaru kasutatakse?",
                      f'Kontori- ja teenindusametites kasutab tehisaru tööl <b>{pr(kontor, 0)}%</b>, oskus- ja lihttööametites {pr(kasi, 0)}%.',
                      f'<div class="kaks">{joonis}'
                      f'<div>{nr_kast(t, suur=False)}</div></div>',
                      ei_naita="Seda, kui palju ja milleks inimene tehisaru kasutab. Üks kord kolme kuu jooksul läheb arvesse samamoodi nagu igapäevane kasutus."))

    v = k.lisa["vanus"]
    out.append(jaotis("kes", "Kes kasutab ja kes jääb kõrvale?",
                      f'16–24-aastastest kasutab tehisaru <b>{pr(v["Y16_24"], 0)}%</b>, 65–74-aastastest {pr(v["Y65_74"], 0)}%.',
                      f'<div class="kaks">{figuur("Kasutas tehisaru, % vanuserühmast", f"Eesti, {k.periood}, igasugune kasutus", J.ribad([(VANUS[r], x, "") for r, x in v.items()], 100, "Kasutus vanuserühmiti", fookus=0), [(k.allikas, k.url, "")])}'
                      f'<div>{nr_kast(k)}</div></div>' + oppijad_ja_tootud(A, k),
                      ei_naita=('Seda, miks vanemad inimesed kasutavad vähem. Mittekasutamise põhjused on <a href="#pohjused">järgmises jaotises</a>. '
                                "Samuti ei näita see, kas tehisaru kasutati töö otsimiseks: seda küsitluses ei küsita.")))

    out.append(pohjused(A, N))

    alad = sorted(((ALAD[a], x) for a, x in ett.lisa["alad"].items() if a in ALAD), key=lambda r: -r[1])
    # vastus ütleb „kõige rohkem“ ja „kõige vähem“: need peavad olema kõigi põhialade (üks täht) suurim ja väikseim
    pohi = {a: x for a, x in ett.lisa["alad"].items() if len(a) == 1}
    if {max(pohi, key=pohi.get), min(pohi, key=pohi.get)} - set(ALAD):
        raise AndmeViga("IT1490: suurim või väikseim tegevusala ei ole joonise valikus (lehed2.ALAD); vali read uuesti")
    out.append(jaotis("ettevotted", "Kas ettevõtted kasutavad?",
                      f'Vähemalt 10 hõivatuga ettevõtetest kasutas tehisaru <b>{ett.tekst}</b>; kõige rohkem alal „{e(alad[0][0])}“ '
                      f'({pr(alad[0][1])}%), kõige vähem alal „{e(alad[-1][0])}“ ({pr(alad[-1][1])}%).',
                      f'<div class="kaks">{figuur("Kasutas tehisaru, % ettevõtetest", f"Eesti, {ett.periood}, tegevusala järgi (valik)", J.ribad([(n, x, "") for n, x in alad] + [("Kõik ettevõtted", ett.vaartus, "")], 100, "Ettevõtete kasutus tegevusalati", fookus=len(alad)), [(ett.allikas, ett.url, "")])}'
                      f'<div>{nr_kast(ett)}</div></div>',
                      ei_naita="Seda, kas tehisaru on igapäevatöös või alles katsetamisel. Küsitluses loetakse kasutajaks iga ettevõte, kes tehisaru kuidagi kasutas."))

    W = wef()
    we = W["eesti"]
    wa = N["wef-ee-automatiseerib"]
    strat = "".join(f"<li>{e(x)}</li>" for x in we["strateegiad"])
    out.append(jaotis("tooandjad", "Kuidas tööandjad tehisaru kasutada kavatsevad?",
                      f'Eestis tegutsevatest suurettevõtetest <b>{wa.tekst}</b> kavatseb tehisarust kasu saada eelkõige olemasolevaid ülesandeid automatiseerides.',
                      f'<div class="kaks"><div>{nr_kast(wa, True)}</div><div>'
                      f'<p>Kõige sagedasemad plaanid töötajate kohta:</p><ol class="loend">{strat}</ol>'
                      f'<p>Väljasttellimist kavatseb suurendada {we["valjasttellimine_pr"]}%, mis on 55 riigi suurim osa.</p>'
                      f'<p class="allikas">Allikas: <a href="{e(W["pdf"])}">WEF, Future of Jobs Report 2027</a>, lk {we["lk"]} ja 5. peatükk.</p>'
                      f'<p>Väiksemate ettevõtete huvi näitab EIS-i tehisaru kasutuselevõtu toetus: 20 000 eurot projektile, eelarve 2 miljonit eurot. '
                      f'Taotlemine avati ja suleti 24.08.2026 kell 16. Taotlusi tuli 223 ja toetuse sai 100 projekti.</p>'
                      f'<p class="allikas">Allikas: <a href="https://eis.ee/teenused/tehisaru-toetus/">EIS</a>; '
                      f'<a href="{EESTIAI_KOKKUVOTE}">Eesti.ai projektide kokkuvõte, 10.12.2026</a>.</p>'
                      f'<p class="viide">Võrdlus maailmaga on lehel <a href="liikuda.html#tooandjad">„{kys("liikuda")[2]}“</a>.</p>'
                      f'</div></div>',
                      ei_naita=("Seda, mis juhtub töötajatega. Automatiseerimine võib tähendada vähem tööd või teisi ülesandeid, küsitlus seda ei erista. "
                                "EIS-i toetus nõuab ettevõttelt prototüüpi ja mõõdetud mõju, töötajate koolitust see ei nõua."),
                      ))

    out.append(jaotis("it", "Mis muutub arendajate töös?",
                      f'IKT-spetsialistidest kasutas tehisaru tööl <b>{ikt.tekst}</b>. GitHubis alustas agent septembris üle {gh.tekst} koodimuudatustest.',
                      f'<div class="kaks"><div>{nr_kast(ikt, True)}</div><div>{nr_kast(gh)}</div></div>',
                      ei_naita="Eesti arendajate eraldi numbrit. Eurostat avaldab IKT-spetsialistide kasutuse riigi kaupa; GitHubi number on kogu maailma kohta."))
    out.append(mudelid_jaotis(A, N))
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


OSKA_IKT_URL = "https://oska.kutsekoda.ee/ikt-spetsialistide-hoive-valjaspool-ikt-sektorit-veidi-kasvab/"


def _vordle(uus, vana):
    """„vähem kui“ / „rohkem kui“ / „umbes sama palju kui“: alla PIIR_HOIVE_PR protsendi suurust vahet ei tõlgendata."""
    p = (uus / vana - 1) * 100
    return "vähem kui" if p <= -PIIR_HOIVE_PR else "rohkem kui" if p >= PIIR_HOIVE_PR else "umbes sama palju kui"


def oska_ikt(uudised):
    """Loendirida OSKA 10.12.2026 IKT-aruande arvudega (noorte hõive, lõpetajate tööleasumine, prognoos). Arvud on lehel
    ainult siis, kui uudiste loendi kontrollitud kirjes on samad arvud; muidu tuleb rida ilma arvudeta ja ehitus ei kuku."""
    u = next((x for x in uudised if x.get("url") == OSKA_IKT_URL and x.get("kontrollitud")), None)
    link = f'<a href="{OSKA_IKT_URL}">OSKA aruanne, 10.12.2026</a>'
    at, po = (u or {}).get("arv_tekst", ""), (u or {}).get("pohjus", "")
    if "−23,5%" in at and "−3,6%" in at and "+7,7% aastaks 2029" in at and "ligi 48%" in po:
        return ('<li><b>Noored ja prognoos.</b> Alla 25-aastaste hõive IKT-ametites vähenes 23,5% aastatel 2022–2025 (kogu tööturul 3,6%) '
                'ja 2023. aasta IKT-lõpetajatest töötas kaks aastat hiljem erialal ligi 48% (varem 53–57%). '
                'IKT-spetsialistide koguhõive kasvab prognoosi järgi 2029. aastaks 7,7%.'
                f'<small>{link}: arvutused ja prognoos on OSKA omad, seire ei ole neid algandmetest kontrollinud</small></li>')
    return (f'<li><b>Noored.</b> Alla 25-aastaste hõivet IKT-ametites ja IKT-lõpetajate tööleasumist kirjeldab {link}.'
            '<small>Seire ei ole neid arve algandmetest kontrollinud</small></li>')


def it_liikuda(A, N, O):
    """„Kas IT-sse tasub liikuda?“ (Kadri otsus A4, 21.12.2026 „Kas IT-d tasub õppida?“; 23.12.2026 sama küsimus kolmelt
    lehelt ühes kohas): töökohtade ja lõpetajate arv, mujal elavad numbrid viitena. Arvamust ega soovitust plokk ei anna; ütleb, mida Eesti andmed ei näita (algajate värbamine)."""
    lp, it, kas = N["ikt-lopetajad"], N["ikt-spetsialistid"], N["ikt-tool"]
    ope = lp.lisa["ope"]
    lop = ope["lopetajad"]
    y0, y1 = min(lop), max(lop)
    suurim = lop[y1] == max(lop.values()) and list(lop.values()).count(lop[y1]) == 1
    rida = dict(it.lisa["rida"])
    mu = (rida[int(it.periood)] / rida[2022] - 1) * 100
    selge = abs(mu) >= PIIR_HOIVE_PR
    vastus = (f'<b>IKT tippspetsialiste oli {it.periood}. aastal {it.tekst}</b>'
              + (', 2022. aastast ei ole see arv selgelt muutunud.' if not selge else
                 f', {pr(abs(mu))}% {"rohkem" if mu > 0 else "vähem"} kui 2022. aastal.')
              + (f' IKT õppevaldkonna lõpetajate arv on viimase {len(lop)} aasta suurim.' if suurim else ""))

    joonis = figuur("IKT õppevaldkonna lõpetajad kõrghariduses", f"Kõik õppetasemed kokku, {y0}–{y1}; aasta on õppeaasta lõpp",
                    J.joon([(str(y), v) for y, v in sorted(lop.items())],
                           f"IKT õppevaldkonna kõrghariduse lõpetajaid oli {y0}. aastal {arv(lop[y0])} ja {y1}. aastal {arv(lop[y1])}",
                           y_silt=arv, w=400, h=150, y0=0), [(lp.allikas, lp.url, "")])

    kv = kaart.kuulutused_valdkonniti(O)["valdkonnad"].get("Infotehnoloogia")
    aknad = kasvavad.portaalide_aknad()
    read = [f'<li><b>Tehisaru.</b> {viide(kas, f"IKT-spetsialistidest kasutas seda tööl {kas.tekst}")}, '
            f'teistest hõivatutest {pr(kas.lisa["muu"], 0)}%.<small><a href="{e(kas.url)}">{e(kas.allikas)}</a>, {e(kas.periood)}</small></li>',
            '<li><b>Oskused.</b> Kahe katse tulemused lähevad lahku: '
            f'<a href="suund.html#arendajale">„Mis muutub arendaja oskustes?“</a><small>Katsed ja IT-kuulutuste loendus on lehel „{kys("suund")[2]}“</small></li>']
    if kv:
        read.insert(0, f'<li><b>Kuulutused.</b> {kv["k"]}<small><a href="{CV_URL}">CV.ee</a>, seire loendus (<a href="{KUULUTUSTE_ARVUD}">iga päeva arvud</a>). Signaal, mitte statistika: kuulutus ei ole töökoht'
                    + (f' ja seire on portaale lugenud alates {kp(aknad[1][0])}' if aknad else '') + '</small></li>')
    read.append(oska_ikt(faktiread(A)))

    # Üksikasjad: õppetasemed ja vastuvõtt (HT301) ning Eurostati vanuserühmad. Eurostati arve ei võrrelda TT2109 arvuga.
    T, vv = ope["tasemed"], ope["vastuvoetud"]
    lisa = ""
    if T:
        osad = [(T["bakalaureus"], "bakalaureuseõppest"), (T["magister"] + T["integreeritud"], "magistriõppest"),
                (T["rakendus"], "rakenduskõrgharidusõppest"), (T["doktor"], "doktoriõppest")]
        osad = [f"{arv(n)} {nimi}" for n, nimi in osad if n]
        lisa += (f'<p>{y1 - 1}/{y1}. õppeaasta lõpetajatest oli {", ".join(osad[:-1])} ja {osad[-1]}. '
                 + (f'Kõigist kõrghariduse lõpetajatest ({arv(ope["koik_lopetajad"])}) oli IKT õppevaldkonnast '
                    f'{pr(lop[y1] / ope["koik_lopetajad"] * 100, 0)}%. ' if ope["koik_lopetajad"] else "")
                 + (f'IKT õppevaldkonda võeti {max(vv)}/{max(vv) + 1}. õppeaastal vastu {arv(vv[max(vv)])} inimest'
                    + (f' (aasta varem {arv(vv[max(vv) - 1])})' if max(vv) - 1 in vv and max(vv) - 1 >= 2023 else "")
                    + '. Varasemate aastatega seda arvu ei võrrelda: alates 2023/2024. õppeaastast loetakse vastuvõetuks '
                      'ka need, kes ei alusta esimeselt kursuselt.' if vv else "") + '</p>')
    no, va = ope["noored"], ope["vanemad"]
    if no and va and max(no) == max(va):
        e1 = max(no)
        aastad = [y for y in sorted(no) if y in va and y >= e1 - 6]
        rows = "".join(f'<tr{" class=f" if y == e1 else ""}><td>{y}</td><td class="v">{tuhat(no[y][0])}</td>'
                       f'<td class="v">{tuhat(va[y][0])}</td></tr>' for y in aastad)
        vrd = [y for y in (2022, 2019) if y in no and y in va and y < e1]
        laused = ""

        def vrdlus(r):
            # sama võrdlussõna kahe aasta kohta öeldakse üks kord („rohkem kui 2022. aastal (…) ja 2019. aastal (…)“)
            sonad = [_vordle(r[e1][0], r[y][0]) for y in vrd]
            return " ja ".join(("" if i and s_ == sonad[i - 1] else s_ + " ") + f"{y}. aastal ({tuhat(r[y][0])})"
                               for i, (y, s_) in enumerate(zip(vrd, sonad)))
        if vrd:
            laused = (f'Eurostati järgi oli Eestis {e1}. aastal {tuhat(no[e1][0])} IKT-spetsialisti vanuses 15–34: {vrdlus(no)}. '
                      f'Vanuses 35–74 oli neid {tuhat(va[e1][0])}: {vrdlus(va)}. ')
        katkestus = sorted({y for y in aastad for r in (no, va) if "b" in r[y][1]})
        hinnang = sum(1 for y in aastad for r in (no, va) if "e" in r[y][1])
        marge = ""
        if hinnang:
            marge = (f'Tabeli {2 * len(aastad)} arvust {hinnang} on Eurostati märke järgi hinnangud'
                     + (f' ja {", ".join(str(y) for y in katkestus)}. aastal on aegreas katkestus' if katkestus else "") + '. ')
        lisa += (f'<p>{laused}See ei näita värbamist: töötaja, kes saab 35-aastaseks, liigub nooremast rühmast vanemasse. '
                 f'Rühmad on väikesed, nii et ühe aasta muutus võib olla valimi kõikumine. {marge}'
                 f'Eurostati määratlus hõlmab rohkem ameteid kui Statistikaameti ametirühm 25, seepärast ei võrrelda neid arve '
                 f'ülal oleva IKT tippspetsialistide arvuga.</p>'
                 f'<div class="tbl"><table><thead><tr><th>Aasta</th><th class="v">15–34-aastased</th><th class="v">35–74-aastased</th></tr></thead>'
                 f'<tbody>{rows}</tbody></table></div>'
                 f'<p class="allikas">Allikas: <a href="{e(lp.url)}">{e(lp.allikas)}</a> (õppetasemed ja vastuvõtt); '
                 f'<a href="https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspa/default/table">Eurostat, isoc_sks_itspa</a> '
                 f'(hõivatud IKT-spetsialistid Eestis, uuendatud {kp(ope["es_uuendatud"])}).</p>')
    elif lisa:
        lisa += f'<p class="allikas">Allikas: <a href="{e(lp.url)}">{e(lp.allikas)}</a>.</p>'

    return jaotis("it", "Kas IT-sse tasub liikuda?", vastus,
                  f'<div class="kaks it-kaks"><div>{joonis}{nr_kast(lp)}</div><div>{nr_kast(it, True)}<ul class="loend it-neli">{"".join(read)}</ul></div></div>',
                  ei_naita=("Seda, kas algajaid võetakse tööle. Statistika näitab töötajate arvu, mitte värbamisi, ja seire ei loenda, "
                            "mitu IT-kuulutust otsib algajat."),
                  lisa=lisa, lisa_pealkiri="Õppetasemed ning noored ja vanemad IKT-spetsialistid")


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
                      kihid_html(K),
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
        k_vastus = (f'Valdkondades, kus on vähemalt {min_n} loetavat kuulutust, nimetab tehisaru {pr(min(osad), 0)}–{pr(max(osad), 0)}% kuulutustest. '
                    f'IT-kuulutusi oli sel päeval loetavaid {kk.lisa["n_it"]}, eraldi osakaaluks on seda liiga vähe.')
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


# ---------------------------------------------------------------- Kuhu liikuda?

def ametiryhmad_jaotis(am):
    """Kasvanud ja kahanenud ametirühmad (Statistikaamet TT2109). Kuni 23.12.2026 lehe „Mida õppida?“ viimane jaotis."""
    kv = am.lisa["kv"]
    rr = sorted(am.lisa["kasv"] + kv["langus"], key=lambda r: -r["p"])
    read = [(r["nimi"], r["p"], f'{"avatud" if r["avatud"] >= 50 else "vähe avatud"} · {pr(r["v1"])} tuh'
             + (" · ühe aastaga" if r["hype"] else "")) for r in rr]
    yhe = am.lisa["hype"]
    enim = max(am.lisa["kasv"], key=lambda r: r["d"])
    return jaotis("ametid", "Millistes ametites on tööd juurde tulnud?",
                  f'Hõive kasvas {am.periood} selgelt <b>{am.tekst} ametirühmas</b>, neist {sum(r["avatud"] < 50 for r in am.lisa["kasv"])} on tehisarule vähe avatud. '
                  f'Kõige rohkem inimesi lisandus rühma „{e(enim["nimi"])}“: {tuhat(enim["v0"])}-lt {tuhat(enim["v1"])}-le.',
                  f'<div class="kaks">{figuur(f"Hõive muutus {am.periood}, %", "Ametirühmad, kus muutus oli vähemalt 2000 inimest ja 10%; „avatud“ = üle poole töötajatest on ILO astmega 1–4 ametites", J.muutus(read, -40, 45, "Selgelt kasvanud ja kahanenud ametirühmad", k=0, fookus=rr.index(enim)), [(am.allikas, am.url, "")])}'
                  f'<div>{nr_kast(am, True, suur=False)}</div></div>',
                  ei_naita="Seda, kas muutus jätkub või kas nendesse ametitesse on lihtne liikuda."
                  + (f' Märkega „ühe aastaga“ {"rühmas" if len(yhe) == 1 else "rühmades"} ({", ".join(r["nimi"].lower() for r in yhe)}) tuli üle {pr(kasvavad.HYPE_OSA * 100, 0)}% '
                     f'muutusest aastaga {am.lisa["R"]["uusim"] - 1}–{am.lisa["R"]["uusim"]}; see võib olla valimi kõikumine.' if yhe else ""))


def vabad_kohad(n):
    """Vabad ametikohad tegevusala järgi (PAV011). Osa alade arvu Statistikaamet ei avalda; lause „kõige rohkem“ on lubatud
    ainult siis, kui avaldamata alad kokku on väiksemad kui suurim avaldatud ala."""
    alad = n.lisa["alad"]
    suurim = max(alad, key=lambda r: r["arv"])
    peidus = n.vaartus - sum(r["arv"] for r in alad)
    if peidus < 0:
        raise AndmeViga("PAV011: tegevusalade summa on suurem kui kokku")
    kindel = suurim["arv"] > peidus
    read = [(r["nimi"], r["arv"], (f'varem {arv(r["eel"])} kohta' if r["eel"] is not None else "varem ei avaldatud")
             + (f' · tööle võeti {arv(r["voeti"])}' if r["voeti"] is not None else "")) for r in sorted(alad, key=lambda r: -r["arv"])]
    lopp = (int(suurim["arv"]) // 500 + 1) * 500
    # Muutus ees (Kadri 24.12.2026): kus kohti juurde tuli. Suurim ala jääb samasse vastusesse, sest seda näitab ka joonis.
    juurde = sorted((r for r in alad if r["eel"] is not None and r["arv"] > r["eel"]), key=lambda r: r["eel"] - r["arv"])
    vastus = (f'{n.periood.replace("kvartal", "kvartalis")} oli {"kõige rohkem vabu ametikohti" if kindel else "avaldatud aladest kõige rohkem vabu ametikohti"} '
              f'alal „{e(suurim["nimi"])}“: <b>{arv(suurim["arv"])} kohta {n.tekst}-st</b>.')
    if juurde:
        j = juurde[0]
        vastus += (f' Aastaga lisandus neid avaldatud aladest kõige rohkem alal „{e(j["nimi"])}“: {arv(j["eel"])} → {arv(j["arv"])}.')
    return jaotis("vabad", "Kus on praegu vabu kohti?", vastus,
                  f'<div class="kaks">{figuur("Vabad ametikohad tegevusala järgi", f"Eesti, {n.periood}; hallis reas on vabade kohtade arv aasta varem ja kvartali jooksul tööle võetud inimesed", J.ribad(read, lopp, "Vabad ametikohad tegevusala järgi", uhik="", fookus=0), [(n.allikas, n.url, "")])}'
                  f'<div>{nr_kast(n, True)}</div></div>',
                  ei_naita="Ametit ega palka: statistika on tööandja tegevusala järgi. "
                           "Osa alade vabade kohtade arvu Statistikaamet ei avalda, need alad jäävad joonisest välja.")


def liikuda(A, N, tana):
    """Kas vahetada ametit ja kuhu (projekti juhise eesmärk, 23.12.2026). Kuni 3. ringini oli vastus kolmel lehel."""
    am, vk = N["kasvavad-ametid"], N["vabad-kohad"]
    import minu_amet as M
    kasv = am.lisa["kasv"]
    vahe = sum(r["avatud"] < 50 for r in kasv)
    if vahe * 2 <= len(kasv):
        raise AndmeViga("Leht „Kuhu liikuda?“ ütleb, et enamik kasvanud rühmi on tehisarule vähe avatud; andmed seda ei näita")
    # Ees on see, mis muutub kord kvartalis ja sagedamini; hõive ametirühmade kaupa uueneb kord aastas ja on allpool
    # (Kadri 24.12.2026: põhifookuses on see, mis muutub kiiresti ja on samas oluline).
    eel = eelmine(vk)[1]
    p = (vk.vaartus / _arvuks(eel) - 1) * 100
    if round(abs(p)) == 0:
        h1 = f'Vabu ametikohti oli sama palju kui aasta varem: <b>{vk.tekst}</b>'
    else:
        h1 = f'Vabade ametikohtade arv {"kasvas" if p > 0 else "vähenes"} aastaga <b>{pr(abs(p), 0)}%</b>'
    lause = (f'{vk.periood.replace("kvartal", "kvartalis")} oli neid {vk.tekst}, aasta varem {eel}. '
             'Allpool on vabad kohad tegevusala järgi, IT kohta ka värsked kuulutused, ja ametid, kus töötajaid on aastatega juurde tulnud.')
    out = [pea(h1, lause, [(vk.allikas, vk.url, f"uuendatud {kp(vk.uuendatud)}")], kys("liikuda")[3])]
    out.append('<p class="oma-amet">Otsid enda ametile lähedasi ameteid? <a href="index.html#minu-amet">Vali oma amet avalehel</a>: '
               'kaart näitab ametirühmi, mille oskused kattuvad sinu ameti oskustega. '
               f'Töötukassa <a href="{M.TK_NOUSTAMINE}">karjäärinõustamine</a> on tasuta ka töötavale inimesele.</p>')
    kk = N.get("it-kuulutused-ai") or N["kuulutused-ai"]
    out += [vabad_kohad(vk), it_liikuda(A, N, kk.lisa["O"]), ametiryhmad_jaotis(am)]
    W = wef()
    we = W["eesti"]
    rr_ = [(a["nimi"], a["neto"], "") for a in sorted(we["ametid"], key=lambda a: -a["neto"])]
    kl = {int(r["aasta"]): float(r["tuhat"]) for r in _csv("ee-hoive-ametid-aastad.csv") if r["isco"] == "OC42"}
    kl_y = max(kl)
    kt = next(a for a in we["ametid"] if a["en"] == "Customer service workers")
    out.append(jaotis("tooandjad", "Mida suurettevõtted Eestis ootavad?",
                      f'Eestis tegutsevatest suurettevõtetest <b>{we["kasvu_ootab_pr"]}%</b> ootab, et töötajate arv nende valdkonnas kasvab aastaks 2032. '
                      f'Klienditeenindajate arv väheneb nende hinnangul {abs(kt["neto"])}%.',
                      f'<div class="kaks">{figuur("Oodatav töökohtade netomuutus 2027–2032, %", "Eestis tegutsevad suurettevõtted; ametid, mida nad kõige sagedamini nimetasid", J.muutus(rr_, -30, 40, "Ametite oodatav netomuutus Eestis", k=0, fookus=len(rr_) - 1), wef_allikas(W))}'
                      f'<div>{nr_kast(N["wef-ee-kasv"], True)}'
                      f'<p class="viide">Statistika seni: klienditeenindajaid (ISCO 42) oli Eestis 2022. aastal {pr(kl[2022])}, 2023. aastal {pr(kl[2023])} '
                      f'ja {kl_y}. aastal {pr(kl[kl_y])} tuhat (<a href="{e(TT2109_URL)}">Statistikaamet, TT2109</a>). '
                      f'Nii väikese rühma aastamuutusi tööjõu-uuring täpselt ei mõõda, seepärast seire suunda ei tõlgenda.</p></div></div>',
                      ei_naita=WEF_EI + " Statistikaameti klienditeenindajate rühm ei ole täpselt sama mis WEF-i „customer service workers“.",
                      lisa=wef_vordlus(W), lisa_pealkiri="Võrdlus maailmaga"))
    return "".join(out), h1


# ---------------------------------------------------------------- Oma ettevõte?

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
           uued_jaotis(u), ettevotete_suurus(m), korval_jaotis(N["korval-ettevotjad"]),
           '<p class="viide">Kui paljud ettevõtted sinu tegevusalal tehisaru kasutavad, näed '
           '<a href="index.html#ettevotja">avalehel</a>. EIS-i tehisaru toetuse ja tööandjate plaanid on lehel '
           f'<a href="kasutus.html#tooandjad">„{kys("kasutus")[2]}“</a>.</p>']
    return "".join(out), h1


# ---------------------------------------------------------------- Mudelid, mittekasutamise põhjused ja ennustused

POHJUS = {"I_IUAIR_0": "Puudus vajadus", "I_IUAIR_2": "Puudus oskus", "I_IUAIR_3": "Mure privaatsuse või turvalisuse pärast",
          "I_IUAIR_1": "Ei teadnud tööriistast", "I_IUAIR_4": "Muu põhjus"}


def plaanid(E):
    """Plaanid A–E (Kadri „jah kõik“ 13.12.2026: päris saidi Kristallkuuli alajaotis tuleb klõpsu taha; Kadri 6.12.2026:
    „ei ole vaja liigselt tähelepanu sellele juhtida“). Tähtaega pole, seega seda hinnangut ei saa kontrollida."""
    P = E.get("plaanid")
    if not P:
        return ""
    R = P["read"]
    if sum(r["toenaosus"] for r in R) != 100:
        raise AndmeViga("ennustused.json plaanid: plaanide tõenäosuste summa peab olema 100%")
    if not P["url"].startswith("https://"):
        raise AndmeViga("ennustused.json plaanid: url peab olema https")
    lo, hi = min(R, key=lambda r: r["risk"]), max(R, key=lambda r: r["risk"])
    tod = max(R, key=lambda r: r["toenaosus"])
    rows = "".join(f'<tr{" class=f" if r is tod else ""}><td><b>{e(r["plaan"])}</b> {e(r["mis"])}</td><td>{e(r["aeg"])}</td>'
                   f'<td class="v">{r["toenaosus"]}%</td><td class="v">{r["risk"]}%</td></tr>' for r in R)
    return (f'<p>{e(P["kes"])} ({e(P["roll"])}) hindab riski {lo["risk"]}%-le, kui riigid lepivad kokku, ja {hi["risk"]}%-le, kui riskiga ei tegele keegi. '
            f'<b>Tõenäosus</b> näitab, kui usutavaks ta plaani peab; <b>risk</b> näitab, kui tõenäoliselt haarab tehisaru selle plaani korral inimestelt kontrolli. '
            f'Kõige tõenäolisemaks peab ta plaani {e(tod["plaan"])} ({tod["toenaosus"]}%).</p>'
            f'<div class="tbl"><table><thead><tr><th>Plaan: kui palju tahet on</th><th>Aega ohutusele</th><th class="v">Tõenäosus</th><th class="v">Risk</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>'
            f'<p><b>Eeldus.</b> {e(P["eeldus"])}</p><p><b>Kuidas numbreid lugeda.</b> {e(P["markus"])}</p>'
            f'<p class="allikas">Allikas: <a href="{e(P["url"])}">{e(P["allikas"])}</a>. Tähtaega pole, seega ei saa hinnangut kunagi kontrollida.</p>')


def mudelid_jaotis(A, N):
    """Mudelite võimekuse kasv (METR). Kuni 23.12.2026 oli see leht „Mida see suudab?“; kogu pilt on Töölaual."""
    m = N["metr-kahekordistub"]
    K = m.lisa["K"]
    M = A["mudelite_voimekus"]["metr"]
    v = K["viimane"]
    seis = f'viimane mõõtmine lisatud {kp(M["viimane_mootmine_lisatud"])}, CC BY 4.0, loetud {kp(M["loetud"])}'
    return jaotis("mudelid", "Kui kiiresti tehisaru võimekus kasvab?",
                  f'Mudeli lahendatava ülesande pikkus kahekordistub <b>umbes iga {pr(K["kuid"], 0)} kuu järel</b>. Viimane mõõdetud mudel, '
                  f'{e(v["nimi"])}, lahendas pooltel kordadel ülesande, mis võtab asjatundjalt {e(mudelid.kestus(v["min"]))}.',
                  f'<div class="kaks">{figuur("Kui pika ülesande mudel pooltel kordadel lahendab", "Iga punkt on mudel, mis oli ilmumisel METR-i mõõdetutest parim; logaritmiline skaala", J.metr(K["mud"], "Ülesande pikkus kasvab ühtlases tempos"), [(M["allikas"], M["url"], seis)])}'
                  f'<div>{nr_kast(m, True)}</div></div>',
                  ei_naita=f'Seda, kas mudel teeb sama töö töökohal: test mõõdab tarkvaraülesandeid, mitte vastuste õigsust igapäevatöös. '
                           f'Üle {round(K["ebakindel"] / 60)} tunni pikkuste ülesannete mõõtmist peab METR ise ebakindlaks.')


def pohjused(A, N):
    """Miks osa inimesi tehisaru ei kasuta. Kuni 23.12.2026 oli sama küsitluse vastus kahel lehel (oskuse puudus ja mure
    privaatsuse pärast). Kaks numbrit on eri jagajaga: kõik 16–74-aastased ja hõivatud; jagaja on iga numbri nimes."""
    pv, puud = N["privaatsus"], N["oskuse-puudus"]
    read = sorted(((POHJUS[kk], x, "") for kk, x in pv.lisa["pohj"].items()), key=lambda r: -r[1])
    if read[0][0] != POHJUS["I_IUAIR_0"]:
        raise AndmeViga("IT72: vastus ütleb, et kõige sagedasem põhjus on vajaduse puudumine; andmed seda ei näita")
    return jaotis("pohjused", "Miks osa inimesi tehisaru ei kasuta?",
                  f'Kõige sagedasem põhjus on, et <b>vajadust polnud ({pr(read[0][1])}%)</b>. '
                  f'Oskuse puudumist nimetas {pr(pv.lisa["pohj"]["I_IUAIR_2"])}%.',
                  f'<div class="kaks">{figuur("Miks tehisaru ei kasutatud, % 16–74-aastastest", f"Eesti, {pv.periood}; küsiti mittekasutajatelt, mitu põhjust võis valida", J.ribad(read, 30, "Mittekasutamise põhjused", k=1, fookus=POHJUS["I_IUAIR_0"]), [(pv.allikas, pv.url, "")])}'
                  f'<div>{nr_kast(puud)}{nr_kast(pv)}</div></div>',
                  ei_naita="Seda, kas kasutajad oskavad tehisaru hästi kasutada või usaldavad selle vastuseid. Põhjust küsitakse ainult mittekasutajatelt.")


def ennustused(A, tana):
    """Tähtajaga ennustused, mida saab hiljem kontrollida (Kadri 5.12.2026). Lehe lõpus: ennustus on arvamus."""
    E = A["ennustused"]
    ees = [x for x in E["ennustused"] if x.get("tahtaeg", "") >= tana.isoformat()[:7]]
    ees.sort(key=lambda x: x["tahtaeg"])
    for x in ees[:8]:  # projekti juhis 23.12.2026: igal ennustusel on algallika link
        if not str(x.get("url", "")).startswith("https://") or not x.get("allikas"):
            raise AndmeViga(f"ennustused.json: ennustusel „{x['id']}“ puudub allikas või https-link")
    rows = "".join(f'<li><b>{e(x["kes"])}</b>: {e(x["mida"])}<small>öeldud {kp(x["oeldud"])} · tähtaeg {kp(x["tahtaeg"])} · {e(x.get("toenaosus", ""))} · '
                   f'<a href="{e(x["url"])}">{e(x["allikas"])}</a></small></li>'
                   for x in ees[:8])
    return jaotis("ennustused", "Mida ennustatakse?",
                  f'Esimese ennustuse tähtaeg on <b>{kp(ees[0]["tahtaeg"])}</b>: siis selgub, kas {e(ees[0]["kes"])} hinnang pidas paika.',
                  f'<ul class="loend">{rows}</ul>',
                  ei_naita="Seda, mis juhtub. Ennustus on arvamus; seire kontrollib tähtaja möödudes, kas see täitus.",
                  lisa=plaanid(E), lisa_pealkiri="Millest risk sõltub: ühe ohutusuurija plaanid A–E")


# ---------------------------------------------------------------- Mida riik otsustab?

def hangete_naited(H):
    """Head näited (Kadri „jah kõik“ 13.12.2026: päris saidi leht „Hangete näited“ tuleb siia klõpsu taha).
    Hea näide = hinnati ka kvaliteeti, pakkumusi oli vähemalt kaks ja hange ei katkenud (sama reegel mis
    sait/hanked_tahvel.Andmed); teadmata väärtus loetakse täitmata tingimuseks."""
    L = H["loend"]
    hea = sorted((r for r in L if r.get("hea") == 3), key=lambda r: r["kp"], reverse=True)
    tais = [r for r in L if (r.get("kv") or 0) > 0 and not r.get("ah") and (r.get("pk") or 0) >= 2 and r.get("kat") is False]
    if len(hea) != len(tais):
        raise AndmeViga(f"Hangete näited: heade näidete arv ({len(hea)}) ei vasta kolmele tingimusele ({len(tais)})")
    teadmata = sum(1 for r in L if r.get("pk") is None)
    a0, a1 = min(r["a"] for r in L), max(r["a"] for r in L)
    def rida(r):  # vanematel TEDi hangetel lingi asemel viitenumber (sama mis päris saidi loendis)
        pealk = f'<a href="{e(r["url"])}">{e(r["t"])}</a>' if r.get("url") else f'{e(r["t"])} (viitenumber {e(r.get("vn") or "")})'
        return (f'<li>{pealk}<small>{e(r["h"])} · {kp(r["kp"])} · {int(r["pk"])} pakkumust · kvaliteedi kaal {pr(r["kv"], 0)}%</small></li>')
    NAHA = 12  # pikk loend: 12 rida, ülejäänud klõpsu taga (disaininõuded)
    read = "".join(rida(r) for r in hea[:NAHA])
    if len(hea) > NAHA:
        read += f'<li><details><summary>Näita kõiki ({len(hea)})</summary><ul class="loend">{"".join(rida(r) for r in hea[NAHA:])}</ul></details></li>'

    return (f'<p><b>{len(hea)} hanget {len(L)}-st</b> ({a0}–{a1}): hinnati ka kvaliteeti, pakkumusi oli vähemalt kaks ja hange ei katkenud. '
            f'See kirjeldab hankeprotsessi, mitte hanke tulemust. Pakkumuste arv on teadmata {teadmata} hankel '
            f'(viimase aasta kohta pole seda registri avaandmetes veel ja osal vanematel hangetel see puudub); sel juhul loetakse tingimus täitmata jäänuks.</p>'
            f'<ul class="loend">{read}</ul>'
            f'<p class="allikas">Allikas: <a href="https://riigihanked.riik.ee/">Riigihangete register</a> ja TED, seire klassifikaator '
            f'(seis {kp(H["seis"]["kuupaev"])}). Uusimad eespool.</p>')


def riigi_uudised(A):
    """Valitud uudised teemaga „riik“, uusim eespool."""
    return sorted((u for u in A["uudised"] if u.get("teema") == "riik"), key=lambda u: u["kuupaev"], reverse=True)


def riigi_andmed(u, kuup, tana=None):
    """Hall rida pealkirja all: kuupäev, asutus ja liik (otsus, eelnõu, aruanne …). tana: lisab ka eesoleva tähtaja."""
    from lehed_uudised import RIIGI_LIIK
    liik = RIIGI_LIIK.get(u.get("riigi_liik") or "", u.get("riigi_liik") or "")
    ees = f' · tähtaeg {kp(u["tahtaeg"])}' if tana and (u.get("tahtaeg") or "") >= tana.isoformat() else ""
    return f'{kp(kuup)} · {e(u.get("asutus") or u.get("allikas", ""))}{" · " + e(liik) if liik else ""}{ees}'


def riigi_rida(u, kuup, tana=None):
    return f'<li><a href="{e(u["url"])}">{e(pealkirja_tekst(u))}</a><small>{riigi_andmed(u, kuup, tana)}</small></li>'


def eesti(A, tana):
    """Mis Eestis viimati otsustati (Kadri 24.12.2026: ees on see, mis muutub). Kuni 25.12.2026 olid need read klõpsu
    taga ELi määruse ajajoone all, mis muutub paar korda aastas. Vastus on uusim otsus; kui otsust ei ole, siis uusim rida.
    Nähtaval on kuni viis uusimat otsust ja eelnõu koos tähtajaga; aruanded ja varasemad read on klõpsu taga."""
    U = riigi_uudised(A)
    if not U:
        return ""
    ulal = next((u for u in U if u.get("riigi_liik") == "otsus"), U[0])
    teised = [u for u in U if u is not ulal and u.get("riigi_liik") in ("otsus", "eelnõu")][:4]
    sisu = f'<p class="viide">{riigi_andmed(ulal, ulal["kuupaev"], tana)}. Allikas: <a href="{e(ulal["url"])}">{e(ulal["allikas"])}</a>.</p>'
    if teised:
        sisu += f'<ul class="loend">{"".join(riigi_rida(u, u["kuupaev"], tana) for u in teised)}</ul>'
    return jaotis("eesti", "Mida Eesti riik viimati otsustas?", e(pealkirja_tekst(ulal)) + ".", sisu,
                  ei_naita="Seda, kas eelnõu vastu võetakse ja kas otsus oma eesmärgi täidab.",
                  lisa=eesti_otsused(A, tana, [ulal, *teised]), lisa_pealkiri="Varasemad otsused, tähtajad ja aruanded")


def eesti_otsused(A, tana, juba=()):
    """Eesti riigi otsused igapäevasest uudistekogumisest, teema „riik“ (Kadri „jah kõik“ 13.12.2026: päris saidi
    „Eesti otsused“ tuleb siia klõpsu taha). Kirjeid ei kanta käsitsi. Ees olevad tähtajad eespool, siis uusimad.
    juba: read, mis on samas jaotises juba nähtaval ja siin ei kordu."""
    rida = riigi_rida
    U = [u for u in riigi_uudised(A) if not any(u is j for j in juba)]
    if not U:
        return ""
    ees = sorted((u for u in U if (u.get("tahtaeg") or "") >= tana.isoformat()), key=lambda u: u["tahtaeg"])
    NAHA = 12
    vana = [u for u in U if u not in ees]
    out = ('<p>Kirjeid ei lisata käsitsi: need tulevad igapäevasest uudistekogumisest (riigiasutuste lehed ja uudisteotsing). '
           'Kogumine ei vaata eelnõude infosüsteemi, nii et kõik eelnõud ei pruugi siia jõuda.</p>')
    if ees:
        out += f'<p><b>Eesolevad tähtajad ({len(ees)})</b></p><ul class="loend">{"".join(rida(u, u["tahtaeg"]) for u in ees)}</ul>'
    out += f'<p><b>{"Varasemad" if juba else "Uusimad"} otsused ja teated</b></p><ul class="loend">{"".join(rida(u, u["kuupaev"]) for u in vana[:NAHA])}'
    if len(vana) > NAHA:
        out += f'<li><details><summary>Näita kõiki ({len(vana)})</summary><ul class="loend">{"".join(rida(u, u["kuupaev"]) for u in vana[NAHA:])}</ul></details></li>'
    return out + "</ul>"


SIHI_JARJEKORD = ("kasutus", "oskused", "majandus", "avalik", "arvamus")  # sama mis sait/lehed_teemad.py


def strateegia_vastus(S, ee):
    """Teise riigi ettevõtete kasutuse siht samaks aastaks mis Eesti siht. Kui sellist ei ole, siis lause ilma arvuta."""
    for st in S:
        for t in st.get("sihid") or []:
            nimi = (t.get("eesti") or "").split(" (")[0]
            if ee and t.get("liik") == "kasutus" and nimi == "tehisaru kasutavad ettevõtted" and str(t.get("aasta")) == str(ee["aasta"]):
                return (f'{e(st["riik"])} tahab, et <b>{e(t["vaartus"])} ettevõtetest</b> kasutaks tehisaru aastaks {e(str(t["aasta"]))} '
                        f'(<a href="{e(st["url"])}">strateegia</a>' + (f', lk {t["lk"]}' if t.get("lk") else "") + ').')
    return "Sihid erinevad riigiti; iga siht on loendis koos aasta ja leheküljega."


def strateegiad(A):
    """Teiste riikide tehisarustrateegiad ja nende arvulised sihid (Kadri „jah kõik“ 13.12.2026: päris saidi
    „Riikide strateegiad“ tuleb siia). Riigid mõõdavad sihte erinevalt: ainult loend, ei ühist joonist ega järjestust."""
    S = sorted(((A.get("strateegiad") or {}).get("strateegiad")) or [], key=lambda s: s.get("kuupaev") or "", reverse=True)
    if not S:
        return ""
    ee = (A.get("sihid") or {}).get("ee-ettevotted-75")

    def siht(t):
        lk = f", lk {t['lk']}" if t.get("lk") else ""
        tekst = t.get("eesti") or t["siht"]
        arv = "" if t["vaartus"] in tekst else f'<b>{e(t["vaartus"])}</b> '  # arv on juba tekstis (Küpros): ei korrata
        return f'<li>{arv}{e(tekst)} <small>({e(str(t.get("aasta") or "tähtajata"))}{lk})</small></li>'
    plokid = []
    for st in S:
        sihid = sorted(st.get("sihid") or [], key=lambda t: SIHI_JARJEKORD.index(t["liik"]) if t.get("liik") in SIHI_JARJEKORD else 9)
        plokid.append(f'<li><a href="{e(st["url"])}"><b>{e(st["riik"])}</b>: {e(st["pealkiri"])}</a>'
                      f'<small>{e(st.get("asutus", ""))} · {kp(st["kuupaev"])} · tähtaeg {e(str(st.get("tahtaeg") or "puudub"))}</small>'
                      + (f'<ul class="loend">{"".join(siht(t) for t in sihid)}</ul>' if sihid else "<small>arvulisi sihte pole</small>")
                      + (f'<small>{lingi_tekstis(st["markus"])}</small>' if st.get("markus") else "") + '</li>')
    # Kadri 2.12.2026: kogutud kirjete arv ei ole vastus. Vastus on siht ise. „Uusima strateegia avaldas …“ kadus
    # 23.12.2026: Küprose lingitud dokumendis avaldamiskuupäeva ei ole (kontrollija) ja uusim avaldaja ei vasta küsimusele.
    vastus = strateegia_vastus(S, ee)
    ee_rida = (f'<p>Eesti siht võrdluseks: {e(ee["nimi"].lower())} {e(ee["siht"])}% aastaks {e(ee["aasta"])} '
               f'(<a href="{e(ee["url"])}">{e(ee["allikas"])}</a>). {e(ee.get("markus", ""))}</p>') if ee else ""
    return jaotis("strateegiad", "Mida teised riigid sihivad?",
                  vastus,
                  ee_rida,
                  ei_naita="Seda, kes on eespool. Riigid mõõdavad sarnaseid sihte erinevalt (riigi statistika, küsitlus või määramata), seepärast neid omavahel ei võrrelda.",
                  lisa=f'<ul class="loend">{"".join(plokid)}</ul><p class="allikas">Allikas: iga riigi strateegiadokument (link loendis); sihid koos leheküljega algdokumendist.</p>',
                  lisa_pealkiri=f"Strateegiad ja sihid riigiti ({len(S)} riiki)")


def reeglid(A, N, tana):
    t, h, g = N["jargmine-tahtaeg"], N["ai-hanked"], N["avalik-genai"]
    o = t.lisa["o"]
    h1 = f'Värbamise ja hindamise tehisarule kehtivad ranged nõuded alates <b>{t.tekst}</b>'
    lause = e(o["mida_tahendab"].split(". ")[0].rstrip(".")) + "."
    out = [pea(h1, lause, [(o["allikas"], o["url"], "")], kys("reeglid")[3])]

    out.append(eesti(A, tana))

    rows = []
    for x in sorted(A["otsused"], key=lambda x: x["kuupaev"]):
        kl = "moodas" if x["kuupaev"] <= tana.isoformat() else ("jargmine" if x["kuupaev"] == o["kuupaev"] else "")
        rows.append(f'<li class="{kl}"><time datetime="{x["kuupaev"]}">{kp(x["kuupaev"])}</time><span>{e(x["nimi"])}'
                    f'<small>{e(x["kelle_jaoks"])}</small></span></li>')
    out.append(jaotis("maarus", "Millal mis reegel kehtima hakkab?",
                      f'ELi tehisintellekti määruse järgmine tähtaeg on <b>{t.tekst}</b>: suure riskiga kasutus, sealhulgas töö ja haridus.',
                      f'<div class="kaks"><ul class="loend tahtajad">{"".join(rows)}</ul><div>{nr_kast(t, True)}</div></div>',
                      ei_naita="Seda, kuidas Eesti järelevalvet korraldab. Eesti rakendusseadus on veel menetluses."))

    out.append(jaotis("hanked", "Mida riik ostab?",
                      f'Riigihangetest oli {h.periood.split(" ")[0]}. aastal <b>{h.tekst} tehisaru- või andmehanget</b>, {h.vordlus.split(";")[0]}.',
                      f'<div class="kaks"><div>{nr_kast(h, True)}</div><div><p class="viide">Head näited on allpool. Kes hangib, milliseid litsentse ostetakse ja kui täpne on märgistus: '
                      f'Töölaua lehel <a href="laud-hanked.html">„Riigihanked“</a>.</p></div></div>',
                      ei_naita="Hanke tulemust ega seda, kas tehisaru päriselt kasutusele võeti.",
                      lisa=hangete_naited(A["hanked_leht"]), lisa_pealkiri="Head näited: kust leida sarnane hange"))

    out.append(strateegiad(A))

    out.append(jaotis("riik", "Kas riik ise kasutab?",
                      f'Keskvalitsuse uuendajatest kasutas oma uuenduses generatiivset tehisaru <b>{g.tekst}</b>.',
                      f'<div class="kaks"><div>{nr_kast(g, True)}</div><div><p class="viide">Ametnike juhendid ja asutuste kord on Töölaua lehel '
                      f'<a href="laud-avalik.html">„Avalik sektor“</a>.</p></div></div>',
                      ei_naita="Seda, kui paljud ametnikud tehisaru kasutavad."))
    return "".join(out), h1


# ---------------------------------------------------------------- Täna (avaleht)

def ettevotja_uks(A):
    """Avalehe teine uks (Kadri kaart „Ainult eelvaade O1+O2“, 15.12.2026; analüüsi otsus O4): tegevusala ja suurus,
    vastus kahe lausega, siis „Mida edasi?“. Andmed ja valikud on samad mis töölaua paneelil „Sinu tegevusala“
    (sait/ettevotluslaud.minu_ala_andmed). Ilma skriptita on näha tabel."""
    import json
    from ettevotluslaud import EESTIAI_KOKKUVOTE, minu_ala_andmed
    from kes_mida_teeb import SA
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
            f'<ul class="ma-edasi ev-edasi"><li><a href="ettevote.html">Kui palju väikeettevõtted teenivad ja kuidas alustada palgatöö kõrvalt</a></li>'
            f'<li><a href="ettevote.html#uued">Uued ettevõtted ja mis alal neid tekib</a></li>'
            f'<li><a href="kasutus.html#tooandjad">Kuidas tööandjad tehisaru kasutada kavatsevad ja EIS-i toetus</a></li>'
            f'<li>{y}. aasta EIS-i toetusvooru raha on jagatud; <a href="{EESTIAI_KOKKUVOTE}">Eesti.ai kokkuvõtte</a> järgi kaalutakse 2027. aastal uusi voore.</li></ul>'
            f'<details><summary>Kõik tegevusalad ja suurusklassid tabelina</summary><div class="tbl"><table><thead><tr><th>Tegevusala</th>'
            f'<th class="v">Kasutas, %</th></tr></thead><tbody>{read}</tbody></table></div>'
            f'<div class="tbl"><table><thead><tr><th>Suurus</th><th class="v">Kasutas, %</th></tr></thead><tbody>{sread}</tbody></table></div></details>'
            f'<p class="allikas">Allikas: <a href="{SA.format("IT1490")}">Statistikaamet, IT1490</a> (EMTAK 2025), avaldatud {kp(R.kuup["IT1490"])}; '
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
    import json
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


# Avaleht näitab, mis muutub (Kadri 24.12.2026: „tahaks näidata just, mis on muutumises … kohtadel, mis muutuvad väga
# kiiresti ja on samas olulised“). Varem algas see 2025. aasta hõivest ja 2022. aasta andmetega redelist.
NADALA_AKNAD = (7, 14, 30)  # päevi; pikem aken ainult siis, kui lühemas on alla NADALA_VAHIM valitud uudise
NADALA_VAHIM = 3
NADALA_RIDU = 6  # ridu pealoo all; ülejäänu on uudiste lehel

# Liikuvad arvud lugeja otsuse järgi. Reegel: arv uueneb vähemalt kord kvartalis või muutus aastaga vähemalt viiendiku
# võrra, sellel on varasem väärtus samast mõõdikust ja see aitab otsustada. Mõõdikuid omavahel ei järjestata.
LIIKUVAD = (
    ("Töökohad Eestis", (("reg-tootud", "Töötuid Töötukassas arvel"), ("tootuse-maar", "Töötuse määr tööjõu-uuringu järgi"),
                         ("vabad-kohad", "Vabu ametikohti"))),
    ("Tehisaru kasutus Eestis", (("tooalane-kasutus", "Hõivatuid, kes kasutasid tööl tehisaru"),
                                 ("kasutus-koik", "Inimesi, kes kasutasid tehisaru üldse"))),
    ("Oma ettevõte", (("uued-ettevotted", "Uusi ettevõtteid (ka FIE-d)"),)),
)
EEL = re.compile(r"(aasta varem|jaanuaris|veebruaris|märtsis|aprillis|mais|juunis|juulis|augustis|septembris|oktoobris|"
                 r"novembris|detsembris) (\d[\d\s\u202f\xa0]*(?:,\d+)?%?)")


def _arvuks(t):
    return float(re.sub(r"[^\d,]", "", t).replace(",", "."))


def eelmine(n):
    """Numbri varasem väärtus registri võrdlusest: (millal, tekst, väärtus). Ilma selleta arv muutuste tabelisse ei sobi."""
    m = EEL.search(n.vordlus or "")
    if not m:
        raise AndmeViga(f"Register {n.id}: võrdluses ei ole varasemat väärtust ({n.vordlus!r})")
    t = m[2].strip()
    return m[1], t, _arvuks(t)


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


def nadal_jaotis(A, tana):
    paevi, lugu, muud = nadala_uudised(A, tana)
    if not lugu:
        return ""
    lang = "" if lugu.get("pealkiri_et") or lugu.get("piirkond") == "EE" else ' lang="en"'
    kast = (f'<div class="nadal-lugu">{uudise_kokkuvote(lugu)}<p class="allikas"><time datetime="{lugu["kuupaev"]}">{kp(lugu["kuupaev"])}</time> · '
            f'<a href="{e(lugu["url"])}">{e(lugu.get("allikas", ""))}</a>{algallika_link(lugu)}{otsuse_link(lugu)}</p></div>')
    read = "".join(uudise_rida(u, tana=tana, lisa=otsuse_link(u)) for u in muud)
    return (f'<section class="jaotis nadal" id="nadal" aria-labelledby="h-nadal"><h2 id="h-nadal">'
            f'<span class="q">Mis juhtus viimase {paevi} päeva jooksul?</span><span{lang}>{e(pealkirja_tekst(lugu))}</span></h2>{kast}'
            + (f'<div class="uus uudised"><ul>{read}</ul></div>' if read else "")
            + '<p class="viide"><a href="uudised.html">Kõik uudised</a></p></section>')


def muutuse_rida(nimi, siht, varem, nyyd, periood, allikas, url, sagedus):
    """Üks liikuv arv: kaks tulpa (varem hall, viimane fookusvärv) ühe rea sees nullist. varem ja nyyd on (silt, tekst, väärtus)."""
    mx = max(varem[2], nyyd[2]) or 1

    def tulp(kl, x):
        return (f'<span class="mu-t {kl}"><small>{e(x[0])}</small><span class="mu-rada"><i style="width:{100 * x[2] / mx:.1f}%"></i></span>'
                f'<b>{e(x[1])}</b></span>')
    return (f'<li><div class="mu-n"><a href="{e(siht)}">{e(nimi)}</a>'
            f'<small>{e(periood)} · <a href="{e(url)}">{e(allikas)}</a> · {e(sagedus)}</small></div>'
            f'<div class="mu-v">{tulp("enne", varem)}{tulp("nyyd", nyyd)}</div></li>')


def liikuvad_jaotis(A, N, tana):
    import lae_indeed
    from oskused_maailm import indeed

    def registrist(i, nimi):
        n = N[i]
        return muutuse_rida(nimi, f"{n.kodu}#{n.ankur}", eelmine(n), ("viimati", n.tekst, _arvuks(n.tekst)), n.periood, n.allikas, n.url,
                            uueneb(n.sagedus.split(",")[0]))  # järgmise avaldamise päeva lingitud tabel ei näita; see on „Numbrid ja allikad“ lehel
    osad = [(ryhm, [registrist(i, nimi) for i, nimi in ids]) for ryhm, ids in LIIKUVAD]
    maailm = [registrist("github-agendid", "Koodimuudatusi GitHubis, mille algatas tehisaruagent")]
    us = next(r for r in indeed() if r["riik"] == "US")
    if us["aasta_varem"] is not None:
        maailm.append(muutuse_rida("Töökuulutusi USA-s, mis mainivad tehisaru", "laud-oskused.html#oskused-vrd",
                                   ("aasta varem", f"{pr(us['aasta_varem'])}%", us["aasta_varem"]), ("viimati", f"{pr(us['osakaal'])}%", us["osakaal"]),
                                   f"{kp(us['kuupaev'])}, seitsme päeva keskmine", "Indeed Hiring Lab", lae_indeed.LEHT, "seire loeb iga päev"))
    osad.append(("Maailm (ettevõtete enda andmed)", maailm))
    t, v = N["tooalane-kasutus"], N["vabad-kohad"]
    kasv = _arvuks(t.tekst) > eelmine(t)[2]
    vahem = _arvuks(v.tekst) < eelmine(v)[2]
    vastus = (f'Tehisaru kasutus tööl <b>{"kasvas" if kasv else "vähenes"} aastaga</b>, vabu ametikohti on '
              f'{"vähem" if vahem else "rohkem"} kui aasta tagasi')
    sisu = "".join(f'<h3 class="mu-h">{e(r)}</h3><ul class="mu">{"".join(x)}</ul>' for r, x in osad)
    return jaotis("liikuvad", "Mis arvud praegu liiguvad?", vastus, sisu,
                  ei_naita="Seda, kas üks muutus põhjustas teise. Tulbad on võrreldavad ainult sama rea sees, sest iga rida mõõdab eri asja.")


def tana_leht(A, N, tana, vastused):
    """Avaleht näitab, mis muutub: viimase nädala sündmused, liikuvad arvud ja siis lugeja enda amet või ettevõte (kaks ust,
    Kadri kaart 15.12.2026). Aeglaselt muutuv pilt (hõive avatud ametites) on lehel „Kas töö kaob?“."""
    h1 = f'Mis tehisaru ja tööga praegu muutub? Seis <b>{kp(tana.isoformat())}</b>'
    lause = ('Kõigepealt on viimased olulised sündmused, siis arvud, mis on viimase aasta jooksul muutunud. '
             'Lehe lõpus näed, mida tehisaru sinu ametis või ettevõttes teha saab.')
    kogutud = f"kogutud {kp(A['uudiste_olek']['viimane_kontroll'][:10])}"
    out = [pea(h1, lause, [("seire uudiste loendus", REPO + "tehisaru-seire/sait/sisu/uudised.jsonl", kogutud),
                           ("arvude register", REPO + "tehisaru-seire/sait2/register.py", "")]),
           '<p class="kohe">Otse enda juurde: <a href="#minu-amet">vali oma amet</a> või <a href="#ettevotja">oma ettevõtte tegevusala</a>.</p>',
           nadal_jaotis(A, tana), liikuvad_jaotis(A, N, tana)]
    out.append('<div class="uksed" role="group" aria-label="Kuidas vaatad?">'
               '<button type="button" class="uks" data-uks="tootaja" aria-controls="uks-tootaja" aria-pressed="true">'
               '<span>Töötajana</span><small>amet või tööliik</small></button>'
               '<button type="button" class="uks" data-uks="ettevotja" aria-controls="uks-ettevotja" aria-pressed="false">'
               '<span>Ettevõtjana</span><small>tegevusala ja suurus</small></button></div>')
    out.append(f'<div class="uks-paneel" id="uks-tootaja">{minu_amet(A)}</div>'
               f'<div class="uks-paneel" id="uks-ettevotja">{ettevotja_uks(A)}</div>')
    return "".join(out), h1


# ---------------------------------------------------------------- Uudised

# Filtri nimed on teemad, mitte menüü küsimused, et sama tekst ei oleks vaates kaks korda (Kadri 15.12.2026)
UUDISTE_TEEMAD = [("too", "Töökohad ja koondamised"), ("kasutus", "Kasutus tööl"), ("suund", "Oskused ja õppimine"),
                  ("suudab", "Mudelid ja usaldus"), ("reeglid", "Reeglid ja otsused"), ("muu", "Andmed ja muu")]
UUDISEID_NAHA = 25  # nii mitu rida on kohe näha; „Näita veel“ lisab sama palju


def uudiste_valik(n_loend, n_arhiiv, K=None, n_taust=0):
    """Klõpsu taga: kuidas seire uudiseid valib (valikureegel 22.12.2026). Tekst kirjeldab reeglit, mitte üksikut rida;
    arhiivi rea all on oma põhjus (väli valiku_pohjus). Välismaa suure ettevõtte koondamise kohta ütleb tekst ainult, et
    teates on juttu tehisarust: ettevõtte enda põhjendus ei ole tõend (ring 8, Kadri 2.12.2026)."""
    varav = (K or {}).get("varav")
    return ('<details class="u-valik"><summary>Kuidas seire uudiseid valib?</summary>'
            '<p><b>Valitud</b> on Eesti uudis uue arvu, nime ja arvuga koondamise, uuringu või ametliku aruande kohta. '
            'Sama kehtib riigi otsuse, eelnõu ja tähtaja kohta, mis puudutavad tehisaru, andmeid või digioskusi, ning levinud '
            'vale või vananenud arvu kontrollitud paranduse kohta. Välismaalt lisandub uus mõõdetud tõend tehisaru mõjust tööle, '
            'seadus tehisaru ja töö kohta ning suure ettevõtte koondamisteade, milles on juttu tehisarust. Seire peab '
            'olema algallika läbi lugenud ja selle linkinud või väite kontrollinud.</p>'
            f'<p><b>Taust</b> on loendis {TAUST_PAEVI} päeva märgiga „taust“ ja läheb siis <b>arhiivi</b>. Taust on ühe välismaa ettevõtte teade, plaan, kohalik juhtum, riigi teade ilma otsuse või '
            'tähtajata, prognoos või ootuste küsitlus ja tööturu uudis ilma tehisaru seoseta. '
            # Värava taga on ka arhiivis ainult read, mille algallika kontrollija avas: lause lugemata loo kohta ei kehti
            + ('' if varav else 'Arhiivis on ka lugu, mille algallikat seire ei ole veel lugenud ega kontrollinud; '
                                'pärast kontrolli võib see loendisse liikuda. ')
            + 'Iga sellise rea all on põhjus kirjas.</p>'
            '<p><b>Välja</b> jäävad arvamus ilma uue faktita, kordus ilma uue arvu, otsuse või kuupäevata, teemaväline '
            'lugu, isikulugu, reklaam ja kuulujutt.</p>'
            + kontrolli_selgitus(K)
            + f'<p>Praegu on loendis {n_loend} valitud'
            + (f' ja {n_taust} taustauudis{"" if n_taust == 1 else "t"}' if n_taust else f' uudis{"" if n_loend == 1 else "t"}')
            + (f' ning arhiivis {n_arhiiv}.' if n_arhiiv else '.')
            + ' Reegel kehtib alates 22.12.2026; varasemad lood liigitati selle järgi tagantjärele.</p></details>')


def kontrolli_selgitus(K):
    """Lõik valiku selgituses, kui värav on sees (projekti juhis 23.12.2026): kes rea üle kontrollis ja mitu rida ootab."""
    if not (K or {}).get("varav"):
        return ""
    ootel = K.get("ootel", 0)
    return ('<p><b>Kontroll.</b> Enne saidile jõudmist avab iga rea algallika kontrollija: teine tehisaruagent, kes ei näe '
            'koguja põhjendust. Saidil on ainult read, mille arv, kuupäev ja ütleja klappisid algallikaga ja mille link viib '
            'algallikale. Rida, mille algallikas ei avane või mis sellega ei klapi, saidile ei jõua. Sama kehtib arhiivi kohta.'
            + (f' Kontrolli ootab praegu {ootel} valitud uudis{"" if ootel == 1 else "t"}.' if ootel else "") + '</p>')


def otsingu_lause(uusim, otsitud, K):
    """Millal seire viimati uudiseid otsis ja miks uuemat ei ole (Kadri 24.12.2026: „uudised on vanad ja ma ei tea, miks
    ei uuene“). uusim ja otsitud on ISO kuupäevad; K["ootel_paevad"] on kontrolli ootavate valitud uudiste kuupäevad."""
    otsitud = otsitud[:10]
    uuemad = sum(1 for d in (K or {}).get("ootel_paevad", []) if d > uusim)
    if uuemad:
        return (f'Seire otsis uudiseid viimati {kp(otsitud)}; 1 uuem uudis ootab kinnitatud algallikat.' if uuemad == 1
                else f'Seire otsis uudiseid viimati {kp(otsitud)}; {uuemad} uuemat uudist ootavad kinnitatud algallikat.')
    if otsitud > uusim:
        return f'Seire otsis uudiseid viimati {kp(otsitud)} ja valikusse sobivat uuemat uudist ei leidnud.'
    return f'Seire otsis uudiseid viimati {kp(otsitud)}.'


def uudised_leht(A, N, tana):
    """Kadri 15.12.2026: kõik uudised on ühes kohas, uusimad ees, suur uudis märgitud; iga rea all on kokkuvõte, mis
    on kahel real ja avaneb klõpsuga („…“). Küsimuse järgi saab valida (filter), aga loend ei ole küsimuste kaupa tükkideks.
    Valikureegel (Kadri 22.12.2026): vaikimisi on näha ainult valitud read (A["uudised"]); arhiivi read on samas loendis
    peidus ja tulevad nähtavale valikuga „Koos arhiiviga“, välja arvatud viimase 7 päeva taust, mis on näha märgiga
    „taust“ (Kadri 24.12.2026). Valdkonna arvud tulevad valitud ridadest, taust on neis eraldi arvuna. Kui andmetes arhiivi ridu ei ole, jääb leht ilma valiku ja selgituseta."""
    # Uusimad ees; sama päeva sees suur uudis enne ja valitud uudis enne arhiivi rida, muidu faili järjekord
    # ja Eesti uudis enne välismaa oma (Kadri 30.11.2026: Eesti ees)
    jrk = lambda u: (u["kuupaev"], bool(u.get("suur")), u.get("tase") != "arhiiv", u.get("piirkond") == "EE")  # noqa: E731
    V = sorted(A["uudised"], key=jrk, reverse=True)
    U = sorted(faktiread(A), key=jrk, reverse=True)
    K = A.get("kontroll") or {}
    # Vaikimisi loend = valitud read ja viimase 7 päeva taust; ülejäänud arhiiv on valiku taga
    naha = [u for u in U if u.get("tase") != "arhiiv" or varske_taust(u, tana)]
    taust = [u for u in naha if u.get("tase") == "arhiiv"]
    arhiiv = [u for u in U if u.get("tase") == "arhiiv" and not varske_taust(u, tana)]
    # Pealkirja kuupäev on uusima vaikimisi nähtava uudise oma. Kui arhiivis on sellest uuem rida, kannab kuupäev ka arhiivi oma
    # ja skript vahetab need koos valikuga „Koos arhiiviga“ (muidu ütleks pealkiri üht ja loendi esimene rida teist).
    uusim, uusim_arh = kp((naha or U)[0]["kuupaev"]), kp(U[0]["kuupaev"])
    vahetus = f' id="u-uusim" data-valik="{uusim}" data-arh="{uusim_arh}"' if arhiiv and uusim_arh != uusim else ""
    h1 = f'Tehisaru ja töö uudised Eestist ja maailmast, uusim <b{vahetus}>{uusim}</b>'
    lause = (otsingu_lause((naha or U)[0]["kuupaev"], A["uudiste_olek"]["viimane_kontroll"], K)
             + (' Valikus on Eesti arvud, koondamised ja riigi otsused ning mõõdetud tõendid tehisaru mõjust tööle'
                + (f'; viimase {TAUST_PAEVI} päeva muud lood kannavad märki „taust“.' if taust else ".")
                if arhiiv or taust or K.get("varav") else ' Uudise all on kokkuvõte ja klõps avab kokkuvõtte täies pikkuses.'))
    # „kontrollitud“ tähendas siin koguja viimast käiku; kui värav on sees, on see sõna kontrollija oma
    kogutud = f"{'kogutud' if K.get('varav') else 'kontrollitud'} {kp(A['uudiste_olek']['viimane_kontroll'][:10])}"
    out = [pea(h1, lause, [("Seire uudiste loendus", REPO + "tehisaru-seire/sait/sisu/uudised.jsonl", kogutud)])]
    teema = lambda u: kysimus_uudisele(u) or "muu"  # noqa: E731
    nupud = ['<button type="button" class="u-f" data-k="" aria-pressed="true">Kõik</button>']
    for kid, nimi in UUDISTE_TEEMAD:
        if any(teema(u) == kid for u in naha):
            nupud.append(f'<button type="button" class="u-f" data-k="{kid}" aria-pressed="false">{e(nimi)}</button>')
    # Teema, millel on ridu ainult arhiivis: nupp on rea lõpus ja hoiab oma koha nähtamatuna, kuni arhiiv on sees
    # (valiku lülitamine ei tohi nuppude rida ega selle all olevat sisu nihutada).
    for kid, nimi in UUDISTE_TEEMAD:
        if not any(teema(u) == kid for u in naha) and any(teema(u) == kid for u in arhiiv):
            nupud.append(f'<button type="button" class="u-f" data-k="{kid}" data-arh="1" aria-pressed="false" '
                         f'style="visibility:hidden" disabled>{e(nimi)}</button>')
    read = "".join(uudise_rida(u, tana=tana, kokkuvote=True) for u in U)
    # Valdkonna filter, kuhu viib ameti kaardi plokk „Mis praegu toimub?“ (otsus O3, 21.12.2026). Nuppude rida seda ei
    # paku: rida ilmub ainult aadressiga uudised.html#ala-it ja selle nupp võtab filtri maha. 30 päeva arv on sama mis kaardil.
    koik_alad = {t: sum(1 for u in V if t in kaart.uudise_alad(u)) for t in kaart.UUDISTE_ALAD}
    arh_alad = {t: sum(1 for u in arhiiv if t in kaart.uudise_alad(u)) for t in kaart.UUDISTE_ALAD}
    hiljuti = kaart.uudiste_arv(V, tana)
    taust_alad = {t: sum(1 for u in taust if t in kaart.uudise_alad(u)) for t in kaart.UUDISTE_ALAD}
    alad = "".join(
        f'<p class="u-ala" data-ala="{t}" hidden>Valdkond „{e(nimi)}“: <b>{koik_alad[t]} uudis{"" if koik_alad[t] == 1 else "t"}</b>, '
        f'neist {hiljuti[t]} viimase {kaart.UUDISTE_PAEVI} päeva jooksul.'
        + (f' Loendis on ka {taust_alad[t]} taustauudis{"" if taust_alad[t] == 1 else "t"}.' if taust_alad.get(t) else "")
        + (f'<span class="u-arh-lisa" hidden> Arhiivis on veel {arh_alad[t]}.</span>' if arh_alad.get(t) else "")
        + ' Valdkonna märgib koguja ja osal uudistel seda ei ole. <button type="button">Näita kõiki uudiseid</button></p>'
        for t, nimi, _ in TOOLIIGID if koik_alad.get(t))
    valik = ('<div class="u-valikud">'
             + ('<label class="u-arh"><input type="checkbox" id="u-arh"> Koos arhiiviga</label>' if arhiiv else "")
             + f'{uudiste_valik(len(V), len(arhiiv), K, len(taust))}</div>' if arhiiv or taust or K.get("varav") else "")
    out.append(f'<section class="uus uudised" id="uudised" aria-label="Uudised, uusimad ees">'
               f'<div class="u-filter" role="group" aria-label="Näita küsimuse järgi">{"".join(nupud)}</div>{valik}{alad}'
               f'<ul id="u-loend" data-naha="{UUDISEID_NAHA}">{read}</ul>'
               f'<p class="u-tyhi" id="u-tyhi" hidden></p>'
               f'<p class="u-veel" hidden><button type="button" id="u-veel">Näita veel</button></p></section>')
    out.append(kuula_ja_vaata(A, tana))
    return "".join(out), h1


KUULA_NAHT = 2  # ridu rühmas enne klõpsu; kuue-seitsme rühmaga jääb nähtavale umbes 12 rida


def kuula_ja_vaata(A, tana):
    """Ettekanded, podcastid ja tulevased riigi üritused (Kadri „jah kõik“ 13.12.2026: päris saidi leht „Kuula ja vaata“
    on uudiste lehe oma rühm). Rühmad valdkonna järgi (lehed_uudised.ETTEKANDE_RUHM), igas uuemad eespool.
    Esineja kogemus ja külalise arvamus ei ole mõõtmistulemus; kokkuvõte on seire sõnadega."""
    from lehed_uudised import EK_LIIK, ETTEKANDE_RUHM
    E = A.get("ettekanded") or {"allikad": [], "ettekanded": []}
    allikad = {a["id"]: a for a in E["allikad"]}
    read = sorted(E["ettekanded"], key=lambda r: r["kuupaev"], reverse=True)
    for r in read:
        if r.get("allikas") not in allikad or not r.get("video", "").startswith("https://"):
            raise AndmeViga(f"ettekanded.json: {r.get('id')} allikas pole usaldatud loendis või video link pole https")
    ruhmad = {k: [r for r in read if (r.get("ruhm") if r.get("ruhm") in ETTEKANDE_RUHM else "muu") == k] for k in ETTEKANDE_RUHM}

    def rida(r):
        a = allikad[r["allikas"]]
        kuup = kp(r["kuupaev"]) if len(r["kuupaev"]) == 10 else r["kuupaev"]
        return (f'<li><time datetime="{e(r["kuupaev"])}">{kuup}</time><span><a href="{e(r["video"])}">{e(r["pealkiri"])}</a>'
                f'<span class="silt">{e(EK_LIIK.get(a.get("liik"), "ettekanne"))}</span>'
                f'<small style="display:block;color:var(--ink-3);font-size:13.6px">{e(r["esineja"])}'
                f'{", " + e(r["amet"]) if r.get("amet") else ""} · {e(r.get("uritus") or a["nimi"])}</small>'
                f'<small style="display:block;font-size:15px;color:var(--ink-2)">{e(r["kokkuvote"])}</small></span></li>')
    def loend(v):
        # Pikk loend lühikeseks (Kadri: vaikimisi vähe ridu, ülejäänud klõpsu taga): rühmas kaks uusimat nähtaval
        jaak = (f'<details><summary>Näita kõiki ({len(v)})</summary><ul>{"".join(rida(r) for r in v[KUULA_NAHT:])}</ul></details>'
                if len(v) > KUULA_NAHT else "")
        return f'<ul>{"".join(rida(r) for r in v[:KUULA_NAHT])}</ul>{jaak}'
    plokid = "".join(f'<h3 id="kuula-{k}" style="margin:20px 0 4px;font-size:18px">{e(ETTEKANDE_RUHM[k][0])} '
                     f'<small style="font-weight:400;color:var(--ink-3)">{len(v)}</small></h3>'
                     f'<p class="katvus" style="margin:0 0 6px">{e(ETTEKANDE_RUHM[k][1])}</p>{loend(v)}'
                     for k, v in ruhmad.items() if v)
    valik = " · ".join(f'<a href="#kuula-{k}">{e(ETTEKANDE_RUHM[k][0])}</a>' for k, v in ruhmad.items() if v)
    ees = sorted((u for u in A["uudised"] if u.get("teema") == "riik" and (u.get("tahtaeg") or "") >= tana.isoformat()),
                 key=lambda u: u["tahtaeg"])
    tulekul = ("<h3 id=\"kuula-tulekul\" style=\"margin:20px 0 4px;font-size:18px\">Tulevad riigi üritused ja tähtajad</h3><ul>"
               + "".join(f'<li><time datetime="{u["tahtaeg"]}">{kp(u["tahtaeg"])}</time><span><a href="{e(u["url"])}">{e(pealkirja_tekst(u))}</a>'
                         f'<small style="display:block;color:var(--ink-3);font-size:13.6px">{e(u.get("asutus") or u.get("allikas", ""))}</small></span></li>'
                         for u in ees) + "</ul>") if ees else ""
    return (f'<section class="uus jaotis" id="kuula" aria-labelledby="h-kuula"><h2 id="h-kuula">Kuula ja vaata '
            f'<small style="font-weight:400;color:var(--ink-3)">{len(read)}</small></h2>'
            f'<p class="katvus" style="margin:0 0 8px">Ettekanded ja taskuhäälingud tehisarust ja tööst, kokkuvõte seire sõnadega. '
            f'Esineja kogemus ja külalise arvamus ei ole mõõtmistulemus. Rühmad: {valik}.</p>'
            f'{plokid}{tulekul}</section>')


# ---------------------------------------------------------------- Numbrid ja allikad

def allikate_lahknevus(A):
    """Ettevõtete tehisaru kasutus 2025: Statistikaamet ja Eurostat annavad eri väärtuse. Arvud tulevad andmetest; kui need
    kunagi ühtivad, kaob ka jaotis. Kuni 24.12.2026 oli siin arendaja märkmik failinimedega, millest lugejal kasu ei ole."""
    def v(tabel, ryhm):
        return next((float(r["vaartus"]) for r in A["ryhmad"] if r["tabel"] == tabel and r["naitaja"] == "E_AI_TANY"
                     and r["ryhm"] == ryhm and r["aasta"] == "2025" and r["geo"] == "EE"), None)
    sa, es = v("IT149", "TOTAL"), v("isoc_eb_ai", "GE10")
    if sa is None or es is None or abs(sa - es) < 0.5:
        return ""
    sa_url = SA_IT149
    es_url = "https://ec.europa.eu/eurostat/databrowser/view/isoc_eb_ai/default/table"
    return jaotis("lahtised", "Kus kaks allikat lahku lähevad?",
                  f'2025. aastal kasutas tehisaru Statistikaameti järgi <b>{pr(sa)}%</b> ja Eurostati järgi <b>{pr(es)}%</b> Eesti ettevõtetest.',
                  '<p>Mõlemad arvud käivad vähemalt 10 hõivatuga ettevõtete kohta. Seire ei ole vahe põhjust leidnud. Küsimuste lehtedel on '
                  'Statistikaameti number, Eurostati oma on ainult ELi riikide võrdluses.</p>'
                  f'<p class="allikas">Allikad: <a href="{sa_url}">Statistikaamet, IT149</a>; <a href="{es_url}">Eurostat, isoc_eb_ai</a>.</p>')


SA_IT149 = "https://andmed.stat.ee/et/stat/majandus__infotehnoloogia__infotehnoloogia-ettevettes/IT149"


# Kelle osa uuem riiklik number on (keeletoimetus 16.12.2026: tööalane kasutus 36,9% siin ja 49% kasutuse lehel on eri jagajaga)
JAGAJA = {"tooalane-tehisaru-kasutus": "kõigist 16–74-aastastest", "inimeste-tehisaru-kasutus": "16–74-aastastest",
          "ettevotete-tehisaru-kasutus": "vähemalt 10 hõivatuga ettevõtetest"}


def varskus(A):
    """Eurostati näitajate värskus (Kadri „jah kõik“ 13.12.2026: päris saidi tabel „Lahknevused ja värskus“ tuleb siia).
    Ajakohane = allikas pole avaldanud uuemat aastat, kui seire näitab. Uuem riiklik number on eraldi veerus."""
    from lehed_usaldus import NAITAJA_NIMI
    rows, uuem = [], 0
    for nid, n in A["naitajad"].items():
        m = A["meta"][nid]
        ua = m.get("uuem_allikas")
        uuem += bool(ua)
        uus = (f'{pr(ua["vaartus"])}%{" " + JAGAJA[nid] if nid in JAGAJA else ""} ({ua["aasta"]}), {e(ua["allikas"].split(" (")[0])}'
               if ua else "–")
        rows.append(f'<tr><td>{e(NAITAJA_NIMI.get(nid, nid))}<small>{e(n["allikas"])}, {e(n["andmestik"])}</small></td>'
                    f'<td>{kp(m["allikas_uuendas"])}</td><td>{kp(m["varskus"]["jargmine_oodatav"])}</td><td>{e(m["varskus"]["staatus"])}</td>'
                    f'<td>{uus}</td></tr>')
    koik = all(A["meta"][nid]["varskus"]["staatus"] == "ajakohane" for nid in A["naitajad"])
    vastus = ((f'Kõik {len(rows)} Eurostati näitajat on <b>ajakohased</b>' if koik else f'Osa {len(rows)} Eurostati näitajast on <b>vananenud</b>')
              + (f'; {uuem} puhul on Statistikaametil juba uuem number.' if uuem else '.'))
    return jaotis("varskus", "Kui värsked on numbrid?", vastus,
                  f'<div class="tbl"><table><thead><tr><th>Näitaja</th><th>Allikas uuendas</th><th>Järgmine oodatav</th><th>Seis</th><th>Uuem riiklik number</th></tr></thead>'
                  f'<tbody>{"".join(rows)}</tbody></table></div>'
                  '<p class="allikas">Ajakohane tähendab, et allikas pole avaldanud uuemat aastat, kui seire näitab. Kui Statistikaametil on uuem number, '
                  'näitavad küsimuste lehed seda esikohal ja Eurostati number jääb ELi võrdlusesse. Iga suure numbri uuendamise kuupäev on ülal tabelis.</p>',
                  ei_naita="Seda, kas number on õige. Värskus ütleb ainult, kas allikas on vahepeal uuema aasta avaldanud.")


def numbrid_leht(A, N, tana):
    stat = sum(n.liik == "statistika" for n in N.values())
    LIIK_MITMUS = {"loendus": "loendused", "küsitlus": "küsitlused", "hinnang": "hinnangud", "tähtaeg": "õigusakti tähtaeg"}
    muud = [LIIK_MITMUS.get(x, x) for x in sorted({n.liik for n in N.values()} - {"statistika"}, key=list(LIIK_MITMUS).index)]
    algus = f'Saidi {len(N)} numbrist <b>{stat} on ametlik statistika</b>, {len(N) - stat} on '
    h1 = algus + (", ".join(muud[:-1]) + " või " + muud[-1] if len(muud) > 1 else "".join(muud))
    if len(re.sub(r"<[^>]+>", "", h1)) > 80:  # pealkirja piir: loetelu lõpp lüheneb
        h1 = algus + ", ".join(muud[:2]) + " ja muu"

    lause = 'Iga rea juures on allikas, uuendamise kuupäev ja leht, kus numbrit selgitatakse.'
    out = [pea(h1, lause, [("Lähtekood ja andmed", REPO + "tehisaru-seire/sait2/register.py", "")])]
    rows = []
    for n in sorted(N.values(), key=lambda n: ([k[1] for k in SISULEHED].index(n.kodu), n.id)):
        k = next(k for k in SISULEHED if k[1] == n.kodu)
        upd = kp(n.uuendatud) if len(n.uuendatud) > 4 else n.uuendatud
        rows.append(f'<tr><td>{e(n.mis)}<small>{e(n.periood)}</small></td><td class="v">{e(n.tekst)}</td>'
                    f'<td>{e(LIIGID[n.liik])}</td><td><a href="{e(n.url)}">{e(n.allikas)}</a>{lisaallikas(n)}<small>uuendatud {e(upd)} · {e(n.sagedus)}</small></td>'
                    f'<td><a href="{n.kodu}#{n.ankur}">{e(k[2])}</a></td></tr>')
    out.append(jaotis("register", "Kust iga number tuleb?", 'Lingi taga on <b>algallikas</b>; viimane veerg viib lehele, kus numbrit selgitatakse.',
                      f'<div class="tbl"><table><thead><tr><th>Mida mõõdeti</th><th class="v">Number</th><th>Liik</th><th>Allikas</th><th>Leht</th></tr></thead>'
                      f'<tbody>{"".join(rows)}</tbody></table></div>'))
    liigid = "".join(f'<li><b>{e(v)}</b><small>{e(s)}</small></li>' for v, s in (
        ("Ametlik statistika", "Statistikaamet või Eurostat; valim või register. Valimiveast väiksem muutus ei saa sõnalist vastust."),
        ("Küsitlus", "Teise organisatsiooni küsitlus (näiteks OECD). Näitab küsitletute vastuseid, mitte kõiki inimesi."),
        ("Seire loendus", "Seire loendab ise: kuulutusi, uudiseid ja hankeid märksõnade järgi (loend ei ole täielik) ning ettevõtteid äriregistri avaandmetest."),
        ("Hinnang", "Mudelil, testil või ühe ettevõtte mõõtmisel põhinev arv (METR, GitHub). Siia kuulub ka hõive tehisarule avatud ametites: hõive on Eurostatist, avatus on ILO hinnang."),
        ("Õigusakt", "Kuupäev seadusest või määrusest.")))
    out.append(jaotis("liigid", "Kuidas numbreid lugeda?", "Igal numbril on <b>liik</b>; eri liiki numbreid samale teljele ei panda.",
                      f'<ul class="loend">{liigid}</ul>'))
    out.append(varskus(A))
    out.append(allikate_lahknevus(A))
    return "".join(out), h1
