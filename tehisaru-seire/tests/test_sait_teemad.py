"""Saidi (sait/) teemalehed: ettevõtted, inimesed, avalik sektor, kaart ja ELi pingeread."""

import html
import json
import re
from pathlib import Path

import pytest

from sait_abi import EB, INIM, JUUR, _jaotis, _vaade, _vt_read, ehita, tekst
import andmekiht
import komponendid
import lehed_teemad
import lehed_ulevaade


def test_eesti_ettevotete_2026_ei_ole_elii_skaalaga_sama_klass(A):
    ee26 = andmekiht.leia(A, EB, "EE", 2026)
    assert ee26["klass"] == "osaliselt"  # uus klassifikaator EMTAK 2025 (kataloog: sa-it1490)
    # Reegel, mitte aasta: kui Eurostat avaldab 2026. aasta võrreldava rea, ei tohi igapäevane andmetöö kukkuda
    assert andmekiht.leia(A, EB, "EE", "uusim:alus")["aasta"] >= 2025


def test_ettevotete_h1_vaide_klapib_andmetega(A):
    """„keskmisest ees, Soomest, Rootsist ja Taanist taga“ peab andmetes kehtima."""
    ee = andmekiht.leia(A, EB, "EE", "uusim:alus")
    eu = andmekiht.leia(A, EB, andmekiht.EL, ee["aasta"])
    assert ee["vaartus"] > eu["vaartus"]
    for g in ("FI", "SE", "DK"):
        assert andmekiht.leia(A, EB, g, ee["aasta"])["vaartus"] > ee["vaartus"]


def test_ettevotete_koht_ja_el_keskmine_lehel(A, sait):
    h = tekst(sait["ettevotted.html"])
    koht = andmekiht.koht(A, EB, "EE", 2025)
    # Kadri 14.11.2026: ploki pealkiri on küsimus ja vastus; koht on üks kord (plaat ja see pealkiri)
    assert f"Kus on Eesti ELis? {koht}. kohal" in h
    assert "EL 20,0%" in h  # Eurostat 19,95


def test_mitteavalik_sisu_puudub(sait):
    keelatud = ["38/109", "35% + 32%", "Restricted", "DRO", "AIAT", "tööplaan"]
    for f, h in sait.items():
        for k in keelatud:
            assert k not in h, f"{f}: {k}"


def test_sihid_klapivad_naitajate_registriga(A):
    reg = json.loads((JUUR / "naitajad.json").read_text(encoding="utf-8"))
    for s in A["sihid"].values():
        n = next(x for x in reg["naitajad"] if x["id"] == s["naitaja"])
        assert any(float(x["vaartus"]) == float(s["siht"]) for x in n.get("sihid", [])), s["id"]


def test_kaardil_on_koik_27_riiki_oige_varviga(A, sait):
    """Kaart tulpade asemel (4.11.2026): iga ELi riik on oma klassis, Eesti esile tõstetud."""
    graafik = sait["ettevotted.html"].split('id="g-kasutus"')[1].split("</figure>")[0]
    el = andmekiht.el27_aasta(A, EB, 2025)
    for g, v in el.items():
        k = max(i for i, p in enumerate((0, 10, 20, 30, 40)) if v["vaartus"] >= p)
        nimi = komponendid.riik(g)
        assert re.search(rf'<path class="k{k}( fookus)?" d="[^"]+" data-n="{nimi}" data-v="{komponendid.pr(v["vaartus"])}%"', graafik), g
    # Kadri 11.11.2026: Eesti eraldi silti kaardil pole; number tuleb hõljudes ja kõrvaltabelist
    assert 'class="k2 fookus"' in graafik and 'data-n="Eesti" data-v="23,4%"' in graafik and "kaart-silt" not in graafik
    assert "ELi keskmine 20,0%" in tekst(graafik)


def test_avaliku_sektori_h1_kukub_kui_numbrid_muutuvad(A):
    A2 = dict(A, avalik={k: (dict(r, vaartus="40") if r["id"] == "genai-kesk" else r) for k, r in A["avalik"].items()})
    with pytest.raises(andmekiht.AndmeViga):
        lehed_teemad.avalik_sektor(A2, _vaade("avalik-sektor"), ehita.lae_vaated())


def test_oecd_28_protsenti_on_48_170st(A):
    gk = next(r for r in A["avalik"].values() if r["id"] == "genai-kesk")
    assert (int(gk["lugeja"]), int(gk["nimetaja"])) == (48, 170)
    assert round(48 / 170 * 100) == int(gk["vaartus"]) == 28


def test_avalik_sektor_pohineb_avalikul_raportil(sait):
    h = sait["avalik-sektor.html"]
    assert "c2c09a06-en" in h or "strengthening-the-innovative-capacity" in h
    for k in ("38/109", "Restricted", "webinar"):
        assert k not in h


