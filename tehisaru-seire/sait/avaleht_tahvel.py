"""Avalehe signaalitahvel (Kadri 14.11.2026 valis näidise C: „teeme c selle uue suunaga“).

Avaleht on töölaud: üks tabel, kus iga teema on üks rida (praegu, kulg, muutus, koht ELis, väited, siht, värskus),
ja ajajoon „mis muutus ja mis tuleb“. Telefonis on tabelil neli kitsast veergu ja rida avaneb puudutusega;
ajajoon on seal kaks loendit. Iga rida on oma skaalal; võrreldamatuid numbreid samale teljele ei panda.
Värvid tulevad CSS-ist (stiil.css, plokk „Avalehe signaalitahvel“).
"""
import collections
import datetime
import re

import andmekiht as andmed
from abi import ALALEYTLEV, ARVSONAD, link, sonaga
from andmekiht import EL, AndmeViga
from komponendid import KUUD, e, kp, pr, riik
from lehed_usaldus import RASKUS, _raskus

VARSKE_PAEVI = 92
VOO_KLASS = {"uus number": "n", "koondamine": "k"}  # muu (väide) = "v"


# ---------------------------------------------------------------- andmed

def el_jaotus(A, nid, vaiksem_parem=False):
    """ELi riikide väärtused Eesti uusima alusaasta kohta: {v, ee, eu, y, koht, n}."""
    ee = andmed.leia(A, nid, "EE", "uusim:alus")
    y = ee["aasta"]
    vv = {v["geo"]: v["vaartus"] for v in andmed.vali(A, nid, aasta=y, klass="alus") if v["geo"] in A["el_riigid"]}
    if "EE" not in vv:
        raise AndmeViga(f"{nid}: Eesti {y} puudub ELi jaotusest")
    jrj = sorted(vv, key=lambda g: vv[g], reverse=not vaiksem_parem)
    return {"v": vv, "ee": vv["EE"], "eu": andmed.leia(A, nid, EL, y)["vaartus"], "y": y, "koht": jrj.index("EE") + 1, "n": len(vv)}


# ---------------------------------------------------------------- väikesed joonised (SVG, värvid CSS-ist)

def ribarida(j, w=140, h=20):
    """ELi riigid punktidena ühel teljel; Eesti sinine, ELi keskmine kriips. Punktdiagramm: telg ei alga nullist."""
    vv = list(j["v"].values())
    pad = (max(vv) - min(vv)) * 0.04 or 1
    lo, hi = min(vv) - pad, max(vv) + pad
    x = lambda z: 6 + (z - lo) / (hi - lo) * (w - 12)  # noqa: E731
    y = h / 2
    p = "".join(f'<circle class="tv-c" cx="{x(z):.1f}" cy="{y:.1f}" r="3.5"><title>{e(riik(g))} {pr(z)}</title></circle>'
                for g, z in sorted(j["v"].items()) if g != "EE")
    return (f'<svg class="tv-riba" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="Eesti {pr(j["ee"])}%, ELi keskmine {pr(j["eu"])}%, {j["koht"]}. koht {j["n"]} riigi seas ({j["y"]})">'
            f'<line class="tv-ax" x1="6" x2="{w - 6}" y1="{y:.1f}" y2="{y:.1f}"/>{p}'
            f'<line class="tv-eu" x1="{x(j["eu"]):.1f}" x2="{x(j["eu"]):.1f}" y1="{y - 8:.1f}" y2="{y + 8:.1f}"/>'
            f'<circle class="tv-ee" cx="{x(j["ee"]):.1f}" cy="{y:.1f}" r="5.5"><title>Eesti {pr(j["ee"])}</title></circle></svg>')


def kulujoon(seeriad, y0, y1, silt, w=120, h=34):
    """Väike joon: seeriad [(punktid [(x, y)], "f" fookus | "r" võrdlus)]. Kriipsud ei skaleeru (CSS)."""
    xs = [x for pts, _ in seeriad for x, _ in pts]
    x0, x1 = min(xs), max(xs)
    X = lambda v: 3 + (v - x0) / ((x1 - x0) or 1) * (w - 8)  # noqa: E731
    Y = lambda v: h - 4 - (v - y0) / ((y1 - y0) or 1) * (h - 8)  # noqa: E731
    out = []
    for pts, kl in seeriad:
        out.append(f'<polyline class="tv-l{kl}" points="{" ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in pts)}"/>')
        out.append(f'<circle class="tv-p{kl}" cx="{X(pts[-1][0]):.1f}" cy="{Y(pts[-1][1]):.1f}" r="{3 if kl == "f" else 2}"/>')
    return f'<svg class="tv-joon" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{e(silt)}">{"".join(out)}</svg>'


