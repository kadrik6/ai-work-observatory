"""Avaleht viie vastusena (Kadri 28.11.2026 „Olgu, proovime seda teed, jätka.“; esmakülastaja teekonnad
https://claude.ai/artifact/EKPwXWRyzGfJz9YxjhGCva, otsused T1–T5).

Lugeja küsib viit asja ja avaleht vastab samas järjekorras:
1. Mis praegu toimub? (pealkiri ja kolm numbrit koos võrdlusega, metoodika klõpsu taga)
2. Mis sind puudutab? (ameti otsing otse avalehel; tulemus avaneb Minu ameti lehel)
3. Mis viimati juhtus? (viis tähtsamat sündmust kahe nädalaga, sõnadega, mitte täppidena)
4. Mis tuleb? (kolm järgmist tähtaega, link reeglitele)
5. Kuidas siia jõudsime? (verstapostid 2021–2026, ainult kataloogi ja otsuste faili kontrollitud faktid)
"""
import datetime
import json
import re
import sys

import andmekiht as andmed
from abi import link
from andmekiht import AndmeViga
from komponendid import e, kp, pr

# ---------------------------------------------------------------- 1. Täna: kolm numbrit


def numbririda(numbrid):
    """[(silt, number, ühik ja periood, võrdlus, allikas html)] → kolm kõrvuti numbrit. Number ei ole kunagi üksi:
    juures on periood ja aasta varasem väärtus (andmedisain: suur number ilma võrdluseta on AI slop)."""
    li = "".join(f'<li><span class="tn-s">{e(s)}</span><b class="tn-n">{n}</b><span class="tn-p">{e(p)}</span>'
                 f'<span class="tn-v">{v}</span><small>{a_}</small></li>' for s, n, p, v, a_ in numbrid)
    return f'<ul class="tn-rida" aria-label="Kolm peamist numbrit">{li}</ul>'


# ---------------------------------------------------------------- 2. Mis sind puudutab: ameti otsing


def ameti_otsing():
    """Otsingukast avalehel (T1, „Mis sind puudutab?“). Andmed on samad, mis Minu ameti lehel (kood ja nimi), et tulemus
    avaneks Minu ameti lehel aadressiga #amet-XXXX. Ilma JavaScriptita jääb nähtavale tavaline link."""
    from minu_amet import ametid
    am = sorted(ametid(), key=lambda a: -a["fte"])
    if len(am) < 100:
        raise AndmeViga(f"Ameti otsingus on ainult {len(am)} ametit; Minu ameti andmed on puudu")
    andm = json.dumps([[a["kood"], a["nimi"]] for a in am], ensure_ascii=False, separators=(",", ":"))
    return f"""
<section class="pn sp12 ao" id="puudutab" aria-labelledby="h-puudutab">
  <div class="pn-h"><h2 id="h-puudutab"><span class="kys">Mis sind puudutab?</span> <b>Vaata oma ametit</b> ¦ näed, kui suure osa ameti ülesannetest saab generatiivne tehisaru ära teha (ILO hinnang) ja kas Eestis on selliseid töökohti koondatud</h2></div>
  <div class="ao-otsi" hidden>
    <label for="ao-sisend">Sinu amet</label>
    <input id="ao-sisend" type="search" autocomplete="off" placeholder="nt raamatupidaja, õpetaja, programmeerija" aria-controls="ao-tulemused" aria-describedby="ao-abi">
    <p id="ao-abi" class="ps">Kirjuta vähemalt kolm tähte ja vali amet. Loendis on {len(am)} ametit Statistikaameti andmetest.</p>
    <ul id="ao-tulemused" class="ao-tul" aria-live="polite"></ul>
  </div>
  <p class="ao-link"><a href="too-minu-amet.html">Kõik ametid ja ametirühmad →</a></p>
  <script type="application/json" id="ao-andmed">{andm}</script>
</section>"""


# ---------------------------------------------------------------- 3. Mis viimati juhtus

