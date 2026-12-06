"""Leht „Kristallkuul“ menüüs „Mis muutub?“ (Kadri 5.12.2026, variant E1).

Kadri 5.12.2026: tehisaru arengu ennustused on erand saidi reeglist „fakt, mitte arvamus“, sest maailm muutub väga kiiresti
ja muutus võib inimkonnale olla väga suur. Inimesed peaksid ennustustest, nende põhjendustest ja tõenäosusest teadlikud olema.
Seepärast näitab leht ennustust kontrollitava väitena: kes, millal, mida täpselt, millise tõenäosusega, mis tähtajaks,
miks ja kus see on öeldud. Kui tähtaeg möödub, ütleb olek, kas ennustus täitus. Tähtajata riskihinnangud on eraldi ja
märgitud, et neid ei saa kontrollida.

Andmed: sisu/ennustused.json (iga rida on avatud originaalist, kuupäev väljal „loetud“).
"""
import datetime

from andmekiht import AndmeViga
from komponendid import e, faktid, kp, tabel

OLEKUD = ("ees", "taitus", "ei_taitunud", "ei_saa")
X0, X1 = 2024.0, 2037.0          # ajatelje vahemik; hilisem tähtaeg on joonise paremas servas noolega
VALJAD = ("id", "kes", "kes_luhike", "marksona", "roll", "oeldud", "mida", "toenaosus", "tahtaeg", "tahtaeg_y", "pohjendus", "tsitaat", "allikas", "url", "olek")


def aasta(iso):
    """'2026-11-10' / '2026-11' / '2026' → kümnendaasta (kuu keskpaik, aasta keskpaik)."""
    o = [int(x) for x in str(iso).split("-")]
    if len(o) == 1:
        return o[0] + 0.5
    if len(o) == 2:
        return o[0] + (o[1] - 0.5) / 12
    p = datetime.date(*o)
    return o[0] + (p.timetuple().tm_yday - 0.5) / (366 if o[0] % 4 == 0 else 365)


def kuu_vahe(a, b):
    """Kahe kümnendaasta vahe kuudes, ümardatud."""
    return round(abs(a - b) * 12)


def kokkuvote(D):
    E, N = D["ennustused"], D["nihked"]
    if len(E) < 5:
        raise AndmeViga("ennustused.json: ennustusi on liiga vähe")
    for r in E:
        puudu = [v for v in VALJAD if not r.get(v)]
        if puudu:
            raise AndmeViga(f"ennustused.json rida {r.get('id')}: puudu {', '.join(puudu)}")
        if r["olek"] not in OLEKUD:
            raise AndmeViga(f"ennustused.json rida {r['id']}: tundmatu olek {r['olek']}")
        if r["olek"] != "ees" and not r.get("oleku_selgitus"):
            raise AndmeViga(f"ennustused.json rida {r['id']}: möödunud tähtajaga real peab olema oleku selgitus")
        if not r["url"].startswith("https://"):
            raise AndmeViga(f"ennustused.json rida {r['id']}: allika link puudub")
    loetud = aasta(D["loetud"])
    for r in E:   # tähtaeg möödas, aga olek ütleb „ees“: rida tuleb üle vaadata, mitte vaikselt edasi näidata
        if r["olek"] == "ees" and r["tahtaeg_y"] < loetud - 1 / 24:
            raise AndmeViga(f"ennustused.json rida {r['id']}: tähtaeg {r['tahtaeg']} on möödas, olek vajab uuendamist")
    P = N["punktid"]
    if [p["oeldud"] for p in P] != sorted(p["oeldud"] for p in P):
        raise AndmeViga("ennustused.json nihked: punktid ei ole ajalises järjekorras")
    korgeim = max(P, key=lambda p: p["y"])
    E = sorted(E, key=lambda r: r["tahtaeg_y"])
    jargmine = next((r["id"] for r in E if r["olek"] == "ees"), E[0]["id"])  # paneel avaneb järgmise tähtajaga
    return dict(E=E, jargmine=jargmine, P=P, viimane=P[-1], korgeim=korgeim, loetud=loetud,
                nihe_kuud=kuu_vahe(korgeim["y"], P[-1]["y"]), nihe_aeg=kuu_vahe(aasta(korgeim["oeldud"]), aasta(P[-1]["oeldud"])))


