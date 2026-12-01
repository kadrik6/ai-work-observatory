"""Lehe „Kas see on tõsi?“ jaotis „AI 2027“ (Kadri 1.12.2026): stsenaariumi laused Eesti andmete kõrval.

AI 2027 (AI Futures Project, aprill 2025) on stsenaarium USA kohta, mitte mõõtmine. Selle peatükk
„Late 2026: AI Takes Some Jobs“ kirjeldab aega, mis on nüüd käes. Jaotis võtab peatükist neli lauset ja paneb iga
kõrvale selle, mida Eesti andmed sama asja kohta näitavad. Ükski number ei ole siin uus: iga rida võtab oma arvu
samast funktsioonist, millest see tuleb oma lehele (too_tahvel, kasvavad, ai-tookuulutused.json), ja lingib sinna.

See ei ole väidete loendi rida: väidete loend võrdleb meedias liikunud lauset selle algallikaga ja loendi arvud
lähevad lehe pealkirja. Stsenaariumi lausel ei ole algallikat, mille vastu seda kontrollida; seda saab ainult
andmete kõrvale panna. Seepärast ei saa ükski rida hinnangut „tõsi“ ega „vale“.
"""
import datetime

import kasvavad
import too_tahvel
from abi import a
from andmekiht import AndmeViga
from avaleht_tahvel import kulujoon
from komponendid import e, kp, pr
from teema_tahvel import vastustahvel
from teemamall import kys
from voimalus import F_SAMAS, F_TEINE

URL = "https://ai-2027.com/"
PEATYKK = "Late 2026: AI Takes Some Jobs"
IKT = "OC25"  # IKT tippspetsialistid; tarkvaraarendajad on selle rühma sees, eraldi rida tabelis ei ole
F_TOO = "too.html"
# USA uuringud, mida algajate rea märkus nimetab: (uuringu id, viide, sõnad, mis peavad leiu tekstis olema, lause märkuses).
# Kui leiu tekst muutub nii, et need sõnad kaovad, või autorid muutuvad, peatab ehitus end ja lause tuleb üle vaadata.
USA_UURINGUD = [
    ("canaries2026", ("Brynjolfsson",), "Brynjolfsson jt", "noori palgatakse vähem",
     "palgaandmete järgi palgatakse tehisarule avatud ametites noori vähem"),
    ("raymond2026", ("Raymond", "Dillon"), "Raymond ja Dillon", "noorematel tehnilistel ametikohtadel",
     "pärast programmeerimisabilise kasutuselevõttu vähenes värbamine noorematel tehnilistel ametikohtadel"),
]


def _arvt(n):
    return f"{n:,}".replace(",", " ")


def _ingl(lause):
    return f'Stsenaariumis: <span lang="en">„{e(lause)}“</span>. '


def _koondamised(D):
    r = next(x for x in too_tahvel.read(D) if x["kys"] == "Kas koondatakse tehisaru tõttu?")
    return dict(r, kys="„Tehisaru on hakanud töökohti võtma“", leht=F_TOO,
                mrk=_ingl("AI has started to take jobs") + r["mrk"] + too_tahvel.tootus_valjas(D))


def _uued(A):
    K = A["ai_kuulutused"]
    n = K["ruhmad"]["ai_amet"]["arv"]
    if not n:
        raise AndmeViga("AI 2027 jaotis: tehisaruameti kuulutusi on 0; rea „…aga on loonud ka uusi“ vastus tuleb üle vaadata")
    return dict(
        kys="„…aga on loonud ka uusi“", ank="ai-kuulutused", leht=F_SAMAS, ava="Ava kuulutuste jaotus",
        sona="Kuulutusi on; loodud töökohtade arvu ei ole", arv=str(n),
        all=f'tehisaruameti kuulutust {_arvt(K["kuulutusi_kokku"])}-st, CV.ee',
        pilt="",
        mrk=(_ingl("but has also created new ones")
             + "Kuulutus ei ole loodud töökoht: osa kuulutusi otsib inimest lahkuja asemele. Rühmas on kuulutused, mille pealkirjas "
               "on AI, ML, LLM, andmeteadlane või muu selline sõna; liigitus on märksõna järgi ja käsitsi kontrollimata. "
               "Seire ei tea allikat, mis loeks Eestis tehisaru tõttu loodud töökohti."),
        liik="arvutatud", allikas="CV.ee avalik otsing", kuup=kp(K["uuendatud"][:10]))


