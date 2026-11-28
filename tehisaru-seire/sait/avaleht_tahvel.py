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
from abi import ARVSONAD, link, sonaga
from andmekiht import EL, AndmeViga
from komponendid import KUUD, e, kp, pr, riik
from lehed_usaldus import RASKUS, _raskus

VARSKE_PAEVI = 92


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
    # Läbivaatus 28.11.2026 (B7): sisekoode (C5, C6) lugejale ei näidata
    lk = (f'<small>{link(vaated, "kas-tosi", "allikad annavad eri numbri" if len(ll) == 1 else f"{len(ll)} kohas annavad allikad eri numbri", "lahknevused")}, põhjus selgitamata</small>'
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
         _muutus(ein["vaartus"] - ein25["vaartus"], f"{'+' if ein['vaartus'] >= ein25['vaartus'] else '−'}{pr(abs(ein['vaartus'] - ein25['vaartus']))} p aastaga", "Statistikaamet võrdleb ise"),
         f'<b>{J_in["koht"]}.</b> <small>{J_in["n"]}st · {J_in["y"]}</small>{ribarida(J_in)}', (f'{J_in["koht"]}.', f'{J_in["n"]}st'),
         _vaited(vt["inimesed"], vaated, lahk["inimesed"]),
         menuu("inimesed", f'digioskused {pr(ds["vaartus"])}% → ELi siht {pr(float(siht_ds["siht"]), 0)}% ({siht_ds["aasta"]})', "digi")
         + osariba(ds["vaartus"], 100, float(siht_ds["siht"]), ds_el["vaartus"], silt=f"Digioskused {pr(ds['vaartus'])}%, EL {pr(ds_el['vaartus'])}%, siht {pr(float(siht_ds['siht']), 0)}%"),
         tabeli_uuendus(ein)),
        ("ettevotted", "Ettevõtted", "kasutus", f"{pr(eeb['vaartus'])}%", f"kasutab tehisaru · {eeb['aasta']}",
         kulujoon([(eb_ts["EE"], "f"), (eb_ts[EL], "r")], 0, max(v for s in eb_ts.values() for _, v in s) * 1.1,
                  f"Eurostat {eb_ts['EE'][0][0]}–{eb_ts['EE'][-1][0]}: Eesti {pr(eb_ts['EE'][0][1])}% → {pr(eb_ts['EE'][-1][1])}%, EL {pr(eb_ts[EL][-1][1])}%"),
         f"Eurostat {eb_ts['EE'][0][0]}–{eb_ts['EE'][-1][0]}, ┄ EL",
         _muutus(None, f"{eeb['aasta'] - 1}. aastaga ei võrrelda", "uus tegevusalade klassifikaator (EMTAK 2025)"),
         f'<b>{J_eb["koht"]}.</b> <small>{J_eb["n"]}st · {J_eb["y"]}</small>{ribarida(J_eb)}', (f'{J_eb["koht"]}.', f'{J_eb["n"]}st'),
         _vaited(vt["ettevotted"], vaated, lahk["ettevotted"]),
         menuu("ettevotted", f'{pr(eeb["vaartus"])}% → siht {pr(float(siht_ee["siht"]), 0)}% ({siht_ee["aasta"]})', "kasutus")
         + osariba(eeb["vaartus"], 100, float(siht_ee["siht"]), silt=f"Ettevõtted {pr(eeb['vaartus'])}%, siht {pr(float(siht_ee['siht']), 0)}%"),
         tabeli_uuendus(eeb)),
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
  <div class="pn-h"><h2 id="h-teemad"><span class="kys">Mis on iga teema seis?</span> <b>Tehisaru kasutuselt on Eesti ELis inimeste seas {J_in["koht"]}.{viik(J_in)} ja ettevõtete seas {J_eb["koht"]}.{viik(J_eb)}</b> ¦ {ARVSONAD[len(R)].capitalize()} teemat, igaüks ühel real ({J_in["y"]}. aasta Eurostati järjestus)</h2></div>
  <p class="ps">Teema nimi viib teema lehele. Iga rida on oma skaalal. <span class="tv-lg ee"></span> Eesti, <span class="tv-lg eu"></span> ELi keskmine, <span class="tv-lg siht"></span> siht. Koht ELis on uusima Eurostati aasta kohta.</p>
  <div class="tbl tv-laud"><table><caption class="peidus">Teemade seis</caption>
  <thead><tr><th scope="col">Teema</th><th scope="col">Praegu<small>mõõdetud</small></th><th scope="col">Kulg</th><th scope="col">Muutus</th><th scope="col">Koht ELis</th><th scope="col">Väited<small>meedias, kontrollitud</small></th><th scope="col">Siht ja reeglid<small>eesmärk, mitte tulemus</small></th><th scope="col">Värskus</th></tr></thead>
  <tbody>{"".join(laud)}</tbody></table></div>
  <div class="tv-tel"><div class="tv-pea" aria-hidden="true"><span>Teema</span><span>Praegu</span><span>Kulg</span><span>Koht</span></div>{"".join(tel)}</div>
  <p class="ps tv-riik"><b>Riik ja Eesti:</b> {"; ".join(f'{menuu(tid, nimi)} {e(arv)} {e(sel)}' for tid, nimi, _a, arv, sel, *_r in riik_r)}.</p>
  <p class="allikas">Värske: allikas on avaldatud kuni {VARSKE_PAEVI} päeva enne uusimat allikat ({kp(viimane)}). Iga numbri allikas on teema lehel numbri juures.</p>
