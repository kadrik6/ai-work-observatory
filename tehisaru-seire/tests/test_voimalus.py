"""Leht „Kus on võimalus?“, plokkide laenamine vaadete vahel ja uus avaleht (uus ülesehitus, 2. samm, Kadri 30.11.2026).

Kontrollib nelja asja: plokk on saidil ühes kohas ja vana ankur viib uuele lehele; suuna lehtede numbrid tulevad
andmetest; leht ei anna nõu ega võrdle võrreldamatuid aastaid; toetuste käsitsi seis on kontrollitud ja dateeritud.
"""
import datetime
import json
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(JUUR / "sait"))
import abi  # noqa: E402
import andmekiht  # noqa: E402
import voimalus  # noqa: E402
from komponendid import AndmeViga, pr  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_voimalus", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

# Kadri 2.12.2026 01:52: ülevaateleht kadus; menüü avab esimese suuna lehe ja vana aadress suunab sinna
YLD, SAMAS, TEINE, OMA = voimalus.F_SAMAS, voimalus.F_SAMAS, voimalus.F_TEINE, voimalus.F_OMA


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="module")
def sait(A, tmp_path_factory):
    kaust = tmp_path_factory.mktemp("voimalus")
    return {f: (kaust / f).read_text(encoding="utf-8") for f in ehita.ehita(kaust, A)}


def tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h).replace(" ", " "))


def pealeht(h):
    return h[h.index("<main"):h.index("</main>")]


def h1(h):
    return tekst(re.sub(r"<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", h, re.S).group(1))).strip()


def juht(h):
    """Pealkiri koos juhtlõiguga (lead): pikk pealkiri jaguneb „ ¦ “ kohalt kaheks."""
    m = re.search(r'<h1>(.*?)</h1>\s*(?:<p class="lead">(.*?)</p>)?', h, re.S)
    return tekst(re.sub(r"<[^>]+>", "", m.group(1) + " " + (m.group(2) or ""))).strip()


# ------------------------------------------------------------------ plokkide laenamine

def _vaade(vid, fail, jaotised):
    return {"id": vid, "fail": fail, "h1": "Pealkiri", "alamlehed": [{"fail": fail, "nimi": "Leht", "jaotised": jaotised}]}


def test_laenatud_plokk_on_votja_lehel_ja_mitte_andja_lehel():
    A = {"_laenatud": {"a:x"}, "_plokid": {}}
    andja = abi.jaga(A, _vaade("a", "a.html", ["y"]), "", [], [("x", [("x", "X")], '<section id="x">iks</section>'),
                                                                   ("y", [("y", "Y")], '<section id="y">igrek</section>')])
    assert 'id="y"' in andja.lehed["a.html"] and 'id="x"' not in andja.lehed["a.html"]
    votja = abi.jaga(A, _vaade("b", "b.html", ["a:x", "z"]), "", [], [("z", [("z", "Z")], '<section id="z">zett</section>')])
    assert votja.lehed["b.html"].index('id="x"') < votja.lehed["b.html"].index('id="z"')


def test_laenamise_vead_peatavad_ehituse():
    A = {"_laenatud": {"a:x"}, "_plokid": {}}
    with pytest.raises(AndmeViga, match="ei ole veel ehitatud"):  # andja peab olema ehitatud enne võtjat
        abi.jaga(A, _vaade("b", "b.html", ["a:x"]), "", [], [])
    abi.jaga(A, _vaade("a", "a.html", ["y"]), "", [], [("x", [], "<p>x</p>"), ("y", [], "<p>y</p>")])
    with pytest.raises(AndmeViga, match="sellist plokki pole"):
        abi.jaga(A, _vaade("b", "b.html", ["a:olematu"]), "", [], [])
    # tühi laenatud plokk (andmeid pole) jääb lehelt välja, ehitus ei peatu
    A2 = {"_laenatud": {"a:x"}, "_plokid": {}}
    abi.jaga(A2, _vaade("a", "a.html", ["y"]), "", [], [("x", [], " "), ("y", [], "<p>y</p>")])
    assert abi.jaga(A2, _vaade("b", "b.html", ["a:x", "z"]), "", [], [("z", [], "<p>z</p>")]).lehed["b.html"].count("<p>") == 1


