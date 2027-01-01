"""Tehisaru seire, uue ülesehituse prototüüp (11.12.2026). Ei muuda praegust saiti ega selle väljundit.

Kes loeb: tehisarule avatud kontori- ja spetsialistiameti töötaja (arendajad kiireim alarühm), kes küsib, mis suunda võtta.
Mis küsimusele sait vastab: viis lugeja küsimust (Kas töö kaob? Kuidas töö muutub? Mida õppida? Kuhu liikuda?
Oma ettevõte?), abileht „Reeglid“ ja „mis muutus viimase 30 päeva jooksul“.
Põhiline: iga lehe vastuse lause ja number. Toetav: üks joonis alamküsimuse kohta. Valikuline: üksikasjad klõpsu taga.

Käivitus (kaustast tehisaru-seire):  python3 sait2/ehita2.py [VÄLJUND]   (vaikimisi valjund/sait2/)
Pythoni standardteek ja Jinja2 (mallid kaustas sait2/mallid/). Andmed tulevad praeguse saidi andmekihist (sait/andmekiht.lae); midagi ei laadita võrgust.
Ehitus kukub, kui suur number on väljaspool oma kodu, sisemine link ei vii olemasolevale lehele või ankrule,
h1 on üle 80 märgi või ilma numbrita, või lehel on autori nimi.
"""
import datetime
import os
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
import ametikaart  # noqa: E402
import lehed2 as L  # noqa: E402
import osad  # noqa: E402
import pealeht  # noqa: E402
import register  # noqa: E402
import ettevote  # noqa: E402
import liikuda  # noqa: E402
import suund  # noqa: E402
import toolaud as T  # noqa: E402
import uudisteleht  # noqa: E402
import voog as V  # noqa: E402
from komponendid import e, kp  # noqa: E402
from mall import renderda  # noqa: E402

VALJUND = SIIN.parent / "valjund" / "sait2"
NIMI = re.compile(r"Kadri(?!oru)|Kungla")
LEHED = {"suund": suund.suund, "liikuda": liikuda.liikuda, "ettevote": ettevote.ettevote}  # oma failis lehed; ülejäänud on veel failis lehed2.py


# Teemalüliti ikoonid: samad mis praegusel saidil (sait/kest.py). Hele = päike, tume = kuu.
TEEMA_IKOONID = ('<svg class="kuu" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/></svg>'
                 '<svg class="paike" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="4"/>'
                 '<path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/></svg>')
PILDID = ("avaleht.jpg", "avaleht-tume.jpg")  # praeguse saidi taustapildid (sait/pilt), repo neid juurde ei tule


class EhitusViga(Exception):
    pass


def kest(fail, title, sisu, tana, varske=False, laud=None, kirjeldus="", jsonld="", avalik=False):
    """Päis (viis küsimust + abilingid), sisu ja jalus; HTML on mallis mallid/kest.html. Otsingumootoritele avatud nagu
    päris sait (Kadri 21.11.2026); vercel.app aadressil jääb X-Robots-Tag noindex (vercel.json). avalik=False: ülal on
    prototüübi märge. laud = praeguse saidi lehe teema: töölaua leht kasutab praeguse saidi stiili ja skripti, päis on
    prototüübi oma."""
    return renderda("kest.html",
        fail=fail, title=title, sisu=sisu, laud=laud, kirjeldus=kirjeldus, jsonld=jsonld, avalik=avalik,
        kanoon=K.aadress(fail), analyytika=K.ANALYYTIKA_JS, ikoonid=TEEMA_IKOONID, seis=kp(tana.isoformat()), kuula=L.KUULA_URL,
        kysimused=[{"fail": f, "nimi": m, "praegu": f == fail} for _, f, m, _ in L.KYSIMUSED],
        abi=[{"fail": f, "nimi": m, "praegu": f == fail or (f == "toolaud.html" and fail.startswith("laud-")),
              "tapp": varske and f == "uudised.html"} for f, m in L.ABI])


KIRJELDUS = "Kuidas tehisaru Eestis tööd muudab: ametlik statistika, uuringud ja värsked märgid, iga number allika ja kuupäevaga."


