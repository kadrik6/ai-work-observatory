"""„Oma ettevõte“: e-residentide ettevõtted kõigi registreerimiste kõrval (ring 6; Kadri 1.12.2026: „kui on eri
näitajad siis kõik peaks olema esindatud“). Katselehe variandid A (aasta kaupa), B (kvartali kaupa) ja D (kodakondsus
ja tegevusala).

Andmed: sisu/e-residentsus.json (lae_e_residentsus.py, e-residentsuse programmi andmelaud) ja sisu/ettevotlus.json
(Statistikaamet ER033). Kaks allikat loevad ettevõtteid eri moodi, seepärast:
  - tulbad on kõrvuti, mitte üksteise sees, ja joonisel osakaalu ei ole;
  - osakaal on tekstis täisarvuna sõnaga „umbes“ ja märkega „seire hinnang“;
  - võrreldakse ainult ajavahemikku, mis on mõlemas allikas olemas (yhine_aeg).
Kuu silt andmelaual tähendab kuu algust (kontroll: lae_e_residentsus.py päis).
"""
import json
from pathlib import Path

from andmekiht import AndmeViga
from komponendid import allikarida, e, kp, pr

SISU = Path(__file__).resolve().parent / "sisu"
NB = " "
KV_SONA = {1: "esimese kvartaliga", 2: "poole aastaga", 3: "üheksa kuuga", 4: "aastaga"}
KV_OM = {1: "esimese kvartali", 2: "poole aasta", 3: "üheksa kuu", 4: "aasta"}
KV_ROOMA = {1: "I", 2: "II", 3: "III", 4: "IV"}
B_ALGUS = 2021  # katselehe variant B: kvartalid alates 2021

# Programmi enda laused: ei uuene ise, kuupäev on juures
PROGRAMM = {"url": "https://www.e-resident.gov.ee/blog/posts/e-residents-generated-record-state-revenue-2025/", "kuup": "2026-02-06"}

RIIK = {"Spain": "Hispaania", "Ukraine": "Ukraina", "Germany": "Saksamaa", "Turkey": "Türgi", "France": "Prantsusmaa", "Italy": "Itaalia",
        "Russia": "Venemaa", "United Kingdom": "Ühendkuningriik", "India": "India", "Finland": "Soome", "United States": "USA",
        "Latvia": "Läti", "China": "Hiina", "Poland": "Poola", "Netherlands": "Holland", "Japan": "Jaapan", "Portugal": "Portugal",
        "Brazil": "Brasiilia", "Belarus": "Valgevene", "Sweden": "Rootsi", "Lithuania": "Leedu", "Romania": "Rumeenia",
        "Greece": "Kreeka", "Hungary": "Ungari", "Belgium": "Belgia", "Switzerland": "Šveits", "Canada": "Kanada",
        "Pakistan": "Pakistan", "Egypt": "Egiptus", "Bulgaria": "Bulgaaria", "Iran": "Iraan", "South Korea": "Lõuna-Korea",
        "Austria": "Austria", "Ireland": "Iirimaa", "Czech Republic": "Tšehhi", "Israel": "Iisrael", "Australia": "Austraalia"}
ALA = {"Computer programming, consultancy and related activities": "Programmeerimine ja IT-nõustamine",
       "Activities of head offices and management consultancy": "Peakontorite tegevus ja juhtimisnõustamine",
       "Retail trade": "Jaekaubandus", "Wholesale trade": "Hulgikaubandus", "Publishing activities": "Kirjastamine",
       "Computing infrastructure, data processing, hosting and other information service activities": "Andmetöötlus, veebimajutus ja muud infoteenused",
       "Financial service activities, except insurance and pension funding": "Finantsteenused (v.a kindlustus ja pensionifondid)",
       "Activities of advertising, market research and public relations": "Reklaam, turu-uuringud ja suhtekorraldus",
       "Other professional, scientific and technical activities": "Muu kutse-, teadus- ja tehnikaalane tegevus",
       "Education": "Haridus", "Architectural and engineering activities; technical testing and analysis": "Arhitekti- ja inseneritegevus",
       "Office administrative, office support and other business support activities": "Büroohaldus ja muu äritegevust abistav tegevus",
       "Telecommunication": "Telekommunikatsioon", "": "Tegevusala määramata"}


