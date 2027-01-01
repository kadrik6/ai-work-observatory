"""Kontrollija tööriist (sait2/kontroll.py): väidete inventuur ja räsi.

Testid ei sõltu päevastest andmetest: uudise ja lehe näited on siin kirjas. Üks test ehitab saidi ja kontrollib, et
iga valitud uudis ja iga registri arv on inventuuris olemas.
"""
import datetime
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))
sys.path.insert(0, str(JUUR / "sait2"))

import andmekiht  # noqa: E402
import ehita2  # noqa: E402
import kontroll  # noqa: E402
import lehed2  # noqa: E402
import liikuda  # noqa: E402

UUDIS = {"kuupaev": "2026-12-01", "pealkiri": "Näidisamet avaldas arvu", "url": "https://naide.example/uudis",
         "allikas": "Näidisleht", "liik": "uudis", "piirkond": "EE", "arv_tekst": "120 töötajat",
         "pohjus": "Amet avaldas kvartali arvu.", "kontrollitud": True, "valiku_pohjus": "Eesti arv", "tase": "sait"}

LEHT = """<html><body><header><a href="https://valine.example/menuu">menüü</a></header><main>
<div class="pea"><h1>Pealkiri 12</h1><p class="allikas">Allikas: <a href="https://amet.example/tabel">Amet</a>.</p></div>
<section class="jaotis" id="esimene"><h2>Esimene 34%</h2>
  <div class="nr" data-nr="naide"><div class="arv">99</div></div>
  <ul><li><a href="https://leht.example/lugu">Lugu 7 inimesest</a></li><li>ilma lingita rida 5</li></ul>
  <details><summary>Üksikasjad</summary><p>Peidus 5555</p><p class="allikas"><a href="https://peidus.example/">x</a></p></details>
  <p hidden>Peidus 6666</p>
  <p class="allikas">Allikas: <a href="https://amet.example/teine">Amet 2</a>; <a href="https://www.tehisaruseire.ee/too">sait</a>.</p>
  <section id="sisemine"><p>Sisemine 8</p></section>
</section>
<section class="jaotis" id="allikata"><p>Siin on arv 77 ilma allikata.</p></section>
</main></body></html>"""


def test_rasi_muutub_teksti_ja_lingiga():
    r = kontroll.rasi("Arv on 12", ["https://a.example/"])
    assert r == kontroll.rasi("  Arv   on 12 ", ["https://a.example/"])  # tühikud ei loe
    assert r != kontroll.rasi("Arv on 13", ["https://a.example/"])
    assert r != kontroll.rasi("Arv on 12", ["https://b.example/"])
    assert len(r) == 16


def test_uudise_vaide_on_lugeja_vaade_ilma_koguja_marketeta():
    v = kontroll.uudise_vaide(UUDIS)
    assert v["liik"] == "uudis" and v["lingid"] == ["https://naide.example/uudis"]
    assert "1.12.2026" in v["vaide_tekst"] and "Näidisamet avaldas arvu" in v["vaide_tekst"]
    assert "120 töötajat" in v["vaide_tekst"] and "Näidisleht" in v["vaide_tekst"]
    assert "Eesti arv" not in v["vaide_tekst"] and "kontrollitud" not in v  # koguja põhjendus ja märge jäävad välja
    assert set(v) == {"id", "liik", "koht", "vaide_tekst", "lingid", "rasi", "alaliik"}


def test_uudise_rasi_ei_soltu_koguja_marketest_aga_soltub_tekstist_ja_algallikast():
    alus = kontroll.uudise_vaide(UUDIS)["rasi"]
    assert kontroll.uudise_vaide({**UUDIS, "kontrollitud": False, "valiku_pohjus": "muu", "suur": True})["rasi"] == alus
    assert kontroll.uudise_vaide({**UUDIS, "arv_tekst": "130 töötajat"})["rasi"] != alus
    lisatud = kontroll.uudise_vaide({**UUDIS, "algallikas": "https://amet.example/teade"})
    assert lisatud["rasi"] != alus and lisatud["lingid"][1] == "https://amet.example/teade"


def test_lehe_vaited_loeb_ainult_vaikimisi_nahtavat():
    V = {v["id"]: v for v in kontroll.lehe_vaited(LEHT, "naide.html")}
    assert set(V) == {"rida:naide.html#esimene:https://leht.example/lugu", "jaotis:naide.html#pea",
                      "jaotis:naide.html#esimene", "jaotis:naide.html#sisemine", "jaotis:naide.html#allikata"}
    j = V["jaotis:naide.html#esimene"]
    assert "Esimene 34%" in j["vaide_tekst"] and "ilma lingita rida 5" in j["vaide_tekst"]
    assert "Üksikasjad" in j["vaide_tekst"]  # suletud ploki pealkiri on nähtav
    for peidus in ("5555", "6666", "Lugu 7", "Sisemine 8", "99"):  # suletud plokk, hidden, oma rida, alamjaotis, registri kast
        assert peidus not in j["vaide_tekst"], peidus
    assert j["lingid"] == ["https://amet.example/teine"]  # peidetud ploki allikas ja saidi enda link ei loe
    assert j["lingid_klopsuga"] == ["https://peidus.example/"]  # 23.12.2026: klõpsu taga olev allikas on eraldi väljal
    assert j["rasi"] == kontroll.rasi(j["vaide_tekst"], ["https://amet.example/teine", "https://peidus.example/"])
    assert V["jaotis:naide.html#allikata"]["lingid"] == [] and V["jaotis:naide.html#allikata"]["arve"] == 1
    assert V["jaotis:naide.html#pea"]["lingid"] == ["https://amet.example/tabel"]


