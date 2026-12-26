"""Leht „Kes mida teeb?“ ja ettevõtete rühmaplokid (uus ülesehitus, Kadri 30.11.2026: „hakkame soovituste järgi ehitama“).

Lugeja on töötaja, kelle ametit tehisaru muudab; tema küsimus on „mis suunda võtta“. See leht näitab, kes Eestis
tehisaru juba kasutab: inimesed ameti ja tööturu seisundi järgi, ettevõtted tegevusala järgi. Reeglid:
  - leht on Eesti kohta (Kadri 30.11.2026): esikohal on Eesti uusim number ja Eesti enda muutus. ELi keskmine ja Soome
    on ainult plokis „Võrdlus ELiga“ klõpsu taga, alati sama aasta Eurostati ridadest;
  - inimeste uusim Eesti number tuleb Statistikaameti tabelist IT71 (sama küsitlus, millest Eurostat võtab Eesti rea);
    ametirühmade lõiget seal ei ole, see on Eurostatis aasta hiljem;
  - ettevõtete 2026. aasta numbrit (Statistikaamet IT1490, EMTAK 2025) ei võrrelda 2025. aastaga (IT149, EMTAK 2008):
    kataloogi klass „osaliselt“ = eraldi vaade, kasvu ei arvutata. Aasta muutus on 2024 → 2025 tabeli IT149 sees;
  - rühmade vahet ei seletata inimeste omadustega; küsitlus ei mõõda põhjust ega tulemust;
  - pealkirjade sõnad arvutatakse andmetest (sisu/ryhmad.csv, sait/lae_ryhmad.py), tühja rida ei näidata.
"""
import teema_tahvel as tt
import teemamall as tm
from abi import SEESTYTLEV, sonaga
from andmekiht import AndmeViga, stat_lehtede_kuupaevad
from avaleht_tahvel import osariba
from komponendid import e, kp, pr, tabel

EUROSTAT = "https://ec.europa.eu/eurostat/databrowser/view/{}/default/table"
SA = "https://andmed.stat.ee/et/stat/majandus__infotehnoloogia__infotehnoloogia-ettevettes/{}"
SA_INIM = "https://andmed.stat.ee/et/stat/majandus__infotehnoloogia__infotehnoloogia-leibkonnas/{}"
EE, ELK, FI = "EE", "EU27_2020", "FI"

# Eurostati inimeste rühmad lugeja keeles: (nimi, lühike selgitus joonisel, pikem määratlus andmetabelis)
INIMESED = {
    "ISCO_ICT": ("IT-spetsialistid", "nt arendajad, süsteemi- ja võrguspetsialistid",
                 "Eurostati rühm „IKT-spetsialistid“ (ICT professionals): näiteks tarkvaraarendajad, süsteemi- ja võrguspetsialistid, IT-tehnikud"),
    "ISCO_ICTX": ("Teised töötajad", "kõik peale IT-spetsialistide", "kõik hõivatud, kes ei ole IT-spetsialistid"),
    "ISCO0_5": ("Kontori- ja teenindusametid", "juhid, spetsialistid, ametnikud, teenindajad",
                "juhid, spetsialistid, ametnikud, teenindus- ja müügitöötajad (ametite pearühmad 0–5); IT-spetsialistid on selle rühma sees"),
    "ISCO6_9": ("Oskus- ja lihttööametid", "oskustöölised, masinaoperaatorid, lihttöölised",
                "põllumajanduse oskustöötajad, oskustöölised, seadme- ja masinaoperaatorid, lihttöölised (ametite pearühmad 6–9)"),
    "SAL_SELF_FAM": ("Kõik hõivatud", "", "palgatöötajad, ettevõtjad ja pereettevõttes töötajad"),
    "STUD": ("Õppijad", "", "mittetöötavad õpilased ja üliõpilased alates 16. eluaastast"),
    "UNE": ("Töötud", "", "inimesed, kes vastasid, et on töötud"),
    "IND_TOTAL": ("Kõik 16–74-aastased", "", ""),
}
TOOL, KASUTAS, OPPES = "I_IUAIWP", "I_IUAI", "I_IUAIFE"
# Statistikaameti tabeli IT71 vanuserühmad (Eurostati võrdluses on teised vanusepiirid, seepärast ELi võrdlust siin ei ole)
VANUSED = {"Y16_24": "16–24-aastased", "Y25_34": "25–34-aastased", "Y35_44": "35–44-aastased", "Y45_54": "45–54-aastased",
           "Y55_64": "55–64-aastased", "Y65_74": "65–74-aastased"}

# Tegevusalad lugeja keeles. Kaks liigitust: sama täht tähendab eri asja, seepärast kaks eraldi sõnastikku.
EMTAK2008 = {
    "TOTAL": "Kõik tegevusalad kokku", "C": "Töötlev tööstus", "D": "Energeetika", "E": "Vesi ja jäätmed", "F": "Ehitus",
    "G": "Kaubandus", "H": "Veondus ja laondus", "I": "Majutus ja toitlustus", "J": "Info ja side",
    "K": "Finants ja kindlustus", "L": "Kinnisvara", "M": "Kutse-, teadus- ja tehnikaalane tegevus",
    "N": "Haldus- ja abitegevused", "A": "Põllumajandus, metsamajandus ja kalapüük", "B": "Mäetööstus", "P": "Haridus",
    "Q": "Tervishoid ja sotsiaalhoolekanne", "R": "Kunst, meelelahutus ja vaba aeg", "S": "Muud teenindavad tegevused",
}
EMTAK2008_NAITED = {"M": "nt raamatupidamine, õigusabi, nõustamine, projekteerimine, reklaam",
                    "N": "nt rent, tööjõu vahendus, turvatöö, koristus", "J": "nt programmeerimine, side, kirjastamine"}
EMTAK2025 = {
    "TOTAL": "Kõik tegevusalad kokku", "C": "Töötlev tööstus", "D": "Energeetika", "E": "Vesi ja jäätmed", "F": "Ehitus",
    "G": "Kaubandus", "H": "Veondus ja laondus", "I": "Majutus ja toitlustus", "J": "Kirjastamine, ringhääling ja sisu tootmine",
    "K": "Side, programmeerimine ja muu infoalane tegevus", "M": "Kinnisvara", "N": "Kutse-, teadus- ja tehnikaalane tegevus",
    "O": "Haldus- ja abitegevused",
}
# Eurostati ettevõtete küsitluse põhialad (samad, mis on ka Statistikaameti mõlemas tabelis); K ei kuulu Eurostati kogumisse
POHIALAD = ["C", "D", "E", "F", "G", "H", "I", "J", "L", "M", "N"]
SUURUSED = {"10-19": "10–19 hõivatut", "20-49": "20–49", "50-99": "50–99", "100-249": "100–249", "GE250": "250 ja rohkem"}
OTSTARVE = {"E_AI_PBAM": "Haldustöö", "E_AI_PMS": "Müük ja turundus", "E_AI_PFIN": "Raamatupidamine ja finantsjuhtimine",
            "E_AI_PITS": "IT-turvalisus", "E_AI_PRDI": "Teadus- ja arendustöö", "E_AI_PPP": "Tootmine", "E_AI_PLOG": "Logistika"}
OTSTARVE_SEES = {"E_AI_PBAM": "haldustöös", "E_AI_PMS": "müügis ja turunduses", "E_AI_PFIN": "raamatupidamises ja finantsjuhtimises",
                 "E_AI_PITS": "IT-turvalisuses", "E_AI_PRDI": "teadus- ja arendustöös", "E_AI_PPP": "tootmises", "E_AI_PLOG": "logistikas"}
