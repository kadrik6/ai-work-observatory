"""Tehisaru kasutus rühmade kaupa lehe „Kes mida teeb?“ jaoks (Kadri 30.11.2026: „hakkame soovituste järgi ehitama“).

Kirjutab sisu/ryhmad.csv. Iga rida on üks number otse algallikast:
  - Eurostat isoc_eb_ain2: tehisaru kasutavad ettevõtted tegevusala järgi (Eesti, EL, Soome), uusim aasta;
  - Eurostat isoc_eb_ai: sama suuruse järgi;
  - Eurostat isoc_ai_iaiu: generatiivset tehisaru kasutanud inimesed rühma järgi (kokku ja tööl);
  - Statistikaamet IT149 (EMTAK 2008, kuni 2025) ja IT1490 (EMTAK 2025, alates 2026): Eesti ettevõtted
    tegevusala ja suuruse järgi, kasutuse otstarve ja takistused;
  - Statistikaamet IT71: Eesti inimesed rühma ja kasutuse eesmärgi järgi, kaks viimast aastat (Kadri 30.11.2026:
    leht on Eesti kohta, Eesti uusim number on esikohal; teised riigid ainult ELi võrdluses);
  - Statistikaamet IT72: tehisaru mittekasutamise põhjused samade rühmade kaupa, kaks viimast aastat. Üks inimene võib
    olla mitme põhjuse all, seepärast põhjuseid ei liideta ega võrrelda Eurostati tabeliga isoc_ai_iaiuxr.
Võrdlus Eesti, ELi ja Soome vahel tehakse ainult Eurostati sama aasta ridadest. Statistikaameti kaks tabelit
kasutavad eri tegevusalade liigitust (sama täht tähendab eri ala): 2026. aasta numbrit ei võrrelda 2025. aastaga ja
kasvu üle selle piiri ei arvutata (kataloogi klass „osaliselt“). Aasta muutus on 2024 → 2025 tabeli IT149 sees.
Eurostati märk „u“ (väike usaldusväärsus) jääb veergu `margis`; leht otsustab, kas rida näidata.
Kui arvud ei muutunud, jääb fail puutumata. Ainult standardteek.
Käivita: python3 sait/lae_ryhmad.py   (ec.europa.eu ja andmed.stat.ee on lubatud võrgus)
"""
import csv
import json
import sys
import urllib.request
from pathlib import Path

FAIL = Path(__file__).resolve().parent / "sisu" / "ryhmad.csv"
VALJAD = ["allikas", "tabel", "naitaja", "liik", "ryhm", "geo", "aasta", "vaartus", "margis", "uuendatud"]
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
STAT = "https://andmed.stat.ee/api/v1/et/stat/"
GEO = ("EE", "EU27_2020", "FI")
# Eurostati inimeste rühmad, mida leht kasutab (ülejäänud lõiked jäävad allikasse)
INIMESED = ("IND_TOTAL", "ISCO_ICT", "ISCO_ICTX", "ISCO0_5", "ISCO6_9", "STUD", "UNE", "SAL_SELF_FAM",
            "I0_2", "I3_4", "I5_8", "Y16_24", "Y25_54", "Y55_74")
INIMESTE_NAITAJAD = ("I_IUAI", "I_IUAIWP", "I_IUAIFE")
# Statistikaameti näitajad: kasutus, otstarve (P), takistused (B) ja kaalumine (EC)
SA_NAITAJAD = ("E_AI_TANY", "E_AI_PMS", "E_AI_PPP", "E_AI_PBAM", "E_AI_PLOG", "E_AI_PITS", "E_AI_PFIN", "E_AI_PRDI",
               "E_AI_EC", "E_AI_BCST", "E_AI_BLE", "E_AI_BINC", "E_AI_BDDT", "E_AI_BCDP", "E_AI_BLEG", "E_AI_BEC", "E_AI_BNU")
SA_TABELID = (("IT149", 2), ("IT1490", 2))  # (tabel, mitu viimast aastat)
# Eesti inimesed rühma järgi; sama küsitlus, millest Eurostat võtab Eesti rea: (tabel, mitu viimast aastat, näitaja mõõde)
SA_INIMESED = (("IT71", 2, "Tehisintellekti kasutamise eesmärk"), ("IT72", 2, "Tehisintellekti mittekasutamise põhjus"))