def test_sihid_on_oma_teema_juures_ja_eesti_siht_on_fookuses(sait):
    # Sisuloogika 6.11.2026, Kadri otsus 4: sihid teemade juurde, määruse lehel ainult tähtajad.
    # Paigutus 6.11.2026 22:27 (ettepanek 4): siht on üks rida näitaja enda plokis, mitte eraldi plokk
    # Kadri 14.11.2026: Ettevõtete siht on tahvli esimesel real ja „Kuidas lugeda“ loendis, mitte kolmandat korda sihireal
    kas = _jaotis(sait["ettevotted.html"], "kasutus")
    assert 'class="siht-rida"' not in kas and '<span class="mark-l s">Siht</span>' in kas
    # 26.11.2026: tahvli rida vastab sõnaga; siht on rea nähtavas osas (numbri all ja pildil), mitte ainult avatud märkuses
    rida1 = _jaotis(sait["ettevotted.html"], "tahvel").split('<details class="vt-r">')[1].split("</summary>")[0]
    assert "siht 75% (2030)" in tekst(rida1) and 'class="tv-siht"' in rida1
    # Kadri 14.11.2026: endised alamlehed on teemalehe plokid
    assert _jaotis(sait["ettevotted.html"], "digi").count('class="siht-rida"') == 1
    assert _jaotis(sait["ettevotted.html"], "ta").count('class="siht-rida"') == 1
    assert _jaotis(sait[INIM], "digi").count('class="siht-rida"') == 1
    assert not any('id="siht-' in h for h in sait.values())
    assert 'id="sihid"' not in sait["tehisaru-maarus.html"]


def test_teemalehel_on_kaart_ja_jarjestus_korvuti(sait):
    # Kadri 11.11.2026: „kaart ja selle graafik peaks alati olema täpselt kõrvuti“. Mõlemad joonised on samas
    # .kaart-paar reas ja muu sisu (vastavus, numbrid, usaldus) tuleb nende järel.
    for leht in ("ettevotted.html", INIM):
        j = sait[leht].split('id="kasutus"')[1].split("</section>")[0]
        paar = j.split('class="ruut3 kaart-paar"')[1].split('class="kulg-all"')[0]
        assert paar.count("<figure") == 2, leht
        assert 'id="g-kasutus"' in paar and 'id="g-jrj"' in paar, leht
        assert paar.index('id="g-kasutus"') < paar.index('id="g-jrj"'), leht
        assert paar.count('class="kp-sisu"') == 2, leht


def test_lahknevused_ja_varskus_on_usalduse_all_nahtaval(sait):
    # Kadri 6.11.2026 21:38: Eurostati ja Statistikaameti võrdlus jääb nähtavale, kontrollib ministeerium
    osa = _jaotis(sait["lahknevused.html"], "lahknevused")
    assert "selgitamata" in osa and "<details" not in osa.split("</header>")[0]
    assert 'id="varskus"' in sait["lahknevused.html"] and 'id="muutused"' in sait["lahknevused.html"]
    assert 'id="varskus"' not in sait["kuidas-lugeda.html"]


def test_igas_teemavaates_on_numbriplaadid(sait):
    for f in ["tehisaru-maarus.html"]:
        assert 'class="vastus' in sait[f], f
    # 14.11.2026: Ettevõtete ja Inimeste numbrid on tahvli ridadel (Kadri valis „B koos C maatriksiga“ ja „A ja B koos“);
    # Töö ja Avalik sektor 17.11 (mõlemal „A ja C koos“), Hanked 19.11 („A ja C koos“)
    # 25.–26.11.2026: tahvli rida vastab sõnaga, number on selle kõrval (Töö 25.11, teised teemalehed 26.11)
    # 1.12.2026 (O3): Inimeste tahvlit enam ei ole; selle numbrid on lehe „Kes mida teeb?“ üksikasjade plokkides
    for f in ("ettevotted.html", "avalik-sektor.html", "hanked.html", "too.html", INIM):
        assert 'class="vt-n"' in sait[f] and 'class="tv-arv"' not in sait[f], f


def test_vaite_juures_ei_ole_inimeste_nimesid(sait):
    import vota_kaasa
    assert vota_kaasa.ilma_nimedeta("ERR News 3.11.2026 (Sinisalu, Hiiemaa, Töötukassa)") == "ERR News 3.11.2026"
    assert "(sarnaselt ERR News 3.11)" in vota_kaasa.ilma_nimedeta("ERR 5.11.2026 (sarnaselt ERR News 3.11)")
    assert not any("Sinisalu" in h for h in sait.values())


def test_eli_jarjestus_vaikimisi_kumme_ja_kaardil_pole_tumeda_lauset(sait):
    # Kadri MKUS-i kommentaarid 7.11.2026 õhtul: „näita siin defaultina top kümmet“ ja „võta see lause maha“.
    # Hiljem samal õhtul sai loendist järjestuse muutuse graafik: vaikimisi Top 10, Eesti esile tõstetud.
    ev = sait["ettevotted.html"]  # 14.11.2026: avalehelt läks järjestus teemalehele (avaleht on signaalitahvel)
    osa = ev[ev.rindex("<section", 0, ev.index(">esikümme<")):]
    osa = osa[:osa.index("</section>")]
    assert re.search(r'<button type="button" data-n="10" aria-pressed="true">esikümme<', osa)
    assert '<div class="bump-v" data-n="10">' in osa and "kõik (27)" in osa
    assert re.search(r'<g class="bs f" data-s="[^"]+" tabindex="-?[01]" role="button" aria-label="Eesti">', osa)
    js = (Path(__file__).resolve().parents[1] / "sait" / "sait.js").read_text(encoding="utf-8")
    assert ".jrj[data-piir]" in js and "'kõik ('" in js
    for f, h in sait.items():
        assert "Mida tumedam" not in h, f


