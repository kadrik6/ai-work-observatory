"""Ring 7 (Kadri 1.12.2026, oskuste katselehe valikud A3, B3, C1, D2, E1, F2): Eesti kuulutused maailma kõrval.

Kes loeb: töötaja tehisarule avatud kontori- või spetsialistiametis, arendaja, oma ettevõtte kaaluja.
Küsimus: mida tööandjad Eestis küsivad, kuidas see paistab maailma kõrval ja mida arendajad maailmas tegelikult kasutavad?
Pärast teab lugeja, kus Eesti kuulutused erinevad tehnoloogiafirmade omadest ja millised tööriistad on maailmas levinud.
Põhiline: Eesti enda arvud (CV.ee). Võrdlus on eraldi plokis „Võrdlus …“ (Kadri 30.11.2026: Eesti ees).

Paigutus (seire otsus, Kadri valis ainult visuaalid):
- Arendajad ja IT › „Mida Eesti kuulutused küsivad?“: plokk „Võrdlus maailmaga“ = A3 (oskuste vahe) ja B3 (agendi osad).
- Arendajad ja IT › uus jaotis „Mida arendajad maailmas kasutavad?“ = F2 (Stack Overflow 2026) ja D2 (kes Eestis nimetab).
- Samas ametis edasi › „Mis oskusi kuulutused küsivad?“: plokk „Võrdlus teiste riikidega“ = E1 (Indeed Hiring Lab).
- Samas ametis edasi › Üksikasjad: C1 (Anthropicu intervjuuuuring, ülesannete ümberjagunemine).

Andmed: sisu/hn-who-is-hiring.json, sisu/so-2026-ai-tooriistad.json, sisu/anthropic-working-with-ai.json (kuupäevaga
käsitsi failid), sisu/indeed-ai-osakaal.csv (lae_indeed.py, iga päev), sisu/logod.json (Simple Icons, CC0) ja
ai-tookuulutused.json (koguja võtmed „oskused“, „it_toovahendid“, „maailma_tooriistad“).
"""
import json
from pathlib import Path

import lae_indeed
from andmekiht import AndmeViga
from komponendid import allikarida, e, kp, kuu_om, muutus, pr

SISU = Path(__file__).resolve().parent / "sisu"
NB = " "
IT = "Infotehnoloogia"

# A3: samad oskused mõlemal pool (koguja nimi → lühike nimi joonisel). Jira ja Agile jäävad välja: HN-i lühipostitused
# ei nimeta töökorraldust peaaegu kunagi, see vahe tuleb kuulutuse vormist.
OSKUSED = [("Tehisaru", "Tehisaru"), ("Pilveteenused (AWS, Azure, GCP)", "Pilveteenused"), ("SQL", "SQL"),
           ("Python", "Python"), ("JavaScript/TypeScript", "JavaScript/TypeScript"), ("Docker/Kubernetes", "Docker/Kubernetes"),
           ("Git", "Git"), ("Linux", "Linux")]
# B3: mõisted, nende tähendus ja määratluse allikas. Koguja märk → (nimi, lühitähendus, selgitus, allikas).
MOISTED = [
    ("LLM", "LLM", "suur keelemudel", "Mudel, mis on õppinud suurest tekstihulgast ja loob vastuse sõna haaval. Ettevõtte enda andmeid ta ise ei tea.",
     ("Brown jt 2020", "https://arxiv.org/abs/2005.14165")),
    ("RAG", "RAG", "mudel ja otsing", "Enne vastamist otsib süsteem asjakohased lõigud ettevõtte dokumentidest ja annab need mudelile kaasa.",
     ("Lewis jt 2020", "https://arxiv.org/abs/2005.11401")),
    ("MCP", "MCP", "ühendusstandard", "Avatud protokoll, millega mudel saab ühe ühtse liidese kaudu kasutada tööriistu ja andmeallikaid.",
     ("Anthropic, 25.11.2024", "https://www.anthropic.com/news/model-context-protocol")),
    ("AI-agendid", "AI-agent", "mudel ja tööriistad", "Süsteem, kus mudel ise otsustab, milliseid samme ja tööriistu kasutada, ning teeb need sammud.",
     ("Anthropic, 19.12.2024", "https://www.anthropic.com/research/building-effective-agents")),
]
SKILLS = ("Skills", "salvestatud oskus", "Kaust, kus on juhised, skriptid ja failid ühe töö tegemiseks; agent loeb need sisse siis, kui tööd vaja on.",
          ("Anthropic, 16.10.2025", "https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills"))
