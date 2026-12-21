"""Avaleht tehnilisele lugejale (Kadri 29.11.2026 valis kaardil „IT-lugejad ja värbajad“).

Kadri 29.11.2026 16:47: leht on mõeldud tehnilistele inimestele, aga ei ütle seda; lugeja järeldab selle sisust
(tööriistade nimed, agendid, kuulutuste märksõnad). Põhitõdesid ei seletata.

Järjekord: pealkiri ja kolm numbrit → mida Eesti kuulutused küsivad → kuidas tööriistad vahetuvad → kes koondab →
mis viimati juhtus ja mis tuleb → üldnäitajad ühe reana ja ülejäänu klõpsu taga.
"""

from abi import link
from andmekiht import AndmeViga
from komponendid import e, kp, pr

# Märgi nimi lugejale; andmetes on kogumise nimi (ai_tood.py TOOVAHENDID ja SUSTEEMID)
MARGI_NIMI = {"AI-agendid": "agendid", "ChatGPT/OpenAI": "OpenAI / Codex", "vektorotsing": "vektorotsing"}
# Osastav pealkirja jaoks („Kõige sagedamini agente ja Claude'i“); uus märk vajab siia vormi, muidu ehitus peatub
OSASTAV = {"AI-agendid": "agente", "Claude": "Claude'i", "Cursor": "Cursorit", "GitHub Copilot": "Copilotit",
           "ChatGPT/OpenAI": "OpenAI tööriistu", "Gemini": "Geminit", "LLM": "LLM-e", "RAG": "RAG-i", "MCP": "MCP-d",
           "evals": "evals'e", "vektorotsing": "vektorotsingut", "fine-tuning": "fine-tuningut"}
MITMUSES = {"AI-agendid", "ChatGPT/OpenAI", "LLM", "evals"}  # osastav on mitmuses: „neid nimetab“, mitte „seda nimetab“
TOORIISTAD = ("Claude", "Cursor", "GitHub Copilot", "ChatGPT/OpenAI", "Gemini")
NAHTAV = 6  # Kadri 29.11.2026: loend ei tohi kõrval pikaks venida; ülejäänu klõpsu taga


def kuulutused(A):
    """CV.ee Infotehnoloogia kuulutused, mis nimetavad tööriista, agente või LLM-süsteemi. Kui loendit pole (vana andmefail),
    tagastab None ja avalehe plokk jääb ära."""
    T = (A or {}).get("ai_kuulutused", {}).get("it_toovahendid") or {}
    if not T.get("kuulutused") or "susteemid" not in T:
        return None
    K = T["kuulutused"]
    nimega = {k["tooandja"] for k in K}
    if not len(nimega) <= T["it_tooandjaid"]:
        raise AndmeViga("ai-tookuulutused.json: kuulutuste loendis on rohkem tööandjaid kui IT-kuulutustes kokku")
    for k in K:
        if not k["url"].startswith("https://www.cv.ee/"):
            raise AndmeViga(f"ai-tookuulutused.json: kuulutuse {k['id']} link ei ole CV.ee link")
    margid = {}
    for k in K:
        for m in k["margid"]:
            margid.setdefault(m, set()).add(k["tooandja"])
    # Osakaalu lause (30.11.2026): lugeja ja jagaja ainult kuulutustest, mille teksti saab lugeda; vana andmefail kasutab kõiki
    if T.get("it_loetavate_tooandjaid") and all("loetav" in k for k in K):
        osa = (len({k["tooandja"] for k in K if k["loetav"]}), T["it_loetavate_tooandjaid"], True)
    else:
        osa = (len(nimega), T["it_tooandjaid"], False)
    if not 0 < osa[0] <= osa[1]:
        raise AndmeViga("ai-tookuulutused.json: loetava tekstiga IT-kuulutuste tööandjate arvud ei klapi")
    return {**T, "tooandjaid_nimega": len(nimega), "osa": osa, "margid_tooandjaid": {m: len(f) for m, f in margid.items()}}


def margi_nimi(m):
    return MARGI_NIMI.get(m, m)


def _nimed(nn):
    nn = list(nn)
    return nn[0] if len(nn) == 1 else ", ".join(nn[:-1]) + " ja " + nn[-1]


