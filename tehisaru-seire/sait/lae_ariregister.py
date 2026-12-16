"""Ettevõtete suurus, käive ja ärikasum, ka ühe inimese firmad (Kadri 15.12.2026: „I want to see small companies as
well, even if it's only one person …“ ja „how many and how big companies we have in Estonia“). Uurimus ja lõksud:
projekti kaust seire-leiud/vaikeettevotted (LOE-MIND.md).

Statistikaamet ei avalda ühe inimese klassi (väikseim klass on 1–9) ega käibe ja suuruse koosmõju. Seepärast tuleb
vastus äriregistri avaandmetest: majandusaasta aruannete üldandmed, põhitegevusala ja aruande read.

Valik: OÜ, AS, UÜ, TÜ; konsolideerimata aruanne; üks aruanne firma kohta (viimati esitatu). Töötajate arv on aruande
lisa „Töötajate keskmine arv taandatuna täistööajale“. „Kuni 1 töötaja“ sisaldab firmasid, kus omanik ei ole palgal (0).
Kirjutab sisu/ettevotete-suurus.json. Firmade nimesid ega registrikoode faili ei panda, ainult koondid.

Käivita: python3 sait/lae_ariregister.py [aasta] [--kaust KAUST]
  --kaust: kasuta juba alla laaditud ja lahti pakitud CSV-sid (muidu laeb zip-failid ajutisse kausta, ~57 MB).
"""
import collections
import csv
import datetime
import io
import json
import re
import statistics
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ALUS = "https://avaandmed.ariregister.rik.ee/sites/default/files/"
LEHT = "https://avaandmed.ariregister.rik.ee/et/avaandmete-allalaadimine"
SISU = Path(__file__).resolve().parent / "sisu"
VALJUND = SISU / "ettevotete-suurus.json"
VORMID = {"OÜ", "AS", "UÜ", "TÜ"}
KOOD = {"Revenue": "tulu", "TotalProfitLoss": "ak", "AverageNumberOfEmployeesInFullTimeEquivalentUnits": "fte"}

# Suurusklass täistööajale taandatud töötajate järgi. Piirid on Statistikaameti klassidega samad (alla 10, 10–49 …),
# ainult alla 10 on jagatud kaheks.
SUURUS = [("1", "Kuni 1 töötaja", 0, 1), ("2-9", "2–9 töötajat", 1, 10), ("10-49", "10–49 töötajat", 10, 50),
          ("50-249", "50–249 töötajat", 50, 250), ("250", "250 ja rohkem töötajat", 250, 10 ** 9)]
KAIVE = [("lt10k", "Alla 10 000 €", 0, 1e4), ("10-100k", "10 000 – 99 999 €", 1e4, 1e5),
         ("100k-1m", "100 000 – 999 999 €", 1e5, 1e6), ("1-5m", "1 – 4,9 mln €", 1e6, 5e6), ("5m", "Vähemalt 5 mln €", 5e6, 1e18)]
KASUM = [("kahjum", "Kahjum", -1e18, 0), ("0-10k", "0 – 9 999 €", 0, 1e4), ("10-50k", "10 000 – 49 999 €", 1e4, 5e4),
         ("50-100k", "50 000 – 99 999 €", 5e4, 1e5), ("100k-1m", "100 000 – 999 999 €", 1e5, 1e6), ("1m", "Vähemalt 1 mln €", 1e6, 1e18)]
# EMTAK-i kahekohaline jaotis lugeja sõnadega. Number on EMTAK 2008 ja 2025 versioonis nende jaotiste puhul sama.
JAOTIS = {
    "01": "põllumajandus", "02": "metsamajandus", "10": "toiduainete tootmine", "16": "puidutöötlemine",
    "25": "metalltoodete tootmine", "35": "energeetika", "41": "hoonete ehitus", "42": "rajatiste ehitus",
    "43": "ehituse eritööd", "45": "autode müük ja remont", "46": "hulgikaubandus", "47": "jaekaubandus",
    "49": "maismaavedu", "52": "laondus ja veoabi", "55": "majutus", "56": "toitlustus", "58": "kirjastamine",
    "59": "film, video ja muusika", "62": "programmeerimine", "63": "infoteenused ja andmetöötlus",
    "64": "valdus- ja finantsfirmad", "66": "finantsvahendus", "68": "kinnisvara", "69": "õigus ja raamatupidamine",
    "70": "juhtimisnõustamine", "71": "arhitektuur ja inseneeria", "72": "teadus- ja arendustöö",
    "73": "reklaam ja turu-uuringud", "74": "disain, foto ja tõlge", "77": "rentimine", "78": "tööjõu vahendus",
    "79": "reisibürood", "81": "koristus ja haljastus", "82": "büroo- ja äriteenused", "85": "koolitus",
    "86": "tervishoid", "90": "loometegevus", "93": "sport ja vaba aeg", "96": "iluteenused ja muu teenindus",
}


def _klass(v, klassid):
    for k, n, lo, hi in klassid:
        if lo <= v < hi:
            return k
    return klassid[-1][0]


def _kasumiklass(v):
    if v < 0:
        return "kahjum"
    return _klass(v, KASUM[1:])


def _ava(kaust, nimi):
    """Avab CSV kas kaustast (lahti pakitud) või zip-failist samas kaustas."""
    p = kaust / f"{nimi}.csv"
    if p.exists():
        return open(p, encoding="utf-8", newline="")
    z = zipfile.ZipFile(kaust / f"{nimi}.zip")
    return io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8", newline="")