def andmestikud(N, fail):
    """schema.org märgendid (kontrollnimekiri 13.12.2026: päris saidil olid need 5 lehel). Iga suur number on Dataset
    oma kodulehel; avalehel on WebSite ja DataCatalog, mis loetleb kõik. Tekst tuleb registrist, mitte käsitsi."""
    def ds(n):
        d = {"@type": "Dataset", "@id": f"{K.aadress(n.kodu)}#{n.ankur}", "url": f"{K.aadress(n.kodu)}#{n.ankur}",
             "name": n.mis, "description": f"{n.mis}: {n.tekst}, {n.periood}. Allikas: {n.allikas}; {osad.uueneb(n.sagedus)}.",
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
            elif re.fullmatch(r"too\.html#amet-\d{4}", h):  # ameti kaardi avab skript; amet peab kaardi andmetes olemas olema
                if f'["{ankur[5:]}",' not in (valjund / fail).read_text(encoding="utf-8"):
                    vead.append(f"{nimi}: link ametile, mida kaardil ei ole {h}")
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
    for src in (SAIT / "tokenid.css", SIIN / "v2.css", SIIN / "pealeht.css"):  # märkmed välja: need on töö jaoks, mitte avaldamiseks
        (valjund / src.name).write_text(re.sub(r"/\*.*?\*/", "", src.read_text(encoding="utf-8"), flags=re.S), encoding="utf-8")
    for js in ("v2.js", "pealeht.js"):
        (valjund / js).write_text(re.sub(r"^//.*\n", "", (SIIN / js).read_text(encoding="utf-8"), flags=re.M), encoding="utf-8")
    shutil.copytree(SIIN / "fondid", valjund / "fondid")  # kiri saidi enda serverist, mitte Google'ist (24.12.2026)
    (valjund / "pilt" / "logod").mkdir(parents=True)
    for nimi in PILDID:
        shutil.copy(SAIT / "pilt" / nimi, valjund / "pilt" / nimi)
    varske = any(L.varske(u, tana) for u in A["uudised"])
    tehtud = {}
    for kid, fail, menuu, taisk in L.SISULEHED:
        sisu, _ = (LEHED.get(kid) or getattr(L, kid))(A, N, tana)
        tehtud[fail] = (f"{menuu} · Tehisaru seire", sisu)
    sisu, _ = pealeht.leht(A, N, tana)
    tehtud["index.html"] = ("Tehisaru seire: mis tehisaru ja tööga muutub", sisu)
    sisu, _ = uudisteleht.uudised_leht(A, N, tana)
    tehtud["uudised.html"] = ("Uudised · Tehisaru seire", sisu)
    # Atom-voog (uurimus 12.12.2026): samad read mis uudiste lehel, uusimad ees. Voog on voolugejale (leiab selle päisest),
    # lehel nähtavat linki ei ole: brauseris on voog lihtsalt kood (Kadri 15.12.2026: „Is it broken? I'm very confused“).
    (valjund / "uudised.xml").write_text(
        V.atom(A["uudised"], tana, L.kysimus_uudisele, dict(uudisteleht.UUDISTE_TEEMAD), kokkuvote=L.uudise_kokkuvote_tekst),
        encoding="utf-8")
    # Ameti otsingu ametinimetused (Kadri 14.12.2026), laaditakse alles otsingu kasutamisel
    # ja ESCO põhioskused ameti kaardile (otsus O2, 15.12.2026), laaditakse alles kaardi avamisel
    oskused, nimed = ametikaart.oskused_json(A, tana)
    (valjund / "ametinimed.json").write_text(nimed, encoding="utf-8")
    (valjund / "oskused.json").write_text(oskused, encoding="utf-8")
    sisu, _ = L.numbrid_leht(A, N, tana)
    tehtud["numbrid.html"] = ("Numbrid ja allikad · Tehisaru seire", sisu)
    # Töölaud (Kadri 11.12.2026): praeguse saidi lauad prototüübi päise all
    kaust = T.ehita_praegune()
    try:
        lauad, h1d = {}, {}
        for uus, vana, nimi, _ in T.LAUAD:
            teema, sisu, h1d[uus] = T.laua_sisu((kaust / "sait" / vana).read_text(encoding="utf-8"), uus, L.SISULEHED)
            lauad[uus] = (f"{nimi} · Töölaud · Tehisaru seire", sisu, teema)
        T.kopeeri_varad(kaust / "sait", valjund, [s for _, s, _ in lauad.values()])
    finally:
        shutil.rmtree(kaust)
    # Uurimus 12.12.2026: laudade andmed CSV-na laua all ja töölaua tabelis
    plokid, andmetabel = T.andmefailid(SAIT / "sisu", valjund, kp)
    lauad = {f: (t, s + plokid.get(f, ""), te) for f, (t, s, te) in lauad.items()}
    tehtud["toolaud.html"] = ("Töölaud · Tehisaru seire", T.indeks(h1d, e) + T.andmete_tabel(andmetabel, e, kp))
    for kid, fail, _, _ in L.SISULEHED:
        siia = [(f, n) for f, _, n, k in T.LAUAD if k == fail]
        if siia:
            title, sisu = tehtud[fail]
            lingid = ", ".join(f'<a href="{f}">{e(n)}</a>' for f, n in siia)
            tehtud[fail] = (title, sisu + f'<p class="laud-viide">Kogu tehniline pilt Töölaual: {lingid}.</p>')
    kys_kirjeldus = {f: taisk for _, f, _, taisk in L.SISULEHED}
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


def kirjuta_versioon(valjund, env):
    """Verceli ehitusel versioon.json: milline commit on avaldatud ja millal (saidi tervisekontroll, tervis/tervis.py).
    Tavaline ehitus seda faili ei tee, et sama sisend annaks alati sama väljundi (korrastuste võrdlus enne ja pärast)."""
    sha = env.get("VERCEL_GIT_COMMIT_SHA", "")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        return None
    f = Path(valjund) / "versioon.json"
    aeg = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    f.write_text(json.dumps({"commit": sha, "ehitatud": aeg}) + "\n", encoding="utf-8")
    return f


if __name__ == "__main__":
    argid = [a for a in sys.argv[1:] if a != "--avalik"]  # --avalik: ilma prototüübi märketa (vahetuse ehitus)
    v, N = ehita(Path(argid[0]) if argid else VALJUND, avalik="--avalik" in sys.argv[1:])
    kirjuta_versioon(v, os.environ)
    print(f"Valmis: {v} ({len(list(v.glob('*.html')))} lehte, {len(N)} numbrit registris)")