def _arvt(n):
    # neljakohalist arvu tekstis ei liigendata (õigekirja põhireeglid R36; sama mis ettevotlus._arvt)
    return f"{n:,.0f}".replace(",", NB) if abs(n) >= 10000 else f"{n:.0f}"


def _nimi(sonastik, ingl):
    """Eestikeelne nimi; tundmatu jääb inglise keeles ja saab keelemärgi (uus riik esikümnes ei peata ehitust)."""
    return e(sonastik[ingl]) if ingl in sonastik else f'<span lang="en">{e(ingl)}</span>'


def lae():
    f = SISU / "e-residentsus.json"
    if not f.exists():
        raise AndmeViga("E-residentide plokk vajab faili sisu/e-residentsus.json (python3 sait/lae_e_residentsus.py)")
    return json.loads(f.read_text(encoding="utf-8"))


def _seis(kuud, aasta, kvartali_algus):
    """Ettevõtete koguarv kvartali esimesel päeval; kvartal 5 = järgmise aasta I kvartal."""
    a, q = (aasta + 1, 1) if kvartali_algus == 5 else (aasta, kvartali_algus)
    return kuud.get(f"{a}-{3 * (q - 1) + 1:02d}")


def kvartalis(kuud, aasta, q):
    a, b = _seis(kuud, aasta, q), _seis(kuud, aasta, q + 1)
    return None if a is None or b is None else b - a


def yhine_aeg(kuud, Q):
    """Uusim aasta ja kvartalite arv (aasta algusest), mis on kolme aasta kohta olemas mõlemas allikas.
    Andmelaud ja Statistikaamet uuenevad eri ajal: joonis ei tohi võrrelda eri pikkusega ajavahemikke."""
    uusim = int(max(Q)[:4])
    for aasta in (uusim, uusim - 1):
        for n in (4, 3, 2, 1):
            aastad = (aasta - 2, aasta - 1, aasta)
            if all(f"{a}Q{q}" in Q for a in aastad for q in range(1, n + 1)) and \
                    all(kvartalis(kuud, a, q) is not None for a in aastad for q in range(1, n + 1)):
                return aasta, n
    raise AndmeViga("E-residentide ja kõigi registreerimiste kohta ei ole ühist ajavahemikku (ER033 ja e-residentsuse andmelaud)")


def andmed(R, T):
    """Arvud, millele joonised ja laused toetuvad. Iga lause eeldus on siin kontrollitud."""
    kuud, Q = R["kuud"], T["er033"]["kvartalid"]
    aasta, n = yhine_aeg(kuud, Q)
    read = []
    for a in (aasta - 2, aasta - 1, aasta):
        koik = sum(Q[f"{a}Q{q}"]["TOTAL"] for q in range(1, n + 1))
        eres = sum(kvartalis(kuud, a, q) for q in range(1, n + 1))
        if not 0 < eres < koik:
            raise AndmeViga(f"E-residentide ettevõtteid ({eres}) peab olema vähem kui kõiki registreerimisi ({koik}), aasta {a}")
        read.append({"a": a, "koik": koik, "eres": eres, "osa": eres / koik * 100})
    eel, uus = read[-2], read[-1]
    d_koik, d_eres = uus["koik"] - eel["koik"], uus["eres"] - eel["eres"]
    kasvu_osa = d_eres / d_koik * 100 if d_koik > 0 and 0 < d_eres <= d_koik else None
    kv = []
    for a in range(B_ALGUS, int(max(Q)[:4]) + 1):
        for q in range(1, 5):
            k, er = Q.get(f"{a}Q{q}", {}).get("TOTAL"), kvartalis(kuud, a, q)
            if k is not None and er is not None:
                kv.append({"a": a, "q": q, "koik": k, "eres": er})
    if len(kv) < 8:
        raise AndmeViga("Kvartalite joonis vajab vähemalt kahe aasta andmeid mõlemast allikast")
    viimane = max(kuud)
    kokku = kuud[viimane]
    alad_summa = sum(r["arv"] for r in R["alad"])
    return {"aasta": aasta, "n": n, "read": read, "kasvu_osa": kasvu_osa, "kv": kv, "kokku": kokku,
            "seis": f"{viimane}-01", "uuendatud": R["uuendatud"], "riigid": R["riigid"][:10], "riike": len(R["riigid"]),
            "riikide_summa": sum(r["ettevotteid"] for r in R["riigid"]), "alad": R["alad"][:8], "alad_summa": alad_summa}