def test_uudiste_lehe_valitud_rida_ei_tule_kaks_korda():
    leht = ('<main><section id="u"><ul id="u-loend"><li><a href="https://naide.example/uudis">Uudis</a></li>'
            '<li><a href="https://muu.example/">Muu</a></li></ul></section></main>')
    V = kontroll.lehe_vaited(leht, "uudised.html", {"https://naide.example/uudis"})
    assert [v["id"] for v in V if v["liik"] == "rida"] == ["rida:uudised.html#u-loend:https://muu.example/"]


def test_kehtivad_votab_viimase_marke():
    read = [{"rasi": "a", "marge": "PARANDA"}, {"rasi": "a", "marge": "KORRAS"},
            {"rasi": "b", "marge": "KORRAS"}, {"rasi": "b", "marge": "EI SAA KONTROLLIDA"}]
    assert kontroll.kehtivad(read) == {"a"}
    with pytest.raises(ValueError):
        kontroll.kehtivad([{"rasi": "c", "marge": "korras"}])


def test_inventuuris_on_iga_valitud_uudis_ja_iga_registri_arv(tmp_path):
    A = andmekiht.lae()
    v, N = ehita2.ehita(tmp_path / "sait2", tana=datetime.date(2026, 12, 11), A=A)
    tana = datetime.date(2026, 12, 11)
    V = kontroll.inventuur(A, N, v, tana)
    # arhiivi read, mida loeb nähtav faktiloend, ja viimase 7 päeva taust
    fakt = [u for u in andmekiht.faktiread(A) if kontroll.faktirida(u) or lehed2.varske_taust(u, tana)]
    assert sum(1 for x in V if x["liik"] == "uudis") == len(A["uudised"]) + len(fakt)
    assert {x["id"] for x in V if x["liik"] == "nr"} == {f"nr:{i}" for i in N}
    assert all(x["lingid"] for x in V if x["liik"] in ("uudis", "nr", "rida"))
    assert any(x["liik"] == "jaotis" for x in V) and not any(x["koht"].startswith("numbrid.html") for x in V)
    # muud arhiivi read ei ole vaikimisi nähtavad ja inventuuri ei tule
    muu_arhiiv = ({u["url"] for u in A["uudised_arhiiviga"]} - {u["url"] for u in A["uudised"]}) - {u["url"] for u in fakt}
    assert not any(x["liik"] == "uudis" and x["lingid"][0] in muu_arhiiv for x in V)


# ---- Värav (projekti juhis 23.12.2026: saidile läheb ainult KORRAS) ----

def _andmed():
    arhiiv = dict(UUDIS, url="https://naide.example/arhiiv", pealkiri="Taustalugu", tase="arhiiv")
    teine = dict(UUDIS, url="https://naide.example/teine", pealkiri="Teine amet avaldas arvu")
    return {"uudised": [dict(UUDIS), teine], "uudised_arhiiviga": [dict(UUDIS), teine, arhiiv]}


def _kontroll_json(kaust, varav, read):
    import json
    (kaust / "kontroll.json").write_text(json.dumps(
        {"varav": varav, "korras": [kontroll.uudise_vaide(r)["rasi"] for r in read]}), encoding="utf-8")


def test_varav_valjas_ei_muuda_midagi(tmp_path):
    A = _andmed()
    andmekiht.rakenda_varav(A, tmp_path)  # faili ei ole: värav ei ole sees
    assert len(A["uudised"]) == 2 and len(A["uudised_arhiiviga"]) == 3 and A["kontroll"]["varav"] is False
    _kontroll_json(tmp_path, False, [UUDIS])
    andmekiht.rakenda_varav(A, tmp_path)
    assert len(A["uudised"]) == 2 and len(A["uudised_arhiiviga"]) == 3


def test_varav_sees_jatab_alles_ainult_korras_read(tmp_path):
    A = _andmed()
    _kontroll_json(tmp_path, True, [UUDIS])
    andmekiht.rakenda_varav(A, tmp_path)
    assert [r["url"] for r in A["uudised"]] == [UUDIS["url"]]
    assert [r["url"] for r in A["uudised_arhiiviga"]] == [UUDIS["url"]], "ka arhiivi rida ootab kontrolli"
    assert A["kontroll"]["ootel"] == 1  # valitud uudised; kuupäevade loendis on ka arhiivi rida (lehe lause „N uuemat …“)
    assert len(A["kontroll"]["ootel_paevad"]) == 2
    # inventuur peab nägema ka kontrollimata ridu
    B = _andmed()
    andmekiht.rakenda_varav(B, tmp_path, sees=False)
    assert len(B["uudised"]) == 2 and B["kontroll"]["varav"] is False


