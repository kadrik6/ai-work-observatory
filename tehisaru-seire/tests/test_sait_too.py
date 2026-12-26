"""Saidi (sait/) töö vaated: koondamised, töötus, hõive, ametite avatus, kuulutused ja töövahendid."""

import csv
import html
import json
import re

import pytest

from sait_abi import INIM, JUUR, OMA, SAMAS, TEINE, _jaotis, ehita, tekst
import andmekiht
import komponendid
import lehed_ulevaade
import lehed_uudised


def test_hoive_muutus_ainult_molemal_aastal_avaldatud_lahtritest(A):
    g = A["kokkupuude"]["aeg_uhtlane"][("EE", "T")]
    assert round((g[max(g)]["muud"] / g[2022]["muud"] - 1) * 100, 1) == 3.7


def test_vahter_silt_ja_wef_ilma_nimeta(A):
    assert A["uuringud"]["vahter2026"]["silt"] == "tugev andmestik, nõrk tulemus"
    assert not any("Hundimägi" in (v["kes"] + v["valjaanne"] + v["selgitus"]) for v in A["vaited"])


def test_kokkupuute_osad_summeeruvad_ja_pealkiri_tuleb_andmetest(A, sait):
    K = A["kokkupuude"]
    assert abs(sum(K["osa"].values()) + K["liigitamata"] - 100) < 0.01
    assert K["ilo_ameteid"] == 427 and K["ilo_avatud_ameteid"] == 112  # ILO WP140 tabel A1
    # Kadri 14.11.2026: h2 ei korda h1 (30% avatud ametites); h2 vastab, kui paljud on kõige avatumates, 30% on lisareal
    h2 = re.search(r'<h2 id="h-kokkupuude">(.*?)</h2>\s*<p class="h-lisa">(.*?)</p>', sait["too.html"], re.S)
    assert f'{komponendid.pr(K["avatud"], 0)}%' in h2.group(2)
    assert f'<b>{komponendid.pr(K["korge"], 0)}% töötajatest on kõige avatumates ametites</b>' in h2.group(1)


def test_kokkupuude_ei_ole_moju_ja_el_vordlus_on_eraldi(sait):
    s = sait["too.html"]
    jaotis = s[s.index('id="kokkupuude"'):s.index('id="hoive"')]
    assert "Kokkupuude ei ole mõju" in jaotis
    # ELi ligikaudne võrdlus on tekstis, mitte Eesti 4-kohalise numbriga samal graafikul
    graafik = jaotis[jaotis.index("<figure"):jaotis.index("</figure>")]
    assert "ELile" not in graafik and "EL " not in graafik


def test_astmete_naited_on_suurimad_nimega_ametid(tmp_path):
    """Kadri 26.11.2026: astme juures on kolm suurimat ametit. Nimi tuleb Statistikaameti tabelist PA633,
    jääkrühm „mujal liigitamata“ ei ole näide ja nimeta amet peatab ehituse."""
    import shutil
    sisu = JUUR / "sait" / "sisu"
    K = andmekiht.arvuta_kokkupuude(sisu)
    assert set(K["naited"]) == set(andmekiht.ASTMED)
    ilo = {r["isco4"]: r["aste"] for r in andmekiht.loe_csv(sisu / "ilo-kokkupuude-2025.csv")}
    ee = [r for r in andmekiht.loe_csv(sisu / "ee-tootajad-ametid-2022.csv") if len(r["kood"]) == 4 and r["kood"] in ilo]
    assert all(r["nimi_et"] for r in ee)
    for a, naited in K["naited"].items():
        sobib = sorted((r for r in ee if ilo[r["kood"]] == a and "mujal liigitamata" not in r["nimi_et"]),
                       key=lambda r: (-int(r["tootajad_fte"]), r["kood"]))
        assert [x["kood"] for x in naited] == [r["kood"] for r in sobib[:andmekiht.NAITEID]]
        assert all(x["aste"] == a and "mujal liigitamata" not in x["nimi"] for x in naited)
    assert K["naited"]["4"][0]["nimi"] == "Raamatupidamise kontoritöötajad" and K["naited"]["1"][0]["nimi"] == "Poemüüjad"
    for f in ("ilo-kokkupuude-2025.csv", "ee-tootajad-ametid-2022.csv", "eurostat-hoive-ametid-2025.csv", "eurostat-hoive-ametid-2021-2025.csv"):
        shutil.copy(sisu / f, tmp_path / f)
    p = tmp_path / "ee-tootajad-ametid-2022.csv"
    p.write_text(p.read_text(encoding="utf-8").replace(",Poemüüjad\n", ",\n", 1), encoding="utf-8")
    with pytest.raises(andmekiht.AndmeViga):
        andmekiht.arvuta_kokkupuude(tmp_path)


def test_ametinimi_loetelus():
    import too_tahvel
    assert too_tahvel._naide("Poemüüjad") == "poemüüjad" and too_tahvel._naide("IKT kasutajatoe tehnikud") == "IKT kasutajatoe tehnikud"
    assert too_tahvel._as_x(too_tahvel.AS_LO - 5) == 0 and too_tahvel._as_x(too_tahvel.AS_HI + 5) == 100


def test_kokkupuute_andmed_kukuvad_valjult(tmp_path):
    import shutil
    sisu = JUUR / "sait" / "sisu"
    for f in ("ilo-kokkupuude-2025.csv", "ee-tootajad-ametid-2022.csv", "eurostat-hoive-ametid-2025.csv"):
        shutil.copy(sisu / f, tmp_path / f)
    p = tmp_path / "ilo-kokkupuude-2025.csv"
    p.write_text(p.read_text(encoding="utf-8").replace("1111,ei,", "1111,kõrge,", 1), encoding="utf-8")
    with pytest.raises(andmekiht.AndmeViga):
        andmekiht.arvuta_kokkupuude(tmp_path)


def test_hoive_aegrida_naised_ja_mehed_annavad_kokku(tmp_path):
    read = list(csv.DictReader(open(JUUR / "sait" / "sisu" / "eurostat-hoive-ametid-2021-2025.csv", encoding="utf-8")))
    ee = {(r["sugu"], r["isco"]): r for r in read if r["geo"] == "EE"}
    for (sugu, isco), r in ee.items():
        if sugu != "T" or ("F", isco) not in ee:
            continue
        for y in ("2021", "2022", "2023", "2024", "2025"):
            f, m, t = ee[("F", isco)][y], ee[("M", isco)][y], r[y]
            if f and m and t:
                assert abs(float(f) + float(m) - float(t)) <= 0.15, (isco, y)


def test_ulevaate_tootuse_kuunumber_tuleb_failist(sait):
    kuu, v = lehed_ulevaade.tootus()["EE"][-1]
    rida = tekst(_jaotis(sait["uudised.html"], "teemad").split('href="too.html"')[1].split("</tr>")[0])
    assert f"{komponendid.pr(v)}%" in rida and f"töötus · {komponendid.KUUD[int(kuu[5:]) - 1]} {kuu[:4]}" in rida
    # 5.11 sisuloogika: töötus ei ole avalehe h1-s tehisaru kasutuse kõrval
    assert "töötus" not in re.search(r"<h1>(.*?)</h1>", sait["uudised.html"], re.S).group(1)


