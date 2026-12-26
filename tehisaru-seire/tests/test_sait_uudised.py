"""Saidi (sait/) uudised, ettekanded, publikatsioonid, otsused ja hanked."""

import json
import re

import pytest

from sait_abi import JUUR, KV, _ettekannete_arv, _jaotis, _kv, _vaade, _vt_read, ehita, tekst
import andmekiht
import komponendid
import lehed_teemad
import lehed_uudised


def test_tahtajad_loetakse_tanasest_paevast(A):
    v, vaated = _vaade("reeglid"), ehita.lae_vaated()
    nyyd = tekst(lehed_teemad.reeglid(A, v, vaated, tana="2026-11-05"))
    assert "viis on möödas, kolm on veel ees" in nyyd
    hiljem = tekst(lehed_teemad.reeglid(A, v, vaated, tana="2028-12-01"))
    assert "kaheksa on möödas, null on veel ees" in hiljem


def test_hangete_aastaid_ei_vorrelda_enne_inimese_kontrolli(sait):
    # Kadri otsus 5 (6.11.2026): ainult viimase aasta arv sildiga „katseline“, kuni 100 hanget on pimesi märgistatud
    osa = _jaotis(sait["hanked.html"], "aastad")
    # Kadri 8.11.2026 16:29: pimeülevaatus tehtud, „katseline“ ära; aastaid ikka ei võrrelda enne klassifikaatori uuendust
    assert "katseline" not in osa and "pimehindamise" in osa and "tulbad2" not in osa
    # 27.11.2026: hanked on avalehel rida „Riik ja Eesti“ ainult viimase arvuga, aastaid ei võrrelda
    rida = _jaotis(sait["uudised.html"], "teemad").split('class="ps tv-riik"')[1].split("</p>")[0]
    assert "hanget" in rida and not re.search(r"20\d\d[–-]20\d\d", tekst(rida)) and "aastatulbad" not in sait["uudised.html"]
    assert 'id="hanked"' not in sait["avalik-sektor.html"]


def test_uudised_eesti_ja_maailm_eraldi(A, sait):
    h = sait["uudised.html"]
    ee = h.split('id="eesti-uudised"')[1].split("</section>")[0]
    mm = h.split('id="maailma-uudised"')[1].split("</section>")[0]
    n_ee = sum(r["piirkond"] == "EE" for r in A["uudised"])
    assert ee.count("<li ") == n_ee and mm.count("<li ") == len(A["uudised"]) - n_ee
    # Kadri 11.11.2026: Eesti ja maailm on sakkides, vaikimisi Eesti; arv on saki nupul
    assert f'id="tab-eesti-uudised" aria-controls="eesti-uudised" aria-selected="true">Eesti <span class="arv">{n_ee}</span>' in h
    assert 'id="maailma-uudised" aria-labelledby="tab-maailma-uudised" hidden>' in h


def test_iga_uudis_on_liigiga_ja_arvamus_on_margitud(A, sait):
    h = sait["uudised.html"]
    assert h.count('class="u-l') >= len(A["uudised"])
    assert h.count('class="u-l arv">arvamus') == sum(r["liik"] == "arvamus" for r in A["uudised"])


def test_tundmatu_uudise_liik_peatab_ehituse(A):
    B = dict(A, uudised=[dict(A["uudised"][0], liik="kuulujutt")])
    with pytest.raises(andmekiht.AndmeViga):
        lehed_uudised.uudised(B, next(v for v in ehita.lae_vaated() if v["id"] == "uudised"))


def test_uudised_ja_hanked_vajavad_andmeid(A):
    vaated = {v["id"]: v for v in ehita.lae_vaated()}
    with pytest.raises(andmekiht.AndmeViga):
        lehed_uudised.uudised(dict(A, uudised=None), vaated["uudised"])
    with pytest.raises(andmekiht.AndmeViga):
        lehed_uudised.hanked(dict(A, hanked_leht=None), vaated["hanked"])
    assert lehed_uudised.uuringud_too(dict(A, publikatsioonid=None)) == ""


def test_hangete_loend_on_taielik_ja_head_naited_tulevad_andmetest(A, sait):
    h = sait["hanked-naited.html"]  # Kadri 11.11.2026 (F): loend on oma lehel
    assert 'class="h-tabel"' not in sait["hanked.html"]
    L = A["hanked_leht"]["loend"]
    tabel = h.split('class="h-tabel"')[1].split("</table>")[0]
    assert tabel.count("<tr data-hea") == len(L)
    assert tabel.count('data-hea="1"') == sum(r.get("hea") == 3 for r in L)
    assert f'<b>{sum(r.get("hea") == 3 for r in L)} hanget {len(L)}-st</b>: hinnati kvaliteeti, pakkumusi oli vähemalt kaks, ei katkenud' in h  # h1 (Kadri 11.11.2026, F; B10 28.11)
    assert tabel.count("viitenumber") == sum(1 for r in L if not r.get("url"))


def test_hanked_on_katseline_ja_tapsus_tuleb_andmetest(A, sait):
    h = sait["hanked.html"]
    hm = A["hanked_leht"]["hindamine"]["hindamine"]
    t = hm["tulemused"][hm["valitud"]]
    # 8.11.2026: 100 hanget käsitsi pimesi üle vaadatud; klassifikaator veel uuendamata
    # 8.11.2026 16:29 (Kadri): katselisusele viitavaid märke enam pole
    assert "katseline" not in h and "vaadati käsitsi pimesi üle" in h and "Kontrollimata masinmärgistus" not in h
    assert "katseline" not in sait["index.html"]
    assert f'<b>{komponendid.pr(t["saagis"] * 100, 0)}%</b>' in h.split('id="h-tapsus">')[1].split("</h2>")[0]


