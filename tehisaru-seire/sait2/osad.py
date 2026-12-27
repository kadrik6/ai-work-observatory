"""Lehtede ühised osad: pealkirjaplokk, arvu kast, viide, jaotis ja joonise raam.

Kuni 27.12.2026 olid need failis lehed2.py. Eraldi failis saab iga lehe koodi hoida omaette moodulis ilma ringimpordita.
"""
import html
import re

from andmekiht import AndmeViga
from komponendid import e, kp
from register import LIIGID

H1_MAX = 80


def uueneb(sagedus):
    """Uuenemise rida allikarea lõpus: kõrvallause ette koma, ühekordne allikas ei uuene."""
    if sagedus == "ühekordne":
        return "ühekordne, ei uuene"
    if sagedus.startswith("ei uuene"):
        return sagedus
    if sagedus.startswith("kui "):
        return f"uueneb, {sagedus}"
    return f"uueneb {sagedus}"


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
