"""Ring 4 (Kadri 1.12.2026 „kõigile jah, soovituse järgi“, otsused O1–O5): oskuste tabel on saidi kese.

O1: „Kus on võimalus?“ on menüüs ja avalehel esimene (testid: test_sait.py, test_voimalus.py).
O2: lehel „Samas ametis edasi“ on lahti ainult oskuste tabel, ülejäänu on klõpsu taga.
O3: lehe „Inimesed“ plokid on lehe „Kes mida teeb?“ üksikasjades; vana aadress suunab ümber.
Lisaks: kaks pikka lehte lühemaks, uudistest on kohe näha seitse päeva, aastaarvud tulevad andmetest.
"""
import copy
import datetime
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import abi  # noqa: E402
import andmekiht  # noqa: E402
import kasvavad as kv  # noqa: E402
import lehed_uudised  # noqa: E402
import teema_tahvel as tt  # noqa: E402
import voimalus  # noqa: E402
from komponendid import AndmeViga  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_ring4", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

SAMAS, TEINE, KES, ARENDAJAD = voimalus.F_SAMAS, voimalus.F_TEINE, "kes-mida-teeb.html", "too-toovahendid.html"


def tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h).replace(" ", " "))


def ilma_kokkupandud(h):
    """HTML ilma kokkupandud plokkideta (<details>), ka siis, kui plokk on teise sees. Tahvli read (vt-r) jäävad sisse."""
    out, sygavus, i = [], 0, 0
    for m in re.finditer(r"<details([^>]*)>|</details>", h):
        if sygavus == 0:
            out.append(h[i:m.start()])
        if m.group(0) == "</details>":
            sygavus = max(0, sygavus - 1)
        elif sygavus or 'class="vt-r"' not in m.group(1):
            sygavus += 1
        i = m.end()
    return "".join(out) + (h[i:] if sygavus == 0 else "")


def main(h):
    return h.split("<main", 1)[1].split("</main>")[0]


def lahti(h):
    return re.findall(r'<section[^>]* id="([^"]+)"', ilma_kokkupandud(main(h)))


def kinni(h):
    return re.findall(r'<details class="tt-pl" id="d-([^"]+)"', main(h))


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="module")
def kaust(A, tmp_path_factory):
    k = tmp_path_factory.mktemp("ring4")
    ehita.ehita(k, A)
    return k


@pytest.fixture(scope="module")
def sait(kaust):
    return {f.name: f.read_text(encoding="utf-8") for f in kaust.glob("*.html")}


# ------------------------------------------------------------------ klõpsu taga (abi.jaga)

def _jaga(monkeypatch, alamleht, plokid):
    monkeypatch.setattr(abi, "pea", lambda A, vaade, lead, lingid, ree, aside=None: f"<pea lingid={[a for a, _ in lingid]}>")
    vaade = {"id": "x", "alamlehed": [alamleht]}
    return abi.jaga({}, vaade, "", [], plokid).lehed[alamleht["fail"]]


PLOKID = [("a", [("a", "A")], '<section id="a">avatud</section>'), ("b", [("b", "B")], '<section id="b">peidetud</section>'),
          ("c", [("c", "C")], '<section id="c">ka avatud</section>')]


def test_klopsu_taga_paneb_ploki_lehe_loppu_kokkupandult(monkeypatch):
    h = _jaga(monkeypatch, {"fail": "x.html", "nimi": "X", "jaotised": ["a", "b", "c"], "klopsu_taga": {"b": ["Mis on B?", "tabel"]}}, PLOKID)
    assert h.index('id="a"') < h.index('id="c"') < h.index('id="h-uksikasjad"') < h.index('<details class="tt-pl" id="d-b">')
    assert '<summary><b>Mis on B?</b><span>tabel</span></summary><section id="b">peidetud</section></details>' in h
    assert "peidetud" not in ilma_kokkupandud(h) and "ka avatud" in ilma_kokkupandud(h)
    assert "lingid=['a', 'c', 'h-uksikasjad']" in h  # „Sellel lehel“ ei vii kokkupandud plokki, vaid üksikasjade juurde