def test_too_vaates_on_publikatsioonid(A, sait):
    h = sait["too-kirjandus.html"]  # Kirjandus on oma alamleht (Kadri 6.11.2026 22:27, ettepanek 7)
    P = A["publikatsioonid"]
    assert 'id="uuritakse"' in h and 'id="publikatsioonid"' in h and 'id="eesti-allikad"' in h
    a1 = [r for r in P["aastad"] if not r["poolik"]][-1]
    assert f'{a1["aasta"]}. aastal <b>' in h.split("<h1")[1].split("</h1>")[0]
    # h2 ei korda h1 numbrit (Kadri 14.11.2026), vaid ütleb suurima teema
    assert "Suurim teema on" in h.split('id="h-uuritakse">')[1].split("</h2>")[0]


def test_uudise_koondamine_lisandub_kandidaadina(A):
    import copy
    B = copy.deepcopy(A)
    # koondamisteated loetakse „sait“ ja „arhiiv“ ridadest (valikureegel 22.12.2026, andmekiht.faktiread)
    andmekiht.faktiread(B).append({"kuupaev": "2026-11-06", "piirkond": "EE", "teema": "koondamine", "ettevote": "Näidis AS",
                                   "ai_roll": "osaline", "pealkiri": "Näidis AS koondab", "url": "https://naide.ee/x", "allikas": "ERR",
                                   "pohjus": "Kulud.", "liik": "uudis"})
    n = len(B["koondamised"]["juhtumid"])
    andmekiht.lisa_uudiste_koondamised(B)
    uus = [j for j in B["koondamised"]["juhtumid"] if j["ettevote"] == "Näidis AS"]
    assert len(B["koondamised"]["juhtumid"]) == n + 1 and uus[0]["kandidaat"] and uus[0]["arv_eestis"] is None
    andmekiht.lisa_uudiste_koondamised(B)  # sama ettevõtet teist korda ei lisata
    assert len(B["koondamised"]["juhtumid"]) == n + 1


def test_uudise_levik_on_valjaannete_arv(A):
    import copy
    B = copy.deepcopy(A)
    B["uudised"][0]["levik"] = {"arv": 9, "allikad": ["ERR", "Delfi"], "kontrollitud": "2026-11-06"}
    h = lehed_uudised.uudised(B, next(v for v in ehita.lae_vaated() if v["id"] == "uudised"))
    assert "9 väljaannet</span>" in h and "Kajastasid: ERR, Delfi" in h


def test_uudiste_paneel_ytleb_kas_viimasel_kontrollil_lisandus(A, sait):
    from komponendid import kp
    h = sait["uudised.html"]
    paev = A["uudiste_olek"]["viimane_kontroll"][:10]
    assert h.count('class="ps u-seis"') == 2 and f"Viimane kontroll {kp(paev)}" in h
    # Kadri 11.11.2026: „uus“-märki uudistel pole („nobody does that“); värskust näitab ajajoon
    assert 'class="u-l uus"' not in h and "„Uus“ on " not in h


def test_uudised_on_ajajoonel_paevade_kaupa(A, sait):
    """Kadri 11.11.2026: katsetest D1 ajajoon kompaktsena, samad nupud ja filtrid nagu teistel lehtedel."""
    import datetime
    h = sait["uudised.html"]
    for rid, p in (("eesti-uudised", lambda r: r["piirkond"] == "EE"), ("maailma-uudised", lambda r: r["piirkond"] != "EE")):
        osa = h.split(f'id="{rid}"')[1].split("</section>")[0]
        read = [r for r in A["uudised"] if p(r)]
        alg = datetime.date.fromisoformat(A["uudiste_olek"]["viimane_kontroll"][:10])
        paevad = sorted({r["kuupaev"][:10] for r in read if (alg - datetime.date.fromisoformat(r["kuupaev"][:10])).days < lehed_uudised.PAEVI}, reverse=True)
        assert re.findall(r'<div class="u-paev[^"]*" data-paev="([0-9-]+)"', osa) == paevad, rid
        assert len(re.findall(r'class="u-paev[ "]', osa)) == len(paevad) + len({r["kuupaev"][:7] for r in read if r["kuupaev"][:10] not in paevad})
        assert osa.count(" uusim") == 1  # ainult uusim nähtav päev on sinine
        for alg_, sisu in re.findall(r'(<div class="u-paev[ "][^>]*>)(.*?)</ul></div>', osa, re.S):  # päev ilma nähtava uudiseta on peidus
            assert alg_.endswith(" hidden>") == (re.search(r'<li (?![^>]*\bhidden\b)[^>]*>', sisu) is None), alg_
    assert '<div class="p-tabs u-sakid" role="tablist" aria-label="Piirkond">' in h
    assert f'href="{KV}">Kuula ja vaata</a>' in h and "podcastid.html" not in h and "ettekanded.html" not in h
    js = (ehita.SIIN / "sait.js").read_text(encoding="utf-8")
    assert "s.textContent = v === 0 ? 'täna' : 'eile'" in js  # täna/eile lugeja kuupäeva järgi, mitte ehitamise päeva järgi
    assert "g.hidden = !g.querySelector('.u-voog li:not([hidden])')" in js


