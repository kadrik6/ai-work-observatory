"""Kontrollija tööriist: saidi väidete inventuur ja räsi (projekti juhis 23.12.2026, töökord KONTROLL.md).

Kontrollija on teine agent, kes avab iga väite algallika ja annab märke KORRAS, PARANDA või EI SAA KONTROLLIDA.
See moodul ei kontrolli ise midagi ega käi võrgus. Ta ütleb ainult, mis väited saidil on, sellisel kujul, nagu
lugeja neid näeb, ja annab igale väitele räsi. Märge kehtib täpselt selle räsi kohta: kui tekst või link muutub,
muutub räsi ja väide ootab uut kontrolli.

Väiteid on nelja liiki:
- uudis: valitud uudise rida (tase „sait“) lehel „Uudised“; andmetest, mitte HTML-ist;
- nr: numbrite registri arv; andmetest;
- rida: muu loendirida, millel on oma välislink (koondamisteade, ettekanne, uuring, kuulutus); ehitatud HTML-ist;
- jaotis: lehe jaotise vaikimisi nähtav tekst koos allikarea linkidega; ehitatud HTML-ist.

Vaikimisi nähtav on kõik, mis ei ole suletud <details> sees ega kanna märget hidden; suletud ploki <summary> on
nähtav. Koguja põhjendust (valiku_pohjus) ega koguja enda märget „kontrollitud“ inventuuri ei kirjutata.

Käivitus (pärast saidi ehitamist):
    python3 sait2/ehita2.py --avalik
    python3 sait2/kontroll.py valjund/sait2 > inventuur.jsonl
    python3 sait2/kontroll.py valjund/sait2 --ootel KONTROLL.JSONL > ootel.jsonl   # ainult veel märkimata väited

Värav ise on andmekihis (sait/andmekiht.rakenda_varav): kui värav on sees, jäävad saidile ainult need uudiste read,
mille räsi viimane märge on KORRAS.
"""
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

MARKED = ("KORRAS", "PARANDA", "EI SAA KONTROLLIDA")
# Lehed, mille väited on juba mujal kirjas: numbrite leht kordab registrit.
VAHELE = {"numbrid.html"}
# Avalehe nädala uudised on samad read, mis on juba andmetest kirjas (uudise_vaide): sinna pääseb ainult uudis, mille märge on
# KORRAS. Ploki „Paku ja vaata“ päises on ainult ehituse kuupäev; iga küsimus on oma allikalingiga rida ja läheb kontrollijale.
# Ilma selleta ootaks avaleht iga päev samade ridade uut kontrolli.
VAHELE_JAOTISED = {"index.html#nadal", "index.html#paku"}
# Lingid, mis ei ole allikad (sait ise, kirjatüübid, litsentsi tekst).
EI_OLE_ALLIKAS = ("tehisaruseire.ee", "fonts.googleapis.com", "fonts.gstatic.com", "creativecommons.org")
ARV = re.compile(r"\d[\d\s\u00a0\u202f,.]*\d|\d")


def puhas(t):
    return re.sub(r"\s+", " ", t).strip()


