#!/usr/bin/env python3
"""AI- ja andmetööde kuulutused CV.ee-s (Kadri 8.11.2026: kes otsib AI ja andmetega seotud inimesi).

Sisend: TinyFish fetch_content tulemuse fail(id) CV.ee avaliku otsingu kohta
  https://www.cv.ee/api/v1/vacancy-search-service/search?limit=1000&offset=N&showHidden=true&sorting=LATEST
  (N = 0, 1000, 2000, ... kuni kõik kuulutused on käes; showHidden=true annab sama arvu mis veebiotsing).
Väljund: $UUDISED/ai_tookuulutused.json (vaikimisi /mnt/project-files/tooelu-uudised) ja samas kaustas
  cv-kuulutused.csv: kõigi loetud kuulutuste lingid ja leitud oskused, et arve saaks kontrollida (Kadri 23.12.2026)

Kasutus: python3 ai_tood.py TULEMUSFAIL [TULEMUSFAIL ...]

Salvestatakse ainult kuulutuse pealkiri, tööandja (ettevõte), maakond, avaldamise kuupäev ja link.
Kuulutuse teksti ei salvestata; seda kasutatakse ainult selleks, et leida kuulutused, mis nõuavad
tehisaru oskust. Isikuandmeid ei koguta.
"""
import csv
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import os

# Andmed on repost väljas (vt README): UUDISED, vaikimisi $UUENDUS_ANDMED/tooelu-uudised.
UUDISED = Path(os.environ.get("UUDISED", os.path.join(os.environ.get("UUENDUS_ANDMED", "/mnt/project-files"), "tooelu-uudised")))
VALJUND = UUDISED / "ai_tookuulutused.json"
# Kadri otsus O3 (15.12.2026, „Do as you suggested“): kaks nädalat kõigi kuulutuste pealkirjad, et proovida nende
# sidumist ametirühmaga (ESCO nimed). Ainult pealkiri, CV.ee valdkond ja esimese nägemise päev; saidil midagi ei muutu.
PEALKIRJAD = UUDISED / "kuulutuste_pealkirjad.json"
PEALKIRJADE_PAEVI = 14
# Kadri otsus 23.12.2026 („Salvesta kuulutuste numbrid“): iga arvu taga olevad kuulutused, et kontrollija saaks arvu
# uuesti kokku lugeda ja lahtisi kuulutusi avada. Kuulutuse teksti, pealkirja ega tööandjat selles failis ei ole.
KUULUTUSED = UUDISED / "cv-kuulutused.csv"

MAAKOND = {67: "Harjumaa", 68: "Hiiumaa", 69: "Ida-Virumaa", 70: "Jõgevamaa", 71: "Järvamaa",
           72: "Läänemaa", 73: "Lääne-Virumaa", 74: "Põlvamaa", 75: "Pärnumaa", 76: "Raplamaa",
           77: "Saaremaa", 78: "Tartumaa", 79: "Valgamaa", 80: "Viljandimaa", 81: "Võrumaa"}

# Suurtähtedega lühendid (tõstutundlik), et eesti sõnad ei läheks segi.
AI_LYH = re.compile(r"(?<![A-Za-zÄÖÜÕäöüõ])(AI|ML|MLOps|LLMs?|GenAI|NLP|RAG)(?![A-Za-zÄÖÜÕäöüõ0-9])")
AI_SONA = re.compile(r"tehisintellekt|tehisaru|machine learning|masinõp|deep learning|süvaõp|computer vision|"
                     r"data scien|andmeteadla|prompt engineer|generative ai|generatiivse? tehis|ai engineer|"
                     r"chatgpt|copilot|large language model|keelemudel", re.I)
ANDME = re.compile(r"andme|\bdata\b|\bBI\b|business intelligence|power ?bi|analytics|\bDWH\b|statistik|"
                   r"database|andmebaas", re.I)
EI_ANDME = re.compile(r"data communication", re.I)
EI_AI = re.compile(r"\bML Capital")  # firmanimed, kus lühend pole tehisaru
# Taust, mitte nõue (Kadri 3.12.2026: „see ei lähe sisuga kokku“; OCR-proovis loeti tehisaru ministri tsitaadist
# „Tehisaru ajastul …“). 2.12 tekstikuulutustes oli 29 tabamusest 2 taust: ettevõtte enesekirjeldus („AI technology
# company“) ja värbamisprotsess („we use AI in our hiring process“). Need fraasid võetakse tekstist enne otsingut välja.
AI_TAUST = re.compile(
    r"(tehisaru|tehisintellekti|AI)[- ]?ajastu\w*"
    r"|\b(the )?(age|era) of (AI|artificial intelligence)\b|\bAI[- ]era\b"
    r"|\bAI(-(powered|driven|first|native)| technology)?( [\w-]+){0,2} (company|companies|startup|institution|ettevõte\w*)\b"
    r"|\b(use|using) AI in (our |the )?(hiring|recruitment|recruiting)( process)?\b"
    r"|\bapproach to the use of AI\b",
    re.I)
AI_REEGEL = 3  # 1 = kuni 3.12.2026; 2 = tausta fraasid (AI_TAUST) ei loe tehisaru mainimiseks;
#              3 = IT-kuulutuste „tehisaru mainib“ on sama reegel mis oskuste real (Kadri 13.12.2026)


def _ilma_taustata(t):
    return AI_TAUST.sub(" ", EI_AI.sub(" ", t))