def _algajad(A, D):
    R = kasvavad.ametiryhmad()
    r = next((x for x in R["read"] if x["isco"] == IKT), None)
    if r is None:
        raise AndmeViga(f"AI 2027 jaotis: ametirühma {IKT} (IKT tippspetsialistid) ei ole aegreas")
    U = A["uuringud"]
    laused = []
    for uid, autorid, viide, sonad, lause in USA_UURINGUD:
        u = U.get(uid)
        if not u or sonad not in u["leid"] or u["kus"] != "USA" or any(n not in u["autorid"] for n in autorid):
            raise AndmeViga(f"AI 2027 jaotis: uuringu {uid} leid või autorid on muutunud või uuring puudub; vaata üle sait/stsenaarium.py")
        link = a(u["url"], f'{viide} {u["aasta"]}')
        laused.append(f"{lause} ({link}" + ("" if u.get("retsenseeritud") else ", retsenseerimata") + ")")
    hiljem = sum(datetime.date.fromisoformat(j["kuupaev"][:10]).year > R["uusim"] for j in D.kj)
    rida = [(y, v) for y, v in r["rida"] if v is not None]
    return dict(
        kys="„Algajate tarkvaraarendajate tööturg on segaduses“", ank="kasvavad", leht=F_TEINE, ava="Ava kõik ametirühmad",
        sona="Algajaid Eesti statistika eraldi ei näita", arv=f'{pr(r["v1"])} tuhat',
        all=f'IKT tippspetsialisti kokku, {R["uusim"]}; {R["alus"]}. aastal {pr(r["v0"])} tuhat ({kasvavad._hinnang(r)})',
        pilt=kulujoon([(rida, "f")], 0, max(v for _, v in rida) * 1.15,
                      "IKT tippspetsialistid, tuhat: " + ", ".join(f"{y} {pr(v)}" for y, v in rida), w=150, h=40),
        mrk=(_ingl("The job market for junior software engineers is in turmoil")
             + "Statistikaameti tabelis on ametirühm ja aasta; vanust ega tööstaaži seal ei ole, seega algajaid eraldi ei näe. "
             + f'Aastaarvud lõpevad {R["uusim"]}. aastaga'
             + (f'; {R["uusim"] + 1}. aastal kogutud {hiljem} koondamisteadet pole neis sees' if hiljem else "") + ". "
             + "USA kohta on kaks uuringut: " + " ja ".join(laused) + ". Eesti kohta need midagi ei ütle."),
        liik="mõõdetud", allikas="Statistikaamet TT2109", kuup="uuendatud " + kp(R["uuendatud"]))


def _oskus(A):
    O = kasvavad.oskused(A)
    if O is None:
        raise AndmeViga("AI 2027 jaotis vajab kuulutuste oskuste loendust (ai-tookuulutused.json võti „oskused“)")
    V = kasvavad.oskuste_vastus(O)
    ai = next((r for r in O["oskused"] if r["nimi"] == "Tehisaru"), None)
    if ai is None or not V["uld"]:
        raise AndmeViga("AI 2027 jaotis: oskus „Tehisaru“ või keelte rühm puudub kuulutuste loendusest")
    uld = V["uld"][0]
    esimene = V["koik"][0]["nimi"] == "Tehisaru"
    if esimene and uld["kuulutusi"] > ai["kuulutusi"]:
        sona = f'Esimene {V["n"]} jälgitud oskuse seas; {uld["nimi"].lower()} on sagedasem'
    elif esimene:
        sona = f'Esimene {V["n"]} jälgitud oskuse seas'
    else:
        sona = f'Ei ole {V["n"]} jälgitud oskuse seas esimene'
    osa = ai["kuulutusi"] / O["loetavaid"] * 100
    return dict(
        kys="„Tehisaruoskus on CV-s kõige tähtsam oskus“", ank="oskused", leht=F_SAMAS, ava="Ava oskused valdkonna järgi",
        sona=sona, arv=f"{pr(osa)}%",
        all=f'{ai["kuulutusi"]} kuulutust {_arvt(O["loetavaid"])}-st, mille teksti saab lugeda; {uld["nimi"].lower()} {uld["kuulutusi"]}',
        pilt=too_tahvel.jaotusriba([("s", osa), ("m", 100 - osa)], f'{ai["kuulutusi"]} kuulutust {O["loetavaid"]}-st'),
        mrk=(_ingl("familiarity with AI is the most important skill to put on a resume")
             + "Stsenaarium räägib nõuandjate soovitusest. Kuulutus näitab, mida tööandja kirja pani, mitte seda, mille järgi ta valib. "
             + f'Järjestus kehtib ainult seire nimestiku piires: {V["n"]} oskust ja tööriista, {V["eraldi_nim"]} on eraldi. '
             + "Loendus on märksõna järgi ja käsitsi kontrollimata."),
        liik="arvutatud", allikas="CV.ee avalik otsing", kuup=kp(O["kuupaev"]))


def jaotis(A):
    D = too_tahvel.Andmed(A)
    read = [_koondamised(D), _uued(A), _algajad(A, D), _oskus(A)]
    if not D.k_pohjusena:
        raise AndmeViga("AI 2027 jaotis: ükski ettevõte ei nimeta enam tehisaru koondamise põhjusena; pealkirja vastus tuleb üle vaadata")
    hoiatus = (f'{a(URL, "AI 2027")} on stsenaarium, mitte mõõtmine: AI Futures Project (Daniel Kokotajlo jt) kirjeldas 2025. aasta aprillis, '
               f'mis võib USA-s juhtuda. Peatükk <span lang="en">„{e(PEATYKK)}“</span> räägib ajast, mis on nüüd käes. '
               "Iga rida on üks selle peatüki lause ja selle kõrval see, mida Eesti andmed sama asja kohta näitavad. "
               "Ükski rida ei näita, et põhjus on tehisaru. Lause inimeste hirmust jääb välja, sest selle kohta seirel Eesti arvu ei ole.")
    return vastustahvel("stsenaarium",
                        kys("Kas AI 2027 kirjeldatud 2026. aasta lõpp paistab Eesti andmetes?",
                            "Osa on näha koondamisteadetes ja kuulutustes; algajate kohta Eesti statistika arvu ei anna"),
                        hoiatus, read)