VIIMATI_PAEVI = 14
VIIMATI_N = 5
RUHMA_PIIR = 2  # Kadri 11.11.2026: koondamised olid liiga suure fookuse all; ükski rühm ei võta üle kahe koha
RUHMAD = ("number", "töö", "riik", "maailm")
RUHMA_NIMI = {"number": "Uus number", "töö": "Töö", "riik": "Riik", "maailm": "Maailm"}
AMETLIK = ("Statistikaamet", "Eurostat", "Töötukassa", "Danmarks Statistik", "SSB", "OECD")


def _sonad(t):
    return {w for w in re.findall(r"\w+", t.lower()) if len(w) >= 6}


def _rühm(r):
    if r.get("teema") == "uuring" and any(a_ in (r.get("allikas") or "") for a_ in AMETLIK):
        return "number"
    if r.get("piirkond") != "EE":
        return "maailm"
    return "töö" if r.get("teema") in ("koondamine", "ai_too") else "riik"


def viimati(A, tana, paevi=VIIMATI_PAEVI):
    """Viis tähtsamat sündmust (T1, otsus T2: täpitelg asendub sõnadega). Kandidaadid on suured uudised ja seire enda
    uued numbrid viimase {paevi} päeva jooksul. Valik on kindel, mitte maitse järgi:
      1) rühmad järjekorras uus ametlik number, Eesti töö, Eesti riik, maailm; igast rühmast kuni RUHMA_PIIR;
      2) töö rühmas suurem koondamine Eestis enne (arv koondamiste failist), riigi rühmas tehisaru teema enne,
         muidu uuem enne;
      3) sama lugu (kaks teadet sama firma või kattuvate sõnadega) on üks kord, uuem jääb.
    Näidatakse ajajärjekorras, uuem üleval (sisuloogika 12: sündmused ajajärjekorras).
    Tagastab [(iso, rühm, lause, allikas, url, märkus)]."""
    from avaleht_tahvel import _eesti_pealkiri
    from lehed_ulevaade import koondamise_arv
    t0 = (tana - datetime.timedelta(days=paevi)).isoformat()
    tana_i = tana.isoformat()
    juht = {}
    for j in (A.get("koondamised") or {}).get("juhtumid", []):
        for f in j["ettevote"].split("; "):
            if f not in juht or j["kuupaev"] > juht[f]["kuupaev"]:
                juht[f] = j
    kand = []
    for r in A.get("uudised", []):
        if not r.get("suur") or not t0 <= r["kuupaev"][:10] <= tana_i or r.get("liik") == "eksitav":
            continue
        g = _rühm(r)
        firmad = [f for f in (r.get("ettevote") or "").split("; ") if f]
        arv = max([juht[f].get("arv_eestis") or juht[f].get("arv_ulem") or 0 for f in firmad if f in juht] or [0])
        markus = ""
        lause = _eesti_pealkiri(r)
        if not lause:  # Kadri 6.12.2026: lauselõiku ega ingliskeelset pealkirja lühiloendisse ei panda
            print(f"HOIATUS: suurel uudisel puudub eestikeelne pealkiri (pealkiri_et): {r['kuupaev']} {r['pealkiri'][:60]}",
                  file=sys.stderr)
            continue
        lause = lause.rstrip(".")
        if g == "töö" and firmad and firmad[0] in juht:
            j = juht[firmad[0]]
            # Ring 10: seire hinnangut põhjuse kohta („tehisaru on põhjus“) ei näidata (Kadri 2.12.2026 00:54)
            markus = f"Eestis {koondamise_arv(j)}" if koondamise_arv(j) != "arv pole teada" and koondamise_arv(j) not in lause else ""
        jrk = (-arv if g == "töö" else 0, 0 if r.get("valdkond") == "tehisaru" else 1, "".join(chr(255 - ord(c)) for c in r["kuupaev"]))
        kand.append({"iso": r["kuupaev"][:10], "g": g, "lause": lause, "allikas": r.get("allikas", ""),
                     "url": r.get("url", ""), "markus": markus, "firmad": set(firmad), "jrk": jrk})
    for s in A.get("sundmused", []):  # seire enda uued numbrid (allikas avaldas uue aasta)
        if s["liik"] == "allikas" and t0 <= s["kuupaev"] <= tana_i:
            lause = re.split(r"(?<=[.!?])\s", s["tekst"])[0].rstrip(".")
            kand.append({"iso": s["kuupaev"], "g": "number", "lause": lause, "allikas": "seire", "url": s.get("url", ""),
                         "markus": "", "firmad": set(), "jrk": (0, 0, "".join(chr(255 - ord(c)) for c in s["kuupaev"]))})
    valitud = []
    for g in RUHMAD:
        n = 0
        for k in sorted((k for k in kand if k["g"] == g), key=lambda k: k["jrk"]):
            if n >= RUHMA_PIIR or len(valitud) >= VIIMATI_N:
                break
            sama = any((k["firmad"] & v["firmad"]) or len(_sonad(k["lause"]) & _sonad(v["lause"])) >= 2 for v in valitud)
            if not sama:
                valitud.append(k)
                n += 1
    valitud.sort(key=lambda k: k["iso"], reverse=True)
    return [(k["iso"], k["g"], k["lause"], k["allikas"], k["url"], k["markus"]) for k in valitud]