def _valdkonnad():
    """CV.ee valdkonna id -> eestikeelne nimi samast kaardistusest, mida kasutab valdkonnad.py
    (sama nimestik mis toopakkumised.json ametivaldkond). Seire saidi lõim 26.11: kontoritöö kitsendus."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("valdkonnad", Path(__file__).with_name("valdkonnad.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return {i: m.KAT_NIMI[n] for i, n in m.KAT_ID.items()}


def valdkonna_nimed(v, kaart):
    return sorted({kaart[i] for i in (v.get("categories") or []) if i in kaart})


def loe(failid):
    kuulutused = {}
    for f in failid:
        d = json.load(open(f, encoding="utf-8"))
        for r in d.get("results", []):
            t = re.sub(r"\\([_*\[\]()#+\-.!`>~|{}])", r"\1", r["text"])  # markdowni põgendused maha
            j = json.loads(t)
            for v in j.get("vacancies", []):
                kuulutused[v["id"]] = v
            kokku = j.get("total")
    return list(kuulutused.values()), kokku


def ruhm(v):
    pealkiri = _ilma_taustata(v.get("positionTitle") or "")
    sisu = _ilma_taustata(v.get("positionContent") or "")
    if AI_LYH.search(pealkiri) or AI_SONA.search(pealkiri):
        return "ai_amet"
    if ANDME.search(pealkiri) and not EI_ANDME.search(pealkiri):
        return "andmeamet"
    if AI_LYH.search(sisu) or AI_SONA.search(sisu):
        return "ai_oskus"
    return None


def katked(sisu):
    """Lõigud kuulutuse tekstist, kus tehisaru mainitakse (ainult liigituseks, ei salvestata)."""
    sisu = _ilma_taustata(sisu)
    m = list(AI_LYH.finditer(sisu)) + list(AI_SONA.finditer(sisu))
    # Sõnapõhine aken (5 sõna enne, 2 pärast), et kirjavahemärk või reavahetus ei muudaks üldlause võtit.
    out = set()
    for x in m:
        enne = re.sub(r"\W+", " ", sisu[max(0, x.start() - 80):x.start()]).lower().split()[-5:]
        parast = re.sub(r"\W+", " ", sisu[x.end():x.end() + 40]).lower().split()[:2]
        out.add(" ".join(enne + [x.group(0).lower()] + parast))
    return out


def firma_uldnouded(koik):
    """Tööandja ühine lause (sama lõik vähemalt 3 kuulutuses): see on firma üldnõue, mitte ameti nõue."""
    loend = {}
    for v in koik:
        if ruhm(v) != "ai_oskus":
            continue
        for k in katked(v.get("positionContent") or ""):
            loend.setdefault((v.get("employerName"), k), set()).add(v["id"])
    return {key: ids for key, ids in loend.items() if len(ids) >= 3}


def valdkondade_koond(koik, read, kaart, kuupaev):
    """Kõigi kuulutuste arv valdkonniti samal päeval ja rühmade arv valdkonna sees, et saaks arvutada
    osakaalu valdkonna sees (nt mitu IT-kuulutust mainib tehisaru). Mitme valdkonnaga kuulutus on iga
    valdkonna all, seega valdkondade summa on suurem kui kuulutuste arv."""
    koik_c = Counter(n for v in koik for n in valdkonna_nimed(v, kaart))
    tekstiga_c = Counter(n for v in koik if _loetav(v) for n in valdkonna_nimed(v, kaart))
    ilma = sum(1 for v in koik if not valdkonna_nimed(v, kaart))
    ruhmiti = {}
    for r in read:
        for n in r.get("valdkonnad", []):
            ruhmiti.setdefault(n, Counter())[r["ruhm"]] += 1
    return {
        "valdkonniti_kuupaev": kuupaev,
        "valdkonniti_markus": "CV.ee valdkonnad (sama nimestik mis toopakkumised.json ametivaldkond). kokku = kõik "
                              "CV.ee kuulutused selles valdkonnas samal päeval; rühmade arvud on sama valdkonna "
                              "kuulutused rühmas. Mitme valdkonnaga kuulutus on iga valdkonna all.",
        "valdkonniti": sorted(({"nimi": n, "kokku": a, "tekstiga": tekstiga_c.get(n, 0),
                                **{g: ruhmiti.get(n, Counter()).get(g, 0)
                                   for g in ("ai_amet", "andmeamet", "ai_oskus", "ai_firma_noue")}}
                               for n, a in koik_c.items()), key=lambda x: -x["kokku"]),
        "valdkonnata": ilma,
    }


# Arendaja töövahendid IT-kuulutustes (seire, Arendajate tööriistade leht, E1, Kadri 28.11.2026).
# Mõõdab, mida Eesti tööandjad kuulutuses nimetavad, mitte seda, mida arendajad kasutavad. Ainult arvud.
TOOVAHENDID = [
    ("VS Code", re.compile(r"\bvs ?code\b|visual studio code", re.I)),
    ("Visual Studio", re.compile(r"visual studio(?! ?code)", re.I)),
    ("JetBrainsi IDE-d", re.compile(r"intellij|jetbrains|pycharm|webstorm|phpstorm|\bgoland\b|\bdatagrip\b", re.I)),
    ("Vim/Neovim", re.compile(r"\bn?vim\b|neovim", re.I)),
    ("Eclipse", re.compile(r"\beclipse\b", re.I)),
    ("GitHub Copilot", re.compile(r"copilot", re.I)),
    ("Cursor", re.compile(r"\bcursor (ai|ide|editor)\b|\bcursor\b(?= *[,/)]| +(and|or|ja|või|ning)\b)|\bcursori(t|ga|s|st)\b", re.I)),
    ("Claude", re.compile(r"\bclaude\b", re.I)),
    ("ChatGPT/OpenAI", re.compile(r"chatgpt|openai|\bcodex(i|it|iga|is|ist)?\b(?! alimentarius)", re.I)),
    ("Gemini", re.compile(r"\bgemini\b", re.I)),
    ("AI-agendid", re.compile(r"\bai[- ]agent|\bagentic\b|coding agent|\bagentide?\b|\bagendipõhi|tehisaru ?agent", re.I)),
]
AI_TOOVAHENDID = {"GitHub Copilot", "Cursor", "Claude", "ChatGPT/OpenAI", "Gemini"}
# Seire saidi lõim 29.11.2026 (Kadri valis avalehe tehnilisele lugejale): mida kuulutus agentide ja LLM-süsteemide kohta küsib.
# Eraldi võti „susteemid“, et Arendajate tööriistade lehe tabel ei muutuks enne, kui Kadri uue avalehe kinnitab.
SUSTEEMID = [
    ("LLM", re.compile(r"\bllms?\b|large language model|suure?d? keelemudel", re.I)),
    ("RAG", re.compile(r"\brag\b|retrieval[- ]augmented", re.I)),
    ("MCP", re.compile(r"\bmcp\b|model context protocol", re.I)),
    ("evals", re.compile(r"\bevals?\b|\beval sets?\b|llm[- ]judges?|llm evaluation", re.I)),
    ("vektorotsing", re.compile(r"vector (db|database|store|search)|pgvector|pinecone|weaviate|qdrant", re.I)),
    # 23.12.2026 kontrollija: „fine-tune campaign elements“ (Sisu Tech) oli valepositiivne; nüüd ainult mudeli või LLM-i lähedal.
    ("fine-tuning", re.compile(r"fine[- ]?tun\w*[^.\n]{0,40}\b(llms?|models?|mudel\w*|gpt\w*|bert|transformers?|weights|embeddings?)\b|\b(llms?|models?|mudel\w*|gpt\w*|bert|transformers?)\b[^.\n]{0,40}fine[- ]?tun|\blora\b|\bpeft\b|\bsft\b", re.I)),
]
IT_ID = 10  # CV.ee INFORMATION_TECHNOLOGY (valdkonnad.KAT_ID)
LOETAV_TEKST = 200  # märki; lühem tekst on enamasti ainult pealkiri või viide pildile
TK_VAHENDAJA = "Töötukassa vahendatud pakkumised"  # CV.ee ei nimeta neis tööandjat


def _loetav(v):
    """Kas kuulutuse tekst on otsingus olemas. Pildina kuulutusest märksõnu ei leia, seega ei saa see olla jagajas."""
    return len(v.get("positionContent") or "") >= LOETAV_TEKST


def it_toovahendid(koik, kuupaev, vana_ajalugu=()):
    """IT-valdkonna kuulutused, mille tekst nimetab töövahendit. Kuulutusi ja tööandjaid eraldi, sest ühe firma
    ühine lause (nt Bolt) võib olla kümnes kuulutuses."""
    it = [v for v in koik if IT_ID in (v.get("categories") or [])]
    vahendid = []
    for nimi, rx in TOOVAHENDID:
        leitud = [v for v in it if rx.search((v.get("positionTitle") or "") + " " + (v.get("positionContent") or ""))]
        vahendid.append({"nimi": nimi, "kuulutusi": len(leitud),
                         "tooandjaid": len({(v.get("employerName") or "").strip() for v in leitud} - {"", TK_VAHENDAJA})})
    # Nimega tööandjad: Töötukassa vahendatud kuulutustes CV.ee tööandjat ei nimeta (30.11.2026, varem loeti need üheks tööandjaks)
    firmad = lambda vv: len({(v.get("employerName") or "").strip() for v in vv} - {"", TK_VAHENDAJA})  # noqa: E731
    ai_nimed = [rx for nimi, rx in TOOVAHENDID if nimi in AI_TOOVAHENDID]
    tekst = lambda v: (v.get("positionTitle") or "") + " " + (v.get("positionContent") or "")  # noqa: E731
    # Ühtlustatud 13.12.2026 (Kadri „jah“): varem loeti siin ainult rühmi ai_amet ja ai_oskus, nii et andmeameti
    # kuulutus, mille tekst nimetab tehisaru, jäi välja (11.12: 60 vs oskuste real 75 / 108). Nüüd sama reegel mis
    # oskuste real: tehisaru on pealkirjas või tekstis, tausta fraase arvestamata.
    ai_mainib = [v for v in it if _nimetab(v, "Tehisaru", None)]
    ai_nimega = [v for v in it if any(rx.search(tekst(v)) for rx in ai_nimed)]
    osa = lambda vv: {"kuulutusi": len(vv), "tooandjaid": firmad(vv)}  # noqa: E731
    kokkuvote = {"ai_mainib": osa(ai_mainib), "ai_toovahend_nimega": osa(ai_nimega),
                 # samad arvud ainult loetava tekstiga kuulutustest: lugeja ja jagaja samast hulgast
                 "ai_mainib_loetav": osa([v for v in ai_mainib if _loetav(v)]),
                 "ai_toovahend_nimega_loetav": osa([v for v in ai_nimega if _loetav(v)])}
    ajalugu = [a for a in vana_ajalugu if a.get("kuupaev") != kuupaev]
    ajalugu.append({"kuupaev": kuupaev, "ai_reegel": AI_REEGEL, "it_kuulutusi": len(it), "it_tooandjaid": firmad(it),
                    "ai_mainib_tooandjaid": kokkuvote["ai_mainib"]["tooandjaid"],
                    "ai_nimega_tooandjaid": kokkuvote["ai_toovahend_nimega"]["tooandjaid"],
                    **{x["nimi"]: x["kuulutusi"] for x in vahendid}})
    # Kuulutuste loend (29.11.2026): IT-kuulutused, mis nimetavad tööriista, agente või LLM-süsteemi; ainult avalik info
    margid_rx = [(n, rx) for n, rx in TOOVAHENDID if n in AI_TOOVAHENDID or n == "AI-agendid"] + SUSTEEMID
    kuulutused = []
    for v in it:
        m = [n for n, rx in margid_rx if rx.search(tekst(v))]
        if m:
            palk = ({"alates": v.get("salaryFrom"), "kuni": v.get("salaryTo"), "tunnitasu": bool(v.get("hourlySalary"))}
                    if v.get("salaryFrom") else None)
            kuulutused.append({"id": v["id"], "tooandja": (v.get("employerName") or "").strip(),
                               "pealkiri": (v.get("positionTitle") or "").strip(), "avaldatud": (v.get("publishDate") or "")[:10],
                               "url": f"https://www.cv.ee/et/vacancy/{v['id']}", "margid": m, "palk": palk,
                               "loetav": _loetav(v)})
    kuulutused.sort(key=lambda r: (r["avaldatud"], r["id"]), reverse=True)
    susteemid = []
    for nimi, rx in SUSTEEMID:
        leitud = [v for v in it if rx.search(tekst(v))]
        susteemid.append({"nimi": nimi, "kuulutusi": len(leitud), "tooandjaid": firmad(leitud)})
    palgaga = sum(1 for v in it if v.get("salaryFrom"))
    return {
        "kuulutused": kuulutused, "susteemid": susteemid, "it_palgaga": palgaga,
        "kuupaev": kuupaev, "it_kuulutusi": len(it),
        "it_tooandjaid": firmad(it),
        # Jagaja osakaalule: ainult kuulutused, mille teksti saab lugeda (seire saidi lõim 30.11.2026)
        "it_loetavaid": sum(1 for v in it if _loetav(v)),
        "it_loetavate_tooandjaid": firmad([v for v in it if _loetav(v)]),
        **kokkuvote, "ai_reegel": AI_REEGEL, "vahendid": vahendid, "ajalugu": ajalugu[-400:],
        "markus": "CV.ee valdkond Infotehnoloogia. Loetakse pealkirja ja kuulutuse teksti märksõnu; käsitsi ei "
                  "kontrollitud. Näitab, mida tööandjad kuulutuses nimetavad, mitte mida arendajad kasutavad. "
                  "Tööandjate arv on nimega tööandjad (Töötukassa vahendatud kuulutustes tööandjat ei nimetata). "
                  "Osakaalu jagajaks sobib it_loetavaid või it_loetavate_tooandjaid: osa kuulutusi on pildina.",
    }


# Oskused kuulutustes (seire saidi lõim 30.11.2026, Kadri: „mida õppida“). Loeb, mitu kuulutust nimetab oskust või
# tööriista. Nimestik on käsitsi koostatud ja märksõnapõhine; ainult arvud, kuulutuse teksti ei salvestata.
# Jagaja on loetava tekstiga kuulutused: osa kuulutusi on pildina ja otsing nende teksti ei anna.
VALDKONNA_MIINIMUM = 25  # väiksema loetavate kuulutuste arvuga valdkonda eraldi ei näidata
OSKUSED = [
    ("Excel", "andmed", re.compile(r"\b(Excel|EXCEL)(i|is|it|iga|ile|ist)?\b")),
    ("SQL", "andmed", re.compile(r"\bsql\b|postgres|mysql", re.I)),
    ("Python", "andmed", re.compile(r"\bpython", re.I)),
    ("Power BI", "andmed", re.compile(r"power ?bi\b", re.I)),
    ("Tableau", "andmed", re.compile(r"\btableau\b", re.I)),
    ("Andmeanalüüs", "andmed", re.compile(r"andmeanalüü|andmete analüü|data analy[sz]", re.I)),
    ("Tehisaru", "tehisaru", None),  # sama reegel mis rühmadel: AI_LYH ja AI_SONA
    ("Java", "programmeerimine", re.compile(r"\bjava\b", re.I)),
    ("JavaScript/TypeScript", "programmeerimine", re.compile(r"javascript|typescript|\breact\b|node\.?js|\bvue\b|angular", re.I)),
    ("C#/.NET", "programmeerimine", re.compile(r"c#|\.net\b|dotnet", re.I)),
    ("C++", "programmeerimine", re.compile(r"c\+\+", re.I)),
    ("PHP", "programmeerimine", re.compile(r"\bphp\b", re.I)),
    ("Pilveteenused (AWS, Azure, GCP)", "programmeerimine", re.compile(r"\baws\b|\bazure\b|\bgcp\b|google cloud", re.I)),
    ("Docker/Kubernetes", "programmeerimine", re.compile(r"docker|kubernetes|\bk8s\b", re.I)),
    ("Git", "programmeerimine", re.compile(r"\bgit\b|github|gitlab", re.I)),
    ("Linux", "programmeerimine", re.compile(r"\blinux", re.I)),
    ("Projektijuhtimine", "töökorraldus", re.compile(r"projektijuh|project manage", re.I)),
    ("Agile/Scrum", "töökorraldus", re.compile(r"\bagile\b|\bscrum\b|agiil", re.I)),
    ("Jira", "töökorraldus", re.compile(r"\bjira\b", re.I)),
    ("Automatiseerimine", "töökorraldus", re.compile(r"automatiseeri|\bautomation\b|\bRPA\b|power automate", re.I)),
    ("SAP", "äritarkvara", re.compile(r"\bSAP\b")),
    ("Raamatupidamistarkvara", "äritarkvara", re.compile(r"\bMerit\b|[Dd]irecto\b|[Bb]usiness [Cc]entral|[Dd]ynamics (NAV|365)|[Nn]avision")),
    ("CRM", "äritarkvara", re.compile(r"\bcrm\b|salesforce|hubspot", re.I)),
    ("ERP", "äritarkvara", re.compile(r"\bERP\b")),
    ("MS Office", "äritarkvara", re.compile(r"\bms[- ]?office|microsoft office|office ?365|microsoft 365|\bm365\b|kontoritarkvara", re.I)),
    ("Figma", "disain ja turundus", re.compile(r"\bfigma\b", re.I)),
    ("Adobe", "disain ja turundus", re.compile(r"\badobe\b|photoshop|illustrator|indesign", re.I)),
    ("Canva", "disain ja turundus", re.compile(r"\bcanva\b", re.I)),
    ("Turundustööriistad (Google Ads, Analytics, SEO)", "disain ja turundus", re.compile(r"google ads|google analytics|\bga4\b|\bseo\b|meta ads|facebook ads", re.I)),
    ("CAD", "tehnika", re.compile(r"autocad|solidworks|\bcad\b|revit|archicad", re.I)),
    # Keevitust ei loeta (Kadri 11.12.2026: füüsiline töö, „see tuleb maha võtta“). Ülejäänud ridade arvud ei muutu.
    # Keeled ja juhiluba ei ole nimestikus (Kadri 2.12.2026: „Eemalda igalt poolt keelele ja juhilubadele viitavad
    # andmed, need on täiesti ebarelevantsed“). Ülejäänud ridade arvud ei muutu, seega nimestiku versioon jääb samaks.
    # Üldoskused (Kadri 1.12.2026 kaardil „Lisa kõik leitud“): eraldi rühm, sest need on peaaegu igas valdkonnas ega
    # ole tööriist. Sait näitab neid eraldi, mitte oskuste ja tööriistade järjestuses.
    ("Suhtlemisoskus", "üldoskused", re.compile(r"suhtlemisosk|suhtlusosk|suhtleja|communication skills|communicator", re.I)),
    ("Meeskonnatöö", "üldoskused", re.compile(r"meeskonnatöö|meeskonnamängija|team ?work|team ?player", re.I)),
    ("Klienditeenindus", "üldoskused", re.compile(r"klienditeenind|customer service", re.I)),
    ("Arvutioskus", "üldoskused", re.compile(r"arvutiosk|arvuti ?kasutamise|arvutikasutus|computer skills|computer literacy", re.I)),
    ("Analüüsioskus", "üldoskused", re.compile(r"analüüsiosk|analüüsivõime|analüütili(ne|st|se) mõtlemi|analytical (skills|thinking|mindset)", re.I)),
]


def _kuulutuse_tekst(v):
    return (v.get("positionTitle") or "") + " " + (v.get("positionContent") or "")


def _nimetab(v, nimi, rx):
    if rx is None:
        t = _ilma_taustata(_kuulutuse_tekst(v))
        return bool(AI_LYH.search(t) or AI_SONA.search(t))
    return bool(rx.search(_kuulutuse_tekst(v)))


def _tooandjad(vv):
    """Nimega tööandjate arv. Töötukassa vahendatud kuulutustes CV.ee tööandjat ei nimeta, need jäävad välja."""
    return len({(v.get("employerName") or "").strip() for v in vv} - {"", TK_VAHENDAJA})


# Nimestiku versioon läheb iga päeva reale kaasa: kui märksõnad muutuvad, ei ole arvud eelmise versiooniga võrreldavad.
# 1 (võtit pole) = esimene nimestik 1.12.2026; 2 = üldoskused ja neli uut oskust (Kadri 1.12.2026). Keeled ja juhiluba
# võeti 2.12.2026 välja; see ei muuda teiste ridade arve, seega versioon jääb 2. 3 = tehisaru rida ei loe tausta
# fraase (AI_TAUST, Kadri 3.12.2026), tehisaru arv ei ole versiooniga 2 võrreldav.
NIMESTIK = 3
EEMALDATUD = ("Eesti keel", "Inglise keel", "Vene keel", "Soome keel", "Juhiluba", "Keevitus")


def _oskuste_read(vv):
    read = []
    for nimi, ruhm_, rx in OSKUSED:
        leitud = [v for v in vv if _nimetab(v, nimi, rx)]
        read.append({"nimi": nimi, "ruhm": ruhm_, "kuulutusi": len(leitud), "tooandjaid": _tooandjad(leitud)})
    return read


def oskused(koik, kaart, kuupaev, vana_ajalugu=()):
    """Mitu loetava tekstiga kuulutust nimetab oskust: kokku ja valdkonniti. Mitme valdkonnaga kuulutus on iga
    valdkonna all. Üks kuulutus võib nimetada mitut oskust, seega ridu ei liideta."""
    loetav = [v for v in koik if _loetav(v)]
    kokku = _oskuste_read(loetav)
    valdkonniti = []
    if kaart is not None:
        nimed = Counter(n for v in koik for n in valdkonna_nimed(v, kaart))
        for n, a in nimed.most_common():
            vv = [v for v in loetav if n in valdkonna_nimed(v, kaart)]
            if len(vv) < VALDKONNA_MIINIMUM:
                continue
            valdkonniti.append({"nimi": n, "kuulutusi": a, "loetavaid": len(vv), "tooandjaid": _tooandjad(vv),
                                "oskused": [r for r in _oskuste_read(vv) if r["kuulutusi"]]})
    # Varasemate päevade keelte ja juhiloa arvud võetakse ka ajaloost välja (Kadri 2.12.2026).
    ajalugu = [{k: v for k, v in a.items() if k not in EEMALDATUD} for a in vana_ajalugu if a.get("kuupaev") != kuupaev]
    ajalugu.append({"kuupaev": kuupaev, "nimestik": NIMESTIK, "kuulutusi": len(koik), "loetavaid": len(loetav),
                    **{r["nimi"]: r["kuulutusi"] for r in kokku}})
    return {
        "kuupaev": kuupaev, "nimestik": NIMESTIK, "kuulutusi": len(koik), "loetavaid": len(loetav),
        "tooandjaid": _tooandjad(loetav),
        "loetav_tahendab": f"kuulutuse tekst otsingus on vähemalt {LOETAV_TEKST} märki; ülejäänud on enamasti pildina",
        "valdkonna_miinimum": VALDKONNA_MIINIMUM,
        "oskused": kokku, "valdkonniti": valdkonniti, "ajalugu": ajalugu[-400:],
        "markus": "Märksõnapõhine loendus pealkirjast ja kuulutuse tekstist, käsitsi kontrollimata. Nimestik on seire "
                  "koostatud ega ole täielik: oskus, mida nimestikus pole, jääb lugemata. Tööandjate arv on nimega "
                  "tööandjad; Töötukassa vahendatud kuulutustes CV.ee tööandjat ei nimeta. Rühm „üldoskused“ (suhtlemisoskus, meeskonnatöö jt) on eraldi: "
                  "see on sageli töö kirjeldus, mitte nõue.",
    }


KUULUTUSTE_VEERUD = ("kuulutus", "avaldatud", "loetav", "valdkonnad", "oskused", "susteemid")


def kuulutuste_tabel(koik, kaart):
    """Üks rida iga loetud kuulutuse kohta: link (CV.ee ID), avaldamise päev, kas teksti sai lugeda, CV.ee valdkonnad,
    leitud oskused (ainult loetava tekstiga kuulutused, nagu loenduses) ja IT-kuulutuses nimetatud tehisarusüsteemid.
    Ridadest saab kokku samad arvud mis võtmetes „oskused“ ja „it_toovahendid.susteemid“."""
    read = []
    for v in sorted(koik, key=lambda v: v["id"]):
        loetav, it = _loetav(v), IT_ID in (v.get("categories") or [])
        read.append({
            "kuulutus": f"https://www.cv.ee/et/vacancy/{v['id']}", "avaldatud": (v.get("publishDate") or "")[:10],
            "loetav": "jah" if loetav else "ei",
            "valdkonnad": "; ".join(valdkonna_nimed(v, kaart)) if kaart is not None else "",
            "oskused": "; ".join(n for n, _, rx in OSKUSED if _nimetab(v, n, rx)) if loetav else "",
            "susteemid": "; ".join(n for n, rx in SUSTEEMID if rx.search(_kuulutuse_tekst(v))) if it else "",
        })
    return read


def salvesta_kuulutused(koik, kaart, fail=None):
    read = kuulutuste_tabel(koik, kaart)
    with open(fail or KUULUTUSED, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, KUULUTUSTE_VEERUD, lineterminator="\n")
        w.writeheader()
        w.writerows(read)
    return len(read)


# Maailma tööriistade pingerea nimed Eesti kuulutustes (Kadri 1.12.2026 21:44 „jah“: seire oskuste katselehe paneel F,
# rühmad ja nimed Stack Overflow Developer Survey 2026 järgi; lisaks vektorandmebaasid, mida see küsitlus ei küsinud).
# Loeb kõiki loetava tekstiga kuulutusi (mitte ainult IT), sest automatiseerimise ja no-code tööriistu küsitakse ka
# turunduses ja kontoritöös. Tööriista nimi on kuulutuses harv, seega peetakse ka kogunevat tööandjate nimekirja:
# tööandja ja kuupäev, millal ta tööriista esimest korda nimetas (ainult avalik info).
MAAILMA_NIMESTIK = 1  # 1 = esimene nimekiri 2.12.2026
I = re.I
MAAILMA_TOORIISTAD = [
    ("Mudelipakkujad", [
        ("Anthropic (Claude)", re.compile(r"\bclaude\b|\banthropic\b", I)),
        ("OpenAI (ChatGPT)", re.compile(r"chatgpt|\bopenai\b|\bgpt-?(3|4|5|4o)\b", I)),
        ("Google (Gemini)", re.compile(r"\bgemini\b|vertex ai", I)),
        ("DeepSeek", re.compile(r"\bdeepseek\b", I)),
        ("Mistral", re.compile(r"\bmistral\b", I)),
        ("Meta (Llama)", re.compile(r"\bllama ?[234]?\b(?!\s*index)", I)),
        ("Qwen", re.compile(r"\bqwen\b", I))]),
    ("Koodiagendid", [
        ("Claude Code", re.compile(r"claude code", I)),
        ("GitHub Copilot", re.compile(r"github copilot", I)),
        ("OpenAI Codex", re.compile(r"\bcodex(i|it|iga|is|ist)?\b(?! alimentarius)", I)),  # Codex Alimentarius on toiduohutuse standard
        ("Cursor", re.compile(r"\bcursor (ai|ide|editor)\b|\bcursor\b(?= *[,/)]| +(and|or|ja|või|ning)\b)|\bcursori(t|ga|s|st)\b", I)),
        ("Windsurf", re.compile(r"\bwindsurf (ide|editor)\b|\bwindsurf\b(?= *[,/)])", I)),
        ("Google Antigravity", re.compile(r"\bantigravity\b", I))]),
    ("Agendiraamistikud", [
        ("LangChain", re.compile(r"\blangchain\b", I)),
        ("LangGraph", re.compile(r"\blanggraph\b", I)),
        ("LlamaIndex", re.compile(r"\bllama ?index\b", I)),
        ("OpenAI Agents SDK", re.compile(r"agents sdk", I)),
        ("Google ADK", re.compile(r"google adk|agent development kit", I)),
        ("CrewAI", re.compile(r"\bcrew ?ai\b", I)),
        ("AutoGen", re.compile(r"\bautogen\b", I)),
        ("Semantic Kernel", re.compile(r"semantic kernel", I)),
        ("Pydantic AI", re.compile(r"pydantic ?ai\b", I)),
        ("DSPy", re.compile(r"\bdspy\b", I)),
        ("Vercel AI SDK", re.compile(r"vercel ai sdk", I))]),
    ("Töövoogude automatiseerimine", [
        ("Make", re.compile(r"\bmake\.com\b|\bMake \(Integromat\)|integromat", I)),
        ("n8n", re.compile(r"\bn8n\b", I)),
        ("Zapier", re.compile(r"\bzapier\b", I)),
        ("Power Automate", re.compile(r"power automate", I)),
        ("Temporal", re.compile(r"temporal\.io|temporal workflow", I))]),
    ("Jälgimine ja hindamine", [
        ("Sentry", re.compile(r"\bsentry\b", I)),
        ("LangSmith", re.compile(r"\blangsmith\b", I)),
        ("MLflow", re.compile(r"\bmlflow\b", I)),
        ("Langfuse", re.compile(r"\blangfuse\b", I)),
        ("Datadog", re.compile(r"\bdatadog\b", I)),
        ("Weights & Biases", re.compile(r"weights ?(&|and) ?biases|\bwandb\b", I)),
        ("Promptfoo", re.compile(r"\bpromptfoo\b", I)),
        ("Ragas", re.compile(r"\bragas\b", I))]),
    ("No-code ja AI-ehitajad", [
        ("Lovable", re.compile(r"lovable\.(dev|app)|(?<![.!?] )(?<!^)\bLovable\b(?! (team|people|colleagues|kollektiiv))")),
        ("Replit", re.compile(r"\breplit\b", I)),
        ("v0", re.compile(r"\bv0\.dev\b|\bv0\b(?= by vercel)", I)),
        ("Bolt.new", re.compile(r"\bbolt\.new\b", I)),
        ("Base44", re.compile(r"\bbase44\b", I)),
        ("Langflow", re.compile(r"\blangflow\b", I)),
        ("Flowise", re.compile(r"\bflowise\b", I))]),
    ("Agendi mälu", [
        ("Mem0", re.compile(r"\bmem0\b", I)),
        ("Letta", re.compile(r"\bletta\b", I)),
        ("LangMem", re.compile(r"\blangmem\b", I))]),
    ("Vektorandmebaasid", [
        ("pgvector", re.compile(r"\bpgvector\b", I)),
        ("Pinecone", re.compile(r"\bpinecone\b", I)),
        ("Qdrant", re.compile(r"\bqdrant\b", I)),
        ("Weaviate", re.compile(r"\bweaviate\b", I)),
        ("Milvus", re.compile(r"\bmilvus\b", I)),
        ("Chroma", re.compile(r"\bchroma ?db\b|\bchroma\b(?= *[,/)])", I)),
        ("FAISS", re.compile(r"\bfaiss\b", I))]),
]


def maailma_tooriistad(koik, kuupaev, vana=None):
    """Mitu tööandjat nimetab paneeli F tööriista: täna ja kokku alates loenduse algusest. Ainult loetava tekstiga
    kuulutused; tööandja on nimega tööandja (Töötukassa vahendatud kuulutustes tööandjat ei nimetata)."""
    vana = vana or {}
    if vana.get("nimestik") != MAAILMA_NIMESTIK:
        vana = {}  # nimekiri muutus: kogunenud arvud pole võrreldavad, alustatakse uuesti
    nahtud = {k: dict(v) for k, v in (vana.get("nahtud") or {}).items()}
    loetav = [v for v in koik if _loetav(v)]
    it = [v for v in loetav if IT_ID in (v.get("categories") or [])]
    ryhmad, paev = [], {}
    for ryhm, nimed in MAAILMA_TOORIISTAD:
        read = []
        for nimi, rx in nimed:
            leitud = [v for v in loetav if rx.search(_kuulutuse_tekst(v))]
            firmad = {(v.get("employerName") or "").strip() for v in leitud} - {"", TK_VAHENDAJA}
            n = nahtud.setdefault(nimi, {})
            for fi in firmad:
                n.setdefault(fi, kuupaev)
            read.append({"nimi": nimi, "kuulutusi": len(leitud), "tooandjaid": len(firmad),
                         "it_tooandjaid": _tooandjad([v for v in leitud if v in it]),
                         "tooandjaid_kokku": len(n)})
            paev[nimi] = len(firmad)
        ryhmad.append({"ryhm": ryhm, "tooriistad": read})
    ajalugu = [a for a in vana.get("ajalugu", []) if a.get("kuupaev") != kuupaev]
    ajalugu.append({"kuupaev": kuupaev, "loetavaid": len(loetav), "tooandjaid": paev})
    return {
        "nimestik": MAAILMA_NIMESTIK, "kuupaev": kuupaev,
        "algus": vana.get("algus") or kuupaev,
        "loetavaid": len(loetav), "loetavate_tooandjaid": _tooandjad(loetav),
        "it_loetavaid": len(it), "it_loetavate_tooandjaid": _tooandjad(it),
        "ryhmad": ryhmad, "nahtud": {k: dict(sorted(v.items())) for k, v in sorted(nahtud.items())},
        "ajalugu": ajalugu[-400:],
        "markus": "Rühmad ja nimed: Stack Overflow Developer Survey 2026 (seire oskuste katselehe paneel F) ning "
                  "vektorandmebaasid. Loetakse kõiki loetava tekstiga CV.ee kuulutusi märksõnade järgi; käsitsi ei "
                  "kontrollitud. Näitab, mida tööandjad kuulutuses nimetavad, mitte mida arendajad kasutavad. "
                  "tooandjaid_kokku = nimega tööandjad, kes on tööriista nimetanud loenduse algusest saadik.",
    }


def salvesta_pealkirjad(koik, kaart, tana, fail=None):
    """Kõigi kuulutuste pealkirjad PEALKIRJADE_PAEVI päeva jooksul alates esimesest käivitusest. Pärast seda jääb fail
    puutumata, et proov ei kasvaks märkamatult püsivaks kogumiseks. Tagastab salvestatud pealkirjade arvu või None."""
    fail = fail or PEALKIRJAD
    vana = json.load(open(fail, encoding="utf-8")) if fail.exists() else {}
    algus = date.fromisoformat(vana.get("algus") or tana.isoformat())
    lopp = algus + timedelta(days=PEALKIRJADE_PAEVI - 1)
    if tana > lopp:
        return None
    read = vana.get("pealkirjad", {})
    for v in koik:
        i = str(v["id"])
        if i not in read and (v.get("positionTitle") or "").strip():
            read[i] = {"pealkiri": v["positionTitle"].strip(), "nahtud": tana.isoformat(),
                       "valdkonnad": valdkonna_nimed(v, kaart) if kaart is not None else []}
    out = {"kirjeldus": "CV.ee kuulutuste pealkirjad ametirühmaga sidumise prooviks (Kadri otsus O3, 15.12.2026). "
                        "Ainult pealkiri, CV.ee valdkond ja päev, millal kuulutus esimest korda nähti; tööandjat ja teksti ei salvestata.",
           "algus": algus.isoformat(), "lopp": lopp.isoformat(), "uuendatud": tana.isoformat(), "arv": len(read),
           "pealkirjad": read}
    fail.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(read)


def main(failid):
    koik, kokku = loe(failid)
    vana = json.load(open(VALJUND, encoding="utf-8")) if VALJUND.exists() else {}
    nahtud = set(vana.get("nahtud_id", []))
    tana = datetime.now(timezone(timedelta(hours=2))).date()
    nadal = (tana - timedelta(days=7)).isoformat()

    try:
        kaart = _valdkonnad()
    except Exception as e:  # noqa: BLE001
        print(f"AI_TOOD: valdkondade kaarti ei saanud laadida ({e}); valdkonnad jäävad välja")
        kaart = None
    uld = firma_uldnouded(koik)
    uld_id = {}
    for (firma, k), ids in uld.items():
        for i in ids:
            uld_id.setdefault(i, set()).add(k)
    read = []
    for v in koik:
        g = ruhm(v)
        if not g:
            continue
        if g == "ai_oskus" and uld_id.get(v["id"]) == katked(v.get("positionContent") or ""):
            g = "ai_firma_noue"
        avaldatud = (v.get("publishDate") or "")[:10]
        uus = (v["id"] not in nahtud) if nahtud else (avaldatud >= nadal)
        read.append({
            "id": v["id"], "ruhm": g, "pealkiri": (v.get("positionTitle") or "").strip(),
            "tooandja": (v.get("employerName") or "").strip(),
            "maakond": MAAKOND.get(v.get("countyId"), "välismaa" if v.get("countryId") not in (1, None) else "Eesti (täpsustamata)"),
            "kaugtoo": v.get("remoteWorkType"), "avaldatud": avaldatud,
            "url": f"https://www.cv.ee/et/vacancy/{v['id']}", "uus": uus,
        })
        if kaart is not None:
            read[-1]["valdkonnad"] = valdkonna_nimed(v, kaart)
    read.sort(key=lambda r: (r["ruhm"], r["avaldatud"]), reverse=True)

    loetav_id = {v["id"] for v in koik if _loetav(v)}

    def koond(g):
        rr = [r for r in read if r["ruhm"] == g]
        return {
            "arv": len(rr), "uusi": sum(r["uus"] for r in rr),
            "tekstiga": sum(r["id"] in loetav_id for r in rr),  # lugeja osakaalule, mille jagaja on tekstiga_kokku
            "tooandjad": [{"nimi": n, "arv": a} for n, a in Counter(r["tooandja"] for r in rr).most_common(15)],
            "maakonnad": [{"nimi": n, "arv": a} for n, a in Counter(r["maakond"] for r in rr).most_common()],
        }

    ajalugu = [a for a in vana.get("ajalugu", []) if a["kuupaev"] != tana.isoformat()]
    ajalugu.append({"kuupaev": tana.isoformat(), "kuulutusi_kokku": len(koik),
                    "ai_amet": sum(r["ruhm"] == "ai_amet" for r in read),
                    "andmeamet": sum(r["ruhm"] == "andmeamet" for r in read),
                    "ai_oskus": sum(r["ruhm"] == "ai_oskus" for r in read),
                    "ai_firma_noue": sum(r["ruhm"] == "ai_firma_noue" for r in read)})
    out = {
        "kirjeldus": "Tehisaru- ja andmetööde kuulutused CV.ee-s. Kolm rühma: ai_amet = pealkirjas on tehisaru "
                     "(AI, ML, LLM, tehisintellekt, masinõpe, andmeteadlane jne); andmeamet = pealkirjas on andmed, "
                     "data, BI, analytics, statistik või andmebaas; ai_oskus = muu amet, mille kuulutuse tekst mainib "
                     "tehisaru või tehisaru tööriistu; ai_firma_noue = muu amet, kus tehisaru on ainult tööandja ühises "
                     "lauses (sama lõik vähemalt kolmes selle firma kuulutuses, nt firma üldnõue). Rühmad ei kattu. Märksõnapõhine liigitus, mitte käsitsi kontrollitud.",
        "allikas": "CV.ee avalik otsing (https://www.cv.ee/et/search), kõik kuulutused",
        "uuendatud": datetime.now(timezone(timedelta(hours=2))).isoformat(timespec="minutes"),
        "kuulutusi_kokku": len(koik), "portaali_kokku": kokku,
        "uus_tahendab": "kuulutus, mida eelmisel kontrollil polnud" if nahtud else "avaldatud viimase 7 päeva jooksul (esimene kontroll)",
        "ruhmad": {g: koond(g) for g in ("ai_amet", "andmeamet", "ai_oskus", "ai_firma_noue")},
        "kuulutused": read,
        "ajalugu": ajalugu,
        "nahtud_id": sorted(nahtud | {r["id"] for r in read}),
        **(valdkondade_koond(koik, read, kaart, tana.isoformat()) if kaart is not None else {}),
        "it_toovahendid": it_toovahendid(koik, tana.isoformat(), vana.get("it_toovahendid", {}).get("ajalugu", [])),
        "tekstiga_kokku": sum(1 for v in koik if _loetav(v)),
        "piirangud": "Ainult üks portaal (CV.ee); CV Keskuse otsing ei andnud automaatsel lugemisel tulemusi ja "
                     "Töötukassa robots.txt keelab otsingulehed. Sama ametikoht võib olla mitmes portaalis. "
                     "Pealkiri „analüütik“ ilma andmesõnata ei lähe andmeametite alla (äri-, finants- ja turbeanalüütikud).",
    }
    try:
        out["oskused"] = oskused(koik, kaart, tana.isoformat(), vana.get("oskused", {}).get("ajalugu", []))
    except Exception as e:  # noqa: BLE001
        print(f"AI_TOOD: oskuste loendus ebaõnnestus ({e}); võti oskused jääb välja")
    try:
        out["maailma_tooriistad"] = maailma_tooriistad(koik, tana.isoformat(), vana.get("maailma_tooriistad"))
    except Exception as e:  # noqa: BLE001
        print(f"AI_TOOD: maailma tööriistade loendus ebaõnnestus ({e}); võti maailma_tooriistad jääb välja")
    VALJUND.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        print(f"AI_TOOD: kuulutuste loend {salvesta_kuulutused(koik, kaart)} rida")
    except Exception as e:  # noqa: BLE001
        KUULUTUSED.unlink(missing_ok=True)  # eelmise päeva loend ei tohi jääda uute arvude kõrvale
        print(f"AI_TOOD: kuulutuste loendi salvestamine ebaõnnestus ({e})")
    try:
        n = salvesta_pealkirjad(koik, kaart, tana)
        print(f"AI_TOOD: pealkirjade proov {'lõppenud' if n is None else f'{n} pealkirja'}")
    except Exception as e:  # noqa: BLE001
        print(f"AI_TOOD: pealkirjade salvestamine ebaõnnestus ({e})")
    print(len(koik), kokku, {g: out["ruhmad"][g]["arv"] for g in out["ruhmad"]})


if __name__ == "__main__":
    main(sys.argv[1:])
    # Valdkondade jaotus toopakkumised.json-i (Kadri 11.11): samadest failidest, vea korral jätkub.
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("valdkonnad", Path(__file__).with_name("valdkonnad.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        m.main(sys.argv[1:])
    except Exception as e:  # noqa: BLE001
        print(f"VALDKONNAD: viga {e}")