def test_el_jarjestuse_viimane_koht_klapib_registriga(A):
    # graafiku 2025. aasta koht peab olema sama, mis pealkirjas registrist (muidu ehitus katkeb)
    y = andmekiht.leia(A, "ettevotete-tehisaru-kasutus", "EE", "uusim:alus")["aasta"]
    koht = andmekiht.koht(A, "ettevotete-tehisaru-kasutus", "EE", y)
    _, k, aastad, _, _ = lehed_ulevaade.el_jarjestus("ettevotete-tehisaru-kasutus", koht_praegu=koht, aasta_praegu=y)
    assert k[y] == koht and aastad[0] <= 2021


def test_ettevotete_uued_riiklikud_numbrid_on_oma_paneelis(sait):
    # Kadri 7.11.2026 (pilt ettevõtete paneelist): liiga palju infot ühel taustal
    h = sait["ettevotted.html"]
    kasutus, uued = _jaotis(h, "kasutus"), _jaotis(h, "kasutus-uued")
    assert "<table" in uued and "Taani" in uued and "Danmarks Statistik" not in kasutus
    assert 'class="vrd">ei ole otse võrreldav' not in h and 'class="usaldus3"' not in kasutus


def test_eli_jarjestuses_ainult_top10_ja_koik(sait):
    """Kadri 8.11.2026 16:28 (avalehe kommentaar): „jäta alles ainult top 10 ja kõik valikud“."""
    for f in ("index.html", "too.html"):
        for osa in re.findall(r'<div class="kogus bump-n"[^>]*>(.*?)</div>', sait[f], re.S):
            if "(27)" in osa:
                assert re.findall(r">(esikümme|esiviisik|esimesed \d+|kõik \(\d+\))<", osa) == ["esikümme", "kõik (27)"], (f, osa)


def test_koik_teemalehed_jargivad_malli_a(sait):
    """Kadri 8.11.2026: sama plokijärjekord igal teemalehel."""
    # 1.12.2026 (O3): Inimeste plokid on lehe „Kes mida teeb?“ üksikasjades samas järjekorras; nende allikaplokk on i-allikad
    assert [sait[INIM].find(x) for x in ('id="andmed"', 'id="t-uuringud"', 'id="t-viited"', 'id="i-allikad"', 'id="t-allikad"')] == sorted(
        sait[INIM].find(x) for x in ('id="andmed"', 'id="t-uuringud"', 'id="t-viited"', 'id="i-allikad"', 'id="t-allikad"'))
    assert sait[INIM].count('id="i-allikad"') == sait[INIM].count('id="t-allikad"') == 1
    for f in ("ettevotted.html", "too.html", "avalik-sektor.html", "hanked.html"):
        h = sait[f]
        jrk = [h.find(x) for x in ('id="andmed"', 'id="t-uuringud"', 'id="t-viited"', 'id="t-allikad"')]
        # Uuringud võivad puududa, kui teemal neid pole (Kadri 11.11.2026); olemasolevate järjekord on sama
        assert jrk[0] != -1 and jrk[2] != -1 and jrk[3] != -1, f
        jrk = [i for i in jrk if i != -1]
        assert jrk == sorted(jrk), f
        # iga sakkidega plokk näitab korraga ühte sakki (Ettevõtetel on kolm sakkidega plokki, Kadri 14.11.2026)
        assert len(re.findall(r'class="sakk-sisu">', h)) == h.count('class="p-tabs andmesakid"') >= 1, f


def test_tehisaru_eitamine_on_oma_roll(sait):
    # Kadri 8.11.2026: „kuidas saab olla, et tehisaru ei mainita, kui isegi pealkirjas on sõna tehisaru“.
    # Kui ettevõte ütleb otse, et tehisaru pole põhjus, on roll ei_pohjus, mitte ei_mainita.
    from sait import lehed_uudised, lehed_ulevaade
    assert lehed_uudised.ROLL["ei_pohjus"] == "tehisaru pole põhjus"
    assert lehed_ulevaade.ROLL_NIMI["ei_pohjus"] == "pole põhjus"
    K = json.loads((ehita.SIIN.parent.parent / "tooelu-seire" / "koondamised_ee.json").read_text(encoding="utf-8"))
    assert "ei_pohjus" in K["rollid"]
    assert next(j for j in K["juhtumid"] if j["id"] == "eesti-energia-2026-11")["roll"] == "ei_pohjus"


def test_pohjamaade_profiil_arvutab_indeksi_otse_kataloogist(A):
    import lehed
    P = lehed.pohjamaade_profiil(A)
    assert len(P) == 9 and sum(p["seirest"] for p in P) == 6
    for p in P:
        assert p["n_po"] >= 3 and p["n"] >= 6  # Eesti ja vähemalt viis teist riiki
        oodatud = (p["pk"] / p["ee"] if p["vp"] else p["ee"] / p["pk"]) * 100
        assert abs(p["indeks"] - oodatud) < 1e-9
    oskus = next(p for p in P if p["mid"] == "eurostat-isoc-ai-iaiuxr-oskus")
    assert oskus["vp"]  # „ei oska“: väiksem on parem, indeks pööratakse
    # Kolm näitajat tulevad kataloogist (kataloog/lae_valis.py laeb need iga päev otse API-st), mitte teise lehe failist
    uis = next(p for p in P if p["mid"] == "uis-teadlased")
    assert not uis["seirest"] and "UIS" in uis["allikas"][0]
    import copy
    B = copy.copy(A)
    B["valis_vaatlused"] = [r for r in A["valis_vaatlused"] if r["moodik"] != "uis-teadlased"]
    with pytest.raises(andmekiht.AndmeViga):
        lehed.pohjamaade_profiil(B)