# ---------------------------------------------------------------- joonised

def nihked_svg(K, W, kitsas):
    """Kokotajlo mediaan ajas: x = millal öeldi, y = mis ajaks. Horisontaalne joon „täna“ näitab, kui lähedal see on."""
    H, L, R, T, B = (280, 44, 16, 14, 26) if kitsas else (300, 56, 24, 14, 26)
    P = K["P"]
    x0, x1 = 2021.0, 2027.0
    y0, y1 = 2026.0, 2031.0
    X = lambda v: L + (v - x0) / (x1 - x0) * (W - L - R)  # noqa: E731
    Y = lambda v: T + (1 - (v - y0) / (y1 - y0)) * (H - T - B)  # noqa: E731
    out = []
    for a in range(int(x0), int(x1) + 1, 1 if not kitsas else 2):
        out.append(f'<line class="mv-gr" x1="{X(a):.1f}" x2="{X(a):.1f}" y1="{T}" y2="{H - B}"/>'
                   f'<text class="mv-tx" x="{X(a) + 4:.1f}" y="{H - B + 16}">{a}</text>')
    for a in range(int(y0), int(y1) + 1):
        out.append(f'<line class="mv-gr" x1="{L}" x2="{W - R}" y1="{Y(a):.1f}" y2="{Y(a):.1f}"/>'
                   f'<text class="mv-tx" x="{L - 6}" y="{Y(a) + 4:.1f}" text-anchor="end">{a}</text>')
    yt = Y(K["loetud"])
    out.append(f'<line class="mv-piir" x1="{L}" x2="{W - R}" y1="{yt:.1f}" y2="{yt:.1f}"/>'
               f'<text class="mv-tx" x="{L + 6}" y="{yt + 15:.1f}">täna</text>')
    pts = [(X(aasta(p["oeldud"])), Y(p["y"]), p) for p in P]
    out.append(f'<polyline class="mv-joon" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts)}"/>')
    # laial joonisel kõik peale kahe 2025. aasta lõpu punkti, mis jäävad kõrgeima kõrvale (silt on punkti vihjes)
    naita = ({id(K["viimane"]), id(K["korgeim"]), id(P[0])} if kitsas
             else {id(p) for p in P if not ("2025-06" <= p["oeldud"] < K["korgeim"]["oeldud"])})
    for x, y, p in pts:
        f = p is K["viimane"]
        out.append(f'<circle class="mv-p{" f" if f else ""}" cx="{x:.1f}" cy="{y:.1f}" r="{5 if f else 3.5}">'
                   f'<title>{kp(p["oeldud"])}: {e(p["silt"])}</title></circle>')
        if id(p) in naita:
            ankur = "end" if x > W * 0.8 else "middle"
            dy = 16 if (p is K["viimane"] or p["y"] < 2028) else -9
            out.append(f'<text class="mv-tx {"f" if f else "t"}" x="{x - (6 if ankur == "end" else 0):.1f}" y="{y + dy:.1f}" '
                       f'text-anchor="{ankur}">{e(p["silt"])}</text>')
    silt = (f'{K["P"][0]["oeldud"][:4]}–{K["viimane"]["oeldud"][:4]}: mediaan {P[0]["silt"]}, kõrgeim {K["korgeim"]["silt"]}, '
            f'viimati {K["viimane"]["silt"]}')
    return f'<svg class="mv-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{e(silt)}" style="max-width:{W}px">{"".join(out)}</svg>'


def _marker(olek, x, y):
    """Olek ei ole ainult värv: igal olekul on oma kuju (legend joonise all)."""
    if olek == "taitus":
        return f'<circle class="en-m taitus" cx="{x:.1f}" cy="{y:.1f}" r="6"/>'
    if olek == "ei_taitunud":
        return (f'<path class="en-m ei" d="M{x - 5:.1f},{y - 5:.1f}L{x + 5:.1f},{y + 5:.1f}M{x - 5:.1f},{y + 5:.1f}'
                f'L{x + 5:.1f},{y - 5:.1f}"/>')
    if olek == "ei_saa":
        return f'<rect class="en-m eisaa" x="{x - 5:.1f}" y="{y - 5:.1f}" width="10" height="10"/>'
    return f'<circle class="en-m ees" cx="{x:.1f}" cy="{y:.1f}" r="5.5"/>'