# F2: Stack Overflow nimi → koguja nimi (None = Eesti kuulutustes ei loendata) ja logo.
SO_EE = {"Anthropic": "Anthropic (Claude)", "OpenAI": "OpenAI (ChatGPT)", "Google AI": "Google (Gemini)", "Microsoft": None,
         "Terminal Use": None, "Llama Stack": None, "Prefect": None, "Datadog LLM": "Datadog", "Memary": None,
         "Graphiti": None, "Supermemory": None}
LOGO = {"Anthropic": "anthropic", "Anthropic (Claude)": "anthropic", "Google AI": "googlegemini", "Google (Gemini)": "googlegemini",
        "DeepSeek": "deepseek", "Claude Code": "claude", "GitHub Copilot": "githubcopilot", "Cursor": "cursor",
        "LangChain": "langchain", "LangGraph": "langgraph", "Llama Stack": "meta", "Meta (Llama)": "meta", "Make": "make",
        "n8n": "n8n", "Zapier": "zapier", "Temporal": "temporal", "Sentry": "sentry", "MLflow": "mlflow",
        "Datadog LLM": "datadog", "Datadog": "datadog", "Replit": "replit", "v0": "v0", "Mistral": "mistralai",
        "Qdrant": "qdrant", "Milvus": "milvus", "CrewAI": "crewai"}
F2_NAHA = 2  # mitu rühma on kohe näha; ülejäänud klõpsu taga
RIIK = {"AU": "Austraalia", "CA": "Kanada", "DE": "Saksamaa", "FR": "Prantsusmaa", "GB": "Ühendkuningriik",
        "IE": "Iirimaa", "IT": "Itaalia", "NL": "Holland", "US": "USA"}
RIIK_SEES = {"DE": "Saksamaal", "US": "USA-s", "GB": "Ühendkuningriigis", "CA": "Kanadas", "IE": "Iirimaal",
             "AU": "Austraalias", "FR": "Prantsusmaal", "IT": "Itaalias", "NL": "Hollandis"}


# Kuvatav rühmanimi (keeletoimetus 20.12.2026): andmefailides ja kogujas jääb võti samaks, sest koguja ja küsitluse
# väljavõte seotakse rühma nime järgi.
RYHMA_NIMI = {"No-code ja AI-ehitajad": "Koodivabad ja tehisaruga ehitajad"}


def _arvt(n):
    # neljakohalist arvu tekstis ei liigendata (R36, sama mis eresidendid._arvt)
    return f"{n:,.0f}".replace(",", NB) if abs(n) >= 10000 else f"{n:.0f}"


def _loe(nimi):
    return json.loads((SISU / nimi).read_text(encoding="utf-8"))


def _tooandja(n):
    return f"{n} tööandja{'' if n == 1 else 't'}"


# ------------------------------------------------------------------ andmed

def hn():
    H = _loe("hn-who-is-hiring.json")
    n = H["tooandjaid"]
    if n < 100 or any(not 0 <= v <= n for v in [*H["oskused"].values(), *H["susteemid"].values()]):
        raise AndmeViga("hn-who-is-hiring.json: tööandjate arvud ei klapi")
    for k, _ in OSKUSED:
        if k not in H["oskused"]:
            raise AndmeViga(f"hn-who-is-hiring.json: oskus {k} puudub")
    return H


def so():
    S = _loe("so-2026-ai-tooriistad.json")
    for g in S["ryhmad"]:
        vv = [v for _, v in g["top"]]
        if len(vv) != 5 or vv != sorted(vv, reverse=True) or not all(0 < v <= 100 for v in vv) or g["n"] < 500:
            raise AndmeViga(f"so-2026-ai-tooriistad.json: rühm {g['ryhm']} ei ole viis kahanevat protsenti")
    return S


def uuring():
    U = _loe("anthropic-working-with-ai.json")
    if sum(r["enne"] for r in U["read"]) != U["muutusi"] or sum(r["nyyd"] for r in U["read"]) != U["muutusi"]:
        raise AndmeViga("anthropic-working-with-ai.json: joonise mõlema poole summa peab olema muutuste arv")
    return U


def indeed():
    rr = lae_indeed.loe()
    if {r["riik"] for r in rr} != set(RIIK):
        raise AndmeViga("indeed-ai-osakaal.csv: riikide loend ei klapi")
    return [{**r, "osakaal": float(r["osakaal"]), "aasta_varem": float(r["aasta_varem"]) if r["aasta_varem"] else None} for r in rr]


def logod():
    return _loe("logod.json")["logod"]


