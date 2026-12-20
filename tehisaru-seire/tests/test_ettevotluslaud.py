"""Ettevõtluse töölaud (ring 19; Kadri 2.12.2026 13:02 „Loo ettevõtluse andmete jaoks ka eraldi töölaud“).

Sisu ja lõksud: projekti kaust seire-leiud/uued-ettevotted/ettevotluse-laud.md. Laused tulevad andmetest; ELi keskmine on
EU27_2020 (Eurostati „EL“ on Kreeka) ja see ei saa pingereas kohta.
"""
import csv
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
import ettevotlus  # noqa: E402
import lae_el_jarjestus  # noqa: E402
import lae_ettevotlus  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_ev", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)
SISU = JUUR / "sait" / "sisu"


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    k = tmp_path_factory.mktemp("ev")
    ehita.ehita(k, andmekiht.lae())
    return {f.name: f.read_text(encoding="utf-8") for f in k.glob("*.html")}


def _main(h):
    return h[h.index("<main"):h.index("</main>")]


def _tekst(h):
    import html
    return re.sub(r"[ \t\n\r]+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h)))


def _paneel(h, pid):
    m = _main(h) if "</main>" in h else h
    i = m.index(f'id="{pid}"')
    return m[i:m.index("</section>", i)]


def test_kaks_vaadet_ja_paneelid(sait):
    m = _main(sait["ettevotluslaud.html"])
    assert '<section class="ala" id="eesti"' in m and '<section class="ala" id="vordlus"' in m
    assert m.index('id="eesti"') < m.index('id="vordlus"')
    eesti = m[m.index('<section class="ala" id="eesti"'):m.index('<section class="ala" id="vordlus"')]
    for pid in ("l-uued", "l-alad", "l-yksi", "l-mikro", "l-teine", "l-osanikud", "l-eres", "l-signaalid", "l-ei-naita"):
        assert f'id="{pid}"' in eesti, pid
    vordlus = m[m.index('<section class="ala" id="vordlus"'):]
    assert 'id="l-mikro-el"' in vordlus and 'id="l-yksi-el"' in vordlus
    # külgmenüü lingid viivad olemasolevatele paneelidele
    for href in re.findall(r'<nav class="kylg".*?</nav>', m, re.S)[0].split('href="#')[1:]:
        assert f'id="{href.split(chr(34))[0]}"' in m, href


def test_laudade_vahetaja_ja_lingid(sait):
    for f in ("analuusilaud.html", "ettevotluslaud.html"):
        nav = re.search(r'<nav class="laud-vahetus".*?</nav>', sait[f], re.S).group(0)
        assert 'href="analuusilaud.html"' in nav and 'href="ettevotluslaud.html"' in nav
        assert re.search(rf'href="{f}" aria-current=page', nav), f
    assert 'href="ettevotluslaud.html"' in sait["voimalus-oma-ettevote.html"]
    assert 'href="ettevotluslaud.html"' in sait["saidikaart.html"]


def test_alade_kasv_tuleb_er033_st(sait):
    Q = ettevotlus.lae()["er033"]["kvartalid"]
    y = max(Q)[:4]
    kv = [q for q in range(1, 5) if f"{y}Q{q}" in Q]
    s = {a: {k: sum(Q[f"{a}Q{q}"][k] for q in kv) for k in ("TOTAL", "J")} for a in (str(int(y) - 1), y)}
    d_koik, d_j = s[y]["TOTAL"] - s[str(int(y) - 1)]["TOTAL"], s[y]["J"] - s[str(int(y) - 1)]["J"]
    p = _tekst(_paneel(sait["ettevotluslaud.html"], "l-alad"))
    if d_koik > 0 and d_j > 0:
        assert f"Info ja side andis {round(d_j / d_koik * 100)}% uute ettevõtete kasvust" in p


def test_pingeread_ja_eli_keskmine(sait):
    K = json.loads((SISU / "el-keskmised.json").read_text(encoding="utf-8"))
    R = list(csv.DictReader((SISU / "el-jarjestus.csv").open(encoding="utf-8")))
    m = _main(sait["ettevotluslaud.html"])
    for nid, pid in (("mikrofirmade-hoive", "l-mikro-el"), ("uksi-tootavad", "l-yksi-el")):
        rr = [r for r in R if r["naitaja"] == nid]
        assert rr and "EU27_2020" not in {r["geo"] for r in rr}, nid  # keskmine ei saa kohta
        assert "EL" in {r["geo"] for r in rr}, nid  # Eurostati EL on Kreeka, see on 27 riigi seas
        y = max(int(r["aasta"]) for r in rr)
        v = {r["geo"]: float(r["vaartus"]) for r in rr if int(r["aasta"]) == y}
        assert len(v) == 27
        koht = sorted(v, key=lambda g: -v[g]).index("EE") + 1
        p = _tekst(_paneel(m, pid))
        assert f"Eesti {koht}. kohal ELis" in p and f"ELi keskmine {str(round(K[nid][str(y)], 1)).replace('.', ',')}%" in p, (nid, p[:300])
        # Kadri 5.12.2026 22:29: mõlemad pingeread avanevad esikümnega (Eesti on alati kaardil ja vaates „kõik“)
        nahtav = re.search(r'<div class="bump-v" data-n="(\d+)"(?! hidden)', _paneel(m, pid)).group(1)
        assert nahtav == "10", (nid, nahtav)
        # Kadri 5.12.2026 22:17 ja 22:19: vasakul ELi kaart (sama aasta 27 riiki, Eesti piirjoonega), paremal kitsam
        # pingerida tihedamate ridadega (20 px, mujal 28 px)
        pn = _paneel(m, pid)
        kaart_osa = pn.split('<div class="ekb-kaart">')[1].split('<div class="ekb-bump">')[0]
        assert len(re.findall(r'<path class="k\d', kaart_osa)) == 27 and 'class="k' in kaart_osa and " fookus" in kaart_osa, nid
        assert f"{y}, % hõivatutest" in kaart_osa and "ELi keskmine" in kaart_osa, nid
        assert '<svg class="bump lai" viewBox="0 0 640 ' in pn.split('<div class="ekb-bump">')[1], nid
        assert 'viewBox="0 0 640 592"' in pn or 'viewBox="0 0 640 252"' in pn, nid  # 40 + N·20 + 12


def test_teised_riigid_ainult_vordluses(sait):
    m = _main(sait["ettevotluslaud.html"])
    eesti = m[m.index('<section class="ala" id="eesti"'):m.index('<section class="ala" id="vordlus"')]
    # „Eesti“ vaate nähtavas osas (kokkupandud plokid välja arvatud) ei ole ELi ega naaberriikide numbreid
    nahtav = re.sub(r"<details.*?</details>", "", eesti, flags=re.S)
    for riik in ("Soome", "Läti", "Leedu", "ELi keskmine"):
        assert riik not in _tekst(nahtav), riik


def test_iga_signaal_uks_kord_ja_kuupaevaga(sait):
    p = _paneel(sait["ettevotluslaud.html"], "l-signaalid")
    t = _tekst(p)
    assert t.count("lõppes") == 1 and "1.04.2026" in t
    assert f"23{ettevotlus.NB}236" in t and t.count(f"23{ettevotlus.NB}236") == 1
    # ERR-i 15.9.2026 arv on sama ajavahemiku kohta, mis paneelis „Uued ettevõtted“ täpsemalt: seda ei korrata
    assert "4 200" not in _tekst(sait["ettevotluslaud.html"])
    # ettevõtluskonto arv ei ole lisaks paneelis „Kes alustab“
    assert f"23{ettevotlus.NB}236" not in _tekst(_paneel(sait["ettevotluslaud.html"], "l-teine"))


def test_osanikud_ja_naiste_osa(sait):
    tk = ettevotlus.lae()["tks05"]
    y1 = max(tk["aastad"], key=int)
    t = _tekst(_paneel(sait["ettevotluslaud.html"], "l-osanikud"))
    assert f"{y1}. aastal {ettevotlus._arvt(tk['aastad'][y1])}" in t
    assert str(tk["naised_pc"][y1]).replace(".", ",") in t


def test_lae_suhe_arvutab_osakaalu_sama_riigi_ja_aasta_kohta(monkeypatch):
    vastus = {"id": ["geo", "time", "size_emp"], "size": [2, 1, 2], "updated": "2026-09-30T23:00:00+0200",
              "dimension": {"geo": {"category": {"index": {"EE": 0, "EL": 1}}}, "time": {"category": {"index": {"2024": 0}}},
                            "size_emp": {"category": {"index": {"0-9": 0, "TOTAL": 1}}}},
              "value": {"0": 41.0, "1": 100.0, "2": 50.0, "3": 200.0}, "status": {"2": "b"}}

    class V(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(lae_el_jarjestus.urllib.request, "urlopen", lambda *a, **k: V(json.dumps(vastus).encode()))
    read, uuendatud = lae_el_jarjestus.lae_suhe("sbs_sc_ovw", "x", "size_emp", "0-9", "TOTAL")
    assert sorted(read) == [("EE", 2024, 41.0, ""), ("EL", 2024, 25.0, "b")] and uuendatud == "2026-09-30"


def test_tks05_kontroll_nouab_naiste_osa():
    T = json.loads((SISU / "ettevotlus.json").read_text(encoding="utf-8"))
    lae_ettevotlus.kontroll(T)
    T["tks05"]["naised_pc"] = {k: v for k, v in list(T["tks05"]["naised_pc"].items())[:-1]}
    with pytest.raises(ValueError):
        lae_ettevotlus.kontroll(T)
