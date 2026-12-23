"""IKT õpe ja noored IKT-spetsialistid (ploki „Kas IT-d tasub õppida?“ andmed; Kadri otsus A4, 21.12.2026).

Kaks ametlikku rida, mida lehel ei liideta ega panda samale teljele:
- Statistikaamet HT301: kõrghariduse vastuvõetud, õppijad ja lõpetajad IKT õppevaldkonnas (F06) ja kõigis
  õppevaldkondades kokku, õppetasemete kaupa. Vastuvõetute ja õppijate aasta on õppeaasta algus (2025 = 2025/26),
  lõpetajate aasta on õppeaasta lõpp (2025 = 2024/25). Alates 2023/24 loetakse vastuvõetuks ka need, kes ei alusta
  1. kursuselt, seepärast ei võrrelda vastuvõetute arvu varasemate aastatega.
- Eurostat isoc_sks_itspa: hõivatud IKT-spetsialistid vanuserühmas 15–34 ja 35–74, tuhandetes, koos märgetega
  (e = hinnang, b = aegrea katkestus). Eurostati määratlus on laiem kui Statistikaameti TT2109 ametirühm 25,
  nii et neid arve ei võrrelda saidi IKT tippspetsialistide arvuga.

Kirjutab sisu/ikt-ope.csv. Allika read saavad uue kuupäeva ainult siis, kui selle allika arvud muutusid. Kui üks
päring ebaõnnestub, jäävad selle allika read eelmise seisuga.
Käivita: python3 sait/lae_ikt_ope.py   (andmed.stat.ee ja ec.europa.eu on lubatud võrgus)
"""
import csv
import json
import re
import sys
import urllib.request
from pathlib import Path

FAIL = Path(__file__).resolve().parent / "sisu" / "ikt-ope.csv"
VALJAD = ["allikas", "tabel", "naitaja", "ryhm", "tase", "aasta", "vaartus", "marge", "uuendatud"]
SA_API = "https://andmed.stat.ee/api/v1/et/stat/"
SA_KAUST = "sotsiaalelu/haridus/kergharidus"
SA_TABEL = "HT301"
ES_TABEL = "isoc_sks_itspa"
ES_URL = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/" + ES_TABEL
          + "?format=JSON&geo=EE&unit=THS_PER&sinceTimePeriod=2015")
NAITAJAD = {"ENTR": "vastuvoetud", "ENRL": "oppijad", "GRAD": "lopetajad"}
RYHMAD = {"F06": "ikt", "TOTAL": "koik"}
TASEMED = {"FE_ED_HIGH": "kokku", "FE_ED665_PROF": "rakendus", "FE_ED665_BACH": "bakalaureus",
           "FE_ED766": "integreeritud", "FE_ED767": "magister", "FE_ED864": "doktor"}
VANUSED = ("Y15-34", "Y35-74")
MIN_AASTAID = 5
KP = re.compile(r"\d{4}-\d{2}-\d{2}")


