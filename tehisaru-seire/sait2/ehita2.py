"""Tehisaru seire, uue ülesehituse prototüüp (11.12.2026). Ei muuda praegust saiti ega selle väljundit.

Kes loeb: tehisarule avatud kontori- ja spetsialistiameti töötaja (arendajad kiireim alarühm), kes küsib, mis suunda võtta.
Mis küsimusele sait vastab: viis lugeja küsimust (Kas töö kaob? Kuidas töö muutub? Mida õppida? Mida see suudab?
Mida riik otsustab?) ja „mis muutus viimase 30 päeva jooksul“.
Põhiline: iga lehe vastuse lause ja number. Toetav: üks joonis alamküsimuse kohta. Valikuline: üksikasjad klõpsu taga.

Käivitus (kaustast tehisaru-seire):  python3 sait2/ehita2.py [VÄLJUND]   (vaikimisi valjund/sait2/)
Ainult Pythoni standardteek. Andmed tulevad praeguse saidi andmekihist (sait/andmekiht.lae); midagi ei laadita võrgust.
Ehitus kukub, kui suur number on väljaspool oma kodu, sisemine link ei vii olemasolevale lehele või ankrule,
h1 on üle 80 märgi või ilma numbrita, või lehel on autori nimi.
"""
import datetime
import re
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path

SIIN = Path(__file__).resolve().parent
SAIT = SIIN.parent / "sait"
sys.path.insert(0, str(SAIT))
sys.path.insert(0, str(SIIN))

import aadressid  # noqa: E402
import json  # noqa: E402
import kest as K  # noqa: E402  praeguse saidi kest: põhiaadress ja Verceli külastusloendur
import andmekiht  # noqa: E402
import lehed2 as L  # noqa: E402
import register  # noqa: E402
import toolaud as T  # noqa: E402
import voog as V  # noqa: E402
from komponendid import e, kp  # noqa: E402

VALJUND = SIIN.parent / "valjund" / "sait2"
NIMI = re.compile(r"Kadri(?!oru)|Kungla")


# Teemalüliti ikoonid: samad mis praegusel saidil (sait/kest.py). Hele = päike, tume = kuu.
TEEMA_IKOONID = ('<svg class="kuu" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/></svg>'
                 '<svg class="paike" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="4"/>'
                 '<path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/></svg>')
PILDID = ("avaleht.jpg", "avaleht-tume.jpg")  # praeguse saidi taustapildid (sait/pilt), repo neid juurde ei tule


class EhitusViga(Exception):
    pass


def kest(fail, title, sisu, tana, varske=False, laud=None, kirjeldus="", jsonld="", avalik=False):
    """Päis (viis küsimust + abilingid), sisu ja jalus. Otsingumootoritele avatud nagu päris sait (Kadri 21.11.2026);
    vercel.app aadressil jääb X-Robots-Tag noindex (vercel.json). avalik=False: ülal on prototüübi märge.
    laud = praeguse saidi lehe teema: töölaua leht kasutab praeguse saidi stiili ja skripti, päis on prototüübi oma."""
    def praegu(f):
        return f == fail or (f == "toolaud.html" and fail.startswith("laud-"))
    if laud:
        pea_lisa = ('<link rel="stylesheet" href="stiil.css">\n<link rel="stylesheet" href="paise.css">\n'
                    '<script src="sait.js"></script>')
        main_attr, html_attr = f'data-teema="{e(laud)}"', ' data-t="1"'
    else:
        pea_lisa = '<link rel="stylesheet" href="v2.css">\n<script src="v2.js"></script>'
        main_attr, html_attr = f'data-leht="{fail.removesuffix(".html")}"', ""
    kys = "".join(f'<li><a href="{f}"{" aria-current=page" if f == fail else ""}>{e(m)}</a></li>' for _, f, m, _ in L.KYSIMUSED)
    abi = "".join(f'<li><a href="{f}"{" aria-current=page" if praegu(f) else ""}>'
                  + e(m).replace(" ja allikad", '<span class="pikk"> ja allikad</span>')
                  + ('<span class="tapp" aria-label=", viimase 48 tunni uudiseid on"></span>' if varske and f == "uudised.html" else "")
                  + '</a></li>' for f, m in L.ABI)
    return f"""<!doctype html>
<html lang="et" data-seire-teema="soft"{html_attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(kirjeldus)}">
<link rel="canonical" href="{K.aadress(fail)}">
{jsonld}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600;700&amp;display=swap">
<link rel="stylesheet" href="tokenid.css">
<link rel="alternate" type="application/atom+xml" title="Tehisaru seire: uudised" href="uudised.xml">
{pea_lisa}
{K.ANALYYTIKA_JS}
</head>
<body>
<a class="skip" href="#sisu">Mine sisu juurde</a>
{"" if avalik else f'<div class="proto"><div class="wrap"><p>Prototüüp uuest ülesehitusest, andmed seisuga {kp(tana.isoformat())}. Päris sait on <a href="https://www.tehisaruseire.ee/">www.tehisaruseire.ee</a>.</p></div></div>'}
<header class="{"v2top" if laud else "top"}"><div class="wrap">
<a class="{"v2mark" if laud else "mark"}" href="index.html"{" aria-current=page" if fail == "index.html" else ""}>Tehisaru seire</a>
<nav class="kys-nav" aria-label="Küsimused"><ul>{kys}</ul></nav>
<nav class="abi-nav" aria-label="Abi"><ul>{abi}</ul></nav>
<button class="teema" type="button" aria-label="Teema" title="Teema">{TEEMA_IKOONID}</button>
</div></header>
<main id="sisu" class="wrap" {main_attr}>
{sisu}
</main>
<footer class="jalus"><div class="wrap">
<p>Tehisaru seire jälgib, kuidas tehisaru Eestis tööd muudab. Iga number on avalikust allikast koos lingi ja kuupäevaga; vt <a href="numbrid.html">Numbrid ja allikad</a>.</p>
<p>Ettekanded ja podcastid on uudiste lehel rühmas <a href="{L.KUULA_URL}">Kuula ja vaata</a>. Mis see sait on ja kuidas tagasisidet anda: <a href="saidist.html">Saidist</a>.</p>
</div></footer>
</body>
</html>
"""


