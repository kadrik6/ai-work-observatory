"""Analüüsilaud (Kadri 2.12.2026): infotehnoloogia valdkonna numbrid ühes tihedas vaates, kolm valikut.

Ring 13 (Kadri 2.12.2026 10:44 „analüüsilaual näita statistikat ainult infotehnoloogia valdkonna kohta“): laual on ainult IT
valdkonna numbrid. Üldised plokid (mis viimati juhtus, teemade tabel, ajalugu, lugemisjuhis) on lehel „Uudised“; vanuserühmad
on lehel „Kes mida teeb?“, töötus ja koondajad lehel „Tööturg“, hanked lehel „Riigihanked“. 10:47 „võta see osa maha: Mis sind
puudutab? Vaata oma ametit“: ameti otsing on ainult lehel „Minu amet“.

- Eesti: IT-kuulutused (CV.ee), oskused, tehisarutöö liigid, IKT-spetsialistid hõivatutest, info- ja sideettevõtete koondamised.
- Maailm: arendajate tööriistad, tehnoloogiafirmade värbamine (Hacker News) ja mudelite võimekus tarkvaraülesannetes (METR).
- Võrdlus: Eesti ja ELi sama mõõdiku numbrid kõrvuti (Kadri 2.12.2026 09:46: „valida nii eesti kui ka maailma vaadet ja ka
  neid võrrelda“). Kõrvuti on ainult sama küsimustiku ja sama aasta numbrid (Eurostat): IT-spetsialistide tööalane
  kasutus ja IKT-spetsialistide osakaal. Eesti kuulutusi ja maailma arendajate küsitlusi ei võrrelda.

Iga number on lehel üks kord. Ilma skriptita on kõik kolm vaadet üksteise all."""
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


# ---------------------------------------------------------------- IT-andmed

IKT = "eurostat-isoc-sks-itspt"
IKT_URL = "https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table"
CV_IT = "https://www.cv.ee/et/search?categories%5B0%5D=INFORMATION_TECHNOLOGY"
IT_VALDKOND = "Infotehnoloogia"  # CV.ee valdkond
IT_TEGEVUSALA = "j"  # EMTAK J: info ja side (lehed_ulevaade.tegevusala)
MARGE = {"e": "hinnang", "b": "aegrea katkestus", "be": "aegrea katkestus, hinnang"}


def ikt_rida(A, geo):
    """Eurostat isoc_sks_itspt: IKT-spetsialistid, % hõivatutest, {aasta: (väärtus, märge)}."""
    s = {int(r["aasta"]): (float(r["vaartus"]), r.get("margend", "")) for r in A["valis_vaatlused"]
         if r["moodik"] == IKT and r["riik"] == geo and r["vaartus"]}
    if not s:
        raise AndmeViga(f"Analüüsilaud vajab mõõdikut {IKT} riigile {geo} (kataloog/vaatlused-valis.csv)")
    return s


def _marge(m):
    return f' <small title="Eurostati märge: {MARGE.get(m, m)}">{m}</small>' if m else ""


def it_valdkond(A, voti):
    """CV.ee valdkonna „Infotehnoloogia“ rida failist ai-tookuulutused.json (voti: valdkonniti või oskused)."""
    K = A.get("ai_kuulutused") or {}
    rr = (K.get("oskused") or {}).get("valdkonniti") if voti == "oskused" else K.get("valdkonniti")
    r = next((x for x in rr or [] if x["nimi"] == IT_VALDKOND), None)
    if r is None:
        raise AndmeViga(f"ai-tookuulutused.json: valdkond {IT_VALDKOND} puudub ({voti})")
    return r


def it_koondamised(A):
    """Info- ja sideettevõtete (EMTAK J) koondamisteated uudistest, uuem üleval."""
    from lehed_ulevaade import tegevusala
    jj = (A.get("koondamised") or {}).get("juhtumid", [])
    return sorted((j for j in jj if tegevusala(j.get("sektor", "")) == IT_TEGEVUSALA), key=lambda j: j["kuupaev"], reverse=True)


