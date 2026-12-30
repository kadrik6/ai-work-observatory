"""Töö › „Kes alustab oma ettevõtlusega?“ (Kadri 28.11.2026: „kuhu inimesed liiguvad ja millesse nad energia
panevad“, ka päevatöö kõrvalt ja töötuna alustajad; ploki valik „Jah, lisa Töö lehele“ 28.11.2026).

Uurimus, allikad ja piirangud: projekti kaust seire-leiud/uued-ettevotted (LOE-MIND.md).
Andmed: sisu/ettevotlus.json (lae_ettevotlus.py, otse Statistikaameti ja Eurostati API-st).

Kolm väikest joonist (ring 6, 1.12.2026; enne neli), igaühel üks lause; üksikasjad klõpsu taga. Laused arvutatakse andmetest
ja AndmeViga peatab ehituse, kui andmed lauset enam ei toeta. Uute ettevõtete registreerimised ja e-residentide ettevõtted
on jaotises „Kas tehisaru elavdab ettevõtlust?“ (eresidendid.py), et sama arv ei oleks lehel kaks korda. Teised riigid on
ainult plokis „Võrdlus ELiga“. Ettevõtete sünde (ER034, ER061U) ei kasutata: 2021. aastal muutus metoodika.
"""
import json
from pathlib import Path

from andmekiht import AndmeViga, stat_lehe_kp
from komponendid import allikarida, e, kp, lihtribad, pr, tbl_div

SISU = Path(__file__).resolve().parent / "sisu"
NB = " "

# Pressiteatest pärit arv: ei uuene ise, kuupäev on juures (uurimislõim 28.11.2026)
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
    T = json.loads(f.read_text(encoding="utf-8"))
    for v in ("er033", "tks05", "tt217", "tt2170"):  # sama kuupäev, mida lugeja näeb lingitud tabelilehel
        T[v]["uuendatud"] = stat_lehe_kp(v.upper())
    return T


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
    if not te[t1]["EE_sal_self"] > te[a0]["EE_sal_self"]:
        raise AndmeViga("Ettevõtluse plokk ütleb, et palgatöö kõrvalt ettevõtjaid on rohkem kui 2010. aastal; lfsa_e2gps seda ei näita")
    nyyd = kvartalid(T)
    tk = T["tks05"]["aastad"]
    tk1 = max(tk, key=int)
    tk_muutus = (tk[tk1] / tk[str(int(tk1) - 1)] - 1) * 100
    return {"tt": tt, "a0": a0, "a1": a1, "yksi": yksi, "palk": palk, "p_min": min(p_vahemik), "p_max": max(p_vahemik),
            "S": S, "s0": s0, "s1": s1, "d_koik": d_koik, "d_mikro": d_mikro, "osa": osa, "el_kasv": el_kasv,
            "te": te, "t1": t1, "ee_osa": ee_osa, "el_osa": el_osa, "q_aasta": q_aasta, "kv": kv, "reg": reg,
            "k_eel": k_eel, "k_uus": k_uus, "j_eel": j_eel, "j_uus": j_uus, "tk": tk, "tk1": tk1, "tk_muutus": tk_muutus, "nyyd": nyyd}


def kvartalid(T):
    """Värske signaal (reegel „praegu, mitte ainult eelmine aasta“): käimasoleva aasta kvartalite keskmine tabelist TT2170
    ja sama ajavahemik aasta varem. Aasta keskmisega seda ei võrrelda: IV kvartalis on üksi töötavaid ettevõtjaid vähem,
    seega oleks osa aastast alati suurem kui terve aasta. None, kui uusim kvartal kuulub aastasse, mis on aastatabelis juba olemas."""
    Q = T["tt2170"]["kvartalid"]
    aasta = max(Q)[:4]
    if aasta <= max(T["tt217"]["aastad"], key=int):
        return None
    kv = [q for q in range(1, 5) if f"{aasta}Q{q}" in Q]
    eel = str(int(aasta) - 1)
    if kv != list(range(1, len(kv) + 1)) or any(f"{eel}Q{q}" not in Q for q in range(1, 5)):
        raise AndmeViga("TT2170: kvartalid ei ole järjest või eelmine aasta ei ole täielik")
    osa = lambda a, kvd: sum(Q[f"{a}Q{q}"]["SELF_NS"] for q in kvd) / sum(Q[f"{a}Q{q}"]["EMP"] for q in kvd) * 100  # noqa: E731
    arv = lambda a, kvd: sum(Q[f"{a}Q{q}"]["SELF_NS"] for q in kvd) / len(kvd) * 1000  # noqa: E731
    return {"aasta": aasta, "kv": kv, "osa": osa(aasta, kv), "arv": arv(aasta, kv), "osa_eel": osa(eel, kv), "arv_eel": arv(eel, kv),
            "iv_vaiksem": len(kv) < 4 and Q[f"{eel}Q4"]["SELF_NS"] < min(Q[f"{eel}Q{q}"]["SELF_NS"] for q in (1, 2, 3))}


