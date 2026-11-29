"""Töö › „Kes alustab oma ettevõtlusega?“ (Kadri 28.11.2026: „kuhu inimesed liiguvad ja millesse nad energia
panevad“, ka päevatöö kõrvalt ja töötuna alustajad; ploki valik „Jah, lisa Töö lehele“ 28.11.2026).

Uurimus, allikad ja piirangud: projekti kaust seire-leiud/uued-ettevotted (LOE-MIND.md).
Andmed: sisu/ettevotlus.json (lae_ettevotlus.py, otse Statistikaameti ja Eurostati API-st).

Neli väikest joonist, igaühel üks lause; üksikasjad klõpsu taga. Laused arvutatakse andmetest ja AndmeViga peatab
ehituse, kui andmed lauset enam ei toeta. Uute firmade joonise juures on alati e-residentide hoiatus: 2026. aasta
hüpe tuleb tõenäoliselt suures osas e-residentidest, Eesti osanikega uusi firmasid oli 2025. aastal sama palju
kui 2024. aastal. Ettevõtete sünde (ER034, ER061U) ei kasutata: 2021. aastal muutus metoodika.
"""
import json
from pathlib import Path

from andmekiht import AndmeViga
from komponendid import allikarida, e, kp, lihtribad, pr, tbl_div

SISU = Path(__file__).resolve().parent / "sisu"
NB = " "

# Pressiteadetest ja meediast pärit arvud: ei uuene ise, kuupäev on juures (uurimislõim 28.11.2026)
E_RESIDENDID = {"arv": "üle 4200", "muutus": "umbes 36%", "kuni": "15. septembriks", "aasta": 2026,
                "url": "https://news.err.ee/1610138350/e-residents-founded-over-4-200-companies-in-estonia-this-year", "allikas": "ERR News"}
ETTEVOTLUSKONTO = {"arv": 23236, "noori": "ligi 11 000", "seis": "1.11.2025",
                   "url": "https://emta.ee/uudised/ettevotluskontode-kaudu-tanavu-teenitud-ligi-46-miljonit-eurot"}

TEGEVUSALA = {"F": "Ehitus", "M": "Kutse-, teadus- ja tehnikaalane tegevus", "G": "Kaubandus", "H": "Veondus ja laondus",
              "S": "Muu teenindus (nt ilu ja heaolu)", "C": "Tööstus", "J": "Info ja side", "A": "Põllumajandus",
              "R": "Kunst, meelelahutus ja vaba aeg", "L": "Kinnisvara", "N": "Haldus- ja abitegevused"}


def _arvt(n):
    # Keeletoimetus 29.11.2026: neljakohalist arvu tekstis ei liigendata (õigekirja põhireeglid R36)
    return f"{n:,.0f}".replace(",", NB) if abs(n) >= 10000 else f"{n:.0f}"


def lae():
    f = SISU / "ettevotlus.json"
    if not f.exists():
        raise AndmeViga("Ettevõtluse plokk vajab faili sisu/ettevotlus.json (python3 sait/lae_ettevotlus.py)")
    return json.loads(f.read_text(encoding="utf-8"))