def test_uuringutulemused_ja_metoodika_on_seire_saidil(sait):
    # Kadri 8.11.2026: uuringutulemused ja metoodika ühes kohas, otse allikatest, samade reeglitega
    av = sait["avalik-sektor.html"]
    for i in ("teekond", "liigid", "moju", "asutused", "kupsus", "rahastus"):  # 17.11.2026: etapid → teekond, oskused → asutused
        assert f'id="{i}"' in av, i
    assert "Prototüübist hindamiseni jõuab 22 protsendipunkti vähem projekte" in tekst(av) and "83% uuendusrahast tuli ELilt" in tekst(av)
    ev = sait["ettevotted.html"]
    assert 'id="arenguseire"' in ev and 'id="pohjamaad"' in ev and "Arvutatud: indeks" in ev
    kl = sait["kuidas-lugeda.html"]
    assert 'id="moisted"' in kl and 'id="numbrid-ei-naita"' in kl and "Seitse asja" in kl
    assert 'id="eesti-otsused"' in sait["tehisaru-maarus.html"] and 'id="strateegiad"' in sait["tehisaru-maarus.html"]


def test_ai_tooriistade_ligipaas_ettevotete_lehel(sait, A):
    # Kadri 9.11.2026 12:32: ligipääsu plokk saidile kohe, märkega „töös, kogumine käib“; valim on uudistepõhine
    S = (A.get("ligipaas") or {}).get("sundmused") or []
    if not S:
        pytest.skip("sisu/ligipaas.json puudub")
    h = sait["ettevotted.html"]
    sec = h[h.index('id="ligipaas"'):]
    sec = sec[:sec.index("</section>")]
    assert "Töös: kogumine käib" in sec
    assert "Kogutud näidetest" in tekst(sec) and "kogutud otsusest" not in tekst(sec)  # B5 28.11.2026: murdu ei tehta
    assert "Näitame arve, mitte osakaale" in sec
    # Riigikontroll 30.05.2025, p 58 käib avaliku sektori kohta: Avaliku sektori lehel (Kadri 14.11.2026)
    assert "33 asutusel puudus asutusesisene kord" not in tekst(sec)
    assert "33 asutusel puudus asutusesisene kord" in tekst(_jaotis(sait["avalik-sektor.html"], "ametnikud"))
    otsused = sec.split('class="lp-lisa"')[0]  # taustaplokkide tabelid ei ole otsused
    assert otsused.count("<tr>") == len(S) + 1  # päis + üks rida otsuse kohta
    assert all("kontroll" not in r for r in S)  # sisemine kontrollimärge ei lähe saidile


def test_ligipaasu_taust_teised_riigid_ja_uuringud(sait, A):
    # Kadri „jah, avalda“ 9.11.2026 19:59: kaks taustaplokki samas jaotises; ainult avalikud allikad, iga rida lingiga,
    # meie soovitust (keskne leht, värav) saidil pole
    K = A.get("ligipaas_kontekst") or {}
    if not K:
        pytest.skip("sisu/ligipaas-kontekst.json puudub")
    # Kadri 14.11.2026: ametnike juhendid on Avaliku sektori lehel, katsed Ettevõtete lehel küsimuse „Kas tehisaru tõstab tootlikkust?“ all
    leht = {"ligipaas-riigid": _jaotis(sait["avalik-sektor.html"], "ametnikud"), "ligipaas-uuringud": _jaotis(sait["ettevotted.html"], "kasu")}
    sec = leht["ligipaas-riigid"] + leht["ligipaas-uuringud"]
    for plokk, read, pk in [("ligipaas-riigid", K["riigid"], "Soome, Holland, Ühendkuningriik ja USA lubavad ametnikel tehisaru kasutada tingimustega"),
                            ("ligipaas-uuringud", K["uuringud"], "Kasu on tegelik, aga mitte igas ülesandes")]:  # 28.11 K2
        osa = leht[plokk]
        pk_osa = osa
        osa = osa[osa.index(f'id="{plokk}"'):]
        osa = osa[:osa.index("</table>")]
        assert pk in tekst(pk_osa)
        assert osa.count("<tr>") == len(read) + 1
        for r in read:
            assert r["url"].startswith("https://") and f'href="{r["url"]}"' in osa
    assert {r["riik"] for r in K["riigid"]} == {"Soome", "Holland", "Ühendkuningriik", "USA (föderaalvalitsus)"}
    assert "Tõendi liik" in sec and "eeltrükk, väike valim" in sec
    assert "värav" not in tekst(sec).lower()
    # kriitiku läbivaatus 9.11.2026: pealkiri ei üldista „teisi riike“; tööriistakeelu vastunäide on algallikaga
    assert "Teised riigid ei keela" not in tekst(sec)
    assert "direction-001-2025-deepseek" in sec
    assert "süstemaatiline ülevaade" in tekst(sec)
    # sama uuring on Töö lehel 14%; taustaplokk ei tohi näidata teist numbrit
    assert "tunnis keskmiselt 15% rohkem pöördumisi" in tekst(sec)


