"""Avalehe ajarajad: neli sündmuste liiki samal ajateljel (Kadri 1.12.2026 valis katselehelt variandi B:
„mulle just meeldib, et see B on lihtsasti haaratav kiirelt“).

Rajad: koondamisteated, tööriistade ligipääs, reeglid ja tähtajad, uued numbrid. Telg ulatub kuus kuud tagasi ja kaks
kuud edasi. Täpitelg oli avalehel varem ja kadus 28.11.2026, sest täpi sisu nägi ainult hiirega. Siin on täpp link:
klõps või puudutus näitab sündmuse joonise all (sait.js) ja kõik sündmused on ka loendis. Samale ajale langemine ei
tähenda seost; plokk ütleb seda ise.
"""
import calendar
import datetime

from andmekiht import AndmeViga
from komponendid import e, kp

KUUD_L = ("jaan", "veebr", "märts", "apr", "mai", "juuni", "juuli", "aug", "sept", "okt", "nov", "dets")
KUUD_NIM = ("jaanuar", "veebruar", "märts", "aprill", "mai", "juuni", "juuli", "august", "september", "oktoober",
            "november", "detsember")
TAGASI_KUID, EDASI_KUID = 6, 2
RAJAD = (("too", "Koondamisteated"), ("lig", "Tööriistade ligipääs"), ("reg", "Reeglid ja tähtajad"), ("num", "Uued numbrid"))
LIIK = {"too": "Töö", "lig": "Tööriistad", "reg": "Reeglid", "num": "Numbrid"}
LIGIPAAS = {"avab_koigile": "avab tehisaru tööriistad kõigile töötajatele", "piirab_rolliga": "piirab tehisaru tööriistade ligipääsu",
            "avab_ehitamise_piirab_avaldamise": "lubab tehisaruga ehitada, aga piirab avaldamist", "keelab": "keelab tehisaru tööriistad"}
TABEL = {"isoc_ai_iaiu": "tehisaru kasutus inimeste seas", "isoc_eb_ai": "tehisaru kasutus ettevõtetes", "isoc_sk_dskl_i21": "digioskused",
         "une_rt_a": "töötuse määr, aasta", "une_rt_m": "töötuse määr, kuu", "IT1490": "tehisaru kasutus ettevõtetes",
         "IT71": "tehisaru kasutus inimeste seas"}
# Reegli lühinimi telje sildil (otsuse id järgi). Kui otsusel lühinime pole, on sildil ainult kuupäev.
LYHI = {"ai-maarus-joustub": "määrus jõustus", "ai-keelud-kirjaoskus": "keelud ja kirjaoskus", "ai-uldmudelid": "üldmudelid",
        "ai-omnibus": "lihtsustus", "ai-uldkohaldamine": "üldreeglid", "ai-keeld-9": "üheksas keeld",
        "ai-korge-risk-iii": "suur risk", "ai-korge-risk-i": "suur risk toodetes"}