def ee_it(A):
    """CV.ee Infotehnoloogia: nimega tööandjad, kelle kuulutuse teksti saab lugeda, ja mitu neist nimetab oskust."""
    O = (A or {}).get("ai_kuulutused", {}).get("oskused")
    if not O:
        return None
    f = next((v for v in O.get("valdkonniti", []) if v["nimi"] == IT), None)
    if not f or not f["tooandjaid"]:
        return None
    osk = {r["nimi"]: r["tooandjaid"] for r in f["oskused"]}
    if any(osk.get(k, 0) > f["tooandjaid"] for k, _ in OSKUSED):
        raise AndmeViga("ai-tookuulutused.json: IT-valdkonnas nimetab oskust rohkem tööandjaid, kui neid on")
    return {"n": f["tooandjaid"], "kuulutusi": f["loetavaid"], "osk": osk, "kuupaev": O["kuupaev"]}


def ee_moisted(A):
    """B3: mitu nimega tööandjat nimetab mõistet IT-kuulutuses, mille teksti saab lugeda (kuulutuste loendist)."""
    T = (A or {}).get("ai_kuulutused", {}).get("it_toovahendid")
    if not T or not T.get("it_loetavate_tooandjaid"):
        return None
    n = T["it_loetavate_tooandjaid"]
    firmad = {m: set() for m, *_ in MOISTED}
    for k in T.get("kuulutused", []):
        if not k.get("loetav"):
            continue
        for m in k.get("margid", []):
            if m in firmad and k.get("tooandja"):
                firmad[m].add(k["tooandja"])
    return {"n": n, "arv": {m: len(v) for m, v in firmad.items()}, "kuupaev": T["kuupaev"]}


def ee_tooriistad(A):
    """D2 ja F2: koguja võti „maailma_tooriistad“ (alates 2.12.2026). Tööandjad, kes on nime kunagi nimetanud."""
    M = (A or {}).get("ai_kuulutused", {}).get("maailma_tooriistad")
    if not M:
        return None
    kokku = {t["nimi"]: t["tooandjaid_kokku"] for g in M["ryhmad"] for t in g["tooriistad"]}
    for nimi, firmad in M["nahtud"].items():
        if kokku.get(nimi) != len(firmad):
            raise AndmeViga(f"maailma_tooriistad: {nimi} tööandjate arv ja nimekiri ei klapi")
    kes = {}
    for nimi, firmad in M["nahtud"].items():
        for f in firmad:
            kes.setdefault(f, []).append(nimi)
    jarjekord = [t["nimi"] for g in M["ryhmad"] for t in g["tooriistad"]]
    read = sorted(((f, sorted(tt, key=jarjekord.index)) for f, tt in kes.items()), key=lambda x: (-len(x[1]), x[0].lower()))
    return {"algus": M["algus"], "kuupaev": M["kuupaev"], "kokku": kokku, "read": read,
            "loetavate_tooandjaid": M["loetavate_tooandjaid"], "ryhmad": M["ryhmad"]}


# ------------------------------------------------------------------ joonised

def _logo(nimi, L):
    x = L.get(LOGO.get(nimi, ""))
    if not x:
        return ""
    h = x.get("hex", "666666")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    fg = "#111" if 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] > 0.4 else "#fff"
    return (f'<span class="om-logo" style="background:#{h}" aria-hidden="true"><svg viewBox="0 0 24 24">'
            f'<path fill="{fg}" d="{e(x["d"])}"/></svg></span>')


def _punktid(read, lopp, samm, uhik="%", k=0, legend=None):
    """Kaks punkti ühel teljel. read: [(silt, a, b, tekst, fookus)], a = rõhutatud (täidetud), b = võrdlus (õõnes) või None."""
    pos = lambda x: min(x, lopp) / lopp * 100  # noqa: E731
    out = ['<div class="ribad hantlid om-p" aria-hidden="true">']
    for silt, a, b, tekst, fookus in read:
        hant = ""
        if b is not None:
            x0, x1 = sorted((pos(a), pos(b)))
            hant = f'<span class="hant" style="left:{x0:.2f}%;width:{x1 - x0:.2f}%"></span><span class="tapp om-b" style="left:{pos(b):.2f}%"></span>'
        out.append(f'<div class="rida{" fookus" if fookus else ""}"><span class="n">{e(silt)}</span><span class="rada">{hant}'
                   f'<span class="tapp om-a" style="left:{pos(a):.2f}%"></span></span><span class="v">{e(tekst)}</span></div>')
    tick, x = [], 0
    while x <= lopp + 1e-9:
        tick.append(f'<span style="left:{x / lopp * 100:.2f}%">{pr(x, k)}</span>')
        x += samm
    out.append(f'<div class="telg"><span></span><span class="rada">{"".join(tick)}</span><span>{e(uhik)}</span></div></div>')
    if legend:
        out.append(f'<p class="om-leg"><span><i class="om-a"></i>{e(legend[0])}</span><span><i class="om-b"></i>{e(legend[1])}</span></p>')
    return "".join(out)


