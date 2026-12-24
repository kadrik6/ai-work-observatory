"""Privaatsus ja turve ehitatud saidil (24.12.2026, Kadri valik „Jah, kõik neli valdkonda“).

1. Leht ei laadi midagi kolmanda osapoole serverist: siis ei lähe külastaja IP-aadress kellelegi teisele.
   Enne laaditi kiri Google'ist (LG München I, 20.01.2022, 3 O 17493/20 pidas seda lubamatuks edastamiseks).
2. Turvapäis Content-Security-Policy (vercel.json) lubab ainult saidi enda faile. Iga reasisene skript peab olema
   päises räsiga lubatud; kui test kukub, ütleb see, milline räsi päisesse lisada.
3. versioon.json tekib ainult Verceli ehitusel, et tavaline ehitus annaks sama sisendiga alati sama väljundi.
"""
import base64
import datetime
import hashlib
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
REPO = JUUR.parent
sys.path.insert(0, str(JUUR / "sait"))
sys.path.insert(0, str(JUUR / "sait2"))

import andmekiht  # noqa: E402
import ehita2  # noqa: E402

TANA = datetime.date(2026, 12, 24)
# lingid, mida brauser ise ei ava (põhiaadress, voog); kõik muu link-elemendis laadib faili
EI_LAADI = {"canonical", "alternate"}
VALIS = re.compile(r"^(https?:)?//", re.I)


