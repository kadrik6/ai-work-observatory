"""Ring 9 (Kadri 2.12.2026 01:12 ja kaart „A: harjumused ees“): avaleht algab uutest harjumustest ja õppimisest.

1. Pealkiri ütleb, kui paljud Eesti inimesed kasutavad tehisaru ja kui paljud aasta varem (Statistikaamet IT71).
2. Plokk „Mis harjumused muutuvad?“: vanus ja eesmärk, kaks aastat, üks jagaja joonise kohta, üks fookus joonise kohta.
3. Plokk „Mida õpitakse ja mida küsitakse?“: kuulutuste oskused, õppijad ja töötud, oskuse puudus.
4. Koondamiste laused ei loe ettevõtte enda öeldud põhjust (Kadri 2.12.2026 00:54: „nagunii seda ausalt ei öelda“).
"""
import copy
import datetime
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
import avaleht_harjumused as ah  # noqa: E402
import avaleht_tahvel as at  # noqa: E402
from kes_mida_teeb import KASUTAS, Ryhmad  # noqa: E402
from komponendid import pr  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_ring9", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)


def tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="module")
def sait(A, tmp_path_factory):
    k = tmp_path_factory.mktemp("ring9")
    ehita.ehita(k, A)
    return {f.name: f.read_text(encoding="utf-8") for f in k.glob("*.html")}


def _jaotis(h, jid):
    return h.split(f'id="{jid}"')[1].split("</section>")[0]


def test_pealkiri_tuleb_statistikaameti_tabelist(A, sait):
    v0, v1 = Ryhmad(A).eesti_vaja(KASUTAS, "IND_TOTAL")
    h1 = tekst(re.search(r"<h1>(.*?)</h1>", sait["index.html"], re.S).group(1)).strip()
    assert h1.replace(" ,", ",") == f"{pr(v1)}% Eesti inimestest kasutab tehisaru, aasta varem {pr(v0)}%"
    # suurima kasvuga vanuserühm tuleb andmetest: kui see muutub, muutub ka lause
    B = copy.deepcopy(A)
    for r in B["ryhmad"]:
        if r["tabel"] == "IT71" and r["naitaja"] == KASUTAS and r["ryhm"] == "Y65_74" and r["geo"] == "EE" and int(r["aasta"]) == Ryhmad(A).aasta["IT71"]:
            r["vaartus"] = "90"
    assert "kõige rohkem 65–74-aastaste seas" in ah.h1(B)


def test_harjumuste_ja_oppimise_plokid(A, sait):
    h = sait["index.html"]
    main = h[h.index("<main"):h.index("</main>")]
    assert main.index('id="harjumused"') < main.index('id="oppimine"') < main.index('id="muutus"')
    harj = _jaotis(h, "harjumused")
    # eesmärgi joonisel on üks jagaja (kõik 16–74-aastased); tööl kasutajate osa hõivatutest on lehel „Kes mida teeb?“
    assert "% kõigist 16–74-aastastest" in harj and 'href="kes-mida-teeb.html"' in harj
    assert [m for m in re.findall(r'<span class="n">([^<]+)', harj) if m in ("Isiklikes tegevustes", "Tööl", "Õpingutes")] == \
        ["Isiklikes tegevustes", "Tööl", "Õpingutes"]
    opp = _jaotis(h, "oppimine")
    assert opp.count("<figure") in (1, 2) and 'href="oppijad.html"' in opp
    # Eesti esimesena: avalehe uutes plokkides teisi riike ei ole
    assert not re.search(r"\b(Soome|EL[i ]|Euroopa Liidu)", tekst(harj + opp))


def test_koondamiste_lause_ei_loe_ettevotte_enda_pohjust(A, sait):
    tana = datetime.date.today()
    _, lause, n, n_av = at.koondamiste_rida(A, tana, tana - datetime.timedelta(days=at.AJA_PAEVI))
    assert isinstance(n_av, int) and "põhjusena" not in lause
    t = tekst(sait["index.html"])
    assert "nimetab põhjusena" not in t and "nimetab koondamise põhjusena" not in t
    # vana väidete lehe link on asendatud lahknevuste lehega
    assert 'href="lahknevused.html#muutused"' in _jaotis(sait["index.html"], "muutus")


def test_samas_ametis_umberjaotus_esimene_ja_kuulutused_teine(sait):
    """Kadri 2.12.2026 01:29: „Kuidas ülesanded tehisaruga ümber jagunevad?“ kõige üles, „Mitu kuulutust on tehisaru- ja
    andmeametid?“ teiseks."""
    h = sait["voimalus-samas-ametis.html"]
    main = h[h.index("<main"):h.index("</main>")]
    kohad = [main.index(x) for x in ('<section class="jaotis" id="umberjaotus"', 'id="ai-kuulutused"', 'id="h-oskused"')]
    assert kohad == sorted(kohad) and 'id="d-v-umberjaotus"' not in main and 'id="d-too-ai-tood"' not in main
