"""Mudelite võimekuse koondindeks Epoch AI-st (leht „Mudelid“, Kadri 1.12.2026: avatud allikad, Artificial Analysisele ainult link).

Epoch AI avaldab iga mudeli koondindeksi (Epoch Capabilities Index) CSV-failina, litsents CC BY. Skript loeb faili ja jätab
alles rekordid (mudelid, mille indeks oli ilmumise päeval kõigist varasematest kõrgem) ja kümme kõrgeima indeksiga mudelit. Tulemus läheb faili
sisu/mudelite-voimekus.json võtme „epoch“ alla. METR-i ajahorisondi read on samas failis käsitsi (võti „metr“):
METR teatas 8.09.2026, et seda lehte enam ei uuendata, seepärast pole seal midagi laadida.

Kui rekordite loend ei muutunud, jääb fail puutumata („loetud“ on päev, mil failis olev loend allikast loeti).
Käivita: python3 sait/lae_mudelid.py   (epoch.ai peab olema võrgus lubatud; GitHub Actionsis on)
"""
import csv
import datetime
import io
import json
import sys
import urllib.request
from pathlib import Path

FAIL = Path(__file__).resolve().parent / "sisu" / "mudelite-voimekus.json"
CSV = "https://epoch.ai/data/eci_scores.csv"
VEERUD = ("Display name", "eci", "eci_ci_low", "eci_ci_high", "date", "Organization")
TOP_N = 10


def rekordid(tekst):
    """CSV tekst → (rekordid ajas, mudelite arv). Rekord = indeks on kõrgem kui ühelgi varem ilmunud mudelil.
    Viga, kui veerud on muutunud või ridu on liiga vähe (siis jääb eelmine fail alles)."""
    read = list(csv.DictReader(io.StringIO(tekst)))
    if not read or any(v not in read[0] for v in VEERUD):
        raise ValueError(f"Epoch AI CSV: oodatud veerge {VEERUD} ei leitud")
    kehtivad = []
    for r in read:
        try:
            datetime.date.fromisoformat(r["date"])
            kehtivad.append((r["date"], float(r["eci"]), r))
        except ValueError:
            continue
    if len(kehtivad) < 50:
        raise ValueError(f"Epoch AI CSV: kuupäeva ja indeksiga ridu on ainult {len(kehtivad)}")
    kehtivad.sort(key=lambda x: (x[0], -x[1]))
    out, tipp = [], float("-inf")
    for paev, eci, r in kehtivad:
        if eci > tipp:
            tipp = eci
            out.append(_rida(paev, eci, r))
    return out, len(kehtivad)


def _rida(paev, eci, r):
    arv = lambda v: round(float(v), 2) if v not in ("", None) else None  # noqa: E731
    return {"nimi": r["Display name"].strip(), "ilmus": paev, "eci": round(eci, 2),
            "alumine": arv(r["eci_ci_low"]), "ulemine": arv(r["eci_ci_high"]), "arendaja": r["Organization"].strip()}


def korgeimad(tekst, n=TOP_N):
    """Kadri 2.12.2026: joonise kõrval on tabel kümne kõrgeima indeksiga mudeliga (kõik mudelid, mitte ainult rekordid).
    Võrdse indeksi korral on ees varem ilmunud mudel."""
    kehtivad = []
    for r in csv.DictReader(io.StringIO(tekst)):
        try:
            datetime.date.fromisoformat(r["date"])
            kehtivad.append((r["date"], float(r["eci"]), r))
        except ValueError:
            continue
    kehtivad.sort(key=lambda x: (-x[1], x[0]))
    return [_rida(p, eci, r) for p, eci, r in kehtivad[:n]]


def uuenda(tekst, fail=FAIL, tana=None):
    """Kirjutab rekordid faili, kui need muutusid. Tagastab True, kui fail muutus."""
    R, n = rekordid(tekst)
    T = korgeimad(tekst)
    D = json.loads(fail.read_text(encoding="utf-8"))
    E = D["epoch"]
    if E.get("rekordid") == R and E.get("mudeleid") == n and E.get("korgeimad") == T:
        return False
    E.update(rekordid=R, mudeleid=n, korgeimad=T, loetud=(tana or datetime.date.today()).isoformat())
    fail.write_text(json.dumps(D, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return True


def main():
    try:
        with urllib.request.urlopen(CSV, timeout=60) as v:
            muutus = uuenda(v.read().decode("utf-8"))
    except Exception as viga:  # võrk, vale kuju: eelmine fail jääb alles
        print(f"HOIATUS Epoch AI koondindeks jäi eelmise seisuga: {viga}")
        return 1
    print("Epoch AI koondindeks: " + ("rekordite loend uuendatud" if muutus else "rekordite loend ei muutunud"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