def h1(A):
    """Avalehe pealkiri ¦ lead (ring 10, Kadri 2.12.2026 kaart „A: töö tehnika ette“). Eesti esimesena (Kadri 30.11.2026):
    pealkiri on Eesti IT-kuulutustest, maailma tööriistade ja mudelite andmed on allpool oma plokkides. Jagaja on tööandjad,
    kelle IT-kuulutuse teksti saab lugeda, sest pildina kuulutusest märksõna ei leia."""
    T = kuulutused(A)
    if T is None:
        raise AndmeViga("Avaleht: ai-tookuulutused.json ei sisalda IT-kuulutuste loendit; käivita tooelu-seire koguja")
    n, N, loetav = T["osa"]
    # „34‑st“: sidekriips ei murra rida (telefonis jäi „st“ eraldi reale)
    return (f"**{n} Eesti IT-tööandjat {N}\u2011st** mainib kuulutustes tehisaru vahendeid, ka agente ¦ "
            f"CV.ee Infotehnoloogia kuulutused{', mille teksti saab lugeda' if loetav else ''}, {kp(T['kuupaev'])}. "
            "Teised portaalid ja LinkedIn ei ole sees.")


def numbrid(A):
    """Kolm numbrit, igaühel periood, võrdlus ja allikas."""
    import toovahendid as tv
    from avaleht_vastused import numbririda
    from abi import a
    U = tv.uuring()
    nadal, rn = tv._v(U, "Kasutab agente vähemalt kord nädalas tööl", tv.JB, "2026")
    paev, _ = tv._v(U, "Kasutab agente iga päev tööl", tv.JB, "2026")
    cc0, _ = tv._v(U, "Claude Code kasutus tööl", tv.JB, "2025")
    cc1, rc = tv._v(U, "Claude Code kasutus tööl", tv.JB, "2026")
    p0, _ = tv._v(U, "Agendi alustatud PR-id GitHubis", tv.GH, "2026", "märts")
    p1, rp = tv._v(U, "Agendi alustatud PR-id GitHubis", tv.GH, "2026", "september")
    rida = [
        ("Agendid tööl", f"{pr(nadal, 0)}%", "arendajatest vähemalt kord nädalas, 2026", f"iga päev {pr(paev, 0)}%",
         a(rn["url"], "JetBrains Developer Ecosystem 2026")),
        ("Agendi alustatud PR-id", f"üle {pr(p1, 0)}%", "GitHubis, september 2026", f"märtsis {pr(p0, 0)}%",
         a(rp["url"], "GitHub Octoverse 2026")),
        ("Claude Code tööl", f"{pr(cc1, 0)}%", "arendajatest, mai–juuli 2026", f"2025. aasta kevadel umbes {pr(cc0, 0)}%",
         a(rc["url"], "JetBrains")),
    ]
    return numbririda(rida)


def _palk(p):
    if not p:
        return ""
    lo, hi = int(p["alates"]), int(p.get("kuni") or p["alates"])
    yh = "€/h" if p.get("tunnitasu") else "€"
    return f"{lo}–{hi} {yh}" if hi != lo else f"{lo} {yh}"


