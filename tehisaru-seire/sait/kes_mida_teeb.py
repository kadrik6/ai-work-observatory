"""Leht „Kes mida teeb?“ ja ettevõtete rühmaplokid (uus ülesehitus, Kadri 30.11.2026: „hakkame soovituste järgi ehitama“).

Lugeja on töötaja, kelle ametit tehisaru muudab; tema küsimus on „mis suunda võtta“. See leht näitab, kes Eestis
tehisaru juba kasutab: inimesed ameti ja tööturu seisundi järgi, ettevõtted tegevusala järgi. Reeglid:
  - Eesti kõrval on alati sama aasta ELi keskmine ja Soome (Eurostat), mitte eri aastate numbrid;
  - ettevõtete 2026. aasta numbrit (Statistikaamet IT1490, EMTAK 2025) ei võrrelda 2025. aastaga (IT149, EMTAK 2008):
    kataloogi klass „osaliselt“ = eraldi vaade, kasvu ei arvutata. Aasta muutus on 2024 → 2025 tabeli IT149 sees;
  - rühmade vahet ei seletata inimeste omadustega; küsitlus ei mõõda põhjust ega tulemust;
  - pealkirjade sõnad arvutatakse andmetest (sisu/ryhmad.csv, sait/lae_ryhmad.py), tühja rida ei näidata.
"""
import andmekiht as andmed
import teema_tahvel as tt
import teemamall as tm
from abi import SEESTYTLEV, sonaga
from andmekiht import AndmeViga
from avaleht_tahvel import osariba
from komponendid import e, kp, pr, tabel

EUROSTAT = "https://ec.europa.eu/eurostat/databrowser/view/{}/default/table"
SA = "https://andmed.stat.ee/et/stat/majandus__infotehnoloogia__infotehnoloogia-ettevottes/{}"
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
    "STUD": ("Õppijad", "", "õpilased ja üliõpilased alates 16. eluaastast"),
    "UNE": ("Töötud", "", "inimesed, kes vastasid, et on töötud"),
    "IND_TOTAL": ("Kõik 16–74-aastased", "", ""),
}
TOOL, KASUTAS, OPPES = "I_IUAIWP", "I_IUAI", "I_IUAIFE"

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


def _vaike(v):
    """Vastus sõnaga: alla kümnendiku eraldi, muidu teemalehtede ühine piiride tabel."""
    return "Alla kümnendiku" if v < 10 else tt.sona_osa(v)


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
    read = inimeste_read(R, TOOL, ["ISCO_ICT", "ISCO_ICTX", "ISCO0_5", "ISCO6_9"])
    return (f"Tööl kasutab tehisaru **{p0(ict)}% IT-spetsialistidest** ja {p0(muud)}% teistest töötajatest ¦ "
            f"{R.aasta['isoc_ai_iaiu']}. aasta küsitluses oli Eesti {ees_sona(read)} ELi keskmisest ees.")


# ---------------------------------------------------------------- leht „Kes mida teeb?“