def ajatelg_svg(K, W, kitsas):
    """Iga ennustus on rida: joon algab ütlemise päeval ja lõpeb tähtajal. Silt on joone kohal, et telefonis mahuks.
    Kadri 5.12.2026: sildis on lühike sisu märksõna ja rida on link: klõps avab põhjenduse joonise kõrval (sait.js)."""
    rida = 40
    L, R, T, B = 8, (44 if kitsas else 60), 24, 26
    H = T + rida * len(K["E"]) + B
    X = lambda v: L + (min(v, X1) - X0) / (X1 - X0) * (W - L - R)  # noqa: E731
    out = []
    for a in range(int(X0), int(X1) + 1, 2 if kitsas else 1):
        out.append(f'<line class="mv-gr" x1="{X(a):.1f}" x2="{X(a):.1f}" y1="{T}" y2="{H - B}"/>'
                   f'<text class="mv-tx" x="{X(a) + 3:.1f}" y="{H - B + 16}">{a}</text>')
    xt = X(K["loetud"])
    out.append(f'<line class="mv-piir" x1="{xt:.1f}" x2="{xt:.1f}" y1="{T}" y2="{H - B}"/>'
               f'<text class="mv-tx" x="{xt + 4:.1f}" y="{T - 8}">täna</text>')
    for i, r in enumerate(K["E"]):
        y = T + rida * i + 30
        xa, xb = X(aasta(r["oeldud"])), X(r["tahtaeg_y"])
        tt = r["tahtaeg_silt"] if r.get("tahtaeg_silt") else _tahtaeg(r)
        osa = [f'<rect class="en-rb" x="0" y="{y - 26}" width="{W}" height="{rida}" rx="3"/>',
               f'<line class="en-j" x1="{xa:.1f}" x2="{xb:.1f}" y1="{y}" y2="{y}"/>']
        if r.get("tahtaeg_algus"):
            osa.append(f'<line class="en-aken" x1="{X(aasta(r["tahtaeg_algus"])):.1f}" x2="{xb:.1f}" y1="{y}" y2="{y}"/>')
        osa.append(f'<circle class="en-a" cx="{xa:.1f}" cy="{y}" r="2.5"/>')
        osa.append(_marker(r["olek"], xb, y))
        if r["tahtaeg_y"] > X1:
            osa.append(f'<text class="mv-tx t" x="{xb + 9:.1f}" y="{y + 4}">{r["tahtaeg"][:4]} →</text>')
        lisa = e(r["kes_luhike"]) if kitsas else f'{e(r["kes_luhike"])}, {tt}'
        osa.append(f'<text class="mv-tx" x="{min(xa, W - R - 260):.1f}" y="{y - 9}"><tspan class="en-mks">{e(r["marksona"])}</tspan> · {lisa}</text>')
        nimi = f'{r["marksona"]}: {r["kes"]}, tähtaeg {tt}, {K_OLEK.get(r["olek"])}. Ava põhjendus'
        out.append(f'<a class="en-r" href="#e-{e(r["id"])}" data-en="{e(r["id"])}" aria-label="{e(nimi)}">{"".join(osa)}</a>')
    return (f'<svg class="mv-svg en-svg" viewBox="0 0 {W} {H}" role="group" aria-label="Ennustused ütlemise päevast tähtajani"'
            f' style="max-width:{W}px">{"".join(out)}</svg>')


K_OLEK = {"ees": "tähtaeg ees", "taitus": "täitus", "ei_taitunud": "ei täitunud", "ei_saa": "ei saa kontrollida"}


def _tahtaeg(r):
    a = f'{kp(r["tahtaeg_algus"])}–{kp(r["tahtaeg"])}' if r.get("tahtaeg_algus") else kp(r["tahtaeg"])
    return a


def _kaks(lai, kitsas):
    return f'<div class="mv-lai">{lai}</div><div class="mv-kitsas">{kitsas}</div>'


