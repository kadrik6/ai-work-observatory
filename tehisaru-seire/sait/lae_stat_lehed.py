"""Statistikaameti tabelilehe „Viimane uuendus“ (kontrollija leid 24.12.2026).

API tabelikausta väli „updated“ on faili ajatempel ja erineb kuupäevast, mida lugeja näeb lingitud tabelilehel (ER033: API
5.11.2026, leht 9.11.2026; IT1490: API 21.10.2026, leht 15.09.2026). Sait näitab lugejale tabelilehe kuupäeva, et see klapiks
allikaga, mille link avab. Kirjutab sisu/stat-lehtede-kuupaevad.csv. Kui mõne lehe lugemine ebaõnnestub, jääb selle rida
eelmise seisuga. Kasutab: andmekiht.stat_lehe_kp.
Käivita: python3 sait/lae_stat_lehed.py   (andmed.stat.ee on lubatud võrgus)
"""
import csv
import datetime
import html
import re
import sys
import urllib.request
from pathlib import Path

FAIL = Path(__file__).resolve().parent / "sisu" / "stat-lehtede-kuupaevad.csv"
VALJAD = ["tabel", "uuendatud", "url"]
SA = "https://andmed.stat.ee/et/stat/"
LEHED = {
    "ER033": SA + "majandus__majandusuksused__ettevetluse-demograafia/ER033.px",
    "HT301": SA + "sotsiaalelu__haridus__kergharidus/HT301",
    "IT1490": SA + "majandus__infotehnoloogia__infotehnoloogia-ettevettes/IT1490",
    "IT71": SA + "majandus__infotehnoloogia__infotehnoloogia-leibkonnas/IT71",
    "IT72": SA + "majandus__infotehnoloogia__infotehnoloogia-leibkonnas/IT72",
    "PAV011": SA + "majandus__palk-ja-toojeukulu__vabad-ametikohad/PAV011",
    "TKS05": SA + "sotsiaalelu__tooelukvaliteet__sooline-vordsus/TKS05.PX",
    "TT065": SA + "sotsiaalelu__tooturg__tootud__luhiajastatistika/TT065",
    "TT2109": SA + "sotsiaalelu__tooturg__heivatud__aastastatistika/TT2109",
    "TT217": SA + "sotsiaalelu__tooturg__heivatud__aastastatistika/TT217.PX",
    "TT2170": SA + "sotsiaalelu__tooturg__heivatud__luhiajastatistika/TT2170.px",
}


def lehe_kuupaev(sisu, tabel):
    """Tabelilehe HTML-ist „Viimane uuendus 09.11.2026“ → „2026-11-09“. Lehel peab olema ka tabeli enda kood."""
    t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", sisu)).split())
    m = re.search(r"Viimane uuendus:?\s*(\d{1,2})\.(\d{1,2})\.(\d{4})", t)
    if not m or not re.search(rf"\b{re.escape(tabel)}\b", t):
        raise ValueError(f"{tabel}: lehel ei ole tabeli koodi või viimase uuenduse kuupäeva")
    p, k, a = map(int, m.groups())
    return datetime.date(a, k, p).isoformat()


def main():
    vanad = {}
    if FAIL.exists():
        with open(FAIL, encoding="utf-8") as f:
            vanad = {r["tabel"]: r["uuendatud"] for r in csv.DictReader(f)}
    uued, vead = dict(vanad), []
    for tabel, url in LEHED.items():
        try:
            with urllib.request.urlopen(url, timeout=60) as v:
                uued[tabel] = lehe_kuupaev(v.read().decode("utf-8", "replace"), tabel)
        except Exception as x:  # noqa: BLE001 – üks tabel ei peata teisi
            vead.append(f"{tabel}: {x}")
    if uued != vanad:
        with open(FAIL, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=VALJAD, lineterminator="\n")
            w.writeheader()
            w.writerows({"tabel": t, "uuendatud": uued[t], "url": LEHED[t]} for t in sorted(uued) if t in LEHED)
    print(f"stat-lehtede-kuupaevad.csv: {len(uued)} tabelit" if uued != vanad else "stat-lehtede-kuupaevad.csv: muutust pole")
    for v in vead:
        print("HOIATUS", v, file=sys.stderr)
    return 1 if len(vead) == len(LEHED) else 0


if __name__ == "__main__":
    sys.exit(main())