def test_too_vaates_on_eesti_tooturg_praegu(A, sait):
    h = sait["too.html"]
    assert 'id="tootus-kuud"' in h and 'id="koondamised"' in h
    juhtumid = A["koondamised"]["juhtumid"]
    assert 'class="kk"' not in h  # kaardid võeti maha (Kadri 7.11.2026 08:48)
    # Kadri 2.12.2026: pealkiri ei räägi enam sellest, mida ettevõte tehisaru kohta ütles, vaid tegevusalast
    h2 = h.split('id="h-koondamised">')[1].split("</h2>")[0]
    assert f"Kogutud {len(juhtumid)} koondamisteatest" in h2 and "tehisaru" not in h2
    # koondamisteadete loend on ainult Töö vaates; avalehel on koondajate kokkuvõte (#koondajad, 29.11.2026)
    assert 'id="koondamised"' not in sait["index.html"]


def test_koondamiste_visuaali_pealkiri_tuleb_andmetest(A, sait):
    j = A["koondamised"]["juhtumid"]
    arv = lambda r: r["arv_eestis"] if r.get("arv_eestis") is not None else r.get("arv_ulem")  # noqa: E731
    kokku = sum(arv(r) for r in j if arv(r))
    h3 = sait["too.html"].split('id="h-koondamised-v">')[1].split("</h3>")[0]
    assert h3 == "Koondamisteated ettevõtte tegevusala järgi"  # Kadri 2.12.2026: värv näitab tegevusala
    # Kadri 26.11.2026 (nõrgad numbrid): uudistest kogutud teated ei ole kõigi koondamiste loend. Pealkirjad ütlevad arvu
    # ilma jagajata; kogutud teadete arv ja töökohtade summa on eraldi lauses koos põhjendusega.
    h2 = sait["too.html"].split('id="h-koondamised">')[1].split("</h2>")[0]
    for h_ in (h2, h3):
        assert "koondamisest" not in h_ and "töökohast" not in h_ and not re.search(r"\d-st\b", h_), h_
    ps = sait["too.html"].split('id="h-koondamised-v">')[1].split('<div class="kr-aeg">')[0]
    assert f"Kogutud on {len(j)} koondamisteadet" in ps and f"{kokku} töökohta" in ps and "osakaalu ei arvutata" in ps


def test_iga_koondamine_on_tulbal_ja_tabelis_arvu_pohjuse_ja_lingiga(A, sait):
    # Kadri MKUS-i kommentaar 7.11.2026 08:48: kaardid maha, koondatute arv, põhjus ja link alumisse tabelisse
    from lehed_ulevaade import koondamise_arv
    h = sait["too.html"]
    tulbad = re.findall(r'<div class="kr" data-k="([^"]+)"', h)
    # Kadri 26.11.2026: teated ajajärjekorras (uuemad üleval), mitte suuruse järgi; kuu on vahepealkiri
    kp_ = {r["id"]: r["kuupaev"] for r in A["koondamised"]["juhtumid"]}
    assert [kp_[k] for k in tulbad] == sorted(kp_.values(), reverse=True)
    vis = h[h.index('id="koondamised-visuaal"'):h.index('class="kr-leg"')]
    kuud = [re.sub(r' <span class="kr-st">.*?</span>', '', k) for k in re.findall(r'<p class="kr-kuu">(.*?)</p>', vis)]
    assert len(kuud) == len({v[:7] for v in kp_.values()}) == vis.count('class="kr-ribad"')
    assert kuud[0] == f'{komponendid.KUUD[int(max(kp_.values())[5:7]) - 1].capitalize()} {max(kp_.values())[:4]}'
    assert "uuemad üleval" in vis and "ei ole kõigi Eesti koondamiste loend" in vis
    tabel = _jaotis(h, "palkamine")
    read = re.findall(r'<div class="pk-k" id="pk-([^"]+)"', tabel)
    assert sorted(tulbad) == sorted(read) == sorted(r["id"] for r in A["koondamised"]["juhtumid"])
    for r in A["koondamised"]["juhtumid"]:
        rida = tabel.split(f'id="pk-{r["id"]}"')[1]
        assert f"<b>{koondamise_arv(r)}</b>" in rida.split("</div>")[0]
        osa = rida.split("</tr>")[0]
        # 28.11.2026 (A5): põhjus lõpeb tervel lausel, poolikut lauset ei näidata
        assert komponendid.e(lehed_uudised.terve_lause(r["pohjus"])) in osa and f'href="{komponendid.e(r["url"])}"' in osa, r["id"]
    for k in ("<th scope=\"col\">Koondab Eestis</th>", "<th scope=\"col\">Põhjus ettevõtte sõnul</th>"):
        assert k in tabel


def test_eesti_energia_koondamine_on_too_vaates(sait):
    # Kadri 6.11.2026: Eesti Energia koondamine oli uudistes, aga mitte Töö vaate koondamistes
    h = sait["too.html"]
    assert 'data-k="eesti-energia-2026-11"' in h and "vähemalt 390" in h


def test_palkamise_pealkiri_tuleb_andmetest(A, sait):
    # Leht loeb ainult firmasid, kelle koondamisteade on lehel (värav võib osa teateid ootele jätta, 23.12.2026)
    lehel = {j["ettevote"] for j in A["koondamised"]["juhtumid"]}
    k = [f for nimi, f in A["koondajad"]["firmad"].items() if nimi in lehel and f["otsib"].get("kontrollitud")]
    # 28.11.2026 (A4, K4): loetakse ainult kehtivaid kuulutusi ja arvud on numbritena
    kuulutusi = sum(1 for f in k for a in f["otsib"]["ametid"] if lehed_uudised._kuulutus_kehtib(a))
    h2 = sait["too.html"].split('id="h-palkamine">')[1].split("</h2>")[0]
    assert f"({kuulutusi} kuulutust)" in h2 and "Kontrollitud koondajatest" in h2 and f"{len(k)} kontrollitud koondajast" not in h2


def test_koondamised_on_uks_plokk(sait):
    # Kadri 6.11.2026 22:27, ettepanek 6: graafik ühes plokis; 7.11 08:48 kaardid maha, link tabelisse
    osa = _jaotis(sait["too.html"], "koondamised")
    assert 'id="koondamised-visuaal"' in osa and 'class="kk-v"' not in osa and 'href="#palkamine"' in osa


def test_eesti_toode_pohinumbrid_on_tabelis(A, sait):
    # Kadri MKUS-i kommentaar 7.11.2026 08:53: „näita siin tabelis veel lisaks olulisemaid KPIsid nende tööde kohta“
    osa = _jaotis(sait["too-kirjandus.html"], "eesti-allikad")
    assert '<th scope="col">Põhinumbrid</th>' in osa
    for t in A["publikatsioonid"]["eesti_kpi"]["tood"]:
        for k in t["kpi"]:
            assert f'<b>{komponendid.e(k["vaartus"])}</b>' in osa, t["too"]
    # põhinumbritega tööd on tabeli alguses (vaikimisi on näha 12 rida)
    esimene = osa.split("<tbody>")[1].split("</tr>")[0]
    assert 'class="ee-k"' in esimene