def osariba(v, skaala, siht=None, eu=None, w=120, silt=""):
    """Riba 0…skaala; siht oranž kriips, ELi keskmine must kriips. Iga rida on oma skaalal."""
    x = lambda z: max(0.0, min(w, z / skaala * w))  # noqa: E731
    return (f'<svg class="tv-osa" viewBox="0 0 {w} 14" width="{w}" height="14" role="img" aria-label="{e(silt)}">'
            f'<rect class="tv-bg" x="0" y="4" width="{w}" height="6" rx="3"/><rect class="tv-v" x="0" y="4" width="{x(v):.1f}" height="6" rx="3"/>'
            + (f'<line class="tv-eu" x1="{x(eu):.1f}" x2="{x(eu):.1f}" y1="1" y2="13"/>' if eu is not None else "")
            + (f'<line class="tv-siht" x1="{x(siht):.1f}" x2="{x(siht):.1f}" y1="0" y2="14"/>' if siht is not None else "")
            + "</svg>")


def vahvel(osa, silt, n=100, rida=25, r=5):
    """100 ruutu = kõik hanked; täidetud osa = tehisaru- ja andmehanked (osa %)."""
    s = []
    for i in range(n):
        cx, cy = (i % rida) * r, (i // rida) * r
        s.append(f'<rect class="tv-bg" x="{cx}" y="{cy}" width="{r - 1}" height="{r - 1}"/>')
        tais = min(1, max(0, osa - i))
        if tais > 0:
            s.append(f'<rect class="tv-v" x="{cx}" y="{cy}" width="{(r - 1) * tais:.2f}" height="{r - 1}"/>')
    return f'<svg class="tv-vahvel" viewBox="0 0 {rida * r} {n // rida * r}" width="{rida * r}" height="{n // rida * r}" role="img" aria-label="{e(silt)}">{"".join(s)}</svg>'


# ---------------------------------------------------------------- tahvel

def _vaited(vv, vaated, ll=()):
    """vv: teema väited; ll: teema selgitamata lahknevused (Kadri 6.11.2026: lahknevused nähtavale)."""
    lk = (f'<small>{link(vaated, "kas-tosi", ("lahknevus " if len(ll) == 1 else "lahknevused ") + ", ".join(x["kood"] for x in ll), "lahknevused")} selgitamata</small>'
          if ll else "")
    if not vv:
        return (lk or '<small class="tv-tuhi">–</small>'), "–"
    muud = sum(_raskus(v) == 0 for v in sorted(vv, key=_raskus))
    tapid = "".join(f'<i class="{RASKUS[_raskus(v)][1]}" title="{e(RASKUS[_raskus(v)][0])}"></i>' for v in sorted(vv, key=_raskus))
    n = len(vv)
    tekst = f'{n} {"väide" if n == 1 else "väidet"}' + (f", {muud} {'erineb' if muud == 1 else 'erinevad'} allikast" if muud else ", kõik vastavad allikale")
    return (f'<span class="tv-tapid" aria-hidden="true">{tapid}</span>{link(vaated, "kas-tosi", tekst)}{lk}', tekst)


def _muutus(d, tekst, all=""):
    nool = "" if d is None else f'<span class="tv-nool" aria-hidden="true">{"▲" if d > 0 else ("▼" if d < 0 else "■")}</span> '
    return f'{nool}{tekst}' + (f"<small>{all}</small>" if all else "")


def _varskus(kuup, viimane):
    vana = (datetime.date.fromisoformat(viimane) - datetime.date.fromisoformat(kuup)).days > VARSKE_PAEVI
    return f'<span class="v-tapp{" vana" if vana else ""}" aria-hidden="true"></span>{kp(kuup)}<small>{"vanem kui 3 kuud" if vana else "värske"}</small>'


def tahvel(A, vaated, d, vaite_teema, tootus_el_koht):
    """d: avalehel arvutatud numbrid (ein, ein25, eeb, ds, T, kuu, t_ee, t_el, t_aasta_eest, h_uus).
    Tagastab (jaotis, read) – read on testide ja telefonivaate jaoks."""
    from lehed_teemad import _o
    menuu = lambda vid, tekst, ank="": link(vaated, vid, tekst, ank)  # noqa: E731
    ein, ein25, eeb, ds = d["ein"], d["ein25"], d["eeb"], d["ds"]
    T, kuu, t_ee, t_el, t_ae = d["T"], d["kuu"], d["t_ee"], d["t_el"], d["t_aasta_eest"]
    h_uus = d["h_uus"]
    IN, EB = ein["naitaja"], eeb["naitaja"]
    J_in, J_eb = el_jaotus(A, IN), el_jaotus(A, EB)
    if (J_in["y"], J_eb["y"]) != (andmed.leia(A, IN, "EE", "uusim:alus")["aasta"], andmed.leia(A, EB, "EE", "uusim:alus")["aasta"]):
        raise AndmeViga("Tahvli ELi koht ja h1 ELi aasta erinevad")
    siht_ee, siht_ds = A["sihid"]["ee-ettevotted-75"], A["sihid"]["el-digioskused-80"]
    ds_el = andmed.leia(A, ds["naitaja"], EL, ds["aasta"])
    kr = next(r for r in A["otsused"] if r["id"] == "ai-korge-risk-iii")
    gk = _o(A, "genai-kesk")
    HL = A["hanked_leht"]
    inn = [r for r in HL["aastad"] if r.get("innovatsioonimark_osakaal") is not None][-1]
    INN_SIHT = 2.0  # riigihangete innovatsioonisiht aastaks 2027 (OECD aruanne 2026, lk 41 ja 49)
    from lehed_ulevaade import LAHK_TEEMA
    vt, lahk = collections.defaultdict(list), collections.defaultdict(list)
    for v in A["vaited"]:
        vt[vaite_teema(v)].append(v)
    for x in A["lahknevused"]:
        if x["staatus"] == "selgitamata":
            lahk[LAHK_TEEMA.get(x["naitaja"], "")].append(x)

    eb_ts = {g: sorted((int(v["aasta"]), v["vaartus"]) for v in andmed.vali(A, EB, geo=g, klass="alus")) for g in ("EE", EL)}
    t12 = T["EE"][-12:]
    idx = {k: i for i, (k, _) in enumerate(t12)}
    k0 = t12[0][0]

    R = [  # (tid, nimi, ankur, arv, selgitus, kulg, kulg_all, muutus, el (laud), el (telefon: arv, all), (väited html, tekst), siht, kuupäev)
        ("inimesed", "Inimesed", "kasutus", f"{pr(ein['vaartus'])}%", f"kasutas tehisaru · {ein['aasta']}",
         kulujoon([([(ein25["aasta"], ein25["vaartus"]), (ein["aasta"], ein["vaartus"])], "f")], 0, 100,
                  f"Eesti {ein25['aasta']} {pr(ein25['vaartus'])}%, {ein['aasta']} {pr(ein['vaartus'])}%"),
         f"{ein25['aasta']}–{ein['aasta']}",
         _muutus(ein["vaartus"] - ein25["vaartus"], f"{'+' if ein['vaartus'] >= ein25['vaartus'] else '−'}{pr(abs(ein['vaartus'] - ein25['vaartus']))} p aastaga", "küsimus võib erineda"),
         f'<b>{J_in["koht"]}.</b> <small>{J_in["n"]}st · {J_in["y"]}</small>{ribarida(J_in)}', (f'{J_in["koht"]}.', f'{J_in["n"]}st'),
         _vaited(vt["inimesed"], vaated, lahk["inimesed"]),
         menuu("inimesed", f'digioskused {pr(ds["vaartus"])}% → ELi siht {pr(float(siht_ds["siht"]), 0)}% ({siht_ds["aasta"]})', "digi")
         + osariba(ds["vaartus"], 100, float(siht_ds["siht"]), ds_el["vaartus"], silt=f"Digioskused {pr(ds['vaartus'])}%, EL {pr(ds_el['vaartus'])}%, siht {pr(float(siht_ds['siht']), 0)}%"),
         ein["avaldatud"]),
        ("ettevotted", "Ettevõtted", "kasutus", f"{pr(eeb['vaartus'])}%", f"kasutab tehisaru · {eeb['aasta']}",
         kulujoon([(eb_ts["EE"], "f"), (eb_ts[EL], "r")], 0, max(v for s in eb_ts.values() for _, v in s) * 1.1,
                  f"Eurostat {eb_ts['EE'][0][0]}–{eb_ts['EE'][-1][0]}: Eesti {pr(eb_ts['EE'][0][1])}% → {pr(eb_ts['EE'][-1][1])}%, EL {pr(eb_ts[EL][-1][1])}%"),
         f"Eurostat {eb_ts['EE'][0][0]}–{eb_ts['EE'][-1][0]}, ┄ EL",
         _muutus(None, f"{eeb['aasta'] - 1}. aastaga ei võrrelda", "uus tegevusalade klassifikaator (EMTAK 2025)"),
         f'<b>{J_eb["koht"]}.</b> <small>{J_eb["n"]}st · {J_eb["y"]}</small>{ribarida(J_eb)}', (f'{J_eb["koht"]}.', f'{J_eb["n"]}st'),
         _vaited(vt["ettevotted"], vaated, lahk["ettevotted"]),
         menuu("ettevotted", f'{pr(eeb["vaartus"])}% → siht {pr(float(siht_ee["siht"]), 0)}% ({siht_ee["aasta"]})', "kasutus")
         + osariba(eeb["vaartus"], 100, float(siht_ee["siht"]), silt=f"Ettevõtted {pr(eeb['vaartus'])}%, siht {pr(float(siht_ee['siht']), 0)}%"),
         eeb["avaldatud"]),
        ("too", "Töö", "tootus-kuud", f"{pr(t_ee)}%", f"töötus · {KUUD[int(kuu[5:]) - 1]} {kuu[:4]}",
         kulujoon([([(idx[k], v) for k, v in t12], "f"), ([(idx[k], v) for k, v in T[EL] if k in idx], "r")],
                  min(v for k, v in T[EL] + T["EE"] if k in idx) - 0.5, max(v for k, v in T[EL] + T["EE"] if k in idx) + 0.5,
                  f"Töötus {k0[5:]}.{k0[:4]}–{kuu[5:]}.{kuu[:4]}: Eesti {pr(t_ee)}%, EL {pr(t_el)}%"),
         f"12 kuud, ┄ EL {pr(t_el)}%",
         _muutus(t_ee - t_ae, f"{'+' if t_ee >= t_ae else '−'}{pr(abs(t_ee - t_ae))} p aastaga", "põhjust kuunumber ei ütle"),
         f'<small>{e(tootus_el_koht[0])}</small>', tootus_el_koht[1],
         _vaited(vt["too"], vaated, lahk["too"]),
         menuu("reeglid", f'värbamise suure riskiga süsteemide reeglid alates {kp(kr["kuupaev"])}', "tahtajad"),
         d["une_uuendatud"]),
        ("avalik-sektor", "Avalik sektor", "tehisaru", f'{gk["vaartus"]}%', "uuendajatest kasutas generatiivset tehisaru",
         osariba(float(gk["vaartus"]), 100, silt=f'{gk["vaartus"]}% ehk {gk["lugeja"]} uuendajat {gk["nimetaja"]}-st'),
         f'{gk["lugeja"]} / {gk["nimetaja"]}, OECD 2026',
         _muutus(None, "esimene mõõtmine"),
         '<small class="tv-tuhi">–</small>', ("–", ""),
         _vaited(vt["avalik-sektor"], vaated, lahk["avalik-sektor"]),
         menuu("avalik-sektor", "OECD 8 soovitust", "soovitused"),
         d["oecd_kuupaev"]),
        ("hanked", "Hanked", "aastad", str(h_uus["ai_ja_andmed"]), f'tehisaru- ja andmehanget {h_uus["periood"]} · {pr(h_uus["osa"])}% kõigist',
         vahvel(h_uus["osa"], f'{pr(h_uus["osa"])}% kõigist hangetest'),
         "100 ruutu = kõik hanked",
         _muutus(None, "aastaid veel ei võrrelda", "klassifikaator uueneb pärast pimekontrolli"),
         '<small class="tv-tuhi">–</small>', ("–", ""),
         _vaited(vt["hanked"], vaated, lahk["hanked"]),
         # Kadri 26.11.2026 (nõrgad numbrid): märki ei panda sihiga ühele ribale. Hankija märge, hangete arv ja eelarve annavad
         # eri arvu ning sihi ühik on kontrollimata (hanked.html#innovatsioon).
         menuu("hanked", f'innovatsioonihangete siht {pr(INN_SIHT, 0)}% (2027); hankija märkega {pr(inn["innovatsioonimark_osakaal"])}% ({inn["aasta"]}), mõõtmisviis kontrollimata', "innovatsioon"),
         HL["seis"]["kuupaev"]),
    ]
    viimane = max(r[-1] for r in R)
    # „Täna“ (Kadri 27.11.2026, kaks osa): avalehe tabel on osa A teemad, Töö esimesena. Avalik sektor ja hanked on osa
    # „Riik ja Eesti“; avalehel on neist üks rida tabeli all, menüüs jäävad nad alles.
    jrk = {"too": 0, "inimesed": 1, "ettevotted": 2}
    riik_r = [r for r in R if r[0] not in jrk]
    R = sorted((r for r in R if r[0] in jrk), key=lambda r: jrk[r[0]])

    laud, tel = [], []
    for tid, nimi, ank, arv, sel, kulg, kulg_all, muutus, el, el_tel, (v_html, _), siht, kuup in R:
        nimi_l = menuu(tid, nimi)
        arv_l = menuu(tid, arv, ank).replace("<a ", '<a class="tv-arv" ', 1)
        laud.append(
            f'<tr><th scope="row">{nimi_l}</th>'
            f'<td class="tv-num">{arv_l}<small>{e(sel)}</small></td>'
            f'<td class="tv-kulg">{kulg}<small>{e(kulg_all)}</small></td>'
            f'<td class="tv-mu">{muutus}</td><td class="tv-el">{el}</td><td class="tv-va">{v_html}</td>'
            f'<td class="tv-si">{siht}</td><td class="tv-vr">{_varskus(kuup, viimane)}</td></tr>')
        tel.append(
            f'<details class="tv-r"><summary><span class="tv-t">{e(nimi)}</span>'
            f'<span class="tv-n"><b>{arv}</b><small>{e(sel)}</small></span><span class="tv-k">{kulg}</span>'
            + (f'<span class="tv-ko"><b>{e(el_tel[0])}</b><small>{e(el_tel[1])}</small></span></summary>' if el_tel[0] != "–" else '<span class="tv-ko"><small>–</small></span></summary>')
            + f'<dl><dt>Kulg</dt><dd>{e(kulg_all)}</dd><dt>Muutus</dt><dd>{muutus}</dd><dt>Väited meedias</dt><dd>{v_html}</dd>'
            f'<dt>Siht ja reeglid (eesmärk, mitte tulemus)</dt><dd>{siht}</dd><dt>Värskus</dt><dd>{_varskus(kuup, viimane)}</dd></dl>'
            f'<p class="tv-ava">{menuu(tid, "Ava teema " + nimi + " →")}</p></details>')

    sec = f"""
<section class="pn sp12 tv" id="teemad" aria-labelledby="h-teemad">
  <div class="pn-h"><h2 id="h-teemad"><span class="kys">Mis on iga teema seis?</span> <b>{ARVSONAD[len(R)].capitalize()} teemat, igaüks ühel real</b></h2></div>
  <p class="ps">Teema nimi viib teema lehele. Iga rida on oma skaalal. <span class="tv-lg ee"></span> Eesti, <span class="tv-lg eu"></span> ELi keskmine, <span class="tv-lg siht"></span> siht. Koht ELis on uusima Eurostati aasta kohta.</p>
  <div class="tbl tv-laud"><table><caption class="peidus">Teemade seis</caption>
  <thead><tr><th scope="col">Teema</th><th scope="col">Praegu<small>mõõdetud</small></th><th scope="col">Kulg</th><th scope="col">Muutus</th><th scope="col">Koht ELis</th><th scope="col">Väited<small>meedias, kontrollitud</small></th><th scope="col">Siht ja reeglid<small>eesmärk, mitte tulemus</small></th><th scope="col">Värskus</th></tr></thead>
  <tbody>{"".join(laud)}</tbody></table></div>
  <div class="tv-tel"><div class="tv-pea" aria-hidden="true"><span>Teema</span><span>Praegu</span><span>Kulg</span><span>Koht</span></div>{"".join(tel)}</div>
  <p class="ps tv-riik"><b>Riik ja Eesti:</b> {"; ".join(f'{menuu(tid, nimi)} {e(arv)} {e(sel)}' for tid, nimi, _a, arv, sel, *_r in riik_r)}.</p>
  <p class="allikas">Värske = avaldatud kuni {VARSKE_PAEVI} päeva enne kõige uuemat ({kp(viimane)}). Iga numbri allikas on teema lehel numbri juures.</p>
</section>"""
    return sec, R


# ---------------------------------------------------------------- ajajoon

def tulevad_tahtajad(A, tana):
    """ELi tehisaru määruse tähtajad (otsused) ja Eesti tähtajad (uudised, teema riik), tänasest edasi.
    Neljas väli ütleb, keda tähtaeg puudutab (Kadri 28.11.2026: lugeja peab aru saama, mida infoga peale hakata)."""
    iso = tana.isoformat()
    el = [(o["kuupaev"] if len(o["kuupaev"]) == 10 else o["kuupaev"] + "-01", o["nimi"], "el", o.get("kelle_jaoks", "")) for o in A["otsused"]]
    ee = [(r["tahtaeg"], r["pealkiri"], "ee", r.get("asutus", "")) for r in A.get("uudised", []) if r.get("teema") == "riik" and r.get("tahtaeg")]
    return sorted(x for x in el + ee if x[0] > iso)


def koondamised_uheks(kanded):
    """Loendis on koondamisteated üks rida (Kadri 27.11.2026 eelvaade: seitse koondamisrida tõrjusid uued numbrid loendist
    välja). Ajajoonel jääb iga teade oma täpiks. silt = "roll\tettevõte\tarv"; mitme firma teade („A; B“) ei loe firmat
    teist korda."""
    kk = [r for r in kanded if r[1] == "koondamine"]
    if len(kk) < 2:
        return kanded
    firmad, pohjus = {}, set()
    for r in sorted(kk, key=lambda r: r[0]):
        roll, firma, arv = r[2].split("\t")
        osad = firma.split("; ")
        for f in osad:
            if f not in firmad or (len(osad) == 1 and arv != "arv pole teada"):
                firmad[f] = arv if len(osad) == 1 else firmad.get(f, "arv pole teada")
        if roll in ("otsene", "osaline"):
            pohjus.update(osad)
    nimed = ", ".join(f'{e(f)} {e(a)}' if a != "arv pole teada" else e(f) for f, a in sorted(firmad.items(), key=lambda x: x[0]))
    p = "ükski ei nimeta" if not pohjus else ("tehisaru nimetab põhjusena " + ", ".join(e(f) for f in sorted(pohjus)))
    rida = (kk[0][0], "koondamine", "", f"{ARVSONAD.get(len(firmad), str(len(firmad))).capitalize()} ettevõtet teatas koondamisest "
            f"({nimed}); {p}", "too.html#koondamised")
    return sorted([r for r in kanded if r[1] != "koondamine"] + [rida], key=lambda r: r[0], reverse=True)


AJA_PAEVI = 60  # ajajoone mineviku osa; pealkiri ja ridade laused räägivad samast ajast
TULEVIK_OSA = 22  # % laiusest tulevastele tähtaegadele (Kadri 28.11.2026: pool joont oli tühi tulevik)
SEOTUD_ROLL = ("otsene", "osaline")


def _x(dd, tana, t0, paevi_ette):
    """Asukoht protsentides: minevik 0 … (100 − TULEVIK_OSA), täna, tulevik kuni 100."""
    keskel = 100 - TULEVIK_OSA
    if dd <= tana:
        return (dd - t0).days / (tana - t0).days * keskel
    return keskel + min(1, (dd - tana).days / paevi_ette) * TULEVIK_OSA


def _paiguta(tapid, korgus):
    """tapid: [(x %, d px, …)] → y px, et samal nädalal olevad ringid ei kattuks (eeldus: rida ≈ 400 px lai)."""
    pandud, out = [], []
    for t in tapid:
        x, d = t[0] * 4, t[1]
        y = korgus / 2
        for dy in (0, -korgus * .22, korgus * .22, -korgus * .4, korgus * .4):
            yy = korgus / 2 + dy
            if all((x - px) ** 2 + (yy - py) ** 2 >= ((d + pd) / 2 + 1) ** 2 for px, py, pd in pandud):
                y = yy
                break
        y = max(d / 2, min(korgus - d / 2, y))
        pandud.append((x, y, d))
        out.append(y)
    return out


def koondamise_ring(arv):
    """Ringi läbimõõt px: pindala kasvab koondatute arvuga (√). Arv teadmata → väike katkendringiga täpp."""
    return 8 + arv ** 0.5 * 1.1 if arv else 8


def _nimed(ff):
    return ", ".join(e(f) for f in ff[:-1]) + " ja " + e(ff[-1]) if len(ff) > 1 else e(ff[0])


def koondamiste_rida(A, tana, t0):
    """Koondamisteated ajajoonel ja nende lause. Seos tehisaruga = ettevõte nimetab tehisaru põhjusena (otsene või
    üks põhjus) või kaotatud ametid on ILO 2025 järgi tehisarule kõrgelt avatud (koondajad.json). Seos, mitte põhjus."""
    from lehed_ulevaade import ROLL_NIMI, koondamise_arv
    F = (A.get("koondajad") or {}).get("firmad") or {}
    jj = [j for j in (A.get("koondamised") or {}).get("juhtumid", [])
          if t0 <= datetime.date.fromisoformat(j["kuupaev"][:10]) <= tana]
    yksik = {j["ettevote"] for j in jj if "; " not in j["ettevote"]}
    # mitme firma ühisteade („A; B“) jääb ära, kui igal firmal on oma teade (muidu oleks sama koondamine kaks korda)
    jj = [j for j in jj if "; " not in j["ettevote"] or not set(j["ettevote"].split("; ")) <= yksik]
    nimetab, avatud, tapid = [], [], []
    for j in sorted(jj, key=lambda j: j["kuupaev"]):
        firma, roll = j["ettevote"], j["roll"]
        tase = ((F.get(firma) or {}).get("avatus") or {}).get("tase")
        if roll in SEOTUD_ROLL and firma not in nimetab:
            nimetab.append(firma)
        elif tase == "kõrge" and firma not in avatud:
            avatud.append(firma)
        seos = roll in SEOTUD_ROLL or tase == "kõrge"
        arv = j.get("arv_eestis") or j.get("arv_ulem")
        kirjeldus = (f'{kp(j["kuupaev"])}: {firma}, {koondamise_arv(j)}{" töökohta" if arv else ""}; tehisaru: {ROLL_NIMI[roll]}'
                     + ("; kaotatud ametid tehisarule kõrgelt avatud" if tase == "kõrge" else ""))
        tapid.append((datetime.date.fromisoformat(j["kuupaev"][:10]), koondamise_ring(arv), seos, arv, kirjeldus))
    avatud = [f for f in avatud if f not in nimetab]
    firmad = list(dict.fromkeys(f for j in jj for f in j["ettevote"].split("; ")))
    seotud = len(nimetab) + len(avatud)
    if not firmad:
        lause = "Kahe kuu jooksul uusi koondamisteateid pole."
    else:
        osad = []
        if nimetab:
            osad.append(f'tehisaru nimetab põhjusena <b class="aj-sig">{_nimed(nimetab)}</b>')
        if avatud:
            osad.append(f'kaotatud ametid on tehisarule kõrgelt avatud ettevõtetes <b class="aj-sig">{_nimed(avatud)}</b>')
        lause = (f'{ARVSONAD.get(len(firmad), str(len(firmad))).capitalize()} ettevõtet teatas koondamisest. '
                 + (f'Seos tehisaruga on {ALALEYTLEV.get(seotud, str(seotud))}: {"; ".join(osad)}.' if osad
                    else "Ükski ei nimeta tehisaru põhjusena ega kaota tehisarule kõrgelt avatud ameteid."))
    return tapid, lause, len(firmad), seotud


def aja_jaotis(A, voog, tulevad, tana, vaated, numbrilause):
    """„Mis muutus ja mis tuleb“ (Kadri 28.11.2026: ajajoon jääb, aga peab edasi andma midagi olulist). Iga liik on
    oma rida ja rea kõrval on lause, mida see tähendab. Koondamisteate ringi suurus on töökohtade arv ja täidetud ring
    tähendab seost tehisaruga; see on vaate ainus fookus. voog: [(iso, liik, silt, tekst html, url)] (uuemad ees)."""
    d = lambda iso: datetime.date.fromisoformat(iso[:10])  # noqa: E731
    t0 = tana - datetime.timedelta(days=AJA_PAEVI)
    tulevad = tulevad[:3]
    paevi_ette = max(30, (d(tulevad[-1][0]) - tana).days) if tulevad else 30
    X = lambda dd: _x(dd, tana, t0, paevi_ette)  # noqa: E731
    hiljuti = [r for r in voog if t0 <= d(r[0]) <= tana]

    k_tapid, k_lause, k_n, k_seos = koondamiste_rida(A, tana, t0)
    yk = _paiguta([(X(t[0]), t[1]) for t in k_tapid], 72)
    k_html = "".join(
        f'<span class="aj-p k{" s" if seos else ""}{"" if arv else " ta"}" style="left:{X(dd):.2f}%;top:{y:.0f}px;'
        f'width:{dm:.0f}px;height:{dm:.0f}px" title="{e(kir)}"></span>'
        for (dd, dm, seos, arv, kir), y in zip(k_tapid, yk))

    numbrid = [r for r in hiljuti if r[1] == "uus number"]
    n_html = "".join(f'<span class="aj-p n" style="left:{X(d(r[0])):.2f}%;top:16px" title="{kp(r[0])}: {e(re.sub("<[^>]+>", "", r[3]))}"></span>'
                     for r in numbrid)

    V = [v for v in A["vaited"] if v["kuupaev"] and t0 <= d(v["kuupaev"]) <= tana]
    vr = [_raskus(v) for v in V]
    yv = _paiguta([(X(d(v["kuupaev"])), 12) for v in V], 40)
    v_html = "".join(f'<span class="aj-p v r{_raskus(v)}" style="left:{X(d(v["kuupaev"])):.2f}%;top:{y:.0f}px" '
                     f'title="{kp(v["kuupaev"])}: {e(v["valjaanne"])}: {e(v["vaide"])} ({e(RASKUS[_raskus(v)][0].lower())})"></span>'
                     for v, y in zip(V, yv))
    if V:
        jaotus = [f"{sonaga(vr.count(r))} {RASKUS[r][0].lower()}" for r in (0, 1, 2) if vr.count(r)]
        v_lause = (f'{sonaga(len(V)).capitalize()} meedias levinud {"väide" if len(V) == 1 else "väidet"} on allikaga võrreldud: '
                   f'{", ".join(jaotus)}. {link(vaated, "kas-tosi", "Mida allikas tegelikult ütleb →")}')
    else:
        v_lause = f'Kahe kuu jooksul uusi kontrollitud väiteid pole. {link(vaated, "kas-tosi", "Kõik väited →")}'

    t_html = "".join(f'<span class="aj-p t{k}" style="left:{X(d(iso)):.2f}%;top:16px" title="{kp(iso)}: {e(t)}"></span>'
                     for iso, t, k, _ in tulevad)
    t_li = "".join(f'<li><time datetime="{iso}">{kp(iso)}</time> <span>{e(t if len(t) <= 80 else t[:77].rsplit(" ", 1)[0] + "…")}{f" <small>Puudutab: {e(kd)}</small>" if kd else ""}</span></li>'
                   for iso, t, k, kd in tulevad)

    keskel = 100 - TULEVIK_OSA
    kuud = [datetime.date(y, m, 1) for y, m in sorted({(x.year, x.month) for x in (t0 + datetime.timedelta(days=i) for i in range(AJA_PAEVI + 1))})]
    telg = [f'<span style="left:{X(m):.2f}%">{KUUD[m.month - 1]}</span>' for m in kuud if m > t0 and X(m) < keskel - 8]
    telg.append(f'<span class="tt" style="left:{keskel}%">täna {kp(tana.isoformat())}</span>')
    tana_j = f'<i class="aj-tana" style="left:{keskel}%"></i>'

    def rida(nimi, lause, tapid, klass=""):
        return (f'<div class="aj-r{klass}"><div class="aj-t"><h3>{nimi}</h3><p>{lause}</p></div>'
                f'<div class="aj-rada" aria-hidden="true">{tana_j}{tapid}</div></div>')

    loend = koondamised_uheks([r for r in voog if 0 <= (tana - d(r[0])).days <= AJA_PAEVI])
    li1 = "".join(f'<li><span class="tv-lg {VOO_KLASS.get(r[1], "v")}"></span><time datetime="{r[0][:10]}">{kp(r[0])}</time>'
                  f'<span>{f"<a href={chr(34)}{e(r[4])}{chr(34)}>{r[3]}</a>" if r[4] else r[3]}</span></li>' for r in loend)
    seos_l = f"seos tehisaruga on {ALALEYTLEV.get(k_seos, str(k_seos))}" if k_seos else "ühelgi pole seost tehisaruga"
    pealkiri = (f'{ARVSONAD.get(k_n, str(k_n)).capitalize()} ettevõtet teatas kahe kuuga koondamisest, {seos_l}'
                if k_n else f"{len(hiljuti)} kannet kahe kuuga")
    return f"""
<section class="pn sp12 tv" id="muutus" aria-labelledby="h-muutus">
  <div class="pn-h"><h2 id="h-muutus"><span class="kys">Mis muutus ja mis tuleb?</span> <b>{pealkiri}</b></h2></div>
  <p class="ps aj-juhis">Iga rida on üks muutuse liik viimase {AJA_PAEVI} päeva jooksul; paremal on tulevad tähtajad. Koondamise ring on seda suurem, mida rohkem töökohti kaob. <b class="aj-sig">Täidetud ring</b> tähendab seost tehisaruga: ettevõte nimetab tehisaru põhjusena või kaotatud ametid on tehisarule kõrgelt avatud. Seos ei ole tõend, et tehisaru oli põhjus.</p>
  <div class="aj">
    <div class="aj-r aj-telg" aria-hidden="true"><div></div><div class="aj-rada">{"".join(telg)}</div></div>
    {rida("Koondamised", k_lause + ' <a href="too-minu-amet.html">Kui avatud on sinu amet? →</a>', k_html, " aj-k")}
    {rida("Uued numbrid", numbrilause, n_html)}
    {rida("Väited meedias", v_lause, v_html)}
    {rida("Tulevad tähtajad", f'<ul class="aj-tl">{t_li}</ul>' if t_li else "Tulevaid tähtaegu pole.", t_html)}
  </div>
  <details class="aj-loend"><summary>Kõik {len(hiljuti)} kannet loendina</summary><ul>{li1 or "<li>Kandeid pole.</li>"}</ul></details>
  <p class="allikas">Koondamisteated on uudistest kogutud, nimekiri pole täielik; ametite avatus: ILO 2025. Kogu loend: {link(vaated, "kas-tosi", "Usaldus › Värskus", "muutused")}. Tähtajad: {link(vaated, "reeglid", "Reeglid ja otsused", "tahtajad")}. Uudised: {link(vaated, "uudised", "Uudised")}.</p>
</section>"""