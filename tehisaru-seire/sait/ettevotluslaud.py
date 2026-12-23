"""Ettevõtluse töölaud (ring 19; Kadri 2.12.2026 13:02 „Loo ettevõtluse andmete jaoks ka eraldi töölaud“).

Lugeja küsimus: kas oma ettevõte on Eestis praegu reaalne suund ja kes seda teevad. Sisu, arvud ja lõksud on kirjas projekti
kaustas seire-leiud/uued-ettevotted/ettevotluse-laud.md.

Kaks vaadet nagu analüüsilaual:
- Eesti: uued ettevõtted ja e-residentide osa (variant A, kvartalid klõpsu taga), millistel aladel registreerimine kasvab,
  kes alustab (kolm joonist, samad mis lehel „Oma ettevõte“), Eesti osanikega uued ettevõtted, e-residentide kodakondsused ja
  alad (klõpsu taga) ning kuupäevaga signaalid.
- Võrdlus ELiga: kaks aastate joontega pingerida (mikroettevõtete osa hõivest, palgatöötajateta ettevõtjad).

Laused arvutatakse andmetest; AndmeViga peatab ehituse, kui andmed lauset enam ei toeta. Teised riigid on ainult
võrdluse vaates (Kadri 30.11.2026). Eurostati kood EL on Kreeka; ELi keskmine on EU27_2020 (sisu/el-keskmised.json).
"""
import datetime
import json
from pathlib import Path

import eresidendid as er
import ettevotlus as ev
from abi import a
from analuusilaud import koha_lause, paneel
from andmekiht import AndmeViga
from komponendid import e, kp, lihtribad, pr

EESTIAI_KOKKUVOTE = "https://eesti.ai/sites/default/files/documents/2026-12/Eesti.ai%20projektide%20kokkuv%C3%B5te%2010.12.2026.pdf"

SISU = Path(__file__).resolve().parent / "sisu"
ALAD = (("eesti", "Eesti"), ("vordlus", "Võrdlus ELiga"))
KV_ROOMA = {1: "I", 2: "I–II", 3: "I–III", 4: "I–IV"}
_arvt = ev._arvt

# Kuupäevaga signaalid (reegel „praegu, mitte ainult eelmine aasta“): otsused ja teated, mida registreerimiste statistika ei näita.
# Uuemad üleval. Need ei uuene ise; iga rea juures on allika kuupäev. ERR-i 15.9.2026 teade e-residentide ettevõtetest ei ole siin:
# sama ajavahemik on paneelis „Uued ettevõtted“ programmi andmelaualt täpsemalt (seis 1.10.2026).
SIGNAALID = (
    # Töötukassa enda lehte siin ei lingita: toetuste tegevuslingid on ainult „Kus on võimalus?“ lehtedel (test_voimalus)
    ("2026-04-01", "Töötukassa ettevõtluse alustamise toetus (kuni 6000 eurot) lõppes; valitsuse teate järgi kasutas seda 0,4% töötutest. "
                   "Alustajaid toetab edaspidi Ettevõtluse ja Innovatsiooni Sihtasutus.", "Lõunaeestlane, 15.01.2026",
     "https://lounaeestlane.ee/aprillis-lopetab-tootukassa-ettevotlustoe-dubleerimise"),
    ("2025-11-06", f"Ettevõtluskontot kasutas {ev.ETTEVOTLUSKONTO['seis']} seisuga {_arvt(ev.ETTEVOTLUSKONTO['arv'])} inimest, neist "
                   f"{ev.ETTEVOTLUSKONTO['noori']} olid 21–30-aastased.", "Maksu- ja Tolliamet", ev.ETTEVOTLUSKONTO["url"]),
)