def test_vabad_ametikohad_tulevad_statistikaametist(sait):
    # Kadri 7.11.2026: mida, kus ja mis valdkonnas palgatakse; ametlik osa on Statistikaameti PAV011 ja PAV014
    import csv
    R = list(csv.DictReader(open(ehita.SIIN / "sisu" / "vabad-ametikohad.csv", encoding="utf-8")))
    kv = lambda p: (int(p.split()[0]), ["I", "II", "III", "IV"].index(p.split()[1]))  # noqa: E731
    viimane = max((r["periood"] for r in R if r["tabel"] == "PAV011"), key=kv)
    kokku = next(float(r["vaartus"]) for r in R if r["tabel"] == "PAV011" and r["periood"] == viimane
                 and r["nimi"].startswith("Kokku") and r["naitaja"] == "Vabade ametikohtade arv")
    osa = _jaotis(sait[TEINE], "vabad-kohad")
    h2 = osa.split('id="h-vabad-kohad">')[1].split("</h2>")[0]
    assert f"{kokku:,.0f}".replace(",", " ") + " vaba ametikohta" in h2
    assert "PAV011" in osa


def test_vabad_kohad_jarjestuse_muutus_aastate_kaupa(sait):
    # Kadri 7.11.2026 20:41 ja 20:43: tulpade asemel järjestuse muutus aastates (näidise järgi), mitu aastat
    osa = _jaotis(sait[TEINE], "vabad-kohad")
    assert 'class="bump-k"' in osa and 'class="ribad lihtne"' not in osa.split('class="vk-kus"')[0]
    aastad = re.findall(r'<text class="bump-a"[^>]*>(\d{4})</text>', osa)
    assert len(set(aastad)) >= 8  # vähemalt 8 aastat, sama kvartal igal aastal
    assert re.search(r'data-n="5"[^>]*>esiviisik<', osa) and "kõik (" in osa
    assert osa.count('class="bs f"') >= 1  # üks esiletõstetud tegevusala
    vaikimisi = re.search(r'<div class="bump-v" data-n="(\d+)">', osa).group(1)
    assert vaikimisi == "10"
    assert "Haridus" in tekst(osa)


def test_tootus_eli_jarjestus_aastate_kaupa(sait):
    # Kadri 7.11.2026 20:53: järjestuse graafik ka teistele andmetele, mis näitavad muutust ajas
    osa = _jaotis(sait["too.html"], "tootus-el")
    aastad = set(re.findall(r'<text class="bump-a"[^>]*>(\d{4})</text>', osa))
    assert len(aastad) >= 8 and 'class="bs f"' in osa and "kõik (27)" in osa
    assert "kõrgeim" in tekst(osa) and "une_rt_a" in osa


def test_koondajate_tabel_on_viie_veeruga_ja_selgitus_klopsu_taga(sait):
    t = _jaotis(sait["too.html"], "palkamine")
    assert t.split("<thead>")[1].split("</thead>")[0].count("<th ") == 5
    assert "<summary>Täpsustused: ametiliigid ja mida tabel ei näita</summary>" in t


def test_ai_kuulutused_filtreeritavad_ruhma_ja_maakonna_jargi(sait):
    h = sait[SAMAS]
    jao = h[h.index('id="ai-kuulutused"'):]
    jao = jao[:jao.index("</section>")]
    assert 'class="h-otsing" data-uhik="kuulutust"' in jao
    assert 'aria-label="Otsi kuulutustest"' in jao
    assert '<select data-kus aria-label="Maakond">' in jao
    assert 'data-r="ai_amet"' in jao and 'data-r="andmeamet"' in jao
    assert 'table class="h-tabel"' in jao
    import re
    read = re.findall(r'<tr data-ruhm="([^"]+)" data-kus="([^"]*)" data-otsi="([^"]+)">', jao)
    assert read and all(o == o.lower() for _, _, o in read)
    valikud = set(re.findall(r'<option value="([^"]+)">', jao))
    assert {k for _, k, _ in read if k} == valikud


def test_too_leht_teemamall_a(sait):
    """Kadri 8.11.2026: teemaleht A järgi: number, andmed sakkides, uuringud, väited, reeglid, allikad; vanad ankrud alles."""
    h = sait["too.html"]
    # 17.11.2026: numbriplaatide asemel tahvel, tõendikaart ja astmed; plokid on nende all kokkupandult
    # 25.11.2026 (oluline enne valikulist): tahvli all on nähtaval töötus, koondamised ja astmed; tõendikaart on üksikasjades
    # 28.11.2026 (läbivaatus O4): töötus on andmesakkides esimene, nähtaval on koondamised ja avatud ametid
    # 30.11.2026 (2. samm): koondajad tulid avalehelt siia; kuulutused, vabad kohad ja portaalid läksid suuna lehtedele
    jrk = [h.index(x) for x in ('id="tahvel"', 'id="koondamised"', 'id="koondajad"', 'id="astmed"', 'id="toendid"', 'id="andmed"',
                                'id="tootus-kuud"', 'id="t-viited"', 'id="t-allikad"')]
    assert jrk == sorted(jrk)
    assert 'id="t-uuringud"' not in h  # Kadri 11.11.2026: uuringud on alamlehel Töö › Uuringud
    for vana in ("tootus-kuud", "koondamised", "tootus-el", "palkamine", "tulevik"):
        assert f'id="{vana}"' in h, vana
    for f, kolinud in ((TEINE, ("vabad-kohad",)), (SAMAS, ("ai-kuulutused", "ulesanded")), (OMA, ("ettevotlus",))):
        for a in kolinud:  # plokk on saidil ühes kohas
            assert f'id="{a}"' in sait[f] and f'id="{a}"' not in h, a
    sakid = re.findall(r'role="tab" id="sakk-([a-z-]+)-n" aria-controls="sakk-\1" aria-selected="(true|false)"', h)
    # 28.11.2026 (O4): töötus on esimene ja avatud sakk
    assert len(sakid) == 3 and [s for s, v in sakid if v == "true"] == ["tootus"]
    assert len(re.findall(r'class="sakk-sisu" hidden>', h)) == 2
    assert "august 2026" in h[h.index('id="t-allikad"'):]


def test_avatumad_ametid_on_tulpdiagramm(A, sait):
    # Kadri 9.11.2026: „see siin vajab normaalset visuaali“ – ametite tabel tulpadeks, tabel klõpsu taga
    leht = next(h for h in sait.values() if 'id="kokkupuude"' in h)
    osa = _jaotis(leht, "kokkupuude")
    K = A["kokkupuude"]
    assert len(re.findall(r'class="ar-r( a4)?"', osa)) == len(K["ametid"])
    assert osa.count('class="ar-r a4"') == sum(1 for r in K["ametid"] if str(r["aste"]) == "4")
    assert 'class="ar" data-piir="12"' in osa
    assert osa.index('class="ar"') < osa.index("<summary>Näita andmetabelit</summary>")