def test_iga_laenatud_plokk_on_saidil_uhes_kohas(sait):
    vaated = ehita.lae_vaated()
    laenud = abi.laenud([v for v in vaated if v["olek"] == "valmis"])
    assert {"too:ai-tood", "too:kiirus", "too:vabad", "too:ettevotlus"} <= laenud and "too:portaalid" not in laenud
    for ankur, leht in (("ai-kuulutused", SAMAS), ("ulesanded", SAMAS), ("vabad-kohad", TEINE), ("ettevotlus", OMA)):
        kus = [f for f, h in sait.items() if f.endswith(".html") and f'id="{ankur}"' in h]
        assert kus == [leht], (ankur, kus)


def test_vana_ankur_viib_uuele_lehele(sait):
    """Jagatud link too.html#vabad-kohad: plokk kolis, sait.js viib lugeja õigele lehele (ehita.KOLINUD_ANKRUD)."""
    for leht, kaart in ehita.KOLINUD_ANKRUD.items():
        lehel = json.loads(re.search(r'<script type="application/json" id="kolinud">(.*?)</script>', sait[leht]).group(1))
        assert lehel == kaart
        for ankur, uus in kaart.items():
            sihtleht, _, uus_ankur = uus.partition("#")
            assert f'id="{ankur}"' not in sait[leht] and f'id="{uus_ankur or ankur}"' in sait[sihtleht], (leht, ankur)
    assert "kolinud" not in sait[TEINE]
    # ankur, mis sai uue nime: teemalehe vana väite- ja reegliploki link viib samal lehel viiteploki juurde
    assert ehita.KOLINUD_ANKRUD["too.html"]["t-vaited"] == "too.html#t-viited"
    assert ehita.KOLINUD_ANKRUD["hanked.html"]["t-reeglid"] == "hanked.html#t-viited"
    js = (JUUR / "sait" / "sait.js").read_text(encoding="utf-8")
    assert "getElementById('kolinud')" in js and "location.replace(uus.indexOf('#') < 0 ? uus + '#' + a : uus)" in js
    # vigane kaart peatab ehituse: ankur, mis on vanal lehel alles
    with pytest.raises(ehita.EhitusViga, match="alles"):
        siht = '<p id="t-viited"></p>' + "".join(f'<p id="{x}"></p>' for x in ehita.KOLINUD_ANKRUD["too.html"])
        ehita.kolinud_ankrud({"too.html": '<p id="vabad-kohad"></p></body>', SAMAS: siht, TEINE: siht, OMA: siht})


# ------------------------------------------------------------------ leht „Kus on võimalus?“

def test_menuu_ja_kolm_lehte(sait):
    for f in (SAMAS, TEINE, OMA):
        assert f'<a href="{SAMAS}" aria-current="page">Kus on võimalus?</a>' in sait[f], f
        assert len(h1(sait[f])) <= 80, (f, h1(sait[f]))
    # Kadri 2.12.2026 01:52: ülevaateleht („väga õnnetu“) kadus; vana aadress suunab esimesele suuna lehele
    assert ehita.VANAD_AADRESSID["kus-on-voimalus.html"] == SAMAS and "kus-on-voimalus.html" not in sait
    assert 'id="samas-ametis"' not in sait[SAMAS]  # suunamislehe sisu kontrollib test_ring10