def test_kuula_ja_vaata_on_uks_leht_kolme_sakiga(sait, tmp_path):
    """Uus ülesehitus 30.11.2026 (plaani tabel): Ettekanded, Podcastid ja Üritused on üks leht kolme sakiga.
    Vana aadress avab õige saki ja ühtegi id-d ei ole lehel kaks korda."""
    h = sait[KV]
    sakid = re.findall(r'<button type="button" role="tab" id="tab-(kv-[a-z]+)" aria-controls="\1" aria-selected="(true|false)">([^<]+) <span class="arv">(\d+)</span>', h)
    assert [(s[0], s[1], s[2]) for s in sakid] == [("kv-ettekanded", "true", "Ettekanded"), ("kv-podcastid", "false", "Podcastid"),
                                                    ("kv-uritused", "false", "Üritused ja tähtajad")]
    n_ek, n_pod = _ettekannete_arv()
    assert (int(sakid[0][3]), int(sakid[1][3])) == (n_ek, n_pod)  # saki arv = kirjete arv failis
    paneelid = re.findall(r'<div role="tabpanel" class="kv-paneel" id="(kv-[a-z]+)" aria-labelledby="tab-\1"( hidden)?>', h)
    assert paneelid == [("kv-ettekanded", ""), ("kv-podcastid", " hidden"), ("kv-uritused", " hidden")]
    assert h.count("<h1>") == 1 and "kokkuvõtet" not in tekst(re.search(r"<h1>(.*?)</h1>", h, re.S).group(1))
    assert f"{n_ek + n_pod} kokkuvõtet" in tekst(h.split("</h1>")[1][:600])  # arv on juhtlõigus, mitte pealkirjas
    idd = re.findall(r'\sid="([^"]+)"', h)
    assert len(idd) == len(set(idd)), [i for i in set(idd) if idd.count(i) > 1]
    # Vanad aadressid viivad ankrule, mis on õige saki sees (sait.js avaAnkur avab peidetud saki)
    for vana, ankur, sakk in (("ettekanded.html", "ettekanded", "ettekanded"), ("podcastid.html", "podcastid", "podcastid"),
                              ("uritused.html", "tulekul", "uritused")):
        assert ehita.VANAD_AADRESSID[vana] == f"{KV}#{ankur}" and f'id="{ankur}"' in _kv(sait, sakk), vana
        assert vana not in sait  # vana nimega päris lehte enam ei ehitata
    js = (ehita.SIIN / "sait.js").read_text(encoding="utf-8")
    assert "avaAnkur" in js and "[role=\"tabpanel\"]" in js.replace("'", '"')


def test_ettekanded_uritused_ja_podcastid_eraldi_sakkides(A, sait):
    """Kadri 12.11.2026: „löö ettekanded, üritused ja podcastid uudiste kõrvale lahku“. Uus ülesehitus 30.11.2026:
    üks leht „Kuula ja vaata“ kolme sakiga; iga loend on oma sakis ja oma filtriga."""
    import copy
    from komponendid import kp
    ek, pod, ur = (_kv(sait, x) for x in ("ettekanded", "podcastid", "uritused"))
    assert 'id="tulekul"' in ur and 'id="tulekul"' not in ek + pod
    assert 'href="tehisaru-maarus.html#eesti-otsused">Eesti otsused</a>' in ur
    assert 'data-liik="podcast"' not in ek and 'data-liik="podcast"' in pod
    assert 'data-liik="seminar"' not in pod
    assert 'data-k="liik"' not in pod  # ühe valikuga liigirida jääb ära
    vaade = copy.deepcopy(next(v for v in ehita.lae_vaated() if v["id"] == "uudised"))
    B = copy.deepcopy(A)
    B["uudised"] = [dict(A["uudised"][0], teema="riik", tahtaeg=t, pealkiri=f"Üritus {t}", url=f"https://n.ee/{t}")
                    for t in ("2026-12-01", "2026-11-20", "2026-11-01")]
    ees, sec = lehed_uudised.tulekul(B, "2026-11-11")
    assert [r["tahtaeg"] for r in ees] == ["2026-11-20", "2026-12-01"]  # möödunud kaob, lähim eespool
    assert sec.index("Üritus 2026-11-20") < sec.index("Üritus 2026-12-01") and f'<span class="d">{kp("2026-11-20")}</span>' in sec
    assert lehed_uudised.ettekannete_osad(B, vaade, "2026-11-11")["arvud"]["lahim"] == "2026-11-20"
    assert f'<a href="#tulekul">{kp("2026-11-20")}</a>' in lehed_uudised.kuula_ja_vaata(B, vaade, "2026-11-11")  # lähim kuupäev on sakkide kohal
    assert "praegu pole" in lehed_uudised.tulekul({**B, "uudised": []}, "2026-11-11")[1]


def test_seotud_rida_avaliku_sektori_ja_hangete_vahel(sait):
    # Kadri 6.11.2026 22:27, ettepanek 8. 11.11.2026 (D): Riigi alamlehtede rida viib samadele lehtedele, „Seotud“ rida jäi ära
    for f, teine in (("avalik-sektor.html", "hanked.html"), ("hanked.html", "avalik-sektor.html")):
        assert 'class="seotud"' not in sait[f]
        assert f'href="{teine}"' in re.search(r'<ul class="alamlehed">(.*?)</ul>', sait[f]).group(1)


def test_publikatsiooni_tsiteeringud_on_pealkirja_korval(A, sait):
    # Kadri MKUS-i kommentaar 7.11.2026 08:50: „tahaks näha kõrval arvu mitu korda on tsiteeritud“
    osa = _jaotis(sait["too-kirjandus.html"], "publikatsioonid")
    assert '<th scope="col" class="v">Tsiteeritud</th><th scope="col">Publikatsioon ja kanal</th>' in osa
    koik = max((r for r in lehed_uudised.alates_aastast(A["publikatsioonid"], lehed_uudised.TSIT_ALATES) if r.get("url")), key=lambda r: r["viiteid"])
    rida = osa.split(f'<a href="{komponendid.e(koik["url"])}"')[0].rsplit("<tr>", 1)[1]
    assert lehed_uudised._arv(koik["viiteid"]) in rida