def test_kaart_ilma_eesti_sildita_ja_seotud_korvaltabeliga(sait):
    """Kadri 11.11.2026: kaardil pole Eesti eraldi silti; riigi peal hõljudes tuleb sama riik esile ka teisel pool."""
    js = (Path(__file__).resolve().parents[1] / "sait" / "sait.js").read_text(encoding="utf-8")
    for leht in (INIM, "ettevotted.html"):  # 14.11.2026: avalehel kaarti pole (signaalitahvel)
        h = sait[leht]
        assert 'class="kaart"' in h and "kaart-silt" not in h, leht
        jaotis = h[h.rindex("<section", 0, h.index('class="kaart"')):]
        jaotis = jaotis[:jaotis.index("</section>")]
        kaardil = set(re.findall(r'<path class="k\d[^"]*" d="[^"]*" data-n="([^"]+)"', jaotis))
        teisel = set(re.findall(r'class="jrj-r[^"]*" role="listitem" data-n="([^"]+)"', jaotis)) | \
            set(re.findall(r'<g class="bs[^"]*" data-s="[^"]+" tabindex="-?[01]" role="button" aria-label="([^"]+)"', jaotis))
        assert teisel and teisel <= kaardil, leht  # nimed klapivad, muidu seos ei leia riiki
    seos = js[js.index("// Kaart ja kõrvaltabel"):js.index("// Pikk tabel")]
    assert "seire-riik" in js and "k.seireRiik" in seos and "'.bs[aria-label]'" in seos and "'.jrj-r[data-n]'" in seos


def test_tuhja_uuringute_ja_vaidete_plokki_ei_naidata(sait):
    """Kadri 11.11.2026: „pole veel hinnatud“ plokid ja nende nupud tegid navigatsiooni segaseks."""
    import teemamall as tm
    assert tm.uuringute_plokk([], [], [("x", "Mujal", "")]) == ""
    for f, h in sait.items():
        assert "pole veel hinnatud" not in h, f
        m = re.search(r'<nav class="lehel[^"]*" aria-label="Sellel lehel">(.*?)</nav>', h, re.S)
        for ank in re.findall(r'href="#([^"]+)"', m.group(1) if m else ""):
            assert f'id="{ank}"' in h, (f, ank)  # „Sellel lehel“ ei viita puuduvale plokile
    assert 'id="t-uuringud"' not in sait["hanked.html"]
    hv = re.search(r'<section class="pn" id="t-viited".*?</section>', sait["hanked.html"], re.S).group(0)
    assert "<li>" in hv and hv.count("<li>") == 1 and "Väited" not in hv  # hangete kohta väiteid pole: väidete rida ei tehta


def test_teemalehel_ei_korrata_vaiteid_ega_reegleid(A, sait):
    """Uus ülesehitus 30.11.2026 (plaani tabel): plokid „Mida meedias väidetakse?“ ja „Mis reeglid kehtivad?“ on teemalehtedelt
    ära. Väited on lehel „Kas see on tõsi?“ ja reeglid lehel „Mida riik ja EL otsustavad?“; teemalehel on kummagi kohta
    üks viiterida. Kadri 11.11.2026 kehtib edasi: teemalehel nimetatakse ainult selle teema reegel."""
    import teemamall as tm
    for f, tid, reegleid in ((INIM, "inimesed", 1), ("ettevotted.html", "ettevotted", 1), ("too.html", "too", 1),
                             ("avalik-sektor.html", "avalik-sektor", 2), ("hanked.html", "hanked", 1)):
        h = sait[f]
        assert 'id="t-vaited"' not in h and 'id="t-reeglid"' not in h and 'href="#t-vaited"' not in h, f
        assert "Mida meedias väidetakse?" not in h and "Mis reeglid kehtivad?" not in h and 'class="t-vaited"' not in h, f
        r = re.search(r'<section class="pn" id="t-viited".*?</section>', h, re.S).group(0)
        # Kadri 2.12.2026: leht „Kas see on tõsi?“ on ära, väidete viiterida koos sellega
        assert r.count("<li>") == 1 and "meediaväiteid" not in r and "kas-see-on-tosi" not in r, f
        # 28.11.2026 (ring 2, O3): avalikule sektorile kaks reeglit, teistele üks; tähendus ja tähtajad on ühes kohas
        assert tekst(r).count("kehtib alates") + tekst(r).count("hakkab kehtima") == reegleid, f
        assert 'href="tehisaru-maarus.html#tahtajad"' in r and "<small>" not in r, f  # reegli selgitust siin ei korrata
    # Väidete ja reeglite täielik sisu on oma lehel alles
    assert 'id="tahtajad"' in sait["tehisaru-maarus.html"]
    O = {"otsused": [{"id": "x", "nimi": "Reegel", "kuupaev": "2027-12-02", "mida_tahendab": "…"}], "vaited": []}
    p = tm.viidete_plokk(O, [], "too", lambda v: "", ["x"], tana="2026-11-30")
    assert "hakkab kehtima " + komponendid.kp("2027-12-02") in tekst(p) and "Väited" not in p and "Reeglid selle teema kohta" in p
    assert "kehtib alates" in tm.viidete_plokk(O, [], "too", lambda v: "", ["x"], tana="2028-01-01")
    assert tm.viidete_plokk(O, [], "too", lambda v: "", []) == ""  # tühja plokki ei näidata
    with pytest.raises(andmekiht.AndmeViga):
        tm.viidete_plokk(O, [], "too", lambda v: "", ["puudub"])
    inim = re.search(r'<section class="pn" id="t-uuringud".*?</section>', sait[INIM], re.S).group(0)
    assert inim.count("<li>") == 1 and "GDS" not in inim and "veel pole" not in inim