def kes(A, vaade, vaated):
    from abi import jaga, link
    R = Ryhmad(A)
    y = R.aasta["isoc_ai_iaiu"]
    kuup_in = kp(R.kuup["isoc_ai_iaiu"])
    url_in = EUROSTAT.format("isoc_ai_iaiu")

    # ---- inimesed ameti järgi: tööalane kasutus
    AMETID = ["ISCO_ICT", "ISCO0_5", "SAL_SELF_FAM", "ISCO_ICTX", "ISCO6_9"]
    tool = inimeste_read(R, TOOL, AMETID)
    ee_vahemik = max(r[2] for r in tool) - min(r[2] for r in tool)
    riigi_vahe = max(abs(r[2] - r[3]) for r in tool)
    vastus_amet = ("Ametirühmade vahe on suurem kui riikide vahe" if ee_vahemik > 2 * riigi_vahe
                   else "Vahe on nii ametirühmade kui ka riikide vahel")
    # ---- tööturu seisundi järgi: kasutas üldse
    SEISUND = ["STUD", "SAL_SELF_FAM", "UNE", "IND_TOTAL"]
    seis = inimeste_read(R, KASUTAS, SEISUND)
    stud, hoiv, tootu = (R.inimene(KASUTAS, g) for g in ("STUD", "SAL_SELF_FAM", "UNE"))
    stud_oppes = R.inimene(OPPES, "STUD")
    # ---- 2026. aasta seis Eestis (Statistikaamet; riikide ja rühmade võrdlust selle aasta kohta veel ei ole)
    try:
        nyyd = andmed.kataloogist(A, "sa-it71", "EE", y + 1)
        nyyd_too = andmed.kataloogist(A, "sa-it71-too-hoivatud", "EE", y + 1)
        tana = (f'{y + 1}. aasta kohta on olemas ainult Eesti koondnumber: tehisaru kasutas {pr(nyyd["vaartus"])}% 16–74-aastastest '
                f'ja tööl {pr(nyyd_too["vaartus"])}% hõivatutest (Statistikaamet, tabel IT71). Rühmade ja riikide võrdlus tuleb Eurostatist hiljem.')
    except AndmeViga:
        tana = ""

    # ---- ettevõtted tegevusala järgi (Eurostat, sama aasta EL ja Soome)
    yb = R.aasta["isoc_eb_ain2"]
    alad = []
    for g in POHIALAD:
        ee, el, fi = (R.v("isoc_eb_ain2", "E_AI_TANY", "tegevusala", g, geo) for geo in (EE, ELK, FI))
        if ee is not None and el is not None:
            alad.append((EMTAK2008[g], EMTAK2008_NAITED.get(g, ""), ee, el, fi))
    alad.sort(key=lambda r: -r[2])
    kokku = tuple(R.vaja("isoc_eb_ain2", "E_AI_TANY", "tegevusala", "C10-S951_X_K", geo=geo) for geo in (EE, ELK, FI))
    yle = [r for r in alad if r[2] >= 50]
    ylejaanud = max(r[2] for r in alad if r[2] < 50)
    if yle:
        vastus_alad = (f"{sonaga(len(yle), 'alaleytlev').capitalize()} tegevusalal kasutab tehisaru üle poole ettevõtetest, "
                       f"teistel kuni {p0(ylejaanud)}%")
    else:
        vastus_alad = f"Ühelgi tegevusalal ei kasuta tehisaru üle poole ettevõtetest; suurim on {p0(alad[0][2])}%"
    el_ees = sum(r[2] > r[3] for r in alad)
    fi_read = [r for r in alad if r[4] is not None]
    fi_ees = sum(r[4] > r[2] for r in fi_read)
    ya = R.aasta["IT1490"]
    ev_nyyd = R.vaja("IT1490", "E_AI_TANY", "tegevusala", "TOTAL")

    # ---- avalik sektor (OECD küsitlus; teine kogum, ei ole sama skaala)
    gk = A["avalik"]["genai-kesk"]

    # ---- tahvel
    def rida(kys, v, el, fi, all_, ank, ava, mrk, leht="", allikas="Eurostat isoc_ai_iaiu", kuup=kuup_in, liik="mõõdetud"):
        d = dict(kys=kys, ank=ank, ava=ava, sona=_vaike(v), arv=f"{p0(v)}%", all=all_,
                 pilt=osariba(v, 100, eu=el, silt=f"Eesti {p0(v)}%" + (f", EL {p0(el)}%" if el is not None else "")),
                 mrk=mrk, liik=liik, allikas=allikas, kuup=kuup)
        if leht:
            d["leht"] = leht
        return d

    def vordlus(el, fi):
        return f"{y}; EL {p0(el)}%" + (f", Soome {p0(fi)}%" if fi is not None else "")

    ict = next(r for r in tool if r[0] == INIMESED["ISCO_ICT"][0])
    muud = next(r for r in tool if r[0] == INIMESED["ISCO_ICTX"][0])
    kasi = next(r for r in tool if r[0] == INIMESED["ISCO6_9"][0])
    leg_el = '<span class="tv-lg eu"></span>kriips = ELi keskmine. '
    read = [
        rida("IT-spetsialistid tööl", ict[2], ict[3], ict[4], vordlus(ict[3], ict[4]), "tv-tahvel",
             "Ava arendajate tööriistad", leg_el + e(INIMESED["ISCO_ICT"][2]) + ".", leht="too-toovahendid.html"),
        rida("Teised töötajad tööl", muud[2], muud[3], muud[4], vordlus(muud[3], muud[4]), "ametid",
             "Ava ametirühmade võrdlus", leg_el + "Kõik hõivatud, kes ei ole IT-spetsialistid; kontori- ja oskustööametid on graafikul eraldi."),
        rida("Oskus- ja lihttööametid tööl", kasi[2], kasi[3], kasi[4], vordlus(kasi[3], kasi[4]), "ametid",
             "Ava ametirühmade võrdlus", leg_el + e(INIMESED["ISCO6_9"][2].capitalize()) + "."),
    ]
    if stud_oppes is not None:
        s_el, s_fi = R.inimene(OPPES, "STUD", ELK), R.inimene(OPPES, "STUD", FI)
        read.append(rida("Õppijad õppetöös", stud_oppes, s_el, s_fi, vordlus(s_el, s_fi), "seisund", "Ava õppijad, hõivatud ja töötud",
                         leg_el + f"Õppetöös kasutamine on eraldi küsimus; üldse kasutas tehisaru {p0(stud)}% õppijatest."))
    if tootu is not None:
        t_el, t_fi = R.inimene(KASUTAS, "UNE", ELK), R.inimene(KASUTAS, "UNE", FI)
        read.append(rida("Töötud, mis tahes eesmärgil", tootu, t_el, t_fi, vordlus(t_el, t_fi), "seisund", "Ava õppijad, hõivatud ja töötud",
                         leg_el + "Kasutus mis tahes eesmärgil viimase kolme kuu jooksul. Rühm on väike, seepärast on number suurema veaga."))
    read.append(dict(kys="Ettevõtted", ank="alad", ava="Ava tegevusalade võrdlus", sona=_vaike(ev_nyyd), arv=f"{pr(ev_nyyd)}%",
                     all=f"{ya}, vähemalt 10 hõivatuga ettevõtted", pilt=osariba(ev_nyyd, 100, silt=f"{pr(ev_nyyd)}%"),
                     mrk=(f"{ya}. aasta number on uue tegevusalade liigitusega (EMTAK 2025) ja seda ei võrrelda varasemate aastatega. "
                          f"ELi võrdlus on {yb}. aasta kohta: Eesti {pr(kokku[0])}%, EL {pr(kokku[1])}%, Soome {pr(kokku[2])}%."),
                     liik="mõõdetud", allikas="Statistikaamet IT1490", kuup=kp(R.kuup["IT1490"])))
    read.append(dict(kys="Avaliku sektori uuendajad", ank="tahvel", leht="avalik-sektor.html", ava="Ava avaliku sektori leht",
                     sona=_vaike(float(gk["vaartus"])), arv=f'{gk["vaartus"]}%', all=f'keskvalitsuse uuendajatest ({gk["lugeja"]}/{gk["nimetaja"]})',
                     pilt=osariba(float(gk["vaartus"]), 100, silt=f'{gk["vaartus"]}%'),
                     mrk=e(gk["markus"]) + " Teine küsitlus ja teine kogum kui ülemistel ridadel.",
                     liik="mõõdetud", allikas="OECD, avaliku sektori innovatsiooniuuring", kuup=e(gk["koht"])))
    sec_tahvel = tt.vastustahvel(
        "tahvel", "Kui suur osa igast rühmast tehisaru kasutab?",
        "Inimeste read on samast küsitlusest ja omavahel võrreldavad. Ettevõtete ja avaliku sektori rida on eri küsitlusest: neid teiste ridadega ei võrrelda.",
        read)

    sec_amet = f"""
<section class="jaotis" id="ametid" aria-labelledby="h-ametid">
  <header>
    <h2 id="h-ametid">{tm.kys("Kes kasutab tehisaru tööl?", e(vastus_amet))}</h2>
    <p class="alam">Eestis lahutab IT-spetsialiste ning oskus- ja lihttööametites töötajaid {p0(ee_vahemik)} protsendipunkti. Eesti ja ELi keskmise vahe on igas rühmas kuni {p0(riigi_vahe)} protsendipunkti. {e(tana)}</p>
  </header>
  <figure aria-labelledby="g-ametid">
    <figcaption><span class="gt" id="g-ametid">Tehisaru tööl kasutanud inimesed ametirühma järgi, {y}, % rühmast</span>
      <span class="gs">Generatiivse tehisaru tööriistad tööülesannetes viimase kolme kuu jooksul, inimeste enda vastused. Eesti, ELi keskmine ja Soome on samast küsitlusest.</span></figcaption>
    {punktiread(tool, silt=f"Tööl kasutanud, {y}.")}
    {_allikas([("Eurostat, isoc_ai_iaiu", url_in, "uuendatud " + kuup_in)])}
    <details><summary>Näita andmetabelit ja rühmade määratlust</summary><div>{punktitabel(tool, f"Tehisaru tööl kasutanud inimesed ametirühma järgi, {y}")}
      <ul class="kmt-piir">{maaratlused(AMETID)}</ul>
      <p class="alam">Rühmad on Eurostati omad ja kattuvad osaliselt: IT-spetsialistid on ka kontori- ja teenindusametite sees ning mõlemad on kõigi hõivatute sees. Ridu ei liideta.</p></div></details>
  </figure>
</section>"""

    oppes_lause = (f" Õppijatest {p0(stud_oppes)}% kasutas seda õppetöös." if stud_oppes is not None else "")
    sec_seis = f"""
<section class="jaotis" id="seisund" aria-labelledby="h-seisund">
  <header>
    <h2 id="h-seisund">{tm.kys("Kes on tehisaru üldse kasutanud?", f"Õppijatest {p0(stud)}%, hõivatutest {p0(hoiv)}% ja töötutest {p0(tootu)}%")}</h2>
    <p class="alam">Kasutus mis tahes eesmärgil: tööl, õppimiseks või isiklikuks tarbeks.{oppes_lause}</p>
  </header>
  <figure aria-labelledby="g-seisund">
    <figcaption><span class="gt" id="g-seisund">Tehisaru kasutanud inimesed tööturu seisundi järgi, {y}, % rühmast</span>
      <span class="gs">Generatiivse tehisaru tööriistad viimase kolme kuu jooksul. Eesti, ELi keskmine ja Soome on samast küsitlusest.</span></figcaption>
    {punktiread(seis, silt=f"Kasutanud, {y}.")}
    {_allikas([("Eurostat, isoc_ai_iaiu", url_in, "uuendatud " + kuup_in)])}
    <details><summary>Näita andmetabelit ja rühmade määratlust</summary><div>{punktitabel(seis, f"Tehisaru kasutanud inimesed tööturu seisundi järgi, {y}")}
      <ul class="kmt-piir">{maaratlused(SEISUND)}</ul></div></details>
  </figure>
</section>"""

    fi_lause = (f"Soome on ees {sonaga(fi_ees, 'alaleytlev')} tegevusalal {SEESTYTLEV.get(len(fi_read), str(len(fi_read)))}, mille kohta Soome number on avaldatud."
                if fi_read else "")
    alad_koos = [("Kõik tegevusalad kokku", "", *kokku)] + alad
    sec_alad = f"""
<section class="jaotis" id="alad" aria-labelledby="h-alad">
  <header>
    <h2 id="h-alad">{tm.kys("Millistel tegevusaladel ettevõtted tehisaru kasutavad?", e(vastus_alad))}</h2>
    <p class="alam">Eesti on ELi keskmisest ees {sonaga(el_ees, 'alaleytlev')} tegevusalal {SEESTYTLEV.get(len(alad), str(len(alad)))}. {e(fi_lause)}
      {ya}. aastal kasutas Eestis tehisaru {pr(ev_nyyd)}% ettevõtetest (Statistikaamet); seda numbrit ei võrrelda {yb}. aastaga, sest tegevusalade liigitus muutus.</p>
  </header>
  <figure aria-labelledby="g-alad">
    <figcaption><span class="gt" id="g-alad">Tehisaru kasutavad ettevõtted tegevusala järgi, {yb}, % vähemalt 10 hõivatuga ettevõtetest</span>
      <span class="gs">Vähemalt ühe tehisarutehnoloogia kasutus. Eesti, ELi keskmine ja Soome on samast küsitlusest; Soome märk puudub, kui numbrit ei ole avaldatud.</span></figcaption>
    {punktiread(alad_koos, silt=f"Ettevõtted tegevusala järgi, {yb}.")}
    {_allikas([("Eurostat, isoc_eb_ain2", EUROSTAT.format("isoc_eb_ain2"), "uuendatud " + kp(R.kuup["isoc_eb_ain2"]))])}
    <details><summary>Näita andmetabelit</summary><div>{punktitabel(alad_koos, f"Tehisaru kasutavad ettevõtted tegevusala järgi, {yb}", "Tegevusala")}</div></details>
  </figure>
  <p class="ps">Mis aastaga muutus, milleks tehisaru kasutatakse ja mis takistab: {link(vaated, "ettevotted", "ettevõtete leht", "muutus")}.</p>
</section>"""

    piirangud = [
        "Kui sageli ja kui hästi tehisaru kasutatakse. Küsitlus loeb kasutajaks igaühe, kes kasutas generatiivse tehisaru tööriista viimase kolme kuu jooksul vähemalt korra.",
        "Miks rühmad erinevad. Rühmad erinevad töö sisu, vanuse ja hariduse poolest; küsitlus ei mõõda põhjust.",
        "Kas kasutamine teeb tööd paremaks. Seda näitavad katsed ja uuringud, mitte kasutuse osakaal.",
        "Täpset ametit. Ametirühmad on laiad: kontori- ja teenindusametite sees on nii juhid ja spetsialistid kui ka müüjad.",
        "Väikeste rühmade täpset taset. Õppijate, töötute ja IT-spetsialistide numbrid on suurema valimiveaga; Eurostat märgib ebakindla numbri eraldi märkega ja nendel numbritel seda märget ei ole.",
        f"Alla 10 hõivatuga ettevõtteid. Ettevõtete küsitlus neid ei hõlma. Finants- ja kindlustustegevus ei ole Eurostati võrdluses.",
    ]
    sec_piir = f"""
<section class="jaotis" id="ei-naita" aria-labelledby="h-ei-naita">
  <header><h2 id="h-ei-naita">Mida need numbrid ei näita</h2></header>
  <ul class="kmt-piir">{"".join(f"<li><b>{e(t.split('. ')[0])}.</b> {e(t.split('. ', 1)[1])}</li>" for t in piirangud)}</ul>
</section>"""

    t_allikad = tm.allikate_plokk([
        ("Inimesed rühmade kaupa, Eurostat isoc_ai_iaiu", url_in, R.kuup["isoc_ai_iaiu"], f"{y}, 16–74-aastased; Eesti, EL ja Soome"),
        ("Ettevõtted tegevusala järgi, Eurostat isoc_eb_ain2", EUROSTAT.format("isoc_eb_ain2"), R.kuup["isoc_eb_ain2"], f"{yb}, vähemalt 10 hõivatuga ettevõtted"),
        ("Eesti ettevõtted, Statistikaamet IT1490", SA.format("IT1490"), R.kuup["IT1490"], f"{ya}, EMTAK 2025; varasemate aastatega ei võrrelda"),
    ])
    lead = ("Leht näitab inimesi ameti ja tööturu seisundi järgi ning ettevõtteid tegevusala järgi. "
            "Eesti kõrval on iga kord sama aasta ELi keskmine ja Soome.")
    return jaga(A, vaade, lead, [], [
        ("tahvel", [("tahvel", "Ülevaade")], sec_tahvel),
        ("ametid", [("ametid", "Ametid")], sec_amet),
        ("seisund", [("seisund", "Õppijad ja töötud")], sec_seis),
        ("alad", [("alad", "Ettevõtted")], sec_alad),
        ("ei-naita", [("ei-naita", "Mida ei näita")], sec_piir),
        ("allikad", [("t-allikad", "Allikad")], t_allikad),
    ])