KV_SONA = {1: "esimese kvartaliga", 2: "poole aastaga", 3: "üheksa kuuga", 4: "aastaga"}


KV_ARV = {1: "esimese kvartali", 2: "kahe esimese kvartali", 3: "kolme esimese kvartali", 4: "nelja kvartali"}
RIIK = {"EU27_2020": "EL", "FI": "Soome", "LV": "Läti", "LT": "Leedu"}


def _vordlus(sisu):
    """Teised riigid on ainult selles plokis (Kadri 30.11.2026: nähtavas osas on Eesti enda number)."""
    return f'<details class="ev-vrd"><summary>Võrdlus ELiga</summary>{sisu}</details>'


def osad(T):
    """Kolme joonise tükid (pealkiri, joonis, märkus, võrdlusplokk, allikas), mida kasutavad leht „Oma ettevõte“ ja
    ettevõtluse töölaud (ring 19), et sama number oleks mõlemal sama lausega."""
    D = andmed(T)
    tt, a0, a1 = D["tt"], D["a0"], D["a1"]
    n0, n1 = tt[a0]["SELF_NS_nr"] * 1000, tt[a1]["SELF_NS_nr"] * 1000
    osa, S, s0, s1 = D["osa"], D["S"], D["s0"], D["s1"]
    t1, te = D["t1"], D["te"]
    tv = te[t1]

    # 1) üksi töötavad ettevõtjad: aastarida joonisel, värske kvartalite keskmine pealkirjas
    g1 = joon([("üksi", D["yksi"], True), ("palkab teisi", D["palk"], False)])
    N = D["nyyd"]
    if N:
        sama = abs(N["osa"] - N["osa_eel"]) < 0.05
        gt1 = (f'Palgatöötajateta ettevõtjaid oli {N["aasta"]}. aasta {KV_ARV[len(N["kv"])]} keskmisena {pr(N["osa"])}% hõivatutest ehk {_arvt(round(N["arv"], -2))} inimest; '
               + ("aasta varem samal ajal oli osa sama" if sama else f'aasta varem samal ajal {pr(N["osa_eel"])}%'))
        m1 = (f'Joonisel on aasta keskmised {a0}–{a1}. '
              + ("Osa aastast ei ole terve aastaga võrreldav: IV kvartalis on üksi töötavaid ettevõtjaid vähem. " if N["iv_vaiksem"] else "")
              + f'Teisi palkavate ettevõtjate osa on 2017. aastast olnud {pr(D["p_min"])}–{pr(D["p_max"])}%.')
        a1_allikas = [("Statistikaamet TT217", T["tt217"]["url"], f"tööjõu-uuring, põhitöö, aasta keskmine, uuendatud {kp(T['tt217']['uuendatud'])}"),
                      ("TT2170", T["tt2170"]["url"], f"kvartalid, uuendatud {kp(T['tt2170']['uuendatud'])}")]
    else:
        gt1 = f'Palgatöötajateta ettevõtjate osa oli {a0}. aastal {pr(D["yksi"][a0])}% hõivatutest'
        m1 = f'Teisi palkavate ettevõtjate osa on 2017. aastast olnud {pr(D["p_min"])}–{pr(D["p_max"])}%.'
        a1_allikas = [("Statistikaamet TT217", T["tt217"]["url"], f"tööjõu-uuring, põhitöö, uuendatud {kp(T['tt217']['uuendatud'])}")]

    # 2) mikroettevõtted: Eesti kaks aastat; EL ja naabrid võrdlusplokis
    g2 = lihtribad([(f"Eesti {s0}", osa("EE", s0), None), (f"Eesti {s1}", osa("EE", s1), None)], 50, samm=10, fookus=1, k=1)
    naabrid = sorted(((RIIK[g], osa(g, s0), osa(g, s1)) for g in RIIK if s0 in S.get(g, {}) and s1 in S.get(g, {})
                      and all(v in S[g][a] for a in (s0, s1) for v in ("0-9", "TOTAL"))), key=lambda r: -r[2])
    v2 = _vordlus(f'<p class="ps">Kuni 9 töötajaga ettevõtetes töötavate inimeste osa hõivatutest, {s1} (sulgudes {s0}), %</p>'
                  + lihtribad([(n, u, f"{pr(u)}% ({pr(v)}%)") for n, v, u in naabrid], 50, samm=10, fookus="EL")) if naabrid else ""

    # 3) palgatöö kõrvalt ettevõtjad: Eesti joon; EL võrdlusplokis
    g3 = joon([("Eesti", D["ee_osa"], True)])
    v3 = _vordlus(f'<p class="ps">Palgatöötajad, kelle teine töö on ettevõtja, % hõivatutest: ELis {pr(D["el_osa"][t1])}% ({t1}), '
                  f'{a0}. aastal {pr(D["el_osa"][a0])}%.</p>' + joon([("Eesti", D["ee_osa"], True), ("EL", D["el_osa"], False)])) if a0 in D["el_osa"] else ""

    tv1 = (f'Kuni 9 hõivatuga ettevõtetes töötab {pr(osa("EE", s1))}% hõivatutest ({s1}); hõive kasv {s0}–{s1} tuli peaaegu täielikult '
           f'neist ({_arvt(D["d_mikro"])} inimest {_arvt(D["d_koik"])}-st)')
    tv3 = f'Palgatöö kõrvalt on ettevõtja {_arvt(tv["EE_sal_self"] * 1000)} inimest ehk {pr(D["ee_osa"][t1])}% hõivatutest ({t1}); {a0}. aastal {_arvt(te[a0]["EE_sal_self"] * 1000)}'
    konto = (f'Lisaks kasutas ettevõtluskontot {ETTEVOTLUSKONTO["seis"]} seisuga {_arvt(ETTEVOTLUSKONTO["arv"])} inimest, neist {ETTEVOTLUSKONTO["noori"]} '
             f'olid 21–30-aastased (<a href="{ETTEVOTLUSKONTO["url"]}">Maksu- ja Tolliamet</a>). Need kaks arvu kattuvad osaliselt.')
    return {"D": D, "n0": n0, "n1": n1, "gt1": gt1, "m1": m1, "g1": g1, "a1": allikarida(a1_allikas),
            "gt2": tv1, "g2": g2, "v2": v2,
            "a2": allikarida([("Eurostat sbs_sc_ovw", T["sbs"]["url"], f"tööstus, ehitus ja teenused, v.a avalik haldus; uuendatud {kp(T['sbs']['uuendatud'])}")]),
            "gt3": tv3, "g3": g3, "v3": v3, "konto": konto,
            "a3": allikarida([("Eurostat lfsa_e2gps", T["teine"]["url"], f"palgatöötajad, kelle teine töö on ettevõtja; uuendatud {kp(T['teine']['uuendatud'])}")])}