def test_gem_eksperthinnang_on_eraldi_sakis(A, sait):
    # Kadri 9.11.2026 („lisa“): GEM-i ekspertide hinnang Eurostati kasutuse kõrvale, selgelt märgitud ja oma skaalal
    L = A["leiud"]["gem-ai-teadlikkus"]
    v = next(r for r in A["leiud_arvud"] if r["leid"] == L["id"])["vaartus"]
    assert L["url"].startswith("https://www.gemconsortium.org/") and L["koht"] and L["kontrollitud"]
    h = sait["ettevotted.html"]
    assert 'id="sakk-gem-n"' in h
    osa = _jaotis(h, "gem")
    assert "Eksperthinnang, mitte mõõtmine." in osa
    assert f"Eesti {v.replace('.', ',')}" in osa
    # ei ole Eurostati %-teljel ega samas plokis kui ELi kaart
    assert 'class="gem-skaala"' in osa and 'class="gem-skaala"' not in _jaotis(h, "kasutus")
    assert "ei ole võrreldavad" in tekst(osa)


def test_koondamised_ei_ole_esikohal(sait):
    """Kadri 11.11.2026: koondamised olid liiga suure fookuse all (esimese saki 3/4). Uudiste filtris pole koondamisel
    oma nuppu: see on töö all (Kadri 11.11.2026: „võta koondamine siit ära, see info peaks koonduma töö alla“).
    Kadri 25.11.2026 valis Töö lehe põhigraafikuteks töötuse kuu kaupa ja koondamised: töötus on koondamiste ees, mõlemad
    on nähtaval (mitte sakis) ja pikk tabel „Keda koondajad otsivad“ avaneb koondamiste graafiku all klõpsuga."""
    h = sait["too.html"]
    sakid = re.findall(r'role="tab" id="sakk-([a-z-]+)-n"[^>]*>([^<]+)</button>', h)
    # 28.11.2026 (läbivaatus O4, Kadri valis „Jah, kõik soovitused“): töötus liikus nähtavalt alalt esimeseks andmesakiks,
    # sest see ei vasta lehe küsimusele „kas tehisaru muudab tööd“; nähtaval on koondamised ja avatud ametid
    # 30.11.2026 (2. samm): vabad kohad, portaalid ja tehisaru kuulutused on lehtedel „Kus on võimalus?“
    assert [s for s, _ in sakid] == ["tootus", "tootus-el", "prognoos"]
    assert h.index('id="andmed"') < h.index('id="tootus-kuud"') < h.index('id="reg-tootud"')
    nahtav = h[h.index('id="koondamised"'):h.index('id="astmed"')]
    assert nahtav.index('<details class="tt-pl tt-yksi" id="d-palkamine">') < nahtav.index('id="palkamine"')
    assert 'role="tabpanel"' not in nahtav and nahtav.count("<details") == h[h.index('id="palkamine"'):h.index('id="astmed"')].count("<details") + 1
    # vana jagatud link (?sakk=sakk-koondamised) leiab ploki üles: plokk kannab vana saki nime ja sait.js kerib sinna
    assert 'id="koondamised" data-vana-sakk="sakk-koondamised"' in h and 'id="tootus-kuud" data-vana-sakk="sakk-tootus"' in h
    assert "data-vana-sakk" in (JUUR / "sait" / "sait.js").read_text(encoding="utf-8")
    u = sait["uudised.html"]
    for rid in ("eesti-uudised", "maailma-uudised"):
        osa = u[u.index(f'id="{rid}"'):]
        osa = osa[osa.index('aria-label="Vali teema"'):]
        nupud = re.findall(r'<button type="button" data-f="([a-z_]*)"', osa[:osa.index("</div>")])
        assert nupud[0] == "" and "koondamine" not in nupud, (rid, nupud)
    assert lehed_uudised.TEEMA_FILTER["koondamine"] == "too"
    assert 'data-teema="koondamine"' not in u
    assert "Suur uudis: riigi otsus, ametlik statistika või üle 50 koondatu" in u


def test_tootukassa_pole_tooandja_tulp(sait):
    """Kadri 11.11.2026: „Töötukassa kaudu“ tulp tööandjate graafikus pole kasulik; see on märkusena graafiku all."""
    osa = _jaotis(sait[SAMAS], "ai-kuulutused")
    graafik = osa[osa.index("Kes otsib"):osa.index("Kus: maakond")]
    assert "Töötukassa kaudu (eri" not in graafik.split('class="ps"')[0]
    assert re.search(r"Lisaks \d+ kuulutust Töötukassa kaudu", graafik)