def _ribad(read, lopp, samm, klass=""):
    """Tulbad nullist. read: [(sildi html, väärtus, tekst, fookus, rühma algus)]."""
    out = [f'<div class="ribad lihtne er-r {klass}" aria-hidden="true">']
    for silt, v, tekst, fookus, algus in read:
        out.append(f'<div class="rida{" fookus" if fookus else ""}{" er-alg" if algus else ""}"><span class="n">{silt}</span><span class="rada">'
                   f'<span class="tulp" style="width:{min(v, lopp) / lopp * 100:.2f}%"></span></span><span class="v">{e(tekst)}</span></div>')
    tick = "".join(f'<span style="left:{x / lopp * 100:.2f}%">{_arvt(x)}</span>' for x in range(0, int(lopp) + 1, samm))
    out.append(f'<div class="telg" aria-hidden="true"><span></span><span class="rada">{tick}</span><span></span></div></div>')
    return "".join(out)


def _samm(suurim):
    for s in (1000, 2000, 5000, 10000, 20000):
        if suurim / s <= 5:
            return s
    return 50000


def allikas(X, T):
    return allikarida([("Statistikaamet ER033", T["er033"]["url"], f"registreeritud uued ettevõtted koos FIE-dega, uuendatud {kp(T['er033']['uuendatud'])}"),
                       ("e-residentsuse programmi andmelaud", lae()["url"], f"seis {kp(X['seis'])}, uuendatud {kp(X['uuendatud'])}")])


def joonis_a(X, T):
    """Variant A: kolm aastat, sama ajavahemik; kõik registreerimised ja e-residentide ettevõtted kõrvuti."""
    eel, uus = X["read"][-2], X["read"][-1]
    read = []
    for r in X["read"]:
        read.append((f'{r["a"]} kõik', r["koik"], _arvt(r["koik"]), False, True))
        read.append(("e-residentide", r["eres"], _arvt(r["eres"]), r is uus, False))
    suurim = max(r["koik"] for r in X["read"])
    samm = _samm(suurim)
    kirjeldus = "; ".join(f'{r["a"]}: kõik {_arvt(r["koik"])}, e-residentide {_arvt(r["eres"])}' for r in X["read"])
    hinnang = (f'<b>Seire hinnang:</b> e-residentide ettevõtteid on {uus["a"]}. aasta {KV_OM[X["n"]]} registreerimiste seas umbes '
               f'{pr(uus["osa"], 0)}% ({X["read"][0]["a"]}. aastal umbes {pr(X["read"][0]["osa"], 0)}%)'
               + (f' ja aastasest kasvust umbes {pr(X["kasvu_osa"], 0)}%' if X["kasvu_osa"] is not None else "")
               + '. Kaks allikat loendavad ettevõtteid erinevalt, mistõttu on see suurusjärk, mitte täpne osakaal. '
               f'Programmi enda sõnul asutavad e-residendid aastas iga viienda uue Eesti ettevõtte '
               f'(<a href="{PROGRAMM["url"]}">e-residentsuse programm, {kp(PROGRAMM["kuup"])}</a>).')
    return f"""
  <figure class="er-a" id="e-residendid">
    <h3 class="gt">{uus["a"]}. aasta {KV_SONA[X["n"]]} registreeriti {_arvt(uus["koik"])} ettevõtet, aasta varem {_arvt(eel["koik"])}; e-residentide ettevõtteid lisandus samal ajal {_arvt(uus["eres"])}, aasta varem {_arvt(eel["eres"])}</h3>
    <p class="ps">Uued ettevõtted aasta algusest {KV_ROOMA[X["n"]]} kvartali lõpuni: kõik registreerimised (Statistikaamet) ja e-residentide ettevõtted (e-residentsuse programm)</p>
    {_ribad(read, suurim * 1.08, samm)}
    <p class="peidus">{e(kirjeldus)}</p>
    <p class="ev-hoiatus">{hinnang}</p>
    {allikas(X, T)}
  </figure>"""


