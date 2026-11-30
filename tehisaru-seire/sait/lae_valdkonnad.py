"""Tööportaalide kuulutuste arv valdkonna järgi päevade kaupa (Kadri 30.11.2026: mis tööd muutuvad tähtsamaks,
„especially the ones that are coming from job sites“).

sisu/toopakkumised.json näitab ainult tänast seisu. See skript lisab selle seisu faili
sisu/toopakkumised-valdkonnad.csv (kuupaev, portaal, valdkond, arv; rida „KOKKU“ on portaali kuulutuste koguarv),
et tekiks aegrida. Võrku ei kasuta. Sama päeva ja portaali ridu teist korda ei lisata, vanu ridu ei muudeta.
Algseis 7.11–30.11.2026 on taastatud faili toopakkumised.json varasematest versioonidest (git).
Käivita: python3 sait/lae_valdkonnad.py
"""
import csv
import json
from pathlib import Path

SISU = Path(__file__).resolve().parent / "sisu"
ALLIKAS = SISU / "toopakkumised.json"
FAIL = SISU / "toopakkumised-valdkonnad.csv"
VALJAD = ["kuupaev", "portaal", "valdkond", "arv"]
KOKKU = "KOKKU"


def tanased_read(j):
    """toopakkumised.json → [(kuupäev, portaal, valdkond, arv)]. Portaal ilma kontrolli kuupäevata jääb välja."""
    out = []
    for p in j.get("portaalid", []):
        kp = p.get("kontrollitud")
        if not kp:
            continue
        if isinstance(p.get("kuulutusi_kokku"), int):
            out.append((kp, p["portaal"], KOKKU, p["kuulutusi_kokku"]))
        for r in p.get("ametivaldkond") or []:
            if isinstance(r, dict) and r.get("nimi") and isinstance(r.get("arv"), int):
                out.append((kp, p["portaal"], r["nimi"], r["arv"]))
    return out


def lisa(vanad, uued):
    """Lisab ainult need (kuupäev, portaal) paarid, mida failis veel pole. Tagastab (kõik read, lisatud ridade arv)."""
    olemas = {(r[0], r[1]) for r in vanad}
    juurde = [r for r in uued if (r[0], r[1]) not in olemas]
    return sorted(vanad + juurde), len(juurde)


def main():
    vanad = []
    if FAIL.exists():
        with open(FAIL, encoding="utf-8") as f:
            vanad = [(r["kuupaev"], r["portaal"], r["valdkond"], int(r["arv"])) for r in csv.DictReader(f)]
    read, n = lisa(vanad, tanased_read(json.loads(ALLIKAS.read_text(encoding="utf-8"))))
    if not n:
        print("portaalide valdkonnad: uut päeva pole")
        return
    with open(FAIL, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(VALJAD)
        w.writerows(read)
    print(f"portaalide valdkonnad: lisatud {n} rida, uusim päev {max(r[0] for r in read)}")


if __name__ == "__main__":
    main()