TAKISTUS = {"E_AI_BLE": "Teadmisi ei ole piisavalt", "E_AI_BLEG": "Õiguslikud tagajärjed on ebaselged",
            "E_AI_BDDT": "Vajalikke andmeid on raske saada", "E_AI_BCDP": "Andmekaitse ja privaatsus",
            "E_AI_BCST": "Kulud on suured", "E_AI_BINC": "Ei sobi olemasolevate süsteemidega",
            "E_AI_BEC": "Eetilised kaalutlused", "E_AI_BNU": "Ettevõttele ei ole vaja"}
PIIR_MUUTUS = 2  # protsendipunkti: väiksemat muutust tegevusalal ei loeta kasvuks ega kahanemiseks (veapiire tabelis ei ole)


class Ryhmad:
    """sisu/ryhmad.csv otsinguks: v(tabel, näitaja, liik, rühm, geo, aasta) → arv või None."""

    def __init__(self, A):
        read = A.get("ryhmad") or []
        if not read:
            raise AndmeViga("Leht „Kes mida teeb?“ vajab faili sisu/ryhmad.csv (sait/lae_ryhmad.py)")
        self.x = {(r["tabel"], r["naitaja"], r["liik"], r["ryhm"], r["geo"], int(r["aasta"])): float(r["vaartus"]) for r in read}
        self.kuup = {r["tabel"]: r["uuendatud"] for r in read}
        # Statistikaameti tabelil on lugejale näha tabelilehe „Viimane uuendus“, mitte API ajatempel (parandus 26.12.2026)
        self.kuup.update({t: k for t, k in stat_lehtede_kuupaevad().items() if t in self.kuup})
        self.aasta = {}
        for (t, *_r, a_) in self.x:
            self.aasta[t] = max(self.aasta.get(t, 0), a_)

    def v(self, tabel, naitaja, liik, ryhm, geo=EE, aasta=None):
        return self.x.get((tabel, naitaja, liik, ryhm, geo, aasta or self.aasta[tabel]))

    def vaja(self, *voti, **kw):
        v = self.v(*voti, **kw)
        if v is None:
            raise AndmeViga(f"ryhmad.csv: rida puudub {voti} {kw}")
        return v

    def inimene(self, naitaja, ryhm, geo=EE):
        return self.v("isoc_ai_iaiu", naitaja, "inimesed", ryhm, geo)

    def eesti_paar(self, naitaja, ryhm):
        """Eesti inimesed Statistikaameti tabelist IT71: (aasta varem, uusim aasta) või None, kui üks kahest puudub."""
        y = self.aasta.get("IT71")
        if not y:
            return None
        v0, v1 = (self.v("IT71", naitaja, "inimesed", ryhm, EE, a_) for a_ in (y - 1, y))
        return None if v0 is None or v1 is None else (v0, v1)

    def eesti_vaja(self, naitaja, ryhm):
        paar = self.eesti_paar(naitaja, ryhm)
        if paar is None:
            raise AndmeViga(f"ryhmad.csv: Statistikaameti IT71 rida puudub ({naitaja}, {ryhm}); käivita sait/lae_ryhmad.py")
        return paar


def p0(v):
    return pr(v, 0)


# ---------------------------------------------------------------- joonised

def punktiread(read, lopp=100, samm=20, silt=""):
    """Kolm märki ühel teljel: Eesti (täidetud, fookus), ELi keskmine (kriips), Soome (tühi ring). Sama aasta ja küsitlus.
    read: [(nimi, alamtekst, ee, el, fi või None)]. Kui Soome arvu ei ole, jääb märk ära (tühja rida ei tehta)."""
    pos = lambda x: max(0.0, min(100.0, x / lopp * 100))  # noqa: E731
    out = ['<div class="ribad kmt" aria-hidden="true">']
    for nimi, alam, ee, el, fi in read:
        a_, b_ = sorted((pos(ee), pos(el)))
        out.append(
            f'<div class="rida"><span class="n">{e(nimi)}{f"<small>{e(alam)}</small>" if alam else ""}</span><span class="rada">'
            f'<i class="kmt-vahe" style="left:{a_:.2f}%;width:{b_ - a_:.2f}%"></i>'
            + (f'<span class="tapp fi" style="left:{pos(fi):.2f}%"></span>' if fi is not None else "")
            + f'<i class="kmt-el" style="left:{pos(el):.2f}%"></i><span class="tapp ee" style="left:{pos(ee):.2f}%"></span></span>'
            f'<span class="v">{p0(ee)}%</span></div>')
    tikid = "".join(f'<span style="left:{x / lopp * 100:.2f}%">{x}</span>' for x in range(0, lopp + 1, samm))
    out.append(f'<div class="telg" aria-hidden="true"><span></span><span class="rada">{tikid}</span><span>%</span></div></div>')
    out.append('<p class="margis kmt-leg" aria-hidden="true"><span><i class="tapp ee"></i>Eesti</span>'
               '<span><i class="kmt-el"></i>ELi keskmine</span><span><i class="tapp fi"></i>Soome</span></p>')
    lause = "; ".join(f"{nimi}: Eesti {p0(ee)}%, EL {p0(el)}%" + (f", Soome {p0(fi)}%" if fi is not None else "") for nimi, _, ee, el, fi in read)
    out.append(f'<p class="peidus">{e(silt)} {e(lause)}.</p>')
    return "".join(out)


def punktitabel(read, pealdis, esimene="Rühm"):
    rr = [[e(n) + (f"<small>{e(al)}</small>" if al else ""), pr(ee), pr(el), pr(fi) if fi is not None else "–"] for n, al, ee, el, fi in read]
    return tabel([esimene, "Eesti, %", "EL, %", "Soome, %"], rr, pealdis=pealdis, tel="1:46%")


def hantliread(read, lopp, samm, fookus=None, ref=None):
    """Kaks aastat ühel teljel (sama tabel, sama liigitus). read: [(nimi, alamtekst, vana, uus)]."""
    lopp = int(lopp)
    pos = lambda x: x / lopp * 100  # noqa: E731
    out = ['<div class="ribad hantlid kmt" aria-hidden="true">']
    for nimi, alam, v0, v1 in read:
        liik = "fookus" if nimi == fookus else ("ref" if nimi == ref else "")
        a_, b_ = sorted((pos(v0), pos(v1)))
        out.append(f'<div class="rida {liik}"><span class="n">{e(nimi)}{f"<small>{e(alam)}</small>" if alam else ""}</span><span class="rada">'
                   f'<span class="hant" style="left:{a_:.2f}%;width:{b_ - a_:.2f}%"></span>'
                   f'<span class="tapp vana" style="left:{pos(v0):.2f}%"></span><span class="tapp uus" style="left:{pos(v1):.2f}%"></span></span>'
                   f'<span class="v">{pr(v0)} → {pr(v1)}</span></div>')
    tikid = "".join(f'<span style="left:{x / lopp * 100:.2f}%">{x}</span>' for x in range(0, lopp + 1, samm))
    out.append(f'<div class="telg" aria-hidden="true"><span></span><span class="rada">{tikid}</span><span>%</span></div></div>')
    return "".join(out)