def test_too_on_tahvel_toendikaart_ja_astmed(A, sait):
    """Kadri 17.11.2026 valis Töö lehele „A ja C koos“: tahvel, kus on tõendeid, hõive avatuse astme järgi, siis plokid kokku pandud.
    Kadri 25.11.2026 (oluline enne valikulist): tahvel, töötus, koondamised ja astmed on nähtaval; tõendikaart on üksikasjade esimene rida."""
    h = sait["too.html"]
    main = re.search(r"<main.*?</main>", h, re.S).group(0)
    # 28.11.2026 (O4): töötus on üksikasjade andmesakkides, nähtaval on koondamised ja astmed
    assert (main.index("</h1>") < main.index('id="tahvel"') < main.index('id="koondamised"')
            < main.index('id="astmed"') < main.index('id="h-uksikasjad"') < main.index('id="toendid"') < main.index('id="tootus-kuud"'))
    assert 'data-kpi="too-' not in h and '<aside class="vastus"' not in h
    tv = _jaotis(h, "tahvel")
    read = re.findall(r'<details class="vt-r"><summary><span class="vt-k">(.*?)</span><span class="vt-v"><span class="vt-s"><b>(.*?)</b><span class="vt-n">(.*?)</span>', tv)
    lingid = re.findall(r'<p class="vt-ava"><a href="([a-z-]*(?:\.html)?)#([a-z-]+)">', tv)
    # rea link viib oma plokki; tööalase kasutuse graafik on Inimeste lehel (Kadri 26.11.2026 „Jah, vaheta“)
    assert len(read) == len(lingid) == 5 and all(f'id="{a}"' in (sait[leht] if leht else h) for leht, a in lingid)
    # 30.11.2026 (2. samm): vabade ametikohtade plokk on lehel „Teine amet või valdkond“
    assert [leht for leht, _ in lingid if leht] == [TEINE, INIM]
    # Kadri 26.11.2026 (nõrgad numbrid): jagaja on hõivatud, mitte kõik 16–74-aastased; kõigi arv on märkuses
    too_rida = next(r for r in tv.split('<details class="vt-r">')[1:] if "Kui paljud töötajad kasutavad tehisaru tööl?" in r)
    _, too_uus = andmekiht.tooalane_kasutus(A)
    _, th = andmekiht.tooalane_hoivatutest(A)
    assert th["vaartus"] > too_uus["vaartus"] and th["aasta"] == too_uus["aasta"]
    assert f'<span class="vt-n">{komponendid.pr(th["vaartus"])}%</span>' in too_rida and "hõivatutest" in too_rida.split("</summary>")[0]
    assert f'16–74-aastastest (ka töötud, õpilased ja pensionärid) {komponendid.pr(too_uus["vaartus"])}%' in too_rida
    assert f'>{komponendid.pr(th["vaartus"])}% Eesti hõivatutest</b>' in sait[INIM]  # sama number mis Inimeste plokis
    # Kadri 2.12.2026: rida „Kas koondatakse tehisaru tõttu?“ on ära („nagunii seda ausalt ei öelda“)
    assert "Kas koondatakse tehisaru tõttu?" not in tv
    assert f'href="{SAMAS}#ai-kuulutused"' in too_rida and "Kas tehisaruoskust otsitakse?" not in h  # kuulutused on suuna lehel
    assert 'id="ai-kuulutused"' not in h
    assert all(sona.strip() and not re.search(r"\d+[,.]?\d*\s*%", sona) for _, sona, _ in read)  # vastus on sõna, protsent on selle kõrval
    assert "ei näita, kas muutuse põhjus on tehisaru" in tv
    # tahvli ees ei ole lugemisjuhist ega all loendurite rida; märkus, tõend ja allikas on rea sees
    assert "<table" not in tv and 'class="tt-us"' not in tv and "Rida viib oma plokki" not in tv
    assert tv.count("<dt>Märkus</dt>") == tv.count("<dt>Allikas</dt>") == 5
    # tõendikaart: iga rida on küsimus, neli kohta; lahtrite numbreid ei võrrelda; Eesti töökohtade ridadel pole rühmi võrdlevat uuringut
    tk = _jaotis(h, "toendid")
    ridu = re.findall(r'<tr><th scope="row"><a href="#([a-z-]+)">.*?</tr>', tk, re.S)
    assert len(ridu) >= 6 and all(f'id="{a}"' in h for a in ridu)
    for rida in re.findall(r'<tr><th scope="row">.*?</tr>', tk, re.S):
        assert rida.count("<td class=\"tk-") == 4
        if "tootlikkus" not in rida:
            assert not rida.split("</th>")[1].startswith('<td class="tk-p"'), rida[:80]
    assert "Eri lahtrite numbreid ei võrrelda" in tk
    # astmed: kuus astet, Eesti ja EL igal real; kirjeldus, mitte põhjus
    am = _jaotis(h, "astmed")
    # Kadri 26.11.2026: aste üksi ei ütle midagi; iga rea all on kolm suurimat ametit Eestis (Statistikaamet PA633)
    import too_tahvel
    read = re.findall(r'<li class="as-r[^"]*">(.*?)</li>', am, re.S)
    assert len(read) == 6
    K = A["kokkupuude"]
    for (k, nimi), rida in zip(too_tahvel.ASTE, read):
        assert rida.count('class="as-ee"') == 1 and rida.count('class="as-el"') == 1
        assert tekst(re.search(r'<div class="as-n"><b>(.*?)</b>', rida).group(1)) == nimi
        naited = tekst(re.search(r"<small>(.*?)</small>", rida).group(1)).split(" · ")
        assert [n.lower() for n in naited] == [x["nimi"].lower() for x in K["naited"][k]] and len(naited) == 3
        assert "Eesti " in tekst(re.search(r'<span class="peidus">(.*?)</span>', rida).group(1))  # sama info sõnadega
    assert "Statistikaamet, PA633" in am and "<svg" not in am[am.index("<figure"):am.index("</figure>")]
    assert "kirjeldus, mitte põhjus" in am and "lfsa_egai2d" in am
    plokid = re.findall(r'<details class="tt-pl" id="d-([a-z]+)">', h)
    assert plokid == ["toendid", "andmed", "maailm", "eesti", "ametid", "lopp"]


def test_koondamiste_kuupaev_on_viimase_teate_oma(A, sait):
    # Kadri 25.11.2026: nimekiri täieneb uudistest iga päev, „kontrollitud 8.11“ näitas seda vanana
    viimane = komponendid.kp(max(r["kuupaev"] for r in A["koondamised"]["juhtumid"]))
    h = sait["too.html"]
    assert f"viimane teade {viimane}" in tekst(_jaotis(h, "tahvel"))
    assert f"(viimane teade {viimane})" in tekst(_jaotis(h, "koondamised"))
    assert "kontrollitud " + komponendid.kp(A["koondamised"]["kontrollitud"]) not in tekst(_jaotis(h, "tahvel"))


def test_registreeritud_tootud_on_eraldi_plokis_ja_ei_ole_maar(sait):
    # Kadri 25.11.2026: töötuse määr on septembri oma; uuem kuu on olemas ainult registreeritud töötute kohta
    kuud, avaldatud = lehed_ulevaade.reg_tootud()
    kuu, n = kuud[-1]
    h = sait["too.html"]
    assert h.index('id="tahvel"') < h.index('id="koondamised"') < h.index('id="tootus-kuud"') < h.index('id="reg-tootud"')  # 28.11 O4
    osa = tekst(_jaotis(h, "reg-tootud"))
    assert f"{n:,}".replace(",", " ") in osa.replace(" ", " ") and lehed_ulevaade.kuu_seesytlev(kuu) in osa
    assert "ei ole töötuse määr" in osa and "ei võrrelda" in osa and "TT065" in osa
    assert "%" not in re.search(r'<h2 id="h-reg-tootud">(.*?)</h2>', h, re.S).group(1)  # pealkirjas on arv, mitte määr
    assert _jaotis(h, "reg-tootud").count("<svg") == 1


def test_ai_kuulutuste_allikarida_ei_luba_igapaevast_kogumist_kui_fail_on_vana(A, sait):
    import datetime as dt
    vanus = (dt.date.fromisoformat(A["toopakkumised"]["uuendatud"][:10]) - dt.date.fromisoformat(A["ai_kuulutused"]["uuendatud"][:10])).days
    rida = [r for r in sait["too.html"][sait["too.html"].index('id="t-allikad"'):].split("</tr>") if "CV.ee" in r and "AI- ja andmetööde" in r][0]
    assert ("kogutakse iga päev" in rida) == (vanus <= 3)
    assert ("kogumine on katkenud" in rida) == (vanus > 3)


def test_too_tahvli_sona_tuleb_andmetest():
    """Kadri 25.11.2026: tahvli rida vastab sõnaga. Sõna arvutatakse numbrist kindla piiriga, mitte ei kirjutata käsitsi."""
    import types
    import too_tahvel as tt_
    D = types.SimpleNamespace(t_ee=8.0, t_ee0=7.1, v_muut=-19.2, k_pohjusena=[1, 2], kj=list(range(10)))
    assert tt_.sona_tootus(D) == "Jah" and tt_.sona_vabad(D) == "Jah"
    D.t_ee0, D.v_muut, D.k_pohjusena = 7.9, 2.0, []
    assert tt_.sona_tootus(D) == "Püsib samal tasemel" and tt_.sona_vabad(D) == "Umbes sama palju"
    D.t_ee0, D.v_muut, D.k_pohjusena = 8.6, 7.0, list(range(6))
    assert tt_.sona_tootus(D) == "Ei, väheneb" and tt_.sona_vabad(D) == "Ei, rohkem"
    D.t_ee0 = None
    with pytest.raises(andmekiht.AndmeViga):
        tt_.sona_tootus(D)
    # hõive: alla valimivea piiri (PIIR_HOIVE_PR, seire hinnang) ei öelda suunda (Kadri 26.11.2026: −0,9% ei ole „veidi vähem“)
    assert tt_.PIIR_HOIVE_PR == 5
    assert [tt_.sona_hoive(v) for v in (-6.0, -4.9, -0.9, 0.3, 4.9, 5.0)] == ["Jah"] + ["Selget muutust ei ole"] * 4 + ["Ei, rohkem"]


