"""Ring 7 (Kadri valikud oskuste katselehel 1.12.2026: A3, B3, C1, D2, E1, F2): kuus oskuste paneeli.

A3 ja B3: võrdlus Hacker Newsi tööpakkumiste lõimega lehel „Arendajad ja IT“ (jaotis „Eesti kuulutused“, klõpsu taga).
C1: Anthropicu intervjuuuuringu ülesannete ümberjagunemine lehel „Samas ametis edasi“ (klõpsu taga).
D2 ja F2: Stack Overflow 2026 tööriistarühmade viis esimest ja Eesti tööandjad, kes neid nimetavad (koguja võti
„maailma_tooriistad“, alates 2.12.2026). E1: tehisaru osa kuulutustest teistes riikides (Indeed Hiring Lab).
"""
import copy
import csv
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))

import andmekiht  # noqa: E402
import lae_indeed  # noqa: E402
import oskused_maailm as om  # noqa: E402
from komponendid import AndmeViga  # noqa: E402

_spec = importlib.util.spec_from_file_location("sait_ehita_ring7", JUUR / "sait" / "ehita.py")
ehita = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ehita)

_kspec = importlib.util.spec_from_file_location("ai_tood_ring7", JUUR.parent / "tooelu-seire" / "uuendus" / "ai_tood.py")
ai_tood = importlib.util.module_from_spec(_kspec)
_kspec.loader.exec_module(ai_tood)

IT = "too-toovahendid.html"
SAMAS = "voimalus-samas-ametis.html"


def tekst(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h).replace(" ", " ").replace(" ", " "))


def jaotis(h, ank):
    return h.split(f'id="{ank}"')[1].split("</section>")[0]


@pytest.fixture(scope="module")
def A():
    return andmekiht.lae()


@pytest.fixture(scope="module")
def sait(tmp_path_factory, A):
    k = tmp_path_factory.mktemp("ring7")
    ehita.ehita(k, A)
    return {f.name: f.read_text(encoding="utf-8") for f in k.glob("*.html")}


def _maailm(A, nahtud, paev="2026-12-02"):
    """Sünteetiline koguja võti samas kujus, mida ai_tood.py kirjutab."""
    B = copy.deepcopy(A)
    ryhmad = [{"ryhm": g, "tooriistad": [{"nimi": n, "kuulutusi": None, "tooandjaid": len(nahtud.get(n, {})),
                                          "it_tooandjaid": None, "tooandjaid_kokku": len(nahtud.get(n, {}))} for n, _ in nimed]}
              for g, nimed in ai_tood.MAAILMA_TOORIISTAD]
    B.setdefault("ai_kuulutused", {})["maailma_tooriistad"] = {
        "nimestik": ai_tood.MAAILMA_NIMESTIK, "kuupaev": paev, "algus": paev, "loetavaid": 900, "loetavate_tooandjaid": 180,
        "ryhmad": ryhmad, "nahtud": nahtud, "ajalugu": []}
    return B


# ------------------------------------------------------------------ E1: Indeedi laadija

CSV = """date,jobcountry,AI_share_postings
2025-10-31,{g},2.0
2026-10-30,{g},3.5
2026-10-31,{g},4.25
"""


def _csv(riigid=lae_indeed.RIIGID):
    return "date,jobcountry,AI_share_postings\n" + "".join(CSV.format(g=g).split("\n", 1)[1] for g in sorted(riigid))


def test_indeed_seis_votab_viimase_paeva_ja_aasta_varem():
    S = lae_indeed.seis(_csv())
    assert len(S) == 9 and {r["riik"] for r in S} == lae_indeed.RIIGID
    r = S[0]
    assert (r["kuupaev"], r["osakaal"], r["aasta_varem_kuupaev"], r["aasta_varem"]) == ("2026-10-31", 4.25, "2025-10-31", 2.0)


def test_indeed_laadija_peatub_vigase_vastuse_peal():
    with pytest.raises(ValueError, match="veerge"):
        lae_indeed.seis("kuupaev,riik,osa\n2026-10-31,US,4\n")
    with pytest.raises(ValueError, match="puuduvad"):
        lae_indeed.seis(_csv(lae_indeed.RIIGID - {"DE"}))
    with pytest.raises(ValueError, match="protsent"):
        lae_indeed.seis(_csv().replace("4.25", "425"))


