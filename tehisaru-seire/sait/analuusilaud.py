"""Analüüsilaud (Kadri 2.12.2026): tehnilised numbrid ühes tihedas vaates, kaks valikut.

Ring 13 (10:44 „analüüsilaual näita statistikat ainult infotehnoloogia valdkonna kohta“): ainult IT valdkond; üldised plokid
on lehel „Uudised“. Ring 14 (11:15 „peab keskenduma tehnilisemale infole, kasutab tehisaru on plönn ja ei anna midagi, tahan
tööriistu näha ja kui maailmas selle kohta info olemas siis näita kohe, eestit ja maailma pole siis eraldi vaja hoida“):

- Tööriistad: iga tööriista juures on maailma number (Stack Overflow 2026, JetBrains, GitHub, Hacker News, npm) ja Eesti
  CV.ee IT-kuulutuste number kõrvuti, eri veergudes ja oma ühikuga; neid ei liideta. Mudelid tarkvaraülesannetes (METR).
- ELi pingeread (10:54 „euroopa riikide võrdluse visuaalid ranking osas … tahaks neid tagasi“, 10:59 kaart „IT ees, üldised
  all“): kõik 27 riiki sama Eurostati küsimuse ja sama aasta järgi.

Iga number on lehel üks kord. Ilma skriptita on mõlemad vaated üksteise all."""
import datetime
import re

import andmekiht as andmed
from abi import a, link
from andmekiht import AndmeViga
from komponendid import e, kp, pr, tabel

EL = "EU27_2020"
ALAD = (("tooriistad", "Tööriistad"), ("vordlus", "ELi pingeread"))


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


# ---------------------------------------------------------------- IT-andmed

IKT = "eurostat-isoc-sks-itspt"
IKT_URL = "https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table"
CV_IT = "https://www.cv.ee/et/search?categories%5B0%5D=INFORMATION_TECHNOLOGY"
IT_VALDKOND = "Infotehnoloogia"  # CV.ee valdkond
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


# ---------------------------------------------------------------- Tööriistad (Eesti ja maailm koos)

# Stack Overflow 2026 tööriista nimi → seire CV.ee nimestiku nimi (ai-tookuulutused.json, maailma_tooriistad).
# None: seire nimestik seda tööriista kuulutustest ei otsi.
SO_EE = {"Anthropic": "Anthropic (Claude)", "OpenAI": "OpenAI (ChatGPT)", "Google AI": "Google (Gemini)", "Microsoft": None,
         "Datadog LLM": "Datadog", "Terminal Use": None, "Llama Stack": None, "Prefect": None, "Memary": None,
         "Graphiti": None, "Supermemory": None}
# Sama märksõnaloend CV.ee IT-kuulutustel ja Hacker Newsi värbamislõimel (oskused_maailm.hn)
NIMETAVAD = ("Tehisaru", "AI-agendid", "LLM", "MCP", "RAG", "Python", "JavaScript/TypeScript", "SQL",
             "Pilveteenused (AWS, Azure, GCP)", "Docker/Kubernetes", "Git", "Linux")
CLI = ("Claude Code", "OpenAI Codex CLI", "GitHub Copilot CLI", "Gemini CLI")


def _rida(nimi, pr_maailm, ee, fk=False):
    """Üks tööriista rida: maailma osakaal tulbana, Eesti tööandjate arv numbrina (eri ühik, eri veerg)."""
    tulp = (f'<span class="rada"><span class="tulp{" fk" if fk else ""}" style="width:{pr_maailm:.1f}%"></span></span>'
            f'<span class="v">{pr(pr_maailm)}%</span>') if pr_maailm is not None else '<span class="rada tyhi"></span><span class="v">–</span>'
    ee_t = "–" if ee is None else (f"<b>{ee}</b>" if ee else "0")
    return f'<div class="tr-r"><span class="n">{e(nimi)}</span>{tulp}<span class="ee">{ee_t}</span></div>'