def test_too_uks_kusimus_uks_number(A, sait):
    """Läbivaatus 25.11.2026: „Kas avatud ametites on tööd vähem?“ oli kolmes plokis kahe eri numbriga (+0,7% ja −0,9%).
    Tahvli rida ja nähtav joonis räägivad nüüd samast rühmast (aste 3–4) sama numbriga; teine rühm on rea märkuses."""
    import too_tahvel as tt_
    h = sait["too.html"]
    D = tt_.Andmed(A)
    # 28.11.2026 (läbivaatus O3, Kadri „Jah, kõik soovitused“): rida võrdleb avatud ametid (aste 1–4) teistega, sest
    # küsimus on „kas avatud ametites on tööd vähem“ ja vastus vajab võrdlust; aste 3–4 ja EL on märkuses
    rida = [r for r in _jaotis(h, "tahvel").split('<details class="vt-r">') if "Kas avatud ametites on tööd vähem?" in r]
    assert len(rida) == 1
    kokku, markus = rida[0].split("</summary>")
    # Kadri 29.11.2026: kui koondamisteated tulid pärast statistika viimast päeva, ütleb rida seda ja statistika on märkuses
    S = tt_.statistikast_valjas(D)
    if S["korge"]:
        assert "<b>Sügise koondamisi statistikas veel pole</b>" in kokku and "ulatuvad" in tekst(markus)
        assert tt_.mt(D.ee_av) in tekst(markus) and tt_.mt(D.ee_mu) in tekst(markus) and 'href="#koondamised"' in markus
        assert all(f in tekst(markus) for f in S["korge"]) and "pole selles veel sees" in tekst(h[h.find('id="h-astmed"'):][:1500])
    else:
        assert f'<span class="vt-n">{tt_.mt(D.ee_av)}</span>' in kokku and f"teistes ametites {tt_.mt(D.ee_mu)}" in tekst(kokku)
        assert f"<b>{tt_.sona_vahe(D.ee_av - D.ee_mu)}</b>" in kokku
        assert 'href="#astmed"' in markus and f"(aste 3–4) Eestis {tt_.mt(D.ee_k)}" in tekst(markus)
    h2 = tekst(re.search(r'<h2 id="h-astmed">(.*?)</h2>', h, re.S).group(1))
    assert tt_.mt(D.ee_av) in h2 and tt_.mt(D.ee_mu) in h2
    assert [tt_.sona_vahe(v) for v in (-6.0, -4.9, 0.0, 4.9, 5.0)] == ["Jah"] + ["Selget vahet ei ole"] * 3 + ["Ei, rohkem"]


def test_koondajate_avatus_seos_mitte_pohjus(A, sait):
    """Kadri 26.11.2026 (valik A) ja 27.11 „kõigile jah“: koondajate kaotatud ametite tehisarule avatus (ILO 2025)
    ja „koondab ja palkab“ signaal, märgitud seoseks, mitte põhjuseks."""
    F = A["koondajad"]["firmad"]
    t = sait["too.html"]
    rida = re.search(r'<p class="ps kr-avatus">(.*?)</p>', t, re.S).group(1)
    assert "Seos, mitte põhjus" in rida and "ILO 2025" in rida and 'href="#palkamine"' in rida
    korge = [f for f, x in F.items() if (x.get("avatus") or {}).get("tase") == "kõrge"]
    sig = [f for f, x in F.items() if (x.get("koondab_ja_palkab") or {}).get("signaal")]
    for f in korge:
        assert html.escape(f) in rida, f
    # käänded: „Neljal koondajal“, mitte „Neli koondajal“; mitu firmat „otsivad“. „Kaheksa koondaja puhul“ on õige:
    # kaheksa omastav on sama sõna (nagu üheksa); keelatud on ainult vormid, mille omastav erineb
    assert not re.search(r"\b(Kaks|Kolm|Neli|Viis|Kuus|Seitse) koondaja", rida), rida
    if len([f for f in sig if f in rida]) > 1:
        assert "otsivad samal ajal" in rida
    # tabelis: igal avatusega firmal oma märge, signaal ainult signaaliga firmadel
    pal = t[t.index('id="palkamine"'):]
    pal = pal[:pal.index("</section>")]
    assert pal.count('class="pk-av"') >= len([f for f in korge if f"<b>{html.escape(f)}</b>" in pal]) > 0
    assert pal.count('class="pk-sig"') == len([f for f in sig if f"<b>{html.escape(f)}</b>" in pal])


def test_arendajate_toovahendite_leht(sait):
    """Kadri 27.11.2026: arendajate tööriistad eraldi lehel ja visualiseeritult, ka käsurea (CLI) kasutus."""
    h = sait["too-toovahendid.html"]
    for jid in ("agendid", "agendi-pr", "kasurida", "ide", "h-tv-uksikasjad"):
        assert f'id="{jid}"' in h, jid
    # Neli käsurea tööriista, igaühel oma graafik ja allikas
    for nimi in ("Claude Code", "OpenAI Codex CLI", "GitHub Copilot CLI", "Gemini CLI"):
        assert f'<h3 class="gt">{nimi}</h3>' in h, nimi
    assert h.count('href="https://www.npmjs.com/package/') == 4
    # Allalaadimisi ei esitata kasutajatena ega võrrelda tööriistade vahel
    t = tekst(h)
    assert "Allalaadimine ei ole kasutaja." in t and "ei saa tööriistu nende arvude järgi omavahel võrrelda" in t
    # Eri allikaid ei liideta: agentide graafik ainult JetBrains, arenduskeskkonnad ainult Stack Overflow
    agendid = _jaotis(h, "agendid")
    assert "JetBrains" in agendid and "stackoverflow" not in agendid
    assert "survey.stackoverflow.co" in _jaotis(h, "ide") and "jetbrains" not in _jaotis(h, "ide")
    assert "Eesti arendajate tööriistade kasutuse kohta eraldi numbrit ei ole" in t
    assert '<span class="alam-silt">Kes mida teeb?</span>' in h


