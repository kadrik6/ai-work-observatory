"""Tehisaru osa kõigist töökuulutustest teistes riikides: Indeed Hiring Lab AI Tracker (ring 7, Kadri valik E1 1.12.2026).

Indeed Hiring Lab avaldab GitHubis (https://github.com/hiring-lab/ai-tracker) iga päeva kohta osakaalu kuulutustest, mis
nimetavad tehisaru märksõnu (näiteks „Machine Learning“, „Data Science“, „Artificial Intelligence“), seitsme päeva
libiseva keskmisena. Litsents CC BY 4.0: allikaks tuleb märkida Indeed Hiring Lab. Andmeid uuendatakse kord kuus.

Skript jätab alles iga riigi viimase päeva ja sama kuupäeva aasta varem ning kirjutab faili sisu/indeed-ai-osakaal.csv.
Kui viimane päev ei muutunud, jääb fail puutumata („loetud“ on päev, mil failis olev seis allikast loeti).
Käivita: python3 sait/lae_indeed.py
"""
import csv
import datetime
import io
import sys
import urllib.request
from pathlib import Path

FAIL = Path(__file__).resolve().parent / "sisu" / "indeed-ai-osakaal.csv"
URL = "https://raw.githubusercontent.com/hiring-lab/ai-tracker/main/AI_posting.csv"
LEHT = "https://github.com/hiring-lab/ai-tracker"
VEERUD = ("riik", "kuupaev", "osakaal", "aasta_varem_kuupaev", "aasta_varem", "loetud")
RIIGID = {"AU", "CA", "DE", "FR", "GB", "IE", "IT", "NL", "US"}


def _aasta_varem(paev):
    try:
        return paev.replace(year=paev.year - 1)
    except ValueError:  # 29. veebruar
        return paev.replace(year=paev.year - 1, day=28)


def seis(tekst):
    """CSV tekst → [{riik, kuupaev, osakaal, aasta_varem_kuupaev, aasta_varem}] iga riigi viimase päeva kohta.
    Viga, kui veerud on muutunud, mõni oodatud riik puudub või väärtus ei ole protsent."""
    read = list(csv.DictReader(io.StringIO(tekst)))
    if not read or any(v not in read[0] for v in ("date", "jobcountry", "AI_share_postings")):
        raise ValueError("Indeed AI Tracker: oodatud veerge date, jobcountry, AI_share_postings ei leitud")
    rr = {}
    for r in read:
        try:
            paev = datetime.date.fromisoformat(r["date"])
            v = float(r["AI_share_postings"])
        except ValueError:
            continue
        if not 0 <= v <= 100:
            raise ValueError(f"Indeed AI Tracker: {r['jobcountry']} {r['date']} väärtus {v} ei ole protsent")
        rr.setdefault(r["jobcountry"], {})[paev] = v
    puudu = RIIGID - set(rr)
    if puudu:
        raise ValueError(f"Indeed AI Tracker: riigid puuduvad: {sorted(puudu)}")
    out = []
    for g in sorted(rr):
        viimane = max(rr[g])
        varem = _aasta_varem(viimane)
        out.append({"riik": g, "kuupaev": viimane.isoformat(), "osakaal": round(rr[g][viimane], 2),
                    "aasta_varem_kuupaev": varem.isoformat() if varem in rr[g] else "",
                    "aasta_varem": round(rr[g][varem], 2) if varem in rr[g] else ""})
    return out


def loe(fail=FAIL):
    with open(fail, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def uuenda(tekst, fail=FAIL, tana=None):
    """Kirjutab seisu faili, kui see muutus. Tagastab True, kui fail muutus."""
    S = seis(tekst)
    if fail.exists():
        vana = [{k: r[k] for k in VEERUD[:-1]} for r in loe(fail)]
        if vana == [{k: str(r[k]) for k in VEERUD[:-1]} for r in S]:
            return False
    loetud = (tana or datetime.date.today()).isoformat()
    with open(fail, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=VEERUD, lineterminator="\n")
        w.writeheader()
        for r in S:
            w.writerow({**r, "loetud": loetud})
    return True


def main():
    with urllib.request.urlopen(URL, timeout=90) as v:
        tekst = v.read().decode("utf-8")
    muutus = uuenda(tekst)
    print("Indeed AI Tracker:", "uus seis kirjutatud" if muutus else "seis ei muutunud", FAIL.name)


if __name__ == "__main__":
    try:
        main()
    except Exception as viga:  # noqa: BLE001
        print(f"Indeed AI Tracker: laadimine ebaõnnestus ({viga}); eelmine fail jääb", file=sys.stderr)
        sys.exit(1)
