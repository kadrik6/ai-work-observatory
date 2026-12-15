"""Statistikaameti ametite klassifikaatori eestikeelsed ametinimetused ameti otsingu jaoks (Kadri 15.12.2026: „erinevad
avaliku sektori nõuniku rollid ei ole absoluutselt leitavad … vaata, et kõik need ametinimetused oleksid covered“).

ESCO-s on sõna „nõunik“ ainult 13 nimes ja „peaspetsialisti“ ega „referenti“ pole üldse. Ametite klassifikaator (AK2008,
aegpidev versioon, Statistikaamet) on ISCO-08 Eesti versioon: 4-kohaliste rühmade all on 8-kohalised ametinimetused
(nt 24220003 Poliitikanõunik) ja rühmade „hõlmab“ väljal lisanimed (nt „poliitiline nõunik“). Sama klassifikaatori
järgi on Statistikaameti ametiloend (PA633), nii et nimi seostub otse kaardi ametirühmaga.

Välja jäävad read „Mujal liigitamata …“ (rühma koondnimi, mitte ametinimetus) ja kehtetud read.
Allikas: https://klassifikaatorid.stat.ee (Ametite klassifikaator 2008 aegpidev), CSV-väljavõte, viide allikale.
Kirjutab faili sisu/ak-ametinimetused.json. Käivita: python3 sait/lae_ak_ametid.py
"""
import csv
import datetime
import io
import json
import sys
import urllib.request
from pathlib import Path

FAIL = Path(__file__).resolve().parent / "sisu" / "ak-ametinimetused.json"
LEHT = "https://klassifikaatorid.stat.ee/item/stat.ee/b8fdb2b9-8269-41ca-b29e-5454df555147/80"
CSV = LEHT + "/_classification-csv"


def nimed(read):
    """[[nimi väiketähtedega, isco4]] tasemete 4 ja 5 nimedest ning „hõlmab“ väljast; korduseta, järjestatud."""
    hulk = set()
    for r in read:
        if r.get("IsValid") != "1" or r.get("Level") not in ("4", "5"):
            continue
        kood = r["Value"][:4]
        if not kood.isdigit():
            continue
        kandidaadid = [r["Label-et-EE"]] if r["Level"] == "5" else []
        kandidaadid += (r.get("Includes-et-EE") or "").split(";")
        for n in kandidaadid:
            n = " ".join(n.split()).strip(" .").lower()
            if len(n) < 3 or n.startswith("mujal liigitamata"):
                continue
            hulk.add((n, kood))
    return [list(x) for x in sorted(hulk)]


def lae():
    with urllib.request.urlopen(CSV, timeout=120) as v:
        read = list(csv.DictReader(io.StringIO(v.read().decode("utf-8-sig"))))
    nn = nimed(read)
    if len(nn) < 3000 or not any(n == "poliitikanõunik" for n, _ in nn):
        raise SystemExit(f"Ametite klassifikaator: liiga vähe nimesid ({len(nn)}) või puudub „poliitikanõunik“")
    return {"allikas": "Statistikaamet, Ametite klassifikaator 2008 aegpidev (AK2008)", "url": LEHT,
            "loetud": datetime.date.today().isoformat(), "nimed": nn}


if __name__ == "__main__":
    d = lae()
    FAIL.write_text(json.dumps(d, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{FAIL.name}: {len(d['nimed'])} nime", file=sys.stderr)
