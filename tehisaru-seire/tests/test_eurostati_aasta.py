"""Eurostati ja Statistikaameti aastad: sait peab ehituma mõlemas seisus (21.12.2026).

Statistikaamet avaldab aasta N numbri septembris, Eurostat sama aasta detsembris. Sügisel on Eurostat seega aasta taga;
pärast detsembrit on samal aastal kaks kirjet. 17.12.2026 avaldas Eurostat 2026. aasta andmed ja igapäevane uuendus
(sait-andmed) jäi seisma, sest kood eeldas, et Eurostat on alati aasta taga. Need testid hoiavad mõlemat seisu:
tehisandmetega (mõlemad seisud) ja päris andmetega (praegune seis).
"""
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(JUUR / "sait"))
sys.path.insert(0, str(JUUR / "sait2"))
import andmekiht  # noqa: E402
import kes_mida_teeb as kmt  # noqa: E402

IN, TOO = "inimeste-tehisaru-kasutus", andmekiht.TOOALANE
URL = "https://naide.ee/allikas"


def _v(naitaja, aasta, vaartus, klass, allikas, geo="EE"):
    return andmekiht._vaatlus(naitaja, geo, aasta, vaartus, "", "m-" + naitaja, klass, allikas, URL, "2026-12-17")


def _seis(eurostat_sama_aasta):
    """Tehisandmed: Statistikaametil on 2026, Eurostatil kas 2025 (sügis) või 2025 ja 2026 (pärast detsembrit)."""
    read = [_v(IN, 2025, 46.64, "alus", "Eurostat, isoc_ai_iaiu"),
            _v(IN, 2026, 65.0, "sama", "Statistikaamet, tabel IT71"),
            _v(TOO, 2025, 25.12, "alus", "Eurostat, isoc_ai_iaiu"),
            _v("inimeste-tehisaru-kasutus-too", 2026, 36.9, "sama", "Statistikaamet, tabel IT71")]
    if eurostat_sama_aasta:
        # Eurostati kirje on loendis Statistikaameti omast eespool, nagu päris andmetes (lae() loeb Eurostati esimesena)
        read = [_v(IN, 2026, 64.97, "alus", "Eurostat, isoc_ai_iaiu"), _v(TOO, 2026, 36.93, "alus", "Eurostat, isoc_ai_iaiu")] + read
    return {"vaatlused": read}


@pytest.mark.parametrize("sama_aasta", [False, True], ids=["Eurostat aasta taga", "Eurostat samal aastal"])
def test_eesti_oma_number_tuleb_statistikaametist_molemas_seisus(sama_aasta):
    A = _seis(sama_aasta)
    oma = andmekiht.eesti_oma(A, IN)
    assert (oma["aasta"], oma["vaartus"]) == (2026, 65.0)
    assert oma["allikas"].startswith("Statistikaamet")
    # ELi võrdluse jaoks jääb Eurostati kirje: sügisel aasta varasem, pärast detsembrit sama aasta
    el = andmekiht.leia(A, IN, "EE", "uusim:alus")
    assert (el["aasta"], el["allikas"][:8]) == (2026 if sama_aasta else 2025, "Eurostat")


def test_eesti_oma_ilma_statistikaametita_on_uusim_kirje():
    A = {"vaatlused": [_v(IN, 2025, 46.64, "alus", "Eurostat, isoc_ai_iaiu"), _v(IN, 2026, 64.97, "alus", "Eurostat, isoc_ai_iaiu")]}
    assert andmekiht.eesti_oma(A, IN)["vaartus"] == 64.97


@pytest.mark.parametrize("sama_aasta", [False, True], ids=["Eurostat aasta taga", "Eurostat samal aastal"])
def test_aastane_muutus_on_kahe_jarjestikuse_aasta_vahel(sama_aasta):
    A = _seis(sama_aasta)
    oma = andmekiht.eesti_oma(A, IN)
    eel = andmekiht.aasta_varem(A, oma)
    assert (eel["aasta"], eel["vaartus"], eel["klass"]) == (2025, 46.64, "alus")
    assert round(oma["vaartus"] - eel["vaartus"]) == 18