</section>"""
    return sec, R


# ---------------------------------------------------------------- ajajoon

INGLISE = re.compile(r"\b(the|and|approves|of|to|for|with|bans)\b", re.I)


def _eesti_pealkiri(r):
    """Avaleht on eesti keeles (28.11.2026: tähtaeg oli „European Parliament approves …“). Ingliskeelse uudise asemel
    võetakse kokkuvõtte (arv_tekst) esimene lause ilma sulgudeta."""
    p = r["pealkiri"]
    if not INGLISE.search(p) or not r.get("arv_tekst"):
        return p
    return re.sub(r"\s*\([^)]*\)", "", r["arv_tekst"]).split(":")[0].split(";")[0].strip()


def tulevad_tahtajad(A, tana):
    """ELi tehisaru määruse tähtajad (otsused) ja Eesti tehisaru tähtajad (uudised, teema riik), tänasest edasi.
    Neljas väli ütleb, keda tähtaeg puudutab (Kadri 28.11.2026: lugeja peab aru saama, mida infoga peale hakata).
    Viies väli on kuupäev nii täpselt, kui allikas annab: kuu täpsusega tähtaeg kuvatakse kuuna, mitte kuu 1. päevana.
    Uudistest tulevad ainult Eesti asutuste tehisaru tähtajad: ELi reeglid on otsuste failis ja uudis, mis neid kordab,
    näitaks sama reeglit teist korda teise kuupäevaga (läbivaatus 28.11.2026, leid A1). Teised riigi tähtajad
    (näiteks digikukkur) on lehel Riik ja Eesti, mitte tehisaru ajajoonel."""
    iso = tana.isoformat()
    el = [(o["kuupaev"] if len(o["kuupaev"]) == 10 else o["kuupaev"] + "-01", o["nimi"], "el", o.get("kelle_jaoks", ""), o["kuupaev"])
          for o in A["otsused"]]
    ee = [(r["tahtaeg"], _eesti_pealkiri(r), "ee", r.get("asutus", ""), r["tahtaeg"]) for r in A.get("uudised", [])
          if r.get("teema") == "riik" and r.get("tahtaeg") and r.get("valdkond") == "tehisaru"
          and not str(r.get("asutus", "")).startswith("Euroopa")]
    return sorted(x for x in el + ee if x[0] > iso or (len(x[4]) == 7 and x[4] >= iso[:7]))


VIIK_P = 0.5  # protsendipunkti; Eurostat ei avalda riikide usalduspiire, nii et lähedased kohad on sisuliselt viik


def viik(J):
    """Läbivaatus 28.11.2026 (B1): Eesti 46,6, Malta 46,5, Soome 46,3 – koht ei ütle rohkem kui andmed. Kui naaberkoha
    vahe on alla VIIK_P, öeldakse seda kohe koha järel."""
    jrj = sorted(J["v"].values(), reverse=True)
    i = J["koht"] - 1
    naabrid = [jrj[j] for j in (i - 1, i + 1) if 0 <= j < len(jrj)]
    return " (naabritega peaaegu võrdne)" if any(abs(J["ee"] - v) < VIIK_P for v in naabrid) else ""


def tabeli_uuendus(r):
    """Värskuse kuupäev = päev, mil allikas tabelit viimati muutis, nagu avalehe allikate loendis (läbivaatus 28.11.2026,
    leid A12: Ettevõtete rida näitas esmast avaldamist 16.09, loend hilisemat uuendust 21.10)."""
    from lehed_ulevaade import tabelite_uuendused
    allikas, tabel = r["allikas"].split(",")[0].strip(), r["allikas"].split()[-1]
    return max(r["avaldatud"] or "", tabelite_uuendused().get((allikas, tabel), ""))


OMASTAV = {1: "ühe", 2: "kahe", 3: "kolme", 4: "nelja", 5: "viie", 6: "kuue", 7: "seitsme", 8: "kaheksa", 9: "üheksa", 10: "kümne"}
AJA_PAEVI = 60  # ajajoone mineviku osa; pealkiri ja ridade laused räägivad samast ajast
SEOTUD_ROLL = ("otsene", "osaline")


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
                     + ("; osa kaotatud ametitest tehisarule kõrgelt avatud" if tase == "kõrge" else ""))
        tapid.append((datetime.date.fromisoformat(j["kuupaev"][:10]), None, seos, arv, kirjeldus, firma))
    avatud = [f for f in avatud if f not in nimetab]
    firmad = list(dict.fromkeys(f for j in jj for f in j["ettevote"].split("; ")))
    seotud = len(nimetab) + len(avatud)
    if not firmad:
        lause = "Kahe kuu jooksul uusi koondamisteateid pole."
    else:
        osad = []
        if nimetab:
            osad.append(f'põhjusena {"nimetab" if len(nimetab) == 1 else "nimetavad"} tehisaru <b class="aj-sig">{_nimed(nimetab)}</b>')
        if avatud:
            osad.append(f'osa kaotatud ametitest on tehisarule kõrgelt avatud ettevõtetes <b class="aj-sig">{_nimed(avatud)}</b>')
        lause = (f'{ARVSONAD.get(len(firmad), str(len(firmad))).capitalize()} ettevõtet teatas koondamisest. '
                 + (("; ".join(osad) + ".")[0].upper() + ("; ".join(osad) + ".")[1:] if osad
                    else "Ükski ei nimeta tehisaru põhjusena ega kaota tehisarule kõrgelt avatud ameteid."))
    return tapid, lause, len(firmad), (len(nimetab), len(avatud))


def ajajoone_svg(k_tapid, numbrid, vaited, tulevad, tana, w=900, h=96, paevi_tagasi=60, paevi_ette=400):
    """Väike ajajoon (Kadri 28.11.2026: „eelmine visuaal … oli kitsam ja väiksem ja mahtus ilusti vaatesse“): mineviku
    kanded vasakul, tulevad tähtajad paremal, täna vahel, sama päeva täpid virnas. Kuju on sama mis enne; muutus on
    ainult tähenduses: täidetud sinine täpp = koondamine, millel on seos tehisaruga (vaate ainus fookus), tühi ring =
    koondamine ilma seoseta, hall = uus number, punane/kollane = väide, mis ütleb rohkem kui allikas."""
    t0 = tana - datetime.timedelta(days=paevi_tagasi)
    keskel = w * 0.42

    def X(dd):
        if dd <= tana:
            return 10 + (dd - t0).days / paevi_tagasi * (keskel - 10)
        return keskel + min(paevi_ette, (dd - tana).days) / paevi_ette * (w - keskel - 14)
    out = [f'<line class="tv-aax" x1="8" x2="{w - 8}" y1="56" y2="56"/>',
           f'<line class="tv-tana" x1="{keskel:.1f}" x2="{keskel:.1f}" y1="22" y2="84"/>',
           f'<text class="tv-tt" x="{keskel:.1f}" y="14" text-anchor="middle">täna {kp(tana.isoformat())}</text>',
           f'<text class="tv-at" x="10" y="88">{kp(t0.isoformat())}</text>']
    kanded = ([(t[0], "tv-ks" if t[2] else "tv-ko" + ("" if t[3] else " ta"), t[4]) for t in k_tapid]
              + [(dd, "tv-anr", f"{kp(dd.isoformat())}: {tekst}") for dd, tekst in numbrid]
              + [(dd, f"tv-v{r}", f"{kp(dd.isoformat())}: {tekst}") for dd, r, tekst in vaited])
    virn = {}
    for dd, klass, tekst in sorted(kanded, key=lambda k: (k[0], k[1] != "tv-ks")):
        if dd < t0 or dd > tana:
            continue
        k = virn[round(X(dd) / 12)] = virn.get(round(X(dd) / 12), -1) + 1
        out.append(f'<circle class="{klass}" cx="{X(dd):.1f}" cy="{56 - min(k, 2) * 12}" r="5"><title>{e(tekst)}</title></circle>')
    viimane_x = 0
    for iso, tekst, k, *_ in tulevad:
        x = X(datetime.date.fromisoformat(iso))
        out.append(f'<rect class="tv-a{k}" x="{x - 4:.1f}" y="52" width="8" height="8" transform="rotate(45 {x:.1f} 56)"><title>{kp(iso)}: {e(tekst)}</title></rect>')
        if x - keskel > 44 and x - viimane_x > 70:
            out.append(f'<text class="tv-at" x="{min(x, w - 40):.1f}" y="80" text-anchor="middle">{kp(iso)}</text>')
            viimane_x = x
    return (f'<svg class="tv-aeg" viewBox="0 0 {w} {h}" width="100%" role="img" '
            f'aria-label="Viimase {paevi_tagasi} päeva muutused ja tulevad tähtajad; sama info on all loendis">{"".join(out)}</svg>')


def aja_jaotis(A, voog, tulevad, tana, vaated, numbrilause):
    """„Mis muutus ja mis tuleb“ (Kadri 28.11.2026). Kompaktne ajajoon nagu algul, aga märgid ütlevad midagi:
    koondamise ring on töökohtade arvu järgi ja täidetud ring tähendab seost tehisaruga. Joone all kaks veergu.
    Kadri valis 28.11.2026 variandi A (all laused); joon ise on endisel kujul tagasi väike (Kadri: „eelmine visuaal mahtus ilusti vaatesse“).
    voog: [(iso, liik, silt, tekst html, url)] (uuemad ees)."""
    d = lambda iso: datetime.date.fromisoformat(iso[:10])  # noqa: E731
    t0 = tana - datetime.timedelta(days=AJA_PAEVI)
    hiljuti = [r for r in voog if t0 <= d(r[0]) <= tana]
    k_tapid, k_lause, k_n, k_seos = koondamiste_rida(A, tana, t0)
    numbrid = [(d(r[0]), re.sub("<[^>]+>", "", r[3])) for r in hiljuti if r[1] == "uus number"]
    V = [v for v in A["vaited"] if v["kuupaev"] and t0 <= d(v["kuupaev"]) <= tana]
    vaited = [(d(v["kuupaev"]), _raskus(v), f'{v["valjaanne"]}: {v["vaide"]} ({RASKUS[_raskus(v)][0].lower()})') for v in V]
    vr = [_raskus(v) for v in V]
    if V:
        jaotus = [f"{sonaga(vr.count(r))} {RASKUS[r][0].lower()}" for r in (0, 1, 2) if vr.count(r)]
        v_lause = (f'Kahe kuuga on allikaga võrreldud {sonaga(len(V))} meedias levinud {"väide" if len(V) == 1 else "väidet"}: '
                   f'{", ".join(jaotus)}. {link(vaated, "kas-tosi", "Mida allikas tegelikult ütleb →")}')
    else:
        v_lause = f'Kahe kuu jooksul uusi kontrollitud väiteid pole. {link(vaated, "kas-tosi", "Kõik väited →")}'
    svg = ajajoone_svg(k_tapid, numbrid, vaited, tulevad, tana, paevi_tagasi=AJA_PAEVI)

    legend = ('<p class="ps tv-lgd"><span class="tv-lg ks"></span> koondamine: põhjusena nimetatud tehisaru või osa kaotatud ametitest tehisarule kõrgelt avatud · <span class="tv-lg ko"></span> koondamine, kumbagi pole · '
              '<span class="tv-lg nr"></span> uus number · <span class="tv-lg v0"></span><span class="tv-lg v1"></span> väide, mis ütleb rohkem kui allikas · '
              '<span class="tv-lg tel"></span><span class="tv-lg tee"></span> tähtaeg (EL, Eesti)</p>')
    li1 = "".join(f'<li class="tv-lause"><b>{n}</b><span>{t}</span></li>' for n, t in (
        ("Koondamised", k_lause + ' <a href="too.html#koondamised">Kõik teated</a> · <a href="too-minu-amet.html">Kui avatud on sinu amet? →</a>'),
        ("Numbrid", numbrilause), ("Väited", v_lause)))
    li2 = "".join(f'<li><span class="tv-lg t{k}"></span><time datetime="{naita}">{kp(naita)}</time>'
                  f'<span>{e(t if len(t) <= 80 else t[:77].rsplit(" ", 1)[0] + "…")}{f" <small>Puudutab: {e(kd)}</small>" if kd else ""}</span></li>'
                  for iso, t, k, kd, naita in tulevad[:3])
    # Läbivaatus 28.11.2026, otsus O2: „seos tehisaruga“ pani lugeja arvama, et põhjus on tehisaru (Eesti Energia juht
    # ütles, et ei ole). Pealkiri hoiab kaks asja lahus: mida ettevõte ise ütleb ja kui avatud on kaotatud ametid.
    n_nim, n_av = k_seos
    osad = []
    if n_nim:
        osad.append(f'{ARVSONAD.get(n_nim, str(n_nim))} nimetab põhjusena tehisaru')
    if n_av:
        osad.append(f'{sonaga(n_av, "alaleytlev")} on osa kaotatud ametitest tehisarule kõrgelt avatud')
    pealkiri = (f'{ARVSONAD.get(k_n, str(k_n)).capitalize()} ettevõtet teatas kahe kuuga koondamisest'
                + (f' ¦ {", ".join(osad)[0].upper()}{", ".join(osad)[1:]}' if osad else " ¦ Ükski ei nimeta põhjusena tehisaru")
                if k_n else f"{len(hiljuti)} kannet kahe kuuga")
    return f"""
<section class="pn sp12 tv" id="muutus" aria-labelledby="h-muutus">
  <div class="pn-h"><h2 id="h-muutus"><span class="kys">Mis muutus ja mis tuleb?</span> <b>{pealkiri}</b></h2></div>
  {legend}
  <div class="tv-aeg-lai">{svg}</div>
  <div class="tv-loendid"><div><h3>Mis muutus ({AJA_PAEVI} päeva)</h3><ul>{li1}</ul></div>
  <div><h3>Mis tuleb</h3><ul>{li2 or "<li>Tulevaid tähtaegu pole.</li>"}</ul></div></div>
  <p class="allikas">Täidetud ring: ettevõte nimetab põhjusena tehisaru või osa kaotatud ametitest on tehisarule kõrgelt avatud (ILO 2025, kaotatud ametite kõrgeim aste). Avatud ametid ei tõenda, et tehisaru oli põhjus. Koondamisteated on uudistest kogutud, nimekiri pole täielik. Kogu loend: {link(vaated, "kas-tosi", "Usaldus › Värskus", "muutused")}. Tähtajad: {link(vaated, "reeglid", "Reeglid ja otsused", "tahtajad")}.</p>
</section>"""