def plokk(A=None):
    """Kolm joonist (katselehe variant C, ring 6): üksi töötavad ettevõtjad, mikroettevõtted, palgatöö kõrvalt ettevõtjad.
    Registreerimiste joonis on jaotises „vaide“ (eresidendid.py), et sama arv ei oleks lehel kaks korda."""
    T = lae()
    O = osad(T)
    D, a0, a1 = O["D"], O["D"]["a0"], O["D"]["a1"]
    h2 = (f'<span class="kys">Kes alustab oma ettevõtlusega?</span> <b>Üksi töötavaid ettevõtjaid on {_arvt(O["n1"])} ehk {pr(D["yksi"][a1])}% hõivatutest; '
          f'{a0}. aastal oli neid {_arvt(O["n0"])} ({pr(D["yksi"][a0])}%)</b> ¦ {a1}. aasta keskmine. Hõive kasvab kuni üheksa töötajaga ettevõtetes '
          f'ja palgatöö kõrvalt tegutseb ettevõtjana rohkem inimesi kui {a0}. aastal.')
    return f"""
<section class="pn sp12 ev" id="ettevotlus" aria-labelledby="h-ettevotlus">
  <div class="pn-h"><h2 id="h-ettevotlus">{h2}</h2></div>
  <div class="g12 ev-ruut">
    <figure class="pn sp4"><h3 class="gt">{O["gt1"]}</h3>
      <p class="ps">Palgatöötajateta ettevõtjad ja teisi palkavad ettevõtjad, % hõivatutest</p>
      {O["g1"]}
      <p class="ps">{O["m1"]}</p>
      {O["a1"]}
    </figure>
    <figure class="pn sp4"><h3 class="gt">{O["gt2"]}</h3>
      <p class="ps">Kui suur osa hõivatutest töötab kuni 9 inimesega ettevõttes, %</p>
      {O["g2"]}
      {O["v2"]}
      {O["a2"]}
    </figure>
    <figure class="pn sp4"><h3 class="gt">{O["gt3"]}</h3>
      <p class="ps">Palgatöötajad, kelle teine töö on ettevõtja, % hõivatutest</p>
      {O["g3"]}
      {O["v3"]}
      <p class="ps">{O["konto"]}</p>
      {O["a3"]}
    </figure>
  </div>
  <p class="ps"><a href="ettevotluslaud.html">Kõik ettevõtluse numbrid ja ELi pingeread ühes vaates: ettevõtluse laud →</a></p>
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