def test_ettevotted_on_tahvel_maatriks_ja_kokkupandud_plokid(A, sait):
    """Kadri 14.11.2026 valis Ettevõtete lehele „B koos C maatriksiga“: tahvel, Põhjamaade maatriks, siis plokid kokku pandud."""
    import lehed
    h = sait["ettevotted.html"]
    main = re.search(r"<main.*?</main>", h, re.S).group(0)
    # järjekord: h1, tahvel, maatriks, üksikasjad; päises pole numbriplaate ega tühja kõrvalkasti
    # Ring 5 (Kadri 30.11.2026 „Kasutab või saab ka kasu?“): Eesti enda seis on esimesel tahvlil, võrdlused teisel (Eesti ees)
    assert (main.index("</h1>") < main.index('id="tahvel"') < main.index('id="vordlus"') < main.index('id="pohjamaad"')
            < main.index('id="h-uksikasjad"'))
    assert 'data-kpi="ev-' not in h and '<aside class="vastus"' not in h
    tv = _jaotis(h, "tahvel")
    read = _vt_read(tv)
    # Kadri 26.11.2026 (nõrgad numbrid): uudistest kogutud välisfirmade otsuste arv ei ole Eesti ettevõtete seis; rida on
    # tahvlilt maas, plokk on üksikasjades. Katsete rida näitab katsete arvu, mitte „3 katses 4-st“.
    assert [r[1] for r in read] == ["Kui paljud kasutavad?", "Kui paljud saavad kasu?", "Kas kasu on Eesti ettevõtetes näha?",
                                    "Mida näitavad katsed?"]
    vd = _jaotis(h, "vordlus")
    vordlus = _vt_read(vd)
    assert [r[1] for r in vordlus] == ["Kus on Eesti ELis?", "Kas vahe Põhjamaadega kahaneb?", "Kas võimekus on Põhjamaade tasemel?"]
    assert all(f'id="{a}"' in h for a, _ in vordlus) and vd.count('class="tt-liik ') == len(vordlus)
    assert "Soome" not in tekst(tv.split("</header>")[0]) and not any("Põhjamaa" in k or "ELis" in k for _, k in read)
    assert 'id="ligipaas"' in h and h.index('id="h-uksikasjad"') < h.index('id="ligipaas"')
    assert all(f'id="{a}"' in h for a, _ in read)
    # iga rida ütleb tõendi liigi; katsete numbreid ei liideta (iga katse oma ruut ja oma number märkuses)
    assert tv.count('class="tt-liik ') == len(read)
    K = lehed._ligipaasu_kontekst(A)["uuringud"]
    katsed = tv.split("Mida näitavad katsed?")[1].split("</details>")[0]
    assert f'<span class="vt-n">{len(K)} katset</span>' in katsed and "katses" in katsed and not re.search(r"\d+ katses \d+-st", katsed)
    assert "valis seire" in vd.split("Kas võimekus on Põhjamaade tasemel?")[1]
    assert katsed.count('<rect class="tt-r9 ') == len(K) and all(k["uuring"] in html.unescape(katsed) for k in K)
    # maatriks: 9 näitajat × 7 riiki, Eesti veerg raamitud; Põhjamaade võrdlus ei ole enam Võimekuse sakk
    mx = _jaotis(h, "pohjamaad")
    P = lehed.pohjamaade_profiil(A)
    assert mx.count('<td class="ee"') == len(P) == 9 and mx.split("</thead>")[0].count('<th scope="col"') == 9
    tasemel = sum(p["hinnang"] in ("yle", "vahemik") for p in P)
    assert mx.count('class="tt-h ok"') == tasemel and f"{tasemel} / {len(P)}" in vd
    assert 'id="sakk-pm"' not in h
    # plokid on kokkupandult, ankur avab ploki (sait.js avaAnkur)
    for sid in ("andmed", "ligipaas", "kasu", "voimekus", "lopp"):
        assert f'<details class="tt-pl" id="d-{sid}">' in h, sid
    js = (Path(ehita.__file__).parent / "sait.js").read_text(encoding="utf-8")
    assert "details:not([open])" in js