def sec_kuulutused(T, avalehel=False):
    """Mida Eesti kuulutused küsivad: märgid tööandjate kaupa ja kuulutuste loend (uuemad üleval). Avalehel on tööandjate
    arv ja jagaja pealkirjas, seega alapealkiri neid ei korda (iga number on lehel üks kord)."""
    from komponendid import lihtribad
    M = T["margid_tooandjaid"]
    jarjestus = sorted(M, key=lambda m: (-M[m], m))
    suurim = M[jarjestus[0]]
    for m in jarjestus:
        if m not in OSASTAV:
            raise AndmeViga(f"Avaleht: märgil {m} puudub osastav (avaleht_tehniline.OSASTAV)")
    tipp = [OSASTAV[m] for m in jarjestus if M[m] == suurim]
    uks = "neid" if jarjestus[0] in MITMUSES else "seda"
    vastus = (f"Kõige sagedamini {_nimed(tipp)}: {'kumbagi' if len(tipp) == 2 else 'igaüht' if len(tipp) > 2 else uks} "
              f"nimetab {suurim} tööandjat")
    lopp = max(5, suurim)
    ribad = lihtribad([(margi_nimi(m), M[m], str(M[m])) for m in jarjestus], lopp, samm=1 if lopp <= 6 else 2, uhik="",
                      fookus=0)

    def rida(k):
        chips = "".join(f'<span class="ik-m{" t" if m in TOORIISTAD else ""}">{e(margi_nimi(m))}</span>' for m in k["margid"])
        palk = _palk(k.get("palk"))
        kordi = f' <small>({k["kordi"]} kuulutust)</small>' if k["kordi"] > 1 else ""
        return (f'<li><span class="ik-a">{kp(k["avaldatud"])}</span><span class="ik-f" title="{e(k["tooandja"])}">{e(k["tooandja"])}</span>'
                f'<span class="ik-t"><a href="{e(k["url"])}" title="{e(k["pealkiri"])}">{e(k["pealkiri"])}</a>{kordi}</span>'
                f'<span class="ik-ms">{chips}</span><span class="ik-p">{e(palk)}</span></li>')
    K = []  # sama tööandja ja pealkirjaga kuulutused on üks rida (uusim kuupäev), juures arv
    for k in T["kuulutused"]:
        sama = next((x for x in K if (x["tooandja"], x["pealkiri"]) == (k["tooandja"], k["pealkiri"])), None)
        if sama:
            sama["kordi"] += 1
        else:
            K.append({**k, "kordi": 1})
    nahtav = "".join(rida(k) for k in K[:NAHTAV])
    peidus = "".join(rida(k) for k in K[NAHTAV:])
    loend = f'<ul class="ik-l" aria-label="Kuulutused, uuemad üleval">{nahtav}</ul>'
    if peidus:
        loend += (f'<details class="ik-veel"><summary>Näita kõiki ({len(K)} rida)</summary>'
                  f'<ul class="ik-l">{peidus}</ul></details>')
    palgaga = sum(1 for k in T["kuulutused"] if k.get("palk"))
    return f"""
<section class="pn sp12" id="kuulutused" aria-labelledby="h-kuulutused">
  <header>
    <h2 id="h-kuulutused"><span class="kys">Mida Eesti kuulutused nimetavad?</span> <b>{e(vastus)}</b></h2>
    <p class="alam">CV.ee Infotehnoloogia, {kp(T["kuupaev"])}: {T["it_kuulutusi"]} kuulutust, {T["it_tooandjaid"]} tööandjat. Tööriistu, agente või LLM-süsteeme nimetab {len(T["kuulutused"])} kuulutust{"." if avalehel else f' {T["tooandjaid_nimega"]} tööandjalt.'}{"" if avalehel else f' Teksti saab lugeda {T["it_loetavaid"]} IT-kuulutusel {T["osa"][1]} nimega tööandjalt; ülejäänud on pildina.' if T["osa"][2] else ""} Tulp näitab tööandjate arvu, sest üks tööandja võib anda kümneid kuulutusi.</p>
  </header>
  <div class="ik">
    <div class="ik-rb">{ribad}<p class="ps">Loendis on tööriista märk tumedam, süsteemi või tööviisi märk heledam.</p></div>
    <div class="ik-ll">{loend}</div>
  </div>
  <p class="allikas">Allikas: <a href="https://www.cv.ee/et/search?categories%5B0%5D=INFORMATION_TECHNOLOGY">CV.ee</a>, märksõnad kuulutuse pealkirjas ja tekstis, käsitsi kontrollimata; teised portaalid ja LinkedIn pole sees. Palga avaldab {palgaga} kuulutust {len(T["kuulutused"])}-st (kõigist IT-kuulutustest {T.get("it_palgaga", "–")} kuulutust {T["it_kuulutusi"]}-st), seepärast palku ei võrrelda. Loend uueneb iga päev.</p>
</section>"""