def test_aasta_varem_peatab_ehituse_kui_eelmist_aastat_pole():
    A = {"vaatlused": [_v(IN, 2024, 30.0, "alus", "Eurostat, isoc_ai_iaiu"), _v(IN, 2026, 65.0, "sama", "Statistikaamet, tabel IT71")]}
    with pytest.raises(andmekiht.AndmeViga, match="kahte järjestikust"):
        andmekiht.aasta_varem(A, andmekiht.eesti_oma(A, IN))


def test_aasta_varem_ei_vorrelda_vorreldamatut_klassi():
    A = {"vaatlused": [_v(IN, 2025, 46.64, "alus", "Eurostat, isoc_ai_iaiu"), _v(IN, 2026, 22.2, "osaliselt", "Statistikaamet, tabel IT1490")]}
    with pytest.raises(andmekiht.AndmeViga):
        andmekiht.aasta_varem(A, andmekiht.vali(A, IN, "EE", 2026)[0])


@pytest.mark.parametrize("sama_aasta", [False, True], ids=["Eurostat aasta taga", "Eurostat samal aastal"])
def test_tooalane_kasutus_annab_aasta_varasema_ja_eesti_uusima(sama_aasta):
    eel, uus = andmekiht.tooalane_kasutus(_seis(sama_aasta))
    assert (eel["aasta"], eel["vaartus"], eel["klass"]) == (2025, 25.12, "alus")
    assert (uus["aasta"], uus["vaartus"]) == (2026, 36.9) and uus["allikas"].startswith("Statistikaamet")


def test_tooalane_kasutus_peatab_ehituse_kui_eurostati_eelmist_aastat_pole():
    A = {"vaatlused": [_v(TOO, 2026, 36.93, "alus", "Eurostat, isoc_ai_iaiu"),
                       _v("inimeste-tehisaru-kasutus-too", 2026, 36.9, "sama", "Statistikaamet, tabel IT71")]}
    with pytest.raises(andmekiht.AndmeViga, match="2025"):
        andmekiht.tooalane_kasutus(A)


def test_eli_vordluse_lause_molemas_seisus():
    assert kmt.el_aasta_lause(2026, 2026) == "ELi võrdlus on 2026. aasta kohta."
    taga = kmt.el_aasta_lause(2025, 2026)
    assert taga.startswith("ELi võrdlus on 2025. aasta kohta") and "2026. aasta numbreid teiste riikide kohta veel ei ole" in taga


# ---------------------------------------------------------------- päris andmed (praegune seis)

@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


def test_paris_andmetes_on_eesti_number_statistikaametist_ja_muutus_jarjestikustest_aastatest(A):
    oma = andmekiht.eesti_oma(A, IN)
    oma_aastal = [v for v in andmekiht.vali(A, IN, "EE", oma["aasta"]) if v["allikas"].startswith("Statistikaamet")]
    assert not oma_aastal or oma["allikas"].startswith("Statistikaamet"), "Eesti number peab tulema Statistikaametist, kui see on olemas"
    assert andmekiht.aasta_varem(A, oma)["aasta"] == oma["aasta"] - 1
    eel, uus = andmekiht.tooalane_kasutus(A)
    assert uus["aasta"] - eel["aasta"] == 1


def test_avaliku_lehe_ametiruhmade_markus_utleb_andmete_aasta(A):
    """Leht „Kasutus“: IKT-spetsialistide numbri märkus ei tohi nimetada aastat, mida andmetes pole (oli käsitsi „2025“)."""
    import register
    y = kmt.Ryhmad(A).aasta["isoc_ai_iaiu"]
    nr = register.koosta(A)["ikt-tool"]
    assert nr.periood == str(y)
    assert f"uusim aasta {y}" in nr.margus
