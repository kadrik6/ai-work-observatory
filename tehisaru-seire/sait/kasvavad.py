"""Mis tööd kasvavad ja mis oskusi kuulutused küsivad (Kadri 30.11.2026: „how does it help me to pick what I have to
learn … what are the different works that are becoming more important, and what does the data show about it,
especially the ones that are coming from job sites“).

Kes loeb: tehisarule avatud ameti töötaja, kes valib, mida õppida või kuhu liikuda.
Küsimus: mis ametirühmades on tööd juurde tulnud ja mis oskusi tööandjad kuulutuses nimetavad?
Pärast teab lugeja, mis rühmad on 2022. aastast selgelt kasvanud või kahanenud, kui avatud need on tehisarule,
mida kaks suurt tööportaali samal ajal näitavad ja mis oskusi tema valdkonna kuulutused nimetavad.
Põhiline: vastuse lause ja üks graafik. Toetav: kõigi rühmade tabel. Valikuline: reeglid ja piirangud.

Kolm plokki lehtedele „Kus on võimalus?“ (sait/voimalus.py paneb need alamlehtedele):
- ametirühmade hõive muutus: Statistikaamet TT2109 (sisu/ee-hoive-ametid-aastad.csv, sait/lae_ametid.py) ja ILO
  avatus rühma kaupa (sama arvutus mis lehel „Minu amet“, kaal: PA633 töötajad 2022);
- kuulutuste arvu muutus valdkonniti kahes portaalis (sisu/toopakkumised-valdkonnad.csv, sait/lae_valdkonnad.py);
- oskused kuulutustes (sisu/ai-tookuulutused.json võti „oskused“, tooelu-seire/uuendus/ai_tood.py).
Leht ei anna nõu: ta näitab, mida andmed ütlevad ja kus on nende piir. Kõik laused arvutatakse andmetest.
"""
import csv
import datetime
from pathlib import Path

import teemamall as tm
from andmekiht import AndmeViga
from komponendid import allikarida, e, kp, lihtribad, pr, tbl_div

SISU = Path(__file__).resolve().parent / "sisu"
TT2109_URL = "https://andmed.stat.ee/et/stat/sotsiaalelu__tooturg__heivatud__aastastatistika/TT2109"
ILO_URL = "https://webapps.ilo.org/static/english/intserv/working-papers/wp140/index.html"
KATKESTUS_URL = "https://www.stat.ee/et/eesti-toojou-uuringu-metoodika-muudatused"
ALUS = 2022  # tööjõu-uuringu aegrea katkestus on 2021; sama algusaasta mis lehtedel „Tööturg“ ja „Minu amet“
# Selge muutus: vähemalt 2000 inimest ja vähemalt 10%. Statistikaamet selles tabelis usalduspiire ei avalda;
# piir on seire enda ettevaatlik valik, sest ametirühmad on väikesed ja valikuuringu hinnang kõigub.
PIIR_TUHAT, PIIR_PROTSENT = 2.0, 10.0
HYPE_OSA = 0.8  # kui üle 80% muutusest tuli viimase aastaga, on see ühe aasta hüpe, mitte püsiv suund
AVATUD_PIIR = 50.0  # rühm on „tehisarule avatud“, kui vähemalt pool töötajatest on ILO astmega 1–4 ametites
AVATUD = ("1", "2", "3", "4")

# Sama valdkond kahes portaalis. Portaalid liigitavad kuulutusi ise, seepärast on sees ainult selgelt sama sisuga
# valdkonnad; arve ei liideta ega võrrelda omavahel, võrreldakse ainult muutuse suunda.
PAARID = [
    ("Infotehnoloogia", "Infotehnoloogia", "Infotehnoloogia"),
    ("Tervishoid ja sotsiaaltöö", "Tervishoid ja sotsiaaltöö", "Tervishoid / Sotsiaaltöö"),
    ("Haridus ja teadus", "Haridus / teadus", "Haridus / Teadus"),
    ("Ehitus ja kinnisvara", "Ehitus / kinnisvara", "Ehitus / Kinnisvara"),
    ("Logistika ja transport", "Logistika / transport", "Transport / Logistika"),
    ("Tootmine", "Tootmine / töötlemine", "Tööstus / Tootmine"),
    ("Müük", "Müük", "Müük"),
    ("Turundus ja reklaam", "Turundus / reklaam", "Turundus / Reklaam / PR"),
    ("Juhtimine", "Juhtimine", "Juhtimine"),
    ("Avalik sektor", "Avalik sektor", "Riigi- ja avalik haldus"),
]
PORTAALID = ("CV.ee", "CV Keskus")
AKEN = 7  # päeva keskmine silub nädalapäeva mõju
VAHE_PAEVI = 28  # võrdlus sama pikkusega aknaga neli nädalat varem; kui rida on lühem, siis rea esimese aknaga
PIIR_PORTAAL = 5.0  # alla 5% muutus loetakse samaks
OSKUSI_REAS = 5
OSKUS_VALDKONNAS = 2  # valdkonna tabelis on oskus, mida nimetab vähemalt kaks kuulutust; üks kuulutus on juhus


def _arvt(n):
    # neljakohalist arvu tekstis ei liigendata (R36; keeletoimetus 16.12.2026: 2250 ja 2 250 eri lehtedel)
    n = int(round(n))
    return f"{n:,}".replace(",", " ") if abs(n) >= 10000 else str(n)