def test_enim_tsiteeritud_alates_2026(A, sait):
    # Kadri MKUS-i kommentaar 9.11.2026: „siin võiks olla enim tsiteeritud alates 2026“
    osa = _jaotis(sait["too-kirjandus.html"], "publikatsioonid")
    assert "Enim tsiteeritud alates 2026 (" in osa and "alates 2023" not in osa
    read = lehed_uudised.alates_aastast(A["publikatsioonid"], 2026)
    assert read and all(r["avaldatud"] >= "2026" for r in read)
    assert len({r["url"] for r in read}) == len(read)
    paneel = osa.split('id="pub-alates"')[1].split("</table>")[0]
    assert paneel.count("<tr>") == len([r for r in read if r.get("url")]) + 1  # + päis


def test_uudistel_pole_teema_silti_ega_topelt_jatkulugu(A, sait):
    h = sait["uudised.html"]
    assert "Jätkulugu:" not in h and "jätkulugu:" not in h
    assert h.count('<p class="u-k">') == len(A["uudised"])
    assert '<span class="u-t">tehisaru ja töö</span>' not in h
    assert h.count('class="u-l vaikne">uudis<') == sum(r["liik"] == "uudis" for r in A["uudised"])


def test_hanked_litsentsid_ja_ai_kuulutused(sait):
    # Kadri 8.11.2026: milliseid litsentse mis asutused hangivad ja milleks; AI- ja andmetööde kuulutused seiresse
    h = sait["hanked.html"]
    assert 'id="litsentsid"' in h and 'class="lits-m"' in h and "litsentse hangib" in h
    assert "Eesmärk</th>" in h and "Kuidas litsentsihanked leiti" in h
    t = sait["too.html"]
    if 'id="ai-kuulutused"' in t:  # andmed tulevad igapäevasest kogumisest (sisu/ai-tookuulutused.json)
        osa = t.split('id="ai-kuulutused"')[1].split("</section>")[0]
        assert osa.count('class="plaat kp"') == 3 and "Firma üldnõue" in osa and "data-piir" in osa


def test_ettekanded_alamleht(A):
    # Kadri 8.11.2026: usaldatud seminaride ja konverentside ettekannete kokkuvõtted, „Uudised › Ettekanded“.
    import copy
    from sait import lehed_uudised
    from andmekiht import AndmeViga
    vaade = copy.deepcopy(next(v for v in json.loads((ehita.SIIN / "vaated.json").read_text(encoding="utf-8"))["vaated"] if v["id"] == "uudised"))
    assert [s["fail"] for s in vaade["alamlehed"] if "vaade" not in s] == ["uudised.html", "mudelid.html", "ennustused.html", KV]
    E = {"allikad": [{"id": "ut-dss", "nimi": "TÜ seminar", "url": "https://cs.ut.ee/", "liik": "seminar"}],
         "ettekanded": [{"id": "x", "esineja": "Mari Maasikas", "amet": "juht", "pealkiri": "Pealkiri", "allikas": "ut-dss",
                         "uritus": "Seminar", "kuupaev": "2025", "video": "https://youtu.be/abc?t=1", "kokkuvote": "Lühike.",
                         "mottes": ["üks", "kaks", "kolm"], "teemad": ["too"]},
                        {"id": "y", "esineja": "Jaan", "pealkiri": "Uuem", "allikas": "ut-dss", "kuupaev": "2026-05-27",
                         "video": "https://youtu.be/def", "kokkuvote": "Teine."}]}
    h = lehed_uudised.ettekanded({**A, "ettekanded": E, "ootel": {"ettekanded": 0}}, vaade)
    assert h.index("Uuem") < h.index("Pealkiri")  # uuemad eespool, ka siis kui kuupäev on ainult aasta
    assert '<span class="d">2025</span>' in h and "27.05.2026" in h and "<li>kaks</li>" in h
    assert "2 kokkuvõtet" in next(s for s in vaade["alamlehed"] if s["fail"] == KV)["h1"]
    # Tühi olek ütleb, mitu ootab kinnitust
    assert "3 ootab" in lehed_uudised.ettekanded({**A, "ettekanded": None, "ootel": {"ettekanded": 3}}, vaade)
    # Allikas peab olema usaldatud loendis
    E["ettekanded"][0]["allikas"] = "tundmatu"
    with pytest.raises(AndmeViga):
        lehed_uudised.ettekanded({**A, "ettekanded": E}, vaade)


def test_ettekanded_ainult_kinnitatud():
    from sait.vota_kaasa import kinnitatud_ettekanded
    d = {"allikad": [], "ettekanded": [{"id": "a", "seire_olek": "kinnitatud", "liik": "ettekanne"}, {"id": "b"}, {"id": "c", "seire_olek": "tagasi"}]}
    v = kinnitatud_ettekanded(d)
    assert [r["id"] for r in v["ettekanded"]] == ["a"] and "liik" not in v["ettekanded"][0]