def test_indeed_fail_muutub_ainult_uue_seisu_korral(tmp_path):
    import datetime
    f = tmp_path / "i.csv"
    assert lae_indeed.uuenda(_csv(), f, datetime.date(2026, 12, 1)) is True
    assert lae_indeed.uuenda(_csv(), f, datetime.date(2026, 12, 2)) is False
    assert lae_indeed.loe(f)[0]["loetud"] == "2026-12-01"
    assert lae_indeed.uuenda(_csv().replace("4.25", "4.5"), f, datetime.date(2026, 12, 3)) is True


def test_indeed_fail_repos_on_korras():
    rr = om.indeed()
    assert len(rr) == 9 and all(0 < r["osakaal"] < 100 for r in rr)
    with open(lae_indeed.FAIL, encoding="utf-8") as f:
        assert tuple(next(csv.reader(f))) == lae_indeed.VEERUD


def test_too_voog_kaivitab_indeedi_laadija():
    t = (JUUR.parent / ".github" / "workflows" / "sait-andmed.yml").read_text(encoding="utf-8")
    assert "python sait/lae_indeed.py" in t and "sait/sisu/indeed-ai-osakaal.csv" in t


# ------------------------------------------------------------------ andmefailid

def test_stack_overflow_mudelid_klapivad_tahvli_failiga():
    """Sama number kahes failis peab olema sama: tahvli CSV ja F2 andmefail."""
    with open(JUUR / "sait" / "sisu" / "it-toovahendid.csv", encoding="utf-8") as f:
        tahvel = {r["naitaja"]: float(r["vaartus_protsent"]) for r in csv.DictReader(f)
                  if r["allikas"] == "Stack Overflow Developer Survey" and r["aasta"] == "2026" and r["teema"] == "Mudelid"}
    so = dict(om.so()["ryhmad"][0]["top"])
    for so_nimi, tahvli_nimi in (("Anthropic", "Anthropic (pakkuja)"), ("OpenAI", "OpenAI (pakkuja)"),
                                 ("Google AI", "Google (pakkuja)"), ("DeepSeek", "DeepSeek (pakkuja)")):
        assert so[so_nimi] == tahvel[tahvli_nimi], so_nimi


def test_stack_overflow_nimed_on_koguja_nimestikus():
    """Iga F2 nimi, mille kõrval on Eesti arv, peab olema koguja nimestikus (muidu jääks Eesti veerg vaikselt tühjaks)."""
    koguja = {n for _, nimed in ai_tood.MAAILMA_TOORIISTAD for n, _ in nimed}
    for g in om.so()["ryhmad"]:
        for t, _ in g["top"]:
            k = om.SO_EE.get(t, t)
            assert k is None or k in koguja, t


def test_anthropicu_uuringu_summad():
    U = om.uuring()
    assert U["muutusi"] == sum(r["enne"] for r in U["read"]) == sum(r["nyyd"] for r in U["read"])
    assert U["read"][0]["roll"].startswith("Mitte keegi")


def test_hn_fail_ei_hoia_postituste_teksti():
    H = json.loads((JUUR / "sait" / "sisu" / "hn-who-is-hiring.json").read_text(encoding="utf-8"))
    assert H["tooandjaid"] >= 100 and H["url"].startswith("https://news.ycombinator.com/item?id=")
    assert not any(isinstance(v, str) and len(v) > 400 for v in H.values())


# ------------------------------------------------------------------ paigutus: Eesti ees, võrdlus klõpsu taga

def test_vordlused_on_jaotise_sees_ja_kinni(sait):
    h = sait[IT]
    k = jaotis(h, "kuulutused")
    assert '<details class="ev-vrd om-vrd" id="kuulutused-vrd">' in k
    s = sait[SAMAS]
    o = jaotis(s, "oskused")
    assert '<details class="ev-vrd om-vrd" id="oskused-vrd">' in o


def test_e1_eesti_rida_on_esimene(sait):
    v = sait[SAMAS].split('id="oskused-vrd"')[1].split("</details>")[0]
    nimed = re.findall(r'<span class="n">([^<]+)', v)
    assert nimed[0].startswith("Eesti") and len(nimed) == 10


def test_umberjaotus_on_lehe_alguses(sait):
    # Kadri 2.12.2026 01:29: „liiguta see kõige üles“ (varem C1 1.12.2026: klõpsu taga)
    s = sait[SAMAS]
    assert 'id="d-v-umberjaotus"' not in s and 'id="umberjaotus"' in s
    assert "Claude, mis on Anthropicu mudel" in sait[IT]


