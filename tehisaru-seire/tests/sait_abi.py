"""Saidi (sait/) testide ühine osa: kausta sait/ otsingutee, generaator, lehtede nimed ja abifunktsioonid.

Testid on teemade kaupa failides test_sait*.py; andmed ja ehitatud sait (A, sait) tulevad failist conftest.py."""

import html
import importlib.util
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

JUUR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(JUUR / "sait"))

# tests/kuld/ehita.py kannab sama moodulinime, seepärast laaditakse generaator failiteelt
_spec = importlib.util.spec_from_file_location("sait_ehita", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

EB = "ettevotete-tehisaru-kasutus"


def tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h))


class _IlmaSkriptita(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.osad, self.skriptis = [], False

    def handle_starttag(self, tag, attrs):
        self.skriptis = tag == "script"

    def handle_endtag(self, tag):
        self.skriptis = False

    def handle_data(self, data):
        if not self.skriptis:
            self.osad.append(data)

    def handle_entityref(self, name):
        self.osad.append(f"&{name};")

    def handle_charref(self, name):
        self.osad.append(f"&#{name};")


def tekst_ilma_skriptita(h):
    """Lehe osa tekst nagu tekst(), aga <script>-plokkide sisuta."""
    p = _IlmaSkriptita()
    p.feed(h)
    p.close()
    return re.sub(r"\s+", " ", "".join(p.osad))


def _muudetud(vid, vana, uus):
    v = dict(_vaade(vid))
    assert vana in v["h1"], v["h1"]
    v["h1"] = v["h1"].replace(vana, uus)
    return v


def _jaotis(h, ank):
    return h.split(f'id="{ank}"')[1].split("</section>")[0]


# 30.11.2026 (uus ülesehitus, 2. samm): Töö lehe valikulised plokid (kuulutused, vabad kohad, portaalid, katsed, alustajad)
# on küsimuse „Kus on võimalus?“ suuna lehtedel. Plokk on saidil ühes kohas (vaated.json: jaotis „vaade:võti“).
SAMAS, TEINE, OMA = "voimalus-samas-ametis.html", "voimalus-teine-amet.html", "voimalus-oma-ettevote.html"

# 1.12.2026 (otsus O3): lehe „Inimesed“ plokid on lehe „Kes mida teeb?“ üksikasjades; inimesed.html suunab sinna
INIM = "kes-mida-teeb.html"

INIM_A = INIM + "#i-tahvel"  # lingid vaatele „Inimesed“ viivad selle tahvli juurde, mis on kokkupandud plokis

KV = "kuula-ja-vaata.html"


def _kv(sait, sakk):
    """Lehe „Kuula ja vaata“ ühe saki paneel: ettekanded, podcastid või uritused."""
    osa = sait[KV].split(f'class="kv-paneel" id="kv-{sakk}"', 1)[1]
    return osa.split('<div role="tabpanel"', 1)[0].split("</main>", 1)[0]


def _seotud(h):
    return h.split('class="seotud"')[1].split("</nav>")[0]


def _vaade(vid):
    import copy
    return copy.deepcopy(next(v for v in json.loads((ehita.SIIN / "vaated.json").read_text(encoding="utf-8"))["vaated"] if v["id"] == vid))


def _ettekannete_arv():
    """Kinnitatud ettekannete arv saidi sisus: (ettekanded ja seminarid, podcastid). Uued kinnitused ei murra teste."""
    d = json.loads((JUUR / "sait" / "sisu" / "ettekanded.json").read_text(encoding="utf-8"))
    pod = {a["id"] for a in d["allikad"] if a.get("liik") == "podcast"}
    p = sum(1 for e in d["ettekanded"] if e["allikas"] in pod)
    return len(d["ettekanded"]) - p, p


def _kontrast(a, b):
    def hel(h):
        k = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        k = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in k]
        return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]
    x, y = sorted((hel(a), hel(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def _vt_read(tv):
    """Vastustahvli read: [(ankur, küsimus)]. Iga rea link viib oma plokki."""
    out = []
    for r in tv.split('<details class="vt-r">')[1:]:
        out.append((re.search(r'class="vt-ava"><a href="#([a-z0-9-]+)"', r).group(1), html.unescape(re.search(r'class="vt-k">(.*?)</span>', r).group(1))))
    return out


# Telefon: külgsuunas ei kerita, tabeli rida jääb üheks reaks (Kadri 25.11.2026)
_TBL = re.compile(r'<div class="(tbl[^"]*)"(?: style="([^"]*)")?>\s*<table([^>]*)>(.*?)</table>', re.S)

# Need tabelid laotakse telefonis ümber omaette reeglitega (stiil.css), tbl_div märget nad ei vaja.
_TELEFONIS_OMA_KUJU = ("tv-laud", "tt-mx", "tk-laud")


def _tabelid(sait):
    for f, h in sait.items():
        if not f.endswith(".html"):
            continue
        for m in _TBL.finditer(h):
            pea = re.search(r"<thead>\s*<tr[^>]*>(.*?)</tr>", m.group(4), re.S)
            veerge = len(re.findall(r"<th\b", pea.group(1))) if pea else 0
            yield f, m.group(1).split(), m.group(2) or "", m.group(3) + m.group(4)[:200], veerge


def _tokenid(plokk=":root {"):
    css = (JUUR / "sait" / "tokenid.css").read_text(encoding="utf-8")
    osa = css.split(plokk, 1)[1].split("}", 1)[0]
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", osa))