class _Lehed(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.laadib, self.skriptid, self.kasitlejad, self.js_lingid = [], [], [], []
        self._skript = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k, v in a.items():
            if k.startswith("on") and v is not None:
                self.kasitlejad.append(v)
            if k in ("href", "src", "action", "formaction") and v and v.strip().lower().startswith("javascript:"):
                self.js_lingid.append(v)
        if tag == "link" and not EI_LAADI & set((a.get("rel") or "").lower().split()):
            self.laadib.append(a.get("href") or "")
        for k in ("src", "data", "poster"):
            if a.get(k) and tag in ("script", "img", "iframe", "source", "video", "audio", "embed", "object", "track", "input"):
                self.laadib.append(a[k])
        if a.get("srcset"):
            self.laadib += [osa.split()[0] for osa in a["srcset"].split(",") if osa.strip()]
        if tag in ("image", "use") and (a.get("href") or a.get("xlink:href")):
            self.laadib.append(a.get("href") or a.get("xlink:href"))
        if tag == "script" and not a.get("src"):
            tyyp = (a.get("type") or "").lower()
            self._skript = [] if tyyp in ("", "text/javascript", "module", "application/javascript") else None

    def handle_data(self, data):
        if self._skript is not None:
            self._skript.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._skript is not None:
            self.skriptid.append("".join(self._skript))
            self._skript = None


def rasi(tekst):
    return "'sha256-" + base64.b64encode(hashlib.sha256(tekst.encode("utf-8")).digest()).decode() + "'"


def csp():
    v = json.loads((REPO / "vercel.json").read_text(encoding="utf-8"))
    koik = [r for r in v["headers"] if r["source"] == "/(.*)" and "has" not in r]
    paised = {h["key"]: h["value"] for r in koik for h in r["headers"]}
    assert "Content-Security-Policy" in paised, "vercel.json: igal lehel peab olema Content-Security-Policy"
    return paised, {osa.split()[0]: osa.split()[1:] for osa in paised["Content-Security-Policy"].split(";") if osa.strip()}


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    v, _ = ehita2.ehita(tmp_path_factory.mktemp("turve"), tana=TANA, A=andmekiht.lae(), avalik=True)
    lehed = {}
    for f in sorted(v.rglob("*.html")):
        p = _Lehed()
        p.feed(f.read_text(encoding="utf-8"))
        lehed[f.relative_to(v).as_posix()] = p
    return v, lehed


def test_leht_ei_laadi_midagi_kolmanda_osapoole_serverist(sait):
    v, lehed = sait
    valis = sorted({(f, u) for f, p in lehed.items() for u in p.laadib if VALIS.match(u.strip())})
    assert not valis, f"Leht laadib faili teisest serverist (külastaja IP läheb sinna). Pane fail saidi enda kausta: {valis[:5]}"
    for css in v.rglob("*.css"):
        t = css.read_text(encoding="utf-8")
        for u in re.findall(r"""url\(\s*['"]?([^'")]+)""", t) + re.findall(r"""@import\s+['"]([^'"]+)""", t):
            assert not VALIS.match(u.strip()), f"{css.name}: laadib {u}"
            if not u.startswith("data:"):
                assert (css.parent / u.split("#")[0].split("?")[0]).exists(), f"{css.name}: faili {u} pole väljundis"
    assert "fonts.googleapis.com" not in (JUUR / "sait2" / "mallid" / "kest.html").read_text(encoding="utf-8")


def test_kiri_tuleb_saidilt_ja_litsents_on_kaasas(sait):
    v, lehed = sait
    assert (v / "fondid" / "OFL.txt").read_text(encoding="utf-8").count("SIL Open Font License") >= 1
    assert all("fondid/fondid.css" in p.laadib for p in lehed.values() if p.laadib)
    for f in ("hanken-grotesk-latin.woff2", "hanken-grotesk-latin-ext.woff2"):
        assert (v / "fondid" / f).read_bytes()[:4] == b"wOF2", f


def test_iga_reasisene_skript_on_turvapaises_lubatud(sait):
    _, lehed = sait
    _, d = csp()
    lubatud = set(d.get("script-src", []))
    for f, p in lehed.items():
        for s in p.skriptid:
            assert rasi(s) in lubatud, (f"{f}: reasisene skript pole lubatud. Lisa vercel.json-i script-src alla {rasi(s)} "
                                        f"või tõsta skript faili v2.js. Algus: {s[:60]!r}")
        for k in p.kasitlejad:
            assert "'unsafe-hashes'" in lubatud and rasi(k) in lubatud, (
                f"{f}: atribuudi käsitleja {k!r} pole lubatud. Tõsta see faili v2.js või lisa {rasi(k)} ja 'unsafe-hashes'")
        assert not p.js_lingid, f"{f}: javascript:-lingid ei tööta turvapäisega: {p.js_lingid[:3]}"


def test_turvapais_lubab_ainult_saidi_enda_faile():
    paised, d = csp()
    assert d["default-src"] == ["'self'"]
    assert d["object-src"] == ["'none'"] and d["frame-ancestors"] == ["'none'"] and d["base-uri"] == ["'self'"]
    for k in ("script-src", "font-src", "connect-src", "img-src", "style-src"):
        assert not [x for x in d[k] if VALIS.match(x) or x in ("*", "https:", "http:")], k
    assert "'unsafe-inline'" not in d["script-src"] and "'unsafe-eval'" not in d["script-src"]
    assert paised["X-Content-Type-Options"] == "nosniff" and paised["X-Frame-Options"] == "DENY"
    assert "camera=()" in paised["Permissions-Policy"] and "max-age=" in paised["Strict-Transport-Security"]


def test_versioon_ainult_verceli_ehitusel(tmp_path):
    assert ehita2.kirjuta_versioon(tmp_path, {}) is None
    assert ehita2.kirjuta_versioon(tmp_path, {"VERCEL_GIT_COMMIT_SHA": "x; rm -rf"}) is None
    assert not (tmp_path / "versioon.json").exists()
    sha = "0123456789abcdef0123456789abcdef01234567"
    f = ehita2.kirjuta_versioon(tmp_path, {"VERCEL_GIT_COMMIT_SHA": sha})
    d = json.loads(f.read_text(encoding="utf-8"))
    assert d["commit"] == sha and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", d["ehitatud"])


def test_uued_kontrollifailid_lahevad_repo():
    # .gitignore on lubatud nimekiri: ilma reata jääks fail märkamatult repost välja
    failid = [".github/dependabot.yml", "SECURITY.md", ".github/workflows/codeql.yml", ".github/workflows/tervis.yml",
              ".github/workflows/lingid.yml", "tehisaru-seire/sait2/fondid/hanken-grotesk-latin.woff2"]
    for f in failid:
        assert (REPO / f).exists(), f
    r = subprocess.run(["git", "-C", str(REPO), "check-ignore", *failid], capture_output=True, text=True)
    assert r.stdout.strip() == "", f"need failid on .gitignore'i tõttu repost väljas: {r.stdout}"
