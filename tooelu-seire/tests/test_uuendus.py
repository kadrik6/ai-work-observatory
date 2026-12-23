"""Igapäevase uuenduse kood (tooelu-seire/uuendus): logist andmete kokkupanek ja osa „Mis toimub“ plokid ilma võrguta."""

import base64
import gzip
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

UUENDUS = Path(__file__).resolve().parents[1] / "uuendus"


def test_hanked_logist_paneb_tykid_kokku(tmp_path):
    leht = {"aastad": [{"aasta": 2026, "ai_andmed": 3, "ai_marksonaga": 2}], "loend": [{"id": "x", "ai": True}]}
    b64 = base64.b64encode(gzip.compress(json.dumps(leht).encode())).decode()
    pool = len(b64) // 2
    log = tmp_path / "log.txt"
    # Tükid tulevad logis vales järjekorras ja muu teksti vahel.
    log.write_text(json.dumps({"logs_content": f"x\nLEHT 1 2 {b64[pool:]}\nmuu rida\nLEHT 0 2 {b64[:pool]}\n"}))
    env = dict(os.environ, SEIRE_UUENDUS=str(tmp_path / "andmed"))
    r = subprocess.run([sys.executable, str(UUENDUS / "hanked_logist.py"), str(log), "123"], env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert json.loads((tmp_path / "andmed" / "hanked" / "leht.json").read_text()) == leht
    assert json.loads((tmp_path / "andmed" / "hanked" / "seis.json").read_text())["run"] == "123"


def test_hanked_logist_puuduv_tykk_on_viga(tmp_path):
    log = tmp_path / "log.txt"
    log.write_text("LEHT 0 2 QUJD\n")
    env = dict(os.environ, SEIRE_UUENDUS=str(tmp_path))
    r = subprocess.run([sys.executable, str(UUENDUS / "hanked_logist.py"), str(log), "1"], env=env, capture_output=True, text=True)
    assert r.returncode != 0 and "puuduvad" in (r.stderr + r.stdout)


def _lisalehed(tmp_path, monkeypatch):
    monkeypatch.setenv("UUDISED", str(tmp_path / "uudised"))
    monkeypatch.setenv("SEIRE_UUENDUS", str(tmp_path / "seire"))
    monkeypatch.syspath_prepend(str(UUENDUS))
    sys.modules.pop("lisalehed", None)
    return importlib.import_module("lisalehed")


def test_koondajate_plokk_loeb_kuulutused_ja_jatab_kontrollimata_valja(tmp_path, monkeypatch):
    m = _lisalehed(tmp_path, monkeypatch)
    (tmp_path / "uudised").mkdir()
    (tmp_path / "uudised" / "koondajad.json").write_text(json.dumps({
        "ametiliigid": ["IT ja andmed", "müük ja klienditeenindus", "muu"],
        "firmad": {
            "A": {"sektor": "pank", "firma_liik": "x", "omand": "välisomanikuga", "kaotatud": ["IT ja andmed"],
                  "kaotatud_tekst": "IT", "kaotatud_allikas": "https://a",
                  "otsib": {"kontrollitud": "2026-11-05", "ametid": [{"nimi": "Müügijuht", "liik": "müük ja klienditeenindus"}],
                            "tekst": "1 kuulutus.", "url": "https://a/jobs"}},
            "B": {"sektor": "kultuur", "firma_liik": "y", "omand": "kultuuriasutus", "kaotatud": ["muu"],
                  "kaotatud_tekst": "3", "kaotatud_allikas": "https://b",
                  "otsib": {"kontrollitud": None, "ametid": [], "tekst": "Ei kontrollitud.", "url": None}}}}))
    koond = [{"ettevote": "A"}, {"ettevote": "B"}, {"ettevote": "C"}]
    h = m.koondajate_plokk(koond)
    assert "otsivad praegu 1 inimest" in h
    assert "0 firmat 1-st ei otsi praegu kedagi." in h
    # A otsib müüjat, aga koondab IT-d: teised ametid. Eesti arv puudub mõlemal.
    assert "A otsib teisi ameteid kui need, mida koondab." in h
    assert "Eesti koondatavate arv pole teada: A, B." in h
    assert "Taustaandmeid pole veel: C" in h
    assert "Müügijuht" in h


def test_hangete_plokk_jaotab_tehisaru_ja_andmed(tmp_path, monkeypatch):
    m = _lisalehed(tmp_path, monkeypatch)
    hk = tmp_path / "seire" / "hanked"
    hk.mkdir(parents=True)
    aastad = [{"aasta": a, "ai_andmed": n, "ai_marksonaga": ai, "ai_andmed_osakaal": 0.5}
              for a, n, ai in ((2024, 10, 2), (2025, 12, 4), (2026, 9, 5))]
    loend = [{"id": "1", "a": 2026, "kp": "2026-10-01", "t": "Tehisaru", "h": "Amet", "ai": True, "v": 1000},
             {"id": "2", "a": 2026, "kp": "2026-09-01", "t": "Andmeladu", "h": "Amet", "ai": False}]
    (hk / "leht.json").write_text(json.dumps({"aastad": aastad, "loend": loend, "hankijad_top": [["Amet", 2]],
                                              "hindamine": {}}))
    (hk / "seis.json").write_text(json.dumps({"run": "1", "kuupaev": "2026-11-05"}))
    h = m.hangete_plokk()
    # 2026: tehisaru 5, andmed 9 - 5 = 4; varem oli andmeid alati rohkem.
    assert "esimest korda rohkem kui andmehankeid: 5 ja 4" in h
    assert 'data-loend="hanked-ai"' in h and 'data-loend="hanked-andmed"' in h


def _tulemus(tmp_path, kuulutused, total):
    """TinyFish fetch_content tulemus: JSON markdowni põgendustega tekstina."""
    t = json.dumps({"total": total, "vacancies": kuulutused}).replace("_", "\\_")
    f = tmp_path / "tulemus.json"
    f.write_text(json.dumps({"results": [{"text": t}]}))
    return f


def test_ai_tood_liigitab_ja_eraldab_firma_uldlause(tmp_path):
    uld = "Perks may differ depending on your location and role{} At Bolt, using AI daily is a baseline expectation."
    k = [{"id": 1, "positionTitle": "Senior AI Engineer", "employerName": "X", "countyId": 67, "publishDate": "2026-11-07T10:00"},
         {"id": 2, "positionTitle": "Andmeinsener", "employerName": "Y", "countyId": 78, "publishDate": "2026-11-01"},
         {"id": 3, "positionTitle": "Data communication specialist", "employerName": "Y"},
         {"id": 4, "positionTitle": "Raamatupidaja", "employerName": "Z", "positionContent": "Oskus kasutada tehisintellekti tööriistu."},
         {"id": 5, "positionTitle": "Kassihoidja", "employerName": "Z", "positionContent": "Kodukülastus, ML Capital Properties."},
         {"id": 6, "positionTitle": "Sales Manager", "employerName": "Bolt", "positionContent": uld.format("")},
         {"id": 7, "positionTitle": "Driver Ops", "employerName": "Bolt", "positionContent": uld.format(".")},
         {"id": 8, "positionTitle": "Designer", "employerName": "Bolt", "positionContent": uld.format("") + " You use AI tools to prototype."}]
    env = dict(os.environ, UUDISED=str(tmp_path))
    r = subprocess.run([sys.executable, "-I", str(UUENDUS / "ai_tood.py"), str(_tulemus(tmp_path, k, 8))],
                       env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    d = json.loads((tmp_path / "ai_tookuulutused.json").read_text())
    ruhm = {x["id"]: x["ruhm"] for x in d["kuulutused"]}
    # 3 = "data communication", 5 = firmanimi: ei ole AI- ega andmetöö.
    assert ruhm == {1: "ai_amet", 2: "andmeamet", 4: "ai_oskus", 6: "ai_firma_noue", 7: "ai_firma_noue", 8: "ai_oskus"}
    assert d["kuulutusi_kokku"] == 8 and d["portaali_kokku"] == 8
    assert d["kuulutused"][0].keys() == {"id", "ruhm", "pealkiri", "tooandja", "maakond", "kaugtoo", "avaldatud", "url", "uus", "valdkonnad"}
    assert "positionContent" not in json.dumps(d)
    # Teisel käivitusel on kõik juba nähtud.
    subprocess.run([sys.executable, "-I", str(UUENDUS / "ai_tood.py"), str(_tulemus(tmp_path, k, 8))], env=env, check=True)
    d = json.loads((tmp_path / "ai_tookuulutused.json").read_text())
    assert all(g["uusi"] == 0 for g in d["ruhmad"].values())


def test_ai_tood_loeb_oskusi_ainult_loetava_tekstiga_kuulutustest(tmp_path):
    """30.11.2026: oskuste loendus ja osakaalude jagaja. Pildina kuulutus (lühike tekst) ei ole ei lugejas ega jagajas,
    Töötukassa vahendatud kuulutus ei ole tööandja ja „excellent“ ei ole Excel."""
    pikk = " Pakume huvitavat tööd, arenguvõimalusi, sõbralikku meeskonda ja paindlikku tööaega." * 3
    tk = "Töötukassa vahendatud pakkumised"
    k = [{"id": 1, "positionTitle": "Raamatupidaja", "employerName": "A", "categories": [10], "positionContent": "Vajalik Exceli ja SQL oskus." + pikk},
         {"id": 2, "positionTitle": "Müügijuht", "employerName": "B", "categories": [10], "positionContent": "We offer excellent conditions. Python is a plus." + pikk},
         {"id": 3, "positionTitle": "Analüütik", "employerName": tk, "categories": [10], "positionContent": "Excel, inglise keel ja B-kategooria juhiluba." + pikk},
         {"id": 4, "positionTitle": "Arendaja", "employerName": "C", "categories": [10], "positionContent": "Vaata pilti."},
         {"id": 5, "positionTitle": "Tugiisik", "employerName": "A", "categories": [10], "positionContent": "Kasutame tehisintellekti tööriistu, nt Claude." + pikk}]
    env = dict(os.environ, UUDISED=str(tmp_path))
    r = subprocess.run([sys.executable, "-I", str(UUENDUS / "ai_tood.py"), str(_tulemus(tmp_path, k, 5))],
                       env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    d = json.loads((tmp_path / "ai_tookuulutused.json").read_text())
    O = d["oskused"]
    assert (O["kuulutusi"], O["loetavaid"], d["tekstiga_kokku"]) == (5, 4, 4)
    assert O["tooandjaid"] == 2  # A ja B; C kuulutus on pildina, Töötukassa ei ole tööandja
    arv = {x["nimi"]: (x["kuulutusi"], x["tooandjaid"]) for x in O["oskused"]}
    assert arv["Excel"] == (2, 1)  # kuulutused 1 ja 3; „excellent“ ei loe ja Töötukassa ei ole tööandja
    assert arv["SQL"] == (1, 1) and arv["Python"] == (1, 1) and arv["Tehisaru"] == (1, 1)
    assert not {"Inglise keel", "Eesti keel", "Vene keel", "Soome keel", "Juhiluba"} & set(arv)  # Kadri 2.12.2026: ei loeta
    assert all(x["kuulutusi"] <= O["loetavaid"] for x in O["oskused"])
    assert {x["ruhm"] for x in O["oskused"]} >= {"andmed", "tehisaru", "üldoskused"}
    assert O["ajalugu"][-1]["loetavaid"] == 4
    # rühma lugeja samast hulgast mis jagaja
    assert d["ruhmad"]["ai_oskus"]["arv"] == 1 and d["ruhmad"]["ai_oskus"]["tekstiga"] == 1
    # IT-kuulutuste jagajad: nimega tööandjad ja loetava tekstiga kuulutused
    T = d["it_toovahendid"]
    assert (T["it_kuulutusi"], T["it_tooandjaid"], T["it_loetavaid"], T["it_loetavate_tooandjaid"]) == (5, 3, 4, 2)
    assert T["ai_mainib_loetav"] == {"kuulutusi": 1, "tooandjaid": 1}
    assert T["ai_mainib_loetav"]["tooandjaid"] <= T["it_loetavate_tooandjaid"] <= T["it_tooandjaid"]
    assert all("loetav" in x for x in T["kuulutused"])
    # kuulutuse teksti ei salvestata
    assert "positionContent" not in json.dumps(d) and "sõbralikku meeskonda" not in json.dumps(d, ensure_ascii=False)



def test_ai_tood_loeb_maailma_tooriistade_nimesid_ja_peab_tooandjaid_meeles(tmp_path):
    """Kadri 1.12.2026 21:44 „jah“: kuulutustest loetakse ka maailma pingerea tööriistanimesid. Tööandja nimi „Bolt“ ei ole
    tööriist Bolt.new, „Codex Alimentarius“ ei ole OpenAI Codex ja „Llama Index“ ei ole Meta mudel. Tööandjad kogunevad:
    kes on tööriista kord nimetanud, jääb loendisse esimese nägemise kuupäevaga; nimestiku muutus alustab uuesti."""
    pikk = " Pakume huvitavat tööd, arenguvõimalusi, sõbralikku meeskonda ja paindlikku tööaega." * 3
    tk = "Töötukassa vahendatud pakkumised"
    k = [{"id": 1, "positionTitle": "Arendaja", "employerName": "Bolt", "categories": [10],
          "positionContent": "Kasutame iga päev Claude Code'i, Cursor, n8n ja LangChain. We also build on Llama Index." + pikk},
         {"id": 2, "positionTitle": "Kvaliteedijuht", "employerName": "Toidutööstus", "categories": [3],
          "positionContent": "Järgime HACCP ja Codex Alimentarius nõudeid. Lovable team ootab sind." + pikk},
         {"id": 3, "positionTitle": "Assistent", "employerName": tk, "categories": [3], "positionContent": "Abiks on ChatGPT kasutamise oskus." + pikk},
         {"id": 4, "positionTitle": "Arendaja", "employerName": "Pildifirma", "categories": [10], "positionContent": "Claude ja Cursor, vaata pilti."},
         {"id": 5, "positionTitle": "Turundaja", "employerName": "Agentuur", "categories": [3], "positionContent": "Automatiseerime Zapier ja make.com abil; ChatGPT on igapäevane." + pikk}]
    env = dict(os.environ, UUDISED=str(tmp_path))
    kaivita = lambda kk: subprocess.run([sys.executable, "-I", str(UUENDUS / "ai_tood.py"), str(_tulemus(tmp_path, kk, len(kk)))],  # noqa: E731
                                        env=env, capture_output=True, text=True)
    r = kaivita(k)
    assert r.returncode == 0, r.stderr
    valjund = tmp_path / "ai_tookuulutused.json"
    d = json.loads(valjund.read_text())
    M = d["maailma_tooriistad"]
    rida = {t["nimi"]: t for g in M["ryhmad"] for t in g["tooriistad"]}
    assert len(rida) == 54 and len(M["ryhmad"]) == 8 and M["nimestik"] == 1
    assert (M["loetavaid"], M["loetavate_tooandjaid"], M["it_loetavaid"]) == (4, 3, 1)  # pildina kuulutus ei ole jagajas
    for nimi in ("Claude Code", "Anthropic (Claude)", "Cursor", "n8n", "LangChain", "LlamaIndex"):
        assert (rida[nimi]["kuulutusi"], rida[nimi]["tooandjaid"], rida[nimi]["it_tooandjaid"]) == (1, 1, 1), nimi
        assert M["nahtud"][nimi] == {"Bolt": M["kuupaev"]}
    for nimi in ("Bolt.new", "OpenAI Codex", "Meta (Llama)", "Lovable"):
        assert rida[nimi]["kuulutusi"] == 0 and M["nahtud"][nimi] == {}, nimi
    assert (rida["OpenAI (ChatGPT)"]["kuulutusi"], rida["OpenAI (ChatGPT)"]["tooandjaid"]) == (2, 1)  # Töötukassa ei ole tööandja
    assert M["nahtud"]["OpenAI (ChatGPT)"] == {"Agentuur": M["kuupaev"]}
    assert rida["Zapier"]["it_tooandjaid"] == 0 and rida["Make"]["tooandjaid"] == 1  # loetakse ka väljaspool IT-valdkonda
    assert M["algus"] == M["kuupaev"] and M["ajalugu"][-1]["tooandjaid"]["Cursor"] == 1
    assert "positionContent" not in json.dumps(d) and "sõbralikku meeskonda" not in json.dumps(d, ensure_ascii=False)  # teksti ei salvestata

    # varasem päev on failis: varem nähtud tööandja jääb alles oma kuupäevaga ja täna nähtu kuupäeva üle ei kirjutata
    M["algus"] = "2026-11-01"
    M["nahtud"]["Cursor"] = {"Bolt": "2026-11-01", "Vana Firma": "2026-11-01"}
    M["ajalugu"] = [{"kuupaev": "2026-11-01", "loetavaid": 9, "tooandjaid": {"Cursor": 2}}]
    d["maailma_tooriistad"] = M
    valjund.write_text(json.dumps(d, ensure_ascii=False))
    assert kaivita(k).returncode == 0
    M2 = json.loads(valjund.read_text())["maailma_tooriistad"]
    rida2 = {t["nimi"]: t for g in M2["ryhmad"] for t in g["tooriistad"]}
    assert M2["algus"] == "2026-11-01" and M2["nahtud"]["Cursor"] == {"Bolt": "2026-11-01", "Vana Firma": "2026-11-01"}
    assert (rida2["Cursor"]["tooandjaid"], rida2["Cursor"]["tooandjaid_kokku"]) == (1, 2)
    assert [a["kuupaev"] for a in M2["ajalugu"]] == ["2026-11-01", M2["kuupaev"]]  # sama päeva rida ei kordu
    assert all(t["tooandjaid"] <= t["tooandjaid_kokku"] for t in rida2.values())

    # nimestiku muutus: kogunenud arvud ei ole võrreldavad, loendus algab uuesti
    d2 = json.loads(valjund.read_text())
    d2["maailma_tooriistad"]["nimestik"] = 0
    valjund.write_text(json.dumps(d2, ensure_ascii=False))
    assert kaivita(k).returncode == 0
    M3 = json.loads(valjund.read_text())["maailma_tooriistad"]
    assert M3["algus"] == M3["kuupaev"] and M3["nahtud"]["Cursor"] == {"Bolt": M3["kuupaev"]} and len(M3["ajalugu"]) == 1


def test_ai_tood_loeb_keelenoude_koodi_ja_uldoskused_eraldi_ruhmas(tmp_path):
    """1.12.2026 (Kadri kaardil „Lisa kõik leitud“): nimestikus on eesti keel, viis üldoskust eraldi rühmas ning MS Office,
    automatiseerimine, keevitus ja ERP. Töötukassa vahendatud kuulutuse keelenõue on kood („ET, kõne: B2“), mitte sõna."""
    pikk = " Pakume huvitavat tööd, arenguvõimalusi, sõbralikku meeskonda ja paindlikku tööaega." * 3
    tk = "Töötukassa vahendatud pakkumised"
    k = [{"id": 1, "positionTitle": "Laotöötaja", "employerName": tk, "positionContent": "ET, kõne: B2, kiri: B2, kohustuslik RU, kõne: B1, kiri: B1" + pikk},
         {"id": 2, "positionTitle": "Assistent", "employerName": "A", "positionContent": "Hea eesti keele oskus, suhtlemisoskus ja MS Office. Oled meeskonnamängija." + pikk},
         {"id": 3, "positionTitle": "Keevitaja", "employerName": "B", "positionContent": "Keevitustööd. Arvuti kasutamise oskus tuleb kasuks." + pikk},
         {"id": 4, "positionTitle": "Process Analyst", "employerName": "C", "positionContent": "Strong analytical skills, ERP systems, automation and customer service mindset. PET bottles, kõnekeskus." + pikk},
         {"id": 5, "positionTitle": "Elektrik", "employerName": "D", "positionContent": "Tööstusautomaatika hooldus, perpetuum, serpentiin." + pikk}]
    env = dict(os.environ, UUDISED=str(tmp_path))
    r = subprocess.run([sys.executable, "-I", str(UUENDUS / "ai_tood.py"), str(_tulemus(tmp_path, k, 5))],
                       env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    O = json.loads((tmp_path / "ai_tookuulutused.json").read_text())["oskused"]
    arv = {x["nimi"]: x["kuulutusi"] for x in O["oskused"]}
    ruhm = {x["nimi"]: x["ruhm"] for x in O["oskused"]}
    assert not {"keeled", "muu"} & set(ruhm.values())  # keeli ja juhiluba ei loeta (Kadri 2.12.2026)
    assert O["nimestik"] == 3 and O["ajalugu"][-1]["nimestik"] == 3  # aegrea murdekoht: vana nimestiku arvudega ei võrrelda
    assert (arv["Suhtlemisoskus"], arv["Meeskonnatöö"], arv["Klienditeenindus"], arv["Arvutioskus"], arv["Analüüsioskus"]) == (1, 1, 1, 1, 1)
    assert (arv["MS Office"], arv["ERP"]) == (1, 1) and "Keevitus" not in arv  # Kadri 11.12.2026: keevitus välja
    assert arv["Automatiseerimine"] == 1  # „tööstusautomaatika“ on teine eriala ega loe
    assert {n for n, g in ruhm.items() if g == "üldoskused"} == {"Suhtlemisoskus", "Meeskonnatöö", "Klienditeenindus", "Arvutioskus", "Analüüsioskus"}
    assert ruhm["MS Office"] == ruhm["ERP"] == "äritarkvara"
    assert len(O["oskused"]) == 35 and len(arv) == 35  # 30 oskust ja tööriista, 5 üldoskust
    assert "Eesti keel" not in O["ajalugu"][-1] and "üldoskused" in O["markus"] and "keel" not in O["markus"]


def test_oskuste_ajaloost_kaovad_keeled_ja_juhiluba():
    """Kadri 2.12.2026: keeli ja juhiluba ei loeta; ka varasemate päevade arvud võetakse ajaloost välja.
    Sama kehtib keevituse kohta (Kadri 11.12.2026)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("ai_tood_ajalugu", UUENDUS / "ai_tood.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    vana = [{"kuupaev": "2026-12-01", "nimestik": 2, "loetavaid": 10, "Eesti keel": 7, "Juhiluba": 2, "Keevitus": 3, "Tehisaru": 1}]
    O = m.oskused([{"id": 1, "positionTitle": "Analüütik", "employerName": "A", "positionContent": "SQL " + "x" * 400}],
                  {}, "2026-12-02", vana)
    assert O["ajalugu"][0] == {"kuupaev": "2026-12-01", "nimestik": 2, "loetavaid": 10, "Tehisaru": 1}
    assert not set(m.EEMALDATUD) & {r["nimi"] for r in O["oskused"]}


def test_ai_tood_tausta_fraas_ei_ole_tehisaru_noue():
    """Kadri 3.12.2026: tehisaru loeti ministri tsitaadist („Tehisaru ajastul …“), mis ei ole ameti nõue.
    Ettevõtte enesekirjeldus ja värbamisprotsessi märkus ei ole samuti nõue; päris nõue jääb alles."""
    sys.path.insert(0, str(UUENDUS))
    ai_tood = importlib.import_module("ai_tood")
    taust = [
        '"Tehisaru ajastul ja kiiresti muutuvas tehnoloogilises maailmas on rakenduslikul haridusel võtmeroll."',
        "Opportunity to work in a growing top-notch AI technology company.",
        "We're upfront about where we use AI in our hiring process. Our guidelines cover our approach to the use of AI.",
        "In the age of AI, we keep learning.",
        "Monemon is building the world's first AI-powered smart financial institution.",
    ]
    for t in taust:
        v = {"positionTitle": "Direktor", "positionContent": t}
        assert not ai_tood._nimetab(v, "Tehisaru", None), t
        assert ai_tood.ruhm(v) is None, t
    noue = ["Relevant education, knowledge of SAP, and experience with AI tools are considered an advantage.",
            "AI-tööriistade kasutamise kogemus ja huvi tööprotsesside automatiseerimise vastu.",
            "Tehisaru ajastul otsime inimest, kes oskab kasutada ChatGPT-d."]
    for t in noue:
        assert ai_tood._nimetab({"positionTitle": "Spetsialist", "positionContent": t}, "Tehisaru", None), t
    assert ai_tood.NIMESTIK == 3 and ai_tood.AI_REEGEL == 3


def test_it_kuulutuste_tehisaru_arv_on_sama_mis_oskuste_real(tmp_path):
    """Kadri 13.12.2026 „jah“: IT-kuulutuste tehisaru arv oli kahes kohas eri reegliga (11.12: 60 ja 75 / 108).
    Andmeameti kuulutus, mille tekst nimetab tehisaru, jäi töövahendite loendusest välja. Nüüd on reegel üks."""
    pikk = " Pakume huvitavat tööd, arenguvõimalusi, sõbralikku meeskonda ja paindlikku tööaega." * 3
    k = [{"id": 1, "positionTitle": "Data analyst", "employerName": "A", "categories": [10],
          "positionContent": "Experience with machine learning and AI tools is a plus." + pikk},
         {"id": 2, "positionTitle": "AI engineer", "employerName": "B", "categories": [10], "positionContent": "Python." + pikk},
         {"id": 3, "positionTitle": "Arendaja", "employerName": "C", "categories": [10], "positionContent": "Kasutame tehisaru tööriistu." + pikk},
         {"id": 4, "positionTitle": "Arendaja", "employerName": "D", "categories": [10],
          "positionContent": "Oleme AI technology company, otsime Java arendajat." + pikk}]
    env = dict(os.environ, UUDISED=str(tmp_path))
    r = subprocess.run([sys.executable, "-I", str(UUENDUS / "ai_tood.py"), str(_tulemus(tmp_path, k, 4))],
                       env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    d = json.loads((tmp_path / "ai_tookuulutused.json").read_text())
    T = d["it_toovahendid"]
    assert T["ai_mainib_loetav"] == {"kuulutusi": 3, "tooandjaid": 3}  # andmeamet A on sees, tausta fraas D ei ole
    oskus = sum(x["kuulutusi"] for x in d["oskused"]["oskused"] if x["nimi"] == "Tehisaru")
    assert oskus == T["ai_mainib_loetav"]["kuulutusi"]
    assert T["ai_reegel"] == 3 and T["ajalugu"][-1]["ai_reegel"] == 3


def test_ai_tood_salvestab_pealkirjad_ainult_kaks_nadalat(tmp_path):
    """Kadri otsus O3 (15.12.2026): kõigi kuulutuste pealkirjad kaheks nädalaks, ilma tööandja ja tekstita."""
    import importlib.util
    from datetime import date, timedelta
    spec = importlib.util.spec_from_file_location("ai_tood_pealkirjad", UUENDUS / "ai_tood.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    fail = tmp_path / "p.json"
    algus = date(2026, 12, 15)
    k = [{"id": 1, "positionTitle": " Projektijuht ", "employerName": "X", "positionContent": "salajane tekst", "categories": [2]},
         {"id": 2, "positionTitle": "", "employerName": "Y"}]
    assert m.salvesta_pealkirjad(k, {2: "Juhtimine"}, algus, fail) == 1
    d = json.loads(fail.read_text())
    assert d["pealkirjad"] == {"1": {"pealkiri": "Projektijuht", "nahtud": "2026-12-15", "valdkonnad": ["Juhtimine"]}}
    assert "salajane" not in fail.read_text() and "X" not in json.dumps(d["pealkirjad"])
    assert d["lopp"] == "2026-12-28"
    # Uus kuulutus 13. päeval tuleb juurde, vana esimese nägemise päev jääb.
    k.append({"id": 3, "positionTitle": "Data Engineer"})
    assert m.salvesta_pealkirjad(k, None, algus + timedelta(days=13), fail) == 2
    assert json.loads(fail.read_text())["pealkirjad"]["1"]["nahtud"] == "2026-12-15"
    # 15. päeval proov lõpeb ja fail jääb puutumata.
    enne = fail.read_text()
    k.append({"id": 4, "positionTitle": "Õpetaja"})
    assert m.salvesta_pealkirjad(k, None, algus + timedelta(days=14), fail) is None
    assert fail.read_text() == enne


def test_ai_tood_fine_tuning_ja_tooriistade_kaanded():
    """Kontrollija 23.12.2026: „fine-tune campaign elements“ loeti mudeli häälestamiseks; „Cursorit“ ja „Codexi“ jäid lugemata."""
    sys.path.insert(0, str(UUENDUS))
    ai_tood = importlib.import_module("ai_tood")
    ft = dict(ai_tood.SUSTEEMID)["fine-tuning"]
    assert not ft.search("Launch, test and fine-tune campaign elements across channels")
    assert ft.search("Experience with fine-tuning LLMs") and ft.search("fine-tune open source models")
    T = dict(ai_tood.TOOVAHENDID)
    assert T["Cursor"].search("kasutad Cursorit iga päev") and T["ChatGPT/OpenAI"].search("Codexi kasutamine")
    assert not T["ChatGPT/OpenAI"].search("Codex Alimentarius")


def test_kuulutuste_loendist_saab_samad_arvud_ja_teksti_selles_ei_ole(tmp_path):
    """Kadri otsus 23.12.2026 („Salvesta kuulutuste numbrid“): iga arvu taga olevad kuulutused on failis cv-kuulutused.csv,
    et kontrollija saaks arvud uuesti kokku lugeda. Kuulutuse teksti, pealkirja ega tööandjat seal ei ole."""
    import csv
    pikk = " Pakume huvitavat tööd, arenguvõimalusi, sõbralikku meeskonda ja paindlikku tööaega." * 3
    k = [{"id": 30, "positionTitle": "Data engineer", "employerName": "Salafirma", "categories": [10], "publishDate": "2026-12-20T08:00",
          "positionContent": "SQL, Python and LLM evals." + pikk},
         {"id": 10, "positionTitle": "Arendaja", "employerName": "Salafirma", "categories": [10], "positionContent": "Python, RAG"},
         {"id": 20, "positionTitle": "Raamatupidaja", "employerName": "Teine", "positionContent": "Excel ja tehisaru tööriistad." + pikk}]
    env = dict(os.environ, UUDISED=str(tmp_path))
    r = subprocess.run([sys.executable, "-I", str(UUENDUS / "ai_tood.py"), str(_tulemus(tmp_path, k, 3))],
                       env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    toores = (tmp_path / "cv-kuulutused.csv").read_text(encoding="utf-8")
    for sona in ("Salafirma", "Data engineer", "Raamatupidaja", "paindlikku"):
        assert sona not in toores
    read = list(csv.DictReader(toores.splitlines()))
    assert list(read[0]) == ["kuulutus", "avaldatud", "loetav", "valdkonnad", "oskused", "susteemid"]
    assert [x["kuulutus"].rsplit("/", 1)[1] for x in read] == ["10", "20", "30"]
    assert [x["loetav"] for x in read] == ["ei", "jah", "jah"]
    assert read[0]["oskused"] == "" and read[0]["susteemid"] == "RAG"  # lühikest teksti oskuste loendus ei loe, süsteemide oma loeb
    assert set(read[2]["oskused"].split("; ")) == {"SQL", "Python", "Tehisaru"} and read[2]["susteemid"] == "LLM; evals"
    d = json.loads((tmp_path / "ai_tookuulutused.json").read_text())
    for rida in d["oskused"]["oskused"]:
        assert rida["kuulutusi"] == sum(rida["nimi"] in x["oskused"].split("; ") for x in read), rida["nimi"]
    for rida in d["it_toovahendid"]["susteemid"]:
        assert rida["kuulutusi"] == sum(rida["nimi"] in x["susteemid"].split("; ") for x in read), rida["nimi"]


def test_kuulutuste_loendi_eraldaja_ei_ole_uheski_nimes():
    """Loendis eraldab nimesid semikoolon; nimi, kus see on, lõhuks loenduse."""
    sys.path.insert(0, str(UUENDUS))
    ai_tood = importlib.import_module("ai_tood")
    nimed = [n for n, _, _ in ai_tood.OSKUSED] + [n for n, _ in ai_tood.SUSTEEMID] + list(ai_tood._valdkonnad().values())
    assert not [n for n in nimed if ";" in n]
