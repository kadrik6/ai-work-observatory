"""Ametinimetused ameti otsingu jaoks: ESCO eestikeelsed nimed ja nende ISCO-08 neljakohaline kood (Kadri 14.12.2026:
„kui ma otsin kas või väga lihtsat asja nagu projektijuht … seda ma sealt ei leia“).

Statistikaameti ametiloendis (PA633) on 4-kohaliste ametirühmade nimed, näiteks „Põhitegevuse juhid ja haldusdirektorid,
mujal liigitamata“. Inimene otsib aga oma ametinimetust („projektijuht“). ESCO (Euroopa oskuste, pädevuste, kvalifikatsioonide
ja ametite klassifikaator, Euroopa Komisjon) annab umbes 3000 ametile eestikeelse nime, sünonüümid ja ISCO-08 koodi.
Otsing seob nime selle koodiga ja näitab sama ametirühma kaarti; ESCO arve saidil ei näidata.

Allikas: ESCO API https://ec.europa.eu/esco/api (Euroopa Komisjon, taaskasutus Komisjoni otsusega 2011/833/EL, viide allikale).
Kirjutab faili sisu/esco-ametinimetused.json. Käivita: python3 sait/lae_esco_ametid.py
"""
import datetime
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

FAIL = Path(__file__).resolve().parent / "sisu" / "esco-ametinimetused.json"
API = "https://ec.europa.eu/esco/api/search"
LEHT = "https://esco.ec.europa.eu/et"
SAMM = 50


def _paring(lk, samm):
    q = urllib.parse.urlencode({"language": "et", "type": "occupation", "text": "", "full": "true",
                                "limit": samm, "offset": lk})
    for katse in range(4):
        try:
            with urllib.request.urlopen(f"{API}?{q}", timeout=90) as v:
                return json.load(v)["_embedded"]["results"]
        except OSError:
            if katse == 3:
                raise
            time.sleep(5 * (katse + 1))


def _lehekulg(lk, samm=SAMM):
    """ESCO API „offset“ on lehekülje number, mitte kirje järjekorranumber. Mõni lehekülg annab korduvalt vea 500
    (14.12.2026); siis loetakse sama vahemik väiksemate lehekülgedena (10, siis 1 kaupa)."""
    try:
        return _paring(lk, samm)
    except OSError:
        if samm == 1:
            print(f"ESCO: amet {lk} jäi lugemata", file=sys.stderr)
            return []
        vaiksem = 10 if samm > 10 else 1
        tegur = samm // vaiksem
        return [r for i in range(tegur) for r in _lehekulg(lk * tegur + i, vaiksem)]


def nimed(tulemused):
    """ESCO otsingutulemused → sorteeritud [[nimi, isco4]]; eestikeelne põhinimi ja sünonüümid, väiketähtedega."""
    paarid = set()
    for r in tulemused:
        kood = str(r.get("code") or "")[:4]
        if not (len(kood) == 4 and kood.isdigit()):
            continue
        et = [(r.get("preferredLabel") or {}).get("et")] + list((r.get("alternativeLabel") or {}).get("et") or [])
        for n in et:
            n = " ".join(str(n or "").split()).lower()
            if 2 < len(n) <= 80:
                paarid.add((n, kood))
    return sorted([n, k] for n, k in paarid)


def lae():
    q = urllib.parse.urlencode({"language": "et", "type": "occupation", "text": "", "full": "false", "limit": 1})
    with urllib.request.urlopen(f"{API}?{q}", timeout=90) as v:
        kokku = int(json.load(v)["total"])
    tulemused = _lehekulg(0)
    for lk in range(1, -(-kokku // SAMM)):
        tulemused += _lehekulg(lk)
    if len(tulemused) < kokku * 0.95 or kokku < 2500:
        raise ValueError(f"ESCO: ootasin umbes 3000 ametit, sain {len(tulemused)} / {kokku}")
    nn = nimed(tulemused)
    if not any(n == "projektijuht" for n, _ in nn):
        raise ValueError("ESCO: eestikeelset nime „projektijuht“ ei leitud, keel või vorm on muutunud")
    return {"allikas": "ESCO, Euroopa Komisjon", "url": LEHT, "api": API, "ameteid": len(tulemused),
            "loetud": datetime.date.today().isoformat(), "nimed": nn}, tulemused


if __name__ == "__main__":
    d, toores = lae()
    if len(sys.argv) > 1:  # toorandmed (nt ametite põhioskused) uurimiseks, repo ei lähe
        Path(sys.argv[1]).write_text(json.dumps(toores, ensure_ascii=False), encoding="utf-8")
    FAIL.write_text(json.dumps(d, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{FAIL.name}: {d['ameteid']} ametit, {len(d['nimed'])} nime", file=sys.stderr)