def viimati_loend(read):
    li = "".join(
        f'<li><time datetime="{iso}">{kp(iso)}</time><span class="vj-g">{RUHMA_NIMI[g]}</span>'
        f'<span>{e(lause)}.<small>{f"<a href={chr(34)}{e(url)}{chr(34)} rel={chr(34)}noopener{chr(34)}>{e(allikas)}</a>" if url else e(allikas)}'
        f'{f" · {e(m)}" if m else ""}</small></span></li>' for iso, g, lause, allikas, url, m in read)
    return f'<ol class="vj">{li}</ol>' if li else '<p class="ps">Kahe nädala jooksul suuri uudiseid ega uusi numbreid pole.</p>'


# ---------------------------------------------------------------- 5. Kuidas siia jõudsime

MINEVIK = {  # otsuste faili nimed on tuleviku vormis („jõustub“); möödunud tähtaeg saab mineviku lause
    "ai-maarus-joustub": "ELi tehisintellekti määrus jõustus",
    "ai-keelud-kirjaoskus": "Keelatud kasutusviisid ja tehisaru kirjaoskuse kohustus hakkasid kehtima",
    "ai-uldmudelid": "Hakkasid kehtima üldotstarbeliste mudelite (näiteks ChatGPT aluseks olevate) reeglid",
    "ai-omnibus": "Määruse lihtsustus (omnibuss) jõustus",
    "ai-uldkohaldamine": "Hakkasid kehtima määruse üldreeglid, sealhulgas läbipaistvusreeglid",
}
ALGUS = 2021