def test_klopsu_taga_liitub_olemasoleva_uksikasjade_jaotisega(monkeypatch):
    plokid = PLOKID[:2] + [("c", [("h-uksikasjad", "Üksikasjad")], tt.uksikasjad([("vana", "Vana küsimus", "sisu", "<p>vana</p>")]))]
    h = _jaga(monkeypatch, {"fail": "x.html", "nimi": "X", "jaotised": ["a", "b", "c"], "klopsu_taga": {"b": ["Mis on B?", "tabel"]}}, plokid)
    assert h.count('id="h-uksikasjad"') == 1  # üks jaotis „Üksikasjad“, mitte kaks
    assert h.index('id="d-b"') < h.index('id="d-vana"') and "lingid=['a', 'h-uksikasjad']" in h


def test_klopsu_taga_laenatud_ploki_ankur_ja_tundmatu_voti(monkeypatch):
    A_ = {"_plokid": {"y": {"k": ("k", [("k", "K")], '<section id="k">laen</section>')}}, "_laenatud": {"y:k"}}
    monkeypatch.setattr(abi, "pea", lambda *a, **k: "")
    vaade = {"id": "x", "alamlehed": [{"fail": "x.html", "nimi": "X", "jaotised": ["a", "b", "c", "y:k"], "klopsu_taga": {"y:k": ["Laen?", "sees"]}}]}
    h = abi.jaga(A_, vaade, "", [], PLOKID).lehed["x.html"]
    assert '<details class="tt-pl" id="d-y-k">' in h  # koolon ei sobi ankrusse
    with pytest.raises(AndmeViga, match="klopsu_taga"):
        _jaga(monkeypatch, {"fail": "x.html", "nimi": "X", "jaotised": ["a", "b", "c"], "klopsu_taga": {"puudub": ["?", "-"]}}, PLOKID)
    with pytest.raises(AndmeViga):
        tt.uksikasjade_ette("<section>ilma üksikasjadeta</section>", [("b", "K", "t", "<p>x</p>")])


# ------------------------------------------------------------------ O2 ja lühemad lehed

def test_samas_ametis_on_lahti_ainult_oskuste_tabel(A, sait):
    h = sait[SAMAS]
    if kv.oskused(A) is None:
        pytest.skip("koguja ei ole veel oskusi lugenud")
    # Kadri 2.12.2026 01:29: ümberjagunemine kõige üles, tehisaru- ja andmeametite kuulutused teiseks (varem klõpsu taga)
    assert lahti(h)[:3] == ["umberjaotus", "ai-kuulutused", "oskused"] and set(lahti(h)) <= {"umberjaotus", "ai-kuulutused", "oskused", "tooriistad"}
    assert kinni(h) == ["too-kiirus", "ei-naita"]  # 2.12.2026: „Mida need lehed ei näita?“ tuli ülevaatelehelt
    # ankrud, millele teised lehed viitavad, on alles; sait.js avab ploki
    for a in ("oskused", "ulesanded"):
        assert f'id="{a}"' in h, a
    ank, ids = set(re.findall(r'href="#([^"]+)"', h)), set(re.findall(r'id="([^"]+)"', h))
    assert ank <= ids, ank - ids


def test_teine_amet_ja_arendajad_on_luhemad(sait):
    assert kinni(sait[TEINE]) == ["too-vabad"]  # tööpakkumiste plokk on ära (Kadri 2.12.2026)
    assert lahti(sait[TEINE])[:2] == ["kasvavad", "portaalid-muutus"]
    assert 'href="#vabad-kohad"' in sait[TEINE] and 'id="vabad-kohad"' in sait[TEINE]
    k = kinni(sait[ARENDAJAD])
    assert k[:2] == ["tv-kogemus", "tv-ide"] and sait[ARENDAJAD].count('id="h-tv-uksikasjad"') == 1
    # täpsustused, mis ei muuda vastust, on kokkupandud; hoiatus jagaja kohta jääb nähtavale
    for f in (TEINE,):
        assert sait[f].count("Veel kaks täpsustust") == 2, f