def test_varav_muudetud_rida_ootab_uut_kontrolli(tmp_path):
    A = _andmed()
    _kontroll_json(tmp_path, True, A["uudised"])
    A["uudised"][1]["arv_tekst"] = A["uudised_arhiiviga"][1]["arv_tekst"] = "130 töötajat"  # arv muutus pärast kontrolli
    andmekiht.rakenda_varav(A, tmp_path)
    assert [r["url"] for r in A["uudised"]] == [UUDIS["url"]]


def test_varav_ei_tee_saiti_tyhjaks(tmp_path):
    A = _andmed()
    _kontroll_json(tmp_path, True, [])
    with pytest.raises(andmekiht.AndmeViga, match="jääks tühjaks"):
        andmekiht.rakenda_varav(A, tmp_path)
    (tmp_path / "kontroll.json").write_text('{"varav": "jah", "korras": []}', encoding="utf-8")
    with pytest.raises(andmekiht.AndmeViga, match="true või false"):
        andmekiht.rakenda_varav(_andmed(), tmp_path)


def test_repos_ei_ole_varav_sees_ilma_marketeta():
    """Kui kontroll.json on repos, peab see lubama saiti ehitada: värav sees tähendab, et märkeid on."""
    K = andmekiht.kontrolli_seis(JUUR / "sait" / "sisu")
    assert not K["varav"] or K["korras"]


def test_vota_kaasa_toob_saidile_ainult_korras_rasid(tmp_path):
    import json
    import vota_kaasa
    k = tmp_path / "seire-uks-sait" / "kontroll"
    k.mkdir(parents=True)
    assert vota_kaasa.kontrolli_seis(tmp_path) == {"varav": False, "korras": []}
    read = [{"rasi": "aaa", "marge": "PARANDA", "pohjus": "arv ei klapi"}, {"rasi": "bbb", "marge": "KORRAS"},
            {"rasi": "ccc", "marge": "EI SAA KONTROLLIDA"}, {"rasi": "aaa", "marge": "KORRAS"},
            {"rasi": "bbb", "marge": "PARANDA"}]
    (k / "kontroll.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in read) + "\n", encoding="utf-8")
    seis = vota_kaasa.kontrolli_seis(tmp_path)
    assert seis == {"varav": False, "korras": ["aaa"]}, "kehtib sama räsi viimane märge; põhjus saidile ei lähe"
    (k / "varav.json").write_text('{"sees": true}', encoding="utf-8")
    assert vota_kaasa.kontrolli_seis(tmp_path)["varav"] is True
    (k / "kontroll.jsonl").write_text('{"rasi": "ddd", "marge": "OK"}\n', encoding="utf-8")
    with pytest.raises(SystemExit):
        vota_kaasa.kontrolli_seis(tmp_path)


def test_uudise_real_on_algallika_link():
    import lehed2
    assert lehed2.algallika_link(UUDIS) == ""
    assert lehed2.algallika_link(dict(UUDIS, algallikas=UUDIS["url"])) == "", "kui link ise on algallikas, teist linki ei ole"
    link = lehed2.algallika_link(dict(UUDIS, algallikas="https://www.amet.example/aruanne?a=1&b=2"))
    assert 'href="https://www.amet.example/aruanne?a=1&amp;b=2"' in link and "algallikas: amet.example" in link
    with pytest.raises(andmekiht.AndmeViga):
        lehed2.algallika_link(dict(UUDIS, algallikas="amet.example/aruanne"))
    rida = lehed2.uudise_rida(dict(UUDIS, algallikas="https://www.amet.example/aruanne"), tana=datetime.date(2026, 12, 23))
    assert rida.count("algallikas: amet.example") == 1


def test_algallikas_sama_lingiga_ei_muuda_rasi():
    """Koguja lisab alates 24.12.2026 igale uuele reale välja algallikas; kui see on sama mis url, on väide sama."""
    assert kontroll.uudise_vaide(dict(UUDIS, algallikas=UUDIS["url"]))["rasi"] == kontroll.uudise_vaide(UUDIS)["rasi"]


def test_faktirida_on_arhiivi_koondamisteade_voi_oska_rida():
    teade = dict(UUDIS, tase="arhiiv", teema="koondamine", ettevote="Näidis AS")
    assert kontroll.faktirida(teade)
    assert not kontroll.faktirida(dict(teade, piirkond="US"))
    assert not kontroll.faktirida(dict(teade, ettevote=""))
    assert kontroll.faktirida(dict(UUDIS, tase="arhiiv", url=liikuda.OSKA_IKT_URL))