def laiad_ribad(read, lopp, samm, fookus=None, ref=None, k=1):
    """Tulbad nullist, pika nimega read. read: [(nimi, alamtekst, väärtus)]."""
    lopp = int(lopp)
    out = ['<div class="ribad lihtne kmt" aria-hidden="true">']
    for nimi, alam, v in read:
        liik = "fookus" if nimi == fookus else ("ref" if nimi == ref else "")
        out.append(f'<div class="rida {liik}"><span class="n">{e(nimi)}{f"<small>{e(alam)}</small>" if alam else ""}</span><span class="rada">'
                   f'<span class="tulp" style="width:{min(v, lopp) / lopp * 100:.2f}%"></span></span><span class="v">{pr(v, k)}%</span></div>')
    tikid = "".join(f'<span style="left:{x / lopp * 100:.2f}%">{x}</span>' for x in range(0, lopp + 1, samm))
    out.append(f'<div class="telg" aria-hidden="true"><span></span><span class="rada">{tikid}</span><span>%</span></div></div>')
    return "".join(out)


def _allikas(osad):
    return '<p class="allikas">Allikas: ' + "; ".join(f'<a href="{e(u)}">{e(t)}</a> ({e(l)})' for t, u, l in osad) + ".</p>"


def suur(s):
    """Esimene täht suureks; ülejäänud jääb nagu on (str.capitalize teeks „IT-spetsialistid“ väikeseks)."""
    return s[:1].upper() + s[1:]


def _vaike(v):
    """Vastus sõnaga: alla kümnendiku eraldi, muidu teemalehtede ühine piiride tabel."""
    return "Alla kümnendiku" if v < 10 else tt.sona_osa(v)


# Kaks lugemisviisi (Kadri 30.11.2026 16:59): Kokkuvõte = vastus sõnadega; Analüüs = kõik numbrid, muutus ja võrdlus ühes tabelis.
# Tehisaru kasutuse kasv ei ole iseenesest hea ega halb, seepärast on muutus noole ja numbriga, ilma rohelise ja punaseta.
LYLITI = ('<div class="vaade-l" role="group" aria-label="Vaade"><span>Vaade:</span>'
          '<button type="button" data-vaade="kokku" aria-pressed="true">Kokkuvõte</button>'
          '<button type="button" data-vaade="analuus" aria-pressed="false">Analüüs</button></div>')


def nool(v0, v1):
    d = v1 - v0
    return (f'<span class="va-m"><span aria-hidden="true">{"▲" if d > 0 else "▼" if d < 0 else "■"}</span> '
            f'{"+" if d >= 0 else "−"}{pr(abs(d))}</span>')


def a_rida(nimi, aasta, allikas, v, v0=None, el=None, markus=""):
    """Analüüsivaate tabeli rida: nimi, uusim, aasta varem, muutus noolega, ELi keskmine. Puuduv lahter on kriips või märkus."""
    return [f"{e(nimi)}<small>{aasta}, {e(allikas)}</small>", pr(v), pr(v0) if v0 is not None else f'<span class="va-p">{e(markus) or "–"}</span>',
            nool(v0, v) if v0 is not None else "–", pr(el) if el is not None else "–"]


def vordlus(read_, aasta, pealdis, lause, tabel_url, tabel_nimi, tabel_kuup, esimene="Rühm"):
    """ELi võrdlus klõpsu taga: lause, kolme märgiga joonis (Eesti, ELi keskmine, Soome) ja tabel. Sama aasta, sama küsitlus."""
    return (f'<h3 class="kmt-vrd">Võrdlus ELiga, {aasta}</h3><p class="alam">{e(lause)} Eesti, ELi keskmine ja Soome on samast küsitlusest.</p>'
            f'{punktiread(read_, silt=f"Võrdlus ELiga, {aasta}.")}{_allikas([(tabel_nimi, tabel_url, "uuendatud " + tabel_kuup)])}'
            f'{punktitabel(read_, pealdis, esimene)}')


def el_aasta_lause(y, yn):
    """ELi võrdluse aasta. Sügisel on Eurostat Statistikaametist aasta taga; pärast Eurostati detsembrikuist avaldamist
    on mõlemal sama aasta (17.12.2026) ja lause teist poolt ei ole vaja."""
    return (f"ELi võrdlus on {y}. aasta kohta." if y == yn else
            f"ELi võrdlus on {y}. aasta kohta; {yn}. aasta numbreid teiste riikide kohta veel ei ole.")


def muutuse_tabel(yn, read_, pealdis, esimene="Rühm"):
    """Kaks aastat ja muutus punktides. read_: [(nimi, alamtekst, aasta varem, uusim)]; yn = uusim aasta."""
    return tabel([esimene, f"{yn - 1}, %", f"{yn}, %", "Muutus, punkti"],
                 [[e(n), pr(v0), pr(v1), ("+" if v1 >= v0 else "−") + pr(abs(v1 - v0))] for n, _, v0, v1 in read_], pealdis=pealdis, tel="1:46%")


# ---------------------------------------------------------------- andmed lehe jaoks

def inimeste_read(R, naitaja, ryhmad):
    read = []
    for g in ryhmad:
        ee, el, fi = (R.inimene(naitaja, g, geo) for geo in (EE, ELK, FI))
        if ee is None or el is None:
            continue  # tühja rida ei näidata
        read.append((INIMESED[g][0], INIMESED[g][1], ee, el, fi))  # pikk määratlus: maaratlused()
    if len(read) < 2:
        raise AndmeViga(f"ryhmad.csv: näitaja {naitaja} kohta on alla kahe rühma")
    return read


def maaratlused(ryhmad):
    """Rühmade määratlus andmetabeli alla: nimi ja kes selles rühmas on."""
    return "".join(f"<li><b>{e(INIMESED[g][0])}</b>: {e(INIMESED[g][2])}.</li>" for g in ryhmad if INIMESED[g][2])


def ees_sona(read):
    """Mitmes rühmas on Eesti ELi keskmisest ees: sõna pealkirja jaoks."""
    n = sum(ee > el for _, _, ee, el, _ in read)
    return "igas rühmas" if n == len(read) else f"{sonaga(n, 'alaleytlev')} rühmal {SEESTYTLEV.get(len(read), str(len(read)) + '-st')}" if n else "mitte üheski rühmas"


def h1(A):
    R = Ryhmad(A)
    ict, muud = R.inimene(TOOL, "ISCO_ICT"), R.inimene(TOOL, "ISCO_ICTX")
    if ict is None or muud is None:
        raise AndmeViga("ryhmad.csv: IT-spetsialistide või teiste töötajate tööalane kasutus puudub")
    h0, h1_ = R.eesti_vaja(TOOL, "SAL_SELF_FAM")
    return (f"Tööl kasutab tehisaru **{p0(ict)}% IT-spetsialistidest** ja {p0(muud)}% teistest töötajatest ¦ "
            f"Ametirühmade uusim number on {R.aasta['isoc_ai_iaiu']}. aastast. Kõigist hõivatutest kasutas tehisaru tööl "
            f"{R.aasta['IT71']}. aastal {p0(h1_)}%, aasta varem {p0(h0)}%. ¶ "
            f'[Eurostat, isoc_ai_iaiu]({EUROSTAT.format("isoc_ai_iaiu")}) ({R.aasta["isoc_ai_iaiu"]}); '
            f'[Statistikaamet, tabel IT71]({SA_INIM.format("IT71")}) ({R.aasta["IT71"]})')


# ---------------------------------------------------------------- leht „Kes mida teeb?“

