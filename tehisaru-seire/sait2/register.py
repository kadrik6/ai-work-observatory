"""Numbrite register: saidi andmete vundament (prototüüp, 11.12.2026).

Iga number, mida sait suurelt näitab, on siin üks kord: väärtus, periood, võrdlus, liik, allikas, uuenduse päev,
uuenemise sagedus ja kodu (üks leht ja selle jaotis). Lehed loevad numbreid ainult siit. Teisel lehel on numbrist
ainult viide koduni, mitte uus kast. Ehitus kontrollib, et suur number oleks ainult oma kodus (ehita2.kontrolli_kodud).

Andmed tulevad sama andmekihi kaudu mis praegusel saidil (sait/andmekiht.lae ja sait/sisu/*). Siin ei laadita midagi
võrgust ega kirjutata andmefaile üle.

Liigid (lugeja näeb neid märgisena numbri juures):
- statistika: ametlik statistika (Statistikaamet, Eurostat), valimi- või registripõhine;
- küsitlus: muu organisatsiooni küsitlus (arendajad, avalik sektor);
- loendus: seire enda loendus avalikest allikatest (kuulutused, uudised, hanked); käsitsi kontrollimata, ei ole valim;
- hinnang: mudelil või ekspertide hinnangul põhinev arv (ILO avatus, METR);
- tähtaeg: õigusakti kuupäev.
"""
import csv
import datetime
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

SIIN = Path(__file__).resolve().parent
SAIT = SIIN.parent / "sait"
sys.path.insert(0, str(SAIT))

import kasvavad  # noqa: E402
import kuulutuste_loend  # noqa: E402
import mudelid  # noqa: E402
from andmekiht import AndmeViga, stat_lehe_kp  # noqa: E402
from komponendid import kp, pr  # noqa: E402

SISU = SAIT / "sisu"
LIIGID = {
    "statistika": "Ametlik statistika",
    "küsitlus": "Küsitlus",
    "loendus": "Seire loendus",
    "hinnang": "Hinnang",
    "tähtaeg": "Õigusakt",
}
SA = "https://andmed.stat.ee/et/stat/"
IT71_URL = SA + "majandus__infotehnoloogia__infotehnoloogia-leibkonnas/IT71"
IT72_URL = SA + "majandus__infotehnoloogia__infotehnoloogia-leibkonnas/IT72"
IT1490_URL = SA + "majandus__infotehnoloogia__infotehnoloogia-ettevettes/IT1490"
TT2109_URL = kasvavad.TT2109_URL
TT065_URL = SA + "sotsiaalelu__tooturg__tootud__luhiajastatistika/TT065"
PAV011_URL = SA + "majandus__palk-ja-toojeukulu__vabad-ametikohad/PAV011"
HT301_URL = SA + "sotsiaalelu__haridus__kergharidus/HT301"
EUROSTAT = "https://ec.europa.eu/eurostat/databrowser/view/{}/default/table"
CV_URL = "https://www.cv.ee/et/search"
REPO = "https://github.com/kadrik6/ai-work-observatory/blob/main/"
OECD_URL = "https://doi.org/10.1787/c2c09a06-en"


@dataclass
class Nr:
    id: str
    kodu: str            # leht, kus number on suurelt (fail)
    ankur: str           # jaotise id kodulehel
    mis: str             # mida mõõdeti, lühidalt
    tekst: str           # põhiväärtus kujul, mida lugeja näeb („49,2%“)
    periood: str         # mõõtmise aeg
    vordlus: str         # võrdlus samas reas („aasta varem 33,1%“) või tühi
    liik: str            # LIIGID võti
    allikas: str         # asutus ja tabel
    url: str
    uuendatud: str       # ISO kuupäev: millal allikas tabelit viimati uuendas või seire loendas
    sagedus: str         # kui tihti uueneb
    vaartus: float = 0.0
    margus: str = ""     # lühike hoiatus numbri all
    lisa: dict = field(default_factory=dict)
    lisaallikas: tuple = ()  # teine allikas, kui arv tuleb kahest allikast: (nimi, link)

    def __post_init__(self):
        if self.liik not in LIIGID:
            raise AndmeViga(f"Register: numbril {self.id} tundmatu liik {self.liik}")
        if not self.url.startswith("https://"):
            raise AndmeViga(f"Register: numbril {self.id} puudub link")
        if self.lisaallikas and not (len(self.lisaallikas) == 2 and self.lisaallikas[1].startswith("https://")):
            raise AndmeViga(f"Register: numbri {self.id} lisaallikas peab olema (nimi, https-link)")
        if not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", self.uuendatud):
            raise AndmeViga(f"Register: numbril {self.id} vigane uuenduse kuupäev {self.uuendatud}")


def _ryhm(A, tabel, naitaja, ryhm, geo="EE"):
    """{aasta: väärtus} ühe rühma kohta."""
    d = {int(r["aasta"]): float(r["vaartus"]) for r in A["ryhmad"]
         if r["tabel"] == tabel and r["naitaja"] == naitaja and r["ryhm"] == ryhm and r["geo"] == geo and r["vaartus"] != ""}
    if not d:
        raise AndmeViga(f"Register: {tabel} {naitaja} {ryhm} puudub")
    return d


def _uuendatud(A, tabel):
    p = [r["uuendatud"] for r in A["ryhmad"] if r["tabel"] == tabel]
    if not p:
        raise AndmeViga(f"Register: tabeli {tabel} uuenduse kuupäev puudub")
    return max(p)