def _json(url, paring=None):
    keha = json.dumps(paring).encode() if paring else None
    pais = {"Accept": "application/json"}
    if keha:
        pais["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, data=keha, headers=pais), timeout=60) as v:
        return json.load(v)


def lahtrid(d):
    """JSON-stat 2.0 vastuse lahtrid: ({mõõde: kood}, väärtus, märge). Statistikaamet annab väärtused loendina,
    Eurostat hõreda sõnastikuna; tühjad lahtrid jäävad välja."""
    dims, suurus = d["id"], d["size"]
    jrk = {k: sorted(d["dimension"][k]["category"]["index"], key=d["dimension"][k]["category"]["index"].get) for k in dims}
    vaartused, margid = d["value"], d.get("status") or {}
    kokku = 1
    for n in suurus:
        kokku *= n
    for i in range(kokku):
        v = vaartused[i] if isinstance(vaartused, list) else vaartused.get(str(i))
        if v is None:
            continue
        j, idx = i, {}
        for k, n in reversed(list(zip(dims, suurus))):
            idx[k] = jrk[k][j % n]
            j //= n
        m = margid[i] if isinstance(margid, list) else margid.get(str(i), "")
        yield idx, v, m or ""


def sa_paring():
    def valik(kood, vaartused):
        return {"code": kood, "selection": {"filter": "item", "values": list(vaartused)}}
    return {"query": [valik("Näitaja", NAITAJAD), valik("Sugu", ["T"]), valik("Emakeel", ["TOTAL"]),
                      valik("Õppevaldkond/õppesuund", RYHMAD), valik("Õppetase", TASEMED)],
            "response": {"format": "json-stat2"}}


def sa_read(d):
    """HT301 vastusest read (naitaja, ryhm, tase, aasta, väärtus, märge). Viga, kui IKT lõpetajate rida on lühike."""
    read = []
    for idx, v, _ in lahtrid(d):
        read.append((NAITAJAD[idx["Näitaja"]], RYHMAD[idx["Õppevaldkond/õppesuund"]], TASEMED[idx["Õppetase"]],
                     int(idx["Vaatlusperiood"]), int(v), ""))
    read.sort()
    for naitaja in NAITAJAD.values():
        aastad = [r[3] for r in read if r[:3] == (naitaja, "ikt", "kokku")]
        if len(aastad) < MIN_AASTAID or aastad != list(range(aastad[0], aastad[-1] + 1)):
            raise ValueError(f"{SA_TABEL}: IKT rida „{naitaja}“ on lühike või auguga ({aastad})")
    return read


def sa_kuupaev(loend):
    """Tabelikausta loendist tabeli „updated“ kuupäev (json-stat2 vastuse „updated“ ei ole tabeli uuendamise aeg)."""
    for x in loend:
        if x.get("id", "").upper() == SA_TABEL + ".PX":
            kp = (x.get("updated") or "")[:10]
            if KP.fullmatch(kp):
                return kp
    raise ValueError(f"Statistikaamet {SA_TABEL}: tabelit või kuupäeva ei leitud")


def es_read(d):
    """Eurostati vastusest read (hoivatud, vanuserühm, „“, aasta, tuhat, märge). Mõlemal rühmal peab olema uusim aasta."""
    read = sorted(("hoivatud", idx["age"], "", int(idx["time"]), float(v), m)
                  for idx, v, m in lahtrid(d) if idx.get("unit") == "THS_PER" and idx.get("age") in VANUSED)
    viimane = {a: max((r[3] for r in read if r[1] == a), default=0) for a in VANUSED}
    if len(set(viimane.values())) != 1 or not all(viimane.values()) or len(read) < 2 * MIN_AASTAID:
        raise ValueError(f"Eurostat {ES_TABEL}: vanuserühmade read on lühikesed või eri pikkusega ({viimane})")
    return read


def es_kuupaev(d):
    kp = (d.get("updated") or "")[:10]
    if not KP.fullmatch(kp):
        raise ValueError(f"Eurostat {ES_TABEL}: väli „updated“ puudub")
    return kp


def _voti(r):
    return (r["naitaja"], r["ryhm"], r["tase"], int(r["aasta"]))


def uus_seis(vanad, leitud):
    """vanad: CSV read. leitud: {(allikas, tabel): (read, kuupäev)} nende allikate kohta, mille päring õnnestus.
    Tagastab uued CSV read või None, kui ühegi allika arvud ei muutunud. Allikas, mida seekord ei leitud või mille
    arvud on samad, jääb vanade ridade ja vana kuupäevaga."""
    uued, muutus = [], False
    allikad = sorted({(r["allikas"], r["tabel"]) for r in vanad} | set(leitud))
    for a in allikad:
        endised = [r for r in vanad if (r["allikas"], r["tabel"]) == a]
        if a not in leitud:
            uued += endised
            continue
        read, kuupaev = leitud[a]
        seis = {_voti(r): (float(r["vaartus"]), r["marge"]) for r in endised}
        if seis == {(n, g, t, y): (float(v), m) for n, g, t, y, v, m in read}:
            uued += endised
            continue
        muutus = True
        uued += [{"allikas": a[0], "tabel": a[1], "naitaja": n, "ryhm": g, "tase": t, "aasta": y, "vaartus": v,
                  "marge": m, "uuendatud": kuupaev} for n, g, t, y, v, m in read]
    return uued if muutus else None


def main():
    leitud, vead = {}, []
    try:
        d = _json(SA_API + SA_KAUST + "/" + SA_TABEL + ".px", sa_paring())
        leitud[("Statistikaamet", SA_TABEL)] = (sa_read(d), sa_kuupaev(_json(SA_API + SA_KAUST)))
    except Exception as viga:  # üks allikas ei tohi teist kinni hoida
        vead.append(f"Statistikaamet {SA_TABEL}: {viga}")
    try:
        d = _json(ES_URL)
        leitud[("Eurostat", ES_TABEL)] = (es_read(d), es_kuupaev(d))
    except Exception as viga:
        vead.append(f"Eurostat {ES_TABEL}: {viga}")
    vanad = []
    if FAIL.exists():
        with open(FAIL, encoding="utf-8") as f:
            vanad = list(csv.DictReader(f))
    uued = uus_seis(vanad, leitud)
    if uued is None:
        print(f"IKT õpe: muutust pole ({len(vanad)} rida)")
    else:
        with open(FAIL, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=VALJAD)
            w.writeheader()
            w.writerows(uued)
        print(f"IKT õpe: {len(uued)} rida kirjutatud")
    if vead:
        sys.exit("; ".join(vead))


if __name__ == "__main__":
    main()