def _legend(D):
    O = D["olekud"]
    kuju = {"ees": '<svg viewBox="0 0 14 14" aria-hidden="true">' + _marker("ees", 7, 7) + "</svg>",
            "taitus": '<svg viewBox="0 0 14 14" aria-hidden="true">' + _marker("taitus", 7, 7) + "</svg>",
            "ei_taitunud": '<svg viewBox="0 0 14 14" aria-hidden="true">' + _marker("ei_taitunud", 7, 7) + "</svg>",
            "ei_saa": '<svg viewBox="0 0 14 14" aria-hidden="true">' + _marker("ei_saa", 7, 7) + "</svg>"}
    return '<p class="en-leg">' + "".join(f'<span>{kuju[k]}{e(O[k])}</span>' for k in OLEKUD) + "</p>"


def _kaart(r, O):
    lisa = f'<p class="en-mk">{e(r["markus"])}</p>' if r.get("markus") else ""
    olek = f'<p class="en-ol"><b>{e(O[r["olek"]])}.</b> {e(r["oleku_selgitus"])}</p>' if r.get("oleku_selgitus") else ""
    return f"""<article class="en-k" id="e-{e(r["id"])}">
  <p class="en-kes"><b>{e(r["kes"])}</b>, {e(r["roll"])} · {kp(r["oeldud"])}</p>
  <p class="en-mida">{e(r["mida"])}</p>
  <dl class="en-dl"><div><dt>Tõenäosus</dt><dd>{e(r["toenaosus"])}</dd></div><div><dt>Tähtaeg</dt><dd>{_tahtaeg(r)}</dd></div>
  <div><dt>Olek</dt><dd><span class="en-silt {e(r["olek"])}">{e(O[r["olek"]])}</span></dd></div></dl>
  <p class="en-miks"><span class="mark-l s">Põhjendus</span> {e(r["pohjendus"])}</p>
  {olek}{lisa}
  <details class="en-ts"><summary>Originaali sõnad</summary><blockquote lang="en">{e(r["tsitaat"])}</blockquote></details>
  <p class="allikas">Allikas: <a href="{e(r["url"])}">{e(r["allikas"])}</a>.</p>
</article>"""


def _plaanid(D):
    """Kadri 6.12.2026 (kaart „Jaotis Kristallkuulis“; 14:44 „ei ole ju vaja liigselt tähelepanu sellele juhtida, kuigi on hea
    põhipunktid välja tuua“): riskihinnangute all väike alajaotis, mis näitab, et risk sõltub poliitilisest tahtest.
    Üks tabel ja põhipunktid; tsitaadid klõpsu taga. Tähtaega pole, seega ei saa kontrollida nagu teisi riskihinnanguid."""
    P = D.get("plaanid")
    if not P:
        return ""
    R = P["read"]
    if sum(r["toenaosus"] for r in R) != 100:
        raise AndmeViga("ennustused.json plaanid: plaanide tõenäosuste summa peab olema 100%")
    if not P["url"].startswith("https://"):
        raise AndmeViga("ennustused.json plaanid: url peab olema https")
    lo, hi = min(R, key=lambda r: r["risk"]), max(R, key=lambda r: r["risk"])
    tod = max(R, key=lambda r: r["toenaosus"])
    # telefonis: aja veerg peidus (nupp toob tagasi), plaani kirjeldus saab rohkem ruumi
    tbl = tabel(["Plaan: kui palju tahet on", "Aega ohutusele", "Tõenäosus", "Risk"],
                [[f'<b>{e(r["plaan"])}</b> {e(r["mis"])}', e(r["aeg"]), f'{r["toenaosus"]}%', f'{r["risk"]}%'] for r in R],
                numbrid=[2, 3], pealdis=f'{e(P["kes"])} hinnangud plaanide kaupa, {kp(P["oeldud"])}', tel="-2 1:62%")
    tsit = "".join(f'<p><b>{e(r["plaan"])}.</b> <span lang="en">{e(r["tsitaat"])}</span></p>' for r in R)
    return f"""<div class="en-plaanid" id="plaanid">
    <h3 class="en-h3">Millest risk sõltub? Ühe ohutusuurija hinnangul {lo["risk"]}%, kui riigid lepivad kokku, ja {hi["risk"]}%, kui riskiga ei tegele keegi</h3>
    <p class="alam">{e(P["kes"])} ({e(P["roll"])}) jagab tuleviku viieks plaaniks A–E selle järgi, kui palju on riikidel ja ettevõtetel tahet riskiga tegeleda. Plaan ei ole valik, vaid olukord, milles maailm on. <b>Tõenäosus</b> on see, et maailm on selles plaanis; <b>risk</b> on see, et tehisaru haarab sel juhul inimestelt kontrolli. Kõige tõenäolisemaks peab ta plaani {tod["plaan"]} ({tod["toenaosus"]}%).</p>
    {tbl}
    {faktid([
        ("Eeldus", "risk", e(P["eeldus"])),
        ("Mida autor järeldab", "s", e(P["jareldus"])),
        ("Numbreid ei korrutata", "", e(P["markus"])),
    ])}
    <details class="en-ts"><summary>Originaali sõnad</summary><blockquote lang="en"><p>{e(P["eeldus_tsitaat"])}</p>{tsit}<p>{e(P["jareldus_tsitaat"])}</p></blockquote></details>
    <p class="allikas">Allikas: <a href="{e(P["url"])}">{e(P["allikas"])}</a>. Tähtaega pole, seega ei saa hinnangut kunagi kontrollida.</p>
  </div>"""


