"""Töö › Arendajate tööriistad (Kadri 27.11.2026): kuidas IT-arendajate töövahendid muutuvad.

Kes loeb: inimene, kes töötab IT-s, otsib pärast koondamist uut tööd või õpib ümber.
Küsimus: mis arendajate töövahendites kasvab ja mis taandub, mis oli enne ja mis on nüüd?
Pärast teab lugeja, et agendid on tööl tavaline vahend, et tehisaru koodi kontrollitakse, ja näeb, kui kindlad need numbrid on.
Põhiline (Kadri 28.11.2026, ettepanekud O1–O6): vastustahvel, kolm ajajärku, agendid, töö sisu, staaž, redaktorite muutus.
Valikuline: AI üldine kasutus, käsurea allalaadimised (ei ole kasutajad), keelemudelite pakkujad, lokaalsed mudelid, mida me ei tea.

Andmed: sisu/it-toovahendid.csv (uurimislõim 27.–28.11.2026, iga rida koos lingi, perioodi ja võrreldavusega) ja
sisu/cli-allalaadimised.csv (npm ja PyPI täis kuud). Eri allikaid ühte aegritta ei liideta: iga graafik on ühest allikast.
"""
import csv
from pathlib import Path

import oskused_maailm
from andmekiht import AndmeViga
from komponendid import allikarida, e, kp, kuus, lihtribad, muutus, pr, tabel

SISU = Path(__file__).resolve().parent / "sisu"
NPM_API = "https://api.npmjs.org/downloads/range/{alg}:{lopp}/{pakett}"