def ajalugu(A, tana):
    """Verstapostid aastate kaupa (otsus T3): kasutuse numbrid kataloogist ja ELi määruse möödunud tähtajad otsuste
    failist. Eurostati ja Statistikaameti numbrid on eraldi lausetes ega ole ühel teljel (võrreldavusklassid):
    ettevõtete 2026. aasta number on klassis „osaliselt“ ja seda öeldakse lauses."""
    from lehed_ulevaade import EB, IN
    V = [r for r in A["vaatlused"] if r["geo"] == "EE" and r["naitaja"] in (EB, IN) and r["aasta"] >= ALGUS]
    P = {}  # aasta → [(lause html, allikas)]

    def lisa(aasta, lause, allikas, iso=""):
        P.setdefault(aasta, []).append((iso or f"{aasta}-12-31", lause, allikas))
    eb_eu = sorted((r for r in V if r["naitaja"] == EB and r["allikas"].startswith("Eurostat")), key=lambda r: r["aasta"])
    if len(eb_eu) < 3:
        raise AndmeViga("Ajaloo plokk vajab ettevõtete tehisaru kasutust Eurostatist vähemalt kolmel aastal")
    for r in eb_eu:
        lisa(r["aasta"], f'Tehisaru kasutas <b>{pr(r["vaartus"])}% ettevõtetest</b> (vähemalt 10 töötajaga)', "Eurostat isoc_eb_ai")
    in_aeg = ""
    for r in V:
        if r["naitaja"] == IN:
            lisa(r["aasta"], f'Tehisaru kasutas <b>{pr(r["vaartus"])}% 16–74-aastastest</b>', r["allikas"].replace(", tabel", "").replace("Eurostat, ", "Eurostat "),
                 r["avaldatud"] if r["avaldatud"][:4] == str(r["aasta"]) else "")
            if not r["allikas"].startswith("Eurostat"):
                in_aeg = r["avaldatud"]
        elif r["naitaja"] == EB and not r["allikas"].startswith("Eurostat"):
            lisa(r["aasta"], f'Statistikaameti tabeli järgi kasutas tehisaru <b>{pr(r["vaartus"])}% ettevõtetest</b>; '
                 "Eurostati numbritega seda otse ei võrrelda", r["allikas"].replace(", tabel", ""),
                 r["avaldatud"] if r["avaldatud"][:4] == str(r["aasta"]) else "")
    eel, uus = andmed.tooalane_hoivatutest(A)
    lisa(int(uus["aasta"]), f'Tööl kasutas tehisaru <b>{pr(uus["vaartus"])}% hõivatutest</b>'
         + (f' (aasta varem {pr(eel["vaartus"])}%)' if eel else ""), "Statistikaamet IT71", in_aeg)
    for o in A["otsused"]:
        if len(o["kuupaev"]) == 10 and o["kuupaev"] <= tana.isoformat() and int(o["kuupaev"][:4]) >= ALGUS:
            lause = MINEVIK.get(o["id"], f'Kehtima hakkas: {o["nimi"][0].lower()}{o["nimi"][1:]}')
            lisa(int(o["kuupaev"][:4]), f'{kp(o["kuupaev"])} {e(lause)}', "ELi tehisintellekti määrus", o["kuupaev"])
    read = "".join(
        f'<li><b class="aj-a">{a_}</b><ul>' + "".join(f'<li>{t}<small>{e(s)}</small></li>' for _, t, s in sorted(P[a_])) + "</ul></li>"
        for a_ in sorted(P, reverse=True))
    esimene, viimane = eb_eu[0], eb_eu[-1]
    h2 = (f'<span class="kys">Kuidas siia jõudsime?</span> <b>Ettevõtete tehisaru kasutus kasvas {pr(esimene["vaartus"])}%-lt ({esimene["aasta"]}) '
          f'{pr(viimane["vaartus"])}%-le ({viimane["aasta"]})</b> ¦ ELi tehisintellekti määrus jõustus 2024. aastal ja selle reeglid hakkavad kehtima osade kaupa kuni 2028. aastani')
    return h2, f'<ol class="aj-l">{read}</ol>'


def ajaloo_jaotis(A, tana, vaated):
    h2, loend = ajalugu(A, tana)
    return f"""
<section class="pn sp12" id="ajalugu" aria-labelledby="h-ajalugu">
  <div class="pn-h"><h2 id="h-ajalugu">{h2}</h2></div>
  {loend}
  <p class="allikas">Numbrid on Eurostati ja Statistikaameti tabelitest, tähtajad ELi tehisintellekti määrusest. Uuem aasta on üleval. Eurostati ja Statistikaameti numbreid ei panda ühele teljele, kui need pole võrreldavad. {link(vaated, "kuidas", "Kuidas numbreid lugeda")} · {link(vaated, "reeglid", "Reeglid ja otsused")}</p>
</section>"""