def _json(url, paring=None):
    keha = json.dumps(paring).encode() if paring else None
    req = urllib.request.Request(url, data=keha, headers={"Content-Type": "application/json"} if keha else {})
    with urllib.request.urlopen(req, timeout=90) as v:
        return json.load(v)


def lahti(d):
    """json-stat (Eurostat: hõre sõnastik; Statistikaamet: tihe loend) → [(mõõtmete sõnastik, väärtus, märk)]."""
    dims, suurus = d["id"], d["size"]
    jrk = {k: sorted(d["dimension"][k]["category"]["index"], key=d["dimension"][k]["category"]["index"].get) for k in dims}
    vaartused = d["value"]
    paarid = ((int(k), v) for k, v in vaartused.items()) if isinstance(vaartused, dict) else enumerate(vaartused)
    margid = d.get("status") or {}
    if isinstance(margid, list):
        margid = {str(i): m for i, m in enumerate(margid)}
    read = []
    for i, v in paarid:
        if v is None:
            continue
        j, idx = i, {}
        for k, n in reversed(list(zip(dims, suurus))):
            idx[k] = jrk[k][j % n]
            j //= n
        read.append((idx, v, margid.get(str(i), "") or ""))
    return read


def eurostat(tabel, paring, liik, ryhma_moode, d=None):
    """Eurostati tabeli uusim aasta kolme riigi kohta. d = juba laaditud vastus (testis)."""
    geo = "".join(f"&geo={g}" for g in GEO)
    d = d or _json(f"{EUROSTAT}{tabel}?format=JSON&lang=EN&lastTimePeriod=1{geo}&{paring}")
    uuendatud = (d.get("updated") or "")[:10]
    return [{"allikas": "Eurostat", "tabel": tabel, "naitaja": idx["indic_is"], "liik": liik, "ryhm": idx[ryhma_moode],
             "geo": idx["geo"], "aasta": int(idx["time"]), "vaartus": v, "margis": m, "uuendatud": uuendatud}
            for idx, v, m in lahti(d)]


def sa_paring(meta, aastaid):
    muut = {v["code"]: v for v in meta["variables"]}
    naitajad = [n for n in SA_NAITAJAD if n in muut["Näitaja"]["values"]]
    return {"query": [{"code": "Näitaja", "selection": {"filter": "item", "values": naitajad}},
                      {"code": "Vaatlusperiood", "selection": {"filter": "item", "values": muut["Vaatlusperiood"]["values"][-aastaid:]}}],
            "response": {"format": "json-stat2"}}


def statistikaamet(tabel, d, avaldatud):
    """Statistikaameti tabel: tegevusala read (suurus kokku) ja suuruse read (tegevusala kokku)."""
    read = []
    for idx, v, _ in lahti(d):
        ala, suurus = idx["Tegevusala"], idx["Tööga hõivatud isikute arv"]
        if suurus == "TOTAL":
            liik, ryhm = "tegevusala", ala
        elif ala == "TOTAL":
            liik, ryhm = "suurus", suurus
        else:
            continue  # tegevusala ja suuruse ristlõige: väikesed valimid, lehel ei kasutata
        read.append({"allikas": "Statistikaamet", "tabel": tabel, "naitaja": idx["Näitaja"], "liik": liik, "ryhm": ryhm,
                     "geo": "EE", "aasta": int(idx["Vaatlusperiood"]), "vaartus": v, "margis": "", "uuendatud": avaldatud})
    return read


def sa_inimeste_paring(meta, aastaid):
    muut = {v["code"]: v for v in meta["variables"]}
    return {"query": [{"code": "Näitaja", "selection": {"filter": "item", "values": ["PC_IND"]}},
                      {"code": "Vaatlusperiood", "selection": {"filter": "item", "values": muut["Vaatlusperiood"]["values"][-aastaid:]}}],
            "response": {"format": "json-stat2"}}


def sa_inimesed(tabel, d, avaldatud, moode="Tehisintellekti kasutamise eesmärk"):
    """Statistikaameti IT71 ja IT72: % vastavast isikute rühmast (kõik 16–74-aastased, mitte ainult internetikasutajad).
    Näitaja kood on sama mis Eurostatil (II_IUAIWP → I_IUAIWP), rühma kood on juba sama. Avaldamata lahter jääb välja."""
    return [{"allikas": "Statistikaamet", "tabel": tabel, "naitaja": idx[moode].replace("II_", "I_", 1),
             "liik": "inimesed", "ryhm": idx["Isikute rühm"], "geo": "EE", "aasta": int(idx["Vaatlusperiood"]), "vaartus": v,
             "margis": "", "uuendatud": avaldatud}
            for idx, v, _ in lahti(d) if idx["Näitaja"] == "PC_IND"]