def joon(seeriad, w=320, h=150, uhik="%", k=1):
    """Väike joondiagramm: [(silt, {aasta: väärtus}, fookus)], kuni neli joont, sildid joone lõpus (legendi pole).
    Y-telg algab nullist, sest osakaalude muutus on väike ja nullist algav telg ei suurenda seda."""
    aastad = sorted({a for _, s, _ in seeriad for a in s}, key=int)
    ymax = max(v for _, s, _ in seeriad for v in s.values()) * 1.15
    x0, x1, y0, y1 = 30, w - 112, 12, h - 22
    X = lambda a: x0 + (int(a) - int(aastad[0])) / max(1, int(aastad[-1]) - int(aastad[0])) * (x1 - x0)  # noqa: E731
    Y = lambda v: y1 - v / ymax * (y1 - y0)  # noqa: E731
    out = [f'<line class="ev-ax" x1="{x0}" x2="{x1}" y1="{y1}" y2="{y1}"/>']
    for t in (0, round(ymax / 2, 0 if ymax > 4 else 1)):
        out.append(f'<text class="ev-t" x="{x0 - 4}" y="{Y(t) + 4:.1f}" text-anchor="end">{pr(t, 0 if t == int(t) else 1)}</text>')
    for a in (aastad[0], aastad[-1]):
        out.append(f'<text class="ev-t" x="{X(a):.1f}" y="{h - 6}" text-anchor="middle">{a}</text>')
    sildid = []
    for silt, s, fookus in seeriad:
        pts = " ".join(f"{X(a):.1f},{Y(v):.1f}" for a, v in sorted(s.items(), key=lambda kv: int(kv[0])))
        out.append(f'<polyline class="ev-j{" f" if fookus else ""}" points="{pts}"/>')
        a_l = max(s, key=int)
        sildid.append([Y(s[a_l]), f'{pr(s[a_l], k)}{uhik} {silt}', fookus, X(a_l)])
    sildid.sort()
    for i in range(1, len(sildid)):  # sildid ei kattu
        sildid[i][0] = max(sildid[i][0], sildid[i - 1][0] + 14)
    for y, t, fookus, x in sildid:
        out.append(f'<text class="ev-s{" f" if fookus else ""}" x="{x + 6:.1f}" y="{y + 4:.1f}">{e(t)}</text>')
    kirjeldus = "; ".join(f'{silt}: {aastad[0]} {pr(s.get(aastad[0], 0), k)}{uhik}, {max(s, key=int)} {pr(s[max(s, key=int)], k)}{uhik}'
                          for silt, s, _ in seeriad)
    return f'<svg class="ev-svg" viewBox="0 0 {w} {h}" role="img" aria-label="{e(kirjeldus)}">{"".join(out)}</svg>'


def _q_summa(Q, aasta, kvartalid, kood):
    return sum(Q[f"{aasta}Q{q}"][kood] for q in kvartalid)


def andmed(T):
    """Arvud, millele laused toetuvad. Iga lause eeldus on siin kontrollitud."""
    tt = T["tt217"]["aastad"]
    a0, a1 = "2010", max(tt, key=int)
    yksi = {a: v["SELF_NS_pc"] for a, v in tt.items() if int(a) >= int(a0)}
    palk = {a: v["SELF_S_pc"] for a, v in tt.items() if int(a) >= int(a0) and "SELF_S_pc" in v}
    if not yksi[a1] > yksi[a0]:
        raise AndmeViga("Ettevõtluse plokk ütleb, et üksi töötavaid ettevõtjaid on rohkem, aga TT217 seda ei näita")
    p_vahemik = [v for a, v in palk.items() if int(a) >= 2017]
    S = T["sbs"]["riigid"]
    s0, s1 = min(S["EE"], key=int), max(S["EE"], key=int)
    d_koik = S["EE"][s1]["TOTAL"] - S["EE"][s0]["TOTAL"]
    d_mikro = S["EE"][s1]["0-9"] - S["EE"][s0]["0-9"]
    osa = lambda g, a: S[g][a]["0-9"] / S[g][a]["TOTAL"] * 100  # noqa: E731
    if not (d_koik > 0 and d_mikro / d_koik >= 0.9):
        raise AndmeViga("Ettevõtluse plokk ütleb, et hõive kasv tuli peaaegu täielikult mikroettevõtetest; SBS seda ei näita")
    el_kasv = osa("EU27_2020", s1) - osa("EU27_2020", s0)
    te = T["teine"]["aastad"]
    t1 = max((a for a in te if "EE_sal_self" in te[a] and "EE_emp" in te[a]), key=int)
    ee_osa = {a: v["EE_sal_self"] / v["EE_emp"] * 100 for a, v in te.items() if "EE_sal_self" in v and "EE_emp" in v}
    el_osa = {a: v["EU27_2020_sal_self"] / v["EU27_2020_emp"] * 100 for a, v in te.items()
              if "EU27_2020_sal_self" in v and "EU27_2020_emp" in v}
    Q = T["er033"]["kvartalid"]
    q_aasta = max(Q)[:4]
    kv = [q for q in range(1, 5) if f"{q_aasta}Q{q}" in Q]
    reg = {a: (_q_summa(Q, a, kv, "TOTAL"), _q_summa(Q, a, kv, "J")) for a in (str(int(q_aasta) - 2), str(int(q_aasta) - 1), q_aasta)
           if all(f"{a}Q{q}" in Q for q in kv)}
    (k_eel, j_eel), (k_uus, j_uus) = reg[str(int(q_aasta) - 1)], reg[q_aasta]
    if k_uus <= k_eel:
        raise AndmeViga("Ettevõtluse plokk räägib uute firmade kasvust, aga ER033 seda ei näita")
    tk = T["tks05"]["aastad"]
    tk1 = max(tk, key=int)
    tk_muutus = (tk[tk1] / tk[str(int(tk1) - 1)] - 1) * 100
    return {"tt": tt, "a0": a0, "a1": a1, "yksi": yksi, "palk": palk, "p_min": min(p_vahemik), "p_max": max(p_vahemik),
            "S": S, "s0": s0, "s1": s1, "d_koik": d_koik, "d_mikro": d_mikro, "osa": osa, "el_kasv": el_kasv,
            "te": te, "t1": t1, "ee_osa": ee_osa, "el_osa": el_osa, "q_aasta": q_aasta, "kv": kv, "reg": reg,
            "k_eel": k_eel, "k_uus": k_uus, "j_eel": j_eel, "j_uus": j_uus, "tk": tk, "tk1": tk1, "tk_muutus": tk_muutus}


