#!/usr/bin/env python3
"""Tööpakkumised valdkonna kaupa (Kadri 11.11.2026: linnad ja tööandjad valdkonna järgi filtreeritavad;
Töötukassa sama detailsusega kui CV.ee ja CV Keskus).

Sisend: samad TinyFish fetch_content tulemuse failid, mida loeb ai_tood.py (CV.ee avalik täisotsing).
Väljund: $UUDISED/toopakkumised.json
  - CV.ee kirjele väli "valdkonniti": 12 suuremat ametivaldkonda, igaühel arv, linnad (kuni 10),
    maakonnad ja tööandjad (kuni 12). Mitme valdkonnaga kuulutus läheb iga valdkonna alla.
  - Töötukassa kirjele ametivaldkond, asukoht_maakond, asukoht_linn ja valdkonniti nende kuulutuste
    kohta, mida CV.ee näitab tööandjana „Töötukassa vahendatud pakkumised“. Tööandja nime need
    kuulutused CV.ee-s ei näita, seega top_tooandjad jääb „puudub“.

Kasutus: python3 valdkonnad.py TULEMUSFAIL [TULEMUSFAIL ...]   (ai_tood.py kutsub selle ise välja)

Isikuandmeid ega kuulutuse teksti ei salvestata: ainult arvud valdkonna, asukoha ja tööandja kaupa.
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

UUDISED = Path(os.environ.get("UUDISED", os.path.join(os.environ.get("UUENDUS_ANDMED", "/mnt/project-files"), "tooelu-uudised")))
FAIL = UUDISED / "toopakkumised.json"
TK = "Töötukassa vahendatud pakkumised"

# CV.ee kuulutuse numbriline valdkond -> otsingu facet'i nimi. Kontrollitud 10.11.2026 arvude järgi
# (iga id arv = facet'i arv; viigid 1/13 ja 10/14 lahendatud pealkirjade järgi). Skript kontrollib
# vastavust igal käivitusel uuesti ja jätab valdkonniti kirjutamata, kui arvud ei klapi.
KAT_ID = {1: "ADMINISTRATION", 2: "ORGANISATION_MANAGEMENT", 3: "CONSTRUCTION_REAL_ESTATE", 4: "CULTURE_ENTERTAINMENT",
          5: "ELECTRONICS_TELECOM", 6: "ENERGETICS_ELECTRICITY", 7: "FINANCE_ACCOUNTING", 8: "HEALTH_SOCIAL_CARE",
          9: "PRODUCTION_MANUFACTURING", 10: "INFORMATION_TECHNOLOGY", 11: "MEDIA_PR", 12: "LAW_LEGAL",
          13: "MARKETING_ADVERTISING", 14: "TECHNICAL_ENGINEERING", 15: "SALES", 16: "AGRICULTURE_ENVIRONMENTAL",
          17: "SERVICE_INDUSTRY", 18: "STATE_PUBLIC_ADMIN", 19: "TOURISM_HOTELS_CATERING", 20: "TRADE",
          21: "EDUCATION_SCIENCE", 22: "LOGISTICS_TRANSPORT", 23: "BANKING_INSURANCE", 24: "HUMAN_RESOURCES",
          25: "SECURITY_RESCUE_DEFENCE", 26: "VOLUNTARY", 27: "FOREST_WOODCUTTING", 28: "PHARMACY", 29: "INTERNSHIP",
          30: "SEASONAL", 31: "THIRD_SECTOR_NGO", 32: "QUALITY_ASSURANCE", 33: "OTHER"}
# Facet'i nimi -> CV.ee eestikeelne nimi lehel https://www.cv.ee/et/categories (sama mis ametivaldkond-loendis).
KAT_NIMI = {"ADMINISTRATION": "Administratiivtöö", "STATE_PUBLIC_ADMIN": "Avalik sektor",
            "CONSTRUCTION_REAL_ESTATE": "Ehitus / kinnisvara", "ELECTRONICS_TELECOM": "Elektroonika / telekommunikatsioon",
            "ENERGETICS_ELECTRICITY": "Energeetika / elekter", "PHARMACY": "Farmaatsia",
            "FINANCE_ACCOUNTING": "Finants / raamatupidamine", "EDUCATION_SCIENCE": "Haridus / teadus",
            "INFORMATION_TECHNOLOGY": "Infotehnoloogia", "ORGANISATION_MANAGEMENT": "Juhtimine", "TRADE": "Kaubandus",
            "THIRD_SECTOR_NGO": "Kolmas sektor / MTÜ-d", "SECURITY_RESCUE_DEFENCE": "Korrakaitse / päästeteenistus / julgeolek",
            "CULTURE_ENTERTAINMENT": "Kultuur / kunst / meelelahutus / sport", "QUALITY_ASSURANCE": "Kvaliteedikontroll",
            "LOGISTICS_TRANSPORT": "Logistika / transport", "MEDIA_PR": "Meedia / avalikud suhted",
            "FOREST_WOODCUTTING": "Metsandus / puidutöötlemine", "SALES": "Müük", "LAW_LEGAL": "Õigusabi / juura",
            "BANKING_INSURANCE": "Pangandus / kindlustus", "HUMAN_RESOURCES": "Personalijuhtimine",
            "AGRICULTURE_ENVIRONMENTAL": "Põllumajandus / keskkonnakaitse", "INTERNSHIP": "Praktika",
            "SERVICE_INDUSTRY": "Teenindus", "TECHNICAL_ENGINEERING": "Tehnika",
            "HEALTH_SOCIAL_CARE": "Tervishoid ja sotsiaaltöö", "VOLUNTARY": "Töö vabatahtlikele",
            "SEASONAL": "Tööampsud / hooajaline", "PRODUCTION_MANUFACTURING": "Tootmine / töötlemine",
            "TOURISM_HOTELS_CATERING": "Turism / hotellindus / toitlustus", "MARKETING_ADVERTISING": "Turundus / reklaam",
            "OTHER": "Muu"}
MAAKOND = {67: "Harjumaa", 68: "Hiiumaa", 69: "Ida-Virumaa", 70: "Jõgevamaa", 71: "Järvamaa",
           72: "Läänemaa", 73: "Lääne-Virumaa", 74: "Põlvamaa", 75: "Pärnumaa", 76: "Raplamaa",
           77: "Saaremaa", 78: "Tartumaa", 79: "Valgamaa", 80: "Viljandimaa", 81: "Võrumaa"}
# Linnad, mida CV.ee nimetab lehel https://www.cv.ee/et/locations. Id kontrollitud 11.11.2026 linna
# otsingulehe kuulutuste järgi (Jõhvi, Kohtla-Järve, Tapa, Keila, Viimsi) või ainsa linnana oma maakonnas
# (Narva ja Rakvere jäävad oma maakonnas üle). Teised asulad ei ole linnade loendis (vt markus).
LINN = {312: "Tallinn", 314: "Tartu", 303: "Pärnu", 297: "Narva", 288: "Kohtla-Järve", 281: "Jõhvi",
        313: "Tapa", 305: "Rakvere", 290: "Kuressaare", 318: "Viljandi", 317: "Valga", 300: "Paide",
        320: "Võru", 279: "Haapsalu", 306: "Rapla", 284: "Keila", 913: "Viimsi"}
LINNA_MARKUS = ("Linnad on need, mida CV.ee nimetab linnadena; teiste asulate ja ainult maakonnaga "
                "kuulutused on ainult maakondades.")


def loe(failid):
    kuulutused, facet = {}, None
    for f in failid:
        d = json.load(open(f, encoding="utf-8"))
        for r in d.get("results", []):
            t = re.sub(r"\\([_*\[\]()#+\-.!`>~|{}])", r"\1", r["text"])
            j = json.loads(t)
            for v in j.get("vacancies", []):
                kuulutused[v["id"]] = v
            facet = facet or j.get("categories")
    return list(kuulutused.values()), facet or {}


def vastavus_ok(koik, facet):
    loend = Counter(k for v in koik for k in (v.get("categories") or []))
    vead = [(i, loend.get(i, 0), facet.get(n)) for i, n in KAT_ID.items()
            if facet.get(n) is not None and loend.get(i, 0) != facet.get(n)]
    tundmatu = sorted(set(loend) - set(KAT_ID))
    return not vead and not tundmatu, vead, tundmatu


def top(c, n):
    return [{"nimi": k, "arv": a} for k, a in c.most_common(n)]


def jaotus(kuulutused, tooandjad=True, n_valdkond=12):
    val = defaultdict(list)
    for v in kuulutused:
        for i in set(v.get("categories") or []):
            val[KAT_NIMI[KAT_ID[i]]].append(v)
    valdkonniti = []
    for nimi, vv in sorted(val.items(), key=lambda x: -len(x[1]))[:n_valdkond]:
        kirje = {"nimi": nimi, "arv": len(vv),
                 "linnad": top(Counter(LINN[v["townId"]] for v in vv if v.get("townId") in LINN), 10),
                 "maakonnad": top(Counter(MAAKOND[v["countyId"]] for v in vv if v.get("countyId") in MAAKOND), 15)}
        if tooandjad:
            kirje["tooandjad"] = top(Counter((v.get("employerName") or "").strip() for v in vv
                                             if v.get("employerName") and v["employerName"] != TK), 12)
        valdkonniti.append(kirje)
    return valdkonniti, val


def main(failid):
    koik, facet = loe(failid)
    ok, vead, tundmatu = vastavus_ok(koik, facet)
    if not ok:
        print(f"VALDKONNAD: valdkondade id-d ei klapi facet'iga, jätan kirjutamata. vead={vead} tundmatu={tundmatu}")
        return 1
    avaldatud = max((v.get("publishDate") or "")[:10] for v in koik)
    kuupaev = os.environ.get("VALDKONNAD_KUUPAEV") or datetime.now(timezone(timedelta(hours=2))).date().isoformat()
    d = json.load(open(FAIL, encoding="utf-8"))
    por = {p["portaal"]: p for p in d["portaalid"]}

    cv, _ = jaotus(koik)
    por["CV.ee"]["valdkonniti"] = cv
    por["CV.ee"]["valdkonniti_kuupaev"] = kuupaev
    por["CV.ee"]["valdkonniti_markus"] = ("Arvutatud CV.ee avaliku otsingu kõigist kuulutustest; mitme valdkonnaga "
                                         "kuulutus on iga valdkonna all. Tööandjates pole silti „" + TK + "“. " + LINNA_MARKUS)

    tk = [v for v in koik if v.get("employerName") == TK]
    tkp = por.get("Töötukassa")
    if tkp is not None and tk:
        tkv, val = jaotus(tk, tooandjad=False, n_valdkond=40)
        tkp["ametivaldkond"] = [{"nimi": k["nimi"], "arv": k["arv"]} for k in tkv]
        tkp["asukoht_maakond"] = top(Counter(MAAKOND[v["countyId"]] for v in tk if v.get("countyId") in MAAKOND), 15)
        tkp["asukoht_linn"] = top(Counter(LINN[v["townId"]] for v in tk if v.get("townId") in LINN), 20)
        tkp["valdkonniti"] = tkv[:12]
        tkp["valdkonniti_kuupaev"] = kuupaev
        tkp["top_tooandjad"] = "puudub"
        tkp["top_tooandjad_pohjus"] = ("CV.ee näitab Töötukassa vahendatud kuulutusi tööandja nimeta; Töötukassa enda "
                                       "otsingulehti robots.txt keelab.")
        tkp["ametivaldkond_url"] = "https://www.cv.ee/et/categories"
        tkp["asukoht_url"] = "https://www.cv.ee/et/locations"
        tkp["jaotuse_kuulutusi"] = len(tk)
        tkp["jaotuse_allikas"] = "https://www.cv.ee/et/search (tööandja „" + TK + "“)"
        vana = tkp.get("markus") or ""
        vana = vana.split(" || ")[-1] if vana.startswith("Jaotused on") else vana
        tkp["markus"] = (f"Jaotused on {len(tk)} Töötukassa vahendatud kuulutusest, mida CV.ee {kuupaev} näitas, "
                         "mitte Töötukassa portaali enda andmetest. Kogu arv on Töötukassa lehelt ja mõõdab teist "
                         "asja, seega jaotuse summa ei pea sellega klappima. Valdkonnad on CV.ee omad. " + LINNA_MARKUS
                         + (" || " + vana if vana else ""))
        tkp.pop("puudub_pohjus", None)
    FAIL.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"VALDKONNAD: CV.ee {len(koik)} kuulutust, {len(cv)} valdkonda; Töötukassa vahendatud {len(tk)}; "
          f"uusim kuulutus {avaldatud}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