def test_inimesed_on_tahvel_sada_inimest_ja_kasutus_oskused(A, sait):
    """Kadri 14.11.2026 valis Inimeste lehele „A ja B koos“: tahvel, sada inimest, kasutus × digioskused, siis plokid kokku pandud."""
    # 1.12.2026 (otsus O3): samad plokid on lehe „Kes mida teeb?“ üksikasjades, igaüks kokkupandud; oma lehte ei ole
    assert "inimesed.html" not in sait
    h = sait[INIM]
    main = re.search(r"<main.*?</main>", h, re.S).group(0)
    assert (main.index('id="tahvel"') < main.index('id="h-uksikasjad"') < main.index('id="i-tahvel"') < main.index('id="sada"')
            < main.index('id="kasutus-oskused"') < main.index('id="andmed"'))
    assert main.count('id="h-uksikasjad"') == 1  # üks üksikasjade rühm, mitte kaks
    for sid in ("inimesed-tahvel", "inimesed-sada", "inimesed-kasutus-oskused"):
        assert f'<details class="tt-pl" id="d-{sid}"><summary>' in main, sid
    assert 'data-kpi="in-' not in h and '<aside class="vastus"' not in h
    tv = _jaotis(h, "i-tahvel")
    read = _vt_read(tv)
    assert len(read) >= 5 and all(f'id="{a}"' in h for a, _ in read)
    assert "ühtne metoodika" in tv
    # Kadri 26.11.2026 (nõrgad numbrid): naabrite kasvu rida (Eurostati aasta vs riiklik järgmine aasta) on tahvlilt maas;
    # tööl kasutamise jagaja on hõivatud ja oskuste rida näitab mõlema allika arvu
    assert "naabrid" not in tv and [k for _, k in read].count("Kui paljud töötajad kasutavad tööl?") == 1
    th0, th = andmekiht.tooalane_hoivatutest(A)
    too_rida = tv.split("Kui paljud töötajad kasutavad tööl?")[1].split("</details>")[0]
    assert f'<span class="vt-n">{komponendid.pr(th["vaartus"])}%</span>' in too_rida and "hõivatutest" in too_rida
    assert f'aasta varem {komponendid.pr(th0["vaartus"])}%' in too_rida and "Kõigist 16–74-aastastest" in too_rida
    assert f'>{komponendid.pr(th["vaartus"])}% Eesti hõivatutest</b>' in _jaotis(h, "tool")
    os_rida = tv.split("Kui paljusid takistab oskuste puudus?")[1].split("</summary>")[0]
    assert "Eurostat" in os_rida and "Statistikaameti järgi" in os_rida
    # sada inimest: 100 ruutu Eesti ja ELi kohta; rühmad samast küsitlusest ega kattu
    sada = _jaotis(h, "sada")
    assert sada.count('<rect class="tt-w ') == 200
    y = andmekiht.leia(A, "inimeste-tehisaru-kasutus", "EE", "uusim:alus")["aasta"]
    k, t, o = (andmekiht.leia(A, n, "EE", y)["vaartus"] for n in ("inimeste-tehisaru-kasutus", "tooalane-tehisaru-kasutus", "tehisaru-oskuse-puudus"))
    vahvel = sada.split("<svg")[1].split("</svg>")[0]
    assert vahvel.count("tt-w tool") == sum(j + 0.5 <= t for j in range(100))
    assert vahvel.count("tt-w muu") == sum(j + 0.5 > k + o for j in range(100))
    # hajuvusgraafik: 27 riiki, Eesti esile tõstetud, seos ei näita põhjust
    sk = _jaotis(h, "kasutus-oskused")
    for svg in sk.split('class="tt-sc-')[1:]:  # lai ja telefoni kitsas joonis, samad punktid
        svg = svg.split("</svg>")[0]
        assert svg.count('<circle class="tv-c"') + svg.count('<circle class="tv-ee"') == 27 and svg.count('<circle class="tv-ee"') == 1
    assert "ei näita põhjust" in sk and "neid ei liideta" in sk
    for sid in ("andmed", "digi", "ei-oska", "lopp"):
        assert f'<details class="tt-pl" id="d-{sid}">' in h, sid


def test_vahvel_ei_luba_ule_saja_protsendi():
    import teema_tahvel
    with pytest.raises(andmekiht.AndmeViga):
        teema_tahvel.vahvel([("tool", 60), ("oska", 50)], "x")


def test_avalik_sektor_on_tahvel_teekond_ja_asutused(A, sait):
    """Kadri 17.11.2026 valis Avaliku sektori lehele „A ja C koos“: tahvel, uuenduse teekond, 48 asutust, siis plokid kokku pandud."""
    h = sait["avalik-sektor.html"]
    main = re.search(r"<main.*?</main>", h, re.S).group(0)
    assert main.index("</h1>") < main.index('id="tahvel"') < main.index('id="teekond"') < main.index('id="asutused"') < main.index('id="h-uksikasjad"')
    assert 'data-kpi="' not in h and 'class="vastus' not in h
    tv = _jaotis(h, "tahvel")
    read = _vt_read(tv)
    assert len(read) == 6 and all(f'id="{a}"' in h for a, _ in read)
    # väiteid avaliku sektori kohta pole: lehel pole väidete linki, mis viiks tühja kohta
    assert 'href="#t-vaited"' not in h
    # teekond: viis etappi laias ja kitsas joonises, fookus pärast suurimat langust
    tk = _jaotis(h, "teekond")
    for svg in tk.split('class="tt-svg tt-sc-')[1:]:
        svg = svg.split("</svg>")[0]
        assert svg.count('<rect class="tv-v"') == 2 and svg.count('<rect class="tt-jr m"') == 3
    assert "Prototüübist hindamiseni jõuab 22 protsendipunkti vähem projekte" in tekst(tk) and "Kulud ja tulud" in tk
    # asutused: üks ruut = üks vastanud asutus; korrata asutused on kasutajate hulgas
    asu = _jaotis(h, "asutused")
    R = {r["ruhm"]: int(r["vaartus"]) for r in A["leiud_arvud"] if r["leid"] == "rk-ai-kord"}
    assert asu.count('<i class="av-q a"></i>') == R["korrata"] + 1  # + legend
    assert asu.count('<i class="av-q b"></i>') == R["kasutab"] - R["korrata"] + 1
    assert asu.count('<i class="av-q c"></i>') == R["vastas"] - R["kasutab"] + 1
    assert "Arvud ei käi kõigi Eesti asutuste kohta" in asu and "riigikontroll.ee" in asu
    # sama joonis pole kaks korda: etapid ja oskused on ainult tahvli all
    assert 'id="etapid"' not in h and 'id="oskused"' not in h and 'id="g-hindamine"' not in h
    for sid in ("andmed", "ametnikud", "lopp"):
        assert f'<details class="tt-pl" id="d-{sid}">' in h, sid