def sec_tooriistad(A):
    """Kuidas tööriistad vahetuvad: neli rida Arendajate tööriistade lehe andmetest, link sinna."""
    import teema_tahvel as tt
    import toovahendid as tv
    U = tv.uuring()
    read = [r for r in tv.tahvli_read(U) if r["kys"] in ("Kui suure osa koodimuudatustest alustab agent?",
                                                         "Milline tööriist on tööl kõige levinum?", "Mis taandub?")]
    if len(read) != 3:
        raise AndmeViga("Avaleht: Arendajate tööriistade tahvlist ei leitud kolme oodatud rida")
    read.append(tv.kogemuse_rida(tv.kogemus(), U))
    for r in read:
        r["leht"] = "too-toovahendid.html"
    # h2 vastus tuleb tahvli ridadest: levinuim tööriist ja taanduvad (Kadri reegel: pealkiri ütleb vastuse)
    levinuim, taandub = read[1]["sona"], read[2]["sona"]
    html = tt.vastustahvel("tooriistad", f"Kuidas tööriistad vahetuvad? <b>{e(levinuim)} on ees, {e(taandub)} {'taanduvad' if ' ja ' in taandub else 'taandub'}</b>",
                           "Kogu maailma arendajad; iga rida on ühest allikast ja oma skaalal.", read)
    i = html.rindex("</section>")
    return ('<div class="sp12">' + html[:i] + '<p class="lk-v"><a href="too-toovahendid.html">Kõik tööriistade andmed →</a></p>'
            + html[i:] + "</div>")


def sec_koondamised(A, vaated):
    """Kes koondab: tehisarule väga avatud ametite koondajad, mis ametid vabanevad ja kas firma samal ajal palkab
    (värbajale: milliste oskustega inimesi on turul). Statistika ulatus on alapealkirjas (Kadri 29.11.2026)."""
    from abi import sonaga
    from komponendid import tabel
    from too_tahvel import Andmed, kuuvahemik, lopuni, statistikast_valjas
    F = (A.get("koondajad") or {}).get("firmad") or {}
    jj = sorted((A.get("koondamised") or {}).get("juhtumid", []), key=lambda r: r["kuupaev"], reverse=True)
    korge = [f for f in dict.fromkeys(j["ettevote"] for j in jj)
             if f in F and (F[f].get("avatus") or {}).get("tase") == "kõrge"]
    if not korge:
        return ""
    kuup = {f: max(j["kuupaev"] for j in jj if j["ettevote"] == f) for f in korge}

    def arv(f):
        k = F[f].get("koondab_ee") or {}
        return str(k["arv"]) if k.get("arv") else "teadmata"

    def otsib(f):
        aa = [x["nimi"] for x in (F[f].get("otsib") or {}).get("ametid", []) if x.get("liik") == "IT ja andmed"]
        return e(", ".join(aa)) if aa else "–"
    read = [[f"<b>{e(f)}</b><br><small>{e(F[f]['sektor'])}, {kp(kuup[f])}</small>", e(", ".join(F[f]["kaotatud"])), arv(f), otsib(f)]
            for f in korge]
    tbl = tabel(["Ettevõte", "Koondatavad ametid", "Eestis", "Otsib samal ajal (IT ja andmed)"], read, numbrid={2},
                pealdis="Tehisarule väga avatud ametite koondajad", tel="1:40%")
    S = statistikast_valjas(Andmed(A))
    stat = (f" Ametite statistika ulatub {lopuni(S['U']['kvartal'][1])}; {kuuvahemik(S['kuud'], ses=True)} teatatud "
            f"{len(S['valjas'])} koondamisteadet pole selles veel sees." if S["valjas"] else "")
    return f"""
<section class="pn sp12" id="koondajad" aria-labelledby="h-koondajad">
  <header>
    <h2 id="h-koondajad"><span class="kys">Kes koondab?</span> <b>{sonaga(len(korge)).capitalize()} ettevõtet koondavad tehisarule väga avatud ameteid</b></h2>
    <p class="alam">Ametite avatus on ILO 2025 hinnang; see on seos, mitte põhjus.{e(stat)}</p>
  </header>
  {tbl}
  <p class="allikas">Allikas: uudised ja ettevõtete tööpakkumiste lehed; loend on uudistest kogutud ega ole täielik. {link(vaated, "too", "Kõik koondamisteated →", "koondamised")}</p>
</section>"""


def uldpilt(A, ein, uus, t_ee, kuu, eeb, vaated):
    """Eesti üldnäitajad ühe reana (Kadri 29.11.2026: põhitõed ei ole lehe alguses)."""
    from lehed_ulevaade import kuu_seesytlev
    m = lambda vid, t, ank="": link(vaated, vid, t, ank)  # noqa: E731
    return (f'<p class="uld">Eestis kasutab tehisaru {pr(ein["vaartus"])}% inimestest ({ein["aasta"]}, {m("inimesed", "Inimesed")}), '
            f'tööl {pr(uus["vaartus"])}% hõivatutest, ettevõtetest {pr(eeb["vaartus"])}% ({eeb["aasta"]}, {m("ettevotted", "Ettevõtted")}); '
            f'töötus oli {kuu_seesytlev(kuu)} {pr(t_ee)}% ({m("too", "Töö")}).</p>')



