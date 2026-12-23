"""Projekti juhise 1. reegel (23.12.2026): igal arvul on algallika link, mitte ainult allika nimi.

Kontrollija esimene läbivaatus leidis üle 20 jaotise, kus arvu juures oli allikas nimetatud ilma lingita. Siin on reegel
testina: ehitatud saidi iga jaotis, kus on arve, peab andma lugejale vähemalt ühe allikalingi (allikareal, lauses,
numbrikastis või rea taga, mis klõpsuga avaneb). Erandid on kirjas koos põhjusega.
"""
import datetime
import re
import sys
from pathlib import Path

import pytest

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))
sys.path.insert(0, str(JUUR / "sait2"))

import andmekiht  # noqa: E402
import ehita2  # noqa: E402
import kontroll  # noqa: E402
import teema_tahvel  # noqa: E402

TANA = datetime.date(2026, 12, 23)

# Jaotised, kus arvud ei ole väited allika kohta: saidi enda kirjeldus (loendur registrist, link lehele „Numbrid ja
# allikad“), CSV-failide loend (ridade arv; iga rea allikas on failis) ja lehe sisukord.
ERANDID = {"saidist.html#uueneb", "toolaud.html#andmed"}


@pytest.fixture(scope="module")
def sait(tmp_path_factory):
    A = andmekiht.lae()
    v, N = ehita2.ehita(tmp_path_factory.mktemp("lingid") / "sait2", tana=TANA, A=A)
    lehed = {p.name: p.read_text(encoding="utf-8") for p in Path(v).glob("*.html")}
    return A, N, lehed, kontroll.inventuur(A, N, Path(v))


def test_igas_arvudega_jaotises_on_allikalink(sait):
    *_, inv = sait
    lingita = [x["koht"] for x in inv if x["liik"] == "jaotis" and x.get("arve") and not (x["lingid"] or x["lingid_klopsuga"])
               and not x["koht"].endswith("#sisu") and x["koht"] not in ERANDID]
    assert not lingita, f"jaotises on arve, aga ühtegi allikalinki ei ole: {lingita}"


def test_erandid_on_paris_olemas(sait):
    *_, inv = sait
    kohad = {x["koht"] for x in inv if x["liik"] == "jaotis"}
    assert ERANDID <= kohad, "erandite loendis on jaotis, mida saidil enam ei ole; võta see loendist välja"


@pytest.mark.parametrize("leht,ankur", [("laud-avalik.html", "tahvel"), ("laud-hanked.html", "tahvel"), ("laud-arendajad.html", "tv-tahvel")])
def test_toolaua_tahvli_igal_real_on_allika_link(sait, leht, ankur):
    lehed = sait[2]
    jaotis = re.search(rf'<section[^>]*id="{ankur}".*?</section>', lehed[leht], re.S).group(0)
    read = re.findall(r'<dd class="vt-all">(.*?)</dd>', jaotis, re.S)
    assert len(read) >= 5
    for r in read:
        assert re.search(r'<a href="https://[^"]+"', r), f"{leht}#{ankur}: rea allikas on ilma lingita: {r}"


def test_tahvli_rea_allika_link_peab_olema_https():
    rida = dict(kys="Küsimus", allikas="Allikas", url="http://naide.ee")
    with pytest.raises(andmekiht.AndmeViga):
        teema_tahvel.rea_allikas(rida)
    assert teema_tahvel.rea_allikas(dict(kys="K", allikas="Allikas")) == "Allikas"
    mitu = teema_tahvel.rea_allikas(dict(kys="K", allikas="x", lingid=[("A", "https://a.ee"), ("B", "https://b.ee")]))
    assert mitu == '<a href="https://a.ee">A</a>; <a href="https://b.ee">B</a>'


def test_jaotise_lingid_loevad_ka_numbrikasti_ja_klopsu_taga_olevat_allikat():
    html = ('<main><section id="a"><h2>Pealkiri 12%</h2><div data-nr="x"><p class="all"><a href="https://n.ee/t">Allikas</a></p></div>'
            '<details><summary>Rida 5%</summary><dd><a href="https://k.ee/u">Uuring</a></dd></details>'
            '<ul><li><a href="https://r.ee/1">Eraldi rida</a></li></ul></section></main>')
    v = {x["id"]: x for x in kontroll.lehe_vaited(html, "t.html")}
    assert v["jaotis:t.html#a"]["lingid"] == ["https://n.ee/t"], "eraldi rida on omaette väide"
    assert v["jaotis:t.html#a"]["lingid_klopsuga"] == ["https://k.ee/u"]
    # räsi sõltub ka klõpsu taga olevast lingist: uus allikas rea taga tähendab uut kontrolli
    assert v["jaotis:t.html#a"]["rasi"] == kontroll.rasi(v["jaotis:t.html#a"]["vaide_tekst"], ["https://n.ee/t", "https://k.ee/u"])
    assert "rida:t.html#a:https://r.ee/1" in v


def test_koondamisteadete_reegel_nimetab_valjajaetud_teated(sait):
    _, N, lehed, _ = sait
    ko = N["koondamisteated"]
    assert "ühisteade" in ko.margus and "käsitsi kontrollitud juhtum on välja jäetud" in ko.margus
    juhtumid = ko.lisa["juhtumid"]
    assert int(ko.vaartus) == len(juhtumid)
    assert not [j for j in juhtumid if ";" in j["ettevote"] and all(
        any(o.strip().lower() == x["ettevote"].lower() for x in juhtumid) for o in j["ettevote"].split(";"))]
    assert "pole teatatud" not in " ".join(j.get("arv_tekst") or "" for j in juhtumid), "loendis on rida, kus koondamisest ei teatatud"