def test_avatud_ankrut_avav_skript_on_alles():
    js = (JUUR / "sait" / "sait.js").read_text(encoding="utf-8")
    assert "function avaAnkur" in js and "details.u-varem" in js


# ------------------------------------------------------------------ O3: Inimesed lehe „Kes mida teeb?“ sees

def test_inimeste_vaatel_pole_oma_lehte_ja_vana_aadress_suunab(kaust, sait):
    vaated = ehita.lae_vaated()
    v = next(x for x in vaated if x["id"] == "inimesed")
    assert v["plokid_lehele"] == "kes" and v["fail"] == KES and v["vana_fail"] == "inimesed.html" and v["ankur"] == "i-tahvel"
    vana = (kaust / "inimesed.html").read_text(encoding="utf-8")
    assert "<main" not in vana and 'content="0; url=kes-mida-teeb.html#i-tahvel"' in vana and 'name="robots" content="noindex"' in vana
    # jagatud link ankruga (inimesed.html#digi) viib sama ankruni uuel lehel
    assert '<script>if(location.hash)location.replace("kes-mida-teeb.html"+location.hash)</script>' in vana
    assert 'rel="canonical" href="https://www.tehisaruseire.ee/kes-mida-teeb"' in vana
    for vanem in ("inimesed-oskused.html",):  # varasem ümbersuunamine viib otse plokki, mitte läbi teise ümbersuunamise
        assert 'url=kes-mida-teeb.html#digi"' in (kaust / vanem).read_text(encoding="utf-8")
    for f, h in sait.items():
        if "<main" in h:
            assert "inimesed.html" not in h, f
    assert "inimesed" not in (kaust / "sitemap.xml").read_text(encoding="utf-8").replace("kes-mida-teeb", "")
    assert abi.link(vaated, "inimesed", "kõik") == '<a href="kes-mida-teeb.html#i-tahvel">kõik</a>'
    assert abi.link(vaated, "inimesed", "oskused", "digi") == '<a href="kes-mida-teeb.html#digi">oskused</a>'


def test_inimeste_plokid_on_ulevaate_uksikasjades_uhe_korra(sait):
    h = sait[KES]
    assert kinni(h)[:4] == ["inimesed-tahvel", "inimesed-sada", "inimesed-kasutus-oskused", "andmed"]
    assert lahti(h) == ["tahvel", "ametid", "seisund", "alad", "ei-naita", "t-allikad"]
    idd = re.findall(r' id="([^"]+)"', h)
    assert len(idd) == len(set(idd)), sorted(i for i in set(idd) if idd.count(i) > 1)
    assert h.count('id="h-uksikasjad"') == 1
    # tahvli read viivad plokkidesse, mis on samal lehel
    tahvel = h.split('id="i-tahvel"')[1].split("</section>")[0]
    for a in re.findall(r'class="vt-ava"><a href="#([a-z0-9-]+)"', tahvel):
        assert f'id="{a}"' in h, a
    assert "Mis on kõigi 16–74-aastaste seis?" in h and "Statistikaamet võrdleb aastaid ise" in tahvel