def test_f2_ilma_koguja_votmeta_ei_naita_eesti_veergu(A):
    B = copy.deepcopy(A)
    B.get("ai_kuulutused", {}).pop("maailma_tooriistad", None)
    h = om.sec_maailm(B)
    assert "om-ilma" in h and "tööandjat</span>" not in h and "Kes Eestis neid" not in h


def test_d2_ja_f2_koguja_votmega(A):
    B = _maailm(A, {"Anthropic (Claude)": {"Bolt": "2026-12-02", "Wise": "2026-12-02"}, "Cursor": {"Bolt": "2026-12-02"},
                    "n8n": {"Bolt": "2026-12-02"}, "Zapier": {"Bolt": "2026-12-02"}})
    h = om.sec_maailm(B)
    t = tekst(h)
    assert "Alates 2.12.2026 on seda teinud 2 tööandjat; neist Bolt üksi nimetab 4 tööriista" in t
    assert re.search(r"Anthropic</span></span><span class=\"om-pc\">[^<]+</span><span class=\"om-ee\">2 tööandjat", h)


def test_d2_tuhi_votmega(A):
    h = om.sec_maailm(_maailm(A, {}))
    assert "ei ole ükski nimega tööandja" in tekst(h)


def test_koguja_ja_saidi_arv_peavad_klappima(A):
    B = _maailm(A, {"Cursor": {"Bolt": "2026-12-02"}})
    for g in B["ai_kuulutused"]["maailma_tooriistad"]["ryhmad"]:
        for t in g["tooriistad"]:
            if t["nimi"] == "Cursor":
                t["tooandjaid_kokku"] = 3
    with pytest.raises(AndmeViga):
        om.sec_maailm(B)


# ------------------------------------------------------------------ sisu reeglid

@pytest.mark.parametrize("leht", [IT, SAMAS])
def test_ei_anna_nouannet_ega_nime(sait, leht):
    t = tekst(sait[leht])
    assert "tasub " not in t.lower()
    assert "Kadri" not in t and "Kungla" not in t


def _uuringu_kordused(h):
    """Anthropicu intervjuu-uuringu arvud, mis on lehel rohkem või vähem kui üks kord. Paljast arvu „175“ otsitakse ainult
    nendest jaotistest, mis nimetavad Anthropicut: mujal on iga päev muutuvad kuulutuste arvud ja üks neist võib juhuslikult
    olla sama suur (14.12.2026 „2 175“, 26.12.2026 CV.ee rühm, 2.01.2027 oskus „Klienditeenindus“)."""
    t = tekst(h)
    uuring = " ".join(x for x in map(tekst, re.findall(r"<section.*?</section>", h, re.S)) if "Anthropic" in x)
    eraldi = r"(?<![\d,.])(?<!\d ){}(?![\d,.]\d| \d{{3}}\b|\d)"
    return [(arv, kus) for arv, kus, kust in (("175", "uuringu jaotised", uuring), ("175 muutust", "kogu leht", t),
                                             ("66 intervjuud", "kogu leht", t))
            if len(re.findall(eraldi.format(re.escape(arv)), kust)) != 1]


def test_umberjaotuse_arvud_ei_kordu(sait):
    """Iga number ilmub lehel üks kord: Anthropicu joonise arve ei korrata mujal lehel."""
    assert _uuringu_kordused(sait[SAMAS]) == []


def test_umberjaotuse_kordus_leitakse_aga_kuulutuste_arv_ei_loe(sait):
    def lisa(t):
        return sait[SAMAS].replace("</main>", f"<section>{t}</section></main>")
    assert "</main>" in sait[SAMAS]
    for kuulutus in ("Klienditeenindus 10,2% (175)", "Infotehnoloogia 175 loetavat kuulutust 2\u00a0175-st"):
        assert _uuringu_kordused(lisa(kuulutus)) == [], kuulutus
    for kordus in ("Anthropic loendas <b>175</b> kirjeldust", "Uuringus oli 175 muutust", "Tehti 66 intervjuud"):
        assert _uuringu_kordused(lisa(kordus)), kordus


def test_mudelipakkujate_protsent_ei_kordu(sait):
    """SO mudelipakkujate joonis võeti „Mudelid“ plokist ära, sest F2 näitab samu arve."""
    t = tekst(sait[IT])
    assert t.count("74,6%") == 1 and t.count("74,3%") == 1