def vahemik(tana):
    """Telje algus ja lõpp: kuu algus TAGASI_KUID kuud tagasi ja kuu lõpp EDASI_KUID kuud edasi."""
    k0 = tana.year * 12 + tana.month - 1 - TAGASI_KUID
    k1 = tana.year * 12 + tana.month - 1 + EDASI_KUID
    return (datetime.date(k0 // 12, k0 % 12 + 1, 1),
            datetime.date(k1 // 12, k1 % 12 + 1, calendar.monthrange(k1 // 12, k1 % 12 + 1)[1]))


def _paev(iso):
    """„2026-12-02“ või kuu täpsusega „2026-12“ → (kuupäev, kas kuu täpsusega)."""
    iso = str(iso)
    return (datetime.date.fromisoformat(iso[:10]), False) if len(iso) >= 10 else (datetime.date.fromisoformat(iso + "-01"), True)


def koik_sundmused(A, tana):
    """Kõik nelja raja sündmused kuupäeva järjekorras (ka väljaspool telge). Koondamisteadete kordused jäävad välja
    samal moel nagu avalehe kokkuvõttes: mitme firma ühisteade ei loe, kui igal firmal on oma teade."""
    from avaleht_tahvel import tulevad_tahtajad
    from lehed_ulevaade import koondamise_arv, tabelite_uuendused
    S = []
    F = (A.get("koondajad") or {}).get("firmad") or {}
    jj = (A.get("koondamised") or {}).get("juhtumid", [])
    yksik = {j["ettevote"] for j in jj if "; " not in j["ettevote"]}
    for j in jj:
        if "; " in j["ettevote"] and set(j["ettevote"].split("; ")) <= yksik:
            continue
        avatud = ((F.get(j["ettevote"]) or {}).get("avatus") or {}).get("tase") == "kõrge"
        arv = j.get("arv_eestis") or j.get("arv_ulem")
        S.append({"p": _paev(j["kuupaev"])[0], "umbes": False, "liik": "too", "arv": arv, "nimi": j["ettevote"],
                  # Ring 10: ettevõtte enda öeldud põhjus ei anna värvi (Kadri 2.12.2026 00:54, ring 8 jäi siin kahe silma vahele)
                  "seos": "ava" if avatud else "muu",
                  "tekst": f'{j["ettevote"]}: koondamisteade, {koondamise_arv(j)}{" töökohta" if arv else ""}',
                  "lisa": "koondab tehisarule väga avatud ametikohti" if avatud else ""})
    for s in (A.get("ligipaas") or {}).get("sundmused", []):
        if s["ligipaas"] not in LIGIPAAS:
            raise AndmeViga(f'ligipaas.json: tundmatu ligipääsu liik {s["ligipaas"]} ({s["ettevote"]})')
        S.append({"p": _paev(s["kuupaev"])[0], "umbes": bool(s.get("kuupaev_tapsus")), "liik": "lig", "seos": "lig",
                  "tekst": f'{s["ettevote"]} {LIGIPAAS[s["ligipaas"]]}', "lisa": "Eesti" if s.get("piirkond") == "EE" else "maailm"})
    for o in A.get("otsused", []):
        p, umbes = _paev(o["kuupaev"])
        S.append({"p": p, "umbes": umbes, "liik": "reg", "seos": "reg", "tekst": o["nimi"], "silt": LYHI.get(o["id"], ""),
                  "lisa": "ELi tehisintellekti määrus" + (f'; puudutab: {o["kelle_jaoks"]}' if o.get("kelle_jaoks") else "")})
    for iso, nimi, kelle, kd, _ in tulevad_tahtajad(A, tana):
        if kelle == "ee":
            p, umbes = _paev(iso)
            S.append({"p": p, "umbes": umbes, "liik": "reg", "seos": "reg", "tekst": nimi, "silt": "",
                      "lisa": "Eesti tähtaeg" + (f"; {kd}" if kd else "")})
    for (allikas, tabel), iso in tabelite_uuendused().items():
        S.append({"p": _paev(iso)[0], "umbes": False, "liik": "num", "seos": "num",
                  "tekst": f'Uuenes tabel: {TABEL.get(tabel, "tabel " + tabel)}', "lisa": f"{allikas} {tabel}"})
    return sorted(S, key=lambda s: (s["p"], s["liik"], s["tekst"]))


def _kp(s):
    return kp(s["p"].isoformat()[:7]) if s["umbes"] else kp(s["p"].isoformat())


def _kpl(p):
    return f"{p.day}.{p.month:02d}"


def _raadius(arv, suurim, kitsas):
    """Koondamisteate ringi raadius (Kadri 1.12.2026: „suuremad koondamised teha suurema ringiga“). Raadius kasvab
    arvu ruutjuurega, et kaks korda suurem koondamine ei paistaks neli korda suurem. Väikseim ring jääb r0 suuruseks,
    et seda saaks klõpsata; seepärast ei ole pindala täpselt võrdeline ja täpne arv on ringi sees või loendis."""
    r0, r1 = (4.5, 15) if kitsas else (5, 17)
    return r0 + (r1 - r0) * (arv / suurim) ** 0.5 if arv and suurim else r0


def _paki(punktid):
    """Erineva suurusega ringid ühele rajale nii, et nad ei kattu: suurim jääb joonele, väiksemad nihkuvad kordamööda
    üles ja alla. Sisse [(x, r)], välja nihe joonest iga punkti kohta samas järjekorras."""
    pandud, nihe = [], [0.0] * len(punktid)
    for i in sorted(range(len(punktid)), key=lambda i: -punktid[i][1]):
        x, r = punktid[i]
        for k in range(400):
            dy = 0.0 if k == 0 else ((k + 1) // 2) * 2.0 * (-1 if k % 2 else 1)
            if all((x - px) ** 2 + (dy - py) ** 2 >= (r + pr + 1.5) ** 2 for px, py, pr in pandud):
                break
        pandud.append((x, dy, r))
        nihe[i] = dy
    return nihe


STAT_SILT_H = 16  # statistika piiri sildi rea kõrgus koondamisteadete raja ülaservas
SUURIMAID = 3  # nii mitu suurimat koondamisteadet nimetab märkide seletus nime ja arvuga; arv on ka suure ringi sees.
# Nime ringi kõrvale ei kirjutata: tihedas kobaras jäi silt naaberringi kohale ja paistis selle nimena (proov 1.12.2026).


def _svg(S, tana, t0, t1, W, kitsas, stat=None):
    """Üks joonis kindla laiusega: lai (arvuti) või kitsas (telefon), et kiri ei läheks telefonis pisikeseks.
    stat on töötuse statistika viimane päev: koondamisteadete rajal on sinnani jäme hall riba ja lõpus silt."""
    L, R, y0, r = (6, 10, 26, 7) if kitsas else (190, 10, 26, 6.5)
    X = lambda p: L + (p - t0).days / max(1, (t1 - t0).days) * (W - L - R)  # noqa: E731
    # koondamisteadete rada: ringi suurus töökohtade arvu järgi; raja kõrgus tuleb sellest, kui kõrgele ringid ulatuvad
    too = [(j, s) for j, s in enumerate(S) if s["liik"] == "too"]
    suurim = max((s.get("arv") or 0 for _, s in too), default=0)
    too_r = [_raadius(s.get("arv"), suurim, kitsas) for _, s in too]
    too_dy = _paki([(X(s["p"]), rr) for (_, s), rr in zip(too, too_r)])
    ulatus = max((abs(dy) + rr for dy, rr in zip(too_dy, too_r)), default=0)
    ules0, alla0 = (46, 28) if kitsas else (23, 23)
    stat = stat if stat and t0 <= stat <= t1 else None
    silt_h = STAT_SILT_H if stat else 0  # statistika piiri silt saab raja ülaserva oma rea, et ringid seda ei kataks
    ruum = {liik: (max(ules0, ulatus + (28 if kitsas else 8)) + silt_h, max(alla0, ulatus + 8)) if liik == "too" else (ules0, alla0)
            for liik, _ in RAJAD}
    H = y0 + sum(u + a for u, a in ruum.values()) + 30
    out = []
    kuud, y, m = [], t0.year, t0.month
    while (y, m) <= (t1.year, t1.month):
        kuud.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    for i, (y, m) in enumerate(kuud):
        x = X(datetime.date(y, m, 1))
        out.append(f'<line class="ar-gr" x1="{x:.1f}" x2="{x:.1f}" y1="{y0 - 6}" y2="{H - 24}"/>')
        if not kitsas or i % 2 == 0:
            aasta = f" {y}" if not kitsas and (m == 1 or i == 0) else ""
            out.append(f'<text class="ar-tx" x="{x + 3:.1f}" y="{H - 8}">{KUUD_L[m - 1]}{aasta}</text>')
    xt = X(tana)
    out.append(f'<rect class="ar-tulev" x="{xt:.1f}" y="{y0 - 6}" width="{W - R - xt:.1f}" height="{H - 24 - y0 + 6}"/>')
    ylaserv = y0
    for liik, nimi in RAJAD:
        ules, alla = ruum[liik]
        yc = ylaserv + ules
        n = sum(1 for s in S if s["liik"] == liik)
        out.append(f'<line class="ar-ax" x1="{L}" x2="{W - R}" y1="{yc:.1f}" y2="{yc:.1f}"/>')
        out.append(f'<text class="ar-tx t" x="{L if kitsas else 0}" y="{ylaserv + 15 if kitsas else yc + 4:.1f}">{e(nimi)} ({n})</text>')
        if liik == "too":
            if stat:
                xs, ys = X(stat), ylaserv + (31 if kitsas else 12)
                silt = ("" if kitsas else "töötuse ") + f"statistika kuni {_kpl(stat)}"
                if xs - 6 - len(silt) * 6.7 < L:  # kitsal joonisel ei mahu kuupäev alati ära; täpne päev on seletuses
                    silt = "statistika lõpp"
                out.append(f'<line class="ar-stat" x1="{L}" x2="{xs:.1f}" y1="{yc:.1f}" y2="{yc:.1f}"/>'
                           f'<line class="ar-statp" x1="{xs:.1f}" x2="{xs:.1f}" y1="{ys - 11:.1f}" y2="{yc + 9:.1f}"/>'
                           f'<text class="ar-tx" text-anchor="end" x="{xs - 6:.1f}" y="{ys:.1f}">{e(silt)}</text>')
            ringid = [(X(s["p"]), yc + dy, rr) for (_, s), dy, rr in zip(too, too_dy, too_r)]
            for (j, s), (x, cy, rr) in zip(too, ringid):
                kuju = (f'<circle class="ar-p ar-{s["seos"]}" cx="{x:.1f}" cy="{cy:.1f}" r="{rr:.1f}"/>' if s.get("arv") else
                        f'<rect class="ar-p ar-{s["seos"]} ar-teadmata" x="{x - rr:.1f}" y="{cy - rr:.1f}" width="{2 * rr:.1f}" height="{2 * rr:.1f}"/>')
                out.append(f'<a class="ar-t" href="#ar-{j}" data-ar="{j}" aria-label="{e(_kp(s))} {e(s["tekst"])}">'
                           f'<title>{e(_kp(s))} {e(s["tekst"])}</title>'
                           f'<circle class="ar-h" cx="{x:.1f}" cy="{cy:.1f}" r="{max(12, rr + 2):.1f}"/>{kuju}'
                           + (f'<text class="ar-arv ar-arv-{s["seos"]}" x="{x:.1f}" y="{cy + 0.5:.1f}">{s["arv"]}</text>'
                              if s.get("arv") and 2 * rr >= len(str(s["arv"])) * 6.4 + 5.5 else "") + "</a>")
        else:
            pos, eelmine = [], None  # eelmine = (x, kas silt on joone kohal): lähestikku sildid käivad vaheldumisi üles ja alla
            for j, s in enumerate(S):
                if s["liik"] != liik:
                    continue
                x, t = X(s["p"]), 0
                while any(pt == t and abs(px - x) < 2 * r + 1 for px, pt in pos):
                    t += 1
                pos.append((x, t))
                dy = t * r * 1.9 if liik == "reg" else 0 if t == 0 else (-1 if t % 2 else 1) * ((t + 1) // 2) * r * 1.7
                out.append(f'<a class="ar-t" href="#ar-{j}" data-ar="{j}" aria-label="{e(_kp(s))} {e(s["tekst"])}">'
                           f'<title>{e(_kp(s))} {e(s["tekst"])}</title>'
                           f'<circle class="ar-h" cx="{x:.1f}" cy="{yc + dy:.1f}" r="12"/>'
                           f'<circle class="ar-p ar-{s["seos"]}" cx="{x:.1f}" cy="{yc + dy:.1f}" r="{r}"/></a>')
                if liik == "reg":
                    par = x > W * 0.6
                    all_ = bool(eelmine and x - eelmine[0] < 130 and eelmine[1] and not t and not par)
                    yl = yc + dy + 5 if t else yc + 20 if all_ else yc - 12
                    eelmine = (x, not t and not all_)
                    silt = _kpl(s["p"]) + (f' {s["silt"]}' if s.get("silt") and not (par and kitsas) else "")
                    out.append(f'<text class="ar-tx" x="{x + r + 5 if par or t else x - 2:.1f}" y="{yl:.1f}">{e(silt)}</text>')
        ylaserv = yc + alla
    out.append(f'<line class="ar-tana" x1="{xt:.1f}" x2="{xt:.1f}" y1="12" y2="{H - 24}"/>')
    out.append(f'<text class="ar-tx t" x="{xt + 5:.1f}" y="12">täna {_kpl(tana)}</text>')
    return (f'<svg viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" role="group" aria-label="Neli sündmuste rada ajateljel. '
            f'Sündmused on loendis joonise all.">{"".join(out)}</svg>')


def _rida(s):
    return f'<b>{e(_kp(s))}</b> · {LIIK[s["liik"]]} · {e(s["tekst"])} <small>{e(s["lisa"])}</small>'


def jaotis(A, tana):
    """Joonis (lai ja kitsas), valitud sündmuse rida, märkide seletus ja loend klõpsu taga."""
    t0, t1 = vahemik(tana)
    koik = koik_sundmused(A, tana)
    S = [s for s in koik if t0 <= s["p"] <= t1]
    if not S:
        return ""
    hiljem = [s for s in koik if s["liik"] == "reg" and s["p"] > t1]
    # vaikimisi uusim koondamisteade, mis puudutab tehisarule väga avatud ameteid (kaudne mõõt, mitte ettevõtte öeldud põhjus)
    ava = [j for j, s in enumerate(S) if s["seos"] == "ava" and s["p"] <= tana]
    valik = (_rida(S[ava[-1]]) if ava else "Klõpsa täpil, et näha sündmust.")
    too = [s for s in S if s["liik"] == "too"]
    suurus = ""
    if any(s.get("arv") for s in too):
        tipp = sorted((s for s in too if s.get("arv")), key=lambda s: -s["arv"])[:SUURIMAID]
        suurus = ("<span>ringi suurus näitab töökohtade arvu; suurimad: "
                  + ", ".join(f'{e(s["nimi"].split(" (")[0])} {s["arv"]}' for s in tipp)
                  + ("; ruut tähendab, et arv pole teada" if any(not s.get("arv") for s in too) else "") + "</span>")
    # Kadri 29.11.2026 reegel „praegu, mitte ainult 2025“: joonis näitab, kuhu maani töötuse statistika ulatub. Päev tuleb
    # samast kohast mis Töö lehe lause (too_tahvel.statistika_ulatus), et piir liiguks ise, kui statistika järele jõuab.
    from too_tahvel import Andmed, lopuni, statistika_ulatus
    stat = statistika_ulatus(Andmed(A))["tootus"][1]
    stat_leg = ""
    if t0 <= stat <= t1:
        hiljem_n = sum(1 for s in too if s["p"] > stat)
        stat_leg = (f'<span><i class="ar-stat"></i>töötuse statistika ulatub {lopuni(stat)}'
                    + ("; pärast seda tulnud koondamisteated pole selles veel sees" if hiljem_n > 1 else
                       "; pärast seda tulnud koondamisteade pole selles veel sees" if hiljem_n else "") + "</span>")
    loend = "".join(f'<li id="ar-{j}">{_rida(s)}</li>' for j, s in reversed(list(enumerate(S))))
    valjas = (" Teljest paremale jäävad: " + "; ".join(f'{kp(s["p"].isoformat())} {s["tekst"][0].lower() + s["tekst"][1:]}' for s in hiljem) + "."
              if hiljem else "")
    return f"""
  <figure class="ar" aria-labelledby="ar-p">
    <figcaption id="ar-p">Sündmused ajateljel, {KUUD_NIM[t0.month - 1]} {t0.year} kuni {KUUD_NIM[t1.month - 1]} {t1.year}. Klõps täpil näitab sündmust joonise all.</figcaption>
    <div class="ar-lai">{_svg(S, tana, t0, t1, 1160, False, stat)}</div>
    <div class="ar-kitsas">{_svg(S, tana, t0, t1, 358, True, stat)}</div>
    <p class="ar-valik" aria-live="polite">{valik}</p>
    <p class="ar-leg"><span><i class="ar-ava"></i>koondab tehisarule väga avatud ametikohti</span><span><i class="ar-muu"></i>muu koondamisteade</span>{suurus}{stat_leg}</p>
    <details class="ar-koik"><summary>Näita ajatelje sündmusi loendina ({len(S)})</summary><ul>{loend}</ul></details>
    <p class="allikas">Samale ajale langemine ei tähenda seost. Koondamisteated ja tööriistade ligipääsu teated on uudistest kogutud näited, mitte täielik loend.{e(valjas)}</p>
  </figure>"""