def tooriistad(A, vaated):
    """Kadri 2.12.2026 11:15: „peab keskenduma tehnilisemale infole, kasutab tehisaru on plönn ja ei anna midagi, tahan
    tööriistu näha ja kui maailmas selle kohta info olemas siis näita kohe, eestit ja maailma pole siis eraldi vaja hoida“.
    Üks vaade: iga tööriista juures on kohe maailma number (kui see on olemas) ja Eesti kuulutuste number."""
    import avaleht_tehniline as atn
    import mudelid as md
    import oskused_maailm as om
    import toovahendid as tv
    T = atn.kuulutused(A)
    if T is None:
        raise AndmeViga("Analüüsilaud vajab IT-kuulutuste loendit (ai-tookuulutused.json)")
    K = A["ai_kuulutused"]
    MT = K.get("maailma_tooriistad") or {}
    if not MT.get("ryhmad"):
        raise AndmeViga("ai-tookuulutused.json: maailma_tooriistad puudub")
    n_it = MT["it_loetavate_tooandjaid"]
    S, H = om.so(), om.hn()
    N_hn = int(H["tooandjaid"])
    U = tv.uuring()
    read = list(tv.tahvli_read(U))
    rk = {r["kys"]: r for r in read}
    r_cc, r_pr = rk["Milline tööriist on tööl kõige levinum?"], rk["Kui suure osa koodimuudatustest alustab agent?"]
    n, N, _ = T["osa"]
    ag = H["susteemid"]["AI-agendid"]
    k = kpi([
        ("Tööl kõige levinum koodiagent", f'{e(r_cc["sona"])} {e(r_cc["arv"])}', e(r_cc["all"]), e(r_cc["allikas"]), True),
        ("Koodimuudatused, mida alustab agent", e(r_pr["arv"]), e(r_pr["all"]), e(r_pr["allikas"]), False),
        ("Eesti IT-tööandjad, kes nimetavad tööriista, agenti või LLM-süsteemi", f"{n} <small>/ {N}</small>",
         f"loetava tekstiga kuulutused, {kp(T['kuupaev'])}", f'<a href="{CV_IT}">CV.ee</a>', False),
        ("Tehnoloogiafirmad, kes nimetavad värbamisel agente", f"{pr(ag / N_hn * 100, 0)}%", f"{ag} / {N_hn} tööandjat, {_kuu_nimi(H['kuu'])}",
         f'<a href="{e(H["url"])}">Hacker News</a>', False),
    ])
    # 1. Tööriistad rühmade kaupa: maailma kasutus (SO 2026) ja Eesti IT-tööandjad (CV.ee) kõrvuti
    EE = {t["nimi"]: t for g in MT["ryhmad"] for t in g["tooriistad"]}
    ee_g = {g["ryhm"]: g["tooriistad"] for g in MT["ryhmad"]}
    plokid = []
    for g in S["ryhmad"]:
        rr = []
        nahtud = set()
        for nimi, osa in g["top"]:
            en = SO_EE.get(nimi, nimi)
            if en is not None and en not in EE:
                raise AndmeViga(f"Analüüsilaud: SO tööriist {nimi} → {en} puudub seire nimestikus")
            rr.append(_rida(nimi, osa, None if en is None else EE[en]["it_tooandjaid"], fk=(nimi == "Claude Code")))
            nahtud.add(en)
        # Eesti kuulutustes nimetatud, aga SO top-5-s pole: maailma numbrit siin ei ole
        for t in ee_g.get(g["ryhm"], []):
            if t["it_tooandjaid"] and t["nimi"] not in nahtud:
                rr.append(_rida(t["nimi"], None, t["it_tooandjaid"]))
        nn = f'{g["n"]:,}'.replace(",", " ")
        plokid.append(f'<div class="tr-g"><p class="tr-r tr-h"><span class="n">{e(g["ryhm"])} <small>maailm, n {nn}</small></span>'
                      f'<span class="ee">Eesti</span></p>' + "".join(rr) + "</div>")
    pais = ""
    ryhmad = paneel("l-ryhmad", 12, "Tööriistad rühmade kaupa: maailm ja Eesti", f"Stack Overflow 2026 ja CV.ee, {kp(MT['kuupaev'])}",
                    f'<div class="tr">{pais}<div class="tr-gg">{"".join(plokid)}</div></div>',
                    vastus=f"Tulp: mitu protsenti selle rühma kasutajatest kasutab tööriista (Stack Overflow 2026, maailm, viis sagedamat). "
                           f"Number paremal: mitu Eesti IT-tööandjat {n_it}-st nimetab seda CV.ee kuulutuses. „–“: seda ei mõõdetud. Ridu ega veerge ei liideta.",
                    allikas=f'Allikad: <a href="{e(S["url"])}">Stack Overflow Developer Survey 2026</a> ({e(S["valim"])}; protsendi alus on rühma küsimusele vastanud); '
                            f'<a href="{CV_IT}">CV.ee</a> Infotehnoloogia, loetava tekstiga kuulutused, märksõnad käsitsi kontrollimata. {e(S["puudub"])}')
    # 2. Mida tööandjad nimetavad: Eesti IT-tööandjad ja maailma tehnoloogiafirmad, sama märksõnaloend
    O = it_valdkond(A, "oskused")
    eo = {o["nimi"]: o["tooandjaid"] for o in O["oskused"]}
    eo.update({x["nimi"]: x["tooandjaid"] for x in T["susteemid"]})
    eo["AI-agendid"] = next(x["tooandjaid"] for x in T["vahendid"] if x["nimi"] == "AI-agendid")
    hk = {**H["oskused"], **H["susteemid"]}
    rid = []
    for nimi in sorted(NIMETAVAD, key=lambda x: (-hk[x], x)):
        mm = hk[nimi] / N_hn * 100
        if nimi in eo:
            ee = eo[nimi] / O["tooandjaid"] * 100
            ee_r = f'<span class="rada"><span class="tulp fk" style="width:{ee:.1f}%"></span></span><b>{pr(ee, 0)}%</b>'
        else:  # koguja ei loe seda märksõna (nt vanem väljund): ei mõõdetud, mitte null
            ee_r = '<span class="rada"></span><span>–</span>'
        rid.append(f'<div class="lv"><p class="lv-n">{e(nimi.replace(" (AWS, Azure, GCP)", ""))}</p>'
                   f'<div class="lv-r"><span>Eesti</span>{ee_r}</div>'
                   f'<div class="lv-r"><span>Maailm</span><span class="rada"><span class="tulp" style="width:{mm:.1f}%"></span></span><span>{pr(mm, 0)}%</span></div></div>')
    nimetavad = paneel("l-nimetavad", 7, "Mida tööandjad kuulutustes nimetavad", f"% tööandjatest; Eesti {O['tooandjaid']}, maailm {N_hn}",
                       f'<div class="lvrd">{"".join(rid)}</div>',
                       vastus=f"Sama märksõnaloend mõlemal. Eesti: CV.ee IT-kuulutused, {kp(K['oskused']['kuupaev'])}. Maailm: Hacker Newsi värbamislõim, "
                              f"{_kuu_nimi(H['kuu'])}, peamiselt USA ja Euroopa idufirmad. Eesti valim on väike: üks tööandja on {pr(100 / O['tooandjaid'], 0)} protsendipunkti.",
                       allikas=f'Allikad: <a href="{CV_IT}">CV.ee</a> Infotehnoloogia (nimega tööandjad, kelle kuulutust saab lugeda); '
                               f'<a href="{e(H["url"])}">{e(H["allikas"])}</a>, loetud {kp(H["loetud"])}. Märksõnad, käsitsi kontrollimata.')
    # 3. Käsurea agentide allalaadimised (npm, maailm)
    L = tv.allalaadimised()
    cr = []
    kuu = None
    for nimi in CLI:
        t = L.get(nimi)
        if not t or len(t["read"]) < 13:
            raise AndmeViga(f"sisu/cli-allalaadimised.csv: tööriistal {nimi} on vähem kui 13 kuud")
        kk, v = t["read"][-1]
        kuu = kuu or kk
        if kk != kuu:
            raise AndmeViga(f"sisu/cli-allalaadimised.csv: tööriistade viimane kuu erineb ({nimi} {kk})")
        v0 = dict(t["read"]).get(f"{int(kk[:4]) - 1}{kk[4:]}")
        cr.append([e(nimi), f"<b>{pr(v / 1e6, 1)}</b>", pr(v0 / 1e6, 1) if v0 else "–"])
    cr.sort(key=lambda r: -float(re.sub(r"<[^>]+>", "", r[1]).replace(",", ".")))
    cli = paneel("l-cli", 5, "Käsurea agentide allalaadimised", f"npm, miljonit kuus",
                 tabel(["Tööriist", _kuu_nimi(kuu), "aasta varem"], cr, pealdis="Käsurea agentide allalaadimised kuus, miljonites"),
                 vastus="Allalaadimine ei ole kasutaja: arvu kasvatavad automaatsed uuendused ja testserverid ning tööriistu paigaldatakse ka ilma npm-ita. "
                        "Vaata iga rea muutust, mitte ridade vahet.",
                 allikas=f'Allikas: npm registri allalaadimised, laaditud {kp(L["Claude Code"]["laaditud"])}. '
                         '<a href="too-toovahendid.html#kasurida">Kõik kuud →</a>')
    # 4. Arendajate tööriistad tööl (maailm): ülejäänud read, mis pole numbrireas
    tr = [[e(r["kys"]), f'<b>{e(r["sona"])}</b>', f'{e(r["arv"])} <small>{r["all"]}</small>', r.get("pilt", "")]
          for r in read + [tv.kogemuse_rida(tv.kogemus(), U)] if r is not r_cc and r is not r_pr]
    toolaud = paneel("l-tooriistad", 12, "Kuidas arendajad tööd teevad", "maailm",
                     tabel(["Küsimus", "Vastus", "Number", ""], tr, numbrid=set(), pealdis="Arendajate tööriistad", tel="1:34% 2:28% -4"),
                     vastus="Iga rida on ühest uuringust ja oma skaalal; ridu omavahel ei liideta.",
                     allikas=f'Allikad: {tv.JB}, {tv.SO}, {tv.GH}. Kõik andmed: <a href="too-toovahendid.html#maailm-tooriistad">Arendajad ja IT →</a>')
    # 5. Mudelid tarkvaraülesannetes (METR)
    D = A.get("mudelite_voimekus")
    if not D:
        raise AndmeViga("Analüüsilaud vajab faili sisu/mudelite-voimekus.json")
    Km = md.kokkuvote(D)
    (lai, _), (kits, _) = md.horisont_svg(Km, 1040, False), md.horisont_svg(Km, 330, True)
    metr = paneel("l-metr", 12, "Tarkvaraülesande pikkus, mida mudel lahendab", "METR, maailm", md._kaks(lai, kits),
                  vastus=f"Ülesande pikkus, mille mudel lahendab pooltel kordadel, <b>kahekordistub umbes iga {pr(Km['kuid'], 0)} kuu järel</b>. "
                         "Ülesanded on tarkvaraarenduse, masinõppe ja küberturbe tööd. Logaritmiline telg.",
                  allikas=md._viide(D["metr"], f'loetud {kp(D["metr"]["loetud"])}').removeprefix('<p class="allikas">').removesuffix("</p>")
                  + ' Test ei ütle, et mudel teeb ära tööpäeva jagu tööd. <a href="mudelid.html">Mudelid →</a>')
    # 6. Uusimad Eesti IT-kuulutused tööriistade märkidega
    kk_ = sorted(T["kuulutused"], key=lambda k: k["avaldatud"], reverse=True)[:8]
    kr = [[kp(k["avaldatud"]), e(k["tooandja"]), f'<a href="{e(k["url"])}">{e(k["pealkiri"])}</a>',
           "".join(f'<span class="chip{" t" if m in atn.TOORIISTAD else ""}">{e(atn.margi_nimi(m))}</span>' for m in k["margid"])]
          for k in kk_]
    uusimad = paneel("l-kuulutused", 12, "Uusimad Eesti IT-kuulutused tööriistade ja agentidega", "CV.ee",
                     tabel(["Kuup.", "Tööandja", "Ametikoht", "Märgid"], kr, numbrid=set(), pealdis="Uusimad IT-kuulutused", tel="2:40%"),
                     allikas=f'Allikas: <a href="{CV_IT}">CV.ee</a> Infotehnoloogia, {kp(T["kuupaev"])}; teised portaalid ja LinkedIn pole sees. '
                             'Kõik: <a href="too-toovahendid.html#kuulutused">Arendajad ja IT →</a>')
    sisu = k + '<div class="lgrid">' + ryhmad + nimetavad + cli + toolaud + metr + uusimad + "</div>"
    nav = [("l-ryhmad", "Tööriistad rühmiti"), ("l-nimetavad", "Mida nimetatakse"), ("l-cli", "Allalaadimised"),
           ("l-tooriistad", "Arendajate töö"), ("l-metr", "Mudelid"), ("l-kuulutused", "Kuulutused")]
    return sisu, nav


