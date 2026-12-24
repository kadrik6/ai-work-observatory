"""Avaliku saidi tervisekontroll ja allikalinkide kontroll (tervis/), ilma võrguta (24.12.2026)."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "tervis"))

import lingid  # noqa: E402
import tervis  # noqa: E402

NYYD = dt.datetime(2026, 12, 24, 12, 0, tzinfo=dt.timezone.utc)
A, B = "a" * 40, "b" * 40


class GH:
    def __init__(self, sha=A, aeg="2026-12-24T06:00:00Z", vordlus="identical", statistika="2026-12-24T06:00:00Z"):
        self.sha, self.aeg, self.vordlus, self.statistika = sha, tervis.aeg_utc(aeg), vordlus, statistika

    def viimane_saidi_commit(self):
        return self.sha, self.aeg

    def vordle(self, alus, siht):
        return self.vordlus

    def viimane_onnestunud(self, too):
        return tervis.aeg_utc(self.statistika) if self.statistika else None


def laadija(muuda=None):
    lehed = {"/": (200, {"content-security-policy": "default-src 'self'"}, b"<html><h1>Seire</h1>"),
             "/uudised.xml": (200, {}, b"<feed><updated>2026-12-23T12:00:00+02:00</updated></feed>"),
             "/versioon.json": (200, {}, json.dumps({"commit": A}).encode())}
    lehed.update(muuda or {})
    return lambda url: lehed.get(url.replace("https://x", ""), (200, {}, b"ok"))


def test_terve_sait_on_korras():
    assert tervis.kontrolli("https://x", laadija(), GH(), NYYD) == []


def test_leht_ei_avane_ja_turvapais_puudub():
    v = tervis.kontrolli("https://x", laadija({"/numbrid": (404, {}, b""), "/": (200, {}, b"<h1>")}), GH(), NYYD)
    assert any("/numbrid ei avane (vastus 404)" in x for x in v)
    assert any("Content-Security-Policy" in x for x in v)


def test_vanad_uudised():
    vana = {"/uudised.xml": (200, {}, b"<feed><updated>2026-12-17T12:00:00+02:00</updated></feed>")}
    v = tervis.kontrolli("https://x", laadija(vana), GH(), NYYD)
    assert len(v) == 1 and "7 päeva vana" in v[0]


def test_vercel_ei_avaldanud_uut_muudatust():
    # main'is on saidimuudatus B, mis on üle 3 tunni vana, aga avaldatud on endiselt A
    v = tervis.kontrolli("https://x", laadija(), GH(sha=B, aeg="2026-12-24T07:00:00Z", vordlus="ahead"), NYYD)
    assert len(v) == 1 and "Vercel pole avaldanud" in v[0] and "bbbbbbb" in v[0]
    # värske muudatus: Vercel võib veel ehitada
    assert tervis.kontrolli("https://x", laadija(), GH(sha=B, aeg="2026-12-24T11:00:00Z", vordlus="ahead"), NYYD) == []
    # avaldatud on uuem kui viimane saidimuudatus (nt Kadri commit ilma saidi muutuseta): korras
    assert tervis.kontrolli("https://x", laadija(), GH(sha=B, aeg="2026-12-24T07:00:00Z", vordlus="behind"), NYYD) == []


def test_versioon_puudub():
    v = tervis.kontrolli("https://x", laadija({"/versioon.json": (404, {}, b"")}), GH(), NYYD)
    assert len(v) == 1 and "versioon.json" in v[0]


def test_statistikatoo_pole_kaks_paeva_onnestunud():
    v = tervis.kontrolli("https://x", laadija(), GH(statistika="2026-12-22T06:00:00Z"), NYYD)
    assert len(v) == 1 and "sait-andmed" in v[0]
    assert "kunagi" in tervis.kontrolli("https://x", laadija(), GH(statistika=None), NYYD)[0]


def test_kontrolli_paring_ei_kanna_isikuandmeid():
    assert not re.search(r"@|kadri", tervis.KLIENT + lingid.KLIENT, re.I)


def test_lingid_jatavad_oma_saidi_ja_aeguvad_kuulutused_valja(tmp_path):
    (tmp_path / "a.html").write_text(
        '<a href="https://www.tehisaruseire.ee/x">o</a><a class="k" href="https://www.cv.ee/et/vacancy/1">k</a>'
        '<a href="https://andmed.stat.ee/et/stat/PA001#t">s</a><a href="https://doi.org/10.1/x?a=1&amp;b=2">d</a>', encoding="utf-8")
    assert lingid.lingid(tmp_path) == {"https://andmed.stat.ee/et/stat/PA001": ["a.html"], "https://doi.org/10.1/x?a=1&b=2": ["a.html"]}


def test_surnud_on_ainult_kindel_ja_korduv_viga():
    tulemused = {"https://a/404": 404, "https://b/403": 403, "https://c/kadunud": -1, "https://d/ajutine": 404, "https://e/500": 500}
    teine = {"https://a/404": 404, "https://c/kadunud": -1, "https://d/ajutine": 200}
    assert lingid.surnud(tulemused, teine.get) == {"https://a/404": 404, "https://c/kadunud": -1}