KIRJELDUS = "Kuidas tehisaru Eestis tööd muudab: ametlik statistika, uuringud ja värsked märgid, iga number allika ja kuupäevaga."


def andmestikud(N, fail):
    """schema.org märgendid (kontrollnimekiri 13.12.2026: päris saidil olid need 5 lehel). Iga suur number on Dataset
    oma kodulehel; avalehel on WebSite ja DataCatalog, mis loetleb kõik. Tekst tuleb registrist, mitte käsitsi."""
    def ds(n):
        d = {"@type": "Dataset", "@id": f"{K.aadress(n.kodu)}#{n.ankur}", "url": f"{K.aadress(n.kodu)}#{n.ankur}",
             "name": n.mis, "description": f"{n.mis}: {n.tekst}, {n.periood}. Allikas: {n.allikas}; uueneb {n.sagedus}.",
             "isBasedOn": n.url, "creator": {"@type": "Organization", "name": re.split(r",| \(", n.allikas)[0].strip()},
             "temporalCoverage": n.periood, "inLanguage": "et", "isAccessibleForFree": True}
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", n.uuendatud):
            d["dateModified"] = n.uuendatud
        return d
    if fail == "index.html":
        o = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebSite", "name": "Tehisaru seire", "url": K.SAIDI_AADRESS, "inLanguage": "et", "description": KIRJELDUS},
            {"@type": "DataCatalog", "name": "Tehisaru seire numbrid", "url": K.aadress("numbrid.html"),
             "description": "Iga suur number ühes kohas koos allika, liigi ja kuupäevaga.", "dataset": [ds(n) for n in N.values()]}]}
    else:
        siin = [ds(n) for n in N.values() if n.kodu == fail]
        if not siin:
            return ""
        o = {"@context": "https://schema.org", "@graph": siin}
    t = json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    return '<script type="application/ld+json">' + t.replace("</", "<\\/") + "</script>"


def sisukaart(lehed):
    """Otsingumootorite sisukaart: kõik lehed põhiaadressiga, avaleht esimesena (nagu sait/ehita.sisukaart)."""
    read = "".join(f"<url><loc>{K.aadress(f)}</loc></url>\n" for f in sorted(lehed, key=lambda f: (f != "index.html", f)))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{read}</urlset>\n'


ROBOTS = f"User-agent: *\nAllow: /\nSitemap: {K.SAIDI_AADRESS}sitemap.xml\n"


def paise_css(v2):
    """Töölaua lehtede päis ja jalus: ainult need osad prototüübi stiilist, sisu stiil on praeguse saidi oma."""
    osad = re.split(r"\n(?=/\* )", re.sub(r"\A/\*.*?\*/\n", "", v2, flags=re.S))
    hoia = ("/* Prototüübi märge", "/* Päis", "/* Jalus", "/* Teemalüliti")
    valja = [o for o in osad if o.startswith(hoia)]
    muud = [r for o in osad if not o.startswith(hoia) for r in o.splitlines() if re.search(r"\.abi-nav|\.tapp|--uudis", r)]
    css = re.sub(r"/\*.*?\*/", "", "\n".join(valja + muud), flags=re.S)
    # Praeguse saidi stiilis on oma .top ja .mark (teine päis); töölaua lehel on prototüübi päisel teised nimed.
    return re.sub(r"\.top\b", ".v2top", re.sub(r"\.mark\b", ".v2mark", css))


