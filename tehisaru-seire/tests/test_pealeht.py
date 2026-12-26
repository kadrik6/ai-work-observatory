"""Avaleht „Paku ja vaata“ (Kadri kaart „Jah, kogu leht nii“, 26.12.2026). Küsimuste arvud tulevad registrist ja failidest,
lause suund arvutatakse ja kogu tekst on loetav ka ilma skriptita."""
import copy
import datetime
import json
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(JUUR / "sait"), str(JUUR / "sait2")]
import andmekiht  # noqa: E402
import ehita2  # noqa: E402
import pealeht as P  # noqa: E402

TANA = datetime.date(2026, 12, 26)


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    A = andmekiht.lae()
    v, N = ehita2.ehita(tmp_path_factory.mktemp("pealeht"), tana=TANA, A=A)
    return A, N, v, {f.name: f.read_text(encoding="utf-8") for f in v.glob("*.html")}


def _jaotis(h, id_):
    return re.search(rf'<section class="[^"]*" id="{id_}".*?</section>', h, re.S).group(0)


def test_kusimuste_arvud_on_registris_ja_vastus_on_ka_ilma_skriptita(sait):
    A, N, _, lehed = sait
    Q = {q["id"]: q for q in P.kysimused(A, N)}
    assert list(Q) == ["tool", "kuulutused", "vanemad", "kiirus", "github", "amet"]
    assert Q["tool"]["o"] == N["tooalane-kasutus"].vaartus and Q["github"]["o"] == N["github-agendid"].vaartus
    osa = A["kokkupuude"]["osa"]
    assert Q["amet"]["o"] == osa["3"] + osa["4"]
    s = _jaotis(lehed["index.html"], "paku")
    read = re.findall(r'<li class="pk.*?</li>', s, re.S)
    assert len(read) == len(Q)
    for r in read:
        assert 'class="pk-o"' in r and re.search(r'<p class="allikas">Allikas: <a href="https://', r), r[:80]
        assert "hidden" not in r  # vastuse peidab ainult skript
    assert '<div class="pk-juht" hidden>' in s and '<div class="ava-parem" hidden>' in s  # nupud ilma skriptita ei paista
    assert 'data-nr="' not in lehed["index.html"]  # suur number elab oma lehel


def test_lause_suund_tuleb_arvudest(sait):
    assert P.aasta_lause(33, 49.2).endswith("16 võrra rohkem.") and P.aasta_lause(49, 40).endswith("9 võrra vähem.")
    assert P.aasta_lause(8, 18.3).endswith("üle kahe korra rohkem.") and P.aasta_lause(33.1, 33.2).endswith("ei ole osa muutunud.")
    A, N = sait[:2]
    gh = copy.deepcopy(N["github-agendid"])
    gh.vaartus = 5
    q = {x["id"]: x for x in P.kysimused(A, {**N, "github-agendid": gh})}["github"]
    assert "kasvab" not in q["s"]


@pytest.mark.parametrize("pealkiri,arv", [
    ("Töötukassa: novembris sai lõpliku koondamisteate 981 töötajat, tänavu kõige rohkem ühes kuus", "981"),
    ("2026. aastal koondati 1200 inimest", "1200"),
    ("Aastatel 2022–2025 kasvas 25-aastaste tööpuudus", None),
    ("ELis kasutab tehisaru 20% ettevõtetest, Eestis 32,1%", "32,1%"),
    ("Viljandi säästab 100 000 eurot ja koondab 27 inimest", "100 000"),
    ("Firma koondas 40 inimest ehk 12% töötajatest", "12%"),
    ("Eesti tõusis 10. kohale", None),
    ("Uus seadus jõustub", None),
])
def test_pealkirja_suur_arv(pealkiri, arv):
    osad = P.pealkirja_arv(pealkiri)
    assert (osad[1] if osad else None) == arv
    assert osad is None or "".join(osad) == pealkiri


def test_ulesannete_hinnang_on_failis_ja_ilo_tingimused_lehel(sait):
    _, _, _, lehed = sait
    D = json.loads((JUUR / "sait2" / "ulesanded.json").read_text(encoding="utf-8"))
    s = _jaotis(lehed["index.html"], "ulesanded")
    assert len(D["ametid"]) == 8
    for a in D["ametid"]:
        assert re.fullmatch(r"\d{4}", a["kood"]) and len(a["ulesanded"]) >= 5
        assert f'href="too.html#amet-{a["kood"]}"' in s
        for u in a["ulesanded"]:
            assert 0 <= u["hinnang"] <= 1 and u["en"] and P.e(u["et"]) in s, u["et"]
    # litsents CC BY 4.0: viide, muudatuse märge ja ILO nõutud tõlkelause
    assert D["url"] in s and D["doi"] in s and "creativecommons.org/licenses/by/4.0" in s
    assert "ei ole ILO ametlik tõlge" in s and "ILO ei vastuta" in s


def test_mudelite_ajajoon_on_failist_ja_pealkiri_vastab_andmetele(sait):
    s = _jaotis(sait[3]["index.html"], "ajajoon")
    M = json.loads(re.search(r'id="mp-andmed">(.*?)</script>', s, re.S).group(1))
    tunnid = [m[2] for m in M]
    assert len(M) >= 5 and tunnid == sorted(tunnid)  # ainult mudelid, mis tõstsid piiri
    assert f'{round(tunnid[0] * 60)} minutist {round(tunnid[-1])} tunnini' in re.sub(r"<[^>]+>", "", s)


def test_pealehe_failid_laetakse_ainult_avalehel(sait):
    _, _, v, lehed = sait
    assert (v / "pealeht.js").exists() and (v / "pealeht.css").exists()
    assert [f for f, h in lehed.items() if "pealeht.js" in h or "pealeht.css" in h] == ["index.html"]


def test_link_ametile_mida_kaardil_ei_ole_peatab_ehituse(sait, tmp_path, monkeypatch):
    D = copy.deepcopy(P.ylesanded())
    D["ametid"][0]["kood"] = "9998"
    monkeypatch.setattr(P, "ylesanded", lambda: D)
    with pytest.raises(ehita2.EhitusViga, match="amet-9998"):
        ehita2.ehita(tmp_path / "x", tana=TANA, A=sait[0])
