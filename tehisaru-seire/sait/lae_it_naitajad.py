"""Mida Statistikaamet ettevõtetelt tehisaru kohta küsib (Kadri 30.11.2026: „Kasutab või saab ka kasu?“).

Ettevõtete lehe rida „Kui paljud saavad kasu?“ ütleb, et Statistikaameti tabelis ei ole näitajat tehisaru tulemuse kohta.
See väide peab tulema allikast, mitte mälust: skript loeb tabeli IT1490 näitajate loendi otse andmebaasist ja
kirjutab selle faili sisu/it-naitajad.json. Kui Statistikaamet lisab näitaja, mis küsib kasu või mõju kohta, peatab
saidi ehitus end ise (sait/kasu_rida.py), sest siis ei ole rea vastus enam tõsi.

Kui loend ei muutunud, jääb fail puutumata (väli „loetud“ on päev, mil failis olev loend allikast loeti).
Käivita: python3 sait/lae_it_naitajad.py   (andmed.stat.ee on lubatud võrgus)
"""
import datetime
import json
import sys
import urllib.request
from pathlib import Path

FAIL = Path(__file__).resolve().parent / "sisu" / "it-naitajad.json"
TABEL = "IT1490"
API = "https://andmed.stat.ee/api/v1/et/stat/majandus/infotehnoloogia/infotehnoloogia-ettevettes/" + TABEL + ".px"
LEHT = "https://andmed.stat.ee/et/stat/majandus__infotehnoloogia__infotehnoloogia-ettevettes/" + TABEL


def naitajad(meta):
    """Tabeli metaandmetest näitajate nimed ja vaatlusperioodid. Viga, kui tabeli kuju on muutunud."""
    muutujad = {m.get("text", ""): m.get("valueTexts") or [] for m in meta.get("variables") or []}
    nimed = [n.strip() for n in muutujad.get("Näitaja") or [] if n.strip()]
    aastad = [a.strip() for a in muutujad.get("Vaatlusperiood") or [] if a.strip()]
    if len(nimed) < 5 or not aastad:
        raise ValueError(f"Statistikaamet {TABEL}: näitajate loendit või vaatlusperioodi ei leitud")
    return nimed, aastad


def main():
    try:
        with urllib.request.urlopen(urllib.request.Request(API, headers={"Accept": "application/json"}), timeout=60) as v:
            nimed, aastad = naitajad(json.load(v))
    except Exception as viga:  # võrk, vale kuju: eelmine fail jääb alles
        print(f"HOIATUS {TABEL} näitajate loend jäi eelmise seisuga: {viga}")
        return 1
    vana = json.loads(FAIL.read_text(encoding="utf-8")) if FAIL.exists() else {}
    if vana.get("naitajad") == nimed and vana.get("aastad") == aastad:
        print(f"{TABEL}: {len(nimed)} näitajat, loend ei muutunud")
        return 0
    uus = {"allikas": "Statistikaamet", "tabel": TABEL, "url": LEHT, "loetud": datetime.date.today().isoformat(),
           "aastad": aastad, "naitajad": nimed}
    FAIL.write_text(json.dumps(uus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{TABEL}: {len(nimed)} näitajat kirjutatud ({FAIL.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