def _keskmised():
    f = SISU / "el-keskmised.json"
    if not f.exists():
        raise AndmeViga("Ettevõtluse töölaud vajab faili sisu/el-keskmised.json (python3 sait/lae_el_jarjestus.py)")
    return json.loads(f.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- Eesti

def uued(T, X):
    """Variant A (registreerimised ja e-residentide ettevõtted kõrvuti), variant B klõpsu taga."""
    import re
    fa = er.joonis_a(X, T).replace('<figure class="er-a" id="e-residendid">', '<figure class="er-a">')
    m = re.search(r'<h3 class="gt">(.*?)</h3>', fa)
    sisu = fa.replace(m.group(0), "", 1) + er.joonis_b(X, T)
    eel, uus = X["read"][-2], X["read"][-1]
    pealk = (f"Uusi ettevõtteid registreeriti {uus['a']}. aasta {KV_ROOMA[X['n']]} kvartalis {pr((uus['koik'] / eel['koik'] - 1) * 100)}% "
             f"rohkem kui aasta varem")
    if uus["koik"] <= eel["koik"]:
        pealk = f"Uusi ettevõtteid registreeriti {uus['a']}. aasta {KV_ROOMA[X['n']]} kvartalis vähem kui aasta varem"
    return paneel("l-uued", 7, pealk, "kõik registreerimised ja e-residentide ettevõtted", sisu, vastus=m.group(1) + ".")


def alad(T):
    """ER033: kasv kolmes rühmas (programmeerimine, muu info ja side, kõik teised alad), sama ajavahemik kahel aastal."""
    Q = T["er033"]["kvartalid"]
    aasta = max(Q)[:4]
    eel = str(int(aasta) - 1)
    kv = [q for q in range(1, 5) if f"{aasta}Q{q}" in Q]
    if any(f"{eel}Q{q}" not in Q for q in kv):
        raise AndmeViga("ER033: eelmise aasta samad kvartalid puuduvad")
    s = {y: {k: sum(Q[f"{y}Q{q}"][k] for q in kv) for k in ("TOTAL", "J", "J62")} for y in (eel, aasta)}
    ryhmad = [("Programmeerimine", s[eel]["J62"], s[aasta]["J62"]),
              ("Muu info ja side", s[eel]["J"] - s[eel]["J62"], s[aasta]["J"] - s[aasta]["J62"]),
              ("Teised alad", s[eel]["TOTAL"] - s[eel]["J"], s[aasta]["TOTAL"] - s[aasta]["J"])]
    d_koik = s[aasta]["TOTAL"] - s[eel]["TOTAL"]
    d_j = s[aasta]["J"] - s[eel]["J"]
    suurim = max(max(0, b - a_) for _, a_, b in ryhmad) or 1
    samm = next((x for x in (100, 250, 500, 1000, 2500, 5000) if suurim / x <= 2.5), 10000)  # kuni neli telje silti (telefon)
    lopp = (suurim // samm + 1) * samm
    mark = lambda x: "+" if x >= 0 else "−"  # noqa: E731
    read = [(n, max(0, b - a_), f"{mark(b - a_)}{_arvt(abs(b - a_))}") for n, a_, b in ryhmad]
    tabel_ = "; ".join(f"{n.lower() if i else n} {_arvt(a_)} → {_arvt(b)} ({mark(b - a_)}{pr(abs(b / a_ - 1) * 100, 0)}%)"
                       for i, (n, a_, b) in enumerate(ryhmad))
    kv_t = f"{KV_ROOMA[len(kv)]} kvartal"
    if d_koik > 0 and d_j > 0:
        pealk = f"Info ja side andis {pr(d_j / d_koik * 100, 0)}% uute ettevõtete kasvust"
        vastus = (f"Kõiki registreerimisi oli {aasta}. aasta {kv_t}is {_arvt(d_koik)} rohkem kui aasta varem; info ja side alal "
                  f"{_arvt(d_j)} rohkem. Osakaalud ei liitu e-residentide osaga: sama ettevõte võib olla mõlemas.")
    else:
        pealk = f"Registreerimiste muutus alade kaupa, {aasta}. aasta {kv_t} võrreldes aasta varasemaga"
        vastus = f"Kõigi registreerimiste muutus: {'+' if d_koik >= 0 else '−'}{_arvt(abs(d_koik))}."
    sisu = (f'<p class="ps">Uued registreeritud ettevõtted koos FIE-dega: muutus {eel} → {aasta}, {kv_t} (tulp näitab juurdekasvu; langus on tekstis)</p>'
            + lihtribad(read, lopp, samm=samm, uhik="", fookus=0)
            + f'<p class="ps">{tabel_}. „Programmeerimine“ on EMTAK-i jagu J62: programmeerimine, IT-nõustamine ja nendega seotud tegevus.</p>'
            + '<p class="ps">Tegevusala on see, mille ettevõte registreerimisel märkis; tehisaru koodi tegevusalade loendis (EMTAK) ei ole.</p>')
    return paneel("l-alad", 5, pealk, f"{kv_t}, {eel} → {aasta}", sisu, vastus=vastus,
                  allikas=f'Allikas: {a(T["er033"]["url"], "Statistikaamet ER033")}, uuendatud {kp(T["er033"]["uuendatud"])}.')


def kes(T):
    """Kolm joonist lehelt „Oma ettevõte“ (ettevotlus.osad): sama lause mõlemal lehel."""
    O = ev.osad(T)
    D = O["D"]
    a0, a1 = D["a0"], D["a1"]
    p1 = paneel("l-yksi", 4, O["gt1"], "palgatöötajateta ja teisi palkavad ettevõtjad, % hõivatutest",
                O["g1"] + f'<p class="ps">{O["m1"]} Aasta {a1} keskmine: {_arvt(O["n1"])} palgatöötajateta ettevõtjat ({pr(D["yksi"][a1])}%), '
                f'{a0}. aastal {_arvt(O["n0"])}.</p>')
    # sama joonis mis lehel „Oma ettevõte“, aga laua kitsamas paneelis on telje samm 25, et sildid ei kattuks
    g2 = lihtribad([(f"Eesti {D['s0']}", D["osa"]("EE", D["s0"]), None), (f"Eesti {D['s1']}", D["osa"]("EE", D["s1"]), None)], 50, samm=25, fookus=1, k=1)
    p2 = paneel("l-mikro", 4, O["gt2"], "kuni 9 hõivatuga ettevõtetes, % hõivatutest", g2)
    p3 = paneel("l-teine", 4, O["gt3"], "palgatöötajad, kelle teine töö on ettevõtja, % hõivatutest", O["g3"])
    # allikarida on paneeli sees (ettevotlus.osad annab valmis rea)
    return [p.replace("</section>", al + "</section>") for p, al in ((p1, O["a1"]), (p2, O["a2"]), (p3, O["a3"]))]


def osanikud(T):
    """TKS05: Eesti osanikega uued ettevõtted aastas ja naiste asutatud ettevõtete osa."""
    tk = T["tks05"]
    A_, N = tk["aastad"], tk.get("naised_pc")
    if not N:
        raise AndmeViga("ettevotlus.json: TKS05 naiste osa puudub; käivita python3 sait/lae_ettevotlus.py")
    y0, y1 = "2015", max(A_, key=int)
    arv = {y: v / 1000 for y, v in A_.items() if int(y) >= int(y0)}
    osa = {y: v for y, v in N.items() if int(y) >= int(y0)}
    g1 = ev.joon([("tuhat", arv, True)], uhik="")
    g2 = ev.joon([("naised", osa, True)])
    pealk = f"Eesti osanikega ettevõtteid asutati {y1}. aastal {_arvt(A_[y1])}, {y0}. aastal {_arvt(A_[y0])}"
    vastus = (f"Naiste asutatud ettevõtete osa (Statistikaameti rühm „Naised“) oli {y1}. aastal <b>{pr(N[y1])}%</b>, {y0}. aastal {pr(N[y0])}%. "
              f"{int(y1) + 1}. aasta arvud avaldatakse {int(y1) + 2}. aasta suvel.")
    sisu = (f'<div class="kaks vordne"><figure><p class="ps">Asutatud ettevõtted aastas, tuhat</p>{g1}</figure>'
            f'<figure><p class="ps">Naiste asutatud ettevõtete osa, %</p>{g2}</figure></div>')
    return paneel("l-osanikud", 12, pealk, f"{y0}–{y1}", sisu, vastus=vastus,
                  allikas=f'Allikas: {a(tk["url"], "Statistikaamet TKS05")}, uuendatud {kp(tk["uuendatud"])}. FIE-d ei ole sees.')


def eresidendid(X):
    R = X["riigid"]
    kolm = ", ".join(er._nimi(er.RIIK, r["riik"]) for r in R[:2]) + " või " + er._nimi(er.RIIK, R[2]["riik"])
    ala0 = X["alad"][0]
    ala = er._nimi(er.ALA, ala0["nimi"])
    ala = ala[0].lower() + ala[1:] if ala0["nimi"] in er.ALA else ala
    pealk = f"E-residendid on asutanud kokku {_arvt(X['kokku'])} Eesti ettevõtet"
    vastus = (f"Seis {kp(X['seis'])}, kogu programmi aja kohta. Kõige rohkem ettevõtteid on inimestel, kelle kodakondsus on {kolm}; "
              f"suurim tegevusala on {ala}.")
    d = er.plokk_d(X).replace(f': kokku {_arvt(X["kokku"])} ettevõtet.', ".", 1)
    return paneel("l-eres", 6, pealk, "kodakondsus ja tegevusala", d, vastus=vastus,
                  allikas=f'Allikas: {a(er.lae()["url"], "e-residentsuse programmi andmelaud")}, seis {kp(X["seis"])}.')


def signaalid():
    """Pealkiri on uusim otsus; loendis on ülejäänud teated (sama lause ei ole kaks korda)."""
    tana = datetime.date.today().isoformat()
    R = sorted((r for r in SIGNAALID if r[0] <= tana), reverse=True)
    d0, t0, al0, u0 = R[0]
    esimene, _, lisa = t0.partition("; ")
    read = "".join(f'<li><time datetime="{d}">{kp(d)}</time> {t} <span class="allikas">{a(u, al)}</span></li>' for d, t, al, u in R[1:])
    return paneel("l-signaalid", 6, f"{kp(d0)}: {esimene.rstrip('.')}", "otsused ja teated, mida registreerimiste statistika ei näita",
                  (f'<ul class="sig">{read}</ul>' if read else ""),
                  vastus=f"{lisa[:1].upper() + lisa[1:]} ({a(u0, al0)}) Need on otsused ja teated, mitte statistika: ettevõtete registreerimine ei ütle, "
                         "kas asutaja tuli töötusest või palgatöö kõrvalt.")


# Kadri otsus O4 (15.12.2026, „I accepted everything you suggested“): ettevõtja näeb oma tegevusala ja suurusklassi
# tehisaru kasutust. Statistikaameti IT1490 (EMTAK 2025) tegevusalad lugeja keeles; ICT kokku jääb valikust välja, sest
# see liidab teisi ridu (C26, J, K, T951). Tegevusala ja suuruse ristlõiget ei näidata (väike valim, sama reegel mis laadijas).
IT1490_ALAD = {
    "C": "Töötlev tööstus kokku", "C10_C11": "Toiduained ja joogid", "C13-C15": "Tekstiil, rõivad ja nahktooted",
    "C16-C18": "Puit, paber ja trükindus", "C19-C23": "Keemia, kumm, plast ja mineraaltooted",
    "C24_C25": "Metall ja metalltooted", "C26": "Arvutid, elektroonika ja optika", "C27_C28": "Elektriseadmed ja masinad",
    "C29_C30": "Mootorsõidukid ja muud sõidukid", "C31-C33": "Mööbel, muu tootmine, masinate remont",
    "D": "Energeetika", "E": "Vesi ja jäätmed", "F": "Ehitus", "G": "Hulgi- ja jaekaubandus", "H": "Veondus ja laondus",
    "I": "Majutus ja toitlustus", "J": "Kirjastamine, ringhääling ja sisu tootmine",
    "K": "Side, programmeerimine ja muu infoalane tegevus", "M": "Kinnisvara", "N": "Kutse-, teadus- ja tehnikaalane tegevus",
    "O": "Haldus- ja abitegevused", "T951": "Arvutite ja sideseadmete parandus",
}
IT1490_SUURUSED = {"10-19": "10–19 hõivatut", "20-49": "20–49 hõivatut", "50-99": "50–99 hõivatut",
                   "100-249": "100–249 hõivatut", "GE250": "250 ja rohkem hõivatut"}


def minu_ala_andmed(A):
    """IT1490 tegevusala ja suuruse kaupa: (R, aasta, kokku, alad, suurused). Kasutab ka uue saidi avalehe ettevõtja uks."""
    from kes_mida_teeb import Ryhmad
    R = Ryhmad(A)
    y = R.aasta["IT1490"]
    kokku = R.vaja("IT1490", "E_AI_TANY", "tegevusala", "TOTAL")
    alad_ = [(g, n, v) for g, n in IT1490_ALAD.items() if (v := R.v("IT1490", "E_AI_TANY", "tegevusala", g)) is not None]
    suur = [(g, n, v) for g, n in IT1490_SUURUSED.items() if (v := R.v("IT1490", "E_AI_TANY", "suurus", g)) is not None]
    if len(alad_) < 15 or len(suur) < 5:
        raise AndmeViga(f"ryhmad.csv: IT1490 tegevusalasid {len(alad_)}, suurusklasse {len(suur)}; käivita sait/lae_ryhmad.py")
    if any(R.v("IT1490", n, "tegevusala", "TOTAL") is not None for n in ("E_AI_PMS", "E_AI_PBAM", "E_AI_PFIN")):
        # Kui Statistikaamet avaldab 2026. aasta otstarbe read, peab see paneel näitama ka „milleks“ (otsus O4).
        raise AndmeViga("IT1490: otstarbe read on avaldatud; lisa ettevõtja vaatesse sinu ala kolm sagedamat otstarvet")
    return R, y, kokku, alad_, suur


def ala_valikud(alad_, suur):
    """Tegevusala ja suuruse <option>-read: töötleva tööstuse harud on oma rühmas."""
    tooted = [r for r in alad_ if r[0].startswith("C") and r[0] != "C"]
    muud = [r for r in alad_ if not r[0].startswith("C") or r[0] == "C"]
    valik_ala = ('<option value="">Vali tegevusala</option>'
                 + "".join(f'<option value="{g}">{e(n)}</option>' for g, n, _ in muud if g != "C")
                 + '<optgroup label="Töötlev tööstus">'
                 + "".join(f'<option value="{g}">{e(n)}</option>' for g, n, _ in [r for r in muud if r[0] == "C"] + tooted)
                 + "</optgroup>")
    valik_suur = '<option value="">Vali suurus</option>' + "".join(f'<option value="{g}">{e(n)}</option>' for g, n, _ in suur)
    return valik_ala, valik_suur


def minu_ala(A):
    """„Sinu tegevusala ja suurus“: kaks valikut ja kaks lauset (v2.js). Ilma skriptita on all tabel."""
    from kes_mida_teeb import SA
    R, y, kokku, alad_, suur = minu_ala_andmed(A)
    lo, hi = min(alad_, key=lambda r: r[2]), max(alad_, key=lambda r: r[2])
    andmed = {"alad": {g: [n, v] for g, n, v in alad_}, "suurus": {g: [n, v] for g, n, v in suur}, "kokku": kokku, "aasta": y}
    js = json.dumps(andmed, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    valik_ala, valik_suur = ala_valikud(alad_, suur)
    read = "".join(f'<tr><td>{e(n)}</td><td class="v">{pr(v)}%</td></tr>' for _, n, v in sorted(alad_, key=lambda r: -r[2]))
    sread = "".join(f'<tr><td>{e(n)}</td><td class="v">{pr(v)}%</td></tr>' for _, n, v in suur)
    sisu = (f'<form class="ev-minu" hidden onsubmit="return false"><label>Tegevusala<select id="ev-ala">{valik_ala}</select></label>'
            f'<label>Ettevõtte suurus<select id="ev-suurus">{valik_suur}</select></label></form>'
            f'<div id="ev-vastus" class="ev-vastus" aria-live="polite"></div>'
            f'<script type="application/json" id="ev-andmed">{js}</script>'
            f'<details><summary>Kõik tegevusalad ja suurusklassid</summary><div class="tbl"><table><thead><tr><th>Tegevusala</th>'
            f'<th class="v">Kasutas, %</th></tr></thead><tbody>{read}</tbody></table></div>'
            f'<div class="tbl"><table><thead><tr><th>Suurus</th><th class="v">Kasutas, %</th></tr></thead><tbody>{sread}</tbody></table></div></details>'
            f'<p>Milleks sinu ala ettevõtted tehisaru kasutavad, lisandub siia, kui Statistikaamet avaldab {y}. aasta andmed selle kohta. '
            f'Tehisarutoetuse {y}. aasta raha on jagatud (vt <a href="ettevotted.html">„Kas ettevõtted kasutavad?“</a>); uue vooru '
            f'tingimusi ei ole. {a(EESTIAI_KOKKUVOTE, "Eesti.ai kokkuvõtte")} järgi kaalutakse 2027. aastal lisaraha olemasolul uusi voore, '
            f'võimalik, et kitsama sihtrühma ja tööstuse fookusega.</p>')
    return paneel("l-minu-ala", 12, f"Tehisaru kasutab {pr(lo[2], 0)}–{pr(hi[2], 0)}% ettevõtetest, olenevalt tegevusalast",
                  f"Eesti, {y}, vähemalt 10 hõivatuga ettevõtted",
                  sisu,
                  vastus=f"Vali oma tegevusala ja ettevõtte suurus. Kõigist vähemalt 10 hõivatuga ettevõtetest kasutas tehisaru {pr(kokku)}%; "
                         f"kõige vähem alal „{e(lo[1])}“ ({pr(lo[2])}%), kõige rohkem alal „{e(hi[1])}“ ({pr(hi[2])}%).",
                  allikas=f"Allikas: {a(SA.format('IT1490'), 'Statistikaamet, IT1490')} (EMTAK 2025), avaldatud "
                          f"{kp(R.kuup['IT1490'])}. Küsitluses loetakse kasutajaks iga ettevõte, kes tehisaru kuidagi kasutas; alla 10 hõivatuga ettevõtteid küsitluses ei ole. "
                          f"Tegevusala ja suuruse koosmõju ei näidata, sest valim läheb liiga väikeseks. {y}. aasta numbrit ei võrrelda "
                          f"varasemate aastatega, sest tegevusalade liigitus muutus.")


def eesti(A):
    T = ev.lae()
    X = er.andmed(er.lae(), T)
    kolm = kes(T)
    sisu = ('<div class="lgrid ev-lg">' + minu_ala(A) + "</div>"
            '<div class="lgrid ev-lg">' + uued(T, X) + alad(T) + "</div>"
            '<p class="ala-mrk" id="l-kes"><b>Kes alustab.</b> Tööjõu-uuring ja ettevõtlusstatistika: inimesed, mitte ettevõtted.</p>'
            '<div class="lgrid ev-lg">' + "".join(kolm) + "</div>"
            '<div class="lgrid ev-lg">' + osanikud(T) + eresidendid(X) + signaalid() + "</div>"
            + ei_naita())
    nav = [("l-minu-ala", "Sinu tegevusala"), ("l-uued", "Uued ettevõtted"), ("l-alad", "Millisel alal kasvab"), ("l-kes", "Kes alustab"),
           ("l-osanikud", "Eesti osanikega ettevõtted"), ("l-eres", "E-residentide ettevõtted"), ("l-signaalid", "Otsused ja teated")]
    return sisu, nav


def ei_naita():
    return ('<div class="ala-mrk ei-naita" id="l-ei-naita"><p><b>Mida laud ei näita.</b></p><ul>'
            "<li>Kes kust liigub: numbrid on seis, mitte voog. Palgatööst ettevõtlusse liikumise avalikku statistikat ei ole.</li>"
            "<li>Kas uus ettevõte tegeleb tehisaruga: tegevusalade loendis (EMTAK) pole tehisaru koodi. Registreerimine ei tähenda ka tegutsemist.</li>"
            "<li>Kuidas töötuna alustanutel hiljem läheb: selle kohta avalikku tabelit ei ole.</li></ul></div>")


# ---------------------------------------------------------------- võrdlus ELiga

def vordlus(A):
    from lehed_ulevaade import PINGERIDA_KITSAS, el_jarjestus, kaart_ja_pingerida
    K = _keskmised()
    T = ev.lae()
    tt = T["tt217"]["aastad"]
    paneelid = []
    for pid, nid, pealk_f, mis, tabel, url, piirid in (
            ("l-mikro-el", "mikrofirmade-hoive", lambda k, y: f"Mikroettevõtete osa hõivest: Eesti {k[y]}. kohal ELis",
             "Kuni 9 hõivatuga ettevõtetes töötavad, % hõivatutest (tööstus, ehitus ja teenused, v.a avalik haldus); 1. koht on suurim osa.",
             "sbs_sc_ovw", "https://ec.europa.eu/eurostat/databrowser/view/sbs_sc_ovw/default/table", (0, 20, 27, 34, 40)),
            ("l-yksi-el", "uksi-tootavad", lambda k, y: f"Palgatöötajateta ettevõtjad: Eesti {k[y]}. kohal ELis",
             "Palgatöötajateta ettevõtjad, % hõivatutest, 15–74-aastased; 1. koht on suurim osa.",
             "lfsa_egaps", "https://ec.europa.eu/eurostat/databrowser/view/lfsa_egaps/default/table", (0, 6, 8, 10, 12))):
        # Kadri 5.12.2026 22:17 ja 22:19: mõlemal näitajal vasakul ELi kaart, paremal kitsam ja tihedam pingerida
        # 22:29: „näita esimesel ka automaatselt esikümmet“: mõlemad avanevad esikümnega, ka siis, kui Eesti on sellest väljas
        j = el_jarjestus(nid, min_aastaid=2, **PINGERIDA_KITSAS)
        if not j:
            raise AndmeViga(f"el-jarjestus.csv: {nid} puudub; käivita python3 sait/lae_el_jarjestus.py")
        g, k, aastad, tbl, uuendatud = j
        y0, y1 = aastad[0], aastad[-1]
        el_v = K.get(nid, {}).get(str(y1))
        if el_v is None:
            raise AndmeViga(f"el-keskmised.json: {nid} {y1} puudub")
        ee_v = _ee(nid, y1)
        lisa = ""
        if nid == "uksi-tootavad" and str(y1) in tt:
            # sama näitaja, eri töötlus: Eesti vaates on Statistikaameti arv
            lisa = (f" Statistikaameti tabelis TT217 on {y1}. aasta osa {pr(tt[str(y1)]['SELF_NS_pc'])}%; erinevus tuleb tõenäoliselt ümardamisest ja "
                    "andmete töötlusest (põhjust pole kontrollitud).")
        joonis = kaart_ja_pingerida(nid, g, y1, piirid, "% hõivatutest", viide=el_v, viite_nimi=f"ELi keskmine {pr(el_v)}%")
        paneelid.append(paneel(pid, 12, pealk_f(k, y1), f"koht aastate kaupa, {y0}–{y1}",
                               f'{joonis}<details><summary>Näita andmetabelit</summary><div>{tbl}</div></details>',
                               vastus=f"{mis} {y1}: Eesti <b>{pr(ee_v)}%</b>, ELi keskmine {pr(el_v)}%. {koha_lause(k, aastad)} Klõpsa real, et see esile tõsta.",
                               allikas=f"Allikas: {a(url, 'Eurostat ' + tabel)}, uuendatud {kp(uuendatud)}; osakaal on arvutatud sama tabeli kahest reast.{lisa}"))
    sisu = ('<p class="ala-mrk">Kõrvuti on sama tabeli ja sama aasta numbrid kõigist ELi riikidest.</p>'
            '<div class="lgrid">' + "".join(paneelid) + "</div>")
    return sisu, [("l-mikro-el", "Mikroettevõtete osa hõivest"), ("l-yksi-el", "Palgatöötajateta ettevõtjad")]


def _ee(naitaja, aasta):
    import csv
    with open(SISU / "el-jarjestus.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["naitaja"] == naitaja and r["geo"] == "EE" and int(r["aasta"]) == aasta:
                return float(r["vaartus"])
    raise AndmeViga(f"el-jarjestus.csv: {naitaja} EE {aasta} puudub")


# ---------------------------------------------------------------- leht

def vahetus(fail):
    """Kahe laua vahetaja laua päises (ring 19)."""
    lauad = (("analuusilaud.html", "Analüüsilaud"), ("ettevotluslaud.html", "Ettevõtluse laud"))
    return ('<nav class="laud-vahetus" aria-label="Töölauad">'
            + "".join(f'<a href="{f}"{" aria-current=page" if f == fail else ""}>{t}</a>' for f, t in lauad) + "</nav>")


def laud(A, vaade, vaated):
    from abi import taida
    osad = {"eesti": eesti(A), "vordlus": vordlus(A)}
    kyl = []
    for aid, nimi in ALAD:
        _, nav = osad[aid]
        kyl.append(f'<p class="kylg-ala" data-ala="{aid}"><a href="#{aid}">{nimi}</a></p>'
                   + "".join(f'<a href="#{i}" data-ala="{aid}">{e(t)}</a>' for i, t in nav))
    nupud = "".join(f'<button type="button" data-ala="{aid}" aria-pressed="{"true" if aid == ALAD[0][0] else "false"}">{nimi}</button>'
                    for aid, nimi in ALAD)
    alad_ = "".join(f'<section class="ala" id="{aid}" data-ala="{aid}" aria-labelledby="h-{aid}"><h2 id="h-{aid}" class="ala-h">{nimi}</h2>{osad[aid][0]}</section>'
                    for aid, nimi in ALAD)
    seis = datetime.date.today().isoformat()
    return f"""
<div class="laud">
  <nav class="kylg" aria-label="Ettevõtluse laua osad">{"".join(kyl)}
    <p class="kylg-alt">Statistika uueneb iga päev, teated käsitsi. <a href="voimalus-oma-ettevote.html">Oma ettevõte</a></p></nav>
  <div class="laud-p">
    <h1>{taida(vaade["h1"], A)}</h1>
    {vahetus("ettevotluslaud.html")}
    <div class="laud-top"><p class="alam">Seis {kp(seis)}. Kas oma ettevõte on Eestis praegu reaalne suund ja kes on alustajad. ELi riikide pingeread on eraldi vaates.</p>
      <div class="lseg" role="group" aria-label="Vaade" hidden>{nupud}</div></div>
    {alad_}
  </div>
</div>"""