def sec_mudelid(A, vaated):
    """Mida mudelid suudavad: METR-i ülesande pikkuse joonis lehelt „Mudelid“ ja link sinna (ring 10)."""
    import mudelid as md
    D = A.get("mudelite_voimekus")
    if not D:
        raise AndmeViga("Avaleht vajab faili sisu/mudelite-voimekus.json")
    K = md.kokkuvote(D)
    esim, viim = K["esimene"], K["viimane"]
    (lai, _), (kits, _) = md.horisont_svg(K, 660, False), md.horisont_svg(K, 330, True)
    return f"""
<section class="jaotis" id="mudelid" aria-labelledby="h-av-mudelid">
  <header><h2 id="h-av-mudelid"><span class="kys">Mida mudelid suudavad?</span> <b>Ülesande pikkus kahekordistus {esim["ilmus"][:4]}–{viim["ilmus"][:4]} umbes iga {pr(K["kuid"], 0)} kuu järel</b></h2>
  <p class="alam">Ülesande pikkus, mille mudel lahendab pooltel kordadel, mõõdetuna inimeksperdi tööajas. Kogu maailma mudelid, METR-i test.</p></header>
  <div class="kaks">
  <figure aria-label="Ülesande pikkus, mille mudel lahendab pooltel kordadel">
    {md._kaks(lai, kits)}
    {md._viide(D["metr"], f'loetud {kp(D["metr"]["loetud"])}')}
  </figure>
  <div class="kulg">{md.faktid([
      ("Mida see ei näita", "risk", "Test ei ütle, et mudel teeb ära tööpäeva jagu tööd. Ülesanded on tarkvara, masinõpe ja küberturve, "
       "selgelt piiritletud ja tulemust kontrollib arvuti."),
  ])}</div>
  </div>
  <p class="ps"><a href="mudelid.html">Mudelid: teine test ja kümme kõrgeimat →</a></p>
</section>"""


def sec_kasutajad(A, vaated):
    """Kes kasutab: üks rida (Kadri 2.12.2026 kaart A: harjumused jäävad üheks reaks koos lingiga). Eesti rahvastik
    Statistikaameti IT71-st, ametirühmad Eurostatist (ametirühmade lõiget Statistikaamet ei avalda)."""
    from kes_mida_teeb import EUROSTAT, KASUTAS, SA_INIM, TOOL, Ryhmad, _allikas
    R = Ryhmad(A)
    v0, v1 = R.eesti_vaja(KASUTAS, "IND_TOTAL")
    ict, muud = R.inimene(TOOL, "ISCO_ICT"), R.inimene(TOOL, "ISCO_ICTX")
    if ict is None or muud is None:
        raise AndmeViga("ryhmad.csv: IT-spetsialistide või teiste töötajate tööalane kasutus puudub")
    yn, ya = R.aasta["IT71"], R.aasta["isoc_ai_iaiu"]
    allikas = _allikas([("Statistikaamet, IT71", SA_INIM.format("IT71"), "avaldatud " + kp(R.kuup["IT71"])),
                        ("Eurostat, isoc_ai_iaiu", EUROSTAT.format("isoc_ai_iaiu"), "uuendatud " + kp(R.kuup["isoc_ai_iaiu"]))])
    return f"""
<section class="jaotis" id="kasutajad" aria-labelledby="h-kasutajad">
  <header><h2 id="h-kasutajad"><span class="kys">Kes kasutab?</span> <b>{pr(v1)}% Eesti inimestest, aasta varem {pr(v0)}%</b></h2>
  <p class="alam">Generatiivse tehisaru tööriistad viimase kolme kuu jooksul, 16–74-aastased, {yn}. Tööl kasutas tehisaru {ya}. aastal {pr(ict, 0)}% IT-spetsialistidest ja {pr(muud, 0)}% teistest töötajatest; ametirühmade uuemat numbrit ei ole. Vanuse, eesmärgi ja ametirühma järgi: {link(vaated, "kes", "Kes mida teeb?")}</p></header>
  {allikas}
</section>"""
