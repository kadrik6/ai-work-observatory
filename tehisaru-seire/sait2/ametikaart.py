"""Ametite kaart lehel „Kas töö kaob?“: ameti otsing, tööliigid, ILO avatuse astmed ja oskused (kuni 27.12.2026 failis lehed2.py)."""
import json
from pathlib import Path

import kaart
import kasvavad
from andmekiht import AndmeViga
from komponendid import e, kp, pr
from osad import jaotis
from register import REPO, TT2109_URL, arv

KUULUTUSTE_ARVUD = REPO + "tehisaru-seire/sait/sisu/toopakkumised-valdkonnad.csv"  # kuulutuste arv päeva ja valdkonna järgi


def ametinimed_andmed():
    """ESCO eestikeelsed ametinimetused (sait/lae_esco_ametid.py). Kadri 14.12.2026: „projektijuht“ peab leitama."""
    return json.loads((Path(__file__).resolve().parent.parent / "sait" / "sisu" / "esco-ametinimetused.json").read_text(encoding="utf-8"))


def ak_ametinimed_andmed():
    """Statistikaameti ametite klassifikaatori (AK2008) eestikeelsed ametinimetused (sait/lae_ak_ametid.py).
    Kadri 15.12.2026: avaliku sektori nõunike ja spetsialistide nimetused peavad olema leitavad."""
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
    """Ameti otsing ja kaart lehel „Kas töö kaob?“, ainult ühes kohas (kuni 26.12.2026 avalehel; Kadri kaart „Jah, kogu leht nii“).
    Andmed ja arvutus on samad mis päris saidil (sait/minu_amet.py); otsing ja kaart on v2.js-is. Ilma skriptita jääb
    ametirühmade tabel. Link ametile on kujul too.html#amet-2411; vana link index.html#amet-2411 suunab siia (v2.js)."""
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
    # Pealkiri on vastus (Kadri 2.12.2026) ja ei korda hõive jaotise arvu (aste 1–4): kõige avatumate astmete osa.
    # Valik muudab pealkirja (v2.js), et see räägiks valitud ametist või tööliigist.
    korge = K["osa"]["3"] + K["osa"]["4"]
    return jaotis("minu-amet", "Kui avatud on minu amet?",
                  f'Kõige avatumates ametites (aste 3–4) töötab <b>{pr(korge, 0)}% Eesti palgatöötajatest</b> (2022).',
                  sisu,
                  ei_naita="Seda, kas sinu töö kaob. Aste ütleb, kui suure osa ameti ülesannetest saab generatiivne tehisaru teha; sama nimega ametis on eri ülesandeid.",
                  lisa=tabel_, lisa_pealkiri="Ametirühmad tabelina")