KV_SONA = {1: "esimese kvartaliga", 2: "poole aastaga", 3: "üheksa kuuga", 4: "aastaga"}


def plokk(A=None):
    T = lae()
    D = andmed(T)
    tt, a0, a1 = D["tt"], D["a0"], D["a1"]
    n0, n1 = tt[a0]["SELF_NS_nr"] * 1000, tt[a1]["SELF_NS_nr"] * 1000
    osa = D["osa"]
    kasv = (D["k_uus"] / D["k_eel"] - 1) * 100
    j_osa = (D["j_uus"] - D["j_eel"]) / (D["k_uus"] - D["k_eel"]) * 100
    sama_tk = abs(D["tk_muutus"]) < 3

    g1 = joon([("üksi", D["yksi"], True), ("palkab teisi", D["palk"], False)])
    g2 = lihtribad([(f"Eesti {D['s0']}", osa("EE", D["s0"]), None), (f"Eesti {D['s1']}", osa("EE", D["s1"]), None),
                    (f"EL {D['s0']}", osa("EU27_2020", D["s0"]), None), (f"EL {D['s1']}", osa("EU27_2020", D["s1"]), None)],
                   50, samm=10, fookus=1)
    g3 = joon([("Eesti", D["ee_osa"], True), ("EL", D["el_osa"], False)])
    g4 = lihtribad([(a, k, _arvt(k)) for a, (k, j) in sorted(D["reg"].items())],
                   max(k for k, _ in D["reg"].values()) * 1.1, samm=10000, uhik="", fookus=len(D["reg"]) - 1)
    t1 = D["t1"]
    tv = D["te"][t1]
    el_ka = "ei kasvanud" if D["el_kasv"] <= 0.5 else f"kasvas {pr(D['el_kasv'])} punkti"
    h2 = (f'<span class="kys">Kes alustab oma ettevõtlusega?</span> <b>Üksi töötavaid ettevõtjaid on {_arvt(n1)}; '
          f'{a0}. aastal oli neid {_arvt(n0)}</b> ¦ Hõive kasvab kuni üheksa töötajaga ettevõtetes ja palgatöö kõrvalt tegutseb ettevõtjana '
          f'{_arvt(tv["EE_sal_self"] * 1000)} inimest. Uute ettevõtete hüpe {D["q_aasta"]}. aastal tuleb aga suures osas e-residentidelt.')
    hoiatus = (f'<p class="ev-hoiatus"><b>Hüpe ei tule ainult Eesti inimestelt.</b> E-residendid asutasid {E_RESIDENDID["aasta"]}. aastal '
               f'{E_RESIDENDID["kuni"]} {E_RESIDENDID["arv"]} Eesti ettevõtte, {E_RESIDENDID["muutus"]} rohkem kui aasta varem '
               f'(<a href="{E_RESIDENDID["url"]}">{E_RESIDENDID["allikas"]}</a>). Eesti osanikega uusi ettevõtteid asutati '
               f'{D["tk1"]}. aastal {_arvt(D["tk"][D["tk1"]])}, aasta varem {_arvt(D["tk"][str(int(D["tk1"]) - 1)])}'
               + (" ehk peaaegu sama palju" if sama_tk else "") + f' (<a href="{T["tks05"]["url"]}">Statistikaamet TKS05</a>). '
               f'Allikad loevad ettevõtteid eri moodi, seega täpset jaotust ei saa arvutada. Et hüpe tuleb suures osas e-residentidelt, on seire hinnang.</p>')
    return f"""
<section class="pn sp12 ev" id="ettevotlus" aria-labelledby="h-ettevotlus">
  <div class="pn-h"><h2 id="h-ettevotlus">{h2}</h2></div>
  <div class="g12 ev-ruut">
    <figure class="pn sp6"><h3 class="gt">Palgatöötajateta ettevõtjate osa tõusis {a0}. aastast {pr(D["yksi"][a0])}%-lt {pr(D["yksi"][a1])}%-le hõivatutest; teisi palkavate ettevõtjate osa on 2017. aastast olnud {pr(D["p_min"])}–{pr(D["p_max"])}%</h3>
      {g1}
      {allikarida([("Statistikaamet TT217", T["tt217"]["url"], f"tööjõu-uuring, põhitöö, uuendatud {kp(T['tt217']['uuendatud'])}")])}
    </figure>
    <figure class="pn sp6"><h3 class="gt">Hõive kasv {D["s0"]}–{D["s1"]} tuli peaaegu täielikult mikroettevõtetest ({_arvt(D["d_mikro"])} inimest {_arvt(D["d_koik"])}-st); ELis nende osa {el_ka}</h3>
      <p class="ps">Kui suur osa hõivatutest töötab kuni 9 inimesega ettevõttes, %</p>
      {g2}
      {allikarida([("Eurostat sbs_sc_ovw", T["sbs"]["url"], f"tööstus, ehitus ja teenused, v.a avalik haldus; uuendatud {kp(T['sbs']['uuendatud'])}")])}
    </figure>
    <figure class="pn sp6"><h3 class="gt">Palgatöö kõrvalt on ettevõtja {_arvt(tv["EE_sal_self"] * 1000)} inimest, {pr(D["ee_osa"][t1])}% hõivatutest (ELis {pr(D["el_osa"][t1])}%)</h3>
      {g3}
      <p class="ps">Lisaks kasutas ettevõtluskontot {ETTEVOTLUSKONTO["seis"]} seisuga {_arvt(ETTEVOTLUSKONTO["arv"])} inimest, neist {ETTEVOTLUSKONTO["noori"]} olid 21–30-aastased (<a href="{ETTEVOTLUSKONTO["url"]}">Maksu- ja Tolliamet</a>). Need kaks arvu kattuvad osaliselt.</p>
      {allikarida([("Eurostat lfsa_e2gps", T["teine"]["url"], f"palgatöötajad, kelle teine töö on ettevõtja; uuendatud {kp(T['teine']['uuendatud'])}")])}
    </figure>
    <figure class="pn sp6"><h3 class="gt">{D["q_aasta"]}. aasta {KV_SONA[len(D["kv"])]} registreeriti {pr(kasv)}% rohkem ettevõtteid kui aasta varem; kasvust {pr(j_osa, 0)}% tuli tegevusalalt info ja side</h3>
      <p class="ps">Registreeritud uued ettevõtted koos FIE-dega, {KV_SONA[len(D["kv"])]} ({", ".join(f"{q}." for q in D["kv"])} kvartal)</p>
      {g4}
      <p class="ps">Neist info ja side: {" → ".join(f"{_arvt(j)} ({a})" for a, (_, j) in sorted(D["reg"].items()))}.</p>
      {hoiatus}
      {allikarida([("Statistikaamet ER033", T["er033"]["url"], f"uuendatud {kp(T['er033']['uuendatud'])}")])}
    </figure>
  </div>
  {uksikasjad(T, D)}
</section>"""


