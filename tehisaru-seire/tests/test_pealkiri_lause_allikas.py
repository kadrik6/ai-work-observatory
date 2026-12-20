"""Pealkiri, lause ja allikas on igal teemalehel samas kohas ja lühikesed (Kadri 9.12.2026: pealkiri peab olema
„piisavalt informatiivne ja samas mitte liiga pikk“; leht ei tohi olla nii täis, et kõige olulisem jääb kahe silma vahele).

Reegel:
  - pealkiri (h1) on kuni 80 märki ja selles on number või arvsõna;
  - pealkirja all on kuni kaks lauset ja kuni 230 märki;
  - nende all on üks allikarida, milles on link algallikale;
  - pealkirja all ei ole teise riigi uuringut (Eesti ees, Kadri 30.11.2026); erand on lehed, mis ongi maailma kohta.
"""
import html
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
import kest  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_pealkiri", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

LEHED = ["too.html", "too-minu-amet.html", "kes-mida-teeb.html", "kontoritoo.html", "too-toovahendid.html", "oppijad.html",
         "voimalus-samas-ametis.html", "voimalus-teine-amet.html", "voimalus-oma-ettevote.html", "mudelid.html"]
MAAILM = {"too-toovahendid.html", "mudelid.html"}  # lehe teema ongi maailma tööriistad ja mudelid
ARVSONA = r"\d|pool |kolmandik|veerand|iga (teine|kolmas|neljas|viies)"
VOORAD = ["USA", "Taani", "Soome", "Rootsi", "Türgi", "Saksamaa", "Indeed", "Anthropic"]


def tekst(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def lauseid(t):
    """Lause lõpeb punktiga, millele järgneb suur algustäht või teksti lõpp; „2026. aastal“ ei ole lause lõpp."""
    return len(re.findall(r"[.!?](?=\s+[A-ZÕÄÖÜŠŽ0-9„]|$)", re.sub(r"\d{4}\. aasta", "AASTA", t)))


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    valja = tmp_path_factory.mktemp("sait")
    ehita.ehita(valja, andmekiht.lae())
    return {f: (valja / f).read_text(encoding="utf-8") for f in LEHED}


def pea(h):
    m = re.search(r'<h1>(.*?)</h1>\s*<p class="lead">(.*?)</p>\s*<p class="allikas pea-allikas">(.*?)</p>', h, re.S)
    return m.groups() if m else None


@pytest.mark.parametrize("fail", LEHED)
def test_pealkiri_lause_ja_allikas(sait, fail):
    osad = pea(sait[fail])
    assert osad, f"{fail}: pealkirja all peab olema lause ja selle all allikarida"
    h1, lause, allikas = osad
    assert len(tekst(h1)) <= 80, (fail, len(tekst(h1)), tekst(h1))
    assert re.search(ARVSONA, tekst(h1)), (fail, "pealkirjas pole numbrit", tekst(h1))
    assert "<b>" in h1, (fail, "pealkirjas pole fookust")
    t = tekst(lause)
    assert lauseid(t) <= 2 and len(t) <= 230, (fail, lauseid(t), len(t), t)
    assert not t.startswith("Leht näitab"), (fail, "lause kirjeldab lehte, mitte numbrit")
    assert allikas.startswith("Allikas: ") and '<a href="https://' in allikas and "&lt;" not in allikas, (fail, allikas)
    if fail not in MAAILM:
        assert not [s for s in VOORAD if s in t or s in tekst(h1)], (fail, "pealkirja all on teise riigi number", t)


def test_samas_ametis_pealkiri_ka_siis_kui_it_kuulutusi_on_liiga_vahe(tmp_path):
    """20.12.2026: loetavaid IT-kuulutusi oli 99 (piir 100) ja igapäevane ehitus kukkus. Pealkiri, lause ja allikas
    peavad siis samuti olema paigas; lause ütleb, miks valdkondade osa ei ole."""
    import copy
    import kasvavad
    A = copy.deepcopy(andmekiht.lae())
    O = A["ai_kuulutused"]["oskused"]
    it = next(f for f in O["valdkonniti"] if f["nimi"] == "Infotehnoloogia")
    it["loetavaid"] = kasvavad.SUUR_VALDKOND - 1
    for r in it["oskused"]:
        r["kuulutusi"] = min(r["kuulutusi"], it["loetavaid"])
    assert kasvavad.ai_valdkonniti(kasvavad.oskused(A)) is None
    ehita.ehita(tmp_path, A)
    osad = pea((tmp_path / "voimalus-samas-ametis.html").read_text(encoding="utf-8"))
    assert osad, "pealkirja all peab olema lause ja selle all allikarida"
    h1, lause, allikas = osad
    assert len(tekst(h1)) <= 80 and "<b>" in h1 and re.search(ARVSONA, tekst(h1)), tekst(h1)
    t = tekst(lause)
    assert lauseid(t) <= 2 and len(t) <= 230, (lauseid(t), len(t), t)
    assert f"Loetavaid IT-kuulutusi oli {it['loetavaid']}" in t and "Katsetes" not in t, t
    assert allikas.startswith("Allikas: ") and "cv.ee" in allikas, allikas


def test_allikarida_on_enne_sakke(sait):
    """Alamlehtede sakid tulevad pärast allikarida, mitte lause ja allika vahele."""
    for fail in LEHED:
        h = sait[fail]
        i, j = h.index('class="allikas pea-allikas"'), h.find('<nav class="alam"')
        assert j == -1 or i < j, fail


def test_lyhenda_pealkirjad_eraldab_allika():
    from pealkiri import taida
    mall = taida("Lühike ¦ detail ¶ [Amet & Co](https://x.ee/a?b=1&c=2), 1.1.2026", {})
    assert '<a href="https://x.ee/a?b=1&amp;c=2">Amet &amp; Co</a>' in mall
    proov = kest.lyhenda_pealkirjad('<h1>Lühike ¦ detail ¶ <a href="https://x.ee">Amet</a>, 1.1.2026</h1>\n<p class="lead">Lead.</p>')
    assert proov == ('<h1>Lühike</h1>\n<p class="lead">Detail. Lead.</p>\n'
                     '    <p class="allikas pea-allikas">Allikas: <a href="https://x.ee">Amet</a>, 1.1.2026.</p>')
    with pytest.raises(ValueError):
        kest.lyhenda_pealkirjad("<h2>Pealkiri ¶ allikas</h2>")


def test_too_pealkiri_peatub_kui_number_ei_klapi(monkeypatch):
    """„Pool“ ja „kolmandik“ on sõnad, mis peavad andmetega klappima; muidu ehitus peatub."""
    import lehed_teemad
    A = andmekiht.lae()
    h0, h = andmekiht.tooalane_hoivatutest(A)
    monkeypatch.setattr(lehed_teemad.andmed, "tooalane_hoivatutest", lambda A: (h0, {**h, "vaartus": 61.0}))
    with pytest.raises(andmekiht.AndmeViga):
        lehed_teemad.too_h1(A)
    monkeypatch.setattr(lehed_teemad.andmed, "tooalane_hoivatutest", lambda A: ({**h0, "vaartus": 41.0}, h))
    with pytest.raises(andmekiht.AndmeViga):
        lehed_teemad.too_h1(A)
