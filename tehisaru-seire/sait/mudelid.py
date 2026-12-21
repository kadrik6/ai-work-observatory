"""Leht „Mudelid“ menüüs „Mis muutub?“ (Kadri 1.12.2026: avatud allikad, Artificial Analysisele ainult link).

Kaks avalikku testi, kumbki oma joonisel ja oma skaalal (neid ei teisendata teineteiseks):
  1. METR-i ajahorisont: kui pika tarkvaraülesande (inimeksperdi tööaja järgi) lahendab mudel pooltel kordadel. Arusaadav
     ühik, aga METR teatas 8.09.2026, et lehte enam ei uuendata, ja viimane mõõdetud mudel ilmus aprillis 2026.
  2. Epoch AI koondindeks: uueneb iga päev (sait/lae_mudelid.py) ja näitab, kas rekordid on pärast seda edasi tulnud.
Mõlemad on testid, mitte tööturu statistika. Leht ütleb seda iga joonise juures ja ei anna nõu.
Andmed: sisu/mudelite-voimekus.json. Litsentsid: METR CC BY 4.0, Epoch AI CC BY; viide on iga joonise all.
"""
import datetime
import math

from andmekiht import AndmeViga
from komponendid import e, faktid, kp, pr, tabel, tbl_div

KUU_PAEVI = 365.25 / 12
X_ALGUS = datetime.date(2023, 1, 1)
PIIRID_MIN = [(1, "1 min"), (10, "10 min"), (60, "1 tund"), (480, "8 tundi")]   # 8 tundi = üks tööpäev
Y_MIN, Y_MAX = 1.5, 9000   # ülemine piir jätab viimase mudeli sildile ruumi
KUUD_SEES = ["jaanuaris", "veebruaris", "märtsis", "aprillis", "mais", "juunis", "juulis", "augustis", "septembris",
             "oktoobris", "novembris", "detsembris"]


TOP_N = 10


def paev(iso):
    return datetime.date.fromisoformat(iso)


def kestus(minuteid):
    """Minutid → „4 min“, „1 tund“, „3,4 tundi“, „17 tundi“."""
    if minuteid < 55:
        return f"{round(minuteid)} min"
    h = minuteid / 60
    if h >= 9.95:
        return f"{round(h)} tundi"
    h = round(h, 1)
    return "1 tund" if h == 1 else f"{pr(h, 0 if h == int(h) else 1)} tundi"


def aasta_tagasi(p, n=1):
    try:
        return p.replace(year=p.year - n)
    except ValueError:  # 29. veebruar
        return p.replace(year=p.year - n, day=28)


def rekord_paeval(R, p):
    """Kõrgeim indeks mudelitel, mis olid päevaks p ilmunud."""
    enne = [r for r in R if paev(r["ilmus"]) <= p]
    if not enne:
        raise AndmeViga(f"Epoch AI rekordite loend ei ulatu päevani {p}")
    return enne[-1]


