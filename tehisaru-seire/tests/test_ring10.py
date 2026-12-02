"""Ring 10 (Kadri 2.12.2026).

1. 01:50: saidi põhisõnum on see, kuidas tehisaru meie igapäevaelu muudab ja mõjutab; oleme kõik jälgijad ja vaatame,
   mis saab, nii kaua, kui see on oluline.
2. 01:52: „Kus on võimalus?“ ülevaateleht kadus; menüü avab esimese suuna lehe."""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_ring10", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    k = tmp_path_factory.mktemp("ring10")
    ehita.ehita(k, andmekiht.lae())
    return {f.name: f.read_text(encoding="utf-8") for f in k.glob("*.html")}


def test_pohisonum_on_igapaevaelu_ja_jalgimine(sait):
    tut = re.search(r'<p class="tutvus">(.*?)</p>', sait["index.html"], re.S).group(1)
    assert "igapäevaelu" in tut and "jälgijad" in tut and "agendid" in tut and "kuhu saab liikuda" not in tut
    s = sait["saidist.html"]
    assert "igapäevaelu ja tööd muudab" in re.search(r"<h1>(.*?)</h1>", s, re.S).group(1)
    assert "oleme kõik jälgijad" in re.search(r'<p class="lead">(.*?)</p>', s, re.S).group(1)
    for f in ("index.html", "saidist.html", "too.html"):
        kirjeldus = re.search(r'<meta name="description" content="([^"]*)"', sait[f]).group(1)
        assert "igapäevaelu ja tööd muudab" in kirjeldus and "mudelid" in kirjeldus, f


def test_ulevaateleht_kadus_ja_vana_aadress_suunab(sait):
    """Kadri 2.12.2026 01:52: „kus on võimalus ülevaate leht on väga õnnetu, kaota see ära“. Menüü avab esimese suuna lehe,
    vana aadress suunab sinna ja „Mida need lehed ei näita?“ on seal klõpsu taga."""
    samas = "voimalus-samas-ametis.html"
    vana = sait["kus-on-voimalus.html"]
    assert f"url={samas}" in vana and "<h1" not in vana and "<main" not in vana
    for f in ("index.html", samas, "saidikaart.html"):
        assert 'href="kus-on-voimalus.html"' not in sait[f], f
    assert f'<a href="{samas}" aria-current="page">Kus on võimalus?</a>' in sait[samas]
    h = sait[samas]
    assert h.index('id="umberjaotus"') < h.index('id="ei-naita"') and "Lehed ei anna nõu" in h


def test_avaleht_tehnika_ees_ja_eesti_esimesena(sait):
    """Kadri 2.12.2026 01:59 „fookus peab olema ikka tehnilisem tervel saidil“ ja kaart „A: töö tehnika ette“: pealkiri on Eesti
    IT-kuulutustest, maailma tööriistad ja mudelid tulevad pärast, inimeste kasutus on üks rida."""
    h = sait["index.html"]
    main = h[h.index("<main"):h.index("</main>")]
    h1 = re.sub(r"<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", h, re.S).group(1))
    assert "Eesti IT-tööandjat" in h1 and len(h1) <= 80 and h1.count("töö") <= 1
    assert main.index('id="kuulutused"') < main.index('id="tooriistad"') < main.index('id="mudelid"') < main.index('id="kasutajad"')
    # 2.12.2026 (uus kujundus, laborivariant A): tööriistad ja mudelid on „Täna“ rea numbrid, maailm on nimetatud
    assert "kogu maailm" in main.split('id="tooriistad"')[1].split("</div>")[0]


def test_koondamise_pohjus_ei_anna_silti_ega_varvi(sait):
    """Kadri 2.12.2026 00:54 (ring 8): ettevõtte enda öeldud põhjus ei ole tõend. Ring 8 jättis ajatelje värvi ja
    „tehisaru on põhjus“ sildid avalehele ja uudiste lehele; ring 10 võttis need ära."""
    for f in ("index.html", "uudised.html", "too.html"):
        t = re.sub(r"<[^>]+>", " ", sait[f])
        for s in ("nimetab tehisaru põhjusena", "tehisaru on põhjus", "tehisaru on üks põhjus", "tehisaru ei ole põhjus", "kaudne seos tehisaruga",
                  "tehisaru otsene põhjus", "tehisaru üks põhjus"):
            assert s not in t, (f, s)
        # Ring 18 (uudiste koguja 2.12.2026 13:01): uudiste lehe koondamisridadel olid veel tehisaru rolli sildid teise sõnastusega.
        # Silte ei ole ühtegi; uudise enda kokkuvõttes võib „tehisaru ei mainita“ olla, sest see kirjeldab uudist.
        sildid = re.findall(r'class="u-t[^"]*"[^>]*>([^<]*)<', sait[f])
        assert not [x for x in sildid if x.startswith("tehisaru")], (f, sorted(set(x for x in sildid if x.startswith("tehisaru"))))
        assert "ar-nim" not in sait[f], f