def _avaldatud(tabel):
    kuup = next((x["published"][:10] for x in _json(STAT + "?query=" + tabel) if x["id"].upper().startswith(tabel + ".")), "")
    if not kuup:
        sys.exit(f"{tabel}: avaldamise kuupäeva ei leitud")
    return kuup


def kogu():
    read = eurostat("isoc_eb_ain2", "indic_is=E_AI_TANY&unit=PC_ENT&size_emp=GE10", "tegevusala", "nace_r2")
    read += eurostat("isoc_eb_ai", "indic_is=E_AI_TANY&unit=PC_ENT&nace_r2=C10-S951_X_K", "suurus", "size_emp")
    inimesed = "".join(f"&ind_type={r}" for r in INIMESED) + "".join(f"&indic_is={n}" for n in INIMESTE_NAITAJAD)
    read += eurostat("isoc_ai_iaiu", "unit=PC_IND" + inimesed, "inimesed", "ind_type")
    for tabel, aastaid in SA_TABELID:
        meta = _json(STAT + tabel)
        read += statistikaamet(tabel, _json(STAT + tabel, sa_paring(meta, aastaid)), _avaldatud(tabel))
    for tabel, aastaid, moode in SA_INIMESED:
        read += sa_inimesed(tabel, _json(STAT + tabel, sa_inimeste_paring(_json(STAT + tabel), aastaid)), _avaldatud(tabel), moode)
    return sorted(read, key=lambda r: (r["allikas"], r["tabel"], r["liik"], r["naitaja"], r["ryhm"], r["geo"], r["aasta"]))


def kontrolli(read):
    """Laadimine kukub, kui lehe põhiread puuduvad: parem vana seis kui pooltühi fail."""
    def on(**tingimus):
        return any(all(str(r[k]) == str(v) for k, v in tingimus.items()) for r in read)
    vaja = [dict(tabel="isoc_eb_ain2", ryhm="C10-S951_X_K", geo="EE"), dict(tabel="isoc_eb_ain2", ryhm="C10-S951_X_K", geo="EU27_2020"),
            dict(tabel="isoc_eb_ai", ryhm="GE250", geo="EE"), dict(tabel="isoc_ai_iaiu", ryhm="ISCO_ICT", geo="EE", naitaja="I_IUAI"),
            dict(tabel="IT149", ryhm="TOTAL", naitaja="E_AI_TANY", liik="tegevusala"),
            dict(tabel="IT1490", ryhm="TOTAL", naitaja="E_AI_TANY", liik="tegevusala"),
            dict(tabel="IT71", ryhm="SAL_SELF_FAM", naitaja="I_IUAIWP", geo="EE"), dict(tabel="IT71", ryhm="STUD", naitaja="I_IUAIFE", geo="EE"),
            dict(tabel="IT72", ryhm="SAL_SELF_FAM", naitaja="I_IUAIR_0", geo="EE"), dict(tabel="IT72", ryhm="SAL_SELF_FAM", naitaja="I_IUAIR_2", geo="EE")]
    puudu = [t for t in vaja if not on(**t)]
    if puudu:
        raise ValueError(f"ryhmad: põhirida puudub: {puudu}")
    return read


def sama(vanad, uued):
    v = lambda r: tuple(str(r[k]) for k in VALJAD if k != "uuendatud")  # noqa: E731
    return [v(r) for r in vanad] == [v(r) for r in uued]


def main():
    read = kontrolli(kogu())
    vanad = []
    if FAIL.exists():
        with open(FAIL, encoding="utf-8") as f:
            vanad = list(csv.DictReader(f))
    if sama(vanad, read):
        print(f"rühmad: muutust pole, {len(read)} rida")
        return
    with open(FAIL, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=VALJAD)
        w.writeheader()
        w.writerows(read)
    print(f"rühmad: {len(read)} rida kirjutatud")


if __name__ == "__main__":
    main()