def kokkuvote(D):
    """Kõik lehe numbrid ühest kohast: pealkirjad, joonised ja testid loevad sama sõnastikku."""
    M, E = D["metr"], D["epoch"]
    mud, rek = M["mudelid"], E.get("rekordid") or []
    if len(mud) < 5 or len(rek) < 5:
        raise AndmeViga("mudelite-voimekus.json: METR-i mudeleid või Epoch AI rekordeid on liiga vähe")
    if [m["ilmus"] for m in mud] != sorted(m["ilmus"] for m in mud) or [r["ilmus"] for r in rek] != sorted(r["ilmus"] for r in rek):
        raise AndmeViga("mudelite-voimekus.json: read ei ole ilmumise järjekorras")
    if any(b["eci"] <= a["eci"] for a, b in zip(rek, rek[1:])):
        raise AndmeViga("mudelite-voimekus.json: Epoch AI rekordite loendis ei ole iga rida eelmisest kõrgem")
    k = M["kahekordistub_paevi"]
    viimane, loetud = mud[-1], paev(E["loetud"])
    parast = [r for r in rek if r["ilmus"] > viimane["ilmus"]]
    nyyd, a1, a2 = rekord_paeval(rek, loetud), rekord_paeval(rek, aasta_tagasi(loetud)), rekord_paeval(rek, aasta_tagasi(loetud, 2))
    return dict(
        mud=mud, rek=rek, esimene=mud[0], viimane=viimane, loetud=loetud,
        kuid=k["hinnang"] / KUU_PAEVI, kuid_alumine=k["alumine"] / KUU_PAEVI, kuid_ulemine=k["ulemine"] / KUU_PAEVI, alates=k["alates"],
        ebakindel=M["ebakindel_alates_min"], yle_piiri=viimane["min"] > M["ebakindel_alates_min"],
        parast=parast, nyyd=nyyd, kasv=nyyd["eci"] - a1["eci"], kasv_enne=a1["eci"] - a2["eci"],
        # Kadri 2.12.2026: kümme kõrgeimat joonise kõrval. Kõigi mudelite kümme tuleb laadijast (lae_mudelid.korgeimad);
        # kuni seda failis pole, on tabelis kümme kõrgeimat rekordit ja pealdis ütleb seda.
        top=(E.get("korgeimad") or sorted(rek, key=lambda r: (-r["eci"], r["ilmus"]))[:TOP_N]), top_koik=bool(E.get("korgeimad")),
        esimene_yle=lambda piir: next((m for m in mud if m["min"] >= piir), None))


# ---------------------------------------------------------------- joonised

def _raam(W, H, L, R, T, B, x1):
    X = lambda p: L + (p - X_ALGUS).days / (x1 - X_ALGUS).days * (W - L - R)  # noqa: E731
    out = []
    for y in range(X_ALGUS.year, x1.year + 1):
        x = X(datetime.date(y, 1, 1))
        out.append(f'<line class="mv-gr" x1="{x:.1f}" x2="{x:.1f}" y1="{T}" y2="{H - B}"/>'
                   f'<text class="mv-tx" x="{x + 4:.1f}" y="{H - B + 16}">{y}</text>')
    return X, out


def _vahe(X, T, H, B, algus, x1, silt, kitsas):
    """Hall ala: aeg pärast METR-i viimast mõõdetud mudelit (mõlemal joonisel sama, et neid saaks kõrvuti lugeda)."""
    xa, xb = X(algus), X(x1)
    tekst = "" if kitsas or not silt else f'<text class="mv-tx" x="{xa + 6:.1f}" y="{H - B - 8}">{e(silt)}</text>'
    return f'<rect class="mv-vahe" x="{xa:.1f}" y="{T}" width="{xb - xa:.1f}" height="{H - B - T}"/>' + tekst