def _kv_svg(X, W, kitsas):
    """Variant B: kaks joont kvartali kaupa. Telg algab nullist; sildid on joone lõpus (legendi pole)."""
    kv = X["kv"]
    H, L, R_, Tp, B = (230, 38, 12, 30, 24) if kitsas else (260, 46, 132, 14, 26)
    ymax = max(r["koik"] for r in kv) * 1.08
    Xp = lambda i: L + i / (len(kv) - 1) * (W - L - R_)  # noqa: E731
    Y = lambda v: Tp + (1 - v / ymax) * (H - Tp - B)  # noqa: E731
    samm = _samm(ymax)
    out = []
    for t in range(0, int(ymax) + 1, samm):
        out.append(f'<line class="mv-gr" x1="{L}" x2="{W - R_}" y1="{Y(t):.1f}" y2="{Y(t):.1f}"/>'
                   f'<text class="mv-tx" x="{L - 6}" y="{Y(t) + 4:.1f}" text-anchor="end">{_arvt(t)}</text>')
    for i, r in enumerate(kv):
        if r["q"] == 1 and (not kitsas or (r["a"] - kv[0]["a"]) % 2 == 0):
            out.append(f'<text class="mv-tx" x="{Xp(i):.1f}" y="{H - 6}" text-anchor="{"start" if i == 0 else "middle"}">{r["a"]}</text>')
    for voti, klass in (("koik", "er-j"), ("eres", "er-j f")):
        pts = " ".join(f'{Xp(i):.1f},{Y(r[voti]):.1f}' for i, r in enumerate(kv))
        out.append(f'<polyline class="{klass}" points="{pts}"/>')
    v = kv[-1]
    if kitsas:  # kitsal ekraanil on sildid joonise kohal, mitte joone järel
        out.append(f'<text class="mv-tx t" x="{L}" y="12">Kõik: {_arvt(v["koik"])}</text>'
                   f'<text class="mv-tx f" x="{W - R_}" y="12" text-anchor="end">E-residentide: {_arvt(v["eres"])}</text>')
    else:
        out.append(f'<text class="mv-tx t" x="{Xp(len(kv) - 1) + 8:.1f}" y="{Y(v["koik"]) + 4:.1f}">{_arvt(v["koik"])} kõik</text>'
                   f'<text class="mv-tx f" x="{Xp(len(kv) - 1) + 8:.1f}" y="{Y(v["eres"]) + 4:.1f}">{_arvt(v["eres"])} e-residentide</text>')
    silt = (f'Uued ettevõtted kvartalis {kv[0]["a"]}–{v["a"]}. Viimane kvartal: kõik {_arvt(v["koik"])}, e-residentide {_arvt(v["eres"])}.')
    return f'<svg class="mv-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{e(silt)}">{"".join(out)}</svg>'