def test_pealkirjade_numbrid_tulevad_andmetest(A, sait):
    import too_tahvel
    D = too_tahvel.Andmed(A)
    K = voimalus.kuulutused(A)
    _, _, kasv = voimalus.alustajad()
    vabu = voimalus._arvt(D.v_n)  # neljakohaline arv on rühmitamata (keeletoimetus 20.12.2026)
    # 1.12.2026 (otsus O1): kui koguja loeb oskusi, algab pealkiri oskustest; vabad ametikohad ja uued ettevõtted on
    # samas pealkirjas või juhtlõigus. Numbrid tulevad ikka andmetest.
    import kasvavad
    O = kasvavad.oskused(A)
    AV = kasvavad.ai_valdkonniti(O) if O is not None else None
    if AV is None:
        assert f"Tehisaru mainib {K['mainib']} kuulutust" in juht(sait[SAMAS])
    else:  # Kadri 2.12.2026 11:44: osakaal valdkonna kaupa, mitte järjestus seire nimestikus
        assert h1(sait[SAMAS]) == kasvavad.ai_valdkonniti_lause(AV)
        it_k, it_n = AV["it"]
        assert f"IT-s {it_k} kuulutust {it_n}-st" in juht(sait[SAMAS]) and "tehisaru- ja andmeametite kuulutused" in juht(sait[SAMAS])
    # 30.11.2026: suuna „Teine amet“ pealkiri ütleb, mis ametirühm kasvas; vabad ametikohad on juhtlõigus
    import kasvavad
    AR = kasvavad.ametiryhmad()
    suurim = kasvavad.kasvavad_vastus(AR)["kasv"][0]
    assert kasvavad._tuh(suurim["d"]) in h1(sait[TEINE]) and kasvavad._vaike(suurim["nimi"]).split(",")[0] in h1(sait[TEINE])
    teine = tekst(pealeht(sait[TEINE]))
    assert f"Vabu ametikohti on {vabu}" in teine and ("vähem" if D.v_muut < 0 else "rohkem") in teine
    assert f"{pr(kasv)}% rohkem" in h1(sait[OMA])
    # arv ei murdu telefonis kahele reale (sidumistühik)
    assert f"{int(round(D.v_n)):,}".replace(",", "\u00a0") in sait[TEINE]


def test_leht_ei_anna_nou_ja_utleb_mida_ei_naita(sait):
    for f in (YLD, SAMAS, TEINE, OMA):
        t = tekst(pealeht(sait[f])).lower()
        for sona in ("soovitame", "peaksid", "peaksite", "tasub ", "parim valik", "mahajää"):
            assert sona not in t, (f, sona)
    y = tekst(sait[SAMAS])  # „Mida need lehed ei näita?“ on esimese suuna lehel klõpsu taga
    assert "Lehed ei anna nõu" in y and "Lehed ei ütle, mis suund on õige" in y
    assert "Kuulutused on ühest portaalist" in y and "registreerimisel ei küsita põhjust" in y


def test_ettevotete_aastamuutus_on_2024_2025(A, sait):
    """Statistikaameti IT1490 (2026, EMTAK 2025) ei ole võrreldav IT149-ga (EMTAK 2008): kasv on 2024 → 2025."""
    ALA = voimalus.kiireim_ala(A)
    if not ALA:
        pytest.skip("rühmade andmeid (sisu/ryhmad.csv) pole")
    assert (ALA["y0"], ALA["y1"]) == ("2024", "2025") or (int(ALA["y0"]), int(ALA["y1"])) == (2024, 2025)
    t = tekst(pealeht(sait[TEINE]))
    assert "2024 → 2025" in t and "2025 → 2026" not in t
    assert ALA["nimi"] in tekst(sait[TEINE])


def test_vaide_ettevotluse_kohta_naitab_piiri(sait):
    """Kadri 29.11.2026: „see elavdab rohkem ettevõtlust“. Väide on lehel kontrollitavana: mis on teada ja mida see ei näita."""
    v = sait[OMA].split('id="vaide"')[1].split("</section>")[0]
    t = tekst(v)
    assert "Mis on veel teada" in t and "Mida see ei näita" in t  # ring 6: peamine on joonisel, loend lisab ülejäänu
    assert "e-residentide" in t.lower() and "Registreerimisel ei küsita põhjust" in t
    assert "ER033" in v and "TKS05" in v and 'href="https://' in v
    assert "seega" not in t.lower()  # järeldust, mida andmed ei kanna, ei tehta