class _Lingid(HTMLParser):
    def __init__(self):
        super().__init__()
        self.href, self.ids, self.nr, self.h1, self.src = [], set(), [], 0, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.href.append(a["href"])
        if tag in ("img", "script") and a.get("src"):
            self.src.append(a["src"])
        if a.get("data-nr"):
            self.nr.append(a["data-nr"])
        if tag == "h1":
            self.h1 += 1


def kontrolli(valjund, N):
    lehed = {}
    for f in sorted(valjund.glob("*.html")):
        p = _Lingid()
        p.feed(f.read_text(encoding="utf-8"))
        lehed[f.name] = p
    vead = []
    for nimi, p in lehed.items():
        if p.h1 != 1:
            vead.append(f"{nimi}: h1 on {p.h1} korda")
        for i in p.nr:
            if i not in N:
                vead.append(f"{nimi}: tundmatu number {i}")
            elif N[i].kodu != nimi:
                vead.append(f"{nimi}: number {i} on suurelt väljaspool oma kodu ({N[i].kodu})")
        for h in p.href:
            if re.match(r"^(https?:|mailto:)", h):
                continue
            fail, _, ankur = h.partition("#")
            fail = fail or nimi
            if not fail.endswith(".html"):  # andmefail või voog (uudised.xml): peab olemas olema
                if not (valjund / fail).exists():
                    vead.append(f"{nimi}: link olematule failile {h}")
            elif fail not in lehed:
                vead.append(f"{nimi}: link olematule lehele {h}")
            elif ankur and ankur not in lehed[fail].ids:
                vead.append(f"{nimi}: link olematule ankrule {h}")
        for src in p.src:
            if not re.match(r"^https?:", src) and not (valjund / src).exists():
                vead.append(f"{nimi}: pilt või skript puudub {src}")
    for vana, uus in aadressid.VANAD.items():  # vahetuse ümbersuunamised (aadressid.py): siht peab olemas olema
        fail, _, ankur = uus.partition("#")
        if vana in lehed:
            vead.append(f"Vana aadress {vana} on prototüübis oma leht; suunamine kirjutaks selle üle")
        elif fail not in lehed or (ankur and ankur not in lehed[fail].ids):
            vead.append(f"Vana aadress {vana} suunab olematule lehele või ankrule {uus}")
    for i, n in N.items():
        if n.kodu not in lehed:
            vead.append(f"Number {i}: kodu {n.kodu} puudub")
        elif i not in lehed[n.kodu].nr:
            vead.append(f"Number {i}: ei ole oma kodulehel {n.kodu}")
        elif n.ankur not in lehed[n.kodu].ids:
            vead.append(f"Number {i}: ankur {n.ankur} puudub lehel {n.kodu}")
    for f in valjund.rglob("*"):
        if f.suffix in (".html", ".css", ".js", ".xml") and NIMI.search(f.read_text(encoding="utf-8")):
            vead.append(f"{f.name}: lehel on autori nimi")
    if vead:
        raise EhitusViga("\n".join(vead))