def joonis_b(X, T):
    """Variant B klõpsu taga: sama võrdlus kvartali kaupa. Lause võrdleb sama kvartalit, sest arv kõigub kvartaliti."""
    kv = X["kv"]
    v = kv[-1]
    sama = {(r["a"], r["q"]): r for r in kv}
    varem = sama.get((v["a"] - 2, v["q"]))
    if varem is None:
        raise AndmeViga("Kvartalite joonise lause vajab sama kvartalit kaks aastat varem")
    qn = f'{KV_ROOMA[v["q"]]} kvartalis'
    return f"""
  <details class="ev-uks er-b"><summary>Sama võrdlus kvartali kaupa ({kv[0]["a"]}–{v["a"]})</summary>
    <h3 class="gt">{v["a"]}. aasta {qn} lisandus {_arvt(v["eres"])} e-residentide ettevõtet, kaks aastat varem {_arvt(varem["eres"])}; kõiki registreerimisi oli samades kvartalites {_arvt(v["koik"])} ja {_arvt(varem["koik"])}</h3>
    <div class="mv-lai">{_kv_svg(X, 660, False)}</div><div class="mv-kitsas">{_kv_svg(X, 330, True)}</div>
    <p class="ps">Registreerimiste arv kõigub kvartaliti, seepärast on pealkirjas kõrvuti sama kvartal eri aastatel.</p>
    {allikas(X, T)}
  </details>"""


def plokk_d(X):
    """Variant D klõpsu taga: kodakondsus ja tegevusala kogu programmi aja kohta (seis, mitte ühe aasta voog)."""
    r_suurim = X["riigid"][0]["ettevotteid"]
    riigid = [(_nimi(RIIK, r["riik"]), r["ettevotteid"], _arvt(r["ettevotteid"]), i == 0, False) for i, r in enumerate(X["riigid"])]
    a_suurim = X["alad"][0]["arv"]
    alad = [(_nimi(ALA, r["nimi"]), r["arv"], _arvt(r["arv"]), i == 0, False) for i, r in enumerate(X["alad"])]
    kolm = ", ".join(_nimi(RIIK, r["riik"]) for r in X["riigid"][:2]) + " või " + _nimi(RIIK, X["riigid"][2]["riik"])
    ala0 = X["alad"][0]
    ala_nimi = _nimi(ALA, ala0["nimi"])
    ala_nimi = ala_nimi[0].lower() + ala_nimi[1:] if ala0["nimi"] in ALA else ala_nimi
    mitu = (f' Riikide arvude summa ({_arvt(X["riikide_summa"])}) on suurem kui ettevõtete koguarv: mitme asutajaga ettevõte võib olla mitme riigi all.'
            if X["riikide_summa"] > X["kokku"] else "")
    return f"""
  <details class="ev-uks er-d" id="e-residentide-ettevotted"><summary>Kes on e-residentide ettevõtete taga: kodakondsus ja tegevusala</summary>
    <p>Need arvud on seis kogu programmi aja kohta (2014. aasta lõpust kuni {kp(X["seis"])}), mitte ühe aasta lisandumine: kokku {_arvt(X["kokku"])} ettevõtet.
    Programmi mõjuarvutuses on e-residendi ettevõte see, mille e-resident asutas või kus ta sai rolli 90 päeva jooksul pärast asutamist
    (<a href="{PROGRAMM["url"]}">e-residentsuse programm, {kp(PROGRAMM["kuup"])}</a>); andmelaud oma määratlust ei kirjelda.</p>
    <div class="kaks vordne">
      <figure><h3 class="gt">Kõige rohkem ettevõtteid on e-residentidel, kelle kodakondsus on {kolm}</h3>
        <p class="ps">Ettevõtteid asutaja kodakondsuse järgi, kümme suurimat {X["riike"]} riigist</p>
        {_ribad(riigid, r_suurim * 1.08, _samm(r_suurim), "er-riik")}
        <p class="ps">{mitu.strip()}</p>
      </figure>
      <figure><h3 class="gt">Suurim tegevusala on {ala_nimi}: {_arvt(ala0["arv"])} ettevõtet ehk {pr(ala0["arv"] / X["alad_summa"] * 100, 0)}%</h3>
        <p class="ps">Ettevõtteid tegevusala järgi, kaheksa suurimat</p>
        {_ribad(alad, a_suurim * 1.08, _samm(a_suurim), "er-ala")}
      </figure>
    </div>
    {allikarida([("e-residentsuse programmi andmelaud", lae()["url"], f"seis {kp(X['seis'])}, uuendatud {kp(X['uuendatud'])}")])}
  </details>"""