def test_avaliku_sektori_tahvel_kukub_kui_andmed_pealkirja_ei_toeta(A):
    import avalik_tahvel
    muuda = lambda i, x: dict(A, avalik={k: (dict(r, vaartus=x) if r["id"] == i else r) for k, r in A["avalik"].items()})  # noqa: E731
    with pytest.raises(andmekiht.AndmeViga):
        avalik_tahvel.Andmed(muuda("etapp-hindamine", "50"))  # suurim langus ei ole enam prototüübist hindamiseni
    with pytest.raises(andmekiht.AndmeViga):
        avalik_tahvel.Andmed(muuda("indeks-moju-max", "0.3"))  # mõju ei ole enam alla 0,25
    arvud = [dict(r, vaartus="45") if r["leid"] == "rk-ai-kord" and r["ruhm"] == "korrata" else r for r in A["leiud_arvud"]]
    with pytest.raises(andmekiht.AndmeViga):
        avalik_tahvel.Andmed(dict(A, leiud_arvud=arvud))  # korrata asutusi ei saa olla rohkem kui kasutajaid


def test_teemalehtede_tahvel_vastab_sonaga(sait):
    """Kadri 25.11.2026: oluline enne valikulist, „this logic needs to be redone in other pages as well“.
    Igal teemalehel on tahvli rida küsimus, vastus sõnaga, üks number ja pilt; märkus, tõend ja allikas avanevad real."""
    # 1.12.2026 (O3): Inimeste tahvlit enam ei ole (kordas lehe „Kes mida teeb?“ tahvlit)
    for f in ("ettevotted.html", "avalik-sektor.html", "hanked.html", "too.html"):
        tv = _jaotis(sait[f], "tahvel")
        read = tv.split('<details class="vt-r">')[1:]
        # Ettevõtete tahvlil on ringist 5 neli rida (kasutus, kasu statistikas, Eesti uuring, katsed); võrdlused on tahvlil „vordlus“
        assert (4 if f == "ettevotted.html" else 5) <= len(read) <= 6, f
        assert "<table" not in tv and 'class="tt-us"' not in tv and "Rida viib oma plokki" not in tv, f
        for r in read:
            kokku, lahti = r.split("</summary>")
            sona, arv = re.search(r'<span class="vt-s"><b>(.*?)</b><span class="vt-n">(.*?)</span>', kokku, re.S).groups()
            assert sona.strip() and not re.search(r"\d,\d|%", sona), (f, sona)        # sõna, mitte teine number
            assert len(re.findall(r"\d+(?:,\d+)?%", tekst(arv))) <= 1, (f, arv)         # üks küsimus, üks number
            assert "<svg" in kokku and "<dt>Märkus</dt>" in lahti and "<dt>Allikas</dt>" in lahti and 'class="tt-liik ' in lahti, f
            assert "<dt>Märkus</dt>" not in kokku and 'class="tt-liik ' not in kokku, f


# ---- Läbivaatus 28.11.2026 (dokument WRhKXgevVHxfpiF9Jr4ZUa; Kadri valis „Jah, kõik soovitused“) ----

def test_mis_tuleb_ei_korda_eli_reeglit_ja_kuu_tapsus_jaab_kuuks():
    """A1/A2: ELi reegel tuli kaks korda (otsuste failist ja uudisest teise kuupäevaga); kuu täpsusega tähtaeg näitas 1. päeva."""
    import datetime
    import avaleht_tahvel as at
    A = {"otsused": [{"kuupaev": "2026-12-02", "nimi": "Keeld", "kelle_jaoks": "pakkujad"},
                     {"kuupaev": "2027-03", "nimi": "Kuu tähtaeg", "kelle_jaoks": "kõik"}],
         "uudised": [{"teema": "riik", "tahtaeg": "2026-12-15", "valdkond": "tehisaru", "asutus": "Euroopa Parlament", "pealkiri": "EL keeld"},
                     {"teema": "riik", "tahtaeg": "2027-01-10", "valdkond": "digiriik", "asutus": "RIA", "pealkiri": "Digikukkur"},
                     {"teema": "riik", "tahtaeg": "2027-02-01", "valdkond": "tehisaru", "asutus": "MKM", "pealkiri": "Eesti tähtaeg"}]}
    t = at.tulevad_tahtajad(A, datetime.date(2026, 11, 28))
    assert [x[2] for x in t] == ["el", "ee", "el"]  # Euroopa asutuse uudis ja mitte-tehisaru tähtaeg jäävad ära
    assert t[-1][4] == "2027-03" and komponendid.kp(t[-1][4]) != komponendid.kp("2027-03-01")
    # kuu täpsusega tähtaeg jääb nähtavale kogu selle kuu
    assert any(x[1] == "Kuu tähtaeg" for x in at.tulevad_tahtajad(A, datetime.date(2027, 3, 20)))