def test_plokid_lehele_vajab_sihti_ja_ankrut(monkeypatch, tmp_path):
    V = json.loads((ehita.SIIN / "vaated.json").read_text(encoding="utf-8"))

    def proovi(muuda):
        W = copy.deepcopy(V)
        muuda(next(x for x in W["vaated"] if x["id"] == "inimesed"))
        (tmp_path / "vaated.json").write_text(json.dumps(W), encoding="utf-8")
        monkeypatch.setattr(ehita, "SIIN", tmp_path)
        try:
            return ehita.lae_vaated()
        finally:
            monkeypatch.undo()

    with pytest.raises(ehita.EhitusViga, match="olematule vaatele"):
        proovi(lambda v: v.update(plokid_lehele="puudub"))
    with pytest.raises(ehita.EhitusViga, match="ankur"):
        proovi(lambda v: v.pop("ankur"))
    assert next(x for x in proovi(lambda v: None) if x["id"] == "inimesed")["fail"] == KES


# ------------------------------------------------------------------ oskuste pealkiri: osakaal valdkonna kaupa

def test_oskuste_pealkiri_on_osakaal_valdkonna_kaupa():
    """Kadri 2.12.2026 11:44: „Kuulutustes on 31 jälgitud oskusest sagedasemad tehisaru ja automatiseerimine“ ei andnud infot
    (järjestus seire enda nimestikus). Pealkiri ütleb osakaalu, kus jagaja on sama valdkonna loetavad kuulutused."""
    osk = lambda k: [{"nimi": "Tehisaru", "kuulutusi": k}]  # noqa: E731
    O = {"valdkonniti": [{"nimi": "Infotehnoloogia", "loetavaid": 120, "oskused": osk(80)},
                         {"nimi": "Teenindus", "loetavaid": 400, "oskused": osk(4)},
                         {"nimi": "Müük", "loetavaid": 100, "oskused": osk(5)},
                         {"nimi": "Pangandus", "loetavaid": 20, "oskused": osk(9)}]}  # väike valdkond jääb välja
    AV = kv.ai_valdkonniti(O)
    assert kv.ai_valdkonniti_lause(AV) == "IT-kuulutustest 67% nimetab tehisaru, teistes suurtes valdkondades 1–5%"
    assert AV["suurim"] == ("Müük", 5, 100) and len(kv.ai_valdkonniti_lause(AV)) <= 80
    assert kv.ai_valdkonniti({"valdkonniti": O["valdkonniti"][:1]}) is None  # ainult IT: võrdlust pole
    assert kv.ai_valdkonniti({"valdkonniti": [{**O["valdkonniti"][0], "loetavaid": 50}] + O["valdkonniti"][1:]}) is None
    with pytest.raises(AndmeViga):
        kv.ai_valdkonniti({"valdkonniti": [{**O["valdkonniti"][0], "loetavaid": 100, "oskused": osk(101)}] + O["valdkonniti"][1:]})


def test_oskuste_plokk_utleb_et_jarjestus_kehtib_nimestiku_piires(A, sait):
    O = kv.oskused(A)
    if O is None:
        pytest.skip("koguja ei ole veel oskusi lugenud")
    V = kv.oskuste_vastus(O)
    n = sum(r["ruhm"] not in kv.YLDISED for r in O["oskused"])
    assert V["n"] == n and "loetavatest kuulutustest" in V["lause"] and "jälgitud" not in V["lause"]
    k = tekst(sait[SAMAS].split('id="oskused"')[1].split("</section>")[0])
    if V["uldoskused"]:
        assert f"Seire loendab {n} oskust ja tööriista ning eraldi {V['eraldi']}" in k
    else:  # kuni koguja üldoskusi ei loe, ütleb plokk, mida nimestikus ei ole
        assert f"Seire loendab {n} oskust ja tööriista; üldoskusi, nagu suhtlemisoskus ja meeskonnatöö, nende seas ei ole" in k
    assert "kehtib järjestus ainult nimestiku piires" in k
    # pealkirjad ei väida järjestust kõigi oskuste seas
    # 20.12.2026: kui loetavaid IT-kuulutusi on alla kv.SUUR_VALDKOND, ei ole IT osakaalu pealkirjas (vana pealkiri jääb)
    it_ees = "IT-kuulutustest" if kv.ai_valdkonniti(kv.oskused(A)) else "Tehisaru mainib"
    for f in (SAMAS,):  # 2.12.2026: ülevaateleht kadus
        h1 = tekst(re.search(r"<h1>(.*?)</h1>", sait[f], re.S).group(1))
        assert "älgitud oskus" not in h1 and it_ees in h1, f
    # ring 10: avalehel on suuna pealkiri esimesel uksel („Kus on võimalus?“)
    uks = tekst(sait["index.html"].split('id="uksed"')[1].split("</li>")[0])
    assert "älgitud oskus" not in uks and it_ees in uks


