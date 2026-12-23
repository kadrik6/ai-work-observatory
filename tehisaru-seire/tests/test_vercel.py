"""Veebisait Verceli kaudu (Kadri 8.11.2026): ehitus repo failidest, ainult saidi kaust.
Otsingumootoritele avatud alates 21.11.2026 (Kadri: „Remove this no index“); vercel.app jääb noindex."""
import importlib.util
import json
import re
import sys
from pathlib import Path

JUUR = Path(__file__).resolve().parent.parent
REPO = JUUR.parent
sys.path.insert(0, str(JUUR / "sait"))
_spec = importlib.util.spec_from_file_location("sait_ehita_v", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)


def test_vercel_ehitab_ainult_saidi_kausta_ja_noindex_ainult_vercel_app():
    # 13.12.2026 vahetus: Vercel ehitab uue saidi (sait2, ilma prototüübi märketa); vana sait/ jääb moodulite allikaks
    v = json.loads((REPO / "vercel.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(JUUR / "sait2"))
    import ehita2
    assert v["outputDirectory"] == "tehisaru-seire/valjund/sait2"
    assert (REPO / v["outputDirectory"]).resolve() == ehita2.VALJUND.resolve()
    assert v["buildCommand"] == "cd tehisaru-seire && python3 sait2/ehita2.py --avalik"
    # 14.12.2026: Verceli pip install kukkus; Jinja2 on repo sees (sait2/kaasas), ehitus ei paigalda midagi
    assert v["installCommand"] == "true"
    assert "main" in v["ignoreCommand"]  # eelvaateid teistest harudest ei ehitata
    assert v["cleanUrls"] is True and v["trailingSlash"] is False  # aadressiribal /too, mitte /too.html (Kadri 26.11.2026)
    koik = [r for r in v["headers"] if "has" not in r]
    assert all(h["key"] != "X-Robots-Tag" for r in koik for h in r["headers"])  # põhidomeen on indekseeritav
    vercel = [r for r in v["headers"] if r.get("has") == [{"type": "host", "value": ".*\\.vercel\\.app"}]]
    assert len(vercel) == 1 and {h["key"]: h["value"] for h in vercel[0]["headers"]}["X-Robots-Tag"] == "noindex, nofollow"


def test_uus_sait_ehitub_ilma_paigaldatud_pakettideta(tmp_path):
    """Nagu Verceli ehituses: -S jätab site-packages välja, Jinja2 tuleb kaustast sait2/kaasas."""
    import subprocess
    kood = ("import runpy, sys; sys.argv = ['ehita2.py', sys.argv[1], '--avalik']; "
            "runpy.run_path('sait2/ehita2.py', run_name='__main__'); import jinja2; print(jinja2.__file__)")
    r = subprocess.run([sys.executable, "-S", "-c", kood, str(tmp_path)], cwd=JUUR, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    assert "sait2/kaasas/jinja2" in r.stdout.replace("\\", "/")
    assert (tmp_path / "index.html").exists() and (tmp_path / "sitemap.xml").exists()


def test_vanad_aadressid_suunatakse_301_uude_kohta():
    """Vahetuse PR (13.12.2026): iga päris saidi vana aadress suunatakse püsivalt uude kohta (sait2/aadressid.py)."""
    sys.path.insert(0, str(JUUR / "sait2"))
    import aadressid
    v = json.loads((REPO / "vercel.json").read_text(encoding="utf-8"))
    assert v["redirects"] == aadressid.vercel_suunad()  # ainult generaatorist, mitte käsitsi
    assert all(r["permanent"] is True for r in v["redirects"])


def test_robots_lubab_ja_sisukaart_on_parisleheed(tmp_path):
    lehed = ehita.ehita(tmp_path)
    assert (tmp_path / "robots.txt").read_text(encoding="utf-8") == "User-agent: *\nAllow: /\nSitemap: https://www.tehisaruseire.ee/sitemap.xml\n"
    kaart = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    loc = re.findall(r"<loc>(.*?)</loc>", kaart)
    assert loc[0] == "https://www.tehisaruseire.ee/" and len(loc) == len(lehed)
    assert all(f"https://www.tehisaruseire.ee/{v}" not in loc for v in ehita.VANAD_AADRESSID)  # suunajad pole sisukaardis
    for f in lehed:  # igal lehel on oma põhiaadress ja kirjeldus
        h = (tmp_path / f).read_text(encoding="utf-8")
        # 26.11.2026 (Kadri: „index.html“ aadressis häirib): põhiaadress on ilma .html lõputa, Vercel cleanUrls
        assert f'<link rel="canonical" href="https://www.tehisaruseire.ee/{"" if f == "index.html" else f[:-5]}">' in h, f
        assert ".html" not in "".join(loc)
        assert '<meta name="description" content="' in h and 'name="robots"' not in h, f
    for vana in ehita.VANAD_AADRESSID:
        assert '<meta name="robots" content="noindex">' in (tmp_path / vana).read_text(encoding="utf-8")
    # väljundis on ainult saidi failid: html, stiil, skript, robots.txt, sisukaart ja avalehe päise pilt
    lubatud = re.compile(r".+\.html$|^stiil\.css$|^tokenid\.css$|^sait\.js$|^robots\.txt$|^sitemap\.xml$|^pilt$")
    assert all(lubatud.match(p.name) for p in tmp_path.iterdir()), sorted(p.name for p in tmp_path.iterdir())
    assert sorted(p.name for p in (tmp_path / "pilt").iterdir() if p.name != "logod") == ["avaleht-tume.jpg", "avaleht.jpg"]
    # uudiste allikate logod (sait/lae_logod.py): ainult pildid, nimekiri logod.json jääb väljundist välja
    lubatud_logo = re.compile(r"^[a-z0-9.-]+\.(png|ico|gif|webp)$")
    logod = tmp_path / "pilt" / "logod"
    assert not logod.exists() or all(lubatud_logo.match(p.name) for p in logod.iterdir())


def test_kulastusloendur_ainult_vercelis():
    """Verceli Web Analytics (Kadri 8.11.2026): skript laaditakse ainult *.vercel.app ja oma domeeni aadressil."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sait"))
    import kest
    assert "/_vercel/insights/script.js" in kest.ANALYYTIKA_JS
    assert "h.slice(-11)==='.vercel.app'" in kest.ANALYYTIKA_JS and "if(!ok)return" in kest.ANALYYTIKA_JS
    # 21.11.2026: oma domeen tehisaruseire.ee ja www; mitte sama lõpuga võõras nimi (nt xtehisaruseire.ee)
    assert "h==='tehisaruseire.ee'||h.slice(-17)==='.tehisaruseire.ee'" in kest.ANALYYTIKA_JS
    assert "h.slice(-16)==='tehisaruseire.ee'" not in kest.ANALYYTIKA_JS
    d = Path(__file__).resolve().parents[1] / "valjund" / "sait"
    if d.exists():
        for f in d.glob("*.html"):
            h = f.read_text(encoding="utf-8")
            if "<header" in h:
                assert kest.ANALYYTIKA_JS in h, f.name


def test_igapaevased_commitid_ehitatakse_deploy_hookiga():
    # 8.11.2026: Vercel Hobby blokeeris seire-igapaevane commit'i 0802a39 („Deployment was blocked“)
    w = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "vercel-ehita.yml").read_text(encoding="utf-8")
    assert "secrets.VERCEL_DEPLOY_HOOK" in w and "workflows: [sait-andmed, logod]" in w
    assert "https://api.vercel.com" not in w  # hooki URL on ainult saladuses


def test_valve_katab_koik_ajastatud_andmetood():
    # 23.12.2026: sait-andmed kukkus 17.–23.12 iga päev ja keegi ei märganud. Iga ajastatud töövoog peab olema valve all.
    kaust = Path(__file__).resolve().parents[2] / ".github" / "workflows"
    valve = (kaust / "valve.yml").read_text(encoding="utf-8")
    valvatavad = set(re.search(r"workflows: \[([^\]]+)\]", valve).group(1).replace(" ", "").split(","))
    ajastatud = set()
    for f in kaust.glob("*.yml"):
        t = f.read_text(encoding="utf-8")
        if re.search(r"^\s+- cron:", t, re.M):
            ajastatud.add(re.search(r"^name:\s*(\S+)", t, re.M).group(1))
    assert "sait-andmed" in ajastatud
    assert ajastatud <= valvatavad, ajastatud - valvatavad
    # ainult teadete õigus: valve ei loe koodi ega muuda andmeid
    assert "issues: write" in valve and "contents:" not in valve and "checkout" not in valve
