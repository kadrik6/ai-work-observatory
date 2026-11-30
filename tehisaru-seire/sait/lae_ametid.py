"""Eesti hõivatud ametirühma (ISCO-08, 2 numbrit) järgi aastate kaupa Statistikaametist (Kadri 30.11.2026:
„what are the different works that are becoming more important, and what does the data show“).

Kirjutab sisu/ee-hoive-ametid-aastad.csv: Statistikaamet TT2109 (tööjõu-uuring), hõivatute arv tuhandetes,
38 ametirühma, alates 2015. Eesti enda allikas ja eestikeelsed rühmanimed; Eurostati sama uuringu tabelit
(lfsa_egai2d) kasutab sait ainult ELi võrdluses. Avaldamata lahter jääb tühjaks. Tabeli uuendamise kuupäev
tuleb tabelikausta loendist (väli „updated“). Kui numbrid ei muutunud, jääb fail puutumata.
Käivita: python3 sait/lae_ametid.py   (andmed.stat.ee on lubatud võrgus)
"""
import csv
import json
import re
import sys
import urllib.request
from pathlib import Path

SISU = Path(__file__).resolve().parent / "sisu"
FAIL = SISU / "ee-hoive-ametid-aastad.csv"
KAUST = "https://andmed.stat.ee/api/v1/et/stat/sotsiaalelu/tooturg/heivatud/aastastatistika"
TABEL = "TT2109"
ALGUS = 2015
VALJAD = ["isco", "nimi", "aasta", "tuhat", "uuendatud"]
RYHM = re.compile(r"^OC\d\d(_\d\d)?$")  # ainult kahekohalised rühmad (ka liidetud „OC95_96“), mitte pearühmad


def _json(url, paring=None):
    andmed = json.dumps(paring).encode() if paring else None
    req = urllib.request.Request(url, data=andmed, headers={"Content-Type": "application/json"} if paring else {})
    with urllib.request.urlopen(req, timeout=60) as v:
        return json.load(v)


def read_vastusest(d):
    """JSON-stat2 vastusest read (isco, nimi, aasta, tuhat või None). Rühm, mida pole üheski aastas, jääb välja."""
    if d["id"] != ["Näitaja", "Ametiala", "Vaatlusperiood"] or d["size"][0] != 1:
        raise ValueError(f"{TABEL}: ootamatu mõõtmete järjestus {d['id']}")
    amet = d["dimension"]["Ametiala"]["category"]
    aastad = d["dimension"]["Vaatlusperiood"]["category"]["index"]
    n = len(aastad)
    out = []
    for kood, i in sorted(amet["index"].items(), key=lambda x: x[1]):
        if not RYHM.match(kood):
            continue
        rida = [(int(y), d["value"][i * n + j]) for y, j in sorted(aastad.items(), key=lambda x: x[1]) if int(y) >= ALGUS]
        if all(v is None for _, v in rida):
            continue
        out += [(kood, amet["label"][kood], y, v) for y, v in rida]
    if len({r[0] for r in out}) < 30:
        raise ValueError(f"{TABEL}: leiti alla 30 ametirühma")
    return out


def uuendatud():
    for x in _json(KAUST):
        if x.get("id", "").upper().startswith(TABEL + "."):
            kp = (x.get("updated") or "")[:10]
            if kp:
                return kp
    raise ValueError(f"{TABEL}: tabelikausta loendis puudub uuendamise kuupäev")


def main():
    d = _json(f"{KAUST}/{TABEL}.PX", {"query": [{"code": "Näitaja", "selection": {"filter": "item", "values": ["EMP_NR"]}}],
                                      "response": {"format": "json-stat2"}})
    read = read_vastusest(d)
    kp = uuendatud()
    vanad = []
    if FAIL.exists():
        with open(FAIL, encoding="utf-8") as f:
            vanad = list(csv.DictReader(f))
    uus = {(k, str(y), "" if v is None else f"{v:g}") for k, _, y, v in read}
    if {(r["isco"], r["aasta"], r["tuhat"]) for r in vanad} == uus and all(r["uuendatud"] == kp for r in vanad):
        print(f"ametirühmad aastati: muutust pole, uusim aasta {max(r[2] for r in read)}")
        return
    with open(FAIL, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=VALJAD)
        w.writeheader()
        w.writerows({"isco": k, "nimi": nimi, "aasta": y, "tuhat": "" if v is None else f"{v:g}", "uuendatud": kp} for k, nimi, y, v in read)
    print(f"ametirühmad aastati: {len(read)} rida, {len({r[0] for r in read})} rühma, uusim aasta {max(r[2] for r in read)}, uuendatud {kp}")


if __name__ == "__main__":
    try:
        main()
    except Exception as viga:  # noqa: BLE001
        sys.exit(f"lae_ametid: {viga}")