# ------------------------------------------------------------------ laiendatud nimestik: keeled ja üldoskused eraldi

def _laiendatud(A):
    """Andmed nii, nagu laiendatud koguja need kirjutab (Kadri 1.12.2026 kaardil „Lisa kõik leitud“): eesti keel,
    üldoskuste rühm ning uued oskused ja tööriistad."""
    B = copy.deepcopy(A)
    O = B["ai_kuulutused"]["oskused"]
    n = O["loetavaid"]
    O["oskused"] = [r for r in O["oskused"] if r["nimi"] not in ("Eesti keel", "Suhtlemisoskus", "Meeskonnatöö", "Automatiseerimine")]
    O["oskused"] += [{"nimi": "Eesti keel", "ruhm": "keeled", "kuulutusi": int(n * 0.7), "tooandjaid": 80},
                     {"nimi": "Suhtlemisoskus", "ruhm": "üldoskused", "kuulutusi": int(n * 0.16), "tooandjaid": 60},
                     {"nimi": "Meeskonnatöö", "ruhm": "üldoskused", "kuulutusi": int(n * 0.13), "tooandjaid": 40},
                     {"nimi": "Automatiseerimine", "ruhm": "töökorraldus", "kuulutusi": 1, "tooandjaid": 1}]
    return B


def test_uldoskused_on_eraldi_joonisel_ja_keeli_ei_ole(A, tmp_path):
    """Üldoskused on eraldi joonisel. Keeli ja juhiluba saidil ei ole (Kadri 2.12.2026), ka kui andmetes on."""
    if kv.oskused(A) is None:
        pytest.skip("koguja ei ole veel oskusi lugenud")
    B = _laiendatud(A)
    O = kv.oskused(B)
    V = kv.oskuste_vastus(O)
    assert V["uldoskused"] and V["eraldi"] == "üldoskusi" and V["eraldi_nim"] == "üldoskused"
    assert kv._eraldi(kv.oskused(_ilma_uldoskusteta(A))) == ("", "")
    assert "Eesti keel" not in {r["nimi"] for r in O["oskused"]}
    nimed = [r["nimi"] for r in V["koik"]]
    assert not {"Eesti keel", "Suhtlemisoskus", "Meeskonnatöö", "Inglise keel", "Juhiluba"} & set(nimed)
    assert V["n"] == sum(r["ruhm"] != "üldoskused" for r in O["oskused"])
    ehita.ehita(tmp_path, B)
    h = (tmp_path / SAMAS).read_text(encoding="utf-8")
    plokk = h.split('id="oskused"')[1].split("</section>")[0]
    j1 = plokk.split('aria-labelledby="g-oskused"')[1].split("</figure>")[0]
    j2 = plokk.split('aria-labelledby="g-yldised"')[1].split("</figure>")[0]
    assert "Eesti keel" not in j1 and "Suhtlemisoskus" not in j1 and "Tehisaru" in j1
    assert "Oskused ja tööriistad:" in tekst(j1) and f"{V['n']} jälgitu seast" in tekst(j1)
    assert j2.index("Suhtlemisoskus") < j2.index("Meeskonnatöö") and "Tehisaru" not in j2 and "Eesti keel" not in j2
    assert "Üldoskused" in tekst(j2) and "oma skaala" in tekst(j2)
    t = tekst(plokk)
    assert f"Seire loendab {V['n']} oskust ja tööriista ning eraldi üldoskusi." in t
    assert "nende seas ei ole" not in t and "sageli töö kirjeldus, mitte nõue" in t and "ET, kõne" not in t
    assert '<th scope="col">Üldoskused</th>' in plokk and not re.search(r"juhilu|eesti keel", t, re.I)
    ava = (tmp_path / "index.html").read_text(encoding="utf-8")
    for f in ("index.html", SAMAS):
        h1 = tekst(re.search(r"<h1>(.*?)</h1>", (tmp_path / f).read_text(encoding="utf-8"), re.S).group(1))
        assert "eesti keel" not in h1.lower() and "suhtlemisoskus" not in h1.lower() and len(h1.strip()) <= 80, f