def kes(A, vaade, vaated):
    from abi import jaga, link
    R = Ryhmad(A)
    y = R.aasta["isoc_ai_iaiu"]
    kuup_in = kp(R.kuup["isoc_ai_iaiu"])
    url_in = EUROSTAT.format("isoc_ai_iaiu")

    # ---- inimesed ameti järgi: tööalane kasutus (ametirühmade lõige on ainult Eurostatis)
    AMETID = ["ISCO_ICT", "ISCO0_5", "SAL_SELF_FAM", "ISCO_ICTX", "ISCO6_9"]
    tool = inimeste_read(R, TOOL, AMETID)
    ee_vahemik = max(r[2] for r in tool) - min(r[2] for r in tool)
    # ---- Eesti uusim aasta ja muutus aastaga (Statistikaamet IT71): hõivatud, õppijad, töötud, vanuserühmad
    yn = R.aasta.get("IT71")
    hoiv_too = R.eesti_vaja(TOOL, "SAL_SELF_FAM")
    kuup_sa = kp(R.kuup["IT71"])
    url_sa = SA_INIM.format("IT71")
    SEISUND = ["STUD", "SAL_SELF_FAM", "UNE", "IND_TOTAL"]
    seis = inimeste_read(R, KASUTAS, SEISUND)  # ELi võrdlus, Eurostati aasta
    seis_ee = [(INIMESED[g][0], "", *R.eesti_vaja(KASUTAS, g)) for g in SEISUND]
    stud, hoiv, tootu = (R.eesti_vaja(KASUTAS, g) for g in ("STUD", "SAL_SELF_FAM", "UNE"))
    stud_oppes = R.eesti_paar(OPPES, "STUD")
    vanus = [(nimi, "", *paar) for g, nimi in VANUSED.items() if (paar := R.eesti_paar(KASUTAS, g))]

    # ---- ettevõtted tegevusala järgi: Eesti uusim tase (Statistikaamet IT1490) ja ELi võrdlus (Eurostat, aasta varasem)
    yb = R.aasta["isoc_eb_ain2"]
    alad = []
    for g in POHIALAD:
        ee, el, fi = (R.v("isoc_eb_ain2", "E_AI_TANY", "tegevusala", g, geo) for geo in (EE, ELK, FI))
        if ee is not None and el is not None:
            alad.append((EMTAK2008[g], EMTAK2008_NAITED.get(g, ""), ee, el, fi))
    alad.sort(key=lambda r: -r[2])
    kokku = tuple(R.vaja("isoc_eb_ain2", "E_AI_TANY", "tegevusala", "C10-S951_X_K", geo=geo) for geo in (EE, ELK, FI))
    el_ees = sum(r[2] > r[3] for r in alad)
    fi_read = [r for r in alad if r[4] is not None]
    fi_ees = sum(r[4] > r[2] for r in fi_read)
    ya = R.aasta["IT1490"]
    ev_nyyd = R.vaja("IT1490", "E_AI_TANY", "tegevusala", "TOTAL")
    alad_ee = sorted(((EMTAK2025[g], "", v) for g in EMTAK2025 if g != "TOTAL"
                      and (v := R.v("IT1490", "E_AI_TANY", "tegevusala", g)) is not None), key=lambda r: -r[2])
    if len(alad_ee) < 5:
        raise AndmeViga("ryhmad.csv: Statistikaameti IT1490 tegevusalade ridu on alla viie")
    yle = [r for r in alad_ee if r[2] >= 50]
    ylejaanud = max(r[2] for r in alad_ee if r[2] < 50)
    if yle:
        vastus_alad = (f"{sonaga(len(yle), 'alaleytlev').capitalize()} tegevusalal kasutab tehisaru üle poole ettevõtetest, "
                       f"teistel kuni {p0(ylejaanud)}%")
    else:
        vastus_alad = f"Ühelgi tegevusalal ei kasuta tehisaru üle poole ettevõtetest; suurim on {p0(alad_ee[0][2])}%"
    alad_ee_koos = sorted(alad_ee + [("Kõik tegevusalad kokku", "", ev_nyyd)], key=lambda r: -r[2])

    # ---- avalik sektor (OECD küsitlus; teine kogum, ei ole sama skaala)
    gk = A["avalik"]["genai-kesk"]

    # ---- tahvel: ainult Eesti numbrid; kriips ribal on Eesti aasta varasem tase
    def muutus(v0, v1):
        return f"{yn}; aasta varem {p0(v0)}% ({'+' if v1 >= v0 else '−'}{p0(abs(v1 - v0))} punkti)"

    def rida(kys, v, all_, ank, ava, mrk, eel=None, leht="", allikas="Eurostat isoc_ai_iaiu", kuup=kuup_in, liik="mõõdetud"):
        d = dict(kys=kys, ank=ank, ava=ava, sona=_vaike(v), arv=f"{p0(v)}%", all=all_,
                 pilt=osariba(v, 100, eu=eel, silt=f"{p0(v)}%" + (f", aasta varem {p0(eel)}%" if eel is not None else "")),
                 mrk=mrk, liik=liik, allikas=allikas, kuup=kuup)
        if leht:
            d["leht"] = leht
        return d

    def sa_rida(kys, paar, ank, ava, mrk):
        return rida(kys, paar[1], muutus(*paar), ank, ava, '<span class="tv-lg eu"></span>kriips = aasta varem. ' + mrk,
                    eel=paar[0], allikas="Statistikaamet IT71", kuup=kuup_sa)

    def el_lause(r):
        return f" ELi võrdlus ({y}): ELi keskmine {p0(r[3])}%."

    amet = {g: next(r for r in tool if r[0] == INIMESED[g][0]) for g in ("ISCO_ICT", "ISCO0_5", "ISCO6_9")}
    amet_all = f"{y}, ametirühmade uusim number"
    read = [
        sa_rida("Kõik hõivatud tööl", hoiv_too, "ametid", "Ava ametirühmade võrdlus",
                e(suur(INIMESED["SAL_SELF_FAM"][2])) + "; tehisaru kasutamine tööülesannetes viimase kolme kuu jooksul."),
        rida("IT-spetsialistid tööl", amet["ISCO_ICT"][2], amet_all, "tv-tahvel", "Ava arendajate tööriistad",
             e(INIMESED["ISCO_ICT"][2]) + "." + el_lause(amet["ISCO_ICT"]), leht="too-toovahendid.html"),
        rida("Kontori- ja teenindusametid tööl", amet["ISCO0_5"][2], amet_all, "ametid", "Ava ametirühmade võrdlus",
             e(suur(INIMESED["ISCO0_5"][2])) + "." + el_lause(amet["ISCO0_5"])),
        rida("Oskus- ja lihttööametid tööl", amet["ISCO6_9"][2], amet_all, "ametid", "Ava ametirühmade võrdlus",
             e(suur(INIMESED["ISCO6_9"][2])) + "." + el_lause(amet["ISCO6_9"])),
    ]
    if stud_oppes is not None:
        read.append(sa_rida("Õppijad õppetöös", stud_oppes, "seisund", "Ava õppijad, hõivatud ja töötud",
                            f"Õppetöös kasutamine on eraldi küsimus; üldse kasutas tehisaru {p0(stud[1])}% õppijatest."))
    read.append(sa_rida("Töötud, mis tahes eesmärgil", tootu, "seisund", "Ava õppijad, hõivatud ja töötud",
                        "Kasutus mis tahes eesmärgil viimase kolme kuu jooksul. Rühm on väike, seepärast on number suurema veaga."))
    read.append(dict(kys="Ettevõtted", ank="alad", ava="Ava tegevusalade võrdlus", sona=_vaike(ev_nyyd), arv=f"{pr(ev_nyyd)}%",
                     all=f"{ya}, vähemalt 10 hõivatuga ettevõtted", pilt=osariba(ev_nyyd, 100, silt=f"{pr(ev_nyyd)}%"),
                     mrk=(f"{ya}. aasta number on uue tegevusalade liigitusega (EMTAK 2025) ja seda ei võrrelda varasemate aastatega. "
                          f"ELi võrdlus on {yb}. aasta kohta: Eesti {pr(kokku[0])}%, ELi keskmine {pr(kokku[1])}%."),
                     liik="mõõdetud", allikas="Statistikaamet IT1490", kuup=kp(R.kuup["IT1490"])))
    read.append(dict(kys="Avaliku sektori uuendajad", ank="tahvel", leht="avalik-sektor.html", ava="Ava avaliku sektori leht",
                     sona=_vaike(float(gk["vaartus"])), arv=f'{gk["vaartus"]}%', all=f'keskvalitsuse uuendajatest ({gk["lugeja"]}/{gk["nimetaja"]})',
                     pilt=osariba(float(gk["vaartus"]), 100, silt=f'{gk["vaartus"]}%'),
                     mrk=e(gk["markus"]) + " Teine küsitlus ja teine kogum kui ülemistel ridadel.",
                     liik="mõõdetud", allikas="OECD, avaliku sektori innovatsiooniuuring", kuup=e(gk["koht"])))
    # ---- analüüsivaate tabel (lüliti ja read: LYLITI, a_rida)
    a_read = [a_rida("Kõik hõivatud tööl", yn, "Statistikaamet", hoiv_too[1], hoiv_too[0], R.inimene(TOOL, "SAL_SELF_FAM", ELK))]
    a_read += [a_rida(nimi, y, "Eurostat", amet[g][2], el=amet[g][3])
               for g, nimi in (("ISCO_ICT", "IT-spetsialistid tööl"), ("ISCO0_5", "Kontori- ja teenindusametid tööl"), ("ISCO6_9", "Oskus- ja lihttööametid tööl"))]
    if stud_oppes is not None:
        a_read.append(a_rida("Õppijad õppetöös", yn, "Statistikaamet", stud_oppes[1], stud_oppes[0], R.inimene(OPPES, "STUD", ELK)))
    a_read.append(a_rida("Töötud, mis tahes eesmärgil", yn, "Statistikaamet", tootu[1], tootu[0], R.inimene(KASUTAS, "UNE", ELK)))
    a_read.append(a_rida("Ettevõtted", ya, "Statistikaamet", ev_nyyd, el=kokku[1], markus="ei võrrelda"))
    a_read.append([f'Avaliku sektori uuendajad<small>OECD küsitlus, {gk["lugeja"]}/{gk["nimetaja"]} keskvalitsuse uuendajat</small>',
                   pr(float(gk["vaartus"]), 0), "–", "–", "–"])
    # ELi keskmise aasta: inimestel Eurostati isoc_ai_iaiu, ettevõtetel isoc_eb_ain2 uusim aasta. Need võivad erineda
    # (17.12.2026: inimesed 2026, ettevõtted 2025). Eesti sama aasta number on lauses ainult siis, kui tabeli uusim on uuem.
    el_veerg = f"ELi keskmine {y}, %" if y == yb else "ELi keskmine, %"
    samal = ([(y, "hõivatute", hoiv_too[0])] if y == yn - 1 else []) + ([(yb, "ettevõtete", kokku[0])] if yb != ya else [])
    if y == yb:
        el_markus = f"ELi keskmine on {y}. aasta kohta (Eurostat)"
        if len(samal) == 2:
            el_markus += f"; samal aastal oli Eesti hõivatute number {pr(hoiv_too[0])}% ja ettevõtete oma {pr(kokku[0])}%"
        elif samal:
            el_markus += f"; samal aastal oli Eesti {samal[0][1]} number {pr(samal[0][2])}%"
    else:
        el_markus = f"ELi keskmine on Eurostati uusima aasta kohta: inimesed {y}, ettevõtted {yb}"
        if samal:
            el_markus += "; " + " ja ".join(f"{a_}. aastal oli Eesti {kelle} number {pr(v)}%" for a_, kelle, v in samal)
    el_markus += ". "
    analuus = (tabel(["Rühm", "Uusim, %", "Aasta varem, %", "Muutus, punkti", el_veerg], a_read,
                     pealdis="Tehisaru kasutus Eestis rühmade kaupa: uusim number, aasta varasem tase, muutus ja ELi keskmine", tel="1:34% -3")
               + f'<p class="alam">Muutus on protsendipunktides sama allika kahe aasta vahel. Ametirühmade kohta on siin ainult uusim aasta ({y}). '
                 f'Ettevõtete {ya}. aasta numbrit ei võrrelda varasemaga, sest tegevusalade liigitus muutus. {el_markus}'
                 'Kasutuse kasv ei ole iseenesest hea ega halb, seepärast näitab nool ainult suunda.</p>')
    sec_tahvel = tt.vastustahvel(
        "tahvel", "Kui suur osa igast rühmast Eestis tehisaru kasutab?",
        f'Kõik numbrid on Eesti kohta. Hõivatute, õppijate ja töötute read on {yn}. aastast<span class="v-kokku"> ja kriips ribal näitab aasta varasemat taset</span>. '
        f"Ametirühmade uusim number on {y}. aastast. Ettevõtete ja avaliku sektori rida on eri küsitlusest: neid teiste ridadega ei võrrelda.",
        read, ees=LYLITI, lisa=analuus)

    amet_ee = sorted(((n, al, ee) for n, al, ee, _el, _fi in tool), key=lambda r: -r[2])
    ict, kasi = amet["ISCO_ICT"], amet["ISCO6_9"]
    sec_amet = f"""
<section class="jaotis" id="ametid" aria-labelledby="h-ametid">
  <header>
    <h2 id="h-ametid">{tm.kys("Kes kasutab tehisaru tööl?", f"IT-spetsialistidest {p0(ict[2])}%, oskus- ja lihttööametites {p0(kasi[2])}%")}</h2>
    <p class="alam">Ametirühmade uusim number on {y}. aastast: IT-spetsialiste ning oskus- ja lihttööametites töötajaid lahutab {p0(ee_vahemik)} protsendipunkti.
      Kõigist hõivatutest kasutas tehisaru tööl {yn}. aastal {pr(hoiv_too[1])}%, aasta varem {pr(hoiv_too[0])}% (<a href="{url_sa}">Statistikaamet, IT71</a>).</p>
  </header>
  <figure aria-labelledby="g-ametid">
    <figcaption><span class="gt" id="g-ametid">Tehisaru tööl kasutanud inimesed Eestis ametirühma järgi, {y}, % rühmast</span>
      <span class="gs">Generatiivse tehisaru tööriistad tööülesannetes viimase kolme kuu jooksul, inimeste enda vastused.</span></figcaption>
    {laiad_ribad(amet_ee, 100, 20, fookus=ict[0], ref=INIMESED["SAL_SELF_FAM"][0], k=0)}
    <p class="peidus">{e("; ".join(f"{n}: {p0(v)}%" for n, _, v in amet_ee))}.</p>
    {_allikas([("Eurostat, isoc_ai_iaiu, Eesti rida", url_in, "uuendatud " + kuup_in)])}
    <details><summary>Näita võrdlust ELiga, andmetabelit ja rühmade määratlust</summary><div>
      {vordlus(tool, y, f"Tehisaru tööl kasutanud inimesed ametirühma järgi, {y}", f"Eesti oli {ees_sona(tool)} ELi keskmisest ees.", url_in, "Eurostat, isoc_ai_iaiu", kuup_in)}
      <ul class="kmt-piir">{maaratlused(AMETID)}</ul>
      <p class="alam">Rühmad on Eurostati omad ja kattuvad osaliselt: IT-spetsialistid on ka kontori- ja teenindusametite sees ning mõlemad on kõigi hõivatute sees. Ridu ei liideta.</p></div></details>
  </figure>
  <p class="ps">Mis on aastaga muutunud ja mis takistab: {link(vaated, "kontoritoo", "Kontoritöö ja spetsialistid")}. Arendajate tööriistad: <a href="too-toovahendid.html">Arendajad ja IT</a>.</p>
</section>"""

    kasv = max(seis_ee[:3], key=lambda r: r[3] - r[2])
    oppes_lause = (f" Õppijatest {p0(stud_oppes[1])}% kasutas seda õppetöös (aasta varem {p0(stud_oppes[0])}%)." if stud_oppes is not None else "")
    fig_vanus = ""
    if len(vanus) >= 4:
        fig_vanus = f"""
    <figure aria-labelledby="g-vanus">
      <figcaption><span class="gt" id="g-vanus">Tehisaru kasutanud inimesed Eestis vanuse järgi, {yn - 1} → {yn}, % rühmast</span>
        <span class="gs">Tühi ring on {yn - 1}, täidetud {yn}. Vanuserühmad on Statistikaameti omad; ELi võrdluses on teised vanusepiirid.</span></figcaption>
      {hantliread(vanus, 100, 20)}
      <p class="peidus">{e("; ".join(f"{n}: {pr(v0)}% → {pr(v1)}%" for n, _, v0, v1 in vanus))}.</p>
      {_allikas([("Statistikaamet, IT71", url_sa, "avaldatud " + kuup_sa)])}
      <details><summary>Näita andmetabelit</summary><div>{muutuse_tabel(yn, vanus, f"Tehisaru kasutanud inimesed vanuse järgi, {yn - 1} ja {yn}", "Vanus")}</div></details>
    </figure>"""
    sec_seis = f"""
<section class="jaotis" id="seisund" aria-labelledby="h-seisund">
  <header>
    <h2 id="h-seisund">{tm.kys("Kes on tehisaru üldse kasutanud?", f"Õppijatest {p0(stud[1])}%, hõivatutest {p0(hoiv[1])}% ja töötutest {p0(tootu[1])}%")}</h2>
    <p class="alam">{yn}. aasta, kasutus mis tahes eesmärgil: tööl, õppimiseks või isiklikuks tarbeks. Aastaga kasvas kasutus kõige rohkem rühmas „{e(kasv[0].lower())}“: {p0(kasv[2])}%-lt {p0(kasv[3])}%-le.{oppes_lause}</p>
  </header>
  <div class="kaks vordne">
    <figure aria-labelledby="g-seisund">
      <figcaption><span class="gt" id="g-seisund">Tehisaru kasutanud inimesed Eestis tööturu seisundi järgi, {yn - 1} → {yn}, % rühmast</span>
        <span class="gs">Generatiivse tehisaru tööriistad viimase kolme kuu jooksul. Tühi ring on {yn - 1}, täidetud {yn}.</span></figcaption>
      {hantliread(seis_ee, 100, 20, ref=INIMESED["IND_TOTAL"][0])}
      <p class="peidus">{e("; ".join(f"{n}: {pr(v0)}% → {pr(v1)}%" for n, _, v0, v1 in seis_ee))}.</p>
      {_allikas([("Statistikaamet, IT71", url_sa, "avaldatud " + kuup_sa)])}
      <details><summary>Näita võrdlust ELiga, andmetabelit ja rühmade määratlust</summary><div>
        {muutuse_tabel(yn, seis_ee, f"Tehisaru kasutanud inimesed tööturu seisundi järgi, {yn - 1} ja {yn}")}
        {vordlus(seis, y, f"Tehisaru kasutanud inimesed tööturu seisundi järgi, {y}", f"{el_aasta_lause(y, yn)} Eesti oli {ees_sona(seis)} ELi keskmisest ees.", url_in, "Eurostat, isoc_ai_iaiu", kuup_in)}
        <ul class="kmt-piir">{maaratlused(SEISUND)}</ul></div></details>
    </figure>{fig_vanus}
  </div>
  <p class="ps">Milleks õppijad ja töötud tehisaru kasutavad: {link(vaated, "oppijad", "Õppijad ja tööotsijad")}. Kõigi 16–74-aastaste numbrid, digioskused ja Eesti koht ELis on {link(vaated, "inimesed", "sama lehe üksikasjades")}.</p>
</section>"""

    fi_lause = (f" Soome oli ees {sonaga(fi_ees, 'alaleytlev')} tegevusalal {SEESTYTLEV.get(len(fi_read), str(len(fi_read)))}, mille kohta Soome number on avaldatud."
                if fi_read else "")
    alad_koos = [("Kõik tegevusalad kokku", "", *kokku)] + alad
    vrd_alad = (f"ELi võrdlus on {yb}. aasta kohta ja vana liigitusega (EMTAK 2008), seepärast on tegevusalade nimed ja numbrid teised kui ülemisel joonisel. "
                f"Eesti oli ELi keskmisest ees {sonaga(el_ees, 'alaleytlev')} tegevusalal {SEESTYTLEV.get(len(alad), str(len(alad)))}.{fi_lause} "
                "Soome märk puudub, kui numbrit ei ole avaldatud.")
    sec_alad = f"""
<section class="jaotis" id="alad" aria-labelledby="h-alad">
  <header>
    <h2 id="h-alad">{tm.kys("Millistel tegevusaladel ettevõtted tehisaru kasutavad?", e(vastus_alad))}</h2>
    <p class="alam">{ya}. aastal kasutas Eestis tehisaru {pr(ev_nyyd)}% vähemalt 10 hõivatuga ettevõtetest. Tegevusalad on uue liigituse (EMTAK 2025) järgi ja varasemate aastatega neid ei võrrelda.</p>
  </header>
  <figure aria-labelledby="g-alad">
    <figcaption><span class="gt" id="g-alad">Tehisaru kasutavad ettevõtted Eestis tegevusala järgi, {ya}, % vähemalt 10 hõivatuga ettevõtetest</span>
      <span class="gs">Vähemalt ühe tehisarutehnoloogia kasutus. Uues liigituses on näiteks „Info ja side“ jagatud kaheks.</span></figcaption>
    {laiad_ribad(alad_ee_koos, 100, 20, ref="Kõik tegevusalad kokku")}
    <p class="peidus">{e("; ".join(f"{n}: {pr(v)}%" for n, _, v in alad_ee_koos))}.</p>
    {_allikas([("Statistikaamet, IT1490", SA.format("IT1490"), "uuendatud " + kp(R.kuup["IT1490"]))])}
    <details><summary>Näita võrdlust ELiga ja andmetabelit</summary><div>
      {vordlus(alad_koos, yb, f"Tehisaru kasutavad ettevõtted tegevusala järgi, {yb}", vrd_alad, EUROSTAT.format("isoc_eb_ain2"), "Eurostat, isoc_eb_ain2", kp(R.kuup["isoc_eb_ain2"]), "Tegevusala")}</div></details>
  </figure>
  <p class="ps">Mis aastaga muutus, milleks tehisaru kasutatakse ja mis takistab: {link(vaated, "ettevotted", "ettevõtete leht", "muutus")}.</p>
</section>"""

    piirangud = [
        "Kui sageli ja kui hästi tehisaru kasutatakse. Küsitlus loeb kasutajaks igaühe, kes kasutas generatiivse tehisaru tööriista viimase kolme kuu jooksul vähemalt korra.",
        "Miks rühmad erinevad. Rühmad erinevad töö sisu, vanuse ja hariduse poolest; küsitlus ei mõõda põhjust.",
        "Kas kasutamine teeb tööd paremaks. Seda näitavad katsed ja uuringud, mitte kasutuse osakaal.",
        "Täpset ametit. Ametirühmad on laiad: kontori- ja teenindusametite sees on nii juhid ja spetsialistid kui ka müüjad.",
        f"Ametirühmade {yn}. aasta numbreid. Statistikaamet ametirühmade lõiget ei avalda; see tuleb Eurostatist umbes aasta hiljem.",
        "Väikeste rühmade täpset taset. Õppijate, töötute ja IT-spetsialistide numbrid on suurema valimiveaga; Eurostat märgib ebakindla numbri eraldi märkega ja nendel numbritel seda märget ei ole.",
        "Alla 10 hõivatuga ettevõtteid. Ettevõtete küsitlus neid ei hõlma.",
    ]
    sec_piir = f"""
<section class="jaotis" id="ei-naita" aria-labelledby="h-ei-naita">
  <header><h2 id="h-ei-naita">Mida need numbrid ei näita</h2></header>
  <ul class="kmt-piir">{"".join(f"<li><b>{e(t.split('. ')[0])}.</b> {e(t.split('. ', 1)[1])}</li>" for t in piirangud)}</ul>
</section>"""

    t_allikad = tm.allikate_plokk([
        ("Eesti inimesed rühmade kaupa, Statistikaamet IT71", url_sa, R.kuup["IT71"], f"{yn - 1} ja {yn}, 16–74-aastased; % kõigist rühma inimestest"),
        ("Eesti ettevõtted tegevusala järgi, Statistikaamet IT1490", SA.format("IT1490"), R.kuup["IT1490"], f"{ya}, EMTAK 2025; varasemate aastatega ei võrrelda"),
        ("Ametirühmad ja ELi võrdlus, Eurostat isoc_ai_iaiu", url_in, R.kuup["isoc_ai_iaiu"], f"{y}, 16–74-aastased; Eesti, ELi keskmine ja Soome"),
        ("Ettevõtete ELi võrdlus, Eurostat isoc_eb_ain2", EUROSTAT.format("isoc_eb_ain2"), R.kuup["isoc_eb_ain2"], f"{yb}, vähemalt 10 hõivatuga ettevõtted"),
    ])
    lead = ""  # Kadri 9.12.2026: pealkirja all kuni kaks lauset; mis lehel on, ütleb rida „Sellel lehel“
    return jaga(A, vaade, lead, [], [
        ("tahvel", [("tahvel", "Ülevaade")], sec_tahvel),
        ("ametid", [("ametid", "Ametid")], sec_amet),
        ("seisund", [("seisund", "Õppijad ja töötud")], sec_seis),
        ("alad", [("alad", "Ettevõtted")], sec_alad),
        ("ei-naita", [("ei-naita", "Mida ei näita")], sec_piir),
        ("allikad", [("t-allikad", "Allikad")], t_allikad),
    ])