def _lehe_kuupaev(o):
    """Lingitud ametliku lehe enda uuendamise päev; see on kirjas otsuse allikareal: „… (uuendatud 27.11.2026)“.
    Kuni 25.12.2026 oli siin saidi ehitamise päev ja number paistis iga päev värskena."""
    m = re.search(r"\(uuendatud (\d{1,2})\.(\d{2})\.(\d{4})\)", o["allikas"])
    if not m:
        raise AndmeViga(f"Register: otsuse {o['id']} allikareal puudub lehe uuendamise kuupäev")
    return f"{m[3]}-{m[2]}-{int(m[1]):02d}"


# Statistikaameti avaldamiskalender (https://www.stat.ee/et/kalender, loetud 21.12.2026): tabeli järgmine avaldamine.
# IT1490 on kande D33152 all (15.09.2027), IT71 ja IT72 kande D32870 all (16.09.2027).
SA_KALENDER = {"IT1490": "2027-09-15", "IT71": "2027-09-16", "IT72": "2027-09-16"}


def kord_aastas(tabel, tana):
    """Kord aastas ilmuva tabeli uuenemise rida. Kuni kalendris olev päev on ees, on real täpne kuupäev;
    pärast seda jääb üldine kuu, et rida ei lubaks möödunud päeva."""
    paev = SA_KALENDER.get(tabel)
    if paev and paev > tana.isoformat():
        return f"kord aastas, uued andmed {kp(paev)}"
    return "kord aastas (septembris)"