def test_loendus_algab_uuesti_kui_nimestik_muutub():
    vana = {"kuupaev": "2026-12-03", "ajalugu": [{"kuupaev": "2026-12-01"}, {"kuupaev": "2026-12-03"}]}
    assert kv.loenduse_algus(vana) == "2026-12-01"
    uus = {"kuupaev": "2026-12-05", "nimestik": 2,
           "ajalugu": [{"kuupaev": "2026-12-01"}, {"kuupaev": "2026-12-04", "nimestik": 2}, {"kuupaev": "2026-12-05", "nimestik": 2}]}
    assert kv.loenduse_algus(uus) == "2026-12-04"
    assert kv.loenduse_algus({"kuupaev": "2026-12-05", "nimestik": 2, "ajalugu": [{"kuupaev": "2026-12-01"}]}) == "2026-12-05"


def _ilma_uldoskusteta(A):
    B = copy.deepcopy(A)
    O = B["ai_kuulutused"]["oskused"]
    O["oskused"] = [r for r in O["oskused"] if r["ruhm"] != "üldoskused"]
    return B


# ------------------------------------------------------------------ uudised: seitse päeva kohe, varasemad nupu taga

def test_uudistest_on_kohe_naha_seitse_paeva(sait):
    h = sait["uudised.html"]
    assert lehed_uudised.AVATUD_PAEVI == 7
    paneelid = [p for p in h.split('<div class="u-paevad">')[1:]]
    assert paneelid
    for p in paneelid:
        p = p.split('<div class="u-paevad">')[0]
        ees, _, taga = p.partition('<details class="kokku u-varem">')
        paevad = re.findall(r'data-paev="(\d{4}-\d\d-\d\d)"', ees)
        assert len(paevad) <= 7 and "u-kuu" not in ees
        if not taga:
            continue
        arv = int(re.search(r'<summary>Näita varasemaid uudiseid \(<span class="arv">(\d+)</span>\)</summary>', taga).group(1))
        sees = taga.split("</details>")[0]
        assert arv == len(re.findall(r"<li(?![^>]* hidden)[^>]*>", sees)) > 0
        vanad = re.findall(r'data-paev="(\d{4}-\d\d-\d\d)"', sees)
        if paevad and vanad:
            vahe = datetime.date.fromisoformat(max(paevad)) - datetime.date.fromisoformat(max(vanad))
            assert max(vanad) < min(paevad) and vahe.days >= 1


# ------------------------------------------------------------------ aastaarvud tulevad andmetest

def test_aastaarvud_tulevad_andmetest(sait):
    for f in ("kasvavad.py", "voimalus.py"):
        s = (JUUR / "sait" / f).read_text(encoding="utf-8")
        assert "lõpevad 2025" not in s and "2026. aasta sügisel" not in s and "2025. aasta kohta" not in s, f
    AR = kv.ametiryhmad()
    t = tekst(sait[TEINE])
    assert f"Aastaarvud lõpevad {AR['uusim']}. aastaga. Pärast seda teatatud koondamised ei ole neis sees." in t
    assert f"Aastaarvud lõpevad {AR['uusim']}. aastaga." in tekst(sait[SAMAS])  # „Mida need lehed ei näita?“