def _lae(kaust, nimed):
    for nimi in nimed:
        sihtkoht = kaust / f"{nimi}.zip"
        if (kaust / f"{nimi}.csv").exists() or sihtkoht.exists():
            continue
        req = urllib.request.Request(ALUS + nimi + ".zip", headers={"User-Agent": "tehisaru-seire"})
        with urllib.request.urlopen(req, timeout=600) as r, open(sihtkoht, "wb") as f:
            while True:
                tk = r.read(1 << 20)
                if not tk:
                    break
                f.write(tk)


def failinimed(aasta, seis):
    return [f"1.aruannete_yldandmed_kuni_{seis}", f"2.EMTAK_myygitulu_kuni_{seis}", f"4.{aasta}_aruannete_elemendid_kuni_{seis}"]


def arvuta(kaust, aasta, seis):
    y, emt, el = failinimed(aasta, seis)
    parim = {}
    with _ava(kaust, y) as f:
        for r in csv.DictReader(f, delimiter=";"):
            if r["aruandeaasta"] != str(aasta) or r["kas konsolideeritud?"] != "Ei" or r["õiguslik vorm"] not in VORMID:
                continue
            d = r["esitatud_kpv"]
            dd = d[6:] + d[3:5] + d[:2]
            k = r["registrikood"]
            if k not in parim or dd > parim[k][1]:
                parim[k] = (r["report_id"], dd)
    ids = {v[0] for v in parim.values()}
    rida = collections.defaultdict(dict)
    with _ava(kaust, el) as f:
        rd = csv.reader(f, delimiter=";")
        next(rd)
        for rid, tabel, _, nim, v in rd:
            if rid in ids and nim in KOOD and (tabel.startswith("Kasumiaruanne skeem") or tabel == "Lisa: Tööjõukulud"):
                try:
                    rida[rid][KOOD[nim]] = float(v)
                except ValueError:
                    pass
    ala = {}
    with _ava(kaust, emt) as f:
        for r in csv.DictReader(f, delimiter=";"):
            if r["report_id"] in ids and r["põhitegevusala"] == "jah":
                ala[r["report_id"]] = r["emtak"][:2]

    suurus = {k: collections.Counter() for k, *_ in SUURUS}
    kaibed = {k: [] for k, *_ in SUURUS}
    solo_k = {k: collections.Counter() for k, *_ in KAIVE}
    solo_a = {k: collections.Counter() for k, *_ in KASUM}
    solo_kaiveta = 0
    for rid in ids:
        x = rida.get(rid, {})
        if "fte" not in x:
            continue
        s = "1" if x["fte"] <= 1 else _klass(x["fte"], SUURUS)
        tulu, ak = x.get("tulu", 0.0), x.get("ak", 0.0)
        c = suurus[s]
        c["firmad"] += 1
        if tulu <= 0:
            if s == "1":
                solo_kaiveta += 1
            continue
        c["tegutsevad"] += 1
        c["kaive"] += tulu
        c["arikasum"] += ak
        kaibed[s].append(tulu)
        if s == "1":
            j = ala.get(rid, "")
            solo_k[_klass(tulu, KAIVE)][j] += 1
            solo_a[_kasumiklass(ak)][j] += 1

    def alad(cnt, n=3):
        kokku = sum(cnt.values())
        top = [(JAOTIS[j], v) for j, v in cnt.most_common() if j in JAOTIS][:n]
        return [[nimi, v, round(100 * v / kokku)] for nimi, v in top]

    kaive_kokku = sum(c["kaive"] for c in suurus.values())
    firmad_kokku = sum(c["firmad"] for c in suurus.values())
    tegutsevad_kokku = sum(c["tegutsevad"] for c in suurus.values())
    return {
        "aasta": aasta,
        "seis": datetime.date(int(seis[4:]), int(seis[2:4]), int(seis[:2])).isoformat(),
        "laaditud": datetime.date.today().isoformat(),
        "allikas": LEHT,
        "firmad": firmad_kokku, "tegutsevad": tegutsevad_kokku, "kaive": round(kaive_kokku),
        "suurus": [{"g": k, "n": n, "firmad": suurus[k]["firmad"], "tegutsevad": suurus[k]["tegutsevad"],
                    "kaive": round(suurus[k]["kaive"]), "arikasum": round(suurus[k]["arikasum"]),
                    "mediaan_kaive": round(statistics.median(kaibed[k])) if kaibed[k] else 0} for k, n, *_ in SUURUS],
        "solo_kaiveta": solo_kaiveta,
        "solo_kaive": [{"g": k, "n": n, "firmad": sum(solo_k[k].values()), "alad": alad(solo_k[k])} for k, n, *_ in KAIVE],
        "solo_kasum": [{"g": k, "n": n, "firmad": sum(solo_a[k].values()), "alad": alad(solo_a[k])} for k, n, *_ in KASUM],
    }


def main(argv):
    aasta = next((int(a) for a in argv if a.isdigit()), datetime.date.today().year - 1)
    seis = next((a.split("=", 1)[1] for a in argv if a.startswith("--seis=")), None)
    if seis is None:
        with urllib.request.urlopen(urllib.request.Request(LEHT, headers={"User-Agent": "tehisaru-seire"}), timeout=60) as r:
            leht = r.read().decode("utf-8", "replace")
        seis = re.search(r"aruannete_yldandmed_kuni_(\d{8})", leht).group(1)
    if "--kaust" in argv:
        kaust = Path(argv[argv.index("--kaust") + 1])
        tulemus = arvuta(kaust, aasta, seis)
    else:
        with tempfile.TemporaryDirectory() as t:
            kaust = Path(t)
            _lae(kaust, failinimed(aasta, seis))
            tulemus = arvuta(kaust, aasta, seis)
    VALJUND.write_text(json.dumps(tulemus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{VALJUND.name}: {tulemus['firmad']} firmat, {tulemus['tegutsevad']} müügituluga ({aasta}, seis {seis})")


if __name__ == "__main__":
    main(sys.argv[1:])