def test_arenguseire_palgalisa_lause_nimetab_kolme_suurimat(sait):
    # Arenguseire lühiraport, tabel 2: kaebused +62%, kontaktide loomine +48%, juhendamine +43%, kokkulepped +42%.
    lehed = sait[2]
    assert "Kaebuste lahendamine, kontaktide loomine ja juhendamine" in lehed["suund.html"]
    assert "Kaebuste lahendamine, kokkulepped ja juhendamine" not in lehed["suund.html"]


def test_allikalingi_nimi_on_dokument_kuhu_link_viib():
    import toovahendid as tv
    U = [dict(allikas="Aruanne", aasta="2025", url="https://a.ee/2026"), dict(allikas="Aruanne", aasta="2026", url="https://a.ee/2026"),
         dict(allikas="Muu", aasta="2024", url="https://m.ee/2024")]
    assert tv.allikalingid(U, U[0], U[1], U[2]) == [("Aruanne 2026", "https://a.ee/2026"), ("Muu 2024", "https://m.ee/2024")]
    assert tv.allikalingid(U, U[0]) == [("Aruanne 2026", "https://a.ee/2026")], "2025. aasta arv tuleb 2026. aasta aruandest"


def test_vaidluse_plokke_ei_ole(sait):
    # Kadri otsus 23.12.2026: podcastikülaliste arvamuste plokk on maas, sest allikat ei saanud avada.
    lehed = sait[2]
    for nimi, html in lehed.items():
        assert 'class="vaidlus"' not in html, nimi
    for nimi in ("too.html", "kasutus.html", "suund.html"):
        assert "Lex Fridman" not in lehed[nimi], f"{nimi}: külalise väide on lehel ilma avatava allikata"


# ---------------------------------------------------------------- Kontrollija vahetabeli leiud (23.12.2026, teine ring)
def _jaotis(html, ankur):
    return re.search(rf'<(section|div)[^>]* id="{ankur}".*?</\1>', html, re.S).group(0)


def test_oskuste_kaardil_ja_uuringutel_on_link(sait):
    """Reegel 1: lingita allikas ega uuring lehele ei lähe. 23.12.2026 jäid välja kolm lingita arendajate uuringut; ühes
    (Martin-Lopez jt) oli ka viga: katse 69 osalejaga oli lehel „vaatlusuuring“ valimiga „tarkvaraprojektid“."""
    import register
    K = register.oskuste_kaart()
    assert all(url.startswith("https://") for _, url in K["allikad"].values())
    assert K["uuringud_arendajad"] and all(u["url"].startswith("https://") for u in K["uuringud_arendajad"])
    s = sait[2]["suund.html"]
    for u in K["uuringud_arendajad"]:
        assert f'<a href="{u["url"]}"' in _jaotis(s, "arendajale")
    for nimi in ("Martin-Lopez", "omanikutunne", "Song jt", "Maier jt"):
        assert nimi not in s, f"{nimi}: lingita uuring on lehel tagasi"
    # Kaardi allikarida on nähtav ka siis, kui lugeja ühtegi kihti lahti ei klõpsa.
    assert K["allikad"]["oecd"][1] in _jaotis(s, "kaart")


def test_oskuste_kaart_ei_luba_lingita_allikat(monkeypatch, tmp_path):
    import json
    import register
    K = json.loads((register.SISU / "oskuste-kaart.json").read_text(encoding="utf-8"))
    K["uuringud_arendajad"].append({"kes": "Lingita jt 2026", "valim": "x", "tulemus": "y"})
    (tmp_path / "oskuste-kaart.json").write_text(json.dumps(K), encoding="utf-8")
    monkeypatch.setattr(register, "SISU", tmp_path)
    with pytest.raises(register.AndmeViga, match="pole linki"):
        register.oskuste_kaart()


def test_arendaja_juhtlause_arvud_on_loendis(sait):
    import register
    read = {u["kes"].split()[0]: u["tulemus"] for u in register.oskuste_kaart()["uuringud_arendajad"]}
    j = _jaotis(sait[2]["suund.html"], "arendajale")
    assert "26% rohkem ülesandeid" in j and read["Cui"].startswith("26% rohkem")
    assert "19% aeglasemalt" in j and read["Becker"].startswith("19% aeglasemalt")
    assert "kitsaskoh" not in j, "juhtlause toetub uuringule, mida loendis enam ei ole"


def test_ennustustel_ja_e_residentidel_on_allikalink(sait):
    lehed = sait[2]
    enn = _jaotis(lehed["suudab.html"], "ennustused")
    read = re.findall(r"<li>.*?</li>", enn, re.S)
    assert read and all('<a href="https://' in r for r in read), "ennustuse real puudub algallika link"
    assert "e-residentsuse programmi andmelaud</a>" in re.search(r'id="l-eres".*?</section>', lehed["laud-ettevotlus.html"], re.S).group(0)


def test_hoive_joonise_all_on_vordluse_reegel(sait):
    # „+3,7%“ käib ametirühmade kohta, mille arvu Eurostat avaldab mõlemal aastal; reegel peab olema joonise juures.
    assert "ametirühmad, mille arvu Eurostat avaldab mõlemal aastal" in _jaotis(sait[2]["too.html"], "hoive")
    assert "sait2/register.py" in _jaotis(sait[2]["saidist.html"], "andmed")