def _csv(nimi):
    with open(SISU / nimi, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ikt_ope():
    """IKT õpe ja IKT-spetsialistid vanuse järgi (sait/lae_ikt_ope.py → sisu/ikt-ope.csv). Kaks allikat, mida ei liideta:
    Statistikaamet HT301 (kõrghariduse lõpetajad ja vastuvõetud IKT õppevaldkonnas) ja Eurostat isoc_sks_itspa
    (hõivatud IKT-spetsialistid vanuses 15–34 ja 35–74, tuhandetes; Eurostati määratlus on laiem kui TT2109 ametirühm 25)."""
    read = _csv("ikt-ope.csv")

    def rida(naitaja, ryhm, tase="kokku"):
        return {int(r["aasta"]): float(r["vaartus"]) for r in read
                if (r["naitaja"], r["ryhm"], r["tase"]) == (naitaja, ryhm, tase)}

    def uuendatud(tabel):
        return max(r["uuendatud"] for r in read if r["tabel"] == tabel)

    lop = rida("lopetajad", "ikt")
    if len(lop) < 2:
        raise AndmeViga("ikt-ope.csv: IKT lõpetajate reas on alla kahe aasta")
    y = max(lop)
    tasemed = {t: rida("lopetajad", "ikt", t).get(y, 0) for t in ("bakalaureus", "magister", "rakendus", "integreeritud", "doktor")}
    if round(sum(tasemed.values())) != round(lop[y]):  # siis jääb õppetasemete lause lehelt ära, ehitus ei kuku
        tasemed = None
    vanus = {a: {int(r["aasta"]): (float(r["vaartus"]), r["marge"]) for r in read
                 if r["naitaja"] == "hoivatud" and r["ryhm"] == a} for a in ("Y15-34", "Y35-74")}
    return dict(lopetajad=lop, vastuvoetud=rida("vastuvoetud", "ikt"), tasemed=tasemed,
                koik_lopetajad=rida("lopetajad", "koik").get(y), ht_uuendatud=uuendatud("HT301"),
                noored=vanus["Y15-34"], vanemad=vanus["Y35-74"],
                es_uuendatud=uuendatud("isoc_sks_itspa") if vanus["Y15-34"] else "")


def arv(n):
    """37567 → „37 567“ (kitsas tühik); neljakohaline arv jääb rühmitamata: 8595 (R36, keeletoimetus 20.12.2026)."""
    return f"{round(n):,}".replace(",", " ") if abs(round(n)) >= 10000 else str(round(n))


def tuhat(x):
    """Tuhanded → inimesi saja täpsusega („27 100“); tööjõu-uuringu tabel annab ühe komakoha tuhandetes."""
    return arv(round(x * 10) * 100)


def muutus_pr(a, b):
    return (b / a - 1) * 100


def mtekst(x, k=0):
    return f'{"+" if x >= 0 else "−"}{pr(abs(x), k)}%'


def wef():
    """WEF Future of Jobs Report 2027: Eesti majandusprofiil ja maailma võrdlus (sait/sisu/wef-foj-2027-eesti.json)."""
    import json
    return json.loads((SISU / "wef-foj-2027-eesti.json").read_text(encoding="utf-8"))


def oskuste_kaart():
    """Oskuste kaart kolmes kihis (sait/sisu/oskuste-kaart.json): kõigile, rollis, arendajale; iga oskuse juures tõendi liik."""
    import json
    K = json.loads((SISU / "oskuste-kaart.json").read_text(encoding="utf-8"))
    for kiht in K["kihid"]:
        for o in kiht["oskused"]:
            if o["toend"] not in K["toend"]:
                raise AndmeViga(f"Oskuste kaart: tundmatu tõendi liik {o['toend']} ({o['nimi']})")
            for a in o["allikad"]:
                if a not in K["allikad"]:
                    raise AndmeViga(f"Oskuste kaart: tundmatu allikas {a} ({o['nimi']})")
            if not o["allikad"]:
                raise AndmeViga(f"Oskuste kaart: oskusel {o['nimi']} pole allikat")
    # Projekti juhis, reegel 1: igal väitel on algallika link. Lingita allikas või uuring ei lähe lehele.
    for voti, (nimi, url) in K["allikad"].items():
        if not url.startswith("https://"):
            raise AndmeViga(f"Oskuste kaart: allikal {voti} ({nimi}) pole linki")
    for u in K["uuringud_arendajad"]:
        if not u.get("url", "").startswith("https://"):
            raise AndmeViga(f"Oskuste kaart: uuringul {u['kes']} pole linki")
    return K


WEF_MARGE = ("Eestis tegutsevate vähemalt 500 töötajaga ettevõtete ootus aastaks 2032, mitte mõõtmine. "
             "Eesti valimis on vähemalt 20 vastust; täpset arvu WEF ei avalda.")


def ettevotluse_numbrid(lisa):
    """Leht „Oma ettevõte?“ (3. ring, 23.12.2026): kolm numbrit andmetest, mis saidil juba olid (Töölaud ja avaleht)."""
    import json
    import math
    import eresidendid
    import ettevotlus

    D = json.loads((SISU / "ettevotete-suurus.json").read_text(encoding="utf-8"))
    s1, s2 = D["suurus"][0], D["suurus"][1]
    if s1["g"] != "1":
        raise AndmeViga("ettevotete-suurus.json: esimene suurusklass ei ole kuni ühe töötajaga ettevõtted")
    lisa(Nr("vaikefirma-kaive", "ettevote.html", "suurus", "Kuni ühe töötajaga ettevõtte aastakäive (mediaan)",
            f"{arv(s1['mediaan_kaive'])} €", f"{D['aasta']}. majandusaasta", f"2–9 töötajaga ettevõttel {arv(s2['mediaan_kaive'])} €",
            "loendus", "Äriregistri avaandmed, majandusaasta aruanded", D["allikas"], D["seis"], "kord aastas", s1["mediaan_kaive"],
            "Mediaan: pooltel müügituluga ettevõtetel on käive sellest väiksem. Käive ei ole omaniku tulu, kulud on maha arvamata.",
            dict(D=D, aasta=D["aasta"], piir=math.ceil(s1["mediaan_kaive"] / 100) * 100)))

    T = ettevotlus.lae()
    te = {int(a): v for a, v in T["teine"]["aastad"].items() if "EE_sal_self" in v and "EE_emp" in v}
    t1 = max(te)
    lisa(Nr("korval-ettevotjad", "ettevote.html", "korval", "Palgatöötajad, kelle teine töö on ettevõtja",
            tuhat(te[t1]["EE_sal_self"]), str(t1), f"aasta varem {tuhat(te[t1 - 1]['EE_sal_self'])}", "statistika",
            "Eurostat, lfsa_e2gps", T["teine"]["url"], T["teine"]["uuendatud"], "kord aastas", te[t1]["EE_sal_self"] * 1000, "",
            dict(rida={a: v["EE_sal_self"] for a, v in te.items()}, osa=te[t1]["EE_sal_self"] / te[t1]["EE_emp"] * 100)))

    # Registreerimised: sama ajavahemik kahel aastal (osa aastast ei võrrelda terve aastaga)
    Q = T["er033"]["kvartalid"]
    y = max(Q)[:4]
    eel = str(int(y) - 1)
    kv = [q for q in range(1, 5) if f"{y}Q{q}" in Q]
    if any(f"{eel}Q{q}" not in Q for q in kv):
        raise AndmeViga("ER033: eelmise aasta samad kvartalid puuduvad")
    s = {a: {k: sum(Q[f"{a}Q{q}"][k] for q in kv) for k in ("TOTAL", "J", "J62")} for a in (eel, y)}
    R = eresidendid.lae()
    X = eresidendid.andmed(R, T)
    if (str(X["aasta"]), X["n"]) != (y, len(kv)):  # allikad uuenevad eri ajal: siis e-residentide lauset lehel ei ole
        X = dict(X, kasvu_osa=None)
    rooma = {1: "I kvartal", 2: "I–II kvartal", 3: "I–III kvartal", 4: "I–IV kvartal"}[len(kv)]
    p = muutus_pr(s[eel]["TOTAL"], s[y]["TOTAL"])
    lisa(Nr("uued-ettevotted", "ettevote.html", "uued", "Registreeritud ettevõtted (ka füüsilisest isikust ettevõtjad)",
            arv(s[y]["TOTAL"]), f"{y}. aasta {rooma}", f"aasta varem {arv(s[eel]['TOTAL'])} ({mtekst(p, 1)})", "statistika",
            "Statistikaamet, ER033", T["er033"]["url"], T["er033"]["uuendatud"], "kord kvartalis", s[y]["TOTAL"], "",
            dict(X=X, R=R, vrd=f'{pr(abs(p), 1)}% {"rohkem" if p >= 0 else "vähem"} kui aasta varem',
                 ryhmad=[("Programmeerimine", s[eel]["J62"], s[y]["J62"]),
                         ("Muu info ja side", s[eel]["J"] - s[eel]["J62"], s[y]["J"] - s[y]["J62"]),
                         ("Teised alad", s[eel]["TOTAL"] - s[eel]["J"], s[y]["TOTAL"] - s[y]["J"])])))


def koosta(A, tana=None):
    """Kõik registri numbrid. tana: vaatamise päev (testides kindel)."""
    tana = tana or datetime.date.today()
    N = {}

    def lisa(nr):
        if nr.id in N:
            raise AndmeViga(f"Register: number {nr.id} kaks korda")
        sa = re.match(r"Statistikaamet, ([A-Z]+\d+)", nr.allikas)
        if sa:  # lugejale sama kuupäev, mis lingitud tabelilehel; API ajatempel erineb sellest (kontrollija leid 24.12.2026)
            nr.uuendatud = stat_lehe_kp(sa.group(1))
        N[nr.id] = nr
        return nr

    # ---------------------------------------------------------------- Kas töö kaob? (too.html)
    K = A["kokkupuude"]
    g = K["aeg_uhtlane"][("EE", "T")]
    a0, a1 = min(g), max(g)
    av, mu = muutus_pr(g[a0]["avatud"], g[a1]["avatud"]), muutus_pr(g[a0]["muud"], g[a1]["muud"])
    aeg = K["aeg"][("EE", "T")]
    # „Teised ametid“ on siin ametirühmad, mille arvu Eurostat avaldab mõlemal aastal (Kadri otsus 6.11.2026). Eurostati
    # kogusumma järgi (sees ka relvajõud ja avaldamata rühmad) tuleb teine protsent; mõlemad on numbri all kirjas
    # (kontrollija leid 23.12.2026: reeglit lehel ei olnud ja kogusumma järgi arvutades +3,7% ei klappinud).
    kogu = K["aeg_kokku"][("EE", "T")]
    mu_kogu = muutus_pr(kogu[a0] - g[a0]["avatud"], kogu[a1] - aeg[a1]["avatud"])
    lisa(Nr("hoive-avatud", "too.html", "hoive", "Hõivatud tehisarule avatud ametites (ILO aste 1–4)",
            tuhat(aeg[a1]["avatud"]), str(a1), f"{a0}: {tuhat(g[a0]['avatud'])}; muutus {mtekst(av, 1)}, teistes ametites {mtekst(mu, 1)}",
            "hinnang", "Eurostat, lfsa_egai2d, ja ILO avatuse hinnang", EUROSTAT.format("lfsa_egai2d"),
            "2026-10-30", "kord aastas", aeg[a1]["avatud"],
            "Avatus on ILO hinnang ametile, mitte mõõdetud muutus. Tööjõu-uuringus jääb mõne protsendi suurune muutus valimivea piiresse. "
            "Arv on ligikaudne: Eurostat avaldab hõive ametirühmade (ISCO kahekohaline kood) kaupa ja rühma hõive on jagatud astmete vahel "
            "selle järgi, mitu rühma ametit on ILO loendis igas astmes. "
            f"Võrdluses on ametirühmad, mille arvu Eurostat avaldab mõlemal aastal. Kõigi hõivatute arvu järgi "
            f"({a1}: {tuhat(kogu[a1])}) on teiste ametite muutus {mtekst(mu_kogu, 1)}.",
            dict(a0=a0, a1=a1, av=av, mu=mu, mu_kogu=mu_kogu, osa=aeg[a1]["avatud"] / aeg[a1]["kokku"] * 100,
                 korge=aeg[a1]["korge"] / aeg[a1]["kokku"] * 100),
            ("ILO töödokument 140 (avatuse astmed)", kasvavad.ILO_URL)))

    ikt = {int(r["aasta"]): float(r["tuhat"]) for r in _csv("ee-hoive-ametid-aastad.csv") if r["isco"] == "OC25"}
    ikt_upd = max(r["uuendatud"] for r in _csv("ee-hoive-ametid-aastad.csv"))
    i1 = max(ikt)
    lisa(Nr("ikt-spetsialistid", "liikuda.html", "it", "IKT tippspetsialistid (ISCO 25: arendajad, analüütikud, administraatorid)",
            tuhat(ikt[i1]), str(i1), f"2022: {tuhat(ikt[2022])}; muutus {mtekst(muutus_pr(ikt[2022], ikt[i1]), 1)}",
            "statistika", "Statistikaamet, TT2109", TT2109_URL, ikt_upd, "kord aastas (veebruaris)", ikt[i1],
            "2021. ja 2022. aasta vahel muutus tööjõu-uuringu metoodika, seepärast algab võrdlus 2022. aastast.",
            dict(rida=sorted(ikt.items()))))

    reg = sorted((r["kuu"], int(r["arv"]), r["uuendatud"]) for r in _csv("reg-tootud-kuud.csv"))
    kuu, n1, upd = reg[-1]
    eelm = next(n for k, n, _ in reg if k == f"{int(kuu[:4]) - 1}{kuu[4:]}")
    lisa(Nr("reg-tootud", "too.html", "tootus", "Registreeritud töötud kuu lõpus",
            arv(n1), kp(kuu), f"aasta varem {arv(eelm)} ({mtekst(muutus_pr(eelm, n1))})", "statistika",
            "Statistikaamet, TT065 (Töötukassa register)", TT065_URL, upd, "iga kuu", n1, "",
            dict(rida=[(k, n) for k, n, _ in reg])))

    une = sorted((r["kuu"], float(r["protsent"]), r["uuendatud"]) for r in _csv("eurostat-tootus-kuud.csv") if r["geo"] == "EE")
    une_eel = next(v for k, v, _ in une if k == f"{int(une[-1][0][:4]) - 1}{une[-1][0][4:]}")
    # Laadija jätab vana kuupäeva, kui Eesti arvud ei muutunud; tabeli enda uuendus on failis tabelite-uuendused.csv
    # (kontrollija leid 24.12.2026: lehel oli 2.12, Eurostat uuendas tabelit 22.12).
    une_upd = max([une[-1][2]] + [r["uuendatud"] for r in _csv("tabelite-uuendused.csv") if r["tabel"] == "une_rt_m"])
    lisa(Nr("tootuse-maar", "too.html", "tootus", "Töötuse määr (sesoonselt kohandatud)", f"{pr(une[-1][1])}%", kp(une[-1][0]),
            f"aasta varem {pr(une_eel)}%", "statistika", "Eurostat, une_rt_m", EUROSTAT.format("une_rt_m"), une_upd, "iga kuu", une[-1][1], "", dict(eel=une_eel)))

    vab = [r for r in _csv("vabad-ametikohad.csv") if r["tabel"] == "PAV011" and r["nimi"].startswith("Kokku")
           and r["naitaja"] == "Vabade ametikohtade arv"]
    vab.sort(key=lambda r: (r["periood"][:4], r["periood"]))
    v1 = vab[-1]
    v0 = next(r for r in vab if r["periood"] == f"{int(v1['periood'][:4]) - 1}{v1['periood'][4:]}")
    # Tegevusalad samast tabelist: vabad kohad nüüd ja aasta varem ning kvartali jooksul tööle võetud inimesed. Alade nimed
    # on Statistikaameti omad, joonisel ilma semikoolonijärgse täienduseta.
    alad = {}
    for r in _csv("vabad-ametikohad.csv"):
        if r["tabel"] == "PAV011" and not r["nimi"].startswith("Kokku") and r["periood"] in (v0["periood"], v1["periood"]):
            alad.setdefault(r["nimi"], {})[(r["naitaja"], r["periood"])] = r["vaartus"]
    VK, TV = "Vabade ametikohtade arv", "Tööle võetud töötajate arv"
    vk_alad = [dict(nimi=nimi.split(";")[0], arv=int(d[(VK, v1["periood"])]),
                    eel=int(d[(VK, v0["periood"])]) if (VK, v0["periood"]) in d else None,
                    voeti=int(d[(TV, v1["periood"])]) if (TV, v1["periood"]) in d else None)
               for nimi, d in alad.items() if (VK, v1["periood"]) in d]
    lisa(Nr("vabad-kohad", "liikuda.html", "vabad", "Vabad ametikohad", arv(int(v1["vaartus"])), re.sub(r"^(\d{4}) ", r"\1. aasta ", v1["periood"]),
            f"aasta varem {arv(int(v0['vaartus']))} ({mtekst(muutus_pr(int(v0['vaartus']), int(v1['vaartus'])))})",
            "statistika", "Statistikaamet, PAV011", PAV011_URL, v1["uuendatud"], "kord kvartalis", int(v1["vaartus"]),
            "", dict(alad=vk_alad)))

    # Viimased 12 kuud, mitte kalendriaasta: 1. jaanuaril ei ole uuel aastal veel ühtegi juhtumit ja sait ei ehitunud (27.12.2026)
    alates = (tana - datetime.timedelta(days=364)).isoformat()
    J = [j for j in A["koondamised"]["juhtumid"] if j["kuupaev"] >= alates]
    lisa(Nr("koondamisteated", "too.html", "koondamised", "Eesti koondamisteated meedias viimase 12 kuu jooksul",
            str(len(J)), f"{kp(alates)}–{kp(tana.isoformat())}", "", "loendus", "Seire uudiste loendus",
            REPO + "tehisaru-seire/sait/sisu/uudised.jsonl", max((j["kuupaev"] for j in J), default=tana.isoformat()), "iga päev", len(J),
            "Loendis on käsitsi kontrollitud juhtumid ja uudiste read, kus on Eesti ettevõtte nimi ja teema „koondamine“ "
            "(ka arhiivist). Sama ettevõtte teated 45 päeva sees on üks juhtum. Mitme ettevõtte ühisteade jääb välja, kui igal "
            "neist on loendis oma teade, ja üks käsitsi kontrollitud juhtum on välja jäetud, sest see ei puuduta tööturu muutust. "
            f"Loendus ei ole täielik. Statistikaamet avaldab {int(a1) + 1}. aasta arvud ametite hõive kohta {int(a1) + 2}. aastal.", dict(juhtumid=J),
            ("käsitsi kontrollitud juhtumid", REPO + "tooelu-seire/koondamised_ee.json")))

    W = wef()
    we = W["eesti"]
    lisa(Nr("wef-ee-kasv", "liikuda.html", "tooandjad", "Suurettevõtted, kes ootavad oma valdkonnas töötajate arvu kasvu",
            f"{we['kasvu_ootab_pr']}%", "ootus aastaks 2032 (küsitlus 2026)", f"tööjõu piirangut peab oluliseks {we['inimkapitali_piirang_pr']}%",
            "küsitlus", f"WEF, Future of Jobs Report 2027, lk {we['lk']}", W["pdf"], W["avaldatud"], "umbes iga kahe aasta järel",
            we["kasvu_ootab_pr"], WEF_MARGE, dict(W=W)))

    # ---------------------------------------------------------------- Kuidas töö muutub? (kasutus.html)
    wp = _ryhm(A, "IT71", "I_IUAIWP", "SAL_SELF_FAM")
    y1 = max(wp)
    lisa(Nr("tooalane-kasutus", "kasutus.html", "tool", "Kasutas tööl tehisaru, % hõivatutest (16–74)",
            f"{pr(wp[y1])}%", f"{y1}. aasta II kvartal", f"aasta varem {pr(wp[y1 - 1])}%", "statistika", "Statistikaamet, IT71",
            IT71_URL, _uuendatud(A, "IT71"), kord_aastas("IT71", tana), wp[y1],
            "Küsitluses uuritakse, kas inimene kasutas tehisaru viimase kolme kuu jooksul, mitte seda, kui palju.", dict(rida=sorted(wp.items()))))

    koik = _ryhm(A, "IT71", "I_IUAI", "IND_TOTAL")
    vanus = {r: _ryhm(A, "IT71", "I_IUAI", r)[y1] for r in ("Y16_24", "Y25_34", "Y35_44", "Y45_54", "Y55_64", "Y65_74")}
    lisa(Nr("kasutus-koik", "kasutus.html", "kes", "Kasutas tehisaru üldse, % 16–74-aastastest", f"{pr(koik[y1], 0)}%",
            f"{y1}. aasta II kvartal", f"aasta varem {pr(koik[y1 - 1])}%", "statistika", "Statistikaamet, IT71", IT71_URL,
            _uuendatud(A, "IT71"), kord_aastas("IT71", tana), koik[y1], "", dict(vanus=vanus)))

    ict = _ryhm(A, "isoc_ai_iaiu", "I_IUAIWP", "ISCO_ICT")
    muu = _ryhm(A, "isoc_ai_iaiu", "I_IUAIWP", "ISCO_ICTX")
    e1 = max(ict)
    lisa(Nr("ikt-tool", "kasutus.html", "it", "IKT-spetsialistid, kes kasutasid tööl tehisaru",
            f"{pr(ict[e1], 0)}%", str(e1), f"teised hõivatud {pr(muu[e1], 0)}%", "statistika", "Eurostat, isoc_ai_iaiu",
            EUROSTAT.format("isoc_ai_iaiu"), _uuendatud(A, "isoc_ai_iaiu"), "kord aastas", ict[e1],
            f"Ametirühmade kaupa avaldab selle Eurostat (uusim aasta {e1}); Statistikaamet seda jaotust ei avalda.",
            dict(muu=muu[e1], ametid={r: _ryhm(A, "isoc_ai_iaiu", "I_IUAIWP", r)[e1] for r in ("ISCO0_5", "ISCO6_9", "SAL_SELF_FAM")})))

    ett = {r["ryhm"]: float(r["vaartus"]) for r in A["ryhmad"]
           if r["tabel"] == "IT1490" and r["naitaja"] == "E_AI_TANY" and r["aasta"] == str(y1) and r["geo"] == "EE"}
    lisa(Nr("ettevotted", "kasutus.html", "ettevotted", "Kasutas tehisaru, % vähemalt 10 hõivatuga ettevõtetest",
            f"{pr(ett['TOTAL'])}%", str(y1), "", "statistika", "Statistikaamet, IT1490", IT1490_URL,
            _uuendatud(A, "IT1490"), kord_aastas("IT1490", tana), ett["TOTAL"],
            f"{y1}. aastal muutus tegevusalade liigitus (EMTAK 2025), seepärast ei saa seda eelmise aastaga otse võrrelda.",
            dict(alad=ett)))

    gh = [r for r in _csv("it-toovahendid.csv") if r["allikas"] == "GitHub Octoverse" and r["naitaja"] == "Agendi alustatud PR-id GitHubis"]
    gh_v = max(float(r["vaartus_protsent"]) for r in gh)
    lisa(Nr("github-agendid", "kasutus.html", "it", "Agendi alustatud koodimuudatused (PR) GitHubis, maailm",
            f"{pr(gh_v, 0)}%", "september 2026", f"märtsis {pr(min(float(r['vaartus_protsent']) for r in gh), 0)}%",
            "hinnang", "GitHub Octoverse 2026", gh[0]["url"], "2026-09", "kord aastas", gh_v,
            "GitHubi enda mõõtmine oma platvormil (alampiir): tuvastatav agent tegi esimese mustandi."))

    lisa(Nr("wef-ee-automatiseerib", "kasutus.html", "tooandjad",
            "Suurettevõtted, kes kavatsevad tehisarust kasu saada eelkõige olemasolevaid ülesandeid automatiseerides",
            f"{we['automatiseerib_pr']}%", "ootus aastaks 2032 (küsitlus 2026)", f"ametitest muutub struktuurselt {we['struktuurne_muutus_pr']}%",
            "küsitlus", f"WEF, Future of Jobs Report 2027, lk {we['lk']}", W["pdf"], W["avaldatud"], "umbes iga kahe aasta järel",
            we["automatiseerib_pr"], WEF_MARGE, dict(W=W)))

    # ---------------------------------------------------------------- Mida õppida? (suund.html)
    O = kasvavad.oskused(A)
    V = kasvavad.ai_valdkonniti(O)
    loend = kuulutuste_loend.allikas(A)  # iga arvu taga olevad kuulutused, kui loend klapib arvudega
    if V is not None:
        lisa(Nr("it-kuulutused-ai", "suund.html", "kuulutused", "IT-kuulutused, mis nimetavad tehisaru, % loetavatest",
                f"{pr(V['it_pr'], 0)}%", kp(O["kuupaev"]),
                f"teistes suurtes valdkondades {pr(V['min_pr'], 0)}–{pr(V['max_pr'], 0)}%", "loendus", "CV.ee kuulutused, seire loendus",
                CV_URL, O["kuupaev"], "iga päev", V["it_pr"],
                f"{V['it'][0]} kuulutust {V['it'][1]}-st, mille teksti saab lugeda. Märksõnade loendus, käsitsi kontrollimata.",
                dict(V=V, O=O), loend))
    else:
        # 20.12.2026: pühapäeval oli loetavaid IT-kuulutusi 99 (piir kasvavad.SUUR_VALDKOND = 100) ja ehitus kukkus.
        # Piiri ei langetata: siis näitab leht kõigi kuulutuste osa ja ütleb, et IT-kuulutusi oli eraldi osakaaluks liiga vähe.
        it = next((f for f in O.get("valdkonniti") or [] if f["nimi"] == "Infotehnoloogia"), None)
        tehis = next(s for s in O["oskused"] if s["ruhm"] == "tehisaru")
        koik = tehis["kuulutusi"] / O["loetavaid"] * 100
        n_it = it.get("loetavaid", 0) if it else 0
        n_it_ai = next((s["kuulutusi"] for s in it["oskused"] if s["ruhm"] == "tehisaru"), 0) if it else 0
        lisa(Nr("kuulutused-ai", "suund.html", "kuulutused", "Kuulutused, mis nimetavad tehisaru, % loetavatest",
                f"{pr(koik, 0)}%", kp(O["kuupaev"]),
                f"alla {kasvavad.SUUR_VALDKOND} loetava kuulutusega valdkonnale, ka IT-le, protsenti ei arvutata",
                "loendus", "CV.ee kuulutused, seire loendus", CV_URL, O["kuupaev"], "iga päev", koik,
                f"{tehis['kuulutusi']} kuulutust {O['loetavaid']}-st, mille teksti saab lugeda. Märksõnade loendus, käsitsi kontrollimata.",
                dict(V=None, O=O, n_it=n_it, n_it_ai=n_it_ai), loend))

    ope = ikt_ope()
    lop, vv = ope["lopetajad"], ope["vastuvoetud"]
    l1 = max(lop)
    vv_tekst = f"; vastuvõetuid {max(vv)}/{max(vv) + 1}. õppeaastal {arv(vv[max(vv)])}" if vv else ""
    lisa(Nr("ikt-lopetajad", "liikuda.html", "it", "Kõrghariduse lõpetajad IKT õppevaldkonnas",
            arv(lop[l1]), f"{l1 - 1}/{l1}. õppeaasta", f"aasta varem {arv(lop[l1 - 1])}{vv_tekst}",
            "statistika", "Statistikaamet, HT301", HT301_URL, ope["ht_uuendatud"], "kord aastas", lop[l1],
            "Kõik õppetasemed kokku, ka magistri- ja doktoriõpe. Arv ei näita, kui paljud lõpetajad asusid erialasele tööle.",
            dict(ope=ope)))

    puud = _ryhm(A, "IT72", "I_IUAIR_2", "SAL_SELF_FAM")
    vaj = _ryhm(A, "IT72", "I_IUAIR_0", "SAL_SELF_FAM")
    lisa(Nr("oskuse-puudus", "kasutus.html", "pohjused", "Ei kasutanud tehisaru, sest puudus oskus, % hõivatutest",
            f"{pr(puud[y1])}%", f"{y1}. aasta II kvartal", f"ei vajanud {pr(vaj[y1])}%", "statistika", "Statistikaamet, IT72",
            IT72_URL, _uuendatud(A, "IT72"), kord_aastas("IT72", tana), puud[y1],
            "Põhjust küsiti ainult neilt, kes tehisaru ei kasutanud; protsent on kõigist hõivatutest."))

    R = kasvavad.ametiryhmad()
    kv = kasvavad.kasvavad_vastus(R)
    # Arv järgib reeglit, mis on rea nimes kirjas: kõik rühmad, mis ületavad piiri. Enne jäi kasvu poolelt välja ühe aasta
    # hüppega rühm (müügitöötajad), aga languse poolel mitte, ja reeglit lehel ei olnud (kontrollija leid 23.12.2026).
    kasv = [r for r in R["read"] if r["selge"] and r["d"] > 0]
    hype = [r for r in kasv + kv["langus"] if r["hype"]]
    lisa(Nr("kasvavad-ametid", "liikuda.html", "ametid", "Ametirühmad, kus hõive kasvas selgelt (≥2000 inimest ja ≥10%)",
            str(len(kasv)), f"{R['alus']}–{R['uusim']}", f"kahanes selgelt {len(kv['langus'])}",
            "statistika", "Statistikaamet, TT2109", TT2109_URL, R["uuendatud"], "kord aastas (veebruaris)", len(kasv),
            "Piir (2000 inimest ja 10%) on seire valik, sest Statistikaamet selles tabelis usalduspiire ei avalda."
            + (f" Üle {pr(kasvavad.HYPE_OSA * 100, 0)}% muutusest tuli viimase aastaga {len(hype)} rühmas." if hype else ""),
            dict(R=R, kv=kv, kasv=kasv, hype=hype)))

    lisa(Nr("wef-ee-koolitus", "suund.html", "tooandjad", "Töötajad, kes vajavad tööandja hinnangul 2032. aastaks koolitust",
            f"{we['koolitust_vajab_pr']} / 100", "ootus aastaks 2032 (küsitlus 2026)",
            f"neist {we['koolitus_100']['jaab_ilma']} jääb tõenäoliselt koolituseta", "küsitlus",
            f"WEF, Future of Jobs Report 2027, lk {we['lk']}", W["pdf"], W["avaldatud"], "umbes iga kahe aasta järel",
            we["koolitust_vajab_pr"], WEF_MARGE, dict(W=W)))

    ettevotluse_numbrid(lisa)

    # ---------------------------------------------------------------- Mudelid ja mittekasutamise põhjused (kasutus.html)
    MK = mudelid.kokkuvote(A["mudelite_voimekus"])
    M = A["mudelite_voimekus"]["metr"]
    # METR-i leht ütleb alates 8.09.2026, et seda enam ei uuendata (kontrollitud lehelt 21.12.2026).
    metr_uueneb = (f"ei uuene (METR-i teade {kp(M['ei_uuene_alates'])})" if M.get("ei_uuene_alates")
                   else "kui METR uue mudeli mõõdab")
    lisa(Nr("metr-kahekordistub", "kasutus.html", "mudelid", "Mudeli lahendatava ülesande pikkus kahekordistub",
            f"{pr(MK['kuid'], 0)} kuud", f"{MK['esimene']['ilmus'][:4]}–{MK['viimane']['ilmus'][:4]}",
            f"vahemik {pr(MK['kuid_alumine'], 0)}–{pr(MK['kuid_ulemine'], 0)} kuud", "hinnang", "METR, Time Horizons",
            M["url"], M["viimane_mootmine_lisatud"], metr_uueneb, MK["kuid"],
            "Pikkus on aeg, mis kulub samale ülesandele asjatundjal; mudel lahendab selle pooltel kordadel. Test koosneb tarkvaraülesannetest.",
            dict(K=MK)))

    pohj = {k: _ryhm(A, "IT72", k, "IND_TOTAL")[y1] for k in ("I_IUAIR_0", "I_IUAIR_2", "I_IUAIR_3", "I_IUAIR_1", "I_IUAIR_4")}
    lisa(Nr("privaatsus", "kasutus.html", "pohjused", "Ei kasutanud tehisaru privaatsuse või turvalisuse mure tõttu, % 16–74-aastastest",
            f"{pr(pohj['I_IUAIR_3'])}%", f"{y1}. aasta II kvartal", f"ei vajanud {pr(pohj['I_IUAIR_0'])}%", "statistika",
            "Statistikaamet, IT72", IT72_URL, _uuendatud(A, "IT72"), kord_aastas("IT72", tana), pohj["I_IUAIR_3"],
            "Küsiti ainult neilt, kes tehisaru ei kasutanud. Kasutajate usaldust see ei mõõda.", dict(pohj=pohj)))

    # ---------------------------------------------------------------- Reeglid (reeglid.html)
    ees = sorted((o for o in A["otsused"] if o["kuupaev"] > tana.isoformat()), key=lambda o: o["kuupaev"])
    if not ees:
        raise AndmeViga("Register: otsuste failis pole ühtegi tulevast tähtaega")
    o = ees[0]
    lisa(Nr("jargmine-tahtaeg", "reeglid.html", "maarus", "ELi tehisintellekti määruse järgmine tähtaeg",
            kp(o["kuupaev"]), o["nimi"], "", "tähtaeg", o["allikas"].split(",")[0], o["url"], _lehe_kuupaev(o),
            "kui EL muudab", 0, "", dict(o=o)))

    H = A["hanked_leht"]["aastad"]
    h1, algav = H[-1], A["hanked_leht"].get("algav_aasta")
    lisa(Nr("ai-hanked", "reeglid.html", "hanked", f"Tehisaru- ja andmehanked {h1['aasta']}. aastal",
            str(h1["ai_andmed"]), f"{h1['aasta']} (seis {kp(A['hanked_leht']['seis']['kuupaev'])})",
            f"{pr(h1['ai_andmed_osakaal'])}% kõigist hangetest; {H[-2]['aasta']}: {H[-2]['ai_andmed']}"
            + (f"; {algav['aasta']}. aastal seni {algav['ai_andmed']}" if algav and algav['ai_andmed'] else ""), "loendus",
            "Riigihangete register (eForms), seire loendus", "https://riigihanked.riik.ee/", A["hanked_leht"]["seis"]["kuupaev"],
            "iga päev", h1["ai_andmed"], "Hange loetakse tehisaru- või andmehankeks märksõnade järgi."))

    gk = A["avalik"]["genai-kesk"]
    lisa(Nr("avalik-genai", "reeglid.html", "riik", "Keskvalitsuse uuendajatest kasutas generatiivset tehisaru",
            f"{gk['vaartus']}%", "küsitlus 12.2025–02.2026", f"{gk['lugeja']} inimest {gk['nimetaja']}-st", "küsitlus",
            "OECD (2026), Strengthening the Innovative Capacity of the Public Sector of Estonia", OECD_URL, "2026",
            "ühekordne", float(gk["vaartus"]), gk["markus"]))
    return N