# ---------------------------------------------------------------- ettevõtete lehe rühmaplokid

# Värske märk statistika kõrval (Kadri 29.11: mitte ainult 2025). Ametlik loendus: Eesti.ai projektide kokkuvõte 10.12.2026.
EESTIAI_KOKKUVOTE = "https://eesti.ai/sites/default/files/documents/2026-12/Eesti.ai%20projektide%20kokkuv%C3%B5te%2010.12.2026.pdf"
EIS_TOETUS = (
    '<div class="eis-mark"><p><b>Värskem märk 2026. aastast.</b> EIS-i tehisaru kasutuselevõtu toetus andis projektile 20 000 eurot, '
    'eelarve oli 2 miljonit eurot. Taotlemine avati ja suleti 24.08.2026. Taotlusi tuli 223 ja toetuse sai 100 projekti. '
    'See näitab ettevõtete huvi, mitte seda, kui paljud tehisaru juba kasutavad.</p>'
    '<p class="allikas">Allikas: <a href="https://eis.ee/teenused/tehisaru-toetus/">EIS</a>; '
    f'<a href="{EESTIAI_KOKKUVOTE}">Eesti.ai projektide kokkuvõte, 10.12.2026</a>.</p></div>')


def ettevotete_plokid(A):
    """Kolm küsimust ettevõtete kohta: mis aastaga muutus, milleks kasutatakse, mis takistab.
    Tagastab [(võti, [(ankur, nimi)], html)] lehe „Ettevõtted“ jaoks. Tühja plokki ei tehta."""
    R = Ryhmad(A)
    t, y1 = "IT149", R.aasta["IT149"]
    y0 = y1 - 1
    url149 = SA.format("IT149")
    kuup149 = kp(R.kuup["IT149"])

    def paar(liik, g):
        return R.v(t, "E_AI_TANY", liik, g, aasta=y0), R.v(t, "E_AI_TANY", liik, g, aasta=y1)

    # ---- mis aastaga muutus: tegevusalad (põhialad ja finants), 2024 → 2025 sama tabeli sees
    alad = []
    for g in POHIALAD + ["K"]:
        v0, v1 = paar("tegevusala", g)
        if v0 is not None and v1 is not None:
            alad.append((EMTAK2008[g], EMTAK2008_NAITED.get(g, ""), v0, v1))
    if len(alad) < 5:
        return []
    alad.sort(key=lambda r: -r[3])
    k0, k1 = paar("tegevusala", "TOTAL")
    kasvas = [r for r in alad if r[3] - r[2] > PIIR_MUUTUS]
    suurim = max(alad, key=lambda r: r[3] - r[2])
    vastus = (f"Kasutus kasvas {sonaga(len(kasvas), 'alaleytlev')} tegevusalal {SEESTYTLEV.get(len(alad), str(len(alad)))}, "
              f"kõige rohkem alal „{suurim[0][0].lower() + suurim[0][1:]}“")
    lopp = 10 * -(-max(max(r[2], r[3]) for r in alad) // 10)
    koik = sorted(((EMTAK2008[g], *paar("tegevusala", g)) for g in EMTAK2008 if g != "TOTAL"), key=lambda r: -(r[2] or 0))
    tbl_alad = tabel(["Tegevusala", f"{y0}, %", f"{y1}, %", "Muutus, punkti"],
                     [[e(n), pr(v0), pr(v1), ("+" if v1 >= v0 else "") + pr(v1 - v0)] for n, v0, v1 in [("Kõik tegevusalad kokku", k0, k1)] + koik
                      if v0 is not None and v1 is not None],
                     pealdis=f"Tehisaru kasutavad ettevõtted tegevusala järgi, {y0} ja {y1}", tel="1:46%")
    suur = [(SUURUSED[g], *paar("suurus", g)) for g in SUURUSED]
    ya = R.aasta["IT1490"]
    suur26 = {g: R.v("IT1490", "E_AI_TANY", "suurus", g) for g in SUURUSED}
    tbl_suur = tabel(["Ettevõtte suurus", f"{y0}, %", f"{y1}, %", "Muutus, punkti", f"{ya}, % (uus liigitus)"],
                     [[e(n), pr(v0), pr(v1), "+" + pr(v1 - v0) if v1 >= v0 else pr(v1 - v0), pr(suur26[g]) if suur26[g] is not None else "–"]
                      for (n, v0, v1), g in zip(suur, SUURUSED) if v0 is not None and v1 is not None],
                     pealdis=f"Tehisaru kasutavad ettevõtted suuruse järgi, {y0}, {y1} ja {ya}", tel="1:34% -4")
    sec_muutus = f"""
<section class="jaotis" id="muutus" aria-labelledby="h-muutus">
  <header>
    <h2 id="h-muutus">{tm.kys("Mis aastaga muutus?", e(vastus))}</h2>
    <p class="alam">Kõigi tegevusalade peale kokku kasvas kasutus {pr(k0)}%-lt {pr(k1)}%-le ({y0} → {y1}). Kasvuks on loetud muutus üle {PIIR_MUUTUS} protsendipunkti, sest tabelis ei ole veapiire.
      {ya}. aasta tase tegevusalade kaupa on <a href="kes-mida-teeb.html#alad">lehel „Kes mida teeb?“</a>: tegevusalade liigitus muutus ja seda ei võrrelda {y1}. aastaga.</p>
  </header>
    <figure aria-labelledby="g-muutus">
      <figcaption><span class="gt" id="g-muutus">Tehisaru kasutavad ettevõtted tegevusala järgi, {y0} → {y1}, %</span>
        <span class="gs">Vähemalt 10 hõivatuga ettevõtted; tühi ring on {y0}, täidetud {y1}. Sama tabel ja sama liigitus (EMTAK 2008).</span></figcaption>
      {hantliread([("Kõik tegevusalad kokku", "", k0, k1)] + alad, lopp, 10 if lopp <= 60 else 20, fookus=suurim[0], ref="Kõik tegevusalad kokku")}
      <p class="peidus">{e("; ".join(f"{n}: {pr(v0)}% → {pr(v1)}%" for n, _, v0, v1 in alad))}.</p>
      {_allikas([("Statistikaamet, IT149", url149, "avaldatud " + kuup149)])}
      <details><summary>Näita andmetabelit: kõik tegevusalad ja ettevõtte suurus</summary><div>{tbl_alad}{tbl_suur}
        <p class="alam">Väikeste tegevusalade numbrid kõiguvad aastast aastasse rohkem (näiteks põllumajandus, kunst ja vaba aeg); neid joonisel ei ole. {ya}. aasta veerg on uue liigitusega ja muutust selle suhtes ei arvutata.</p></div></details>
    </figure>
</section>"""

    # ---- milleks kasutatakse (uusim aasta, kus otstarve on avaldatud) ja mis takistab (viimane aasta, kus küsiti)
    def aasta_kus(naitajad):
        aastad = sorted({a_ for (tb, n, l, g, geo, a_) in R.x if tb == t and n in naitajad and g == "TOTAL" and l == "tegevusala"})
        return aastad[-1] if aastad else None

    yo, yt = aasta_kus(OTSTARVE), aasta_kus(TAKISTUS)
    plokid = [("muutus", [("muutus", "Mis muutus?")], sec_muutus)]
    if yo:
        ots = sorted(((nimi, "", R.v(t, n, "tegevusala", "TOTAL", aasta=yo)) for n, nimi in OTSTARVE.items()), key=lambda r: -(r[2] or 0))
        ots = [r for r in ots if r[2] is not None]
        sees = {nimi: OTSTARVE_SEES[n] for n, nimi in OTSTARVE.items()}
        kogu = R.vaja(t, "E_AI_TANY", "tegevusala", "TOTAL", aasta=yo)
        fig_ots = f"""
    <figure aria-labelledby="g-milleks">
      <figcaption><span class="gt" id="g-milleks">Milleks ettevõtted tehisaru kasutavad, {yo}, % kõigist ettevõtetest</span>
        <span class="gs">Jagaja on kõik vähemalt 10 hõivatuga ettevõtted, mitte ainult tehisaru kasutajad: tehisaru kasutas {pr(kogu)}%. Üks ettevõte võib olla mitmes reas.</span></figcaption>
      {laiad_ribad(ots, 10 * -(-ots[0][2] // 10), 5 if ots[0][2] <= 20 else 10, fookus=ots[0][0])}
      <p class="peidus">{e("; ".join(f"{n}: {pr(v)}%" for n, _, v in ots))}.</p>
      {_allikas([("Statistikaamet, IT149", url149, "avaldatud " + kuup149)])}
    </figure>"""
        fig_tak, vastus_tak = "", ""
        if yt:
            tak = sorted(((nimi, "", R.v(t, n, "tegevusala", "TOTAL", aasta=yt)) for n, nimi in TAKISTUS.items()), key=lambda r: -(r[2] or 0))
            tak = [r for r in tak if r[2] is not None]
            kaalus = R.v(t, "E_AI_EC", "tegevusala", "TOTAL", aasta=yt)
            if tak and kaalus is not None:
                vastus_tak = (f"Ettevõtteid, kes tehisaru kaalusid, aga ei kasutanud, takistas {yt}. aastal kõige sagedamini see, "
                              f"et {tak[0][0][0].lower() + tak[0][0][1:]}. Uuemat aastat selle küsimuse kohta ei ole.")
                fig_tak = f"""
    <figure aria-labelledby="g-takistus">
      <figcaption><span class="gt" id="g-takistus">Mis takistas tehisaru kaalunud ettevõtteid, {yt}, % kõigist ettevõtetest</span>
        <span class="gs">Küsiti ainult ettevõtetelt, kes on tehisaru kasutamist kaalunud, aga ei kasuta seda: neid oli {pr(kaalus)}% kõigist. Uuemat aastat selle küsimuse kohta avaldatud ei ole.</span></figcaption>
      {laiad_ribad(tak, 10 * -(-kaalus // 10) if kaalus > tak[0][2] else 10, 2 if kaalus <= 10 else 5, fookus=tak[0][0])}
      <p class="peidus">{e("; ".join(f"{n}: {pr(v)}%" for n, _, v in tak))}.</p>
      {_allikas([("Statistikaamet, IT149", url149, "avaldatud " + kuup149)])}
    </figure>"""
        esi = [sees[r[0]] for r in ots[:2]]
        sec_milleks = f"""
<section class="jaotis" id="milleks" aria-labelledby="h-milleks">
  <header>
    <h2 id="h-milleks">{tm.kys("Milleks tehisaru kasutatakse ja mis takistab?", e(f"Kõige sagedamini {esi[0]} ning {esi[1]}"))}</h2>
    {f'<p class="alam">{e(vastus_tak)}</p>' if vastus_tak else ""}
  </header>
  <div class="kaks vordne">{fig_ots}{fig_tak}
  </div>
  {EIS_TOETUS}
</section>"""
        plokid.append(("milleks", [("milleks", "Milleks?")], sec_milleks))
    return plokid