def _paaribad(read, lopp):
    """C1: kaks tulpa rea kohta (enne hall, nüüd värviline). read: [(silt, enne, nüüd, tekst)]."""
    out = ['<div class="ribad om-paar" aria-hidden="true">']
    for silt, a, b, tekst in read:
        out.append(f'<div class="rida"><span class="n">{e(silt)}</span><span class="rada">'
                   f'<span class="tulp om-enne" style="width:{a / lopp * 100:.2f}%"></span>'
                   f'<span class="tulp om-nyyd" style="width:{b / lopp * 100:.2f}%"></span></span><span class="v">{e(tekst)}</span></div>')
    out.append("</div>")
    return "".join(out)


def _samm(m):
    return 5 if m <= 25 else (10 if m <= 60 else 20)


# ------------------------------------------------------------------ A3 + B3: võrdlus HN-iga

def _a3(E, H):
    N = H["tooandjaid"]
    read = []
    for k, nimi in OSKUSED:
        a, b = E["osk"].get(k, 0) / E["n"] * 100, H["oskused"][k] / N * 100
        read.append((nimi, a, b))
    read.sort(key=lambda r: -(r[1] - r[2]))
    suurim = max(abs(a - b) for _, a, b in read)
    piir = -(-suurim // 10) * 10
    rr = [(nimi, f"Eesti {pr(a, 0)}%, HN {pr(b, 0)}%", round(a - b), f"{'+' if round(a - b) > 0 else ''}{pr(round(a - b), 0)}")
          for nimi, a, b in read]
    pluss, miinus = read[0], read[-1]
    ai = next(r for r in read if r[0] == "Tehisaru")
    if pr(ai[1], 0) == pr(ai[2], 0):
        ai_l = f"tehisaru mainib mõlemal pool {pr(ai[1], 0)}% tööandjatest"
    else:
        ai_l = f"tehisaru mainib Eestis {pr(ai[1], 0)}% ja HN-is {pr(ai[2], 0)}% tööandjatest"
    pealkiri = (f"Eesti IT-kuulutused nimetavad sagedamini {_oskus(pluss[0])}, HN-i postitused {_oskus(miinus[0])}; {ai_l}")
    kirjeldus = "; ".join(f"{n}: Eesti {pr(a, 0)}%, HN {pr(b, 0)}%" for n, a, b in read)
    return pealkiri, muutus(rr, -piir, piir, 10, "pp"), kirjeldus


def _oskus(nimi):
    return {"Pilveteenused": "pilveteenuseid", "Tehisaru": "tehisaru", "JavaScript/TypeScript": "JavaScripti ja TypeScripti",
            "Docker/Kubernetes": "Dockerit ja Kubernetest", "Git": "Giti", "Linux": "Linuxit", "Python": "Pythonit",
            "SQL": "SQL-i"}.get(nimi, nimi)


def _b3(M, H):
    N = H["tooandjaid"]
    read = [(nimi, M["arv"][m] / M["n"] * 100, H["susteemid"][m] / N * 100) for m, nimi, *_ in MOISTED]
    mx = max(max(a, b) for _, a, b in read)
    samm = _samm(mx)
    lopp = -(-mx // samm) * samm
    joonis = _punktid([(n, a, b, f"{pr(a, 0)}% / {pr(b, 0)}%", False) for n, a, b in read], lopp, samm,
                      legend=(f"Eesti, {M['n']} tööandjat", f"HN, {N} tööandjat"))
    ag = next(r for r in read if r[0] == "AI-agent")
    pealkiri = (f"AI-agente nimetab Eestis {pr(ag[1], 0)}% ja HN-is {pr(ag[2], 0)}% tööandjatest")
    sona = "".join(f'<li><b>{e(n)}</b> ({e(m)}): {e(p)} <span class="om-src">Määratlus: <a href="{e(u)}">{e(s)}</a></span></li>'
                   for _, n, m, p, (s, u) in MOISTED)
    sk = SKILLS
    sona += (f'<li><b>{sk[0]}</b> ({e(sk[1])}): {e(sk[2])} <span class="om-src">Määratlus: <a href="{e(sk[3][1])}">{e(sk[3][0])}</a>. '
             f'Seda ei loendata, sest sõna „skills“ on kuulutustes tavaline.</span></li>')
    kirjeldus = "; ".join(f"{n}: Eesti {pr(a, 0)}%, HN {pr(b, 0)}%" for n, a, b in read)
    return pealkiri, joonis, sona, kirjeldus


def vordlus_hn(A):
    """Plokk „Võrdlus maailmaga“ lehe „Arendajad ja IT“ Eesti kuulutuste jaotise lõpus. Tühi, kui Eesti andmeid pole."""
    E, M = ee_it(A), ee_moisted(A)
    if not E or not M:
        return ""
    H = hn()
    N = H["tooandjaid"]
    p_a, j_a, k_a = _a3(E, H)
    p_b, j_b, sona, k_b = _b3(M, H)
    return f"""
  <details class="ev-vrd om-vrd" id="kuulutused-vrd"><summary>Võrdlus maailmaga: Hacker Newsi tööpakkumiste lõim, {kp(H["kuu"])}</summary>
    <p class="ps">Hacker Newsi „Who is hiring?“ on peamiselt USA ja kaugtöö tehnoloogiafirmade tööpakkumiste lõim, mitte kogu maailma tööturg. Ühik on mõlemal pool tööandja: lõimes on {N} tööandja postitust, Eestis {E["n"]} nimega tööandjat, kelle IT-kuulutuse teksti saab lugeda ({kp(E["kuupaev"])}). Mõlemal pool on loendatud samade märksõnareeglitega.</p>
    <h3 class="gt">{e(p_a)}</h3>
    <p class="gs">Eesti osa miinus HN-i osa, protsendipunktides. Rea all on mõlemad osad.</p>
    {j_a}
    <p class="peidus">{e(k_a)}.</p>
    <h3 class="gt">{e(p_b)}</h3>
    <p class="gs">Mitu protsenti tööandjatest nimetab mõistet. Täidetud punkt on Eesti, õõnes HN.</p>
    {j_b}
    <p class="peidus">{e(k_b)}.</p>
    <details class="ev-uks om-sona"><summary>Mida need sõnad tähendavad</summary><ul>{sona}</ul>
      <p class="ps">Kolm määratlust viiest on Anthropicult, kelle tooted neid kasutavad; MCP ja Skills on Anthropicu algatatud avatud standardid.</p></details>
    <ul class="kmt-piir">
      <li><b>Eestis on tööandjaid vähe.</b> Kui tööandjaid on {E["n"]}, muudab üks firma osa umbes {pr(100 / E["n"], 0)} protsendipunkti võrra.</li>
      <li><b>Postituse vorm on erinev.</b> HN-i postitused on lühikesed ja nimetavad tehnoloogiaid; Eesti kuulutused on pikad töökuulutused. Seepärast ei ole siin töökorralduse sõnu (Jira, Agile): Eesti kuulutustes on neid palju, HN-i postitustes peaaegu mitte kunagi.</li>
      <li><b>Kaks eri aega.</b> HN-i lõim on {kuu_om(H["kuu"])} kohta, Eesti arvud on ühe päeva ({kp(E["kuupaev"])}) kuulutustest.</li>
      <li><b>HN-i loendus on tehtud üks kord.</b> {e(H["valja_jaetud"])} Postituste teksti seire ei hoia, ainult loendust.</li>
    </ul>
    {allikarida([("Hacker News, „Ask HN: Who is hiring?“", H["url"], f"{kp(H['kuu'])}, loetud {kp(H['loetud'])}"), ("CV.ee, valdkond Infotehnoloogia", "https://www.cv.ee/et/search", kp(E["kuupaev"]))])}
  </details>"""


# ------------------------------------------------------------------ F2 + D2: maailma pingerida ja Eesti tööandjad

def sec_maailm(A):
    """Uus jaotis lehel „Arendajad ja IT“: Stack Overflow 2026 rühmade viis esimest ja Eesti tööandjate arv kõrval."""
    S, L, T = so(), logod(), ee_tooriistad(A)
    G = S["ryhmad"]

    def ee_l(t):
        k = SO_EE.get(t, t)
        if k is None or T is None:
            return '<span class="om-ee om-ei">ei loendata</span>' if k is None else ""
        v = T["kokku"].get(k)
        if v is None:
            raise AndmeViga(f"maailma_tooriistad: {k} puudub koguja väljundist")
        return f'<span class="om-ee{" om-null" if not v else ""}">{_tooandja(v)}</span>'

    def ryhm(g):
        read = "".join(f'<li><span class="om-nr">{i}.</span><span class="om-t">{_logo(t, L)}<span>{e(t)}</span></span>'
                       f'<span class="om-pc">{pr(v)}%</span>{ee_l(t)}</li>' for i, (t, v) in enumerate(g["top"], 1))
        return (f'<div class="om-ryhm"><h3>{e(RYHMA_NIMI.get(g["ryhm"], g["ryhm"]))} <span>n = {_arvt(g["n"])}</span></h3>'
                f'<ol class="om-loend{" om-ilma" if T is None else ""}">{read}</ol></div>')

    m, k = G[0], G[1]
    pealkiri = (f"Enim {e(_om(m['top'][0][0]))} ja {e(_om(m['top'][1][0]))} mudeleid ning "
                f"koodiagentidest {e(_part(k['top'][0][0]))}")
    ee_alam = (f" Paremal on nende Eesti nimega tööandjate arv, kelle kuulutus on tööriista nimetanud alates {kp(T['algus'])} (CV.ee, "
               f"loetava tekstiga kuulutused; seis {kp(T['kuupaev'])})." if T else "")
    veel = "".join(ryhm(g) for g in G[F2_NAHA:])
    puudub = f" {e(S['puudub'])}" if S.get("puudub") else ""
    return f"""
<section class="jaotis" id="maailm-tooriistad" aria-labelledby="h-maailm-tooriistad">
  <header><h2 id="h-maailm-tooriistad">{_kys("Mida arendajad maailmas kasutavad?", pealkiri)}</h2>
  <p class="alam">Stack Overflow Developer Survey 2026: iga tööriistarühma viis esimest. Protsent on osa neist, kes selle rühma küsimusele vastasid (n rühma juures), seega võrreldakse ainult rühma sees.{ee_alam}</p></header>
  <div class="om-ryhmad">{"".join(ryhm(g) for g in G[:F2_NAHA])}</div>
  <details class="ev-uks om-veel"><summary>Näita ülejäänud {len(G) - F2_NAHA} rühma</summary><div class="om-ryhmad">{veel}</div></details>
  {_d2(T, L)}
  <ul class="kmt-piir">
    <li><b>Vastajad osalesid omal soovil.</b> Vastasid Stack Overflow’ kasutajad, kes tahtsid vastata ({e(S["valim"].split(";")[0])}). See on suurim avalik arendajaküsitlus, aga mitte kõigi arendajate juhuvalim.</li>
    <li><b>Alus on teine kui tahvlil.</b> Tahvli rida „Milline tööriist on tööl kõige levinum?“ tuleb JetBrainsi küsitlusest, kus alus on kõik vastajad. Siin on alus ainult rühma küsimusele vastanud, seepärast on protsendid suuremad.</li>
    <li><b>Kasutus ei ole nõudlus.</b> Kuulutustes nimetatakse tööriistu harva, seepärast ei saa kuulutustest pingerida teha.{puudub}</li>
    <li><b>Kes selle koostas.</b> Selle jaotise ehitas Claude, mis on Anthropicu mudel. Numbrid on võetud Stack Overflow’ tabelitest muutmata kujul.</li>
  </ul>
  {allikarida([("Stack Overflow Developer Survey 2026, tehisaru tööriistad", S["url"], f"loetud {kp(S['loetud'])}"), ("mudelipakkujad", S["url_mudelid"], "sama küsitluse tehnoloogiate leht"), ("vastajad ja küsitluse aeg", S["url_metoodika"], "metoodika")] + ([("CV.ee avalik otsing", "https://www.cv.ee/et/search", f"alates {kp(T['algus'])}")] if T else []) + [("logod: Simple Icons", "https://simpleicons.org", "CC0; kaubamärgid kuuluvad omanikele")])}
</section>"""


def _om(nimi):
    return {"Anthropic": "Anthropicu", "OpenAI": "OpenAI", "Google AI": "Google’i", "Microsoft": "Microsofti", "DeepSeek": "DeepSeeki"}.get(nimi, nimi)


def _part(nimi):
    return {"Claude Code": "Claude Code’i", "GitHub Copilot": "GitHub Copilotit", "OpenAI Codex": "OpenAI Codexit",
            "Cursor": "Cursorit"}.get(nimi, nimi)


def _kys(k, v):
    import teemamall as tm
    return tm.kys(k, v)


def _d2(T, L):
    if not T:
        return ""
    read = T["read"]
    if not read:
        return (f'<h3 class="om-h3">Kes Eestis neid tööriistu nimetab?</h3><p class="ps">Alates {kp(T["algus"])} ei ole ükski nimega '
                f'tööandja maailma pingerea tööriista CV.ee kuulutuses nimetanud.</p>')
    esimene = read[0]
    rr = "".join(f'<div class="om-kes"><b>{e(f)}</b><span class="om-pc">{len(tt)}</span><span class="om-chips">'
                 + "".join(f'<span class="om-chip">{_logo(t, L)}{e(t)}</span>' for t in tt) + "</span></div>" for f, tt in read)
    lisa = (f"; neist {e(esimene[0])} üksi nimetab {len(esimene[1])} tööriista" if len(read) > 1 and len(esimene[1]) >= 2 * len(read[1][1]) else "")
    return f"""
  <h3 class="om-h3">Kes Eestis neid tööriistu nimetab? Alates {kp(T["algus"])} on seda teinud {_tooandja(len(read))}{lisa}</h3>
  <p class="gs">Rida on tööandja, number näitab, mitu jälgitud tööriista tema kuulutused on nimetanud. Arvesse lähevad kõik loetava tekstiga CV.ee kuulutused; viimasel päeval oli selliste kuulutustega nimega tööandjaid {_arvt(T["loetavate_tooandjaid"])}. Märksõnad on käsitsi kontrollimata.</p>
  <div class="om-kesloend">{rr}</div>"""


# ------------------------------------------------------------------ E1: Indeed

def vordlus_riigid(A):
    """Plokk „Võrdlus teiste riikidega“ lehe „Samas ametis edasi“ oskuste jaotise lõpus."""
    O = (A or {}).get("ai_kuulutused", {}).get("oskused")
    if not O:
        return ""
    ai = next((r for r in O["oskused"] if r["nimi"] == "Tehisaru"), None)
    if not ai or not O["loetavaid"]:
        return ""
    ee = ai["kuulutusi"] / O["loetavaid"] * 100
    I = sorted(indeed(), key=lambda r: -r["osakaal"])
    paev = max(r["kuupaev"] for r in I)
    mx = max(max(r["osakaal"], r["aasta_varem"] or 0) for r in I)
    lopp = -(-mx // 5) * 5
    read = [(f"Eesti (CV.ee)", ee, None, f"{pr(ee)}%", True)]
    read += [(RIIK[r["riik"]], r["osakaal"], r["aasta_varem"],
              f"{pr(r['aasta_varem'])} → {pr(r['osakaal'])}%" if r["aasta_varem"] is not None else f"{pr(r['osakaal'])}%", False) for r in I]
    lahim = min(I, key=lambda r: abs(r["osakaal"] - ee))
    kasv = all(r["aasta_varem"] is not None and r["osakaal"] > r["aasta_varem"] for r in I)
    pealkiri = (f"Teistes riikides mainib tehisaru Indeedi andmetel {pr(I[-1]['osakaal'])}–{pr(I[0]['osakaal'])}% kuulutustest; "
                + (f"Eestis on osa umbes sama suur kui {RIIK_SEES[lahim['riik']]}" if abs(lahim["osakaal"] - ee) < 0.5 else f"Eestile lähim on {RIIK[lahim['riik']]}") + ("; aastaga on osa kasvanud kõigis üheksas riigis" if kasv else ""))
    kirjeldus = "; ".join(f"{n} {t}" for n, _, _, t, _ in read)
    return f"""
  <details class="ev-vrd om-vrd" id="oskused-vrd"><summary>Võrdlus teiste riikidega: tehisaru osa kõigist kuulutustest</summary>
    <h3 class="gt">{e(pealkiri)}</h3>
    <p class="gs">% kuulutustest, mis mainivad tehisaru. Teised riigid: Indeed, {kp(paev)}, seitsme päeva keskmine; õõnes punkt on sama päev aasta varem. Eesti: CV.ee, {kp(O["kuupaev"])}, loetava tekstiga kuulutused.</p>
    {_punktid(read, lopp, 5, k=0, legend=(f"{kp(paev)} (Eesti {kp(O['kuupaev'])})", "aasta varem"))}
    <p class="peidus">{e(kirjeldus)}.</p>
    <ul class="kmt-piir">
      <li><b>Ligikaudne võrdlus.</b> Märksõnade nimekiri ja portaal on erinevad (Indeed ja CV.ee). Indeed loendab muu hulgas sõnu „Machine Learning“ ja „Data Science“.</li>
      <li><b>Eesti rida algas {kp(loenduse_algus(O))}.</b> Aasta varasemat punkti Eesti kohta ei ole. CV.ee pildina avaldatud kuulutused jäävad välja, Indeed loendab kõiki oma kuulutusi.</li>
      {_jarsk(I)}
    </ul>
    {allikarida([("Indeed Hiring Lab, AI Tracker", lae_indeed.LEHT, f"CC BY 4.0, seis {kp(paev)}"), ("CV.ee avalik otsing", "https://www.cv.ee/et/search", kp(O["kuupaev"]))])}
  </details>"""


def _jarsk(I):
    """Hoiatus riigi kohta, kelle osa on aastaga vähemalt kahekordistunud (arvutatud andmetest, et tekst ei vananeks)."""
    rr = [r for r in I if r["aasta_varem"]]
    if not rr:
        return ""
    r = max(rr, key=lambda r: r["osakaal"] / r["aasta_varem"])
    if r["osakaal"] < 2 * r["aasta_varem"]:
        return ""
    kord = r["osakaal"] / r["aasta_varem"]
    korda = pr(kord, 1).removesuffix(",0")
    return (f'<li><b>Kõige järsem tõus: {e(RIIK[r["riik"]])}.</b> Osa on aastaga umbes {korda} korda suurem. '
            "Seire põhjust ei kontrollinud.</li>")


def loenduse_algus(O):
    from kasvavad import loenduse_algus as la
    return la(O)


# ------------------------------------------------------------------ C1: Anthropicu uuring

def sec_umberjaotus():
    U = uuring()
    r0, rr = U["read"][0], U["read"][1:]
    kasv = max(rr, key=lambda r: r["nyyd"] - r["enne"])
    lopp = -(-max(max(r["enne"], r["nyyd"]) for r in U["read"]) // 10) * 10
    read = [("Mitte keegi: uus töö / automatiseeritud", r0["enne"], r0["nyyd"], f"{r0['enne']} / {r0['nyyd']}")]
    read += [(r["roll"], r["enne"], r["nyyd"], f"{r['enne']} → {r['nyyd']}") for r in rr]
    kirjeldus = "; ".join(f"{s}: enne {a}, nüüd {b}" for s, a, b, _ in read)
    return f"""
<section class="jaotis" id="umberjaotus" aria-labelledby="h-umberjaotus">
  <header><h2 id="h-umberjaotus">{_kys("Kuidas ülesanded tehisaruga ümber jagunevad?", f"Intervjuudes kirjeldati rohkem uusi ülesandeid ({r0['enne']}) kui täielikult automatiseeritud ülesandeid ({r0['nyyd']})")}</h2>
  <p class="alam">Uuring, mitte statistika. Anthropic tegi {U["intervjuusid"]} intervjuud {U["ettevotteid"]} oma ärikliendiga ja märkis üles iga kirjelduse, kus ülesande tegija muutus ({U["muutusi"]} muutust). Kõige rohkem tuli ülesandeid juurde rühmale „{e(kasv["roll"].lower())}“.</p></header>
  <p class="om-leg"><span><i class="om-enne"></i>enne tehisaru: kes ülesannet tegi</span><span><i class="om-nyyd"></i>nüüd: kes teeb</span></p>
  {_paaribad(read, lopp)}
  <p class="peidus">{e(kirjeldus)}.</p>
  <p class="gs">Esimene rida: vasakul ülesanded, mida enne polnud (uus töö); paremal ülesanded, mida enam keegi ei tee (automatiseeritud).</p>
  <ul class="kmt-piir">
    <li><b>Ei ole esinduslik.</b> Autorid ütlevad ise, et ettevõtted valiti mitmekesisuse järgi, mitte juhuvalimiga, ja et see on kvalitatiivne uuring. Kõik on USA ettevõtted.</li>
    <li><b>Uuring loendab kirjeldatud muutusi, mitte töökohti ega töötunde.</b> Üks muutus on üks intervjuus kirjeldatud ülesanne.</li>
    <li><b>Kõik ettevõtted on uuringu tegija Anthropicu kliendid.</b> Eesti kohta sarnast andmestikku ei ole.</li>
    <li><b>Joonis näitab ainult summasid.</b> Kust kuhu ülesanne liikus, ei anna avaldatud tekst arvudena. Arvud on joonise siltidelt.</li>
  </ul>
  {allikarida([(f"Anthropic, {U['pealkiri']}", U["url"], f"{kp(U['avaldatud'])}, joonis „{U['joonis']}“")])}
</section>"""