def test_eesti_otsused_tulevad_kogumisest(A):
    # Kadri 8.11.2026 23:02: riigi otsused ja tähtajad leiab kogumine ise (teema „riik“), käsitsi neid ei kanta
    from andmekiht import AndmeViga
    vaade = _vaade("reeglid")
    assert "alamlehed" not in vaade  # Kadri 14.11.2026: üks leht „Reeglid ja otsused“
    h = lehed_teemad.eesti_otsused({**A, "uudised": []}, vaade, None, "2026-11-09")
    assert "pole kogumine veel leidnud" in h
    U = [{"kuupaev": "2026-11-09", "piirkond": "EE", "teema": "riik", "riigi_liik": "hange", "tahtaeg": "2026-11-12",
          "pealkiri": "Gigatehaste ühishange", "url": "https://www.justdigi.ee/x", "allikas": "justdigi.ee", "liik": "uudis",
          "pohjus": "Pakkumused 12.11.", "kontrollitud": True},
         {"kuupaev": "2026-11-09", "piirkond": "EE", "teema": "riik", "riigi_liik": "otsus", "pealkiri": "Valitsuse otsus",
          "url": "https://valitsus.ee/y", "allikas": "valitsus.ee", "liik": "uudis", "pohjus": "", "kontrollitud": True},
         {"kuupaev": "2026-11-08", "piirkond": "EE", "teema": "ai_too", "pealkiri": "Muu uudis", "url": "https://err.ee/z",
          "allikas": "ERR", "liik": "uudis", "pohjus": ""}]
    h = lehed_teemad.eesti_otsused({**A, "uudised": U}, vaade, None, "2026-11-09")
    assert "Gigatehaste ühishange" in h and "Valitsuse otsus" in h and "Muu uudis" not in h
    assert "tähtaeg 12.11.2026" in h and "Ees olevad tähtajad (1)" in h
    assert "2 kirjet:" in h and "Näita kõiki 2 kirjet" in h and "<b>2 kirjet</b>" not in h
    U[0]["riigi_liik"] = "tundmatu"
    with pytest.raises(AndmeViga):
        lehed_teemad.eesti_otsused({**A, "uudised": U}, vaade, None, "2026-11-09")


def test_ligipaasu_sundmused_votab_uudised_ja_tagasivaate():
    import vota_kaasa
    uud = [{"kuupaev": "2026-11-05", "ettevote": "A", "ligipaas": "piirab_rolliga", "ligipaas_pohjus": "risk", "arv_tekst": "x", "url": "u"},
           {"kuupaev": "2026-11-06", "ettevote": "B", "arv_tekst": "ei ole ligipääsu otsus", "url": "u"}]
    tv = [{"kuupaev": "2023-05-02", "ettevote": "C", "ligipaas": "keelab", "tekst": "y", "url": "u", "kontroll": "sisemine", "kontrollitud": True},
          {"kuupaev": "2024-01-01", "ettevote": "D", "ligipaas": "keelab", "tekst": "z", "url": "u", "kontrollitud": False}]
    S = vota_kaasa.ligipaasu_sundmused(uud, tv)
    assert [r["ettevote"] for r in S] == ["A", "C"]
    assert all("kontroll" not in r for r in S)


def test_voo_silt_uus_ainult_14_paeva():
    """Kadri 10.11.2026: üle 14 päeva vana number ei ole „uus“."""
    from datetime import date
    from lehed_ulevaade import voo_silt
    tana = date(2026, 11, 10)
    assert voo_silt("2026-10-30", "uus number", tana) == '<span class="t uus">uus</span>'
    assert voo_silt("2026-10-21", "uus number", tana) == '<span class="t">number</span>'
    assert voo_silt("2026-09-16", "uus number", tana) == '<span class="t">number</span>'
    assert voo_silt("2026-11-05", "väide", tana) == '<span class="t">väide</span>'


def test_innovatsioonimarge_on_hankija_oma(sait):
    """Kadri 11.11.2026: „innovatsioon“ silt on hankija märge, mitte meie hinnang."""
    h = sait["hanked-naited.html"]
    assert '<span class="u-t">innovatsioon</span>' not in h
    assert "hankija märge: innovatsioon" in h


def test_ettekanded_on_valdkonna_ruhmades(sait):
    """Kadri 11.11.2026: ühes nimekirjas oli kõik segamini; ettekanded on valdkonna rühmades, igas uuemad eespool."""
    from sait import lehed_uudised
    h = _kv(sait, "ettekanded")
    ruhmad = re.findall(r'<div class="ek-r" id="ek-([a-z-]+)">', h)
    assert len(ruhmad) >= 2 and "muu" not in ruhmad  # igal kinnitatud kirjel on rühm
    assert ruhmad == [k for k in lehed_uudised.ETTEKANDE_RUHM if k in ruhmad]  # kindel järjekord
    for k in ruhmad:  # valikurea iga link viib olemasolevale rühmale
        assert f'href="#ek-{k}"' in h
    E = json.loads((ehita.SIIN / "sisu" / "ettekanded.json").read_text(encoding="utf-8"))
    assert all(r.get("ruhm") in lehed_uudised.ETTEKANDE_RUHM for r in E["ettekanded"])


def test_podcastid_ettekannete_lehel(sait):
    """Kadri 11.11.2026: Lex Fridmani ja Mindscape'i podcastid Ettekannete lehel, uus rühm „Taust“."""
    h = _kv(sait, "podcastid")
    assert 'id="pk-taust"' in h and "Taust: mõistus ja informatsioon" in h
    n_ek, n_pod = _ettekannete_arv()
    assert n_pod >= 18 and h.count('data-liik="podcast"') == n_pod
    k = _kv(sait, "ettekanded")
    assert n_ek >= 10 and k.count('data-liik="seminar"') + k.count('data-liik="veebiseminar"') == n_ek
    assert '<span class="u-l arv">podcast</span>' in h and "lõik algab 0:15:28" in h
    assert "Lex Fridman Podcast" in h and "Mindscape (Sean Carroll)" in h
    assert "lex-452" not in h and "Dario Amodei" not in h  # aegunud osa jäeti välja (Kadri 11.11)