def _csv(nimi):
    with open(SISU / nimi, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _vaike(s):
    return s[:1].lower() + s[1:]


VAIKE_OSKUS = ("Tehisaru", "Projektijuhtimine",
               "Andmeanalüüs", "Raamatupidamistarkvara", "Pilveteenused", "Turundustööriistad", "Automatiseerimine",
               "Suhtlemisoskus", "Meeskonnatöö", "Klienditeenindus", "Arvutioskus", "Analüüsioskus")


def loenduse_algus(O):
    """Päev, millest alates on arvud tänasega võrreldavad: esimene päev sama nimestikuga (koguja võti „nimestik“).
    Kui märksõnu muudetakse, algab rida uuesti, sest vana nimestiku arv ei ole sama mõõt."""
    aj = O.get("ajalugu") or []
    sama = [a["kuupaev"] for a in aj if a.get("nimestik") == O.get("nimestik")]
    return min(sama) if sama else O["kuupaev"]


def _oskus(nimi):
    """Oskuse nimi lause sees: üldnimi väikese tähega, pärisnimi (Excel, SQL, Python) nagu on."""
    return _vaike(nimi) if nimi.startswith(VAIKE_OSKUS) else nimi


def _nimi(r):
    """Rühma nimi lause sees: väike algustäht (lühend jääb suureks) ja „, v.a …“ sulgudes, et loetelu ei läheks segi."""
    n = r["nimi"] if r["nimi"][:2].isupper() else _vaike(r["nimi"])
    pea, sep, erand = n.partition(", v.a ")
    return f"{pea} (v.a {erand})" if sep else n


def _lyhi(r):
    """Rühma nimi vastuse lauses ilma erandita („v.a elektrikud“); täisnimi on graafikul ja tabelis."""
    return _nimi(r).split(" (")[0]


# ---------------------------------------------------------------- ametirühmad

def avatus():
    """ISCO kahekohaline rühm → % töötajatest (PA633, 2022), kes on ILO astmega 1–4 ametites."""
    import minu_amet
    g = {}
    for a in minu_amet.ametid():
        x = g.setdefault(a["kood"][:2], [0, 0])
        x[1] += a["fte"]
        if a["aste"] in AVATUD:
            x[0] += a["fte"]
    return g


def ametiryhmad(alus=ALUS):
    """Hõivatud ametirühma järgi: muutus alusaastast uusima aastani. Rühm, millel üks kahest aastast on avaldamata,
    jääb välja ja loetakse eraldi (avaldamata lahtrit ei tuletata)."""
    read = _csv("ee-hoive-ametid-aastad.csv")
    aastad = sorted({int(r["aasta"]) for r in read})
    uusim = aastad[-1]
    if alus not in aastad or uusim - alus < 2:
        raise AndmeViga(f"Ametirühmade aegrida: vaja on aastaid {alus} ja vähemalt {alus + 2}, failis on {aastad[0]}–{uusim}")
    av = avatus()
    nimi, v = {}, {}
    for r in read:
        nimi[r["isco"]] = r["nimi"]
        v.setdefault(r["isco"], {})[int(r["aasta"])] = float(r["tuhat"]) if r["tuhat"] else None
    out, puudu = [], []
    for k in nimi:
        v0, v1, eel = v[k].get(alus), v[k].get(uusim), v[k].get(uusim - 1)
        if v0 is None or v1 is None:
            puudu.append(nimi[k])
            continue
        koodid = k[2:].split("_")
        a = sum(av.get(x, [0, 0])[0] for x in koodid)
        b = sum(av.get(x, [0, 0])[1] for x in koodid)
        d = v1 - v0
        selge = abs(d) >= PIIR_TUHAT and abs(d / v0 * 100) >= PIIR_PROTSENT
        hype = bool(selge and eel is not None and (v1 - eel) * d > 0 and abs(v1 - eel) > HYPE_OSA * abs(d))
        out.append({"isco": k, "nimi": nimi[k], "v0": v0, "v1": v1, "d": d, "p": d / v0 * 100,
                    "avatud": a / b * 100 if b else None, "selge": selge, "hype": hype,
                    "rida": [(y, v[k].get(y)) for y in range(alus, uusim + 1)]})
    if len(out) < 30:
        raise AndmeViga(f"Ametirühmade aegrida: võrreldavaid rühmi on ainult {len(out)}")
    out.sort(key=lambda r: (-round(r["d"], 1), -r["v1"]))  # sama näidatud muutusega rühmadest on suurem ees
    return {"read": out, "puudu": puudu, "alus": alus, "uusim": uusim, "uuendatud": read[0]["uuendatud"]}


def _hinnang(r):
    if not r["selge"]:
        return "väike muutus"
    return ("kasv" if r["d"] > 0 else "langus") + (", ühe aastaga" if r["hype"] else "")


def _tuh(d):
    return f'{"+" if d > 0 else "−" if d < 0 else ""}{pr(abs(d))} tuhat'


def kasvavad_vastus(R):
    """Ploki vastuse lause ja selle osad andmetest."""
    kasv = [r for r in R["read"] if r["selge"] and r["d"] > 0 and not r["hype"]]
    langus = [r for r in R["read"] if r["selge"] and r["d"] < 0]
    if len(kasv) < 3:
        raise AndmeViga("Ametirühmade plokk: püsiva selge kasvuga rühmi on alla kolme; kirjuta vastuse lause ümber")
    avatud = [r for r in R["read"] if r["avatud"] is not None and r["avatud"] >= AVATUD_PIIR]
    av_kasv = [r for r in avatud if r["selge"] and r["d"] > 0]
    av_pysiv = [r for r in av_kasv if not r["hype"]]
    if av_pysiv:
        teine = "Tehisarule avatud rühmadest on selge kasv: " + ", ".join(_lyhi(r) for r in av_pysiv[:2])
    elif len(av_kasv) == 1:
        teine = f"Tehisarule avatud rühmadest kasvas selgelt ainult „{_lyhi(av_kasv[0])}“, ja seda ühe aastaga"
    elif av_kasv:
        teine = "Tehisarule avatud rühmades tuli selge kasv ühe aastaga"
    else:
        teine = "Tehisarule avatud rühmades selget kasvu ei ole"
    return {"kasv": kasv, "langus": langus, "avatud": avatud, "av_kasv": av_kasv, "teine": teine,
            "lause": f"Suurim kasv: {_lyhi(kasv[0])}, {_lyhi(kasv[1])} ning {_lyhi(kasv[2])}. {teine}"}


def _rea_alam(r, R):
    av = "avatust ei saa arvutada" if r["avatud"] is None else f'avatud ametites {pr(r["avatud"], 0)}%'
    return f'{pr(r["v0"])} → {pr(r["v1"])} tuhat · {av}'


def _on_avatud(r):
    return r["avatud"] is not None and r["avatud"] >= AVATUD_PIIR


def _ribad(read, R, lopp, samm=2, fookus=_on_avatud):
    """Muutus nullist mõlemale poole, sama märgistus mis komponendid.muutus. Erinevus: nimele on lai veerg (pikad
    rühmanimed), fookusvärvis võib olla mitu rida (tehisarule avatud rühmad) ja telefonis on nimi riba kohal."""
    pos = lambda x: (x + lopp) / (2 * lopp) * 100  # noqa: E731
    null = pos(0)
    out = ['<div class="ribad muutus kv-m" aria-hidden="true">']
    for r in read:
        d = round(r["d"], 1)
        if d == 0:
            riba = f'<span class="nullmark" style="left:{null:.2f}%"></span>'
        else:
            a, b = sorted((null, pos(d)))
            riba = f'<span class="tulp {"neg" if d < 0 else "pos"}" style="left:{a:.2f}%;width:{b - a:.2f}%"></span>'
        out.append(f'<div class="rida{" fookus" if fookus(r) else ""}"><span class="n">{e(r["nimi"])}<small>{e(_rea_alam(r, R))}</small></span>'
                   f'<span class="rada"><i class="null" style="left:{null:.2f}%"></i>{riba}</span>'
                   f'<span class="v">{_tuh(r["d"]).replace(" tuhat", "")}{" *" if r["hype"] else ""}</span></div>')
    tick, x = [], -lopp
    while x <= lopp + 1e-9:
        tick.append(f'<span style="left:{pos(x):.2f}%">{"+" if x > 0 else "−" if x < 0 else ""}{pr(abs(x), 0)}</span>')
        x += samm
    out.append(f'<div class="telg"><span></span><span class="rada">{"".join(tick)}</span><span></span></div></div>')
    return "".join(out)


def sec_kasvavad(R=None):
    R = R or ametiryhmad()
    V = kasvavad_vastus(R)
    y0, y1 = R["alus"], R["uusim"]
    selged = [r for r in R["read"] if r["selge"]]
    lopp = -(-max(abs(r["d"]) for r in selged) // 2) * 2
    graafik = _ribad(selged, R, lopp)
    hype = [r for r in selged if r["hype"]]
    tarn = (f'<p class="margis">* Ühe aasta hüpe: üle {pr(HYPE_OSA * 100, 0)}% muutusest tuli aastaga {y1 - 1} → {y1} '
            f'({", ".join(_nimi(r) for r in hype)}). Üks aasta ei näita veel püsivat suunda.</p>') if hype else ""
    av = V["avatud"]
    av_read = sorted(av, key=lambda r: -r["v1"])
    av_graafik = _ribad(av_read, R, lopp, fookus=lambda r: r["selge"])
    tr = "".join(
        f'<tr><th scope="row">{e(r["nimi"])}</th><td class="v">{pr(r["v0"])}</td><td class="v">{pr(r["v1"])}</td>'
        f'<td class="v">{_tuh(r["d"]).replace(" tuhat", "")}</td><td class="v">{"+" if r["p"] > 0 else "−" if r["p"] < 0 else ""}{pr(abs(r["p"]), 0)}%</td>'
        f'<td class="v">{"–" if r["avatud"] is None else pr(r["avatud"], 0) + "%"}</td><td>{e(_hinnang(r))}</td></tr>' for r in R["read"])
    puudu = (f' Avaldamata lahtri tõttu jääb võrdlusest välja: {", ".join(_vaike(n) for n in R["puudu"])}.' if R["puudu"] else "")
    kokku0 = sum(r["v0"] for r in R["read"])
    kokku1 = sum(r["v1"] for r in R["read"])
    return f"""
<section class="jaotis" id="kasvavad" aria-labelledby="h-kasvavad">
  <header><h2 id="h-kasvavad">{tm.kys("Mis ametirühmad kasvavad?", e(V["lause"]))}</h2>
  <p class="alam">Hõivatud Eestis ametirühma järgi, {y0} → {y1}, tuhat inimest. Graafikul on rühmad, kus muutus on selge: vähemalt {_arvt(PIIR_TUHAT * 1000)} inimest ja vähemalt {pr(PIIR_PROTSENT, 0)}%. „Avatud ametites“ näitab, kui suur osa rühma töötajatest on ametites, mille ülesandeid saab generatiivne tehisaru ILO hinnangul teha.</p></header>
  <figure aria-labelledby="g-kasvavad">
    <figcaption><span class="gt" id="g-kasvavad">Selge muutusega ametirühmad Eestis, hõivatute arvu muutus {y0} → {y1}, tuhat</span>
      <span class="gs">Sinine: rühm, kus vähemalt pool töötajatest on tehisarule avatud ametites. Rea all: hõivatud {y0} → {y1} ja avatud ametite osa.</span></figcaption>
    {graafik}
    {tarn}
    <p class="peidus">{"; ".join(f'{e(r["nimi"])} {_tuh(r["d"])}' for r in selged)}.</p>
  </figure>
  <figure aria-labelledby="g-avatud-ryhmad">
    <figcaption><span class="gt" id="g-avatud-ryhmad">Tehisarule avatud ametirühmad: selge kasv on {len(V["av_kasv"])} rühmas {len(av)}-st</span>
      <span class="gs">Hõivatute arvu muutus {y0} → {y1}, tuhat; suurim rühm üleval, sama telg mis ülal. Sinine: muutus on selge.</span></figcaption>
    {av_graafik}
    <p class="peidus">{"; ".join(f'{e(r["nimi"])} {_tuh(r["d"])}' for r in av_read)}.</p>
  </figure>
  <details class="tt-pl v-ava"><summary>Näita kõiki {len(R["read"])} ametirühma</summary>
    {tbl_div("1:11em -3 -6")}<table class="tabel"><caption class="peidus">Hõivatud ametirühma järgi, {y0} ja {y1}, tuhat</caption>
    <thead><tr><th scope="col">Ametirühm</th><th scope="col" class="v">{y0}</th><th scope="col" class="v">{y1}</th><th scope="col" class="v">Muutus, tuhat</th><th scope="col" class="v">Muutus, %</th><th scope="col" class="v">Avatud ametites</th><th scope="col">Hinnang</th></tr></thead>
    <tbody>{tr}</tbody></table></div>
    <p class="margis">Tabelis on {len(R["read"])} kahekohalise koodiga ametirühma, kokku {pr(kokku0)} → {pr(kokku1)} tuhat hõivatut.{puudu}</p>
  </details>
  <ul class="kmt-piir">
    <li><b>Muutus ei näita põhjust.</b> Ehituses, tervishoius ja tööstuses on oma põhjused ning majandus oli 2023–2024 languses. Number ei ütle, et tehisaru on rühma kasvatanud või kahandanud.</li>
    <li><b>Aastaarvud lõpevad {y1}. aastaga.</b> Pärast seda teatatud koondamised ei ole neis sees. Uuemat seisu näitavad pearühmade kvartaliandmed lehel <a href="too-minu-amet.html#ametiryhmad">Minu amet</a> ja tööportaalid allpool.</li>
  </ul>
  <details class="kokku"><summary>Veel kaks täpsustust: valikuuring ja rühma piir</summary><ul class="kmt-piir">
    <li><b>See on valikuuring.</b> Väikese rühma hinnang kõigub aastast aastasse; seepärast loeb leht selgeks ainult suure muutuse. Piir on seire enda valik, Statistikaamet selles tabelis usalduspiire ei avalda. {y0}. aastast varasemaid aastaid ei võrrelda, sest tööjõu-uuringu <a href="{KATKESTUS_URL}">metoodika muutus 2021. aastal</a>.</li>
    <li><b>Rühm ei ole amet.</b> Oma ameti avatust ja töötajate arvu näitab leht <a href="too-minu-amet.html">Minu amet</a>.</li>
  </ul></details>
  {allikarida([("Statistikaamet, TT2109", TT2109_URL, "hõivatud ametiala järgi, uuendatud " + kp(R["uuendatud"])), ("ILO 2025, kokkupuute indeks", ILO_URL, "avatus ametite kaupa; kaal Statistikaamet PA633, 2022")])}
</section>"""


def kasvavad_rida(R=None, leht=""):
    """Tahvli rida lehele „Kus on võimalus?“."""
    R = R or ametiryhmad()
    V = kasvavad_vastus(R)
    r = V["kasv"][0]
    return dict(kys="Mis ametirühm on kõige rohkem kasvanud?", ank="kasvavad", leht=leht, ava="Ava kõik ametirühmad",
                sona=r["nimi"].split(",")[0], arv=_tuh(r["d"]).replace(" tuhat", " tuhat"),
                all=f'{R["alus"]} → {R["uusim"]}: {pr(r["v0"])} → {pr(r["v1"])} tuhat hõivatut', pilt="",
                mrk=(f"{V['lause']}. Selge muutus on vähemalt {_arvt(PIIR_TUHAT * 1000)} inimest ja vähemalt {pr(PIIR_PROTSENT, 0)}%. "
                     f"Muutus ei näita põhjust ja aastaarvud lõpevad {R['uusim']}. aastaga."),
                liik="mõõdetud", allikas="Statistikaamet TT2109", kuup="uuendatud " + kp(R["uuendatud"]))


# ---------------------------------------------------------------- tööportaalid

def portaalide_aknad(read=None):
    """Kahe portaali kuulutuste aegrida ja kaks võrreldavat akent: (arv, päevad, uus aken, vana aken).
    arv = {(portaal, valdkond): {kuupäev: kuulutusi}}. Uus aken on viimased 7 mõõtmispäeva, vana aken 7 mõõtmispäeva,
    mis lõpevad hiljemalt neli nädalat enne viimast päeva (lühema rea korral rea esimesed 7). None, kui rida on
    võrdluseks liiga lühike (alla kolme nädala). `read` on testide jaoks; vaikimisi loetakse sisu/toopakkumised-valdkonnad.csv."""
    if read is None:
        f = SISU / "toopakkumised-valdkonnad.csv"
        if not f.exists():
            return None
        read = _csv(f.name)
    arv = {}
    for r in read:
        arv.setdefault((r["portaal"], r["valdkond"]), {})[r["kuupaev"]] = int(r["arv"])
    paevad = sorted({d for (p, _), x in arv.items() if p in PORTAALID for d in x})
    if len(paevad) < 3 * AKEN:
        return None
    uus = paevad[-AKEN:]
    siht = (datetime.date.fromisoformat(uus[-1]) - datetime.timedelta(days=VAHE_PAEVI)).isoformat()
    vanad = [d for d in paevad if d <= siht][-AKEN:]
    if len(vanad) < AKEN:
        vanad = paevad[:AKEN]
    return arv, paevad, uus, vanad


def portaalide_muutus():
    """Kuulutuste arv valdkonnas: viimase 7 päeva keskmine ja sama pikk aken varem, kummaski portaalis eraldi.
    None, kui aegrida on võrdluseks liiga lühike (alla kolme nädala)."""
    aknad = portaalide_aknad()
    if aknad is None:
        return None
    arv, paevad, uus, vanad = aknad

    def kesk(p, v, dd):
        x = arv.get((p, v), {})
        return sum(x[d] for d in dd) / len(dd) if all(d in x for d in dd) else None

    read = []
    for nimi, a, b in PAARID:
        osad = []
        for p, v in zip(PORTAALID, (a, b)):
            k0, k1 = kesk(p, v, vanad), kesk(p, v, uus)
            osad.append(None if k0 is None or k1 is None or not k0 else {"k0": k0, "k1": k1, "p": (k1 / k0 - 1) * 100})
        if None in osad:
            continue
        m = [round(o["p"]) for o in osad]  # hinnang samast täisprotsendist, mida lugeja tabelis näeb
        suund = ("kasv" if all(x >= PIIR_PORTAAL for x in m) else "langus" if all(x <= -PIIR_PORTAAL for x in m)
                 else "eri suunas" if (max(m) >= PIIR_PORTAAL and min(m) <= -PIIR_PORTAAL)
                 else "ainult ühes" if any(abs(x) >= PIIR_PORTAAL for x in m) else "selget muutust pole")
        read.append({"nimi": nimi, "osad": osad, "suund": suund})
    kokku = [{"k0": kesk(p, "KOKKU", vanad), "k1": kesk(p, "KOKKU", uus)} for p in PORTAALID]
    if len(read) < 5 or any(k["k0"] is None or k["k1"] is None for k in kokku):
        return None
    paevi = (datetime.date.fromisoformat(uus[-1]) - datetime.date.fromisoformat(vanad[-1])).days
    return {"read": read, "kokku": kokku, "vanad": (vanad[0], vanad[-1]), "uus": (uus[0], uus[-1]), "paevi": paevi,
            "algus": paevad[0], "paevad": len(paevad)}


def _ajaga(paevi):
    """„nelja nädalaga“ ainult siis, kui vahe on täisnädalates; muidu päevades, et lause ei ümardaks aega."""
    if paevi % 7 == 0 and 2 <= paevi // 7 <= 4:
        return {2: "kahe", 3: "kolme", 4: "nelja"}[paevi // 7] + " nädalaga"
    return f"{paevi} päevaga"


MITMES = {1: "ühes", 2: "kahes", 3: "kolmes", 4: "neljas", 5: "viies", 6: "kuues", 7: "seitsmes", 8: "kaheksas", 9: "üheksas", 10: "kümnes"}
SUUND_SILT = {"kasv": "Mõlemas kasvas", "langus": "Mõlemas kahanes", "eri suunas": "Eri suunas",
              "ainult ühes": "Ainult ühes portaalis", "selget muutust pole": "Selget muutust pole"}


MITMES_KUULUTUSES = {2: "kaks", 3: "kolm"}


def _pm(p):
    p = round(p)  # märk ümardatud arvu järgi, et ei tekiks „−0%“
    return f'{"+" if p > 0 else "−" if p < 0 else ""}{pr(abs(p), 0)}%'


def sec_portaalid_muutus(P=None):
    P = P or portaalide_muutus()
    if P is None:
        return ""
    kasv = [r for r in P["read"] if r["suund"] == "kasv"]
    langus = [r for r in P["read"] if r["suund"] == "langus"]
    aeg = _ajaga(P["paevi"])
    loend = lambda rr: f"{MITMES.get(len(rr), len(rr))} valdkonnas: {', '.join(_vaike(r['nimi']) for r in rr)}"  # noqa: E731
    if kasv:
        vastus = f"Kuulutuste arv kasvas {aeg} mõlemas portaalis {loend(kasv)}"
        if langus:
            vastus += f". Mõlemas kahanes see {loend(langus)}"
    elif langus:
        vastus = f"Kuulutuste arv kahanes {aeg} mõlemas portaalis {loend(langus)}"
    else:
        vastus = f"Kuulutuste arv ei muutunud {aeg} üheski valdkonnas mõlemas portaalis samas suunas"
    jarj = {k: i for i, k in enumerate(SUUND_SILT)}
    read = sorted(P["read"], key=lambda r: (jarj[r["suund"]], -sum(o["p"] for o in r["osad"])))
    tr = "".join(
        f'<tr><th scope="row">{e(r["nimi"])}</th>'
        + "".join(f'<td class="v">{_arvt(o["k0"])} → {_arvt(o["k1"])}<br><small>{_pm(o["p"])}</small></td>' for o in r["osad"])
        + f'<td>{e(SUUND_SILT[r["suund"]])}</td></tr>'
        for r in read)
    k = P["kokku"]
    kokku_l = "; ".join(f'{p}: {_arvt(x["k0"])} → {_arvt(x["k1"])}' for p, x in zip(PORTAALID, k))
    return f"""
<section class="jaotis" id="portaalid-muutus" aria-labelledby="h-portaalid-muutus">
  <header><h2 id="h-portaalid-muutus">{tm.kys("Mida näitavad tööportaalid praegu?", e(vastus))}</h2>
  <p class="alam">Kuulutuste arv valdkonnas kahes suurimas portaalis: seitsme päeva keskmine {kp(P["vanad"][0])[:-5]}–{kp(P["vanad"][1])} ja {kp(P["uus"][0])[:-5]}–{kp(P["uus"][1])}. See on värske märk, mitte statistika: seire loeb portaale alates {kp(P["algus"])} ja nii lühike aeg ei tõenda suunda, sest aastaaja mõju ei ole teada.</p></header>
  {tbl_div("1:8em")}<table class="tabel"><caption class="peidus">Kuulutuste arv valdkonnas kahes portaalis, seitsme päeva keskmine</caption>
  <thead><tr><th scope="col">Valdkond</th><th scope="col" class="v">{PORTAALID[0]}</th><th scope="col" class="v">{PORTAALID[1]}</th><th scope="col">Suund</th></tr></thead>
  <tbody>{tr}</tbody></table></div>
  <ul class="kmt-piir">
    <li><b>Portaale ei liideta.</b> Sama kuulutus võib olla mõlemas ja kumbki portaal liigitab valdkondi ise. Seepärast võrdleb leht ainult suunda: muutus loeb, kui see on mõlemas portaalis vähemalt {pr(PIIR_PORTAAL, 0)}%. „Ainult ühes portaalis“ tähendab, et teises jäi muutus alla selle piiri.</li>
  </ul>
  <details class="kokku"><summary>Veel kaks täpsustust: kuulutus ei ole töökoht ja millal saab võrrelda</summary><ul class="kmt-piir">
    <li><b>Kuulutus ei ole töökoht.</b> Üks kuulutus võib otsida mitut inimest ja osa kohti täidetakse kuulutuseta. Kõigi kuulutuste arv samal ajal: {kokku_l}.</li>
    <li><b>Aasta pärast saab võrrelda sama kuuga.</b> Seni näitab ametlik statistika pikemat suunda: <a href="#vabad-kohad">vabad ametikohad tegevusala järgi</a> on sama lehe üksikasjades.</li>
  </ul></details>
  {allikarida([("CV.ee", "https://www.cv.ee/et/categories", "portaali valdkonnad, loetud iga päev"), ("CV Keskus", "https://www.cvkeskus.ee/", "portaali valdkonnad, loetud iga päev")])}
</section>"""


# ---------------------------------------------------------------- oskused kuulutustes

def oskused(A):
    """Kontrollitud vaade võtmele „oskused“ (CV.ee kuulutused). None, kui koguja pole seda veel kirjutanud."""
    O = (A.get("ai_kuulutused") or {}).get("oskused")
    if not O or not O.get("loetavaid") or not O.get("oskused"):
        return None
    if O["loetavaid"] > O["kuulutusi"]:
        raise AndmeViga("Oskused kuulutustes: loetavaid kuulutusi on rohkem kui kuulutusi kokku")
    for r in O["oskused"]:
        if r["kuulutusi"] > O["loetavaid"]:
            raise AndmeViga(f"Oskused kuulutustes: oskust „{r['nimi']}“ nimetab rohkem kuulutusi, kui on loetavaid")
    ilma = lambda rr: [r for r in rr if r.get("ruhm") not in VALJA and r["nimi"] not in VALJA_NIMED]  # noqa: E731
    return {**O, "oskused": ilma(O["oskused"]),
            "valdkonniti": [{**f, "oskused": ilma(f["oskused"])} for f in O.get("valdkonniti", [])]}


# Keeled ja juhiluba ei ole saidil (Kadri 2.12.2026: „Eemalda igalt poolt keelele ja juhilubadele viitavad andmed, need on
# täiesti ebarelevantsed“). Sait jätab need read välja ka siis, kui koguja vanem väljund neid veel sisaldab.
VALJA = ("keeled", "muu")
# Keevitus on füüsiline töö, mitte tehisarule avatud ameti oskus (Kadri 11.12.2026: „see on tehniline, aga see on ikkagi
# keevitaja ehk siis füüsilise töö tegija. Ehk see tuleb maha võtta“).
VALJA_NIMED = ("Eesti keel", "Inglise keel", "Vene keel", "Soome keel", "Juhiluba", "Keevitus")
# Üldoskused on peaaegu igas valdkonnas ees; vastuse lause räägib oskustest ja tööriistadest. Rühm „üldoskused“
# (suhtlemisoskus, meeskonnatöö jt) lisandus 1.12.2026 (Kadri kaardil „Lisa kõik leitud“); sait töötab ka koguja varasema
# väljundiga, kus seda rühma ei ole.
YLDISED = ("üldoskused",)


def _eraldi(O):
    """Mida seire loeb oskustest ja tööriistadest eraldi: (osastav, nimetav) või ("", ""), kui koguja üldoskusi veel ei loe."""
    on = any(r.get("ruhm") == "üldoskused" for r in O["oskused"])
    return ("üldoskusi", "üldoskused") if on else ("", "")


def _tipp(read, n, ilma=()):
    return [r for r in sorted(read, key=lambda r: (-r["kuulutusi"], r["nimi"])) if r["kuulutusi"] and r.get("ruhm") not in ilma][:n]


def _ja(nimed):
    return ", ".join(nimed[:-1]) + " ja " + nimed[-1] if len(nimed) > 1 else nimed[0]


# Kadri 2.12.2026 11:44: „Selline pealkiri ei anna tegelikult mingit olulist infot. Selliseid kasutuid väiteid ei tohiks
# lehele lasta“ (h1 „Kuulutustes on 31 jälgitud oskusest sagedasemad tehisaru ja automatiseerimine“). Järjestus seire enda
# koostatud nimestikus on ring: tehisaru on ees, sest nimestik on tehisaru ümber tehtud. Pealkiri ütleb nüüd osakaalu
# valdkonna kaupa, kus jagaja on sama valdkonna loetavad kuulutused (lugeja küsimus: kas minu valdkonnas küsitakse tehisaru?).
SUUR_VALDKOND = 100  # loetavat kuulutust; väiksemas valdkonnas muudab üks kuulutus osakaalu üle ühe protsendipunkti


def ai_valdkonniti(O, min_n=SUUR_VALDKOND):
    """Tehisaru nimetavate kuulutuste osa valdkonna kaupa: IT ja teised valdkonnad, kus on vähemalt min_n loetavat kuulutust.
    None, kui koguja valdkondi ei loe või IT-s või mujal on liiga vähe loetavaid kuulutusi."""
    V = O.get("valdkonniti") or []
    it = next((f for f in V if f["nimi"] == "Infotehnoloogia"), None)
    k = lambda f: next((r["kuulutusi"] for r in f["oskused"] if r["nimi"] == "Tehisaru"), 0)  # noqa: E731
    if it is None or it.get("loetavaid", 0) < min_n:
        return None
    muud = [(f["nimi"], k(f), f["loetavaid"]) for f in V if f is not it and f.get("loetavaid", 0) >= min_n]
    if not muud:
        return None
    for nimi, a, n in [(it["nimi"], k(it), it["loetavaid"])] + muud:
        if a > n:
            raise AndmeViga(f"Oskused valdkonniti: {nimi} tehisaru {a} > loetavaid {n}")
    osa = lambda x: x[1] / x[2] * 100  # noqa: E731
    return {"it": (k(it), it["loetavaid"]), "it_pr": k(it) / it["loetavaid"] * 100, "muud": muud,
            "min_pr": min(map(osa, muud)), "max_pr": max(map(osa, muud)), "suurim": max(muud, key=lambda x: (osa(x), x[2])),
            "min_n": min_n}


def vaiksemad_valdkonnad(O, AV, min_n=25, luhike=False):
    """Lause väiksemate valdkondade kohta, kus tehisaru nimetatakse sagedamini kui üheski suures valdkonnas peale IT.
    Saidi ülevaatus 24.12.2026: „teistes suurtes valdkondades 0–7%“ jättis mulje, et mujal tehisaru ei nimetata, aga
    finantsis nimetas seda veerand loetavatest kuulutustest. Arvud on kuulutused, mitte %, sest jagaja on väike."""
    k = lambda f: next((r["kuulutusi"] for r in f["oskused"] if r["nimi"] == "Tehisaru"), 0)  # noqa: E731
    rr = [(f["nimi"], k(f), f["loetavaid"]) for f in O.get("valdkonniti") or [] if min_n <= f.get("loetavaid", 0) < AV["min_n"]]
    rr = sorted((r for r in rr if r[1] >= 5 and r[1] / r[2] * 100 > AV["max_pr"]), key=lambda r: -r[1])[:2]
    algus = f"Suur on valdkond, kus on vähemalt {AV['min_n']} loetavat kuulutust"
    if luhike:
        return (f"Väiksemas valdkonnas „{rr[0][0]}“ nimetas tehisaru {rr[0][1]} kuulutust {rr[0][2]}-st." if rr else "")
    if not rr:
        return algus + "."
    return algus + "; väiksematest nimetati tehisaru sagedamini " + ("valdkondades " if len(rr) > 1 else "valdkonnas ") + " ja ".join(f"„{n}“ ({a} kuulutust {b}-st)" for n, a, b in rr) + "."


def ai_valdkonniti_lause(AV, paks=False):
    """„IT-kuulutustest 67% nimetab tehisaru, teistes suurtes valdkondades 0–5%“ (h1, alla 80 märgi)."""
    a, b = pr(AV["min_pr"], 0), pr(AV["max_pr"], 0)
    vahemik = f"{a}%" if a == b else f"{a}–{b}%"
    it = f"{pr(AV['it_pr'], 0)}% nimetab tehisaru"
    # sõnajärg: „Tehisaru nimetab 72% …“ võis lugeda nii, et tehisaru nimetab (keeletoimetus 16.12.2026)
    return f"IT-kuulutustest {'**' + it + '**' if paks else it}, teistes suurtes valdkondades {vahemik}"


def oskuste_vastus(O):
    """Vastuse lause: üldoskused eraldi, sest need on ees peaaegu igas valdkonnas ega ütle, mida juurde õppida.

    Lause ütleb, mitme jälgitud oskuse seast järjestus on (1.12.2026). Nimestik ei ole täielik: kõiki oskusi seire ei loe, seega „sagedasemad“ kehtib ainult nimestiku piires, mitte kõigi oskuste kohta."""
    koik = _tipp(O["oskused"], 3, YLDISED)
    if len(koik) < 3:
        raise AndmeViga("Oskused kuulutustes: alla kolme oskuse peale üldoskuste; kirjuta vastuse lause ümber")
    uld = _tipp([r for r in O["oskused"] if r.get("ruhm") in YLDISED], 1)
    it = next((f for f in O.get("valdkonniti", []) if f["nimi"] == "Infotehnoloogia"), None)
    it_tipp = _tipp(it["oskused"], 3, YLDISED) if it else []
    n = sum(r.get("ruhm") not in YLDISED for r in O["oskused"])  # nimestiku oskused ja tööriistad ilma üldoskusteta
    pea = _ja([_oskus(r["nimi"]) for r in koik])
    # Kadri 2.12.2026 11:44: järjestus seire nimestikus ei ütle midagi; lause ütleb, kui suur osa kuulutustest oskust nimetab
    osad = lambda rr, n, suur: _ja([f"{r['nimi'] if suur and i == 0 else _oskus(r['nimi'])} "  # noqa: E731
                                    f"{pr(r['kuulutusi'] / n * 100, 0)}%" for i, r in enumerate(rr)])
    lause = f"{osad(koik, O['loetavaid'], True)} loetavatest kuulutustest"
    if len(it_tipp) == 3 and it.get("loetavaid"):
        lause += f"; IT-kuulutustes {osad(it_tipp, it['loetavaid'], False)}"
    eraldi, eraldi_nim = _eraldi(O)
    return {"koik": koik, "it": it, "it_tipp": it_tipp, "uld": uld, "lause": lause, "pea": pea, "n": n,
            "eraldi": eraldi, "eraldi_nim": eraldi_nim, "uldoskused": bool(eraldi),
            "esimene": _oskus(koik[0]["nimi"])}


def sec_oskused(A):
    O = oskused(A)
    if O is None:
        return ""
    V = oskuste_vastus(O)
    n = O["loetavaid"]
    # Kaks joonist (1.12.2026): oskused ja tööriistad on vastus küsimusele „mida õppida“; üldoskused
    # on eraldi, sest need on ees peaaegu igas valdkonnas ja ühel skaalal jääksid tööriistade tulbad nähtamatuks.
    tipud = _tipp(O["oskused"], 10, YLDISED)
    yldised = _tipp([r for r in O["oskused"] if r.get("ruhm") in YLDISED], 10)
    luhike = lambda nimi: nimi.split(" (")[0]  # noqa: E731  graafikul ilma sulgudeta („Pilveteenused“)

    def ribad(read, fookus=None):
        suurim = max(r["kuulutusi"] / n * 100 for r in read)
        samm = 5 if suurim <= 25 else (10 if suurim <= 50 else 20)
        lopp = -(-suurim // samm) * samm
        return ('<div class="kv-o">'
                + lihtribad([(luhike(r["nimi"]), r["kuulutusi"] / n * 100, f'{pr(r["kuulutusi"] / n * 100)}% ({r["kuulutusi"]})') for r in read],
                            lopp, samm=samm, k=1, fookus=fookus) + "</div>")

    graafik = ribad(tipud, "Tehisaru")
    kirjeldus = lambda read: "; ".join(f'{e(r["nimi"])} {pr(r["kuulutusi"] / n * 100)}%' for r in read)  # noqa: E731
    joonis_yld = f"""
  <figure aria-labelledby="g-yldised">
    <figcaption><span class="gt" id="g-yldised">{e(V["eraldi_nim"][0].upper() + V["eraldi_nim"][1:])}, % loetava tekstiga kuulutustest</span>
      <span class="gs">Eraldi joonis ja oma skaala: neid nimetab suur osa kuulutusi igas valdkonnas. Sulgudes kuulutuste arv.</span></figcaption>
    {ribad(yldised)}
    <p class="peidus">{kirjeldus(yldised)}.</p>
  </figure>""" if yldised else ""

    def osa(f):
        """Kui suur osa valdkonna loetavatest kuulutustest nimetab selle valdkonna sagedasemat oskust (peale üldoskuste)."""
        t = _tipp(f["oskused"], 1, YLDISED)
        return t[0]["kuulutusi"] / f["loetavaid"] if t and f["loetavaid"] else 0

    vald = sorted(O.get("valdkonniti", []), key=lambda f: (-osa(f), -f["loetavaid"]))
    loend = lambda t: ", ".join(f'{e(r["nimi"])} <b>{r["kuulutusi"]}</b>' for r in t)  # noqa: E731

    def rida(f):
        mitu = [r for r in f["oskused"] if r["kuulutusi"] >= OSKUS_VALDKONNAS]
        t = _tipp(mitu, OSKUSI_REAS, YLDISED)
        uld = _tipp([r for r in mitu if r.get("ruhm") in YLDISED], 4 if V["uldoskused"] else 3)
        return (f'<tr><th scope="row">{e(f["nimi"])}<br><small>{_arvt(f["loetavaid"])} loetavat kuulutust {_arvt(f["kuulutusi"])}-st</small></th>'
                f'<td>{loend(t) if t else "nimestiku oskusi ei nimetata"}</td>'
                + (f'<td>{loend(uld) if uld else "–"}</td>' if V["uldoskused"] else "") + "</tr>")

    ees, taga = vald[:12], vald[12:]
    veerg3 = f'<th scope="col">{e(V["eraldi_nim"][:1].upper() + V["eraldi_nim"][1:])}</th>' if V["uldoskused"] else ""
    tabel_ = lambda rr, cap: (f'{tbl_div("1:9em -3" if veerg3 else "1:9em")}<table class="tabel"><caption class="peidus">{cap}</caption>'  # noqa: E731
                              f'<thead><tr><th scope="col">Valdkond</th><th scope="col">Oskused ja tööriistad (kuulutuste arv)</th>'
                              f'{veerg3}</tr></thead>'
                              f'<tbody>{"".join(rida(f) for f in rr)}</tbody></table></div>')
    yks = ""
    if V["it_tipp"] and V["it_tipp"][0].get("tooandjaid"):
        t = V["it_tipp"][0]
        yks = (f'\n    <li><b>Üks tööandja võib anda kümneid kuulutusi.</b> IT-kuulutustes nimetab oskust „{e(_oskus(t["nimi"]))}“ {t["kuulutusi"]} kuulutust, '
               f'aga need tulevad {t["tooandjaid"]} nimega tööandjalt. Töötukassa vahendatud kuulutustes CV.ee tööandjat ei nimeta.</li>')
    veel = (f'<details class="tt-pl v-ava"><summary>Näita ülejäänud {len(taga)} valdkonda</summary>{tabel_(taga, "Oskused kuulutustes, väiksemad valdkonnad")}</details>'
            if taga else "")
    return f"""
<section class="jaotis" id="oskused" aria-labelledby="h-oskused">
  <header><h2 id="h-oskused">{tm.kys("Milliseid oskusi kuulutused nimetavad?", e(V["lause"]))}</h2>
  <p class="alam">CV.ee, {kp(O["kuupaev"])}. Jagaja on {_arvt(n)} kuulutust, mille teksti saab lugeda; ülejäänud {_arvt(O["kuulutusi"] - n)} on enamasti pildina ja nende nõudeid seire ei näe. Üks kuulutus võib nimetada mitut oskust, seega ridu ei liideta. Seire loendab {V["n"]} oskust ja tööriista{" ning eraldi " + V["eraldi"] if V["uldoskused"] else "; üldoskusi, nagu suhtlemisoskus ja meeskonnatöö, nende seas ei ole"}.</p></header>
  <figure aria-labelledby="g-oskused">
    <figcaption><span class="gt" id="g-oskused">Oskused ja tööriistad: {len(tipud)} enim nimetatut {V["n"]} jälgitu seast, % loetava tekstiga kuulutustest, CV.ee, {kp(O["kuupaev"])}</span>
      <span class="gs">Sulgudes kuulutuste arv. Jagaja: {_arvt(n)} kuulutust.</span></figcaption>
    {graafik}
    <p class="peidus">{kirjeldus(tipud)}.</p>
  </figure>{joonis_yld}
  <h3>Milliseid oskusi nimetab iga valdkond?</h3>
  <p class="alam">Iga valdkonna kuni viis kõige sagedasemat oskust, mida nimetab vähemalt {MITMES_KUULUTUSES[OSKUS_VALDKONNAS]} kuulutust{"; " + V["eraldi_nim"] + " on eraldi veerus, sest need on ees peaaegu igal pool" if V["uldoskused"] else ""}. Üleval on valdkonnad, kus suurim osa kuulutustest nimetab valdkonna kõige sagedasemat oskust. Valdkond on CV.ee enda liigitus; mitme valdkonnaga kuulutus on iga valdkonna all. Näidatud on valdkonnad, kus loetavaid kuulutusi on vähemalt {O.get("valdkonna_miinimum", 25)}.</p>
  {tabel_(ees, "Oskused kuulutustes valdkonna järgi")}
  {veel}
  <ul class="kmt-piir">
    <li><b>Loendus on märksõna järgi.</b> Seire nimestikus on {V["n"]} oskust ja tööriista{", lisaks " + V["eraldi_nim"] if V["uldoskused"] else ""}. Oskus, mida nimestikus pole, jääb loendamata, seega kehtib järjestus ainult nimestiku piires. Käsitsi ei ole kuulutusi kontrollitud.</li>
    <li><b>Nimetamine ei ole nõue.</b> Kuulutus võib oskust nimetada kohustusena, soovina või ettevõtte tutvustuses. Tehisaru real on sees ka kuulutused, kus tehisaru on ainult tööandja üldises lauses.{" Üldoskus, näiteks klienditeenindus, on kuulutuses sageli töö kirjeldus, mitte nõue." if V["uldoskused"] else ""}</li>{yks}
    <li><b>Üks portaal, üks päev.</b> Kuulutused näitavad, mida tööandjad praegu otsivad, mitte seda, mis oskused on aasta pärast olulised. Loendus algas {kp(loenduse_algus(O))}; muutust saab näidata, kui rida on pikem.</li>
  </ul>
  {allikarida([("CV.ee avalik otsing", "https://www.cv.ee/et/search", "kõik kuulutused, " + kp(O["kuupaev"]))])}
</section>"""


def oskuste_rida(A, leht=""):
    O = oskused(A)
    if O is None:
        return None
    V = oskuste_vastus(O)
    r = V["koik"][0]
    return dict(kys="Milliseid oskusi kuulutused nimetavad?", ank="oskused", leht=leht, ava="Ava oskused valdkonna järgi",
                sona=_ja([x["nimi"] if i == 0 else _oskus(x["nimi"]) for i, x in enumerate(V["koik"])]),
                arv=f'{pr(r["kuulutusi"] / O["loetavaid"] * 100)}%',
                all=f'{_oskus(r["nimi"])}: {r["kuulutusi"]} kuulutust {_arvt(O["loetavaid"])}-st, mille teksti saab lugeda' + (f'; {V["eraldi_nim"]} on eraldi' if V["uldoskused"] else ""),
                pilt="",
                mrk=(f"{V['lause']}. Loendus on märksõna järgi seire koostatud nimestikust ja käsitsi kontrollimata; "
                     "nimetamine ei tähenda alati nõuet."),
                liik="arvutatud", allikas="CV.ee avalik otsing", kuup=kp(O["kuupaev"]))