def test_toetuste_seis_on_kasitsi_fail_kuupaevaga(sait, tmp_path, monkeypatch):
    J = json.loads((JUUR / "sait" / "sisu" / "toetused.json").read_text(encoding="utf-8"))
    t = sait[OMA].split('id="toetused"')[1].split("</section>")[0]
    for r in J["toetused"]:
        assert r["seis"] in ("avatud", "suletud", "lõppenud") and r["url"].startswith("https://")
        datetime.date.fromisoformat(r["kontrollitud"])
        assert f'href="{r["url"]}"' in t and r["nimi"] in t and r["seis"].capitalize() in t
    # tegevuslink (toetus) on ainult küsimuse „Kus on võimalus?“ lehtedel
    for f, h in sait.items():
        if f.endswith(".html") and f not in (YLD, OMA):
            assert all(r["url"] not in h for r in J["toetused"]), f
    read, avatud, vanim, vana = voimalus.toetused(tana=datetime.date.fromisoformat(max(r["kontrollitud"] for r in J["toetused"])))
    assert not vana and len(read) == len(J["toetused"]) and len(avatud) == sum(r["seis"] == "avatud" for r in J["toetused"])
    hiljem = datetime.date.fromisoformat(vanim) + datetime.timedelta(days=voimalus.TOETUS_VANA_PAEVI + 1)
    assert voimalus.toetused(tana=hiljem)[3]  # üle 14 päeva vana kontroll saab märkuse
    # tundmatu seis peatab ehituse
    (tmp_path / "toetused.json").write_text(json.dumps({"toetused": [{**J["toetused"][0], "seis": "võib-olla"}]}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(voimalus, "SISU", tmp_path)
    with pytest.raises(AndmeViga, match="seis peab olema"):
        voimalus.toetused()


# ------------------------------------------------------------------ avaleht

def test_avalehe_neli_ust_on_menuu_kusimused(A, sait):
    """Otsus O9: avalehel on neli ust; iga ukse tekst on menüü küsimus ja vastus on sihtlehe pealkirja esimene pool."""
    u = sait["index.html"].split('id="uksed"')[1].split("</section>")[0]
    uksed = re.findall(r'<li><a href="([^"]+)"><span class="uks-k">(.*?)</span><span class="uks-v">(.*?)</span></a></li>', u)
    # 1.12.2026 (otsus O1): „Kus on võimalus?“ on esimene uks, sest lugeja otsus on „mis oskust arendada“
    assert [k for _, k, _ in uksed] == ["Kus on võimalus?", "Mis muutub?", "Kes mida teeb?", "Mida riik ja EL otsustavad?"]
    menuu = re.search(r'<ul class="menu">(.*?)</ul>', sait["index.html"], re.S).group(1)
    for fail, kys, vastus in uksed:
        assert f'<a href="{fail}">{kys}</a>' in menuu
        # ring 10: „Kes mida teeb?“ vastuse numbrid on avalehel plokis „Kes kasutab?“, seega uksel on menüü küsimus
        oodatud = next(v["kusimus"] for v in json.loads((JUUR / "sait" / "vaated.json").read_text(encoding="utf-8"))["vaated"] if v["fail"] == fail) if fail == "kes-mida-teeb.html" else h1(sait[fail])
        assert tekst(vastus).strip() and tekst(vastus).strip() == oodatud, fail
    # avaleht on kõigile avatud ametite töötajatele: pealkiri ei ole ainult arendajate kohta
    # ring 10 (Kadri 2.12.2026, „A: töö tehnika ette“): pealkiri on Eesti IT-kuulutustest; oskuste lause on esimesel uksel
    assert "arendaja" not in h1(sait["index.html"]).lower() and "Eesti IT-tööandjat" in h1(sait["index.html"])
    assert 'class="tn-rida"' not in sait["index.html"]
    import kasvavad
    if kasvavad.oskused(A) is not None:
        # 20.12.2026: alla kasvavad.SUUR_VALDKOND loetava IT-kuulutusega päeval on uksel vana pealkiri
        it_ees = "IT-kuulutustest" if kasvavad.ai_valdkonniti(kasvavad.oskused(A)) else "Tehisaru mainib"
        assert uksed[0][0] == YLD and it_ees in tekst(uksed[0][2]) and "jälgitud" not in tekst(uksed[0][2])
