"""Tarkvaraarenduse töökuulutused suurtel turgudel: Indeed Hiring Lab Job Postings Index (ring 17, Kadri kaart 2.12.2026).

Indeed Hiring Lab avaldab GitHubis (https://github.com/hiring-lab/job_postings_tracker) iga päeva kohta indeksi:
hooajaliselt kohandatud kuulutuste arv seitsme päeva libiseva keskmisena, 1. veebruar 2020 = 100. Litsents CC BY 4.0:
allikaks tuleb märkida Indeed Hiring Lab. Andmeid uuendatakse kord nädalas.

Skript loeb iga riigi kohta kaks rida: kõik kuulutused (aggregate_job_postings_XX.csv, SA, total postings) ja
valdkonna „Software Development“ kuulutused (job_postings_by_sector_XX.csv, total postings). Alles jääb iga kuu esimene
päev, viimane päev ja sama päev aasta varem. Fail: sisu/indeed-tarkvara.csv. Kui seis ei muutunud, jääb fail puutumata.
Käivita: python3 sait/lae_indeed_tarkvara.py
"""
import csv
import datetime
import io
import sys
import urllib.request
from pathlib import Path

FAIL = Path(__file__).resolve().parent / "sisu" / "indeed-tarkvara.csv"
BAAS = "https://raw.githubusercontent.com/hiring-lab/job_postings_tracker/master"
LEHT = "https://github.com/hiring-lab/job_postings_tracker"
VEERUD = ("riik", "kuupaev", "sari", "indeks", "loetud")
# Riigid, mille kohta Indeed avaldab valdkondade read (Iirimaa kohta ei avalda; Hollandit hoidlas pole)
RIIGID = ("US", "GB", "DE", "FR", "CA", "AU")
VALDKOND = "Software Development"
SARJAD = ("koik", "tarkvara")


def _paevad(tekst, veerg, valdkond=None):
    """{päev: indeks} ühe CSV kohta; ainult „total postings“ ja soovi korral üks valdkond."""
    read = list(csv.DictReader(io.StringIO(tekst)))
    if not read or any(v not in read[0] for v in ("date", "variable", veerg)):
        raise ValueError(f"Indeed Job Postings Index: oodatud veerge date, variable, {veerg} ei leitud")
    out = {}
    for r in read:
        if r["variable"] != "total postings" or (valdkond and r.get("display_name") != valdkond):
            continue
        try:
            out[datetime.date.fromisoformat(r["date"])] = float(r[veerg])
        except ValueError:
            continue
    if not out:
        raise ValueError(f"Indeed Job Postings Index: rida puudub ({valdkond or 'kõik kuulutused'})")
    return out


def _aasta_varem(paev):
    try:
        return paev.replace(year=paev.year - 1)
    except ValueError:  # 29. veebruar
        return paev.replace(year=paev.year - 1, day=28)


def valik(paevad):
    """Iga kuu esimene olemasolev päev, kõige viimane päev ja sama päev aasta varem (kui olemas), ajajärjekorras."""
    kuud = {}
    for p in sorted(paevad):
        kuud.setdefault((p.year, p.month), p)
    viimane = max(paevad)
    vv = sorted((set(kuud.values()) | {viimane, _aasta_varem(viimane)}) & set(paevad))
    return [(p, paevad[p]) for p in vv]


def seis(tekstid):
    """tekstid: {(riik, sari): csv tekst} → read [{riik, kuupaev, sari, indeks}]. Viga, kui riik või sari puudub
    või kui sarja viimased päevad ei klapi (kõik ja tarkvara peavad lõppema samal päeval)."""
    out = []
    for g in RIIGID:
        lopp = {}
        for s in SARJAD:
            if (g, s) not in tekstid:
                raise ValueError(f"Indeed Job Postings Index: {g} {s} puudub")
            pp = (_paevad(tekstid[(g, s)], "indeed_job_postings_index_SA") if s == "koik"
                  else _paevad(tekstid[(g, s)], "indeed_job_postings_index", VALDKOND))
            for p, v in valik(pp):
                if not 0 < v < 1000:
                    raise ValueError(f"Indeed Job Postings Index: {g} {s} {p} indeks {v} ei ole usutav")
                out.append({"riik": g, "kuupaev": p.isoformat(), "sari": s, "indeks": round(v, 2)})
            lopp[s] = max(pp)
        if lopp["koik"] != lopp["tarkvara"]:
            raise ValueError(f"Indeed Job Postings Index: {g} sarjad lõpevad eri päeval {lopp}")
    return out


def loe(fail=FAIL):
    with open(fail, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def uuenda(tekstid, fail=FAIL, tana=None):
    """Kirjutab seisu faili, kui see muutus. Tagastab True, kui fail muutus."""
    S = seis(tekstid)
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
    tekstid = {}
    for g in RIIGID:
        for s, nimi in (("koik", f"aggregate_job_postings_{g}.csv"), ("tarkvara", f"job_postings_by_sector_{g}.csv")):
            with urllib.request.urlopen(f"{BAAS}/{g}/{nimi}", timeout=120) as v:
                tekstid[(g, s)] = v.read().decode("utf-8")
    muutus = uuenda(tekstid)
    print("Indeed Job Postings Index:", "uus seis kirjutatud" if muutus else "seis ei muutunud", FAIL.name)


if __name__ == "__main__":
    try:
        main()
    except Exception as viga:  # noqa: BLE001
        print(f"Indeed Job Postings Index: laadimine ebaõnnestus ({viga}); eelmine fail jääb", file=sys.stderr)
        sys.exit(1)
