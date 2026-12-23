"""CV.ee kuulutuste loend kontrollijale ja lugejale (Kadri otsus 23.12.2026: „Salvesta kuulutuste numbrid“).

Koguja (tooelu-seire/uuendus/ai_tood.py) kirjutab faili sait/sisu/cv-kuulutused.csv: üks rida kuulutuse kohta, ilma
kuulutuse teksti, pealkirja ja tööandjata. Siin loetakse saidi arvud loendist uuesti kokku. Link loendile läheb arvu
juurde ainult siis, kui kõik arvud klapivad; muidu näeks lugeja arvu kõrval teise päeva kuulutusi.
"""
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

FAIL = Path(__file__).resolve().parent.parent / "sait" / "sisu" / "cv-kuulutused.csv"
URL = "https://github.com/kadrik6/ai-work-observatory/blob/main/tehisaru-seire/sait/sisu/cv-kuulutused.csv"
NIMI = "loetud kuulutuste loend"


def _osad(t):
    return [x for x in t.split("; ") if x]


def loe(fail=None):
    fail = Path(fail or FAIL)
    if not fail.exists():
        return None
    with fail.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def erinevused(read, K):
    """Arvud, mis loendist kokku lugedes ei klapi koguja kokkuvõttega K (ai-tookuulutused.json): [(mis, loend, kokkuvõte)]."""
    O = K["oskused"]
    loetavad = [r for r in read if r["loetav"] == "jah"]
    oskus = Counter(o for r in loetavad for o in _osad(r["oskused"]))
    alal, alal_loetav, alal_oskus, susteem = Counter(), Counter(), Counter(), Counter()
    for r in read:
        for v in _osad(r["valdkonnad"]):
            alal[v] += 1
            if r["loetav"] == "jah":
                alal_loetav[v] += 1
                alal_oskus.update((v, o) for o in _osad(r["oskused"]))
        susteem.update(_osad(r["susteemid"]))
    paarid = [("kuulutusi", len(read), O["kuulutusi"]), ("loetavaid", len(loetavad), O["loetavaid"])]
    paarid += [(r["nimi"], oskus[r["nimi"]], r["kuulutusi"]) for r in O["oskused"]]
    for f in O.get("valdkonniti") or []:
        paarid += [(f["nimi"], alal[f["nimi"]], f["kuulutusi"]), (f"{f['nimi']}, loetavad", alal_loetav[f["nimi"]], f["loetavaid"])]
        paarid += [(f"{f['nimi']}: {r['nimi']}", alal_oskus[(f["nimi"], r["nimi"])], r["kuulutusi"]) for r in f["oskused"]]
    paarid += [(s["nimi"], susteem[s["nimi"]], s["kuulutusi"]) for s in (K.get("it_toovahendid") or {}).get("susteemid", [])]
    return [p for p in paarid if p[1] != p[2]]


def allikas(A, fail=None):
    """(nimi, link) arvu kõrvale või tühi paar, kui loendit ei ole või see ei klapi arvudega."""
    read, K = loe(fail), A.get("ai_kuulutused") or {}
    if not read or not K.get("oskused"):
        return ()
    vead = erinevused(read, K)
    if vead:
        print(f"HOIATUS: cv-kuulutused.csv ei klapi arvudega ({len(vead)} erinevust, esimene {vead[0]}); link jääb välja")
        return ()
    return (NIMI, URL)


def proov(read, oskus, n, seeme):
    """n juhuslikku kuulutust, kus oskus leiti, ja n loetavat kuulutust, kus ei leitud (valepositiivsed ja vahele jäänud)."""
    juhus = random.Random(seeme)
    loetavad = [r for r in read if r["loetav"] == "jah"]
    leitud = [r["kuulutus"] for r in loetavad if oskus in _osad(r["oskused"]) + _osad(r["susteemid"])]
    ilma = [r["kuulutus"] for r in loetavad if oskus not in _osad(r["oskused"]) + _osad(r["susteemid"])]
    return juhus.sample(leitud, min(n, len(leitud))), juhus.sample(ilma, min(n, len(ilma)))


if __name__ == "__main__":  # kontrollijale: python3 sait2/kuulutuste_loend.py [OSKUS] [MITU] [SEEME]
    oskus, n, seeme = (sys.argv[1:] + ["Tehisaru", "10", "1"][len(sys.argv) - 1:])[:3]
    read = loe()
    if not read:
        sys.exit("Faili sait/sisu/cv-kuulutused.csv ei ole veel: see tuleb järgmise andmeuuendusega")
    vead = erinevused(read, json.loads(FAIL.with_name("ai-tookuulutused.json").read_text(encoding="utf-8")))
    print("Arvud klapivad loendiga" if not vead else f"EI KLAPI: {vead}")
    for pealkiri, lingid in zip((f"Loend ütleb, et kuulutus nimetab: {oskus}", f"Loend ütleb, et ei nimeta: {oskus}"),
                                proov(read, oskus, int(n), seeme)):
        print(pealkiri, *lingid, sep="\n  ")