def rasi(tekst, lingid):
    """Väite räsi: tekst sellisel kujul, nagu lugeja seda näeb, ja lingid, mis väite juures on."""
    sisu = json.dumps({"tekst": puhas(tekst), "lingid": list(lingid)}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(sisu.encode("utf-8")).hexdigest()[:16]


def vaide(id_, liik, koht, tekst, lingid, **lisa):
    tekst, lingid = puhas(tekst), list(dict.fromkeys(x for x in lingid if x))  # tühjad ja korduvad lingid välja
    return {"id": id_, "liik": liik, "koht": koht, "vaide_tekst": tekst, "lingid": lingid,
            "rasi": rasi(tekst, lingid), **lisa}


# ---------------------------------------------------------------- andmetest: uudised ja registri arvud
def uudise_vaide(u):
    """Valitud uudise rida nii, nagu lugeja seda lehel „Uudised“ näeb: kuupäev, pealkiri, liigi silt, kokkuvõte ja
    väljaanne. Lingid: rea link ja (kui koguja on need kirja pannud) algallikas ja lisaallikas."""
    import lehed2
    from komponendid import kp
    silt = puhas(re.sub(r"<[^>]+>", " ", lehed2.uudise_silt(u)))
    osad = [kp(u["kuupaev"]), u.get("pealkiri_et") or u["pealkiri"], silt, lehed2.uudise_kokkuvote_tekst(u),
            u.get("allikas", "")]
    lingid = [u.get("url"), u.get("algallikas"), u.get("lisaallikas")]
    return vaide(f'uudis:{u["kuupaev"]}:{u["url"]}', "uudis", "uudised.html", " | ".join(o for o in osad if o), lingid,
                 alaliik=u.get("liik", "uudis"))


def numbri_vaide(n):
    """Registri arv nii, nagu see oma kodulehe kastis on: mida mõõdeti, väärtus, periood, võrdlus, märkus, allikas."""
    osad = [f"{n.mis}: {n.tekst}", n.periood, n.vordlus, n.margus,
            f"Allikas: {n.allikas}" + (f"; {n.lisaallikas[0]}" if n.lisaallikas else "")]
    return vaide(f"nr:{n.id}", "nr", f"{n.kodu}#{n.ankur}", " | ".join(o for o in osad if o), [n.url, (n.lisaallikas or (None, None))[1]], alaliik=n.liik)


# ---------------------------------------------------------------- ehitatud HTML-ist: read ja jaotised
TYHJAD = {"br", "img", "input", "meta", "link", "hr", "col", "source", "wbr", "area", "base", "embed", "param", "track"}
VALJA = {"script", "style", "svg", "nav", "header", "footer", "template", "noscript"}
PLOKID = {"p", "li", "div", "h1", "h2", "h3", "h4", "td", "th", "tr", "figcaption", "summary", "section", "figure",
          "ul", "ol", "table", "small", "time", "br", "details", "article"}


class Solm:
    __slots__ = ("tag", "a", "lapsed", "vanem", "tekst")

    def __init__(self, tag, a, vanem):
        self.tag, self.a, self.lapsed, self.vanem, self.tekst = tag, a, [], vanem, None

    def klassid(self):
        return (self.a.get("class") or "").split()


class Puu(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.juur = Solm("juur", {}, None)
        self.koht = self.juur

    def handle_starttag(self, tag, attrs):
        n = Solm(tag, dict(attrs), self.koht)
        self.koht.lapsed.append(n)
        if tag not in TYHJAD:
            self.koht = n

    def handle_startendtag(self, tag, attrs):
        self.koht.lapsed.append(Solm(tag, dict(attrs), self.koht))

    def handle_endtag(self, tag):
        k = self.koht
        while k is not None and k.tag != tag:
            k = k.vanem
        if k is not None and k.vanem is not None:
            self.koht = k.vanem

    def handle_data(self, data):
        n = Solm("#", {}, self.koht)
        n.tekst = data
        self.koht.lapsed.append(n)


def _nahtavad(juur, sobib, stop=lambda n: False):
    """Vaikimisi nähtavad järglased, mis sobivad. Suletud <details> seest loetakse ainult <summary>."""
    leitud = []

    def kai(n):
        if n.tag in VALJA or "hidden" in n.a or stop(n):
            return
        if sobib(n):
            leitud.append(n)
        if n.tag == "details" and "open" not in n.a:
            for laps in n.lapsed:
                if laps.tag == "summary":
                    kai(laps)
            return
        for laps in n.lapsed:
            kai(laps)

    for laps in juur.lapsed:
        kai(laps)
    return leitud


def _tekst(n, stop=lambda n: False):
    if n.tag == "#":
        return n.tekst
    if n.tag in VALJA or "hidden" in n.a or stop(n):
        return ""
    if n.tag == "details" and "open" not in n.a:
        return " " + " ".join(_tekst(laps, stop) for laps in n.lapsed if laps.tag == "summary") + " "
    t = "".join(_tekst(laps, stop) for laps in n.lapsed)
    return f" {t} " if n.tag in PLOKID else t


def _ankur(n):
    while n is not None:
        if n.a.get("id"):
            return n.a["id"]
        n = n.vanem
    return ""


def _valislink(href):
    return href.startswith("http") and not any(x in href for x in EI_OLE_ALLIKAS)


def _lingid(solmed):
    out = []
    for n in solmed:
        for a in [n] + _nahtavad(n, lambda x: x.tag == "a"):
            h = a.a.get("href", "") if a.tag == "a" else ""
            if _valislink(h) and h not in out:
                out.append(h)
    return out


def _jaotise_lingid(j, stop):
    """Jaotise välislingid kahes osas: (vaikimisi nähtavad, klõpsu taga). Nähtavad on allikarida, lause sees olev link ja
    numbrikast; klõpsu taga on suletud <details> sees olev allikas. 23.12.2026: enne loeti ainult <p class="allikas">
    linke ja jaotis, mille allikas oli numbrikastis või rea taga, paistis kontrollijale lingita. Eraldi read (<li> oma
    lingiga) ja teised jaotised on omaette väited ja siia ei kuulu. Jaotise räsi sõltub mõlemast osast (vt lehe_vaited)."""
    nahtavad, klopsuga = [], []

    def kai(n, kinni):
        if n.tag in VALJA or "hidden" in n.a or (stop(n) and not n.a.get("data-nr")):
            return
        h = n.a.get("href", "") if n.tag == "a" else ""
        if _valislink(h) and h not in nahtavad and h not in klopsuga:
            (klopsuga if kinni else nahtavad).append(h)
        for laps in n.lapsed:
            kai(laps, kinni or (n.tag == "details" and "open" not in n.a and laps.tag != "summary"))

    for laps in j.lapsed:
        kai(laps, False)
    return nahtavad, [h for h in klopsuga if h not in nahtavad]


def lehe_vaited(html, leht, uudiste_lingid=()):
    """Ühe ehitatud lehe read ja jaotised. uudiste_lingid: valitud uudiste lingid; lehel „Uudised“ on need read juba
    andmetest kirjas (uudise_vaide) ja siin neid ei korrata."""
    puu = Puu()
    puu.feed(html)
    pea = _nahtavad(puu.juur, lambda n: n.tag == "main")
    if not pea:
        return []
    main = pea[0]

    def on_rida(n):
        return n.tag == "li" and bool(_lingid([n]))

    read = _nahtavad(main, on_rida)
    read_id = {id(r) for r in read}
    read = [r for r in read if not _on_esivanem(r, read_id)]
    read_id = {id(r) for r in read}

    def on_jaotis(n):
        return (n.tag == "section" and bool(n.a.get("id"))) or (n.tag == "div" and "pea" in n.klassid())

    jaotised = _nahtavad(main, on_jaotis)
    jaotis_id = {id(j) for j in jaotised}
    out = []
    for r in read:
        lingid = _lingid([r])
        if lingid[0] in uudiste_lingid and (leht, _ankur(r.vanem)) in (("uudised.html", "u-loend"), ("index.html", "nadal")):
            continue
        out.append(vaide(f"rida:{leht}#{_ankur(r)}:{lingid[0]}", "rida", f"{leht}#{_ankur(r)}", _tekst(r), lingid))
    for j in jaotised + [main]:
        def stop(n, j=j):
            return (id(n) in jaotis_id and n is not j) or id(n) in read_id or bool(n.a.get("data-nr"))

        tekst = puhas(" ".join(_tekst(laps, stop) for laps in j.lapsed))
        if not tekst:
            continue
        allikaread = _nahtavad(j, lambda n: n.tag == "p" and "allikas" in n.klassid(), stop)
        lingid, klopsuga = _jaotise_lingid(j, stop)
        ankur = j.a.get("id") or ("pea" if j is not main else "muu")
        if f"{leht}#{ankur}" in VAHELE_JAOTISED:
            continue
        v = vaide(f"jaotis:{leht}#{ankur}", "jaotis", f"{leht}#{ankur}", tekst, lingid,
                  arve=len(ARV.findall(tekst)), lingid_klopsuga=klopsuga,
                  allikarida=puhas(" | ".join(_tekst(a) for a in allikaread)))
        # Räsi sõltub ka klõpsu taga olevatest linkidest: kui jaotis saab allika rea taha, peab kontrollija selle uuesti
        # avama (23.12.2026: tahvlite read said lingid, aga räsi jäi samaks ja vana märge PARANDA jäi kehtima).
        v["rasi"] = rasi(v["vaide_tekst"], v["lingid"] + klopsuga)
        out.append(v)
    return out


def _on_esivanem(n, id_hulk):
    k = n.vanem
    while k is not None:
        if id(k) in id_hulk:
            return True
        k = k.vanem
    return False


def faktirida(u):
    """Arhiivi rida, mida loeb vaikimisi nähtav faktiloend: Eesti koondamisteade (lehe „Kas töö kaob?“ loend ja arv)
    ja OSKA IKT-aruanne (leht „Kuhu liikuda?“). Need käivad kontrollijast läbi nagu valitud uudised."""
    import liikuda
    return u.get("tase") == "arhiiv" and (
        (u.get("piirkond") == "EE" and u.get("teema") == "koondamine" and bool(u.get("ettevote")))
        or u.get("url") == liikuda.OSKA_IKT_URL)


def inventuur(A, N, valjund, tana=None):
    """Kõik saidi vaikimisi nähtavad väited: valitud uudised, viimase 7 päeva taust ja faktiloendite arhiiviread, registri arvud ning lehtede
    read ja jaotised. A peab olema laetud ilma väravata (andmekiht.lae(varav=False)), muidu jääksid kontrollimata
    read nimekirjast välja."""
    import datetime
    import lehed2
    from andmekiht import faktiread
    tana = tana or datetime.date.today()
    uudised = [uudise_vaide(u) for u in A["uudised"]] + [
        uudise_vaide(u) for u in faktiread(A) if faktirida(u) or lehed2.varske_taust(u, tana)]
    lingid = {u["url"] for u in A["uudised"]} | {u["url"] for u in faktiread(A) if lehed2.varske_taust(u, tana)}
    out = uudised + [numbri_vaide(n) for n in N.values()]
    for f in sorted(Path(valjund).glob("*.html")):
        if f.name not in VAHELE:
            out += lehe_vaited(f.read_text(encoding="utf-8"), f.name, lingid)
    return out


def kehtivad(kontrolli_read):
    """Räsid, mille viimane märge on KORRAS. kontrolli_read: faili kontroll.jsonl read ajajärjekorras."""
    viimane = {}
    for r in kontrolli_read:
        if r.get("marge") not in MARKED:
            raise ValueError(f"Tundmatu märge: {r.get('marge')!r} (lubatud: {', '.join(MARKED)})")
        viimane[r["rasi"]] = r["marge"]
    return {k for k, m in viimane.items() if m == "KORRAS"}


if __name__ == "__main__":
    SIIN = Path(__file__).resolve().parent
    sys.path.insert(0, str(SIIN.parent / "sait"))
    sys.path.insert(0, str(SIIN))
    import andmekiht
    import register

    # --ootel KONTROLL.JSONL: ainult väited, mille räsil ei ole veel ühtki märget (kontrollija igapäevane tööjärg)
    argid = sys.argv[1:]
    margitud = set()
    if "--ootel" in argid:
        i = argid.index("--ootel")
        fail = Path(argid[i + 1])
        margitud = {json.loads(r)["rasi"] for r in fail.read_text(encoding="utf-8").splitlines() if r.strip()}
        del argid[i:i + 2]
    valjund = Path(argid[0]) if argid else SIIN.parent / "valjund" / "sait2"
    A = andmekiht.lae(varav=False)
    # Numbrid on sellised, nagu lugeja neid näeb (väravaga). Kuni 24.12.2026 arvutati need väravata ja kontrollija sai
    # koondamisteadete arvuks 19, kuigi lehel oli 16.
    for v in inventuur(A, register.koosta(andmekiht.lae()), valjund):
        if v["rasi"] not in margitud:
            print(json.dumps(v, ensure_ascii=False))