def _loe(nimi):
    with open(SISU / nimi, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def uuring():
    """Read failist sisu/it-toovahendid.csv. Rida ilma lingi või allikata kukutab ehituse."""
    out = _loe("it-toovahendid.csv")
    for r in out:
        if not r["url"].startswith("https://") or not r["allikas"]:
            raise AndmeViga(f"sisu/it-toovahendid.csv: real „{r['naitaja']}“ puudub allikas või link")
    return out


def _read(U, naitaja, allikas=None):
    return [r for r in U if r["naitaja"] == naitaja and (allikas is None or r["allikas"] == allikas) and r["vaartus_protsent"]]


def allalaadimised():
    """{nimi: {"read": [(kuu, arv)], "url", "register", "laaditud"}}; ainult täis kuud."""
    out = {}
    for r in _loe("cli-allalaadimised.csv"):
        t = out.setdefault(r["nimi"], {"read": [], "url": r["url"], "register": r["register"], "laaditud": r["laaditud"],
                                       "pakett": r["pakett"]})
        t["read"].append((r["kuu"], int(r["allalaadimised"])))
    for t in out.values():
        t["read"].sort()
    return out


def _v(U, naitaja, allikas, aasta, kogumine=""):
    """Üks väärtus. kogumine: kogumisperioodi algus, kui samal aastal on mitu mõõtmist."""
    rr = [r for r in _read(U, naitaja, allikas) if r["aasta"] == aasta and r["valja_kogumine"].startswith(kogumine)]
    if len(rr) != 1:
        raise AndmeViga(f"sisu/it-toovahendid.csv: „{naitaja}“ ({allikas}, {aasta}, {kogumine or 'kogumine'}) "
                        f"ridu {len(rr)}, vaja täpselt üks")
    return float(rr[0]["vaartus_protsent"]), rr[0]


def allikalingid(U, *read):
    """[(allikas ja aasta, link)] tahvli rea või allikarea jaoks; sama link on loendis üks kord. Read on faili
    it-toovahendid.csv read, mille link on juba kontrollitud (uuring). Lingi nimi on dokument, kuhu link viib: sama
    lingiga ridadest uusim (2026. aasta aruanne annab ka 2025. aasta võrdlusarvu; link „… 2025“ viiks lugeja valesse
    aastasse). Projekti juhis 23.12.2026: igal arvul on link."""
    out = {}
    for r in read:
        if r["url"] not in out:
            uusim = max((x for x in U if x["url"] == r["url"]), key=lambda x: x["aasta"])
            out[r["url"]] = f'{uusim["allikas"]} {uusim["aasta"]}'
    return [(nimi, url) for url, nimi in out.items()]


CV_IT_URL = "https://www.cv.ee/et/search?categories%5B0%5D=INFORMATION_TECHNOLOGY"
JB = "JetBrains Developer Ecosystem"
JBP = "JetBrains AI Pulse"
SO = "Stack Overflow Developer Survey"
GH = "GitHub Octoverse"
OR = "OpenRouter State of AI"

# JetBrainsi kolm lainet. x on kuu number alates jaanuarist 2025 (laine keskkoht), et vahed oleksid õiged.
LAINED = [(4, "kevad 2025"), (12, "jaan 2026"), (18, "mai–juuli 2026")]


def _laine(r):
    if r["allikas"] == JBP and r["aasta"] == "2025":
        return 4
    if r["allikas"] == JB and r["aasta"] == "2025":
        return 4
    if r["allikas"] == JBP and r["aasta"] == "2026":
        return 12
    if r["allikas"] == JB and r["aasta"] == "2026":
        return 18
    raise AndmeViga(f"JetBrainsi laine on tundmata: {r['naitaja']} {r['allikas']} {r['aasta']}")


def _mln(n):
    return pr(n / 1e6, 1)


def _arvu(n):
    """Allalaadimised loetavalt: miljonid ühe komakohaga, alla 100 000 tuhanded."""
    return f"{_mln(n)} mln" if n >= 1e5 else f"{pr(n / 1e3, 0)} tuh"


def _tuh(s):
    # neljakohaline arv rühmitamata (R36, keeletoimetus 20.12.2026)
    return (f"{int(s):,}".replace(",", "\u00a0") if int(s) >= 10000 else str(int(s))) if str(s).isdigit() else s


def h1(U):
    """Alamlehe h1 andmetest (sisuloogika: h1 on vastuse lause). Kadri 28.11.2026: muutus on laiem kui üks toode."""
    p0, _ = _v(U, "Agendi alustatud PR-id GitHubis", GH, "2026", "märts")
    p1, _ = _v(U, "Agendi alustatud PR-id GitHubis", GH, "2026", "september")
    if p1 <= p0:
        raise AndmeViga("Arendajate tööriistade h1 ütleb, et agendid saavad üha rohkem tööd; GitHubi andmed seda ei näita")
    # h1 kuni 80 märki (Kadri 10.11.2026): täislause „alustas agent septembris …“ on lead'is
    # Kadri 9.12.2026 (pealkirjade läbivaatus): pealkirjas on number ja selle muutus; „annavad üha rohkem tööd“ oli tõlgendus
    _, r = _v(U, "Agendi alustatud PR-id GitHubis", GH, "2026", "september")
    return (f"Agent alustas septembris **üle {pr(p1, 0)}% GitHubi koodimuudatustest**, märtsis {pr(p0, 0)}% ¦ "
            f"Need on 2026. aasta numbrid kogu maailma kohta. "
            f"Agent on tööriist, mis teeb arendaja antud ülesande ise: loeb koodi, muudab seda ja käivitab testid. ¶ "
            f'[GitHub Octoverse 2026]({r["url"]})')


def _kaks(a, b, sa, sb, w=150, h=40):
    """Kaks tulpa nullist, teine fookusvärviga."""
    m = max(a, b)
    out = []
    for i, (v, s) in enumerate([(a, sa), (b, sb)]):
        hh = v / m * (h - 14)
        x = 2 + i * 50
        out.append(f'<rect class="{"tv-v" if i else "tv-bg"}" x="{x}" y="{h - 12 - hh:.1f}" width="40" height="{hh:.1f}" rx="1.5"/>'
                   f'<text class="tt-t" x="{x}" y="{h - 1}">{e(s)}</text>')
    return (f'<svg class="tt-svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{e(sa)} {pr(a, 0)}%, {e(sb)} {pr(b, 0)}%">{"".join(out)}</svg>')


def _kalle(seeriad, w=150, h=48):
    """Väikesed kaldjooned ühel teljel nullist: [(nimi, algus, lõpp, fookus)]. Telje ülemine ots tuleb andmetest."""
    y1 = max(10, -(-max(max(a, b) for _, a, b, _ in seeriad) // 10) * 10)
    y = lambda v: h - 6 - v / y1 * (h - 12)  # noqa: E731
    out, sildid = [], []
    for nimi, a, b, f in sorted(seeriad, key=lambda r: -r[2]):
        ty = y(b) + 4
        if sildid and ty - sildid[-1] < 10:
            ty = sildid[-1] + 10
        sildid.append(ty)
        out.append(f'<line class="tv-kl{" f" if f else ""}" x1="8" y1="{y(a):.1f}" x2="96" y2="{y(b):.1f}"/>'
                   f'<circle class="{"tv-v" if f else "tv-kp"}" cx="96" cy="{y(b):.1f}" r="3"/>'
                   f'<text class="tt-t{" f" if f else ""}" x="102" y="{ty:.1f}">{e(nimi)}</text>')
    silt = ", ".join(f"{n} {pr(a, 0)}% → {pr(b, 0)}%" for n, a, b, _ in seeriad)
    return f'<svg class="tt-svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{e(silt)}">{"".join(out)}</svg>'


def ee_kuulutused(A):
    """E1 (Kadri 28.11.2026): CV.ee Infotehnoloogia kuulutused, mis nimetavad tehisaru või tööriistu. Loetakse tööandjaid,
    mitte kuulutusi, sest üks tööandja võib anda kümneid kuulutusi. Kui andmeid pole, rida ja plokk jäävad ära."""
    T = (A or {}).get("ai_kuulutused", {}).get("it_toovahendid")
    if not T:
        return None
    n = T["it_tooandjaid"]
    if not (0 < T["ai_toovahend_nimega"]["tooandjaid"] <= T["ai_mainib"]["tooandjaid"] <= n):
        raise AndmeViga("ai-tookuulutused.json it_toovahendid: tööandjate arvud ei klapi (tööriist ≤ tehisaru ≤ kõik)")
    # Osakaalu jagaja (30.11.2026): tööandjad, kelle IT-kuulutuse teksti saab lugeda. Pildina kuulutusest märksõna ei leia,
    # seega ei saa see olla ei lugejas ega jagajas. Vana andmefail (ilma nende väljadeta) kasutab kõiki IT-tööandjaid.
    if T.get("it_loetavate_tooandjaid") and "ai_mainib_loetav" in T:
        osa = {"n": T["it_loetavate_tooandjaid"], "ai": T["ai_mainib_loetav"]["tooandjaid"],
               "nim": T["ai_toovahend_nimega_loetav"]["tooandjaid"], "loetav": True}
        if not (0 < osa["nim"] <= osa["ai"] <= osa["n"] <= n and T["it_loetavaid"] <= T["it_kuulutusi"]):
            raise AndmeViga("ai-tookuulutused.json it_toovahendid: loetava tekstiga kuulutuste arvud ei klapi")
    else:
        osa = {"n": n, "ai": T["ai_mainib"]["tooandjaid"], "nim": T["ai_toovahend_nimega"]["tooandjaid"], "loetav": False}
    # Kadri 13.12.2026: IT-kuulutuste tehisaru arv on sama reegliga mis oskuste real (koguja AI_REEGEL 3). Kui sama päeva
    # arvud lähevad lahku, peatub ehitus, et lugeja ei näeks kahes kohas eri arvu.
    O = (A or {}).get("ai_kuulutused", {}).get("oskused") or {}
    it_osk = next((v for v in O.get("valdkonniti", []) if v["nimi"] == "Infotehnoloogia"), None)
    if T.get("ai_reegel", 0) >= 3 and it_osk and O.get("kuupaev") == T.get("kuupaev") and "ai_mainib_loetav" in T:
        osk = next((r["kuulutusi"] for r in it_osk["oskused"] if r["nimi"] == "Tehisaru"), 0)
        if osk != T["ai_mainib_loetav"]["kuulutusi"]:
            raise AndmeViga(f"ai-tookuulutused.json: IT tehisaru {T['ai_mainib_loetav']['kuulutusi']} ≠ oskuste rida {osk}")
    return {**T, "osa": osa}


def tahvli_read(U):
    """O1 (Kadri 28.11.2026): kuus küsimust, vastus sõnaga arvutatakse numbrist. Iga rida on ühest allikast.
    Avaleht (29.11.2026) kasutab osa samadest ridadest, seepärast on read eraldi funktsioonis."""
    import teema_tahvel as tt
    from too_tahvel import jaotusriba
    rida = lambda n, al, y, kg="": _v(U, n, al, y, kg)[1]  # noqa: E731
    nadal, r_nadal = _v(U, "Kasutab agente vähemalt kord nädalas tööl", JB, "2026")
    paev, _ = _v(U, "Kasutab agente iga päev tööl", JB, "2026")
    p0, _ = _v(U, "Agendi alustatud PR-id GitHubis", GH, "2026", "märts")
    p1, r_p1 = _v(U, "Agendi alustatud PR-id GitHubis", GH, "2026", "september")
    # Tööriistade kasv: sama ajaaken kõigile, kellel on jaanuari 2026 laine (AI Pulse) ja mai–juuli 2026 laine
    jaan = {k: _v(U, n, JBP, "2026")[0] for k, n in [("Claude Code", "Claude Code kasutus tööl"), ("Codex", "OpenAI Codex kasutus tööl"),
                                                     ("Cursor", "Cursor kasutus tööl")]}
    juuli = {k: _v(U, n, JB, "2026")[0] for k, n in [("Claude Code", "Claude Code kasutus tööl"), ("Codex", "OpenAI Codex kasutus tööl"),
                                                     ("Cursor", "Cursor kasutus tööl"), ("Copilot", "GitHub Copilot kasutus tööl")]}
    levinuim = max(juuli, key=juuli.get)
    if levinuim != "Claude Code":
        raise AndmeViga(f"Arendajate tahvel: tööl on kõige levinum nüüd {levinuim}; kirjuta rida ümber")
    if not 1.75 <= juuli["Claude Code"] / juuli["Copilot"] <= 2.25:
        raise AndmeViga("Arendajate tahvel: märkus ütleb, et Claude Code'i kasutatakse kaks korda sagedamini kui Copilotit")
    # C4 (keeletoimetus 20.12.2026): 39% ja 21% suhe on 1,86, seega „ligi kaks korda“; sõna järgib suhet
    cc_suhe = juuli["Claude Code"] / juuli["Copilot"]
    cc_kordi = "ligi kaks korda" if cc_suhe < 1.95 else "kaks korda" if cc_suhe <= 2.05 else "üle kahe korra"
    # Suhteline kasv (Kadri 28.11.2026): protsendipunktides kasvas enim Claude Code, kordades Codex
    suht = max(jaan, key=lambda k: juuli[k] / jaan[k])
    if suht != "Codex":
        raise AndmeViga(f"Arendajate tahvel: suhteliselt kasvas kõige kiiremini nüüd {suht}; kirjuta märkus ümber")
    cc0, _ = _v(U, "Claude Code kasutus tööl", JB, "2025")
    gc0, _ = _v(U, "GitHub Copilot kasutus tööl", JB, "2025")
    algus = {"Copilot": gc0, "Cursor": jaan["Cursor"]}
    taandub = [k for k in ("Copilot", "Cursor") if juuli[k] < algus[k]]
    if not taandub:
        raise AndmeViga("Arendajate tahvel: rida „Mis taandub?“ eeldab, et Copilot või Cursor langes")
    ag, r_ag = _v(U, "Kasutab koodiassistenti või koodiagenti", SO, "2026")
    ve, r_ve = _v(U, "Kasutab üldist AI-vestlusrobotit", SO, "2026")
    vs18, r18 = _v(U, "VS Code kasutajad", SO, "2018")
    vs25, r25 = _v(U, "VS Code kasutajad", SO, "2025")
    vs26, r26 = _v(U, "VS Code kasutajad", SO, "2026")
    if int(r26["valim_kusimusele"]) * 1.6 > int(r25["valim_kusimusele"]):
        raise AndmeViga("Arendajate tahvel: märkus ütleb, et 2026. aastal oli vastajaid poole vähem; valimid seda enam ei näita")
    read = [
        dict(kys="Kas agendid on arendajate töös tavalised?", ank="agendid", ava="Vaata tööriistade graafikut",
             sona=tt.sona_osa(nadal), arv=f"{pr(nadal, 0)}%", all=f"kasutab vähemalt kord nädalas, {pr(paev, 0)}% iga päev",
             pilt=jaotusriba([("s", paev), ("m", nadal - paev)], f"Iga päev {pr(paev, 0)}%, vähemalt kord nädalas {pr(nadal, 0)}%"),
             mrk="Professionaalsed arendajad üle maailma, kaalutud valim. Tume osa: iga päev; hele: vähemalt kord nädalas, aga mitte iga päev.",
             liik="mõõdetud", allikas="JetBrains Developer Ecosystem 2026", url=r_nadal["url"], kuup="kogutud mai–juuli 2026"),
        dict(kys="Kui suure osa koodimuudatustest alustab agent?", ank="agendi-pr", ava="Vaata GitHubi andmeid",
             sona=tt.sona_muutus(p1 - p0, 3, "Kasvab kiiresti", "Kahaneb", "Püsib"), arv=f"üle {pr(p1, 0)}%",
             all=f"septembris 2026, märtsis {pr(p0, 0)}%", pilt=_kaks(p0, p1, "märts", "sept"),
             mrk="GitHubi enda mõõtmine: muudatusettepanekud, mille esimese mustandi tegi tuvastatav agent. See on alampiir: agenti, mis end ei märgi, ei loendata.",
             liik="mõõdetud", allikas="GitHub Octoverse 2026", url=r_p1["url"], kuup="28.10.2026"),
        dict(kys="Milline tööriist on tööl kõige levinum?", ank="agendid", ava="Vaata kõiki tööriistu",
             sona=levinuim, arv=f"{pr(juuli['Claude Code'], 0)}%", all=f"kasutab tööl; 2025. aasta kevadel umbes {pr(cc0, 0)}%",
             pilt=_kalle([("Claude Code", jaan["Claude Code"], juuli["Claude Code"], True), ("Codex", jaan["Codex"], juuli["Codex"], False)]),
             mrk=(f"Claude Code’i kasutatakse tööl {cc_kordi} sagedamini kui GitHub Copilotit ({pr(juuli['Copilot'], 0)}%). "
                  f"Suhteliselt kasvas kõige kiiremini OpenAI Codex: jaanuaris {pr(jaan['Codex'], 0)}%, mai–juulis {pr(juuli['Codex'], 0)}%. "
                  "Üks arendaja võib kasutada mitut tööriista."),
             liik="mõõdetud", allikas="JetBrains AI Pulse (jaanuar 2026) ja Developer Ecosystem 2026", kuup="jaanuar–juuli 2026",
             lingid=allikalingid(U, rida("Claude Code kasutus tööl", JBP, "2026"), rida("Claude Code kasutus tööl", JB, "2026"),
                                 rida("Claude Code kasutus tööl", JB, "2025"))),
        dict(kys="Mis taandub?", ank="agendid", ava="Vaata kõiki tööriistu",
             sona=" ja ".join(taandub), arv=" ja ".join(f"{pr(juuli[k], 0)}%" for k in taandub),
             all="kasutab tööl; varem " + " ja ".join(f"{pr(algus[k], 0)}%" for k in taandub),
             pilt=_kalle([(k, algus[k], juuli[k], False) for k in taandub]),
             mrk="Copilot: 2025 → mai–juuli 2026. Cursor: jaanuar → mai–juuli 2026.",
             liik="mõõdetud", allikas="JetBrains AI Pulse ja Developer Ecosystem", kuup="2025 – juuli 2026",
             lingid=allikalingid(U, rida("GitHub Copilot kasutus tööl", JB, "2025"), rida("Cursor kasutus tööl", JBP, "2026"),
                                 rida("GitHub Copilot kasutus tööl", JB, "2026"))),
        dict(kys="Kas vestlusaken on asendunud agendiga?", ank="ajastud", ava="Vaata, kuidas töövahendid vahetusid",
             sona="Ei, neid kasutatakse kõrvuti" if min(ag, ve) > 50 else "Osaliselt",
             arv=f"{pr(ag, 0)}% ja {pr(ve, 0)}%", all="kasutab koodiagenti ja vestlusrobotit, 2026",
             pilt=_kaks(ve, ag, "vestlus", "agent"),
             mrk=f"Stack Overflow 2026, kõik vastajad (n = {_tuh(_v(U, 'Kasutab koodiassistenti või koodiagenti', SO, '2026')[1]['valim_kusimusele'])}). Üks inimene võib kasutada mõlemat.",
             liik="mõõdetud", allikas="Stack Overflow Developer Survey 2026", kuup="kogutud 23.06–5.08.2026",
             lingid=allikalingid(U, r_ag, r_ve)),
        dict(kys="Millises programmis koodi kirjutatakse?", ank="ide", ava="Vaata redaktorite muutust",
             sona="VS Code", arv=f"{pr(vs25, 0)}%", all=f"vastajatest 2025; 2018. aastal {pr(vs18, 0)}%",
             pilt=_kalle([("VS Code", vs18, vs25, True)]),
             mrk=f"Siin on 2025. aasta number, sest 2026. aastal muutus küsimus ja vastajaid oli umbes poole vähem (2026: {pr(vs26, 0)}%).",
             liik="mõõdetud", allikas="Stack Overflow Developer Survey", kuup="2018–2025", lingid=allikalingid(U, r18, r25)),
    ]
    return read


def kogemuse_rida(K, U):
    """Avalehe rida (29.11.2026): koodiagentide kasutus staaži järgi, samad arvud mis plokis #kogemus."""
    pea = "Kasutab koodiassistenti või koodiagenti"
    a = {g: K[("AISelect", pea, g)]["osa"] for g in RYHMAD}
    if not (a["1–5"] < a["6–15"] and a["1–5"] < a["16+"]):
        raise AndmeViga("Avalehe kogemuse rida ütleb, et 1–5 aasta staažiga arendajad kasutavad koodiagente kõige vähem")
    return dict(kys="Kas staaž muudab kasutust?", ank="kogemus", ava="Vaata staaži järgi",
                sona="Kogenumad kasutavad agente sagedamini", arv=f"{pr(a['6–15'], 0)}%",
                all=f"6–15 aastat tööl; 1–5 aastat {pr(a['1–5'], 0)}%", pilt=_kaks(a["1–5"], a["6–15"], "1–5 a", "6–15 a"),
                mrk=(f"Koodiassistenti või koodiagenti kasutab {pr(a['1–5'], 0)}% 1–5, {pr(a['6–15'], 0)}% 6–15 ja "
                     f"{pr(a['16+'], 0)}% üle 15 aasta staažiga vastajatest. Stack Overflow ei avalda seda staaži järgi; arvutatud "
                     "toorandmetest, kõigi vastajate arv klapib avaldatud arvuga."),
                liik="arvutatud", allikas="Stack Overflow Developer Survey 2026, toorandmed", url=K[("AISelect", pea, "kõik")]["url"],
                kuup="kogutud 23.06–5.08.2026")


def tahvel(U, A=None):
    """Arendajate tööriistade lehe tahvel: kuus rida ja Eesti kuulutuste rida."""
    import teema_tahvel as tt
    from too_tahvel import jaotusriba
    read = tahvli_read(U)
    T = ee_kuulutused(A)
    if T:
        n, ai_t, nim_t, loetav = T["osa"]["n"], T["osa"]["ai"], T["osa"]["nim"], T["osa"]["loetav"]
        toimetid = [v["nimi"] for v in T["vahendid"] if v["nimi"] in ("VS Code", "Visual Studio", "JetBrainsi IDE-d", "Vim/Neovim", "Eclipse")]
        red0 = all(v["tooandjaid"] == 0 for v in T["vahendid"] if v["nimi"] in toimetid)
        read.append(dict(
            kys="Kas Eesti IT-kuulutused mainivad tehisaru?", ank="d-tv-ee-kuulutused", ava="Vaata tööriistade kaupa",
            sona=tt.sona_osa(ai_t / n * 100), arv=f"{ai_t} tööandjat {n}-st",
            all=(f"mainib tehisaru IT-kuulutuses, mille teksti saab lugeda; tööriista nimetab {nim_t}" if loetav
                 else f"mainib tehisaru IT-kuulutuses; tööriista nimetab {nim_t}"),
            pilt=jaotusriba([("s", nim_t / n * 100), ("m", (ai_t - nim_t) / n * 100)],
                            f"Tehisarutööriista nimetab {nim_t}, tehisaru mainib kokku {ai_t} tööandjat {n}-st"),
            mrk=(f"CV.ee Infotehnoloogia kuulutused {kp(T['kuupaev'])}, märksõnad, käsitsi kontrollimata. "
                 + (f"IT-kuulutusi oli {T['it_kuulutusi']}; neist {T['it_loetavaid']} on loetava tekstiga ({n} nimega tööandjalt), ülejäänud on pildina. " if loetav else "")
                 + "Tume osa: nimetab "
                 f"tehisarutööriista; hele: mainib tehisaru muul moel. Näitab, mida tööandja kuulutuses nimetab, mitte mida arendajad kasutavad."
                 + (" Koodiredaktoreid ei nimetanud ükski kuulutus." if red0 else "")),
            liik="arvutatud", allikas="Seire arvutus CV.ee kuulutustest", url=CV_IT_URL, kuup=kp(T["kuupaev"])))
    html = tt.vastustahvel("tv-tahvel", "Mis arendajate töövahendites muutub?",
                           "Iga rida on ühest allikast ja oma skaalal; eri ridade numbreid ei võrrelda. Kõik numbrid on kogu maailma kohta.", read)
    ee = ("Eesti arendajate tööriistade kasutust ei mõõda ükski uuring (Stack Overflow 2026. aasta küsitlusele vastas Eestist 35 inimest); "
          "CV.ee kuulutused näitavad ainult, mida tööandjad nimetavad." if T else
          "Eesti arendajate kohta eraldi numbrit ei ole (Stack Overflow 2026. aasta küsitlusele vastas Eestist 35 inimest).")
    ei_tea = (f'<p class="allikas"><b>Mida ei ole teada:</b> {ee} Oma arvutis töötavate mudelite kasutuse kohta pole '
              'esinduslikku numbrit.</p>')
    i = html.rindex("</section>")
    return html[:i] + ei_tea + html[i:]


def ajastud(U):
    """O2 (Kadri 28.11.2026): enne ja nüüd. Iga ajajärgu numbrid on oma allikast ega ole ühel teljel."""
    vs18, r18 = _v(U, "VS Code kasutajad", SO, "2018")
    vs22, r22 = _v(U, "VS Code kasutajad", SO, "2022")
    ai23, r23 = _v(U, "Kasutab AI-tööriistu arendustöös", SO, "2023")
    cp23, _ = _v(U, "GitHub Copilot (arendaja AI-tööriistade kasutajatest)", SO, "2023")
    gpt23, _ = _v(U, "ChatGPT (AI-otsingutööriistade kasutajatest)", SO, "2023")
    ag25, r25 = _v(U, "Kasutab AI-agente tööl (vähemalt harva)", SO, "2025")
    p1, r_p = _v(U, "Agendi alustatud PR-id GitHubis", GH, "2026", "september")
    nadal, r_n = _v(U, "Kasutab agente vähemalt kord nädalas tööl", JB, "2026")

    def veerg(aeg, nimi, kirj, numbrid, f=""):
        return (f'<li class="aj {f}"><span class="aj-aeg">{aeg}</span><h3>{nimi}</h3><p>{kirj}</p><ul>'
                + "".join(f"<li><b>{a}</b> {t}</li>" for a, t in numbrid) + "</ul></li>")
    return f"""
<section class="jaotis" id="ajastud" aria-labelledby="h-ajastud">
  <header>
    <h2 id="h-ajastud"><span class="kys">Mis oli enne ja mis on nüüd?</span> <b>Kolm ajajärku</b>: ühine redaktor, siis vestlusaken, nüüd agent</h2>
    <p class="alam">Iga ajajärgu numbrid on oma allikast. Neid ei panda ühte ritta, sest küsimus ja vastajad on erinevad.</p>
  </header>
  <ol class="ajastud">
    {veerg("2018–2022", "Ühine redaktor", "Arendajad koonduvad ühte tasuta redaktorisse. Tehisaru on koodi kirjutamisel alles katsetus.",
           [(f"{pr(vs18, 0)}% → {pr(vs22, 0)}%", "kasutas VS Code’i, 2018 → 2022 (Stack Overflow)")])}
    {veerg("2023–2024", "Vestlusaken ja automaatne lõpetamine", "Arendaja küsib vestlusaknas ja tehisaru pakub koodireale jätku. Koodi kirjutab arendaja ise.",
           [(f"{pr(ai23, 0)}%", "kasutas tehisaru arendustöös, 2023"), (f"{pr(gpt23, 0)}%", "tehisaruga otsijatest kasutas ChatGPT-d"),
            (f"{pr(cp23, 0)}%", "tehisaru arendustööriistade kasutajatest kasutas Copilotit")])}
    {veerg("2025–2026", "Agent teeb ülesande", "Arendaja kirjeldab ülesande, agent muudab mitut faili ja käivitab testid. Arendaja vaatab töö üle.",
           [(f"{pr(ag25, 0)}%", "kasutas agente tööl vähemalt aeg-ajalt, 2025 (Stack Overflow)"), (f"{pr(nadal, 0)}%", "kasutab agente vähemalt kord nädalas, 2026 (JetBrains)"),
            (f"üle {pr(p1, 0)}%", "GitHubi koodimuudatustest alustas agent, september 2026")], "f")}
  </ol>
  {allikarida([("Stack Overflow 2018", r18["url"], ""), ("2022", r22["url"], ""), ("2023", r23["url"], ""),
               ("2025", r25["url"], ""), ("JetBrains 2026", r_n["url"], ""), ("GitHub Octoverse 2026", r_p["url"], "")])}
</section>"""


def sec_agendid(U):
    from lehed_ulevaade import joon
    seeriad = []
    for nimi, naitaja, liik in [("Claude Code", "Claude Code kasutus tööl", "fookus"),
                                ("Copilot", "GitHub Copilot kasutus tööl", ""),
                                ("Codex", "OpenAI Codex kasutus tööl", ""),
                                ("Cursor", "Cursor kasutus tööl", "")]:
        pts = sorted((_laine(r), float(r["vaartus_protsent"])) for r in _read(U, naitaja))
        if len(pts) < 2:
            raise AndmeViga(f"Agentide graafik vajab vähemalt kahte lainet: {naitaja}")
        seeriad.append((nimi, pts, liik))
    silt = dict(LAINED)
    joonis = joon(seeriad, 4, 18, 45, 10, w=460, h=220, ml=30, mr=96, x_margid=[x for x, _ in LAINED],
                  x_silt=lambda x: silt[x], silt="Tööriista kasutav osa arendajatest tööl, %, JetBrainsi kolm küsitlust")
    nadal, r_n = _v(U, "Kasutab agente vähemalt kord nädalas tööl", JB, "2026")
    cc0, r_cc0 = _v(U, "Claude Code kasutus tööl", JB, "2025")
    pr0, r_pr = _v(U, "Agendi alustatud PR-id GitHubis", GH, "2026", "märts")
    pr1, _ = _v(U, "Agendi alustatud PR-id GitHubis", GH, "2026", "september")
    gh = lihtribad([("märts 2026", pr0, f"{pr(pr0, 0)}%"), ("september 2026", pr1, f"üle {pr(pr1, 0)}%")], 50, 10, fookus=1)
    return f"""
<div class="g12">
<section class="pn sp6" id="agendid" aria-labelledby="h-agendid">
  <div class="pn-h"><h2 id="h-agendid">Claude Code tõusis aastaga <b>umbes {pr(cc0, 0)}%-lt {pr(seeriad[0][1][-1][1], 0)}%-le</b> arendajatest, Copilot ja Cursor langesid</h2></div>
  <p class="ps">Osa professionaalsetest arendajatest, kes kasutab tööriista tööl, %. Kolm JetBrainsi küsitlust, iga laine üle 10 000 vastaja, kaalutud sama moodi. Üks inimene võib kasutada mitut tööriista, nii et summa on üle 100%. {pr(nadal, 0)}% vastanutest kasutas mõnda agenti vähemalt kord nädalas.</p>
  {joonis}
  {allikarida([("JetBrains Developer Ecosystem 2025", r_cc0["url"], "aprill–juuni 2025, tsiteeritud AI Pulse’is"),
               ("JetBrains AI Pulse, aprill 2026", _v(U, "Claude Code kasutus tööl", JBP, "2026")[1]["url"], "jaanuar 2026"),
               ("JetBrains Developer Ecosystem 2026", r_n["url"], "mai–juuli 2026")])}
</section>
<section class="pn sp6" id="agendi-pr" aria-labelledby="h-agendi-pr">
  <div class="pn-h"><h2 id="h-agendi-pr">GitHubis kasvas agendi alustatud koodimuudatuste osa poole aastaga <b>{pr(pr0, 0)}%-lt üle {pr(pr1, 0)}%</b></h2></div>
  <p class="ps">Osa GitHubi muudatusettepanekutest (PR), mille esimese mustandi tegi tuvastatav agent. See on platvormi enda mõõtmine ja alampiir: agenti, mis end ei märgi, ei loendata.</p>
  {gh}
  {allikarida([("GitHub Octoverse 2026", r_pr["url"], "")])}
</section>
</div>"""


def too_sisu(U):
    """O3 (Kadri 28.11.2026): mida see arendaja tööle tähendab. Ühe aasta andmed, seepärast pealkiri ei räägi kasvust."""
    kon = [("Käivitab ise", "Kontrollib AI väljundit: käivitab ise"), ("Võrdleb koodibaasiga", "Kontrollib AI väljundit: võrdleb koodibaasiga"),
           ("Testid ja turvamõju", "Kontrollib AI väljundit: vaatab teste ja turvamõju"),
           ("Dokumentatsioon", "Kontrollib AI väljundit: loeb ametlikku dokumentatsiooni"), ("Ei kontrolli", "Kasutab AI väljundit kontrollimata")]
    ul = [("Kood tuttavas valdkonnas", "Kasutab AI-d: kood tuttavas valdkonnas"), ("Vigade otsing", "Kasutab AI-d: vigade otsimine ja ümberkirjutamine"),
          ("Testid", "Kasutab AI-d: testide kirjutamine"), ("Koodi ülevaatus", "Kasutab AI-d: koodi ülevaatus"),
          ("Tootmissüsteemide käitamine", "Kasutab AI-d: tootmissüsteemide käitus")]
    k = [(s, _v(U, n, SO, "2026")[0], None) for s, n in kon]
    u = [(s, _v(U, n, SO, "2026")[0], None) for s, n in ul]
    if not (k[0][1] > 50 > k[-1][1]):
        raise AndmeViga("Töö sisu pealkiri ütleb, et enamik kontrollib tehisaru koodi ja vähesed ei kontrolli")
    if u[0][1] < max(v for _, v, _ in u):
        raise AndmeViga("Töö sisu: koodi kirjutamine ei ole enam kõige sagedasem ülesanne; kirjuta pealkiri ümber")
    r_k = _v(U, kon[0][1], SO, "2026")[1]
    r_u = _v(U, ul[0][1], SO, "2026")[1]
    agent, r_a = _v(U, "Agendi täielikult kirjutatud koodi osa (keskmine)", JB, "2026")
    kasitsi, _ = _v(U, "Täiesti käsitsi kirjutatud koodi osa (keskmine)", JB, "2026")
    return f"""
<section class="jaotis" id="too-sisu" aria-labelledby="h-too-sisu">
  <header>
    <h2 id="h-too-sisu"><span class="kys">Mida see arendaja tööle tähendab?</span> <b>Tehisaru kirjutatud koodi kontrollitakse</b>: {pr(k[0][1], 0)}% käivitab selle enne kasutamist ise, kontrollimata kasutab {pr(k[-1][1], 0)}%</h2>
    <p class="alam">Stack Overflow 2026, % küsimusele vastanutest, mitu valikut. JetBrainsi küsitluses hindasid arendajad, et agent kirjutas eelmisel kuul keskmiselt {pr(agent, 0)}% nende töökoodist täielikult ise ja {pr(kasitsi, 0)}% kirjutati täiesti käsitsi. See on enesehinnang, mitte mõõtmine.</p>
  </header>
  <div class="g12">
    <section class="pn sp6" aria-label="Kuidas kontrollitakse">
      <h3 class="gt">Kuidas tehisaru väljundit kontrollitakse</h3>
      {lihtribad(k, 100, 20, fookus=0)}
      {allikarida([("Stack Overflow 2026", r_k["url"], f"n = {_tuh(r_k['valim_kusimusele'])}")])}
    </section>
    <section class="pn sp6" aria-label="Milleks kasutatakse">
      <h3 class="gt">Tehisaru kasutatakse kõige sagedamini koodi kirjutamiseks ({pr(u[0][1], 0)}%), tootmissüsteemide käitamiseks {pr(u[-1][1], 0)}%</h3>
      {lihtribad(u, 100, 20, fookus=4)}
      {allikarida([("Stack Overflow 2026", r_u["url"], f"n = {_tuh(r_u['valim_kusimusele'])}"), ("JetBrains 2026", r_a["url"], "koodi osa")])}
    </section>
  </div>
</section>"""


def sec_kasurida(L):
    """O5 (Kadri 28.11.2026): üksikasjade all, sest allalaadimine ei ole kasutaja. Käsurea agentide allalaadimised kuus, iga tööriist oma skaalal (väike graafik), sest paigaldusviisid erinevad."""
    from lehed_ulevaade import joon
    paneelid = []
    for nimi in ("Claude Code", "OpenAI Codex CLI", "GitHub Copilot CLI", "Gemini CLI"):
        t = L.get(nimi)
        if not t or len(t["read"]) < 6:
            raise AndmeViga(f"sisu/cli-allalaadimised.csv: tööriistal {nimi} on vähem kui 6 kuud")
        rr = t["read"]
        idx = {k: i for i, (k, _) in enumerate(rr)}
        n = len(rr) - 1
        kuu = lambda i: rr[int(i)][0][5:] + "." + rr[int(i)][0][:4]  # noqa: E731
        g = joon([(nimi.replace("OpenAI ", "").replace("GitHub ", ""), [(idx[k], v / 1e6) for k, v in rr],
                   "fookus" if nimi == "Claude Code" else "ref")],
                 0, n, 1, 1, w=300, h=130, ml=8, mr=64, mb=20, x_margid=[0, n], x_silt=kuu, lihtne=True,
                 silt=f"{nimi}: allalaadimised kuus, miljonites")
        tipp_k, tipp = max(rr, key=lambda r: r[1])
        lopp_k, lopp = rr[-1]
        tipp_lause = "" if tipp_k == lopp_k else f" Tipp oli {kuus(tipp_k)}: {_arvu(tipp)}."
        aasta_k = f"{int(lopp_k[:4]) - 1}{lopp_k[4:]}"
        varem = dict(rr).get(aasta_k)
        vrd = (f"aasta varem {_arvu(varem)}" if varem else f"esimene täis kuu oli {kp(rr[0][0])}: {_arvu(rr[0][1])}")
        paneelid.append(f"""
<section class="pn sp3 cli" aria-label="{e(nimi)}">
  <h3 class="gt">{e(nimi)}</h3>
  <p class="ps"><b>{_arvu(lopp)}</b> allalaadimist {kuus(lopp_k)}, {vrd}.{tipp_lause}</p>
  {g}
  {allikarida([(f"{t['register']}, {t['pakett']}", t["url"], f"laaditud {kp(t['laaditud'])}")])}
</section>""")
    cc = L["Claude Code"]["read"]
    cc_k, cc_n = cc[-1]
    # Suurim ette (läbivaatus 28.11.2026): sama kuu, kõik neli tööriista; allalaadimised ei ole kasutajad
    viimane = {n: dict(L[n]["read"]).get(cc_k) for n in ("Claude Code", "OpenAI Codex CLI", "GitHub Copilot CLI", "Gemini CLI")}
    if None in viimane.values():
        raise AndmeViga(f"Käsurea lause: kõigil neljal tööriistal peab olema kuu {cc_k}")
    cc_0 = dict(cc).get(f"{int(cc_k[:4]) - 1}{cc_k[4:]}")
    if not cc_0 or cc_n <= cc_0:
        raise AndmeViga("Käsurea pealkiri ütleb, et Claude Code'i allalaadimised kasvasid aastaga; andmed seda ei näita")
    a = L.get("Aider")
    aider = ""
    if a:
        aider = (f'<p class="ps">Pythoni käsurea agent Aider: {_arvu(a["read"][0][1])} allalaadimist {kuus(a["read"][0][0])}, '
                 f'{_arvu(a["read"][-1][1])} {kuus(a["read"][-1][0])} '
                 f'(<a href="{e(a["url"])}">PyPI, pypistats</a>; varasemad kuud pole saadaval).</p>')
    return f"""
<div id="kasurida">
  <p class="ps"><b>Käsurea agente laaditakse alla {"miljoneid kordi kuus, mõnda üle saja miljoni korra" if max(viimane.values()) >= 1e8 else "miljoneid kuni kümneid miljoneid kordi kuus"}</b>. Allalaadimised {kuus(cc_k)}: {", ".join(f"{n} {_arvu(v)}" for n, v in sorted(viimane.items(), key=lambda x: -x[1]))}. Claude Code’i laaditi aasta varem {_arvu(cc_0)} korda. Käsurea agent on tööriist, millele arendaja kirjutab terminalis ülesande ja mis loeb ning muudab koodi ise. Allalaadimised kuus, miljonites, täis kuud. Igal graafikul on oma skaala.</p>
  <div class="g12">{"".join(paneelid)}</div>
  <p class="allikas"><b>Allalaadimine ei ole kasutaja.</b> Arvu kasvatavad automaatsed uuendused, testserverid ja robotid. Tööriistu saab paigaldada ka ilma npm-ita (näiteks oma paigaldaja või rakendusega), seepärast ei saa tööriistu nende arvude järgi omavahel võrrelda: vaata ainult iga joone suunda. Codexi 2026. aasta mai hüppe põhjus ei ole teada. Arvud on kogu maailma kohta, Eesti oma ei ole eraldi saadaval.</p>
  {aider}
</div>"""


def redaktorid(U):
    """O4 (Kadri 28.11.2026): redaktorid muutusena protsendipunktides, Stack Overflow 2018 → 2025. 2026 jääb välja,
    sest küsimus muutus ja vastajaid oli umbes poole vähem."""
    nimed = [("VS Code", "VS Code kasutajad"), ("IntelliJ IDEA", "IntelliJ IDEA kasutajad"), ("Vim", "Vim kasutajad"),
             ("Visual Studio", "Visual Studio kasutajad"), ("Notepad++", "Notepad++ kasutajad"), ("Eclipse", "Eclipse kasutajad"),
             ("Sublime Text", "Sublime Text kasutajad")]
    vv = []
    for silt, n in nimed:
        a, _ = _v(U, n, SO, "2018")
        b, _ = _v(U, n, SO, "2025")
        vv.append((silt, a, b))
    vv.sort(key=lambda r: -(r[2] - r[1]))
    if vv[0][0] != "VS Code":
        raise AndmeViga("Redaktorid: pealkiri ütleb, et VS Code kasvas kõige rohkem")
    pool = [s for s, a, b in vv if b < a / 2]
    if not pool:
        raise AndmeViga("Redaktorid: pealkiri eeldab, et mõne redaktori kasutajate osa vähenes üle poole")
    read = [(s, f"{pr(a, 0)}% → {pr(b, 0)}%", b - a, f"{'+' if b >= a else '−'}{pr(abs(b - a), 0)}") for s, a, b in vv]
    nv0, _ = _v(U, "Neovim kasutajad", SO, "2021")
    nv1, _ = _v(U, "Neovim kasutajad", SO, "2025")
    cu, _ = _v(U, "Cursor kasutajad", SO, "2025")
    n18 = _v(U, "VS Code kasutajad", SO, "2018")[1]
    n25 = _v(U, "VS Code kasutajad", SO, "2025")[1]
    pool_t = " ja ".join(pool).replace("Eclipse", "Eclipse’i").replace("Sublime Text", "Sublime Texti")
    return f"""
<section class="jaotis" id="ide" aria-labelledby="h-ide">
  <header>
    <h2 id="h-ide"><span class="kys">Millised redaktorid kasvasid ja millised kahanesid?</span> <b>VS Code’i kasutajate osa kasvas {pr(vv[0][2] - vv[0][1], 0)} protsendipunkti</b>, {pool_t} oma vähenes üle poole</h2>
    <p class="alam">Redaktor ehk arenduskeskkond on programm, milles koodi kirjutatakse. Muutus protsendipunktides, Stack Overflow 2018 → 2025, kõik vastajad. 2026 jääb välja, sest küsimus muutus ja vastajaid oli umbes poole vähem.</p>
  </header>
  {muutus(read, min(-10, (min(r[2] for r in read) // 10) * 10), -(-max(r[2] for r in read) // 5) * 5, 10, uhik="pp", fookus=0)}
  <p class="ps">Uued: terminalis töötav Neovim tõusis {pr(nv0, 0)}%-lt (2021) {pr(nv1, 0)}%-le (2025). Tehisaruga redaktorit Cursor, mis oli 2025. aastal küsitluses esimest korda, kasutas {pr(cu, 0)}%.</p>
  {allikarida([("Stack Overflow Developer Survey 2018", n18["url"], f"n = {_tuh(n18['valim_kusimusele'])}"),
               ("2025", n25["url"], f"n = {_tuh(n25['valim_kusimusele'])}")])}
  <p class="allikas">Vastajad osalesid omal soovil, nii et tulemus ei esinda kõiki arendajaid. 2025. aastal lisandusid nimekirja tehisaruga redaktorid.</p>
</section>"""


def _ribad(U, read, lopp, fookus=0):
    return lihtribad([(silt, _v(U, n, a, y)[0], None) for silt, n, a, y in read], lopp, 20, fookus=fookus, k=0)


def uksikasjad(U, L, A=None, ette=()):
    """ette: [(id, küsimus, mis sees on, html)] – jaotised, mis on lehe põhiosast klõpsu taha viidud (1.12.2026)."""
    import teema_tahvel as tt
    ai = [(y, _v(U, "Kasutab AI-tööriistu arendustöös", SO, y)[0]) for y in ("2023", "2024", "2025")]
    v26, r26 = _v(U, "Kasutab mõnda AI-tööriista", SO, "2026")
    kasutus = f"""
<p class="ps">Stack Overflow’ küsitluses ütles tehisaru arendustöös kasutavat {ai[0][0]}. aastal {pr(ai[0][1])}% vastajatest, {", ".join(f"{y}. aastal {pr(v)}%" for y, v in ai[1:-1])}{" ja " if len(ai) > 2 else ""}{ai[-1][0]}. aastal {pr(ai[-1][1])}%. 2026. aastal küsiti teisiti (tööriistaliikide kaupa): mõnda tehisarutööriista kasutas {pr(v26)}%. Seda ei panda eelmistega ühte ritta.</p>
{lihtribad([(f"{y}", v, None) for y, v in ai], 100, 20, fookus=2, k=0)}
{allikarida([(f"Stack Overflow {y}", _v(U, "Kasutab AI-tööriistu arendustöös", SO, y)[1]["url"], "") for y, _ in ai] + [("2026", r26["url"], "teine küsimus")])}
"""
    p0, r_o = _v(U, "Programmeerimise osa kõigist tokenitest", OR, "2025", "alguses")
    p1, _ = _v(U, "Programmeerimise osa kõigist tokenitest", OR, "2025", "nov")
    # Ring 7: Stack Overflow 2026 pakkujate joonis on nüüd jaotises „Mida arendajad maailmas kasutavad?“ (sama arv kaks korda ei ole)
    mudelid = f"""
<p class="ps">Vahendusplatvormil OpenRouter kasvas programmeerimise osa kõigist töödeldud tokenitest 2025. aastal umbes {pr(p0, 0)}%-lt üle {pr(p1, 0)}%-ni. See on ühe platvormi liiklus, mitte kogu turg.</p>
{allikarida([("OpenRouter, State of AI", r_o["url"], "nov 2024 – nov 2025")])}"""
    ollama, r_ol = _v(U, "Ollama agentide raamistikuna", SO, "2025")
    avatud, r_av = _v(U, "Avatud kaaludega mudelite osa tokenitest", OR, "2025")
    lokaal = f"""
<p class="ps"><b>Kui palju arendajad kasutavad oma arvutis töötavaid mudeleid, ei ole hästi mõõdetud.</b> Esinduslikku numbrit seire ei leidnud. Kaks kaudset märki:</p>
<ul>
<li>Stack Overflow 2025: neist, kes ehitavad või kasutavad AI-agente, nimetas {pr(ollama)}% oma arvutis töötavate mudelite tööriista Ollama. See on väike alamhulk, mitte kõik arendajad (<a href="{e(r_ol["url"])}">allikas</a>).</li>
<li>OpenRouteris oli 2025. aasta lõpus avatud kaaludega mudelite osa tokenitest umbes {pr(avatud, 0)}%. Need töötavad pilves, mitte arendaja arvutis (<a href="{e(r_av["url"])}">allikas</a>).</li>
</ul>"""
    ei_tea = """
<ul>
<li><b>Eesti arendajate tööriistade kasutuse kohta eraldi numbrit ei ole:</b> Stack Overflow 2026. aasta küsitlusele vastas Eestist 35 inimest ja JetBrains Eesti jaotust ei avalda.@EESTI@</li>
<li><b>Kui suur osa tööst käib terminalis ja kui suur arenduskeskkonnas, ei mõõda keegi otse.</b> Allalaadimised näitavad suunda, mitte kasutajate arvu.</li>
<li><b>Küsitlustele vastavad need, kes ise tahavad.</b> Stack Overflow’ ja JetBrainsi vastajad ei ole kõigi arendajate juhuvalim; JetBrains kaalub tulemusi, Stack Overflow mitte.</li>
<li><b>Allikaid ei liideta.</b> Stack Overflow’ ja JetBrainsi numbreid ei panda ühte aegritta, sest küsimus ja vastajad on erinevad.</li>
</ul>"""
    T = ee_kuulutused(A)
    ei_tea = ei_tea.replace("@EESTI@", " Eesti kohta on ainult CV.ee kuulutuste märksõnad (vt tahvel)." if T else "")
    ee = ""
    if T:
        loetav_l = (f' Loetava tekstiga kuulutusi on {T["it_loetavaid"]}, need on {T["osa"]["n"]} nimega tööandjalt; tahvli rida arvestab ainult neid '
                    f'({T["osa"]["ai"]} tööandjat {T["osa"]["n"]}-st). Tabelis on kõik IT-kuulutused, ka need, kus tehisaru on ainult pealkirjas.'
                    if T["osa"]["loetav"] else "")
        ee = f"""
<p class="ps">CV.ee valdkonna Infotehnoloogia kuulutused {kp(T["kuupaev"])}: {T["it_kuulutusi"]} kuulutust, {T["it_tooandjaid"]} tööandjat. Loendatakse tööandjaid, sest üks tööandja võib anda kümneid kuulutusi.{loetav_l} Märksõnad pealkirjas ja tekstis, käsitsi kontrollimata. See näitab, mida tööandja kuulutuses nimetab, mitte mida arendajad tööl kasutavad. Andmeid kogutakse iga päev.</p>
{tabel(["Mida kuulutus nimetab", "Tööandjaid", "Kuulutusi"],
       [["<b>Tehisaru, kokku</b>", str(T["ai_mainib"]["tooandjaid"]), str(T["ai_mainib"]["kuulutusi"])],
        ["<b>Tehisarutööriist, kokku</b>", str(T["ai_toovahend_nimega"]["tooandjaid"]), str(T["ai_toovahend_nimega"]["kuulutusi"])]]
       + [[e(v["nimi"]), str(v["tooandjaid"]), str(v["kuulutusi"])] for v in sorted(T["vahendid"], key=lambda v: (-v["tooandjaid"], -v["kuulutusi"]))],
       pealdis="CV.ee IT-kuulutused, mis nimetavad tehisaru või tööriista", tel="1:40%")}
{allikarida([("CV.ee, valdkond Infotehnoloogia", "https://www.cv.ee/et/search", f"loetud {kp(T['kuupaev'])}")])}"""
    return tt.uksikasjad(list(ette) + [
        ("tv-ee-kuulutused", "Mida Eesti IT-kuulutused nimetavad?", "CV.ee, tööandjad ja kuulutused tööriistade kaupa", ee),
        ("tv-kasutus", "Kui paljud arendajad kasutavad tehisaru?", "Stack Overflow 2023–2026", kasutus),
        ("tv-kasurida", "Kui palju agente terminali laaditakse?", "npm allalaadimised kuus, see ei ole kasutajate arv", sec_kasurida(L)),
        ("tv-mudelid", "Kui suur osa mudelite liiklusest on programmeerimine?", "OpenRouter, üks vahendusplatvorm", mudelid),
        ("tv-lokaal", "Kas kasutatakse oma arvutis töötavaid mudeleid?", "esinduslikku numbrit pole", lokaal),
        ("tv-ei-tea", "Mida need numbrid ei näita?", "Eesti, kasutajate arv, valim", ei_tea),
    ]).replace('id="h-uksikasjad"', 'id="h-tv-uksikasjad"').replace('aria-labelledby="h-uksikasjad"', 'aria-labelledby="h-tv-uksikasjad"')


RYHMAD = ("1–5", "6–15", "16+")
JB_2026 = "https://blog.jetbrains.com/research/2026/11/state-of-developer-ecosystem-2026"
SLASHDATA = "https://www.slashdata.co/blog/ai-developer-tools-roi-experience"


def kogemus():
    """{(küsimus, näitaja, rühm): rida} failist sisu/so2026-kogemus.csv (sait/lae_so_kogemus.py, Stack Overflow toorandmed)."""
    out = {}
    for r in _loe("so2026-kogemus.csv"):
        if not r["url"].startswith("https://"):
            raise AndmeViga(f"sisu/so2026-kogemus.csv: real {r['naitaja']} puudub link")
        out[(r["kusimus"], r["naitaja"], r["ryhm"])] = {**r, "osa": float(r["osa"]), "valim": int(r["valim"])}
    return out


def sec_kogemus(K, U):
    """Kadri 27.11.2026: kas kogenud (senior) arendajad kasutavad teisi tööriistu kui teised?
    Stack Overflow ei avalda tööriistu staaži järgi; arvutasime toorandmetest (lae_so_kogemus.py). Kogu valimi arvud
    peavad klappima Stack Overflow' avaldatud arvudega, muidu on arvutus vale."""
    def o(kus, n, g):
        r = K.get((kus, n, g))
        if r is None:
            raise AndmeViga(f"sisu/so2026-kogemus.csv: puudub {kus} {n} {g}")
        return r
    avaldatud = _v(U, "Kasutab koodiassistenti või koodiagenti", SO, "2026")[0]
    if abs(o("AISelect", "Kasutab koodiassistenti või koodiagenti", "kõik")["osa"] - avaldatud) > 0.05:
        raise AndmeViga("Toorandmetest arvutatud koodiagentide osa ei klapi Stack Overflow' avaldatud arvuga")
    pea = "Kasutab koodiassistenti või koodiagenti"
    a = [o("AISelect", pea, g) for g in RYHMAD]
    if not (a[0]["osa"] < a[1]["osa"] and a[0]["osa"] < a[2]["osa"]):
        raise AndmeViga("Kogemuse pealkiri ütleb, et 1–5 aasta staažiga arendajad kasutavad koodiagente kõige vähem")
    ribad = lihtribad([(f"{g} aastat tööl", r["osa"], f"{pr(r['osa'])}%") for g, r in zip(RYHMAD, a)], 100, 20, fookus=0)
    def rida(kus, n, nimi=None):
        return [f"<b>{e(nimi or n)}</b>"] + [f"{pr(o(kus, n, g)['osa'], 0)}%" for g in RYHMAD]
    agendid = tabel(["Koodiagent", "1–5 a", "6–15 a", "16+ a"],
                    [rida("AICodeAgent", n, s) for n, s in [("Claude Code", None), ("GitHub Copilot", None), ("OpenAI Codex", None),
                                                           ("Cursor", None), ("Open Code", "OpenCode")]],
                    pealdis="Koodiagentide kasutajad tööstaaži järgi, %", tel="1:40%")
    ide = tabel(["Arenduskeskkond", "1–5 a", "6–15 a", "16+ a"],
                [rida("DevIDE", n, s) for n, s in [("Visual Studio Code", "VS Code"), ("Neovim", None), ("Zed", None),
                                                   ("Cursor", None), ("Visual Studio", None)]],
                pealdis="Arenduskeskkonna kasutajad tööstaaži järgi", tel="1:40%")
    cc = [o("AICodeAgent", "Claude Code", g)["osa"] for g in RYHMAD]
    if not cc[0] < min(cc[1:]):
        raise AndmeViga("Staaži plokk: Claude Code'i pealkiri eeldab, et alla kuueaastase staažiga kasutavad seda kõige vähem")
    nv = [o("DevIDE", "Neovim", g)["osa"] for g in RYHMAD]
    va = lambda kus, n: "; ".join(f"{g} a: {_tuh(o(kus, n, g)['valim'])}" for g in RYHMAD)  # noqa: E731
    return f"""
<section class="jaotis" id="kogemus" aria-labelledby="h-kogemus">
  <header>
    <h2 id="h-kogemus"><span class="kys">Kas kogenud arendajad kasutavad teisi tööriistu?</span> <b>Kogenumad kasutavad koodiagente sagedamini</b>: {pr(a[1]["osa"], 0)}% 6–15-aastase ja {pr(a[0]["osa"], 0)}% alla kuueaastase staažiga</h2>
    <p class="alam">Stack Overflow 2026, kõik vastajad, % igas staažirühmas. Staaž on aastad tööl, mitte ametinimetus (näiteks senior). Arvutused on seire tehtud toorandmetest; kõigi vastajate arvud klapivad Stack Overflow’ avaldatud arvudega.</p>
  </header>
  {ribad}
  <div class="g12">
    <section class="pn sp6" aria-label="Koodiagendid staaži järgi">
      <h3 class="gt">Claude Code’i kasutab {pr(cc[0], 0)}% alla kuueaastase ja {pr(min(cc[1:]), 0)}–{pr(max(cc[1:]), 0)}% pikema staažiga arendajatest</h3>
      <p class="ps">% koodiagendi kasutajatest. Copiloti ja Codexi kasutus staažist peaaegu ei sõltu.</p>
      {agendid}
    </section>
    <section class="pn sp6" aria-label="Arenduskeskkonnad staaži järgi">
      <h3 class="gt">Neovimi kasutab {pr(nv[0], 0)}% alla kuueaastase ja {pr(nv[2], 0)}% üle 15-aastase staažiga arendajatest</h3>
      <p class="ps">% arenduskeskkonna küsimusele vastanutest. Neovim on terminalis töötav redaktor.</p>
      {ide}
    </section>
  </div>
  {allikarida([("Stack Overflow Developer Survey 2026, toorandmed", o("AISelect", pea, "kõik")["url"], "kogutud 23.06–5.08.2026")])}
  <p class="allikas">Tehisarutööriistade küsimusele vastas {va("AISelect", pea)}. Vastajad osalesid omal soovil ja tulemusi ei kaaluta. Eestist vastas 35 inimest, seepärast Eesti jaotust ei näidata. Teised uuringud kogemuse kohta: JetBrainsi 2026. aasta küsitluses peab tehisarulahendust enda omast paremaks 60% 1–2 aasta ja 47% 16+ aasta kogemusega arendajatest (<a href="{JB_2026}">JetBrains</a>); SlashData 2026. aasta I kvartali uuringu järgi hoiab tehisaru kordusülesannetelt aega kokku 62%-l 16+ aasta ja 42%-l 0–2 aasta kogemusega arendajatest (<a href="{SLASHDATA}">SlashData</a>).</p>
</section>"""


def plokid(A, vaade):
    """Töö vaate plokid alamlehele too-toovahendid.html (järjekord: Kadri 28.11.2026, ettepanekud O1–O5).
    1.12.2026 (lehtede hindamine: leht alla 1 000 nähtava sõna): staaži ja redaktorite jaotis on klõpsu taga."""
    from abi import alam_h1
    U, L = uuring(), allalaadimised()
    alam_h1(vaade, "too-toovahendid.html", h1(U))
    return [
        ("tv-tahvel", [("tv-tahvel", "Kokkuvõte")], tahvel(U, A)),
        ("tv-ajastud", [("ajastud", "Enne ja nüüd")], ajastud(U)),
        ("tv-agendid", [("agendid", "Agendid")], sec_agendid(U)),
        # Ring 7 (Kadri 1.12.2026, oskuste katselehe F2 ja D2): maailma pingerida ja Eesti tööandjad kõrval
        ("tv-maailm", [("maailm-tooriistad", "Maailma pingerida")], oskused_maailm.sec_maailm(A)),
        ("tv-too-sisu", [("too-sisu", "Töö sisu")], too_sisu(U)),
        ("tv-uksikasjad", [("h-tv-uksikasjad", "Üksikasjad")], uksikasjad(U, L, A, ette=[
            ("tv-kogemus", "Kas kogenud arendajad kasutavad teisi tööriistu?", "Stack Overflow 2026, staaži järgi", sec_kogemus(kogemus(), U)),
            ("tv-ide", "Millised redaktorid kasvasid ja millised kahanesid?", "Stack Overflow, muutus aastate vahel", redaktorid(U)),
        ])),
    ]


def avalehe_kaart():
    """O6 (Kadri 28.11.2026): Töö avalehel väike kaart alamlehele, et lugeja selle leiaks."""
    U = uuring()
    p1, _ = _v(U, "Agendi alustatud PR-id GitHubis", GH, "2026", "september")
    return (f'<p class="lk-kaart"><a href="too-toovahendid.html"><b>Arendajate tööriistad: mis kasvab, mis kahaneb</b>'
            f'<span>GitHubis alustas agent septembris 2026 üle {pr(p1, 0)}% koodimuudatustest. Vaata, millised tööriistad '
            f'kasvavad, millised taanduvad ja mida see arendaja tööle tähendab.</span></a></p>')
