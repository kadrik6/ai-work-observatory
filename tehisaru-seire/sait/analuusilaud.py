"""Analüüsilaud (Kadri 2.12.2026): kogu saidi numbrid ühes tihedas vaates, kolm valikut.

- Eesti: Eesti enda numbrid (kuulutused, oskused, kes kasutab, tööturg, hanked, sündmused).
- Maailm: maailma arendajate tööriistad ja mudelite võimekus.
- Võrdlus: Eesti ja ELi sama mõõdiku numbrid kõrvuti (Kadri 2.12.2026 09:46: „valida nii eesti kui ka maailma vaadet ja ka
  neid võrrelda“). Kõrvuti on ainult sama küsimustiku ja sama aasta numbrid (Eurostat); Eesti kuulutusi ja maailma
  arendajate küsitlusi ei võrrelda, sest need mõõdavad eri asja.

Avalehel on ainult pealkiri, „Täna“ ja neli küsimust; varasemad avalehe plokid (kuulutused, tööriistad, mudelid, kes
kasutab, mis viimati juhtus) on siin. Iga number on lehel üks kord. Ilma skriptita on kõik kolm vaadet üksteise all."""
import datetime
import re

import andmekiht as andmed
from abi import a, link
from andmekiht import AndmeViga
from komponendid import e, kp, lihtribad, pr, tabel

EL = "EU27_2020"
ALAD = (("eesti", "Eesti"), ("maailm", "Maailm"), ("vordlus", "Võrdlus"))


def _kuu(kuu):
    from lehed_ulevaade import kuu_seesytlev
    return kuu_seesytlev(kuu)


KUU_NIMED = ("jaanuar", "veebruar", "märts", "aprill", "mai", "juuni", "juuli", "august", "september", "oktoober", "november", "detsember")


def _kuu_nimi(kuu):
    """„2026-09“ või „2026M09“ → „september 2026“."""
    m = re.match(r"(\d{4})\D*(\d{1,2})", kuu)
    if not m:
        raise AndmeViga(f"Tundmatu kuu: {kuu}")
    return f"{KUU_NIMED[int(m.group(2)) - 1]} {m.group(1)}"


def paneel(pid, laius, pealkiri, allikas_lyhike, sisu, vastus="", allikas=""):
    """Üks paneel ruudustikus. laius = 12 veeru ruudustikus (4, 5, 6, 7, 8, 12)."""
    vas = f'<p class="vas">{vastus}</p>' if vastus else ""
    al = f'<p class="allikas">{allikas}</p>' if allikas else ""
    return (f'<section class="lp s{laius}" id="{pid}" aria-labelledby="h-{pid}"><h3 id="h-{pid}">{pealkiri}'
            f'{f" <small>{allikas_lyhike}</small>" if allikas_lyhike else ""}</h3>{vas}{sisu}{al}</section>')


def kpi(read):
    """read: [(silt, number, võrdlus, allikas, fookus)]. Esimene fookusega number on fookusvärvis (üks fookus vaate kohta)."""
    out = []
    for s, n, v, al, fk in read:
        out.append(f'<div{" class=fk" if fk else ""}><p class="s">{s}</p><p class="n">{n}</p><p class="v">{v}</p><p class="a">{al}</p></div>')
    return f'<div class="lkpi">{"".join(out)}</div>'


def _paneeliks(html, pid, laius):
    """Teise lehe plokk paneeliks: välimine <section> saab paneeli klassi, h2 → h3, id-d jäävad. Pealkirja detail („ ¦ “
    järel) läheb pealkirja alla eraldi reale nagu teistel lehtedel (kest.lyhenda_pealkirjad)."""
    import kest
    html = re.sub(r'^\s*<section class="[^"]*"', f'<section class="lp s{laius} lp-plokk"', html, count=1)
    return kest.lyhenda_pealkirjad(html).replace("<h2", "<h3").replace("</h2>", "</h3>")


# ---------------------------------------------------------------- joonis: aegrida päevade kaupa

