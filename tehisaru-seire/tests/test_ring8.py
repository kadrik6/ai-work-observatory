"""Ring 8 (Kadri 2.12.2026 öösel): saidi koristus.

1. „Kas koondatakse tehisaru tõttu?“ on ära („nagunii seda ausalt ei öelda“); koondamiste joonise värv näitab tegevusala.
2. Leht „Kas see on tõsi?“ on ära; lahknevused ja värskus on jaluse lehel, vana aadress viib uudistele.
3. Justiits- ja Digiministeeriumi video on ettekannete alt ära.
4. Lehel „Mudelid“ on joonise kõrval kümne kõrgeima mudeli tabel; rida tõstab mudeli joonisel esile.
"""
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
import lae_mudelid  # noqa: E402
import lehed_ulevaade  # noqa: E402
import mudelid  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_ring8", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="module")
def sait(A, tmp_path_factory):
    k = tmp_path_factory.mktemp("ring8")
    ehita.ehita(k, A)
    return {f.name: f.read_text(encoding="utf-8") for f in k.glob("*.html")}


def test_koondamise_pohjuse_kusimust_ei_ole(sait):
    for f, h in sait.items():
        assert "Kas koondatakse tehisaru tõttu?" not in h and "Kas koondamise põhjus on tehisaru?" not in h, f


def test_koondamiste_varv_naitab_tegevusala(A, sait):
    vis = sait["too.html"].split('id="koondamised-visuaal"')[1].split('class="kr-leg"')[0]
    F = A["koondajad"]["firmad"]
    for j in A["koondamised"]["juhtumid"]:
        rida = vis.split(f'data-k="{j["id"]}"')[1].split('</div>')[0]
        sek = (F.get(j["ettevote"]) or {}).get("sektor", "")
        k = lehed_ulevaade.tegevusala(sek)
        if 'class="kr-pole"' not in rida:
            assert f'kr-t sk-{k}' in rida, j["id"]
        if sek:  # värv ei ole ainus tunnus: tegevusala on ka nime all
            assert re.split(r"[:;]", sek)[0].strip() in rida, j["id"]
    leg = sait["too.html"].split('class="kr-leg"')[1].split("</p>")[0]
    assert "tehisaru" not in leg and "Info ja side" in leg
    # uus, tundmatu sektor ei peata ehitust, vaid läheb „muu“ alla
    assert lehed_ulevaade.tegevusala("kosmosereisid") == "muu" and lehed_ulevaade.tegevusala("") == "muu"
    assert lehed_ulevaade.tegevusala("tarkvara") == "j" and lehed_ulevaade.tegevusala("tööjõurent") == "n"


def test_vaidete_leht_on_ara_ja_lingid_ei_ole_katki(sait):
    assert "Leht on kolinud" in sait["kas-see-on-tosi.html"] and 'url=uudised.html' in sait["kas-see-on-tosi.html"]
    for f, h in sait.items():
        if "Leht on kolinud" in h:
            continue
        assert 'href="kas-see-on-tosi.html' not in h and 'id="stsenaarium"' not in h and 'class="vaide ' not in h, f
    assert 'href="lahknevused.html#lahknevused"' in sait["ettevotted.html"]
    jalus = sait["index.html"].split("<footer")[1]
    assert 'href="lahknevused.html">Lahknevused ja värskus</a>' in jalus


def test_ministeeriumi_video_ei_ole_ettekannete_all(sait):
    d = json.loads((JUUR / "sait" / "sisu" / "ettekanded.json").read_text(encoding="utf-8"))
    assert all(r["id"] != "kratid-2026-10" for r in d["ettekanded"])
    assert not any("rZ5rcTjl3yA" in h for h in sait.values())


def test_mudelite_kumme_korgeimat_ja_esiletost(A, sait):
    K = mudelid.kokkuvote(A["mudelite_voimekus"])
    sec = sait["mudelid.html"].split('id="koondindeks"')[1].split("</section>")[0]
    tab = sec.split('<table class="mv-top"')[1].split("</table>")[0]
    read = re.findall(r'<tr data-mv="(\d+)" tabindex="0">', tab)
    assert read == [str(i) for i in range(len(K["top"]))] and len(read) == min(10, len(K["top"]))
    assert [t["eci"] for t in K["top"]] == sorted((t["eci"] for t in K["top"]), reverse=True)
    lai = sec.split('class="mv-lai"')[1].split("</svg>")[0]
    for i in read:  # iga rea jaoks on joonisel peidetud punkt ja nimi või on see esikoht, mis on alati nähtav
        assert f'data-mv="{i}"' in lai
    assert lai.count('class="mv-tp"') == len(read) - 1  # esikohta ei joonistata teist korda
    js = (JUUR / "sait" / "sait.js").read_text(encoding="utf-8")
    for sundmus in ("mouseenter", "focus", "click", "keydown"):  # mitte ainult hiirega
        assert sundmus in js.split("table.mv-top")[1]


def test_laadija_annab_kumme_korgeimat_koigi_mudelite_seast():
    rr = [("A", 100, "2024-01-01"), ("B", 150, "2025-01-01"), ("C", 140, "2026-01-01"), ("D", 150, "2024-06-01")]
    rr += [(f"M{i}", 50 + i, "2023-01-01") for i in range(60)]
    v = io.StringIO()
    v.write("Display name,eci,eci_ci_low,eci_ci_high,date,Organization\n")
    for n, eci, p in rr:
        v.write(f"{n},{eci},{eci - 2},{eci + 2},{p},Org\n")
    T = lae_mudelid.korgeimad(v.getvalue())
    assert [t["nimi"] for t in T[:4]] == ["D", "B", "C", "M59"] and len(T) == 10  # võrdse indeksi korral varem ilmunu ees
    R, _ = lae_mudelid.rekordid(v.getvalue())
    assert "C" not in {r["nimi"] for r in R}  # C ei ole rekord, aga on kümne kõrgeima seas
