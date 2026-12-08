"""Andmemuutuste logi talub uut rida (8.12.2026: Eurostat lisas ta-kulud EU27 2025 rea, run.py kirjutas vanaks
„uus rida“ ja raport kukkus float("uus rida") peal)."""
import sys
from pathlib import Path

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR))
sys.path.insert(0, str(JUUR / "raportid"))
import koosta  # noqa: E402
import run  # noqa: E402


def test_uus_rida_ja_tuhi_vaartus():
    assert koosta.muutuse_arv("uus rida") == "uus rida"
    assert koosta.muutuse_arv("") == "–"
    assert koosta.muutuse_arv(None) == "–"
    assert koosta.muutuse_arv("2.23") == koosta.arv(2.23)


def test_run_kirjutab_uue_rea_mida_raport_loeb():
    read = [{"geo": "EU27_2020", "time": "2025", "vaartus": 2.23}]
    m = run.leia_muutused("ta-kulud", read, {("EE", "2024"): "1.5"}, "2026-12-08")
    assert m and m[0]["vana"] == "uus rida"
    assert koosta.muutuse_arv(m[0]["vana"]) == "uus rida"
    assert koosta.muutuse_arv(m[0]["uus"]) == koosta.arv(2.23)
