"""Leht „Uudised“: valitud uudised, taust, arhiiv ja rühm „Kuula ja vaata“ (kuni 31.12.2026 failis lehed2.py)."""
import kaart
from ametikaart import TOOLIIGID
from andmekiht import AndmeViga, faktiread
from komponendid import e, kp
from lehed2 import TAUST_PAEVI, kysimus_uudisele, pealkirja_tekst, uudise_rida, varske_taust
from osad import pea
from register import REPO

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
    """Lõik valiku selgituses, kui värav on sees (projekti juhis 23.12.2026): kes rea üle kontrollis ja mitu rida on väljas."""
    if not (K or {}).get("varav"):
        return ""
    ootel = K.get("ootel", 0)
    return ('<p><b>Kontroll.</b> Enne saidile jõudmist avab iga rea algallika kontrollija: teine tehisaruagent, kes ei näe '
            'koguja põhjendust. Saidil on ainult read, mille arv, kuupäev ja ütleja klappisid algallikaga ja mille link viib '
            'algallikale. Rida, mille algallikas ei avane või mis sellega ei klapi, saidile ei jõua. Sama kehtib arhiivi kohta.'
            # „Ootab kontrolli“ ei olnud tõsi: enamik neist ridadest on kontrollitud ja ootab paremat linki (31.12.2026)
            + (f' Praegu on loendist väljas {ootel} valitud uudis{"" if ootel == 1 else "t"}, mis ' + ("ootab" if ootel == 1 else "ootavad")
               + ' kontrolli või parandust.' if ootel else "") + '</p>')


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
