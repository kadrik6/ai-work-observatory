"""Ring 9 (Kadri 2.12.2026 01:12 ja kaart „A: harjumused ees“): avaleht algab uutest harjumustest ja õppimisest.

Ring 10 (Kadri 2.12.2026 kaart „A: töö tehnika ette“) asendas harjumuste ja õppimise plokid; nende testid on test_sait.py-s.
Alles on:
- Koondamiste laused ei loe ettevõtte enda öeldud põhjust (Kadri 2.12.2026 00:54: „nagunii seda ausalt ei öelda“).
"""
import datetime
import importlib.util
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
import avaleht_tahvel as at  # noqa: E402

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


def test_koondamiste_lause_ei_loe_ettevotte_enda_pohjust(A, sait):
    tana = datetime.date.today()
    _, lause, n, n_av = at.koondamiste_rida(A, tana, tana - datetime.timedelta(days=at.AJA_PAEVI))
    assert isinstance(n_av, int) and "põhjusena" not in lause
    t = tekst(sait["analuusilaud.html"])
    assert "nimetab põhjusena" not in t and "nimetab koondamise põhjusena" not in t
    # vana väidete lehe link on asendatud lahknevuste lehega
    assert 'href="lahknevused.html#muutused"' in _jaotis(sait["analuusilaud.html"], "muutus")


def test_samas_ametis_umberjaotus_esimene_ja_kuulutused_teine(sait):
    """Kadri 2.12.2026 01:29: „Kuidas ülesanded tehisaruga ümber jagunevad?“ kõige üles, „Mitu kuulutust on tehisaru- ja
    andmeametid?“ teiseks."""
    h = sait["voimalus-samas-ametis.html"]
    main = h[h.index("<main"):h.index("</main>")]
    kohad = [main.index(x) for x in ('<section class="jaotis" id="umberjaotus"', 'id="ai-kuulutused"', 'id="h-oskused"')]
    assert kohad == sorted(kohad) and 'id="d-v-umberjaotus"' not in main and 'id="d-too-ai-tood"' not in main