# ---------------------------------------------------------------- Eesti

def eesti(A, vaated):
    import avaleht_tehniline as atn
    from kes_mida_teeb import EUROSTAT, TOOL, Ryhmad
    T = atn.kuulutused(A)
    if T is None:
        raise AndmeViga("Analüüsilaud vajab IT-kuulutuste loendit (ai-tookuulutused.json)")
    R = Ryhmad(A)
    ict, muud = R.inimene(TOOL, "ISCO_ICT"), R.inimene(TOOL, "ISCO_ICTX")
    ya = R.aasta["isoc_ai_iaiu"]
    n, N, _ = T["osa"]
    V = it_valdkond(A, "valdkonniti")
    vk = A["ai_kuulutused"]["valdkonniti_kuupaev"]
    S = ikt_rida(A, "EE")
    y1 = max(S)
    ikt1, m1 = S[y1]
    k = kpi([
        ("Tööl kasutab tehisaru, IT-spetsialistid", f"{pr(ict, 0)}%", f"teised töötajad {pr(muud, 0)}%, {ya}", a(EUROSTAT.format("isoc_ai_iaiu"), "Eurostat isoc_ai_iaiu"), True),
        ("IT-tööandjad, kes nimetavad tööriistu, agente või LLM-süsteeme", f"{n} <small>/ {N}</small>", f"loetava tekstiga kuulutused, {kp(T['kuupaev'])}",
         f'<a href="{CV_IT}">CV.ee</a>', False),
        ("IT-kuulutused, mille pealkirjas on tehisaru", f"{V['ai_amet']} <small>/ {V['kokku']}</small>", f"AI, ML, LLM jt, {kp(vk)}",
         f'<a href="{CV_IT}">CV.ee</a>', False),
        ("IKT-spetsialistid hõivatutest", f"{pr(ikt1)}%", f"{y1}{f'; aasta varem {pr(S[y1 - 1][0])}%' if y1 - 1 in S else ''}" + (f" ({MARGE.get(m1, m1)})" if m1 else ""),
         a(IKT_URL, "Eurostat isoc_sks_itspt"), False),
    ])
    # IT-tööandjad, kes mainivad tehisaru, päevade kaupa
    AJ = (A.get("ai_kuulutused") or {}).get("it_toovahendid", {}).get("ajalugu") or []
    punktid = [(r["kuupaev"], r["ai_mainib_tooandjaid"]) for r in AJ if r.get("ai_mainib_tooandjaid") is not None]
    viim = AJ[-1] if AJ else {}
    p_ajalugu = paneel(
        "l-mainib", 7, "IT-tööandjad, kes mainivad tehisaru", "CV.ee, Eesti",
        _kaks_joont(punktid, "Tehisaru mainivate IT-tööandjate arv päevade kaupa"),
        vastus=f"Arv päevade kaupa, {kp(punktid[0][0])}–{kp(punktid[-1][0])}. Viimati <b>{punktid[-1][1]} tööandjat</b> {viim.get('it_tooandjaid', '')}-st nimega IT-tööandjast.",
        allikas=f'Allikas: <a href="{CV_IT}">CV.ee</a> Infotehnoloogia. Kuulutuse tekst või pealkiri mainib tehisaru; märksõnad, käsitsi kontrollimata. '
                "Kriipsjoon: nende päevade andmeid ei ole.") if len(punktid) >= 2 else ""
    # Oskused IT-kuulutustes
    O = it_valdkond(A, "oskused")
    oskused = ""
    if O.get("oskused") and O.get("loetavaid"):
        top = sorted(O["oskused"], key=lambda r: (-r["kuulutusi"], r["nimi"]))[:10]
        lopp = max(10, ((max(r["kuulutusi"] for r in top) / O["loetavaid"] * 100) // 10 + 1) * 10)
        read = [(r["nimi"], r["kuulutusi"] / O["loetavaid"] * 100, f'{pr(r["kuulutusi"] / O["loetavaid"] * 100, 0)}%') for r in top]
        fk = next((i for i, r in enumerate(top) if r["nimi"] == "Tehisaru"), None)
        oskused = paneel(
            "l-oskused", 5, "Mida IT-kuulutused nimetavad", f"% loetavatest, {O['loetavaid']}",
            lihtribad(read, lopp, samm=20 if lopp > 40 else 10, fookus=fk),
            vastus=f"Seire nimestiku oskused, kümme sagedamat, {kp(A['ai_kuulutused']['oskused']['kuupaev'])}.",
            allikas=f'Allikas: <a href="{CV_IT}">CV.ee</a> Infotehnoloogia, kuulutused, mille teksti saab lugeda; märksõnad, käsitsi kontrollimata.')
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
                     allikas=f'Allikas: <a href="{CV_IT}">CV.ee</a> Infotehnoloogia, '
                             f'{kp(T["kuupaev"])}; teised portaalid ja LinkedIn pole sees. Kõik: <a href="too-toovahendid.html#kuulutused">Arendajad ja IT →</a>')
    # Tehisarutöö liigid IT-kuulutustes (rühmad ei kattu)
    RN = (("ai_amet", "Tehisaru amet"), ("andmeamet", "Andmeamet"), ("ai_oskus", "Tekst mainib"), ("ai_firma_noue", "Firma üldnõue"))
    rl = [(nimi, V[kk_] / V["kokku"] * 100, f"{V[kk_]}") for kk_, nimi in RN]
    ruhmad = paneel("l-ruhmad", 5, "Tehisaru IT-kuulutustes", f"kuulutusi, kokku {V['kokku']}",
                    lihtribad(rl, max(10, (max(v for _, v, _ in rl) // 10 + 1) * 10), samm=10, fookus=0),
                    vastus=f"Tehisaru amet: pealkirjas AI, ML või LLM. Andmeamet: pealkirjas andmed või BI. Tekst mainib: muu amet, mille "
                           f"kuulutus mainib tehisaru. Firma üldnõue: sama lõik on firma mitmes kuulutuses. Rühmad ei kattu; number on kuulutuste arv, "
                           f"tulp osakaal kõigist {V['kokku']}-st, {kp(vk)}.",
                    allikas=f'Allikas: <a href="{CV_IT}">CV.ee</a> Infotehnoloogia; mitme valdkonnaga kuulutus on iga valdkonna all. Märksõnad, käsitsi kontrollimata.')
    # IKT-spetsialistid hõivatutest, Eesti aastate kaupa
    ir = [[str(y), f"<b>{pr(v)}%</b>" if y == y1 else f"{pr(v)}%", _marge(m).strip() or "–"] for y, (v, m) in sorted(S.items(), reverse=True)]
    ikt = paneel("l-ikt", 7, "IKT-spetsialistid hõivatutest", "Eesti, %",
                 tabel(["Aasta", "Osakaal", "Märge"], ir, numbrid={1}, pealdis="IKT-spetsialistide osakaal hõivatutest aastate kaupa"),
                 vastus="IKT-spetsialistid ISCO-08 ametite järgi (arendajad, süsteemi- ja võrguspetsialistid, IKT-juhid ja -tehnikud), % kõigist hõivatutest.",
                 allikas=f'Allikas: {a(IKT_URL, "Eurostat isoc_sks_itspt")} (tööjõu-uuring). Märge e: Eurostati hinnang; b: aegrea katkestus. '
                         "Väike muutus võib jääda valimivea piiresse.")
    # Info- ja sideettevõtete koondamisteated
    KJ = it_koondamised(A)
    F = (A.get("koondajad") or {}).get("firmad") or {}
    koond = ""
    if KJ:
        def otsib(f):
            aa = [x["nimi"] for x in (F.get(f, {}).get("otsib") or {}).get("ametid", []) if x.get("liik") == "IT ja andmed"]
            return e(", ".join(aa)) if aa else "–"
        # „Otsib praegu“ on tänane tööpakkumiste leht, seega ainult firma uusima teate real
        nahtud, kr = set(), []
        for j in KJ:
            f = j["ettevote"]
            kr.append([kp(j["kuupaev"]), f'<a href="{e(j["url"])}">{e(f)}</a>', str(j["arv_eestis"]) if j.get("arv_eestis") else "teadmata",
                       "" if f in nahtud else otsib(f)])
            nahtud.add(f)
        koond = paneel("l-koond", 12, "Info- ja sideettevõtete koondamisteated", "Eesti",
                       tabel(["Kuup.", "Ettevõte", "Eestis", "Otsib praegu (IT ja andmed)"], kr, numbrid={2},
                             pealdis="Info- ja sideettevõtete koondamisteated", tel="2:30%"),
                       vastus="Tarkvara-, side- ja riigi IT-asutuste teated, uuem üleval; „Eestis“ on koondatavate arv. Teade ei ütle, kas põhjus on tehisaru.",
                       allikas="Allikas: uudised ja ettevõtete tööpakkumiste lehed; loend on uudistest kogutud ega ole täielik. "
                               + link(vaated, "too", "Kõik koondamisteated →", "koondamised"))
    sisu = k + '<div class="lgrid">' + p_ajalugu + oskused + uusimad + margid + ruhmad + ikt + koond + "</div>"
    nav = [("l-mainib", "Tööandjad"), ("l-oskused", "Oskused"), ("l-kuulutused", "Kuulutused"), ("l-ruhmad", "Tehisaru ametid"),
           ("l-ikt", "IKT-spetsialistid"), ("l-koond", "Koondamised")]
    return sisu, [(i, t) for i, t in nav if f'id="{i}"' in sisu]


# ---------------------------------------------------------------- Maailm

def maailm(A, vaated):
    import mudelid as md
    import oskused_maailm as om
    import toovahendid as tv
    U = tv.uuring()
    read = [r for r in tv.tahvli_read(U)]
    read.append(tv.kogemuse_rida(tv.kogemus(), U))
    tr = [[e(r["kys"]), f'<b>{e(r["sona"])}</b>', f'{e(r["arv"])} <small>{r["all"]}</small>', r.get("pilt", "")] for r in read]
    tooriistad = paneel("l-tooriistad", 12, "Arendajate tööriistad tööl", "maailm",
                        tabel(["Küsimus", "Vastus", "Number", ""], tr, numbrid=set(), pealdis="Arendajate tööriistad", tel="1:30%"),
                        vastus="Iga rida on ühest uuringust ja oma skaalal; ridu omavahel ei liideta.",
                        allikas=f'Allikad: {tv.JB}, {tv.SO}, {tv.GH}. Kõik andmed: <a href="too-toovahendid.html#maailm-tooriistad">Arendajad ja IT →</a>')
    H = om.hn()
    N = int(H["tooandjaid"])
    hk = {**H["oskused"], **{k_: v for k_, v in H["susteemid"].items() if k_ in ("AI-agendid", "LLM", "MCP")}}
    top = sorted(hk.items(), key=lambda x: (-x[1], x[0]))[:10]
    hl = [(nimi, v / N * 100, f"{pr(v / N * 100, 0)}%") for nimi, v in top]
    hn = paneel("l-hn", 5, "Mida tehnoloogiafirmad värbamisel nimetavad", f"% tööandjatest, {N}",
                lihtribad(hl, (lopp_hn := max(10, (max(v for _, v, _ in hl) // 10 + 1) * 10)), samm=lopp_hn // 2 if lopp_hn > 40 else 10, fookus="Tehisaru"),
                vastus=f"Hacker Newsi värbamislõim, {_kuu_nimi(H['kuu'])}: iga firma üks postitus.",
                allikas=f'Allikas: <a href="{e(H["url"])}">{e(H["allikas"])}</a>, loetud {kp(H["loetud"])}. Peamiselt USA ja Euroopa idufirmad; '
                        "sama märksõnaloend mis CV.ee kuulutustel, käsitsi kontrollimata.")
    D = A.get("mudelite_voimekus")
    if not D:
        raise AndmeViga("Analüüsilaud vajab faili sisu/mudelite-voimekus.json")
    K = md.kokkuvote(D)
    (lai, _), (kits, _) = md.horisont_svg(K, 580, False), md.horisont_svg(K, 330, True)
    metr = paneel("l-metr", 7, "Tarkvaraülesande pikkus, mida mudel lahendab", "METR, maailm", md._kaks(lai, kits),
                  vastus=f"Ülesande pikkus, mille mudel lahendab pooltel kordadel, <b>kahekordistub umbes iga {pr(K['kuid'], 0)} kuu järel</b>. "
                         "Ülesanded on tarkvaraarenduse, masinõppe ja küberturbe tööd. Logaritmiline telg.",
                  allikas=md._viide(D["metr"], f'loetud {kp(D["metr"]["loetud"])}').removeprefix('<p class="allikas">').removesuffix("</p>")
                  + ' Test ei ütle, et mudel teeb ära tööpäeva jagu tööd. <a href="mudelid.html">Mudelid →</a>')
    sisu = '<div class="lgrid">' + tooriistad + metr + hn + "</div>"
    return sisu, [("l-tooriistad", "Tööriistad"), ("l-metr", "Mudelid"), ("l-hn", "Värbamine")]


# ---------------------------------------------------------------- Võrdlus

def vordlus(A, vaated):
    """ELi riikide pingeread IT valdkonnas (Kadri 2.12.2026 10:54: „mulle meeldisid paljud euroopa riikide võrdluse visuaalid
    ranking osas … tahaks neid tagasi“). Andmed: sisu/el-jarjestus.csv (lae_el_jarjestus.py, Eurostat, kõik ELi riigid)."""
    import csv
    from lehed_ulevaade import SISU, el_jarjestus, jarjestus
    el27 = set(A["el_riigid"])
    R = [r for r in csv.DictReader((SISU / "el-jarjestus.csv").open(encoding="utf-8"))]
    # 1. IT-spetsialistid, kes kasutavad tööl tehisaru: kõik ELi riigid, uusim aasta
    T = [r for r in R if r["naitaja"] == "it-spetsialistid-tool"]
    if not T:
        raise AndmeViga("el-jarjestus.csv: it-spetsialistid-tool puudub; käivita python3 sait/lae_el_jarjestus.py")
    ya = max(int(r["aasta"]) for r in T)
    vv = [{"geo": r["geo"], "vaartus": float(r["vaartus"]), "margis": r.get("margis", "")} for r in T if int(r["aasta"]) == ya and r["geo"] in el27]
    from kes_mida_teeb import EUROSTAT, TOOL, Ryhmad
    Rg = Ryhmad(A)
    ee, el = Rg.inimene(TOOL, "ISCO_ICT"), Rg.inimene(TOOL, "ISCO_ICT", geo=EL)
    ee_j = next(v["vaartus"] for v in vv if v["geo"] == "EE")
    if el is None or round(ee_j, 1) != round(ee, 1):
        raise AndmeViga(f"IT-spetsialistide tööl kasutus: el-jarjestus.csv {ee_j}, ryhmad.csv {ee}")
    koht = sorted(vv, key=lambda v: -v["vaartus"]).index(next(v for v in vv if v["geo"] == "EE")) + 1
    tool = paneel("l-tool", 6, f"IT-spetsialistid tööl: Eesti {koht}. kohal ELis", f"{len(vv)} riiki, {ya}",
                  jarjestus(vv, 100, el, f"EL {pr(el, 0)}%"),
                  vastus=f"Tööl generatiivset tehisaru kasutanud IT-spetsialistid, % IT-spetsialistidest. Eesti <b>{pr(ee, 0)}%</b>, ELi keskmine {pr(el, 0)}%.",
                  allikas=f'Allikas: {a(EUROSTAT.format("isoc_ai_iaiu"), "Eurostat isoc_ai_iaiu")}, {ya}; sama küsimus kõigis riikides. '
                          "Märge u: väike valim, number on ebakindel. Uuemat ametirühmade numbrit pole.")
    # 2. IKT-spetsialistide osakaal hõivatutest: koha muutus aastate kaupa
    j = el_jarjestus("ikt-spetsialistid", lai=(640, 130, 140), min_aastaid=2)
    if not j:
        raise AndmeViga("el-jarjestus.csv: ikt-spetsialistid puudub; käivita python3 sait/lae_el_jarjestus.py")
    g, k, aastad, tbl, uuendatud = j
    SE, SL = ikt_rida(A, "EE"), ikt_rida(A, EL)
    y1, y0 = aastad[-1], aastad[0]
    ikt = paneel("l-ikt-el", 6, f"IKT-spetsialistid: Eesti {k[y1]}. kohal ELis", f"koht aastate kaupa, {y0}–{y1}",
                 f'<div class="el-bump yksi">{g}</div><details><summary>Näita andmetabelit</summary><div>{tbl}</div></details>',
                 vastus=f"IKT-spetsialistid, % hõivatutest; 1. koht on suurim osakaal. {y1}: Eesti <b>{pr(SE[y1][0])}%</b>, EL {pr(SL[y1][0])}%; "
                        f"{y0}. aastal oli Eesti {k[y0]}. kohal. Klõpsa real, et see esile tõsta.",
                 allikas=f'Allikas: {a(IKT_URL, "Eurostat isoc_sks_itspt")}, uuendatud {kp(uuendatud)}. Sama tööjõu-uuring ja ametite loetelu kõigis riikides; '
                         "mitu riiki on märkinud aegrea katkestuse või hinnangu, seega väike kohamuutus ei ole kindel.")
    uld, uld_nav = _uldised_pingeread(A)
    sisu = ('<p class="ala-mrk">Kõrvuti on ainult sama küsimuse ja sama aasta numbrid kõigist ELi riikidest. Eesti kuulutusi ja maailma '
            'arendajate küsitlusi ei võrrelda, sest need mõõdavad eri asja.</p>'
            '<div class="lgrid">' + tool + ikt + "</div>" + uld)
    return sisu, [("l-tool", "IT-spetsialistid tööl"), ("l-ikt-el", "IKT-spetsialistid")] + uld_nav


def _uldised_pingeread(A):
    """Kadri 2.12.2026 10:59 (kaart „IT ees, üldised all“): IT pingeridade all on eraldi plokina kõigi inimeste, ettevõtete ja
    töötuse ELi pingeread. Need on samad Eurostati andmed mis lehtedel „Kes mida teeb?“, „Ettevõtted“ ja „Tööturg“."""
    from komponendid import kohariba
    from lehed_ulevaade import EB, IN, el_jarjestus, jarjestus
    from lehed_usaldus import KOHA_NAITAJAD
    el27 = set(A["el_riigid"])
    k_read = []
    for nid, nimi, vaiksem in KOHA_NAITAJAD:
        y = andmed.leia(A, nid, "EE", "uusim:alus")["aasta"]
        k = andmed.koht(A, nid, "EE", y)
        if vaiksem:
            k = len(A["el_riigid"]) + 1 - k
        ee, eu = andmed.leia(A, nid, "EE", y), andmed.leia(A, nid, EL, y)
        k_read.append((nimi, k, f'{y}: Eesti {pr(ee["vaartus"])}%, EL {pr(eu["vaartus"])}%', ""))
    kohad = paneel("l-kohad", 6, "Eesti koht ELi 27 riigi seas", "Eurostat",
                   kohariba(k_read),
                   vastus="1 on suurim osakaal; „ei oska“ puhul väikseim. Koht ei näita vahe suurust.",
                   allikas='Allikas: <a href="https://ec.europa.eu/eurostat/databrowser/">Eurostat</a>, iga näitaja uusim võrreldav aasta.')
    # inimesed: kõik riigid uusimal aastal
    y = andmed.leia(A, IN, "EE", "uusim:alus")["aasta"]
    vv = [{"geo": v["geo"], "vaartus": v["vaartus"]} for v in A["vaatlused"]
          if v["naitaja"] == IN and v["klass"] == "alus" and v["aasta"] == y and v["geo"] in el27]
    eu = andmed.leia(A, IN, EL, y)["vaartus"]
    koht = andmed.koht(A, IN, "EE", y)
    lopp = max(10 * -(-max(v["vaartus"] for v in vv) // 10), 50)
    inim = paneel("l-inimesed-el", 6, f"Inimesed: Eesti {koht}. kohal ELis", f"{len(vv)} riiki, {y}",
                  jarjestus(vv, lopp, eu, f"EL {pr(eu, 0)}%"),
                  vastus=f"Generatiivset tehisaru kasutanud inimesed, % 16–74-aastastest. Eesti <b>{pr(andmed.leia(A, IN, 'EE', y)['vaartus'])}%</b>, ELi keskmine {pr(eu)}%.",
                  allikas=f'Allikas: {a("https://ec.europa.eu/eurostat/databrowser/view/isoc_ai_iaiu/default/table", "Eurostat isoc_ai_iaiu")}, {y}. '
                          + '<a href="kes-mida-teeb.html">Kes mida teeb? →</a>')
    # ettevõtted ja töötus: koht aastate kaupa
    paneelid = [kohad, inim]
    for pid, nid, pealk, mis, all, link_ in (
            ("l-ettevotted-el", EB, "Ettevõtted", "Tehisaru kasutavad ettevõtted, % vähemalt 10 hõivatuga ettevõtetest; 1. koht on suurim osakaal.",
             ("isoc_eb_ai", "https://ec.europa.eu/eurostat/databrowser/view/isoc_eb_ai/default/table"), '<a href="ettevotted.html">Ettevõtted →</a>'),
            ("l-tootus-el", "tootuse-maar", "Töötus", "Töötuse määr, % tööjõust, 15–74-aastased; 1. koht on kõrgeim töötus. Järjestus ei ütle, kas põhjus on tehisaru.",
             ("une_rt_a", "https://ec.europa.eu/eurostat/databrowser/view/une_rt_a/default/table"), '<a href="too.html">Tööturg →</a>')):
        j = el_jarjestus(nid, lai=(640, 130, 140), min_aastaid=2)
        if not j:
            raise AndmeViga(f"el-jarjestus.csv: {nid} puudub; käivita python3 sait/lae_el_jarjestus.py")
        g, k, aastad, tbl, uuendatud = j
        y0, y1 = aastad[0], aastad[-1]
        pealkiri = f"{pealk}: Eesti ELis {k[y1]}. kõrgeim" if nid == "tootuse-maar" else f"{pealk}: Eesti {k[y1]}. kohal ELis"
        paneelid.append(paneel(pid, 6, pealkiri, f"koht aastate kaupa, {y0}–{y1}",
                               f'<div class="el-bump yksi">{g}</div><details><summary>Näita andmetabelit</summary><div>{tbl}</div></details>',
                               vastus=f"{mis} {y0}. aastal oli Eesti {k[y0]}. {'kõrgeim' if nid == 'tootuse-maar' else 'kohal'}. Klõpsa real, et see esile tõsta.",
                               allikas=f"Allikas: {a(all[1], 'Eurostat ' + all[0])}, uuendatud {kp(uuendatud)}. {link_}"))
    html = ('<p class="ala-mrk" id="l-uldised"><b>Kõik inimesed ja ettevõtted.</b> Samad ELi pingeread kogu Eesti kohta, mitte ainult IT; '
            'need on ka teemalehtedel.</p><div class="lgrid">' + "".join(paneelid) + "</div>")
    return html, [("l-uldised", "Kõik inimesed ja ettevõtted")]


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
    <div class="laud-top"><p class="alam">Seis {kp(seis)}. Infotehnoloogia valdkonna numbrid: Eesti on ees, maailm ja võrdlus ELiga on eraldi vaates.</p>
      <div class="lseg" role="group" aria-label="Vaade" hidden>{nupud}</div></div>
    {alad}
  </div>
</div>"""