def joon(punktid, w=640, h=170, silt=""):
    """punktid: [(iso, arv)]. Puuduvad päevad (vahe üle 3 päeva) on kriipsjoon. Telg algab nullist."""
    if len(punktid) < 2:
        return ""
    d0 = datetime.date.fromisoformat(punktid[0][0])
    d1 = datetime.date.fromisoformat(punktid[-1][0])
    paevi = max((d1 - d0).days, 1)
    ymax = max(v for _, v in punktid)
    samm = 20 if ymax > 60 else 10
    ylae = (int(ymax / samm) + 1) * samm
    L, R, T, B = 34, 54, 10, 22
    X = lambda iso: L + (datetime.date.fromisoformat(iso) - d0).days / paevi * (w - L - R)  # noqa: E731
    Y = lambda v: T + (1 - v / ylae) * (h - T - B)  # noqa: E731
    out = [f'<svg class="ljoon" viewBox="0 0 {w} {h}" role="img" aria-label="{e(silt)}">']
    for y in range(0, ylae + 1, samm):
        out.append(f'<line class="grid-l" x1="{L}" x2="{w - R}" y1="{Y(y):.1f}" y2="{Y(y):.1f}"/>'
                   f'<text x="{L - 6}" y="{Y(y) + 4:.1f}" text-anchor="end">{y}</text>')
    tukid, praegu = [], [punktid[0]]
    for p, q in zip(punktid, punktid[1:]):
        if (datetime.date.fromisoformat(q[0]) - datetime.date.fromisoformat(p[0])).days > 3:
            tukid.append(praegu)
            out.append(f'<line class="l-gap" x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}"/>')
            praegu = []
        praegu.append(q)
    tukid.append(praegu)
    for t in tukid:
        if len(t) > 1:
            out.append('<polyline class="l-sig" points="' + " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in t) + '"/>')
    for i, v in punktid:
        out.append(f'<circle class="d-sig" cx="{X(i):.1f}" cy="{Y(v):.1f}" r="2.5"/>')
    i, v = punktid[-1]
    out.append(f'<text class="t-sig" x="{X(i) + 6:.1f}" y="{Y(v) + 4:.1f}">{v}</text>')
    for i, _ in (punktid[0], punktid[-1]):
        out.append(f'<text x="{X(i):.1f}" y="{h - 4}" text-anchor="middle">{kp(i)}</text>')
    out.append("</svg>")
    return "".join(out)


def _kaks_joont(punktid, silt):
    """Lai joonis arvutis, kitsas telefonis (sama andmestik), et sildid jääksid loetavaks."""
    import mudelid as md
    return md._kaks(joon(punktid, silt=silt), joon(punktid, w=340, h=170, silt=silt))


# ---------------------------------------------------------------- Eesti

def eesti(A, vaated):
    import avaleht_tehniline as atn
    import too_tahvel
    from kes_mida_teeb import EUROSTAT, KASUTAS, SA_INIM, TOOL, VANUSED, Ryhmad
    T = atn.kuulutused(A)
    if T is None:
        raise AndmeViga("Analüüsilaud vajab IT-kuulutuste loendit (ai-tookuulutused.json)")
    R = Ryhmad(A)
    v0, v1 = R.eesti_vaja(KASUTAS, "IND_TOTAL")
    ict, muud = R.inimene(TOOL, "ISCO_ICT"), R.inimene(TOOL, "ISCO_ICTX")
    yn, ya = R.aasta["IT71"], R.aasta["isoc_ai_iaiu"]
    D = too_tahvel.Andmed(A)
    n, N, _ = T["osa"]
    sa = SA_INIM.format("IT71")
    k = kpi([
        ("Kasutas tehisaru, 16–74-aastased", f"{pr(v1)}%", f"{yn}; aasta varem {pr(v0)}%", a(sa, "Statistikaamet IT71"), True),
        ("Tööl kasutab, IT-spetsialistid", f"{pr(ict, 0)}%", f"teised töötajad {pr(muud, 0)}%, {ya}", a(EUROSTAT.format("isoc_ai_iaiu"), "Eurostat isoc_ai_iaiu"), False),
        ("IT-tööandjad, kes nimetavad tehisaru vahendeid", f"{n} <small>/ {N}</small>", f"loetava tekstiga kuulutused, {kp(T['kuupaev'])}",
         '<a href="https://www.cv.ee/et/search?categories%5B0%5D=INFORMATION_TECHNOLOGY">CV.ee</a>', False),
        ("Vabad ametikohad", f"{D.v_n:,.0f}".replace(",", " "), f"{D.v_kv}; {abs(D.v_muut):.0f}% {'vähem' if D.v_muut < 0 else 'rohkem'} kui aasta varem",
         "Statistikaamet", False),
    ])
    # Tehisaru mainivad kuulutused päevade kaupa (kõik valdkonnad)
    AJ = (A.get("ai_kuulutused") or {}).get("ajalugu") or []
    punktid = [(r["kuupaev"], r["ai_oskus"]) for r in AJ if r.get("ai_oskus") is not None]
    p_ajalugu = paneel(
        "l-mainib", 7, "Tehisaru mainivad kuulutused", "CV.ee, Eesti",
        _kaks_joont(punktid, "Tehisaru mainivate kuulutuste arv päevade kaupa"),
        vastus=f"Arv päevade kaupa, {kp(punktid[0][0])}–{kp(punktid[-1][0])}. Viimati <b>{punktid[-1][1]} kuulutust</b>.",
        allikas="Arv, mitte osakaal: kuulutuste koguarv muutub iga päev. Kas eri päevadel loendati samu kuulutusi, pole kontrollitud, "
                "seega muutust ei tõlgendata. Kriipsjoon: nende päevade andmeid ei ole.") if len(punktid) >= 2 else ""
    # Oskused kuulutustes
    O = (A.get("ai_kuulutused") or {}).get("oskused") or {}
    oskused = ""
    if O.get("oskused") and O.get("loetavaid"):
        top = sorted(O["oskused"], key=lambda r: (-r["kuulutusi"], r["nimi"]))[:10]
        lopp = max(10, ((max(r["kuulutusi"] for r in top) / O["loetavaid"] * 100) // 2 + 1) * 2)
        read = [(r["nimi"], r["kuulutusi"] / O["loetavaid"] * 100, f'{pr(r["kuulutusi"] / O["loetavaid"] * 100)}%') for r in top]
        fk = next((i for i, r in enumerate(top) if r["nimi"] == "Tehisaru"), None)
        oskused = paneel(
            "l-oskused", 5, "Mida kuulutused nimetavad", f"% loetavatest, {O['loetavaid']}",
            lihtribad(read, lopp, samm=2 if lopp <= 10 else 4, fookus=fk),
            vastus=f"Seire nimestiku oskused, kümme sagedamat, {kp(O['kuupaev'])}.",
            allikas="CV.ee kõik valdkonnad, kuulutused, mille teksti saab lugeda; märksõnad, käsitsi kontrollimata.")
    # IT-kuulutuste märgid ja uusimad kuulutused
    M = T["margid_tooandjaid"]
    jarj = sorted(M, key=lambda m: (-M[m], m))[:10]
    mm = max(M.values())
    margid = paneel("l-margid", 5, "IT-kuulutuste märgid", "tööandjaid",
                    lihtribad([(atn.margi_nimi(m), M[m], str(M[m])) for m in jarj], max(mm, 5), samm=1 if mm <= 6 else 2, uhik=""),
                    vastus="Mitu tööandjat nimetab tööriista, agente või LLM-süsteemi. Tööandjat loetakse üks kord.")
    kk = sorted(T["kuulutused"], key=lambda k: k["avaldatud"], reverse=True)[:8]
    read = [[kp(k["avaldatud"]), e(k["tooandja"]), f'<a href="{e(k["url"])}">{e(k["pealkiri"])}</a>',
             "".join(f'<span class="chip{" t" if m in atn.TOORIISTAD else ""}">{e(atn.margi_nimi(m))}</span>' for m in k["margid"])]
            for k in kk]
    uusimad = paneel("l-kuulutused", 7, "Uusimad IT-kuulutused tehisaru märkidega", "CV.ee",
                     tabel(["Kuup.", "Tööandja", "Ametikoht", "Märgid"], read, numbrid=set(), pealdis="Uusimad IT-kuulutused", tel="2:40%"),
                     allikas='Allikas: <a href="https://www.cv.ee/et/search?categories%5B0%5D=INFORMATION_TECHNOLOGY">CV.ee</a> Infotehnoloogia, '
                             f'{kp(T["kuupaev"])}; teised portaalid ja LinkedIn pole sees. Kõik: <a href="too-toovahendid.html#kuulutused">Arendajad ja IT →</a>')
    # Kes kasutab: vanuserühmad
    vr = []
    for g, nimi in VANUSED.items():
        p = R.eesti_paar(KASUTAS, g)
        if p and None not in p:
            vr.append([e(nimi), pr(p[0]), f"<b>{pr(p[1])}</b>", f"+{pr(p[1] - p[0])}" if p[1] >= p[0] else f"−{pr(p[0] - p[1])}"])
    vanused = paneel("l-vanused", 6, "Kes kasutab: vanuserühmad", "Eesti",
                     tabel(["Vanus", str(yn - 1), str(yn), "Muutus, pp"], vr, pealdis="Tehisaru kasutus vanuserühmade kaupa", tel="1:30%"),
                     vastus="Generatiivse tehisaru kasutajad viimase kolme kuu jooksul, % vanuserühmast.",
                     allikas=f'Allikas: {a(sa, "Statistikaamet IT71")}, {yn}. ' + link(vaated, "kes", "Kes mida teeb? →"))
    # Tööturg
    tr = [["Töötus", f"<b>{pr(D.t_ee)}%</b>", f"{_kuu_nimi(D.kuu)}; aasta varem {pr(D.t_ee0)}%" if D.t_ee0 is not None else _kuu_nimi(D.kuu)]]
    tooturg = paneel("l-tooturg", 6, "Tööturg", "Eesti",
                     tabel(["Näitaja", "Nüüd", "Võrdlus"], tr, numbrid={1}, pealdis="Tööturg"),
                     vastus="Töötus kuu kaupa, hooajaliselt korrigeeritud. Number ei näita, kas muutuse põhjus on tehisaru.",
                     allikas=f'Allikas: {a("https://ec.europa.eu/eurostat/databrowser/view/une_rt_m/default/table", "Eurostat une_rt_m")}. '
                             + link(vaated, "too", "Tööturg →"))
    # Riigihanked
    HL = A.get("hanked_leht") or {}
    hanked = ""
    if HL.get("aastad"):
        hr = [[str(r["aasta"]), f'{r["hankeid"]:,}'.replace(",", " "), str(r["ai_andmed"]), f'{pr(r["ai_andmed_osakaal"])}%']
              for r in HL["aastad"][-4:]]
        seis = HL.get("seis", {}).get("kuupaev", "")
        hanked = paneel("l-hanked", 12, "Tehisaru ja andmete riigihanked", "Eesti",
                        tabel(["Aasta", "Hankeid", "Tehisaru ja andmed", "Osakaal"], hr, pealdis="Riigihanked aastate kaupa", tel="1:20%"),
                        vastus=f"Märksõnadega leitud hanked kõigist riigihangetest{f', seis {kp(seis)}' if seis else ''}. Viimane aasta võib olla poolik.",
                        allikas="Allikas: riigihangete register (eForms). " + link(vaated, "hanked", "Riigihanked →"))
    # Koondajad ja sündmused: samad plokid mis teemalehtedel, siin paneelina
    koond = atn.sec_koondamised(A, vaated)
    koond = _paneeliks(koond, "koondajad", 12) if koond else ""
    from lehed_ulevaade import ulevaate_plokid
    P = ulevaate_plokid(A, vaated)  # endise avalehe plokid: sündmused, teemade tahvel, ajalugu, ameti otsing, lugemisjuhis
    sundmused = _paneeliks(P["aeg"], "muutus", 12)
    lisa = (f'<div class="lp s12 lp-lisa" id="l-lisa">{P["ameti"]}{P["lisa"]}{P["allikad"]}</div>')
    sisu = (k + '<div class="lgrid">' + p_ajalugu + oskused + margid + uusimad + vanused + tooturg + koond + hanked + sundmused
            + lisa + "</div>")
    nav = [("l-mainib", "Kuulutused"), ("l-oskused", "Oskused"), ("l-vanused", "Kasutajad"), ("l-tooturg", "Tööturg"),
           ("koondajad", "Koondajad"), ("l-hanked", "Riigihanked"), ("muutus", "Sündmused"), ("l-lisa", "Minu amet ja teemad")]
    return sisu, [(i, t) for i, t in nav if f'id="{i}"' in sisu]


# ---------------------------------------------------------------- Maailm

def maailm(A, vaated):
    import mudelid as md
    import toovahendid as tv
    U = tv.uuring()
    read = [r for r in tv.tahvli_read(U)]
    read.append(tv.kogemuse_rida(tv.kogemus(), U))
    tr = [[e(r["kys"]), f'<b>{e(r["sona"])}</b>', f'{e(r["arv"])} <small>{r["all"]}</small>', r.get("pilt", "")] for r in read]
    tooriistad = paneel("l-tooriistad", 12, "Arendajate tööriistad tööl", "maailm",
                        tabel(["Küsimus", "Vastus", "Number", ""], tr, numbrid=set(), pealdis="Arendajate tööriistad", tel="1:30%"),
                        vastus="Iga rida on ühest uuringust ja oma skaalal; ridu omavahel ei liideta.",
                        allikas=f'Allikad: {tv.JB}, {tv.SO}, {tv.GH}. Kõik andmed: <a href="too-toovahendid.html#maailm-tooriistad">Arendajad ja IT →</a>')
    D = A.get("mudelite_voimekus")
    if not D:
        raise AndmeViga("Analüüsilaud vajab faili sisu/mudelite-voimekus.json")
    K = md.kokkuvote(D)
    (lai, _), (kits, _) = md.horisont_svg(K, 660, False), md.horisont_svg(K, 330, True)
    metr = paneel("l-metr", 8, "Mudeli ülesande pikkus", "METR, maailm", md._kaks(lai, kits),
                  vastus=f"Ülesande pikkus, mille mudel lahendab pooltel kordadel, <b>kahekordistub umbes iga {pr(K['kuid'], 0)} kuu järel</b>. Logaritmiline telg.",
                  allikas=md._viide(D["metr"], f'loetud {kp(D["metr"]["loetud"])}').removeprefix('<p class="allikas">').removesuffix("</p>")
                  + ' Test ei ütle, et mudel teeb ära tööpäeva jagu tööd.')
    top = K["top"][:8]
    tt = [[str(i + 1), e(r.get("mudel") or r.get("nimi", "")), pr(r["eci"], 0)] for i, r in enumerate(top)]
    epoch = paneel("l-epoch", 4, "Kõrgeimad mudelid", "Epoch AI, maailm",
                   tabel(["#", "Mudel", "ECI"], tt, numbrid={0, 2}, pealdis="Kõrgeimad mudelid Epoch AI indeksis"),
                   vastus="Epoch AI võimekuse indeks (ECI) koondab mitu testi üheks skaalaks." if K["top_koik"]
                   else "Epoch AI võimekuse indeksi (ECI) kõrgeimad rekordid; kõigi mudelite loend tuleb järgmise laadimisega.",
                   allikas='<a href="mudelid.html">Mudelid →</a>')
    sisu = '<div class="lgrid">' + tooriistad + metr + epoch + "</div>"
    return sisu, [("l-tooriistad", "Tööriistad"), ("l-metr", "Mudelid")]


# ---------------------------------------------------------------- Võrdlus

def vordlus(A, vaated):
    from komponendid import kohariba
    from lehed_ulevaade import tootus
    from lehed_usaldus import KOHA_NAITAJAD
    from kes_mida_teeb import EUROSTAT, TOOL, Ryhmad
    k_read = []
    for nid, nimi, vaiksem in KOHA_NAITAJAD:
        y = andmed.leia(A, nid, "EE", "uusim:alus")["aasta"]
        k = andmed.koht(A, nid, "EE", y)
        if vaiksem:
            k = len(A["el_riigid"]) + 1 - k
        ee, eu = andmed.leia(A, nid, "EE", y), andmed.leia(A, nid, EL, y)
        k_read.append((nimi, k, f'{y}: Eesti {pr(ee["vaartus"])}%, EL {pr(eu["vaartus"])}%', ""))
    kohad = paneel("l-kohad", 7, "Eesti koht ELi 27 riigi seas", "Eurostat",
                   kohariba(k_read),
                   vastus="1 on suurim osakaal; „ei oska“ puhul väikseim. Koht ei näita vahe suurust.",
                   allikas='Allikas: <a href="https://ec.europa.eu/eurostat/databrowser/">Eurostat</a>, iga näitaja uusim võrreldav aasta. '
                           "Kõik riigid vastavad samale küsimustikule, seepärast on kohad võrreldavad.")
    R = Ryhmad(A)
    ya = R.aasta["isoc_ai_iaiu"]
    rr = []
    for g, nimi in (("ISCO_ICT", "IT-spetsialistid"), ("ISCO_ICTX", "Teised töötajad")):
        ee, el = R.inimene(TOOL, g), R.inimene(TOOL, g, geo=EL)
        if ee is not None and el is not None:
            rr.append((nimi, ee, el))
    tool = ""
    if rr:
        lopp = 100
        rid = "".join(f'<div class="lv"><p class="lv-n">{e(n)}</p>'
                      f'<div class="lv-r"><span>Eesti</span><span class="rada"><span class="tulp fk" style="width:{ee / lopp * 100:.1f}%"></span></span><b>{pr(ee, 0)}%</b></div>'
                      f'<div class="lv-r"><span>EL</span><span class="rada"><span class="tulp" style="width:{el / lopp * 100:.1f}%"></span></span><span>{pr(el, 0)}%</span></div></div>'
                      for n, ee, el in rr)
        tool = paneel("l-tool", 12, "Tööl kasutab tehisaru", f"Eesti ja EL, {ya}", f'<div class="lvrd">{rid}</div>',
                      vastus="Sama Eurostati küsimus, % ametirühma töötajatest.",
                      allikas=f'Allikas: {a(EUROSTAT.format("isoc_ai_iaiu"), "Eurostat isoc_ai_iaiu")}, {ya}; uuemat ametirühmade numbrit pole.')
    TM = tootus()
    ee = TM["EE"][-12:]
    el = dict(TM[EL])
    tr = [[_kuu_nimi(kuu), f"<b>{pr(v)}</b>", pr(el[kuu]) if kuu in el else "–"] for kuu, v in reversed(ee[-6:])]
    tootus_p = paneel("l-tootus", 5, "Töötus: Eesti ja EL", "Eurostat, %",
                      tabel(["Kuu", "Eesti", "EL"], tr, pealdis="Töötus kuu kaupa, Eesti ja EL"),
                      vastus="Kuu töötuse määr, hooajaliselt korrigeeritud; sama allikas ja määratlus mõlemal.",
                      allikas=f'Allikas: {a("https://ec.europa.eu/eurostat/databrowser/view/une_rt_m/default/table", "Eurostat une_rt_m")}.')
    sisu = ('<p class="ala-mrk">Kõrvuti on ainult sama küsimuse ja sama aasta numbrid. Eesti kuulutusi ja maailma arendajate '
            'küsitlusi ei võrrelda, sest need mõõdavad eri asja.</p>'
            '<div class="lgrid">' + kohad + tootus_p + tool + "</div>")
    return sisu, [("l-kohad", "Eesti ELis"), ("l-tootus", "Töötus"), ("l-tool", "Tööl")]


# ---------------------------------------------------------------- leht

def laud(A, vaade, vaated):
    from abi import taida
    osad = {"eesti": eesti(A, vaated), "maailm": maailm(A, vaated), "vordlus": vordlus(A, vaated)}
    kyl = []
    for aid, nimi in ALAD:
        _, nav = osad[aid]
        kyl.append(f'<p class="kylg-ala" data-ala="{aid}"><a href="#{aid}">{nimi}</a></p>'
                   + "".join(f'<a href="#{i}" data-ala="{aid}">{e(t)}</a>' for i, t in nav))
    nupud = "".join(f'<button type="button" data-ala="{aid}" aria-pressed="{"true" if aid == "eesti" else "false"}">{nimi}</button>'
                    for aid, nimi in ALAD)
    alad = "".join(f'<section class="ala" id="{aid}" data-ala="{aid}" aria-labelledby="h-{aid}"><h2 id="h-{aid}" class="ala-h">{nimi}</h2>{osad[aid][0]}</section>'
                   for aid, nimi in ALAD)
    seis = datetime.date.today().isoformat()
    return f"""
<div class="laud">
  <nav class="kylg" aria-label="Analüüsilaua osad">{"".join(kyl)}
    <p class="kylg-alt">Andmed uuenevad iga päev. {link(vaated, "kuidas", "Kuidas lugeda")}</p></nav>
  <div class="laud-p">
    <h1>{taida(vaade["h1"], A)}</h1>
    <div class="laud-top"><p class="alam">Seis {kp(seis)}. Eesti numbrid on ees, maailma andmed ja võrdlus ELiga on eraldi vaates.</p>
      <div class="lseg" role="group" aria-label="Vaade" hidden>{nupud}</div></div>
    {alad}
  </div>
</div>"""