# ---------------------------------------------------------------- leht

def jaotis(A):
    D = A.get("ennustused")
    if not D:
        raise AndmeViga("Leht „Kristallkuul“ vajab faili sisu/ennustused.json")
    K = kokkuvote(D)
    N, O = D["nihked"], D["olekud"]
    v, k = K["viimane"], K["korgeim"]
    allikad = "; ".join(f'<a href="{e(a["url"])}">{e(a["nimi"])}</a>' for a in N["allikad"])
    sec_n = f"""
<section class="jaotis" id="nihked" aria-labelledby="h-nihked">
  <header>
    <h2 id="h-nihked"><span class="kys">Kas ennustatud aeg tuleb lähemale?</span> <b>{e(N["kes"])} tõi oma mediaani {K["nihe_aeg"]} kuuga {K["nihe_kuud"]} kuu võrra varasemaks: {e(k["silt"])} → {e(v["silt"])}</b></h2>
    <p class="alam">{e(N["kes"])} ({e(N["roll"])}) ootas tippekspertide tasemel tehisaru 2022. aastal 2027. aastaks, 2026. aasta jaanuaris 2030. aasta lõpuks ja novembris jälle 2027. aastaks (mediaan). AI Futures Project on tema mediaanid koos kuupäevadega ise avaldanud.</p>
  </header>
  <div class="kaks">
  <figure aria-labelledby="g-nihked">
    <figcaption><span class="gt" id="g-nihked">Millal tuleb tippekspertide tasemel tehisaru: {e(N["kes"])} mediaan eri aegadel</span>
      <span class="gs">Rõhtteljel on aeg, millal ta seda ütles, püstteljel aeg, mida ta ennustas. Katkendjoon on tänane päev: mida lähemal punkt sellele on, seda varem ta tehisaru ootab.</span></figcaption>
    {_kaks(nihked_svg(K, 660, False), nihked_svg(K, 330, True))}
    <p class="allikas">Allikas: {allikad}.</p>
  </figure>
  <div class="kulg">{faktid([
      ("Mida see ei näita", "risk", "Mediaan on ühe inimese hinnang, mitte mõõtmine. Selle järgi on 50% tõenäosus, et see on selleks ajaks juhtunud, ja 50%, et ei ole."),
      ("Miks viimati muutus", "s", "Hindamisorganisatsiooni METR raport, mille järgi arendab Anthropic mudeleid umbes kaks korda kiiremini kui varem. Anthropic varjas suurema osa tõendusest, mida METR pidas kõige olulisemaks."),
      ("Mõiste", "", e(N["definitsioon"])),
      ("Kuidas punktid on paigutatud", "", e(N["markus"])),
  ])}</div>
  </div>
</section>"""

    mooda = [r for r in K["E"] if r["olek"] in ("taitus", "ei_taitunud")]
    swe = next((r for r in mooda if r["id"] == "ai2027-swe"), None)
    tulu = next((r for r in mooda if r["id"] == "ai2027-tulu"), None)
    if swe and tulu:
        h2 = "„AI 2027“ jäi programmeerimistestis maha (74,5%, mitte 85%), aga tulu ennustus täitus"
    else:
        h2 = "Möödunud tähtajaga ennustuste tulemus on iga rea juures"
    kaardid = "".join(_kaart(r, O) for r in K["E"])
    sec_e = f"""
<section class="jaotis" id="ennustused" aria-labelledby="h-ennustused">
  <header>
    <h2 id="h-ennustused"><span class="kys">Mida on ennustatud ja kas see on täitunud?</span> <b>{h2}</b></h2>
    <p class="alam">Iga rida algab päevast, mil ennustus öeldi, ja lõpeb tähtajaga. Tähtaegu on 2025. aastast 2116. aastani. Kõige varem ootavad tippekspertide taset AI Futures Projecti autorid (2027), tehisaruteadlaste küsitluse koondhinnang on 2047.</p>
  </header>
  <div class="en-laud" data-algus="{e(K["jargmine"])}">
  <figure aria-labelledby="g-ennustused">
    <figcaption><span class="gt" id="g-ennustused">Ennustused ütlemise päevast tähtajani</span>
      <span class="gs">Klõpsa real, et näha kõrval põhjendust ja originaali sõnu. Püstine katkendjoon on tänane päev. Tähtaeg pärast {int(X1)}. aastat on joonise servas noolega. Paksem lõik on Amodei ennustuse tähtajavahemik (üks kuni viis aastat).</span></figcaption>
    {_kaks(ajatelg_svg(K, 700, False), ajatelg_svg(K, 340, True))}
    {_legend(D)}
  </figure>
  <aside class="en-paneel" aria-label="Ennustuse põhjendus" aria-live="polite">
    <div class="en-nav" hidden><button type="button" data-en-samm="-1">‹ Eelmine</button><button type="button" data-en-samm="1">Järgmine ›</button></div>
    {kaardid}
  </aside>
  </div>
</section>"""

    riskid = "".join(f"""<li><p class="en-kes"><b>{e(r["kes"])}</b>, {e(r["roll"])} · {kp(r["oeldud"])}</p>
  <p>{e(r["mida"])}</p><p class="allikas">Allikas: <a href="{e(r["url"])}">{e(r["allikas"])}</a>.</p></li>""" for r in D["riskid"])
    sec_r = f"""
<section class="jaotis" id="riskid" aria-labelledby="h-riskid">
  <header>
    <h2 id="h-riskid"><span class="kys">Kui suureks hinnatakse halva lõpu tõenäosust?</span> <b>Anthropicu juht ütles 25%, tehisaruteadlastest 38–51% andis vähemalt 10%</b></h2>
    <p class="alam">Neil hinnangutel tähtaega ei ole, seepärast ei saa neid kunagi kontrollida. Need näitavad, kui suureks ütlejad riski peavad, mitte seda, mis juhtub.</p>
  </header>
  <ul class="en-riskid">{riskid}</ul>
  {_plaanid(D)}
</section>"""

    sec_v = f"""
<section class="jaotis" id="valik" aria-labelledby="h-valik">
  <header>
    <h2 id="h-valik"><span class="kys">Kuidas ennustused siia valitakse?</span> <b>Ainult kuupäeva, tähtaja ja ütleja enda allikaga</b></h2>
  </header>
  <div class="kaks"><div>{faktid([
      ("Kes", "s", "Tippmudeleid arendava ettevõtte juht, ennustamisega tegelev organisatsioon, Turingi või Nobeli preemia laureaat või teadlane, kelle prognoos on ilmunud eelretsenseeritud ajakirjas. Tasakaalu mõttes on kõrvuti kiiret ja aeglast muutust ootavad hinnangud."),
      ("Mida", "s", "Väide on ütleja enda tekstis, ettekandes või intervjuus, sellel on kuupäev ja tähtaeg või aasta ning seda saab hiljem tegelikkusega võrrelda."),
      ("Mis jääb välja", "risk", "Ilma mõõdikuta väited, näiteks „agendid hakkavad tööl kaasa lööma“, ja hinnangud, mille originaali ei õnnestunud avada. Ennustus ei ole tõend: see näitab, mida mõjukad inimesed ootavad, mitte seda, mis on juhtunud."),
  ], koik_lahti=True)}</div></div>
  <p class="ps">Tekstid on kontrollitud originaalist {kp(D["loetud"])}. Kui tähtaeg möödub, vaatame rea üle ja kirjutame oleku juurde allika.</p>
</section>"""
    return sec_n + sec_e + sec_r + sec_v