def uksikasjad(T, D):
    G = T["esgan2"]["tegevusalad"]
    y0, y1 = "2015", max(G["TOTAL"], key=int)
    read = sorted(((k, G[k][y0], G[k][y1]) for k in TEGEVUSALA if G.get(k, {}).get(y0) and G.get(k, {}).get(y1)),
                  key=lambda r: -r[2])
    tr = "".join(f'<tr><th scope="row">{e(TEGEVUSALA[k])}</th><td>{pr(v0)}</td><td>{pr(v1)}</td>'
                 f'<td>{"+" if v1 > v0 else "−"}{pr(abs(v1 - v0))}</td></tr>' for k, v0, v1 in read)
    return f"""
  <details class="ev-uks"><summary>Üksikasjad: millega ettevõtjad tegelevad, töötuna alustajad, tüüpjuhud ja mida numbrid ei näita</summary>
  <h3>Millega ettevõtjad tegelevad?</h3>
  <p>Ettevõtjad (põhitöö) tegevusala järgi, tuhat inimest. Kõige rohkem on juurde tulnud ehitajaid ning konsultante, insenere ja teisi teadmistöö tegijaid; kaubanduse ja põllumajanduse ettevõtjaid on vähem. Alla umbes 3000 inimese lahtrid on Eurostati märkega „ebausaldusväärne“.</p>
  {tbl_div("1:11em")}<table class="tabel"><thead><tr><th scope="col">Tegevusala</th><th scope="col">{y0}</th><th scope="col">{y1}</th><th scope="col">Muutus</th></tr></thead>
  <tbody>{tr}<tr><th scope="row">Kokku</th><td>{pr(G["TOTAL"][y0])}</td><td>{pr(G["TOTAL"][y1])}</td><td>+{pr(G["TOTAL"][y1] - G["TOTAL"][y0])}</td></tr></tbody></table></div>
  {allikarida([("Eurostat lfsa_esgan2", T["esgan2"]["url"], f"uuendatud {kp(T['esgan2']['uuendatud'])}")])}
  <h3>Kes alustab töötuna?</h3>
  <ul>
    <li>Töötukassa ettevõtluse alustamise toetust (kuni 6000 eurot) sai Töötukassa juhi hinnangul keskmiselt 450–500 inimest aastas (<a href="https://majandus.postimees.ee/8358887/tootukassa-kaotab-ettevotluse-alustamise-toetuse-mis-saab-edasi">Postimees, 10.11.2025</a>).</li>
    <li>Toetus lõppes 1.4.2026; taotlusi sai esitada 31. märtsini 2026 (<a href="https://www.tootukassa.ee/en/node/3685">Töötukassa</a>). Valitsuse teate järgi kasutas teenust 0,4% töötutest ja „vaid iga kümnes tekitas endale ettevõtlusega püsiva töökoha“; mida „püsiv töökoht“ tähendab, teade ei ütle (<a href="https://lounaeestlane.ee/aprillis-lopetab-tootukassa-ettevotlustoe-dubleerimise">Lõunaeestlane, 15.1.2026</a>).</li>
    <li>Alustajaid toetab edaspidi Ettevõtluse ja Innovatsiooni Sihtasutus (EIS). Toetuse saajate tegevusalade ja hilisema käekäigu kohta avalikku tabelit pole.</li>
  </ul>
  <h3>Tüüpjuhud</h3>
  <p>Need on numbritest tulenevad tüübid, mitte päris inimeste lood.</p>
  <ul>
    <li><b>Palgatöötaja, kes annab õhtuti koolitusi.</b> Ettevõtluskonto kasutajatest ligi pooled on 21–30-aastased; Maksu- ja Tolliamet nimetab tüüpilisena eraõpetajaid, koolitajaid, mentoreid, hoidjaid, käsitöölisi ja platvormitöö tegijaid.</li>
    <li><b>Ehitaja, kes töötab üksi.</b> Ehitus on suurim ja üks kiiremini kasvanud tegevusala ettevõtjate seas.</li>
    <li><b>IT-konsultant oma osaühinguga.</b> Programmeerimise ja IT-konsultatsiooni ettevõtteid tuli 2026. aastal juurde rohkem kui ühelgi teisel tegevusalal; osa neist asutavad e-residendid.</li>
    <li><b>Töötu, kes alustas toetusega.</b> Kuni 2026. aasta kevadeni umbes 500 inimest aastas; see tee lõppes 1.4.2026.</li>
  </ul>
  <h3>Mida need numbrid ei näita</h3>
  <ul>
    <li>Kes kust liigub: numbrid on seis, mitte voog. Me ei näe, kas mikroettevõtete töötajad tulid suurtest ettevõtetest ega kas üksi töötav ettevõtja oli varem palgatöötaja.</li>
    <li>Kas uus ettevõte tegeleb tehisaruga: tegevusalade loendis (EMTAK) pole tehisaru koodi. Registreerimine ei tähenda ka tegutsemist.</li>
    <li>Tööjõu-uuring on valikuuring: väikesed muutused võivad olla valimiviga, seepärast on näidatud aasta keskmised.</li>
  </ul>
  </details>"""