# ---------------------------------------------------------------- Võrdlus

def vordlus(A, vaated):
    """ELi riikide pingeread IT valdkonnas (Kadri 2.12.2026 10:54: „mulle meeldisid paljud euroopa riikide võrdluse visuaalid
    ranking osas … tahaks neid tagasi“). Andmed: sisu/el-jarjestus.csv (lae_el_jarjestus.py, Eurostat, kõik ELi riigid).
    Kadri 11:22: „see kus on need jooned näha eelmiste aastate tulemustega“: aastate joontega pingeread (bump) on ees ja täislaiuses;
    ühe aasta näitajad (Eurostat küsis esimest korda) on punktiloendina allpool ja ütlevad, miks joont pole."""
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
    tool = paneel("l-tool", 12, f"IT-spetsialistid tööl: Eesti {koht}. kohal ELis", f"{len(vv)} riiki, {ya}",
                  jarjestus(vv, 100, el, f"EL {pr(el, 0)}%"),
                  vastus=f"Tööl generatiivset tehisaru kasutanud IT-spetsialistid, % IT-spetsialistidest. Eesti <b>{pr(ee, 0)}%</b>, ELi keskmine {pr(el, 0)}%. "
                         f"Eurostat küsis seda esimest korda {ya}. aastal, seega eelmiste aastate joont veel pole.",
                  allikas=f'Allikas: {a(EUROSTAT.format("isoc_ai_iaiu"), "Eurostat isoc_ai_iaiu")}, {ya}; sama küsimus kõigis riikides. '
                          "Märge u: väike valim, number on ebakindel. Uuemat ametirühmade numbrit pole.")
    # 2. IKT-spetsialistide osakaal hõivatutest: koha muutus aastate kaupa
    j = el_jarjestus("ikt-spetsialistid", lai=(1040, 150, 160), min_aastaid=2)
    if not j:
        raise AndmeViga("el-jarjestus.csv: ikt-spetsialistid puudub; käivita python3 sait/lae_el_jarjestus.py")
    g, k, aastad, tbl, uuendatud = j
    SE, SL = ikt_rida(A, "EE"), ikt_rida(A, EL)
    y1, y0 = aastad[-1], aastad[0]
    ikt = paneel("l-ikt-el", 12, f"IKT-spetsialistid: Eesti {k[y1]}. kohal ELis", f"koht aastate kaupa, {y0}–{y1}",
                 f'<div class="el-bump yksi">{g}</div><details><summary>Näita andmetabelit</summary><div>{tbl}</div></details>',
                 vastus=f"IKT-spetsialistid, % hõivatutest; 1. koht on suurim osakaal. {y1}: Eesti <b>{pr(SE[y1][0])}%</b>, EL {pr(SL[y1][0])}%; "
                        f"{y0}. aastal oli Eesti {k[y0]}. kohal. Klõpsa real, et see esile tõsta.",
                 allikas=f'Allikas: {a(IKT_URL, "Eurostat isoc_sks_itspt")}, uuendatud {kp(uuendatud)}. Sama tööjõu-uuring ja ametite loetelu kõigis riikides; '
                         "mitu riiki on märkinud aegrea katkestuse või hinnangu, seega väike kohamuutus ei ole kindel.")
    uld, uld_nav = _uldised_pingeread(A)
    sisu = ('<p class="ala-mrk">Kõrvuti on ainult sama küsimuse ja sama aasta numbrid kõigist ELi riikidest. Eesti kuulutusi ja maailma '
            'arendajate küsitlusi ei võrrelda, sest need mõõdavad eri asja.</p>'
            '<div class="lgrid">' + ikt + tool + "</div>" + uld)
    return sisu, [("l-ikt-el", "IKT-spetsialistid"), ("l-tool", "IT-spetsialistid tööl")] + uld_nav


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
                  vastus=f"Generatiivset tehisaru kasutanud inimesed, % 16–74-aastastest. Eesti <b>{pr(andmed.leia(A, IN, 'EE', y)['vaartus'])}%</b>, ELi keskmine {pr(eu)}%. "
                         f"Eurostat küsis seda esimest korda {y}. aastal, seega eelmiste aastate joont veel pole.",
                  allikas=f'Allikas: {a("https://ec.europa.eu/eurostat/databrowser/view/isoc_ai_iaiu/default/table", "Eurostat isoc_ai_iaiu")}, {y}. '
                          + '<a href="kes-mida-teeb.html">Kes mida teeb? →</a>')
    # ettevõtted ja töötus: koht aastate kaupa
    joonega = []
    for pid, nid, pealk, mis, all, link_ in (
            ("l-ettevotted-el", EB, "Ettevõtted", "Tehisaru kasutavad ettevõtted, % vähemalt 10 hõivatuga ettevõtetest; 1. koht on suurim osakaal.",
             ("isoc_eb_ai", "https://ec.europa.eu/eurostat/databrowser/view/isoc_eb_ai/default/table"), '<a href="ettevotted.html">Ettevõtted →</a>'),
            ("l-tootus-el", "tootuse-maar", "Töötus", "Töötuse määr, % tööjõust, 15–74-aastased; 1. koht on kõrgeim töötus. Järjestus ei ütle, kas põhjus on tehisaru.",
             ("une_rt_a", "https://ec.europa.eu/eurostat/databrowser/view/une_rt_a/default/table"), '<a href="too.html">Tööturg →</a>')):
        j = el_jarjestus(nid, lai=(1040, 150, 160), min_aastaid=2)
        if not j:
            raise AndmeViga(f"el-jarjestus.csv: {nid} puudub; käivita python3 sait/lae_el_jarjestus.py")
        g, k, aastad, tbl, uuendatud = j
        y0, y1 = aastad[0], aastad[-1]
        pealkiri = f"{pealk}: Eesti ELis {k[y1]}. kõrgeim" if nid == "tootuse-maar" else f"{pealk}: Eesti {k[y1]}. kohal ELis"
        joonega.append(paneel(pid, 12, pealkiri, f"koht aastate kaupa, {y0}–{y1}",
                               f'<div class="el-bump yksi">{g}</div><details><summary>Näita andmetabelit</summary><div>{tbl}</div></details>',
                               vastus=f"{mis} {y0}. aastal oli Eesti {k[y0]}. {'kõrgeim' if nid == 'tootuse-maar' else 'kohal'}. Klõpsa real, et see esile tõsta.",
                               allikas=f"Allikas: {a(all[1], 'Eurostat ' + all[0])}, uuendatud {kp(uuendatud)}. {link_}"))
    html = ('<p class="ala-mrk" id="l-uldised"><b>Kõik inimesed ja ettevõtted.</b> Samad ELi pingeread kogu Eesti kohta, mitte ainult IT; '
            'need on ka teemalehtedel.</p><div class="lgrid">' + "".join(joonega) + inim + kohad + "</div>")
    return html, [("l-uldised", "Kõik inimesed ja ettevõtted")]


# ---------------------------------------------------------------- leht

def laud(A, vaade, vaated):
    from abi import taida
    osad = {"tooriistad": tooriistad(A, vaated), "vordlus": vordlus(A, vaated)}
    kyl = []
    for aid, nimi in ALAD:
        _, nav = osad[aid]
        kyl.append(f'<p class="kylg-ala" data-ala="{aid}"><a href="#{aid}">{nimi}</a></p>'
                   + "".join(f'<a href="#{i}" data-ala="{aid}">{e(t)}</a>' for i, t in nav))
    nupud = "".join(f'<button type="button" data-ala="{aid}" aria-pressed="{"true" if aid == ALAD[0][0] else "false"}">{nimi}</button>'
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
    <div class="laud-top"><p class="alam">Seis {kp(seis)}. Tööriistad: maailma number ja Eesti kuulutused on kõrvuti. ELi riikide pingeread on eraldi vaates.</p>
      <div class="lseg" role="group" aria-label="Vaade" hidden>{nupud}</div></div>
    {alad}
  </div>
</div>"""