def test_uudiste_teemad_ilma_valdkonnata(sait, A):
    """Kadri 12.11.2026: valdkonna filter on ära (kõik on tehisaruga seotud), teemades on täpsemad läbivad teemad."""
    import copy
    assert lehed_uudised.alamteemad({"pealkiri": "AI makes it harder for young people to land their first job"}) == ["noored"]
    assert lehed_uudised.alamteemad({"pealkiri": "Riik pakub tasuta tööalaseid koolitusi"}) == ["oskused"]
    assert lehed_uudised.alamteemad({"pealkiri": "Eksperdid peavad ohtlikuks registreerida AI-agente"}) == ["agendid"]
    assert lehed_uudised.alamteemad({"pealkiri": "x", "pohjus": "Microsoft offers training"}) == []  # oskused ainult pealkirjast
    B = copy.deepcopy(A)
    B["uudised"] += [dict(B["uudised"][0], teema="strateegia", piirkond="maailm", pealkiri="Riigi tehisarustrateegia", url="https://n.ee/s"),
                     dict(B["uudised"][0], teema="andmed", piirkond="maailm", pealkiri="Avaandmed", url="https://n.ee/a"),
                     dict(B["uudised"][0], teema="ai_too", piirkond="maailm", pealkiri="Youth jobs and AI", url="https://n.ee/y")]
    h = lehed_uudised.uudised(B, next(v for v in ehita.lae_vaated() if v["id"] == "uudised"))
    assert 'aria-label="Vali valdkond"' not in h and "data-vk=" not in h and "data-u=" not in h
    for rid in ("eesti-uudised", "maailma-uudised"):
        osa = h[h.index(f'id="{rid}"'):]
        osa = osa[:osa.index("</section>")]
        assert not re.search(r"<li [^>]*hidden", osa)  # vaikimisi on kõik uudised näha
    m = h[h.index('id="maailma-uudised"'):]
    m = m[:m.index("</section>")]
    assert 'data-f="riik"' in m and '<li data-teema="riik" data-liik' in m  # strateegia on riigi all
    assert '<li data-teema="muu" data-liik' in m
    assert '<li data-teema="too" data-alam="noored"' in m
    nupud = re.findall(r'data-f="([a-z]*)"', m)
    assert nupud.index("too") < nupud.index("noored") < nupud.index("riik")  # täpsem teema põhiteema kõrval
    js = (ehita.SIIN / "sait.js").read_text(encoding="utf-8")
    assert "['ala'," not in js and "getAttribute('data-alam')" in js
    assert "b.disabled = !!v && k === 0" in js


def test_ettekannete_filter_liigi_ja_allika_jargi(sait, A):
    """Kadri 11.11.2026: „lisa allika põhine filtreerimine ettekannete juurde + ettekande meetod (podcastid, seminarid jms)“."""
    n_ek, n_pod = _ettekannete_arv()
    for f, kk, kokku in (("ettekanded", ("liik", "kes"), n_ek), ("podcastid", ("kes",), n_pod)):
        h = _kv(sait, f)
        for k in kk:
            if f'class="u-f ek-f" data-k="{k}"' not in h:  # ühe valikuga rida jääb ära (nt kui liike on üks)
                continue
            osa = h[h.index(f'class="u-f ek-f" data-k="{k}"'):]
            osa = osa[:osa.index("</div>")]
            nupud = re.findall(r'data-v="([^"]*)" aria-pressed="(true|false)">([^<]+)<span class="arv">(\d+)</span>', osa)
            assert nupud[0][:2] == ("", "true") and int(nupud[0][3]) == kokku
            assert sum(int(n) for _, _, _, n in nupud[1:]) == kokku, k  # iga ettekanne on täpselt ühes nupus
    h = _kv(sait, "podcastid")
    ek = _kv(sait, "ettekanded")
    assert ('data-v="seminar"' in ek or 'data-k="liik"' not in ek) and re.search(r'<li [^>]*data-kes="[a-z0-9-]+"', h)
    assert re.search(r'<li data-liik="podcast" data-allikas="lex-fridman" data-kes="', h)
    assert 'class="ps ek-tyhi" hidden' in h
    # Allika liik peab olema lubatud
    import copy
    from andmekiht import AndmeViga
    from sait import lehed_uudised
    vaade = copy.deepcopy(next(v for v in json.loads((ehita.SIIN / "vaated.json").read_text(encoding="utf-8"))["vaated"] if v["id"] == "uudised"))
    E = {"allikad": [{"id": "s", "nimi": "S", "url": "https://x.ee/", "liik": "raadio"}],
         "ettekanded": [{"id": "y", "esineja": "J", "pealkiri": "P", "allikas": "s", "kuupaev": "2026-05-27",
                         "video": "https://youtu.be/def", "kokkuvote": "T."}]}
    with pytest.raises(AndmeViga):
        lehed_uudised.ettekanded({**A, "ettekanded": E, "ootel": {"ettekanded": 0}}, vaade)


def test_ettekannete_kes_teeb_ja_uksus(A):
    """Kadri 12.11.2026 (UTTV): filter selle järgi, kes sisu teeb; Tartu Ülikooli sarjad on ühe korraldaja all, üksus eraldi."""
    import copy
    from sait import lehed_uudised
    vaade = copy.deepcopy(next(v for v in json.loads((ehita.SIIN / "vaated.json").read_text(encoding="utf-8"))["vaated"] if v["id"] == "uudised"))
    E = {"allikad": [{"id": "ut-dss", "nimi": "TÜ seminar", "url": "https://cs.ut.ee/", "liik": "seminar", "korraldaja": "Tartu Ülikool"},
                     {"id": "uttv", "nimi": "UTTV", "url": "https://uttv.ee/", "liik": "seminar", "korraldaja": "Tartu Ülikool"},
                     {"id": "kratid", "nimi": "Kratid", "url": "https://www.kratid.ee/", "liik": "veebiseminar"}],
         "ettekanded": [dict(id=f"x{i}", esineja="E", pealkiri=f"P{i}", allikas=a, kuupaev="2026-05-27", video="https://youtu.be/def",
                             kokkuvote="K.", ruhm="too", **({"tegija": t} if t else {}))
                        for i, (a, t) in enumerate([("ut-dss", "TÜ arvutiteaduse instituut"), ("uttv", "TÜ majandusteaduskond"),
                                                    ("uttv", "TÜ majandusteaduskond"), ("kratid", None)])]}
    h = lehed_uudised.ettekannete_osad({**A, "ettekanded": E, "ootel": {"ettekanded": 0}}, vaade)["ettekanded"]
    kes = re.findall(r'data-v="([a-z0-9-]+)" aria-pressed="false">([^<]+)<span class="arv">(\d+)', h[h.index('data-k="kes"'):h.index('data-k="uksus"')])
    assert kes == [("tartu-ulikool", "Tartu Ülikool ", "3"), ("kratid", "Kratid ", "1")]
    assert 'data-v="tu-majandusteaduskond"' in h and h.count('data-uksus="tu-majandusteaduskond"') == 2
    assert "· TÜ majandusteaduskond</p>" in h  # üksus on näha ka ettekande real
    js = (ehita.SIIN / "sait.js").read_text(encoding="utf-8")
    assert "['kes', '.ek-f[data-k=\"kes\"] button[data-v]', 'data-v']" in js and "function sobib(l, v2)" in js