def ehita(valjund=VALJUND, tana=None, A=None, avalik=False):
    tana = tana or datetime.date.today()
    A = A or andmekiht.lae()
    N = register.koosta(A, tana)
    valjund = Path(valjund)
    if valjund.exists():
        shutil.rmtree(valjund)
    valjund.mkdir(parents=True)
    for src in (SAIT / "tokenid.css", SIIN / "v2.css"):  # märkmed välja: need on töö jaoks, mitte avaldamiseks
        (valjund / src.name).write_text(re.sub(r"/\*.*?\*/", "", src.read_text(encoding="utf-8"), flags=re.S), encoding="utf-8")
    (valjund / "v2.js").write_text(re.sub(r"^//.*\n", "", (SIIN / "v2.js").read_text(encoding="utf-8"), flags=re.M), encoding="utf-8")
    (valjund / "pilt" / "logod").mkdir(parents=True)
    for nimi in PILDID:
        shutil.copy(SAIT / "pilt" / nimi, valjund / "pilt" / nimi)
    varske = any(L.varske(u, tana) for u in A["uudised"])
    vastused = {}
    tehtud = {}
    for kid, fail, menuu, taisk in L.KYSIMUSED:
        sisu, h1 = getattr(L, kid)(A, N, tana)
        vastused[kid] = h1
        tehtud[fail] = (f"{menuu} · Tehisaru seire", sisu)
    sisu, _ = L.tana_leht(A, N, tana, vastused)
    tehtud["index.html"] = ("Tehisaru seire: täna", sisu)
    sisu, _ = L.uudised_leht(A, N, tana)
    tehtud["uudised.html"] = ("Uudised · Tehisaru seire", sisu)
    # Atom-voog (uurimus 12.12.2026): samad read mis uudiste lehel, uusimad ees
    (valjund / "uudised.xml").write_text(
        V.atom(A["uudised"], tana, L.kysimus_uudisele, {k: m for k, _, m, _ in L.KYSIMUSED}), encoding="utf-8")
    sisu, _ = L.numbrid_leht(A, N, tana)
    tehtud["numbrid.html"] = ("Numbrid ja allikad · Tehisaru seire", sisu)
    sisu, _ = L.saidist_leht(A, N, tana)
    tehtud["saidist.html"] = ("Saidist · Tehisaru seire", sisu)
    # Töölaud (Kadri 11.12.2026): praeguse saidi lauad prototüübi päise all
    kaust = T.ehita_praegune()
    try:
        lauad, h1d = {}, {}
        for uus, vana, nimi, _ in T.LAUAD:
            teema, sisu, h1d[uus] = T.laua_sisu((kaust / "sait" / vana).read_text(encoding="utf-8"), uus, L.KYSIMUSED)
            lauad[uus] = (f"{nimi} · Töölaud · Tehisaru seire", sisu, teema)
        T.kopeeri_varad(kaust / "sait", valjund, [s for _, s, _ in lauad.values()])
    finally:
        shutil.rmtree(kaust)
    # Uurimus 12.12.2026: laudade andmed CSV-na laua all ja töölaua tabelis
    plokid, andmetabel = T.andmefailid(SAIT / "sisu", valjund, kp)
    lauad = {f: (t, s + plokid.get(f, ""), te) for f, (t, s, te) in lauad.items()}
    tehtud["toolaud.html"] = ("Töölaud · Tehisaru seire", T.indeks(h1d, e) + T.andmete_tabel(andmetabel, e, kp))
    for kid, fail, _, _ in L.KYSIMUSED:
        siia = [(f, n) for f, _, n, k in T.LAUAD if k == fail]
        if siia:
            title, sisu = tehtud[fail]
            lingid = ", ".join(f'<a href="{f}">{e(n)}</a>' for f, n in siia)
            tehtud[fail] = (title, sisu + f'<p class="laud-viide">Kogu tehniline pilt töölauas: {lingid}.</p>')
    kys_kirjeldus = {f: taisk for _, f, _, taisk in L.KYSIMUSED}
    for fail, (title, sisu) in tehtud.items():
        kirj = (kys_kirjeldus[fail] + " " + KIRJELDUS) if fail in kys_kirjeldus else KIRJELDUS
        (valjund / fail).write_text(kest(fail, title, sisu, tana, varske, kirjeldus=kirj, jsonld=andmestikud(N, fail), avalik=avalik),
                                    encoding="utf-8")
    for fail, (title, sisu, teema) in lauad.items():
        (valjund / fail).write_text(kest(fail, title, sisu, tana, varske, laud=teema, kirjeldus=KIRJELDUS, avalik=avalik), encoding="utf-8")
    (valjund / "robots.txt").write_text(ROBOTS, encoding="utf-8")
    (valjund / "sitemap.xml").write_text(sisukaart(list(tehtud) + list(lauad)), encoding="utf-8")
    v2 = (SIIN / "v2.css").read_text(encoding="utf-8")
    (valjund / "paise.css").write_text(paise_css(v2), encoding="utf-8")
    # Logod: ainult need, mida lehed kasutavad (praegusel saidil on neid üle 150)
    for f in sorted(set(re.findall(r'src="pilt/logod/([^"]+)"', "".join(t for _, t in tehtud.values())))):
        shutil.copy(SAIT / "pilt" / "logod" / f, valjund / "pilt" / "logod" / f)
    kontrolli(valjund, N)
    return valjund, N


if __name__ == "__main__":
    argid = [a for a in sys.argv[1:] if a != "--avalik"]  # --avalik: ilma prototüübi märketa (vahetuse ehitus)
    v, N = ehita(Path(argid[0]) if argid else VALJUND, avalik="--avalik" in sys.argv[1:])
    print(f"Valmis: {v} ({len(list(v.glob('*.html')))} lehte, {len(N)} numbrit registris)")