def horisont_svg(K, W, kitsas):
    """Ajahorisont logaritmilisel teljel: sirge joon tähendab ühtlast kahekordistumist."""
    H, L, R, T, B = (300, 58, 14, 12, 26) if kitsas else (320, 64, 24, 12, 26)
    x1 = K["loetud"]
    X, out = _raam(W, H, L, R, T, B, x1)
    ly = lambda v: math.log(min(max(v, Y_MIN), Y_MAX))  # noqa: E731
    Y = lambda v: T + (1 - (ly(v) - math.log(Y_MIN)) / (math.log(Y_MAX) - math.log(Y_MIN))) * (H - T - B)  # noqa: E731
    out.insert(0, _vahe(X, T, H, B, paev(K["viimane"]["ilmus"]), x1, "mõõtmata", kitsas))
    for v, silt in PIIRID_MIN:
        out.append(f'<line class="mv-gr" x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                   f'<text class="mv-tx" x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{silt}</text>')
    yp = Y(K["ebakindel"])
    out.append(f'<line class="mv-piir" x1="{L}" x2="{W - R}" y1="{yp:.1f}" y2="{yp:.1f}"/>'
               f'<text class="mv-tx" x="{L + 6}" y="{yp + 15 if kitsas else yp - 6:.1f}">üle {round(K["ebakindel"] / 60)} tunni '
               f'{"ebakindel" if kitsas else "on mõõtmine ebakindel"}</text>')
    pts = [(X(paev(m["ilmus"])), Y(m["min"]), m) for m in K["mud"]]
    out += [f'<line class="mv-ci" x1="{x:.1f}" x2="{x:.1f}" y1="{Y(m["ulemine"]):.1f}" y2="{Y(m["alumine"]):.1f}"/>' for x, _, m in pts]
    out.append(f'<polyline class="mv-joon" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts)}"/>')
    for x, y, m in pts:
        f = m is K["viimane"]
        out.append(f'<circle class="mv-p{" f" if f else ""}" cx="{x:.1f}" cy="{y:.1f}" r="{5 if f else 3.5}">'
                   f'<title>{e(m["nimi"])}, {kp(m["ilmus"])}: {kestus(m["min"])}</title></circle>')
    sildid = [K["esimene"], K["esimene_yle"](60), K["viimane"]]   # rohkem silte läheks joonise ülaosas üksteise peale
    naidatud = []
    for m in sildid:
        if m is None or m in naidatud:
            continue
        naidatud.append(m)
        x, y = X(paev(m["ilmus"])), Y(m["min"])
        if m is K["esimene"]:
            out.append(f'<text class="mv-tx t" x="{x + 9:.1f}" y="{y + 16:.1f}">{e(m["nimi"])}, {kestus(m["min"])}</text>')
        else:
            out.append(f'<text class="mv-tx {"f" if m is K["viimane"] else "t"}" x="{x - 9:.1f}" y="{y - 9:.1f}" text-anchor="end">'
                       f'{e(m["nimi"])}, {kestus(m["min"])}</text>')
    silt = (f'Ajahorisont {K["esimene"]["ilmus"][:4]}–{K["viimane"]["ilmus"][:4]}: {K["esimene"]["nimi"]} {kestus(K["esimene"]["min"])}, '
            f'{K["viimane"]["nimi"]} {kestus(K["viimane"]["min"])}')
    return (f'<svg class="mv-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{e(silt)}" style="max-width:{W}px">{"".join(out)}</svg>', naidatud)


def eci_svg(K, W, kitsas):
    """Koondindeksi rekord ajas: aste tõuseb päeval, mil ilmus mudel, mille indeks on kõigist varasematest kõrgem."""
    H, L, R, T, B = (240, 40, 14, 12, 26) if kitsas else (260, 64, 24, 12, 26)
    x1 = K["loetud"]
    X, out = _raam(W, H, L, R, T, B, x1)
    rek = [r for r in K["rek"] if paev(r["ilmus"]) >= X_ALGUS]
    y0 = math.floor(min(r["eci"] for r in rek) / 20) * 20
    y1 = math.ceil((K["nyyd"]["eci"] + 4) / 20) * 20
    Y = lambda v: T + (1 - (v - y0) / (y1 - y0)) * (H - T - B)  # noqa: E731
    out.insert(0, _vahe(X, T, H, B, paev(K["viimane"]["ilmus"]), x1, "", kitsas))
    for v in range(y0, y1 + 1, 20):
        out.append(f'<line class="mv-gr" x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                   f'<text class="mv-tx" x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    tee, eel = [], None
    for r in rek:
        x, y = X(paev(r["ilmus"])), Y(r["eci"])
        tee += ([f"{x:.1f},{Y(eel):.1f}"] if eel is not None else []) + [f"{x:.1f},{y:.1f}"]
        eel = r["eci"]
    tee.append(f"{X(x1):.1f},{Y(eel):.1f}")
    out.append(f'<polyline class="mv-joon" points="{" ".join(tee)}"/>')
    for r in rek:
        f = r is K["nyyd"]
        out.append(f'<circle class="mv-p{" f" if f else ""}" cx="{X(paev(r["ilmus"])):.1f}" cy="{Y(r["eci"]):.1f}" r="{5 if f else 3}">'
                   f'<title>{e(r["nimi"])}, {kp(r["ilmus"])}: {pr(r["eci"], 0)}</title></circle>')
    n = K["nyyd"]
    sama = lambda a, b: a["nimi"] == b["nimi"] and a["ilmus"] == b["ilmus"]  # noqa: E731
    juht = next((i for i, t in enumerate(K["top"]) if sama(t, n)), None)
    dmv = f' data-mv="{juht}"' if juht is not None else ""
    out.append(f'<text class="mv-tx f"{dmv} x="{X(paev(n["ilmus"])) - 9:.1f}" y="{Y(n["eci"]) - 9:.1f}" text-anchor="end">'
               f'{e(n["nimi"])}, {pr(n["eci"], 0)}</text>')
    # Tabeli rida tõstab mudeli esile (Kadri 2.12.2026): punkt ja nimi on peidus, kuni lugeja viib hiire reale, liigub sinna
    # klaviatuuriga või puudutab seda. Nimi on punkti all, et see ei läheks alati nähtava esikoha nime peale.
    for i, t in enumerate(K["top"]):
        if i == juht or paev(t["ilmus"]) < X_ALGUS:
            continue
        x, y = X(paev(t["ilmus"])), Y(t["eci"])
        out.append(f'<g class="mv-tp" data-mv="{i}"><circle cx="{x:.1f}" cy="{y:.1f}" r="5"/>'
                   f'<text class="mv-tx f" x="{x - 9:.1f}" y="{y + 20:.1f}" text-anchor="end">{i + 1}. {e(t["nimi"])}, {pr(t["eci"], 0)}</text></g>')
    silt = f'Epoch AI koondindeksi rekord {rek[0]["ilmus"][:4]}–{n["ilmus"][:4]}: viimane rekord {pr(n["eci"], 0)}, {n["nimi"]}, {kp(n["ilmus"])}'
    return f'<svg class="mv-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{e(silt)}" style="max-width:{W}px">{"".join(out)}</svg>'


def _kaks(lai, kitsas):
    return f'<div class="mv-lai">{lai}</div><div class="mv-kitsas">{kitsas}</div>'


def _viide(S, lisa):
    """CC BY nõuab autorit, allikat ja litsentsi; link viib andmete juurde."""
    return (f'<p class="allikas">Allikas: <a href="{e(S["url"])}">{e(S["allikas"])}</a>, litsents '
            f'<a href="{e(S["litsentsi_url"])}">{e(S["litsents"])}</a>; {lisa}.</p>')


# ---------------------------------------------------------------- leht

def h1(A):
    """Lehe „Mudelid“ pealkiri ¦ lause ¶ allikas (Kadri 3.12 ja 9.12.2026: „Mudelite võimekus“ oli silt, mitte leid).
    Pealkirjas on kahekordistumise aeg, mitte viimase mudeli tundide arv, sest nii pika ülesande mõõtmist peab METR ise ebakindlaks."""
    D = A.get("mudelite_voimekus")
    if not D:
        raise AndmeViga("Leht „Mudelid“ vajab faili sisu/mudelite-voimekus.json")
    K, M = kokkuvote(D), D["metr"]
    return (f'Mudeli lahendatava ülesande pikkus kahekordistus {K["esimene"]["ilmus"][:4]}–{K["viimane"]["ilmus"][:4]} **umbes iga {pr(K["kuid"], 0)} kuu järel** ¦ '
            f'Pikkus on aeg, mis kulub samale ülesandele asjatundjal; mudel lahendab selle pooltel kordadel. '
            f'Test mõõdab tulemust katses, mitte seda, mida mudel töökohal muudab. ¶ '
            f'[{M["allikas"]}]({M["url"]}), viimane mõõtmine lisatud {kp(M["viimane_mootmine_lisatud"])}')


def jaotis(A):
    D = A.get("mudelite_voimekus")
    if not D:
        raise AndmeViga("Leht „Mudelid“ vajab faili sisu/mudelite-voimekus.json")
    K = kokkuvote(D)
    M, E, AA = D["metr"], D["epoch"], D["hinnavordlus"]
    esim, viim, nyyd = K["esimene"], K["viimane"], K["nyyd"]
    (lai, _), (kits, _) = horisont_svg(K, 660, False), horisont_svg(K, 330, True)
    ilmus = f'{viim["ilmus"][:4]}. aasta {KUUD_SEES[int(viim["ilmus"][5:7]) - 1]}'
    kuud_vahemik = f'{pr(K["kuid_alumine"])}–{pr(K["kuid_ulemine"])}'
    m_tabel = tabel(["Mudel", "Ilmus", "Ülesande pikkus", "Usaldusvahemik"],
                    [[e(m["nimi"]), kp(m["ilmus"]), kestus(m["min"]), f'{kestus(m["alumine"])} kuni {kestus(m["ulemine"])}'] for m in K["mud"]],
                    pealdis="METR-i ajahorisont mudeli kaupa: ülesande pikkus, mille mudel lahendab pooltel kordadel", numbrid=[], tel="-4")
    sec_m = f"""
<section class="jaotis" id="horisont" aria-labelledby="h-horisont">
  <header>
    <h2 id="h-horisont"><span class="kys">Kui pika ülesande teeb mudel üksi lõpuni?</span> <b>{esim["ilmus"][:4]}. aastal {kestus(esim["min"])}, {ilmus} {kestus(viim["min"])}</b></h2>
    <p class="alam">{e(esim["nimi"])} ({esim["ilmus"][:4]}) lahendas pooltel kordadel ülesande, mis võtab asjatundjalt {kestus(esim["min"]).replace(" min", " minutit")}. Viimasel mõõdetud mudelil, mis ilmus {ilmus}, oli see {kestus(viim["min"])}{", aga nii pika ülesande mõõtmine on METR-i sõnul ebakindel" if K["yle_piiri"] else ""}. METR teatas {kp(M["ei_uuene_alates"])}, et seda lehte enam ei uuendata.</p>
  </header>
  <div class="kaks">
  <figure aria-labelledby="g-horisont">
    <figcaption><span class="gt" id="g-horisont">Ülesande pikkus, mille mudel lahendab pooltel kordadel</span>
      <span class="gs">Pikkus on asjatundja tööaeg, mitte mudeli tööaeg. Tarkvara-, masinõppe- ja küberturbeülesanded. Telg on logaritmiline: iga samm üles on mitu korda pikem ülesanne. Püstkriips on usaldusvahemik, hall ala on aeg, mille kohta mõõtmist ei ole.</span></figcaption>
    {_kaks(lai, kits)}
    {_viide(M, f'viimane mõõtmine lisatud {kp(M["viimane_mootmine_lisatud"])}, loetud {kp(M["loetud"])}')}
  </figure>
  <div class="kulg">{faktid([
      ("Mida see ei näita", "risk", "Test ei ütle, et mudel teeb ära tööpäeva jagu tööd. Ülesanded on selgelt piiritletud ja tulemust kontrollib arvuti. "
       "METR-i enda sõnul vajab enamik päris tööst eelteadmisi ja suhtlemist ning segasemates ülesannetes olid tulemused kehvemad."),
      ("Pooltel kordadel", "", f"Sama pikkusega ülesannetest jääb umbes pool lahendamata. Kahekordistumise aeg {K['alates']}. aastast on "
       f"hinnang vahemikuga {kuud_vahemik} kuud."),
      ("Kes on mõõdetud", "", "Joonisel on ainult mudelid, mis olid ilmumise ajal METR-i mõõdetutest parimad. METR ei mõõtnud kõiki mudeleid."),
  ])}</div>
  </div>
  <details><summary>Näita andmetabelit</summary>{m_tabel}</details>
</section>"""

    n_p = len(K["parast"])
    if n_p:
        vastus = f'Jah: teise mõõdiku, Epoch AI koondindeksi rekord on pärast seda uuenenud {n_p} {"kord" if n_p == 1 else "korda"}, viimati {kp(nyyd["ilmus"])}'
    else:
        vastus = "Teise mõõdiku, Epoch AI koondindeksi rekord ei ole pärast seda uuenenud"
    kinni = [r for r in K["rek"] if r["alumine"] is None]   # Epoch AI kinnitatud võrdluspunktid (usaldusvahemikku ei ole)
    ankrud = (": " + " ja ".join(f'{e(r["nimi"])} on {pr(r["eci"], 0)}' for r in kinni)) if kinni else ""
    e_tabel = tabel(["Mudel", "Arendaja", "Ilmus", "Koondindeks", "Usaldusvahemik"],
                    [[e(r["nimi"]), e(r["arendaja"]), kp(r["ilmus"]), pr(r["eci"]),
                      f'{pr(r["alumine"])}–{pr(r["ulemine"])}' if r["alumine"] is not None else "kinnitatud võrdluspunkt"] for r in K["rek"]],
                    pealdis="Epoch AI koondindeksi rekordid ilmumise järjekorras", numbrid=[], tel="-2 -5")
    top_read = "".join(
        f'<tr data-mv="{i}" tabindex="0"><td class="n">{i + 1}.</td><th scope="row">{e(t["nimi"])}<small>{e(t["arendaja"])}</small></th>'
        f'<td class="n">{pr(t["eci"], 0)}</td><td>{kp(t["ilmus"])}</td></tr>' for i, t in enumerate(K["top"]))
    top_pealdis = (f'Kümme kõrgeima koondindeksiga mudelit {E["mudeleid"]} mudeli seast' if K["top_koik"]
                   else "Kümme kõrgeima koondindeksiga mudelit nende seas, mis ilmudes ületasid kõik varasemad")
    top_tabel = f"""<div class="mv-top-k"><p class="gt" id="g-mv-top">{top_pealdis}</p>
    <p class="ps">Vii hiir reale, liigu sinna klaviatuuriga või puuduta seda: mudel tuleb joonisel esile.</p>
    {tbl_div("1:2.6em -4")}<table class="mv-top" aria-labelledby="g-mv-top"><thead><tr><th scope="col">Koht</th><th scope="col">Mudel</th>
    <th scope="col" class="n">Indeks</th><th scope="col">Ilmus</th></tr></thead><tbody>{top_read}</tbody></table></div></div>"""
    sec_e = f"""
<section class="jaotis" id="koondindeks" aria-labelledby="h-koondindeks">
  <header>
    <h2 id="h-koondindeks"><span class="kys">Kas kasv on pärast METR-i viimast mõõtmist jätkunud?</span> <b>{vastus}</b></h2>
    <p class="alam">Epoch AI koondab paljude testide tulemused ühele skaalale ja uuendab seda iga päev. Viimase 12 kuuga tõusis rekord {pr(K["kasv"], 0)} punkti, sellele eelnenud 12 kuuga {pr(K["kasv_enne"], 0)} punkti.</p>
  </header>
  <div class="kaks">
  <figure aria-labelledby="g-koondindeks">
    <figcaption><span class="gt" id="g-koondindeks">Kõrgeim koondindeks selleks päevaks ilmunud mudelite seas</span>
      <span class="gs">Punkt on mudel, mis ilmudes ületas kõik varasemad. Hall ala on aeg, mille kohta METR-i mõõtmist ei ole. Indeksi arv üksi ei tähenda midagi; võrrelda saab mudeleid omavahel.</span></figcaption>
    {_kaks(eci_svg(K, 660, False), eci_svg(K, 330, True))}
    {_viide(E, f'{E["mudeleid"]} mudelit, loetud {kp(E["loetud"])}')}
  </figure>
  <div class="kulg">{top_tabel}{faktid([
      ("Mida see ei näita", "risk", "Indeks näitab, kui hästi mudelid teste lahendavad, mitte seda, mida need töökohal muudavad. "
       "Seda ei saa ümber arvutada tundideks ega töökohtadeks."),
      ("Arv muutub", "", "Epoch AI arvutab kõik väärtused iga uue tulemusega uuesti, seepärast võivad arvud veidi nihkuda. "
       "Värske mudeli arv võib muutuda rohkem, kuni testitulemusi lisandub."),
      ("Skaala", "", f"Skaala on kokkuleppeline{ankrud}. Arendajad võivad mudeleid testide jaoks häälestada."),
  ])}</div>
  </div>
  <details><summary>Näita andmetabelit</summary>{e_tabel}</details>
</section>"""

    sec_aa = f"""
<section class="jaotis" id="hind" aria-labelledby="h-hind">
  <header>
    <h2 id="h-hind"><span class="kys">Kust näeb mudelite hinda ja kiirust?</span> <b>Neid võrdleb {e(AA["nimi"])}</b></h2>
    <p class="alam"><a href="{e(AA["url"])}">{e(AA["nimi"])}</a> mõõdab mudelite hinda, kiirust ja testitulemusi. Seire nende numbreid ei näita, sest lehe kasutustingimused ei luba neid kopeerida.</p>
  </header>
</section>"""
    return sec_m + sec_e + sec_aa