def test_uudiste_ulaosas_on_nadala_tahtsamad(A, sait):
    """Esmakülastaja teekonnad 28.11.2026 (T5): arvuplaatide asemel nädala suured uudised loendina, uusim üleval;
    sama lugu üks kord; arvud väikese reana. „Seire uudistekogumine“ rida ei tule tagasi (Kadri 11.11.2026)."""
    import datetime
    u = sait["uudised.html"]
    assert 'class="vastus kpi-pais' not in u and "Seire uudistekogumine" not in u
    j = _jaotis(u, "nadala-tahtsamad")
    assert u.index('id="nadala-tahtsamad"') < u.index('id="uudised-paevad"')
    kp_ = re.findall(r'<time datetime="([\d-]+)">', j)
    assert kp_ == sorted(kp_, reverse=True) and len(kp_) == len(set(re.findall(r'<li><time datetime="[\d-]+">[^<]*</time><span class="vj-g">[^<]*</span><span>([^<]+)', j)))
    O = A["uudiste_olek"]
    nadal = (datetime.datetime.fromisoformat(O["viimane_kontroll"]).date() - datetime.timedelta(days=6)).isoformat()
    assert all(k >= nadal for k in kp_) and re.search(r"vastasid kõik \d+ allikat|vastas \d+ allikat \d+-st", j)


def test_uudiste_rida_ei_veni_ule_ekraani():
    """Kadri 12.11.2026: uudiste read ei veni laial ekraanil üle kogu lehe; pikem tekst jääb klõpsuga avatavaks."""
    css = (JUUR / "sait" / "stiil.css").read_text(encoding="utf-8")
    m = re.search(r"\.u-voog li > div \{ max-width: (\d+)ch; \}", css)
    assert m and int(m.group(1)) <= 100
    assert ".u-paev .u-k.kinni { -webkit-line-clamp: 1; }" in css


def test_kuu_ruhmas_on_lyhike_kuupaev(sait):
    """Kadri 12.11.2026: vanemate kuude real kattus täiskuupäev pealkirjaga. Kuu rühmas on real ainult päev ja kuu."""
    kuud = re.findall(r'<div class="u-paev u-kuu[^"]*"[^>]*>.*?</ul>', sait["uudised.html"], re.S)
    assert kuud, "kuu rühmi pole"
    for g in kuud:
        for d in re.findall(r'class="d">([^<]*)<', g):
            assert re.fullmatch(r"\d{1,2}\.\d{2}\.", d), d


def test_riikide_strateegiad_tabelina(A):
    """Kadri „jah kõik“ 12.11.2026 (sp-2026-11-11-1): riikide sihid ainult tabelis, ei ühist graafikut ega järjestust."""
    import vota_kaasa
    vaade = _vaade("reeglid")
    h = lehed_teemad.riikide_strateegiad({**A, "strateegiad": None}, vaade)
    assert "pole kogumine veel siia toonud" in h
    sisend = {"kirjeldus": "x", "strateegiad": [
        {"id": "de", "riik": "Saksamaa", "riik_kood": "DE", "pealkiri": "KI-Nation 2030", "asutus": "BMDS", "kuupaev": "2026-11-02",
         "url": "https://bmds.bund.de/a.pdf", "tahtaeg": "2030", "kokkuvote": "sisemine", "markus": "Mõõtmisviis määramata.",
         "kontrollitud": "2026-11-10", "sihid": [
             {"siht": "KMU", "eesti": "VKEd, mis kasutavad tehisaru", "vaartus": "≥ 55%", "aasta": 2030, "lk": 20, "liik": "kasutus"},
             {"siht": "a", "eesti": "hoiak", "vaartus": "≥ 60%", "aasta": 2030, "lk": 15, "liik": "arvamus"},
             {"siht": "b", "eesti": "koolitus", "vaartus": "≥ 65%", "aasta": 2030, "lk": 27, "liik": "oskused"},
             {"siht": "c", "eesti": "majandus", "vaartus": "≥ 10%", "aasta": 2030, "lk": 20, "liik": "majandus"}]},
        {"id": "se", "riik": "Rootsi", "riik_kood": "SE", "pealkiri": "Sweden's AI Strategy", "kuupaev": "2026-02-25",
         "url": "https://government.se/s.pdf", "tahtaeg": "", "markus": "", "sihid": []}]}
    S = vota_kaasa.strateegiad_saidile(sisend)
    assert "kokkuvote" not in S["strateegiad"][0] and "kirjeldus" not in S
    h = lehed_teemad.riikide_strateegiad({**A, "strateegiad": S}, vaade)
    assert "4 arvulist sihti" in h and h.index("Saksamaa") < h.index("Rootsi")  # uusim dokument eespool
    assert h.index("VKEd, mis kasutavad") < h.index("koolitus") < h.index("hoiak")  # kasutus enne hoiakuid
    assert "Veel 1 sihti" in h and "lk 20" in h and "arvulisi sihte pole" in h and "puudub" in h
    assert "<svg" not in h and "<b>Eesti</b>" in h  # Eesti oma siht võrdluseks, ilma graafikuta


