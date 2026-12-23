"""Analüüsilaud (Kadri 2.12.2026): tehnilised numbrid ühes tihedas vaates, kaks valikut.

Ring 13 (10:44 „analüüsilaual näita statistikat ainult infotehnoloogia valdkonna kohta“): ainult IT valdkond; üldised plokid
on lehel „Uudised“. Ring 14 (11:15 „peab keskenduma tehnilisemale infole, kasutab tehisaru on plönn ja ei anna midagi, tahan
tööriistu näha ja kui maailmas selle kohta info olemas siis näita kohe, eestit ja maailma pole siis eraldi vaja hoida“):

- Tööriistad: iga tööriista juures on maailma number (Stack Overflow 2026, JetBrains, GitHub, Hacker News, npm) ja Eesti
  CV.ee IT-kuulutuste number kõrvuti, eri veergudes ja oma ühikuga; neid ei liideta. Mudelid tarkvaraülesannetes (METR).
- ELi pingeread (10:54 „euroopa riikide võrdluse visuaalid ranking osas … tahaks neid tagasi“, 10:59 kaart „IT ees, üldised
  all“): kõik 27 riiki sama Eurostati küsimuse ja sama aasta järgi.

Ring 17 (Kadri 10:16–10:19 „Mis veel annaks lugejale teiste ees eelise võttes infot maailm vaates“, „Vaata kriitilise pilguga
senine info üle, kui info ei anna suurt midagi juurde, võta see maha“; kaart „Jah, kõik koos“): juurde tulid tarkvaraarenduse
kuulutused suurtel turgudel (Indeed), tööriistade tõus ja langus (JetBrains, GitHub, npm, Stack Overflow) ja PwC palgalisa;
maha läksid uusimate kuulutuste loend, korduvad numbrid, kohariba ja ühe aasta kasutuse protsendid.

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


def koha_lause(k, aastad, silt="Eesti koht"):
    """Eesti koht pingerea esimesel aastal, telefonivaate esimesel aastal (viimased 6) ja viimasel aastal.
    Kadri 2.12.2026 12:40: lause „2015. aastal oli Eesti 8. kohal“ ei klappinud telefoni joonisega, mis algab 2020."""
    yy = sorted({aastad[0], aastad[-6] if len(aastad) >= 6 else aastad[0], aastad[-1]})
    return f"{silt}: " + ", ".join(f"{y}: <b>{k[y]}.</b>" if y == aastad[-1] else f"{y}: {k[y]}." for y in yy if y in k)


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
    from oskused_maailm import RYHMA_NIMI, _arvt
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
    r_pr = rk["Kui suure osa koodimuudatustest alustab agent?"]
    n, N, _ = T["osa"]
    k = kpi([
        ("Koodimuudatused, mida alustab agent", e(r_pr["arv"]), e(r_pr["all"]), e(r_pr["allikas"]), True),
        ("Eesti IT-tööandjad, kes nimetavad tööriista, agenti või LLM-süsteemi", f"{n} <small>/ {N}</small>",
         f"loetava tekstiga kuulutused, {kp(T['kuupaev'])}", f'<a href="{CV_IT}">CV.ee</a>', False),
        palgalisa_kpi(),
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
        nn = _arvt(g["n"])
        plokid.append(f'<div class="tr-g"><p class="tr-r tr-h"><span class="n">{e(RYHMA_NIMI.get(g["ryhm"], g["ryhm"]))} <small>maailm, n {nn}</small></span>'
                      f'<span class="ee">Eesti</span></p>' + "".join(rr) + "</div>")
    pais = ""
    ryhmad = paneel("l-ryhmad", 12, "Tööriistad rühmade kaupa: maailm ja Eesti", f"Stack Overflow 2026 ja CV.ee, {kp(MT['kuupaev'])}",
                    f'<div class="tr">{pais}<div class="tr-gg">{"".join(plokid)}</div></div>',
                    vastus=f"Tulp: mitu protsenti selle rühma kasutajatest kasutab tööriista (Stack Overflow 2026, maailm, viis sagedamat). "
                           f"Number paremal: mitu Eesti IT-tööandjat {n_it}-st nimetab seda CV.ee kuulutuses. „–“: seda ei mõõdetud. Ridu ega veerge ei liideta.",
                    allikas=f'Allikad: <a href="{e(S["url"])}">Stack Overflow Developer Survey 2026</a>, mudelipakkujad <a href="{e(S["url_mudelid"])}">sama küsitluse tehnoloogiate lehel</a> (<a href="{e(S["url_metoodika"])}">metoodika</a>: {e(S["valim"])}; protsendi alus on rühma küsimusele vastanud); '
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
    nimetavad = paneel("l-nimetavad", 12, "Mida tööandjad kuulutustes nimetavad", f"% tööandjatest; Eesti {O['tooandjaid']}, maailm {N_hn}",
                       f'<div class="lvrd">{"".join(rid)}</div>',
                       vastus=f"Sama märksõnaloend mõlemal. Eesti: CV.ee IT-kuulutused, {kp(K['oskused']['kuupaev'])}. Maailm: Hacker Newsi värbamislõim, "
                              f"{_kuu_nimi(H['kuu'])}, peamiselt USA ja Euroopa idufirmad. Eesti valim on väike: üks tööandja on {pr(100 / O['tooandjaid'], 0)} protsendipunkti.",
                       allikas=f'Allikad: <a href="{CV_IT}">CV.ee</a> Infotehnoloogia (nimega tööandjad, kelle kuulutust saab lugeda); '
                               f'<a href="{e(H["url"])}">{e(H["allikas"])}</a>, loetud {kp(H["loetud"])}. Märksõnad, käsitsi kontrollimata.')
    # 5. Mudelid tarkvaraülesannetes (METR)
    D = A.get("mudelite_voimekus")
    if not D:
        raise AndmeViga("Analüüsilaud vajab faili sisu/mudelite-voimekus.json")
    Km = md.kokkuvote(D)
    (lai, _), (kits, _) = md.horisont_svg(Km, 1040, False), md.horisont_svg(Km, 330, True)
    metr = paneel("l-metr", 12, "Kui pika tarkvaraülesande mudel lahendab", "METR, maailm", md._kaks(lai, kits),
                  vastus=f"Pooltel kordadel lahendatava ülesande pikkus <b>kahekordistub umbes iga {pr(Km['kuid'], 0)} kuu järel</b>. "
                         "Ülesanded on tarkvaraarenduse, masinõppe ja küberturbe tööd. Logaritmiline telg.",
                  allikas=md._viide(D["metr"], f'loetud {kp(D["metr"]["loetud"])}').removeprefix('<p class="allikas">').removesuffix("</p>")
                  + ' Test ei ütle, et mudel teeb ära tööpäeva jagu tööd. <a href="mudelid.html">Mudelid →</a>')
    sisu = k + '<div class="lgrid">' + ryhmad + muutus_tooriistad() + turud() + nimetavad + metr + "</div>"
    nav = [("l-ryhmad", "Tööriistad rühmiti"), ("l-muutus", "Mis tõuseb, mis langeb"), ("l-turud", "Tarkvaratööd turgudel"),
           ("l-nimetavad", "Mida nimetatakse"), ("l-metr", "Mudelid")]
    return sisu, nav


# ---------------------------------------------------------------- Maailma turg ja tööriistade muutus (ring 17)

INDEED_RIIK = {"US": "USA", "GB": "Ühendkuningriik", "DE": "Saksamaa", "FR": "Prantsusmaa", "CA": "Kanada", "AU": "Austraalia"}


def indeed_tarkvara():
    """sisu/indeed-tarkvara.csv (lae_indeed_tarkvara.py) → {riik: {"koik": [(päev, indeks)], "tarkvara": [...]}, "_loetud": iso}."""
    import csv
    from pathlib import Path
    f = Path(__file__).resolve().parent / "sisu" / "indeed-tarkvara.csv"
    if not f.exists():
        raise AndmeViga("sisu/indeed-tarkvara.csv puudub; käivita python3 sait/lae_indeed_tarkvara.py")
    out, loetud = {}, ""
    for r in csv.DictReader(f.open(encoding="utf-8")):
        out.setdefault(r["riik"], {}).setdefault(r["sari"], []).append((datetime.date.fromisoformat(r["kuupaev"]), float(r["indeks"])))
        loetud = max(loetud, r["loetud"])
    puudu = set(INDEED_RIIK) - set(out)
    if puudu:
        raise AndmeViga(f"sisu/indeed-tarkvara.csv: riigid puuduvad {sorted(puudu)}")
    for g in out.values():
        for v in g.values():
            v.sort()
    return out, loetud


def _aasta_tagasi(rida):
    """Sama päev aasta enne viimast päeva (lae_indeed_tarkvara jätab selle alles); None, kui puudub."""
    p1 = rida[-1][0]
    try:
        p0 = p1.replace(year=p1.year - 1)
    except ValueError:
        p0 = p1.replace(year=p1.year - 1, day=28)
    return dict(rida).get(p0)


def _minijoon(g, koik, tark, y1, w=320, h=150):
    """Üks riik: kõik kuulutused hallina, tarkvaraarendus fookusvärvis; 100 = 1.2.2020. Ühine y-telg kõigil riikidel."""
    p0, p1 = koik[0][0], koik[-1][0]
    L, R, T, B = 28, 78, 8, 20
    x = lambda p: L + (p - p0).days / max(1, (p1 - p0).days) * (w - L - R)  # noqa: E731
    y = lambda v: T + (1 - v / y1) * (h - T - B)  # noqa: E731
    jooned = []
    for v in range(0, int(y1) + 1, 50):
        jooned.append(f'<line class="it-v{" s" if v == 100 else ""}" x1="{L}" x2="{w - R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                      f'<text class="it-t" x="{L - 4}" y="{y(v) + 3.5:.1f}" text-anchor="end">{v}</text>')
    for aasta in range(p0.year + 1, p1.year + 1, 2):
        xx = x(datetime.date(aasta, 1, 1))
        jooned.append(f'<text class="it-t" x="{xx:.1f}" y="{h - 5}" text-anchor="middle">{aasta}</text>')
    tee = lambda rr: " ".join(f"{'M' if i == 0 else 'L'}{x(p):.1f},{y(v):.1f}" for i, (p, v) in enumerate(rr))  # noqa: E731
    a, b = koik[-1][1], tark[-1][1]
    ya, yb = y(a) + 4, y(b) + 4
    if abs(ya - yb) < 12:  # sildid ei kattu
        ya, yb = (ya - 6, yb + 6) if a > b else (ya + 6, yb - 6)
    silt = f"{INDEED_RIIK[g]}: tarkvaraarenduse kuulutused {pr(b, 0)}, kõik kuulutused {pr(a, 0)} (1.02.2020 = 100)"
    return (f'<figure class="it-m"><figcaption>{INDEED_RIIK[g]}</figcaption>'
            f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{e(silt)}">{"".join(jooned)}'
            f'<path class="it-k" d="{tee(koik)}"/><path class="it-s" d="{tee(tark)}"/>'
            f'<text class="it-l" x="{w - R + 4}" y="{ya:.1f}">kõik {pr(a, 0)}</text>'
            f'<text class="it-l f" x="{w - R + 4}" y="{yb:.1f}">tarkvara {pr(b, 0)}</text></svg></figure>')


def turud():
    """Kadri 2.12.2026 10:16–10:19 ja kaart „Jah, kõik koos“: kas tarkvaraarenduse töid suurtel turgudel otsitakse.
    Indeed Hiring Lab Job Postings Index (CC BY 4.0): valdkond Software Development ja kõik kuulutused samas riigis.
    Kaks joont samal teljel on sama mõõdik (indeks, 1.2.2020 = 100) samast allikast, aga neid ei liideta."""
    import lae_indeed_tarkvara as lit
    D, loetud = indeed_tarkvara()
    paev = max(D[g]["koik"][-1][0] for g in INDEED_RIIK)
    if any(D[g]["koik"][-1][0] != paev or D[g]["tarkvara"][-1][0] != paev for g in INDEED_RIIK):
        raise AndmeViga("sisu/indeed-tarkvara.csv: riikide viimane päev erineb")
    y1 = 50 * -(-max(v for g in INDEED_RIIK for s in ("koik", "tarkvara") for _, v in D[g][s]) // 50)
    jarj = sorted(INDEED_RIIK, key=lambda g: D[g]["tarkvara"][-1][1])
    alla = [g for g in jarj if D[g]["tarkvara"][-1][1] < 100]
    ules = [g for g in jarj if g not in alla]
    if not alla:
        raise AndmeViga("Analüüsilaud: pealkiri eeldab, et mõnel turul on tarkvaraarenduse kuulutusi alla 2020. aasta taseme")
    if not ules:
        pealk = f"Tarkvaraarenduse kuulutusi on kõigil {len(jarj)} turul vähem kui 2020. aasta alguses"
    else:
        pealk = ("Tarkvaraarenduse kuulutusi on vähem kui 2020. aasta alguses, välja arvatud "
                 + " ja ".join(INDEED_RIIK[g].replace("Austraalia", "Austraalias").replace("USA", "USA-s").replace("Kanada", "Kanadas")
                               .replace("Saksamaa", "Saksamaal").replace("Prantsusmaa", "Prantsusmaal").replace("Ühendkuningriik", "Ühendkuningriigis")
                               for g in ules))
    madal = jarj[0]
    m_t, m_k = D[madal]["tarkvara"][-1][1], D[madal]["koik"][-1][1]
    muut = {g: (_aasta_tagasi(D[g]["tarkvara"]), D[g]["tarkvara"][-1][1]) for g in jarj}
    muut = {g: v for g, v in muut.items() if v[0] is not None}
    tous = max(muut, key=lambda g: muut[g][1] - muut[g][0])
    lang = min(muut, key=lambda g: muut[g][1] - muut[g][0])
    lause = (f"{INDEED_RIIK[madal]}: tarkvaraarenduse kuulutusi on <b>{pr(m_t, 0)}%</b> 2020. aasta veebruari tasemest, kõiki kuulutusi {pr(m_k, 0)}%. "
             f"Aastaga tõusis enim {INDEED_RIIK[tous]} ({pr(muut[tous][0], 0)} → {pr(muut[tous][1], 0)}) ja langes enim "
             f"{INDEED_RIIK[lang]} ({pr(muut[lang][0], 0)} → {pr(muut[lang][1], 0)}).")
    if muut[tous][1] <= muut[tous][0] or muut[lang][1] >= muut[lang][0]:
        lause = f"{INDEED_RIIK[madal]}: tarkvaraarenduse kuulutusi on <b>{pr(m_t, 0)}%</b> 2020. aasta veebruari tasemest, kõiki kuulutusi {pr(m_k, 0)}%."
    mm = "".join(_minijoon(g, D[g]["koik"], D[g]["tarkvara"], y1) for g in jarj)
    tbl = tabel(["Riik", "Tarkvaraarendus", "aasta varem", "Kõik kuulutused"],
                [[INDEED_RIIK[g], f'<b>{pr(D[g]["tarkvara"][-1][1], 0)}</b>',
                  pr(_aasta_tagasi(D[g]["tarkvara"]), 0) if _aasta_tagasi(D[g]["tarkvara"]) else "–", pr(D[g]["koik"][-1][1], 0)] for g in jarj],
                pealdis=f"Indeed Job Postings Index, {kp(paev.isoformat())}, 1.02.2020 = 100", tel="1:34%")
    return paneel("l-turud", 12, pealk, f"Indeed, 1.02.2020 = 100, {kp(paev.isoformat())}",
                  f'<div class="it-mm">{mm}</div><details><summary>Näita andmetabelit</summary><div>{tbl}</div></details>',
                  vastus=lause + " Värviline joon: tarkvaraarenduse kuulutused; hall: kõik kuulutused samas riigis. Kõigil riikidel on sama telg.",
                  allikas=f'Allikas: <a href="{lit.LEHT}">Indeed Hiring Lab, Job Postings Index</a> (CC BY 4.0), valdkond „Software Development“ ja kõik '
                          f'kuulutused, hooajaliselt kohandatud, 7 päeva keskmine; loetud {kp(loetud)}. Indeed näitab ainult oma portaali kuulutusi. '
                          'Valdkond tuleb ametinimetusest. Eesti kohta Indeed seda ei avalda.')


def palgalisa_kpi():
    """PwC 2026 Global AI Jobs Barometer (sisu/pwc-palgalisa.json): üks number koos piiranguga."""
    import json
    from pathlib import Path
    P = json.loads((Path(__file__).resolve().parent / "sisu" / "pwc-palgalisa.json").read_text(encoding="utf-8"))
    return ("Palgalisa kuulutuses, mis nõuab tehisaruoskust", f'{P["koik_sektorid"]}%',
            f'{P["riike"]} riiki, {P["aasta"]}; tehnoloogia ja telekom {P["tehnoloogia_meedia_telekom"]}%; eelmises aruandes {P["eelmine_raport"]}%. '
            "Haridust, kogemust ega asukohta ei arvestata.",
            f'<a href="{e(P["url"])}">PwC AI Jobs Barometer 2026</a>', False)


def _hantel(nimi, a, b, lopp, a_silt, b_silt, uhik="%", k=0):
    """Üks rida: algus hall täpp, lõpp fookusvärvis (tõus) või tume (langus), tekst „a → b“."""
    xa, xb = a / lopp * 100, b / lopp * 100
    lo, hi = min(xa, xb), max(xa, xb)
    klass = "t" if b >= a else "l"
    return (f'<div class="mt-r"><span class="n">{e(nimi)}</span>'
            f'<span class="rada"><span class="mt-j {klass}" style="left:{lo:.1f}%;width:{hi - lo:.1f}%"></span>'
            f'<span class="mt-a" style="left:{xa:.1f}%"></span><span class="mt-b {klass}" style="left:{xb:.1f}%"></span></span>'
            f'<span class="v">{pr(a, k)}{uhik} → <b>{pr(b, k)}{uhik}</b> <small>{e(a_silt)} → {e(b_silt)}</small></span></div>')


def muutus_tooriistad():
    """Mis tõuseb, mis langeb (ring 17): asendab tabeli „Kuidas arendajad tööd teevad“ ja npm-i paneeli.
    Iga rühm on ühest allikast ja oma skaalal; rühmi ei liideta ega võrrelda. Stack Overflow 2026 jääb välja, sest küsimus
    muutus ja vastajaid oli umbes poole vähem (toovahendid.redaktorid)."""
    import toovahendid as tv
    U = tv.uuring()
    v = lambda n, a, y, kg="": tv._v(U, n, a, y, kg)[0]  # noqa: E731
    jb = [("Claude Code", v("Claude Code kasutus tööl", tv.JB, "2025"), v("Claude Code kasutus tööl", tv.JB, "2026"), "kevad 2025", "suvi 2026"),
          ("OpenAI Codex", v("OpenAI Codex kasutus tööl", tv.JBP, "2026"), v("OpenAI Codex kasutus tööl", tv.JB, "2026"), "jaan 2026", "suvi 2026"),
          ("Cursor", v("Cursor kasutus tööl", tv.JBP, "2026"), v("Cursor kasutus tööl", tv.JB, "2026"), "jaan 2026", "suvi 2026"),
          ("GitHub Copilot", v("GitHub Copilot kasutus tööl", tv.JB, "2025"), v("GitHub Copilot kasutus tööl", tv.JB, "2026"), "2025", "suvi 2026")]
    jb.sort(key=lambda r: -(r[2] - r[1]))
    tous, lang = jb[0], jb[-1]
    if tous[2] <= tous[1] or lang[2] >= lang[1]:
        raise AndmeViga("Analüüsilaud: pealkiri eeldab, et JetBrainsi andmetes üks tööriist tõusis ja üks langes")
    so = [(silt, v(n, tv.SO, "2018"), v(n, tv.SO, "2025"), "2018", "2025") for silt, n in
          (("VS Code", "VS Code kasutajad"), ("IntelliJ IDEA", "IntelliJ IDEA kasutajad"), ("Vim", "Vim kasutajad"),
           ("Visual Studio", "Visual Studio kasutajad"), ("Notepad++", "Notepad++ kasutajad"), ("Eclipse", "Eclipse kasutajad"),
           ("Sublime Text", "Sublime Text kasutajad"))]
    so.sort(key=lambda r: -(r[2] - r[1]))
    gh0, gh1 = v("Copilot kuukasutajatest agendifunktsioone kasutav osa", tv.GH, "2025"), v("Copilot kuukasutajatest agendifunktsioone kasutav osa", tv.GH, "2026")
    L = tv.allalaadimised()
    npm = []
    kuu = None
    for nimi in CLI:
        t = L.get(nimi)
        if not t or len(t["read"]) < 13:
            raise AndmeViga(f"sisu/cli-allalaadimised.csv: tööriistal {nimi} on vähem kui 13 kuud")
        kk, b = t["read"][-1]
        kuu = kuu or kk
        if kk != kuu:
            raise AndmeViga(f"sisu/cli-allalaadimised.csv: tööriistade viimane kuu erineb ({nimi} {kk})")
        a0 = dict(t["read"]).get(f"{int(kk[:4]) - 1}{kk[4:]}") or 0
        npm.append((nimi, a0 / 1e6, b / 1e6))
    npm.sort(key=lambda r: -(r[2] - r[1]))
    n_lopp = 10 * -(-max(max(a, b) for _, a, b in npm) // 10)
    kv = lambda k: f"{_kuu_nimi(k)[:3]} {k[:4]}"  # noqa: E731
    ryhm = lambda pk, read: f'<div class="mt-g"><p class="mt-h">{pk}</p>{"".join(read)}</div>'  # noqa: E731
    sisu = (ryhm("Kasutab tööl, % professionaalsetest arendajatest <small>JetBrains</small>",
                 [_hantel(n, a, b, 100, sa, sb) for n, a, b, sa, sb in jb])
            + ryhm("Kasutab agendifunktsioone, % Copiloti kuukasutajatest <small>GitHub</small>",
                   [_hantel("GitHub Copilot", gh0, gh1, 100, "2025", "2026")])
            + ryhm(f"Allalaadimised kuus, miljonit <small>npm</small>",
                   [_hantel(n, a, b, n_lopp, kv(f"{int(kuu[:4]) - 1}{kuu[4:]}"), kv(kuu), uhik="", k=1) for n, a, b in npm])
            + ryhm("Redaktori kasutajad, % vastajatest <small>Stack Overflow</small>",
                   [_hantel(n, a, b, 100, sa, sb) for n, a, b, sa, sb in so]))
    # Projekti juhis 23.12.2026: allikarea nimed on lingid. Lingid tulevad samadest andmeridadest, millest arvud.
    rd = lambda n, al, y, kg="": tv._v(U, n, al, y, kg)[1]  # noqa: E731
    lk = lambda *read: "; ".join(f'<a href="{e(u)}">{e(n)}</a>' for n, u in tv.allikalingid(U, *read))  # noqa: E731
    jb_read = [rd("Claude Code kasutus tööl", tv.JB, "2025"), rd("Claude Code kasutus tööl", tv.JB, "2026"), rd("Cursor kasutus tööl", tv.JBP, "2026")]
    gh_nimi = "Copilot kuukasutajatest agendifunktsioone kasutav osa"
    gh_read = [rd(gh_nimi, tv.GH, "2025"), rd(gh_nimi, tv.GH, "2026")]
    so_read = [rd("VS Code kasutajad", tv.SO, "2018"), rd("VS Code kasutajad", tv.SO, "2025")]
    npm_lingid = ", ".join(f'<a href="{e(L[n]["url"])}">{e(n)}</a>' for n in CLI)
    return paneel("l-muutus", 12, f"Tööriista {tous[0]} kasutajate osa tööl tõusis {pr(tous[1], 0)}%-lt {pr(tous[2], 0)}%-le, tööriista {lang[0]} oma langes {pr(lang[1], 0)}%-lt {pr(lang[2], 0)}%-le",
                  "JetBrains, GitHub, npm, Stack Overflow; maailm", f'<div class="mt">{sisu}</div>',
                  vastus="Iga rühm on ühest allikast ja oma skaalal; rühmi omavahel ei võrrelda. Rõngas: varem; värviline täpp: tõusis, must täpp: langes. "
                         "Allalaadimine ei ole kasutaja: arvu kasvatavad automaatsed uuendused ja testserverid.",
                  allikas=f'Allikad: {lk(*jb_read)} (JetBrains: 2025 ja mai–juuli 2026, 15 000+ vastajat, kaalutud; AI Pulse jaanuar 2026); '
                          f'{lk(*gh_read)}; npm registri allalaadimised ({npm_lingid}), laaditud {kp(L["Claude Code"]["laaditud"])}; '
                          f'{lk(*so_read)} (2026 jääb välja, sest küsimus muutus ja vastajaid oli umbes poole vähem). '
                          'Kõik andmed: <a href="too-toovahendid.html">Arendajad ja IT →</a>')


# ---------------------------------------------------------------- Võrdlus

def vordlus(A, vaated):
    """ELi riikide pingeread IT valdkonnas (Kadri 2.12.2026 10:54: „mulle meeldisid paljud euroopa riikide võrdluse visuaalid
    ranking osas … tahaks neid tagasi“). Andmed: sisu/el-jarjestus.csv (lae_el_jarjestus.py, Eurostat, kõik ELi riigid).
    Kadri 11:22: „see kus on need jooned näha eelmiste aastate tulemustega“: ainult aastate joontega pingeread (bump), täislaiuses.
    Ring 17 (kaart „Jah, kõik koos“ 2.12.2026): ühe aasta kasutuse protsendid (IT-spetsialistid tööl, inimesed) ja kohariba,
    mis kordas samas vaates olevaid kohti, on maas."""
    from lehed_ulevaade import PINGERIDA_KITSAS, el_jarjestus, kaart_ja_pingerida
    # IKT-spetsialistide osakaal hõivatutest: koha muutus aastate kaupa. Kadri 5.12.2026 22:29 („tee sama analüüsilaua ELi
    # pingeridadega“): vasakul kaart, paremal kitsam pingerida, avaneb esikümnega
    j = el_jarjestus("ikt-spetsialistid", min_aastaid=2, **PINGERIDA_KITSAS)
    if not j:
        raise AndmeViga("el-jarjestus.csv: ikt-spetsialistid puudub; käivita python3 sait/lae_el_jarjestus.py")
    g, k, aastad, tbl, uuendatud = j
    SE, SL = ikt_rida(A, "EE"), ikt_rida(A, EL)
    y1, y0 = aastad[-1], aastad[0]
    ikt = paneel("l-ikt-el", 12, f"IKT-spetsialistid: Eesti {k[y1]}. kohal ELis", f"koht aastate kaupa, {y0}–{y1}",
                 kaart_ja_pingerida("ikt-spetsialistid", g, y1, (0, 4, 5, 6, 7), "% hõivatutest",
                                    viide=SL[y1][0], viite_nimi=f"EL {pr(SL[y1][0])}%")
                 + f'<details><summary>Näita andmetabelit</summary><div>{tbl}</div></details>',
                 vastus=f"IKT-spetsialistid, % hõivatutest; 1. koht on suurim osakaal. {y1}: Eesti <b>{pr(SE[y1][0])}%</b>, EL {pr(SL[y1][0])}%; "
                        f"{koha_lause(k, aastad)} Klõpsa real, et see esile tõsta.",
                 allikas=f'Allikas: {a(IKT_URL, "Eurostat isoc_sks_itspt")}, uuendatud {kp(uuendatud)}. Sama tööjõu-uuring ja ametite loetelu kõigis riikides; '
                         "mitu riiki on märkinud aegrea katkestuse või hinnangu, seega väike kohamuutus ei ole kindel.")
    uld, uld_nav = _uldised_pingeread(A)
    sisu = ('<p class="ala-mrk">Kõrvuti on ainult sama küsimuse ja sama aasta numbrid kõigist ELi riikidest. Eesti kuulutusi ja maailma '
            'arendajate küsitlusi ei võrrelda, sest need mõõdavad eri asja.</p>'
            '<div class="lgrid">' + ikt + "</div>" + uld)
    return sisu, [("l-ikt-el", "IKT-spetsialistid")] + uld_nav


def _uldised_pingeread(A):
    """Kadri 2.12.2026 10:59 (kaart „IT ees, üldised all“): IT pingeridade all on eraldi plokina ettevõtete ja töötuse ELi
    pingeread. Need on samad Eurostati andmed mis lehtedel „Ettevõtted“ ja „Tööturg“."""
    from lehed_ulevaade import EB, PINGERIDA_KITSAS, el_jarjestus, kaart_ja_pingerida
    # ettevõtted ja töötus: koht aastate kaupa; vasakul kaart (Kadri 5.12.2026 22:29). Klassid on minu valik:
    # ettevõtted samad mis lehe „Ettevõtted“ kaardil, töötus 4, 6, 8 ja 10%
    joonega = []
    for pid, nid, pealk, mis, all, link_, piirid, uhik_silt in (
            ("l-ettevotted-el", EB, "Ettevõtted", "Tehisaru kasutavad ettevõtted, % vähemalt 10 hõivatuga ettevõtetest; 1. koht on suurim osakaal.",
             ("isoc_eb_ai", "https://ec.europa.eu/eurostat/databrowser/view/isoc_eb_ai/default/table"), '<a href="ettevotted.html">Ettevõtted →</a>',
             (0, 10, 20, 30, 40), "% ettevõtetest"),
            ("l-tootus-el", "tootuse-maar", "Töötus", "Töötuse määr, % tööjõust, 15–74-aastased; 1. koht on kõrgeim töötus. Järjestus ei ütle, kas põhjus on tehisaru.",
             ("une_rt_a", "https://ec.europa.eu/eurostat/databrowser/view/une_rt_a/default/table"), '<a href="too.html">Tööturg →</a>',
             (0, 4, 6, 8, 10), "% tööjõust")):
        j = el_jarjestus(nid, min_aastaid=2, **PINGERIDA_KITSAS)
        if not j:
            raise AndmeViga(f"el-jarjestus.csv: {nid} puudub; käivita python3 sait/lae_el_jarjestus.py")
        g, k, aastad, tbl, uuendatud = j
        y0, y1 = aastad[0], aastad[-1]
        pealkiri = f"{pealk}: Eesti ELis {k[y1]}. kõrgeim" if nid == "tootuse-maar" else f"{pealk}: Eesti {k[y1]}. kohal ELis"
        joonega.append(paneel(pid, 12, pealkiri, f"koht aastate kaupa, {y0}–{y1}",
                               kaart_ja_pingerida(nid, g, y1, piirid, uhik_silt, **_el_viide(A, nid, y1))
                               + f'<details><summary>Näita andmetabelit</summary><div>{tbl}</div></details>',
                               vastus=f"{mis} {koha_lause(k, aastad, 'Eesti koht kõrgeima töötuse järgi' if nid == 'tootuse-maar' else 'Eesti koht')} Klõpsa real, et see esile tõsta.",
                               allikas=f"Allikas: {a(all[1], 'Eurostat ' + all[0])}, uuendatud {kp(uuendatud)}. {link_}"))
    html = ('<p class="ala-mrk" id="l-uldised"><b>Kogu Eesti: ettevõtted ja töötus.</b> Samad ELi pingeread kogu Eesti kohta, mitte ainult IT kohta; '
            'need on ka teemalehtedel.</p><div class="lgrid">' + "".join(joonega) + "</div>")
    return html, [("l-uldised", "Ettevõtted ja töötus")]


def _el_viide(A, nid, aasta):
    """ELi keskmine kaardi legendile, kui see on andmetes olemas (ettevõtted: Eurostati EU27_2020). Töötusel seda siin pole."""
    from lehed_ulevaade import EB
    if nid != EB:
        return {}
    try:
        v = andmed.leia(A, EB, EL, aasta)["vaartus"]
    except AndmeViga:
        return {}
    return dict(viide=v, viite_nimi=f"ELi keskmine {pr(v)}%")


# ---------------------------------------------------------------- leht

def laud(A, vaade, vaated):
    from abi import taida
    from ettevotluslaud import vahetus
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
  <nav class="kylg" aria-label="Laua osad">{"".join(kyl)}
    <p class="kylg-alt">Andmed uuenevad iga päev. {link(vaated, "kuidas", "Kuidas lugeda")}</p></nav>
  <div class="laud-p">
    <h1>{taida(vaade["h1"], A)}</h1>
    {vahetus("analuusilaud.html")}
    <div class="laud-top"><p class="alam">Seis {kp(seis)}. Tööriistad: maailma number ja Eesti kuulutused on kõrvuti. ELi riikide pingeread on eraldi vaates.</p>
      <div class="lseg" role="group" aria-label="Vaade" hidden>{nupud}</div></div>
    {alad}
  </div>
</div>"""