# ---------------------------------------------------------------- ettevõtete lehe rühmaplokid

def ettevotete_plokid(A):
    """Kolm küsimust ettevõtete kohta: mis aastaga muutus, milleks kasutatakse, mis takistab.
    Tagastab [(võti, [(ankur, nimi)], html)] lehe „Ettevõtted“ jaoks. Tühja plokki ei tehta."""
    R = Ryhmad(A)
    t, y1 = "IT149", R.aasta["IT149"]
    y0 = y1 - 1
    url149, url1490 = SA.format("IT149"), SA.format("IT1490")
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
    # ---- 2026. aasta tase uue liigituse järgi (eraldi joonis, kasvu ei arvutata)
    uus = sorted(((EMTAK2025[g], "", R.v("IT1490", "E_AI_TANY", "tegevusala", g)) for g in EMTAK2025 if g != "TOTAL"), key=lambda r: -(r[2] or 0))
    uus = [r for r in uus if r[2] is not None]
    uus_kokku = R.vaja("IT1490", "E_AI_TANY", "tegevusala", "TOTAL")
    uus_koos = sorted(uus + [("Kõik tegevusalad kokku", "", uus_kokku)], key=lambda r: -r[2])
    sec_muutus = f"""
<section class="jaotis" id="muutus" aria-labelledby="h-muutus">
  <header>
    <h2 id="h-muutus">{tm.kys("Mis aastaga muutus?", e(vastus))}</h2>
    <p class="alam">Kõigi tegevusalade peale kokku kasvas kasutus {pr(k0)}%-lt {pr(k1)}%-le ({y0} → {y1}). Kasvuks on loetud muutus üle {PIIR_MUUTUS} protsendipunkti, sest tabelis ei ole veapiire.
      {ya}. aasta numbrid on eraldi joonisel: tegevusalade liigitus muutus ja neid ei võrrelda {y1}. aastaga.</p>
  </header>
  <div class="kaks vordne">
    <figure aria-labelledby="g-muutus">
      <figcaption><span class="gt" id="g-muutus">Tehisaru kasutavad ettevõtted tegevusala järgi, {y0} → {y1}, %</span>
        <span class="gs">Vähemalt 10 hõivatuga ettevõtted; tühi ring on {y0}, täidetud {y1}. Sama tabel ja sama liigitus (EMTAK 2008).</span></figcaption>
      {hantliread([("Kõik tegevusalad kokku", "", k0, k1)] + alad, lopp, 10 if lopp <= 60 else 20, fookus=suurim[0], ref="Kõik tegevusalad kokku")}
      <p class="peidus">{e("; ".join(f"{n}: {pr(v0)}% → {pr(v1)}%" for n, _, v0, v1 in alad))}.</p>
      {_allikas([("Statistikaamet, IT149", url149, "avaldatud " + kuup149)])}
      <details><summary>Näita andmetabelit: kõik tegevusalad ja ettevõtte suurus</summary><div>{tbl_alad}{tbl_suur}
        <p class="alam">Väikeste tegevusalade numbrid kõiguvad aastast aastasse rohkem (näiteks põllumajandus, kunst ja vaba aeg); neid joonisel ei ole. {ya}. aasta veerg on uue liigitusega ja muutust selle suhtes ei arvutata.</p></div></details>
    </figure>
    <figure aria-labelledby="g-uus">
      <figcaption><span class="gt" id="g-uus">{ya}. aasta tase uue liigituse järgi, %</span>
        <span class="gs">Tegevusalad on uue liigituse (EMTAK 2025) järgi: näiteks „Info ja side“ on jagatud kaheks. Varasemate aastatega ei võrrelda.</span></figcaption>
      {laiad_ribad(uus_koos, 100, 20, ref="Kõik tegevusalad kokku")}
      <p class="peidus">{e("; ".join(f"{n}: {pr(v)}%" for n, _, v in uus_koos))}.</p>
      {_allikas([("Statistikaamet, IT1490", url1490, "avaldatud " + kp(R.kuup["IT1490"]))])}
    </figure>
  </div>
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
</section>"""
        plokid.append(("milleks", [("milleks", "Milleks?")], sec_milleks))
    return plokid