def test_toovahendid_o1_o6(sait):
    """Kadri 28.11.2026 kinnitas ettepanekud O1–O6: vastustahvel, kolm ajajärku, töö sisu, redaktorid muutusena,
    käsurea allalaadimised üksikasjadesse ja tee lehele Töö avalehelt ning Minu ametist."""
    h = sait["too-toovahendid.html"]
    # 1.12.2026 (ring 4): staaži ja redaktorite plokid on üksikasjades (leht alla 1 000 sõna)
    jrk = [h.index(f'id="{j}"') for j in ("tv-tahvel", "ajastud", "agendid", "too-sisu", "h-tv-uksikasjad", "kogemus", "ide")]
    assert jrk == sorted(jrk)
    for sid in ("tv-kogemus", "tv-ide"):
        assert f'<details class="tt-pl" id="d-{sid}"><summary>' in h, sid
    # O1: kuus rida, vastus sõnaga; „Mida ei ole teada“ on tahvli all
    tahvel = h[h.index('id="tv-tahvel"'):h.index('id="ajastud"')]
    assert tahvel.count('class="vt-r"') == 7 and "Mida ei ole teada:" in tahvel
    # E1 (Kadri 28.11.2026): Eesti IT-kuulutused, tööandjate järgi; märkus ütleb, et see ei ole kasutus
    assert "Kas Eesti IT-kuulutused mainivad tehisaru?" in tahvel and "tööandjat" in tahvel
    assert "mitte mida arendajad kasutavad" in tekst(tahvel) and 'href="#d-tv-ee-kuulutused"' in tahvel
    assert 'id="d-tv-ee-kuulutused"' in h
    # O2: kolm ajajärku, viimane fookuses
    aj = _jaotis(h, "ajastud")
    assert aj.count('<li class="aj') == 3 and aj.count('<li class="aj f"') == 1
    # O3: kontroll ja ülesanded Stack Overflow 2026 andmetest; JetBrainsi koodiosa on enesehinnang
    ts = tekst(_jaotis(h, "too-sisu"))
    assert "Tehisaru kirjutatud koodi kontrollitakse" in ts and "enesehinnang" in ts
    # O4: redaktorid protsendipunktides 2018 → 2025; 2026 jääb välja
    ide = _jaotis(h, "ide")
    assert "protsendipunkti" in tekst(ide) and 'class="ribad muutus"' in ide and "/2026/" not in ide
    # O5: käsurea plokk on kokkupandud üksikasjade sees, mitte lehe põhiosas
    det = h[h.index('id="h-tv-uksikasjad"'):]
    assert 'id="d-tv-kasurida"' in det and 'id="kasurida"' in det
    assert 'id="h-kasurida"' not in h
    # Keel: „umbes“ ühe korra; Claude Code'i 2025. aasta number on JetBrainsi 2025. aasta küsitlusest
    assert "umbes aastaga" not in tekst(h) and "JetBrains Developer Ecosystem 2025" in _jaotis(h, "agendid")
    assert "Claude Code’i kasutab" in tekst(_jaotis(h, "kogemus"))
    # O6: kaart Töö avalehel, link Minu ameti kaardil (ISCO 25)
    assert 'class="lk-kaart"><a href="too-toovahendid.html">' in sait["too.html"]
    assert 'id="ma-it" hidden' in sait["too-minu-amet.html"]
    js = (JUUR / "sait" / "sait.js").read_text(encoding="utf-8")
    assert "it.hidden = kood.indexOf('25') !== 0" in js


def test_toovahendite_andmetes_on_iga_rea_juures_link():
    import toovahendid
    U = toovahendid.uuring()
    assert U and all(r["url"].startswith("https://") and r["allikas"] for r in U)
    L = toovahendid.allalaadimised()
    for t in L.values():
        kuud = [k for k, _ in t["read"]]
        assert kuud == sorted(set(kuud)) and kuud[-1] < t["laaditud"][:7], t["pakett"]  # ainult täis kuud
        assert t["url"].startswith("https://")


def test_toovahendid_staazi_jargi(sait):
    """Kadri 27.11.2026: mis tööriistu kasutavad kogenud arendajad võrreldes teistega (Stack Overflow toorandmed)."""
    import toovahendid
    K = toovahendid.kogemus()
    # Kogu valim klapib Stack Overflow' avaldatud arvudega (65,9% n 17 464; Claude Code 65,5% n 12 255; VS Code 70,9%)
    assert (K[("AISelect", "Kasutab koodiassistenti või koodiagenti", "kõik")]["osa"],
            K[("AISelect", "Kasutab koodiassistenti või koodiagenti", "kõik")]["valim"]) == (65.9, 17464)
    assert K[("AICodeAgent", "Claude Code", "kõik")]["osa"] == 65.5 and K[("AICodeAgent", "Claude Code", "kõik")]["valim"] == 12255
    assert K[("DevIDE", "Visual Studio Code", "kõik")]["osa"] == 70.9
    osa = sait["too-toovahendid.html"].split('id="kogemus"')[1].split('id="ide"')[0]
    t = tekst(osa)
    assert "Staaž on aastad tööl, mitte ametinimetus" in t and "Eestist vastas 35 inimest" in t
    assert "github.com/StackExchange/Survey" in osa


def test_minu_amet(sait):
    """Kadri 27.11.2026 (topelt-teemandi samm 2, K2 „Minu amet“): lugeja leiab oma ameti ILO astme, töötajate arvu,
    ametirühma hõive muutuse ja koondajad. Aste ei ole väide, et töö kaob."""
    h = sait["too-minu-amet.html"]
    for jid in ("minu-amet", "ametiryhmad", "h-ma-uksikasjad", "ma-sisend", "ma-kaart"):
        assert f'id="{jid}"' in h, jid
    d = json.loads(re.search(r'id="ma-andmed">(.*?)</script>', h, re.S).group(1))
    assert len(d["ametid"]) > 300 and all(a[3] in andmekiht.ASTMED and len(a[0]) == 4 for a in d["ametid"])
    assert sorted(d["ryhmad"]) == [str(i) for i in range(1, 10)]
    assert all(set(k["firmad"]) and k["isco"] for k in d["koondajad"])
    # Ametirühmade tabelis üheksa rida, kõige avatum üleval ja fookuses
    tab = _jaotis(h, "ametiryhmad")
    assert tab.count("<tr") == 10 and '<tr class="fookus"><td><b>Kontoritöötajad' in tab
    # Pealkiri ütleb vastuse; hoiatus „ei ütle, kas töö kaob“ on samas vaates
    # Kadri 28.11.2026: mitte „tööd on sama palju“ (vastuolus Töö h1-ga); ütleb avatuse ja mida statistika veel ei näita
    # 28.11.2026 (K2/K3): „puudutab“, mitte „avatumad“ (avatus käib ameti, mitte inimese kohta); „jääb muutusest maha“
    # 9.12.2026 (pealkirjade läbivaatus): „avatud“ on pealkirjas lahti kirjutatud; „suurim osa“ on lauses pealkirja all
    assert re.search(r"<h1><b>\d+% kontoritöötajatest</b> on ametis, kus tehisaru saab teha osa ülesandeid</h1>", h)
    assert "See on ametirühmadest suurim osa" in h and "mitte seda, kas töö kaob" in h
    assert "sama palju" not in tekst(h.split("</h1>")[0]) and "jääb muutusest maha" in h and "jõuab muutusest maha" not in h
    assert '<h3 id="ma-nimi">Vali amet</h3>' in h
    assert "See ei ütle, kas töö kaob" in tekst(_jaotis(h, "minu-amet"))
    # Allikad: ILO, Statistikaamet, Eurostat
    for url in ("PA633", "lfsq_eisn2", "ilo"):
        assert url in _jaotis(h, "minu-amet"), url
    # Lugeja jõuab siia avalehelt ja Töö lehe astmete plokist
    assert 'href="too-minu-amet.html"' in sait["index.html"] and 'href="too-minu-amet.html"' in _jaotis(sait["too.html"], "astmed")
    assert '<span class="alam-silt">Kes mida teeb?</span>' in h
    # Kust edasi: viide OSKA-le ja Töötukassale, sait ise karjäärinõu ei anna (27.11.2026)
    kaart = h.split('id="ma-kaart"')[1].split("</article>")[0]
    assert "oska.kutsekoda.ee" in kaart and kaart.count("tootukassa.ee") == 2