def test_uritused_ja_uudiste_plaadid_ilma_korduseta(sait):
    """No UI slop läbivaatus 14.11.2026: ürituste lehel ei korda pealkirjad sama lauset; rühma kirjeldus sobib ka podcastidele."""
    h = _kv(sait, "uritused")
    assert h.count("lähim eespool") <= 1 and "Praegu tulevad siia" not in h
    assert not re.search(r'<h2 id="h-tulekul">Tulekul', h)
    p = _kv(sait, "podcastid")
    assert "Kuidas ettevõtted tehisaru kasutusele võtavad" not in p


def test_hanked_on_tahvel_kuidas_ja_head_naited(A, sait):
    """Kadri 19.11.2026 valis Hangete lehele „A ja C koos“: tahvel, kuidas hangitakse, head näited, siis plokid kokku pandud."""
    h = sait["hanked.html"]
    H = A["hanked_leht"]
    main = re.search(r"<main.*?</main>", h, re.S).group(0)
    assert main.index("</h1>") < main.index('id="tahvel"') < main.index('id="kuidas"') < main.index('id="naited-kokku"') < main.index('id="h-uksikasjad"')
    assert 'data-kpi="' not in h and 'class="vastus' not in h
    tv = _jaotis(h, "tahvel")
    read = _vt_read(tv)
    # Kadri 26.11.2026 (nõrgad numbrid): täpsuse rida on tahvlilt maas (meetodi info on esimese rea märkuses ja plokis
    # #tapsus); innovatsioonihangete rida ei võrdle hankija märget sihiga, mille ühik on kontrollimata
    assert len(read) == 5 and all(f'id="{a}"' in h for a, _ in read) and 'id="tapsus"' in h
    assert "Kui täpne on hangete leidmine?" not in tv and 'href="#tapsus"' in tv.split("</details>")[0]
    assert re.search(r'<span class="vt-n">umbes \d+</span>', tv.split("</details>")[0])
    inn = tv.split("Kui palju on innovatsioonihankeid?")[1].split("</details>")[0]
    assert "Veel mitte" not in tv and "tv-siht" not in inn and "sihiga ei võrrelda" in inn and "hangete eelarvest" in inn
    inn_plokk = _jaotis(h, "innovatsioon")
    assert "vr-siht" not in inn_plokk and "Sihijoont joonisel ei ole" in inn_plokk
    assert "→ siht" not in tekst(_jaotis(sait["uudised.html"], "teemad").split('href="hanked.html"')[1].split("</tr>")[0])
    assert 'href="#t-vaited"' not in h
    # kuidas: kolm näitajat kolmes rühmas, lai ja kitsas joonis; sakis sama joonist enam pole
    V = H["hankimise_viis"]
    ku = _jaotis(h, "kuidas")
    assert ku.count('class="tt-svg tt-sc-') == 2 and ku.count('<circle class="tv-pf"') == 2 * 3 + 1  # + legend
    assert f'Kvaliteeti hinnatakse {100 - V["ai_andmed"]["ainult_hind_osakaal"]:.0f}%-s hangetest' in tekst(ku)
    assert 'id="viis"' not in h and "Hindas ka kvaliteeti, %" not in h
    # head näited: kolm tingimust; täidetud + täitmata + teadmata = kõik hanked; link näidete lehele
    L = H["loend"]
    na = _jaotis(h, "naited-kokku")
    hea = sum(1 for r in L if r.get("hea") == 3)
    assert f"{hea} hanget {len(L)}-st: hinnati kvaliteeti" in tekst(na) and 'href="hanked-naited.html"' in na
    for jah, ei, tea in re.findall(r'<p><span>[^<]+</span><b>(\d+)</b></p>.*?<small>[^<]*? (\d+) · teadmata (\d+)</small>', na, re.S):
        assert int(jah) + int(ei) + int(tea) == len(L)
    # hankijate arv on kogu loendi pealt, nii ka periood (enne oli silt hankimise viisi perioodist)
    a0, a1 = min(r["a"] for r in L), max(r["a"] for r in L)
    assert f"Kõik leitud hanked {a0}–{a1}." in _jaotis(h, "hankijad")
    for sid in ("andmed", "lopp"):
        assert f'<details class="tt-pl" id="d-{sid}">' in h, sid


def test_hangete_tahvel_kukub_kui_andmed_pealkirja_ei_toeta(A):
    import hanked_tahvel
    from lehed_uudised import KASITSI
    H = A["hanked_leht"]
    V = H["hankimise_viis"]
    v2 = dict(V, ai_andmed=dict(V["ai_andmed"], ainult_hind_osakaal=V["it_muud"]["ainult_hind_osakaal"]))  # kvaliteeti sama sageli
    with pytest.raises(andmekiht.AndmeViga):
        hanked_tahvel.Andmed(dict(H, hankimise_viis=v2), KASITSI)
    with pytest.raises(andmekiht.AndmeViga):  # kontsentratsioon pole kogu loendi pealt
        hanked_tahvel.Andmed(dict(H, kontsentratsioon=dict(H["kontsentratsioon"], nende_osakaal=H["kontsentratsioon"]["nende_osakaal"] + 5)), KASITSI)
    i = next(i for i, r in enumerate(H["loend"]) if r.get("hea") != 3)
    loend = H["loend"][:i] + [dict(H["loend"][i], hea=3)] + H["loend"][i + 1:]
    with pytest.raises(andmekiht.AndmeViga):  # hea näite märge ei vasta tingimustele
        hanked_tahvel.Andmed(dict(H, loend=loend), KASITSI)