def test_ametiruhmade_kvartalid_eurostatist():
    """lae_ee_kvartal: üheksa pearühma, avaldamata kvartal jääb välja, märgend tuleb kaasa."""
    import lae_ee_kvartal as L
    isco = {"TOTAL": 0, **{f"OC{i}": i for i in range(1, 10)}}
    aeg = {"2026-Q1": 0, "2026-Q2": 1}
    v = {str(i * 2): 10.0 + i for i in range(1, 10)}
    v.update({str(i * 2 + 1): 20.0 + i for i in range(1, 9)})  # OC9 2026-Q2 puudub
    d = {"dimension": {"isco08": {"category": {"index": isco}}, "time": {"category": {"index": aeg}}},
         "value": v, "status": {"2": "u"}}
    read = L.read_vastusest(d)
    assert len(read) == 9 and {r[0] for r in read} == {"2026-Q1"} and ("2026-Q1", "OC1", 11.0, "u") in read


def test_tookuulutuste_pealkiri_ei_korda_valdkonda(sait):
    h = re.search(r'id="h-toopakkumised">(.*?)</h2>', sait["too.html"], re.S)
    if h:
        t = tekst(h.group(1))
        valdkonnad = re.findall(r"(\w+) \(", t.split("suurim valdkond:")[-1])
        assert len(valdkonnad) == len(set(valdkonnad)), t


def test_aegunud_kuulutust_ei_loeta(A, sait):
    """A4: kuulutus, mille tähtaeg on möödas, ei ole „otsib praegu“ arvus ja on loendis läbi kriipsutatud."""
    assert not lehed_uudised._kuulutus_kehtib({"nimi": "Arendaja (tähtaeg möödas)"})
    assert not lehed_uudised._kuulutus_kehtib({"nimi": "Arendaja", "moodas": True})
    assert lehed_uudised._kuulutus_kehtib({"nimi": "Arendaja"})
    css = (ehita.SIIN / "stiil.css").read_text(encoding="utf-8")
    assert ".pk .pk-a.moodas" in css and "line-through" in css.split(".pk .pk-a.moodas")[1].split("}")[0]


def test_too_ettevotlus_plokk(sait):
    """Kadri 28.11.2026 (ettevõtlusega alustajad, valik „Jah, lisa Töö lehele“): joonised ühe lausega, üksikasjad klõpsu
    taga; laused tulevad andmetest (sisu/ettevotlus.json). Ring 6 (1.12.2026): jooniseid on kolm, sest registreerimiste
    joonis koos e-residentide hinnanguga on jaotises „vaide“ (sama arv ei ole lehel kaks korda)."""
    import ettevotlus
    h = sait[OMA]  # 30.11.2026 (2. samm): plokk on lehel „Oma ettevõte“
    j = _jaotis(h, "ettevotlus")
    assert h.index('id="vaide"') < h.index('id="toetused"') < h.index('id="ettevotlus"') and 'id="ettevotlus"' not in sait["too.html"]
    assert j.count('<figure class="pn sp4">') == 3 and j.count('<h3 class="gt">') == 3
    v = _jaotis(h, "vaide")
    assert "e-residentide" in v.lower() and 'class="ev-hoiatus"' in v and "Seire hinnang" in v and 'class="ev-hoiatus"' not in j
    T = ettevotlus.lae()
    D = ettevotlus.andmed(T)
    assert ettevotlus._arvt(T["tt217"]["aastad"][D["a1"]]["SELF_NS_nr"] * 1000).replace("\u202f", " ") in tekst(j).replace("\u202f", " ")
    # iga joonise all on allikas koos uuendamise kuupäevaga
    assert j.count('class="allikas"') >= 4 and all(t in j for t in ("TT217", "TT2170", "sbs_sc_ovw", "lfsa_e2gps", "lfsa_esgan2"))
    assert "ER033" in v and "TKS05" in v
    uks = j.split('<details class="ev-uks">')[1]
    assert "Kes alustab töötuna?" in uks and "Tüüpjuhud" in uks and "Mida need numbrid ei näita" in uks
    assert "ER034" not in j and "ER061U" not in j  # 2021. aasta metoodika murrang
    assert 'href="#ettevotlus"' in h  # „Sellel lehel“


def test_statistikas_sees_voi_valjas(A, sait):
    """Kadri 29.11.2026: „Oluline ongi eristada, et need koondamised suuremad, mis on olnud, kas need on statistikas sees või väljas
    hetkel.“ Iga statistikal põhinev vastus ütleb oma viimase päeva ja seda, kas hilisemad koondamisteated on selles sees."""
    import copy
    import too_tahvel as tt_
    D = tt_.Andmed(A)
    S = tt_.statistikast_valjas(D)
    lopp = S["U"]["kvartal"][1]
    hiljem = [j for j in D.kj if j["kuupaev"][:10] > lopp.isoformat()]
    assert len(S["valjas"]) == len(hiljem)
    h = sait["too.html"]
    plokk = tekst(h[h.find('id="koondamised-visuaal"'):][:6000])
    if hiljem:
        assert f"Ametirühmade statistika ulatub {tt_.lopuni(lopp)}; {len(hiljem)} " in plokk and "pole veel statistikas" in plokk
        assert "pole selles veel sees" in tekst(sait["uudised.html"])
        toot = [r for r in _jaotis(h, "tahvel").split('<details class="vt-r">') if "Kas töötus kasvab?" in r]
        assert len(toot) == 1 and "pole neis veel sees" in tekst(toot[0])
    # Kuu enne statistika viimast päeva ei saa märget, sest töö lõpeb alles 15–90 päeva pärast teadet
    from komponendid import KUUD
    for k in re.findall(r'<p class="kr-kuu">(.*?)</p>', h, re.S):
        kuu, aasta = tekst(k).split()[:2]
        assert ("pole veel statistikas" in k) == (int(aasta) * 12 + KUUD.index(kuu.lower()) > lopp.year * 12 + lopp.month - 1)
    # Kui kõik teated on statistikas sees, tuleb vana vastus tagasi
    A2 = copy.deepcopy(A)
    for j in A2["koondamised"]["juhtumid"]:
        j["kuupaev"] = "2026-01-15"
    S2 = tt_.statistikast_valjas(tt_.Andmed(A2))
    assert not S2["valjas"] and not S2["korge"] and tt_.tootus_valjas(tt_.Andmed(A2)) == ""
