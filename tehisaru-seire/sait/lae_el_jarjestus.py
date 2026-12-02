"""ELi riikide aegread järjestuse muutuse graafikute jaoks (Kadri 7.11.2026: „see annab hea pildi muutusest ajas“).
Ring 19: lisaks kaks arvutatud osakaalu ettevõtluse töölauale (SUHTED); nende ELi keskmine on failis sisu/el-keskmised.json.

Kirjutab sisu/el-jarjestus.csv: iga näitaja kõik ELi riigid ja kõik avaldatud aastad Eurostatist.
Käivita: python3 sait/lae_el_jarjestus.py   (ec.europa.eu on lubatud võrgus)
"""
import csv
import json
import sys
import urllib.request
from pathlib import Path

SIIN = Path(__file__).resolve().parent
SISU = SIIN / "sisu"
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
# nimi: (tabel, päring, kirjeldus)
NAITAJAD = {
    "ettevotete-tehisaru-kasutus": ("isoc_eb_ai", "size_emp=GE10&unit=PC_ENT&nace_r2=C10-S951_X_K&indic_is=E_AI_TANY",
                                    "Tehisaru kasutavad ettevõtted, % vähemalt 10 hõivatuga ettevõtetest"),
    # Kadri 9.11.2026: inimeste kasutuse järjestus ajas; Eurostat mõõtis seda esimest korda 2025
    "inimeste-tehisaru-kasutus": ("isoc_ai_iaiu", "indic_is=I_IUAI&unit=PC_IND&ind_type=IND_TOTAL",
                                  "Generatiivset tehisaru kasutanud inimesed, % 16–74-aastastest"),
    "tootuse-maar": ("une_rt_a", "age=Y15-74&unit=PC_ACT&sex=T&sinceTimePeriod=2015",
                     "Töötuse määr, % tööjõust, 15–74-aastased"),
    # Ring 13 (Kadri 2.12.2026): analüüsilaual ainult IT valdkond ja ELi riikide pingeread tagasi
    "it-spetsialistid-tool": ("isoc_ai_iaiu", "indic_is=I_IUAIWP&unit=PC_IND&ind_type=ISCO_ICT",
                              "Tööl generatiivset tehisaru kasutanud IT-spetsialistid, % IT-spetsialistidest"),
    "ikt-spetsialistid": ("isoc_sks_itspt", "unit=PC_EMP&sinceTimePeriod=2015",
                          "IKT-spetsialistid, % hõivatutest"),
}
# Ring 19 (Kadri 2.12.2026 13:02 „Loo ettevõtluse andmete jaoks ka eraldi töölaud“): kaks osakaalu, mida Eurostat ise ei avalda.
# Osakaal = lugeja / nimetaja * 100 sama riigi ja aasta kohta. nimi: (tabel, ühine päring, mõõde, lugeja, nimetaja, kirjeldus)
SUHTED = {
    "mikrofirmade-hoive": ("sbs_sc_ovw", "indic_sbs=EMP_NR&nace_r2=B-S_X_O_S94", "size_emp", "0-9", "TOTAL",
                           "Kuni 9 hõivatuga ettevõtetes töötavad, % hõivatutest (tööstus, ehitus ja teenused, v.a avalik haldus)"),
    "uksi-tootavad": ("lfsa_egaps", "sex=T&age=Y15-74&unit=THS_PER&wstatus=EMP&wstatus=SELF_NS&sinceTimePeriod=2015", "wstatus",
                      "SELF_NS", "EMP", "Palgatöötajateta ettevõtjad, % hõivatutest, 15–74-aastased"),
}


def lae(tabel, paring):
    with urllib.request.urlopen(f"{API}{tabel}?format=JSON&{paring}", timeout=60) as v:
        d = json.load(v)
    geo = {i: g for g, i in d["dimension"]["geo"]["category"]["index"].items()}
    aeg = {i: a for a, i in d["dimension"]["time"]["category"]["index"].items()}
    n = len(aeg)
    margis = d.get("status") or {}  # Eurostati märge (u = väike valim, e = hinnang, b = aegrea katkestus)
    read = [(geo[int(k) // n], int(aeg[int(k) % n]), v, margis.get(k, "")) for k, v in d["value"].items()]
    return read, d.get("updated", "")[:10]


def lae_suhe(tabel, paring, moode, lugeja, nimetaja):
    """Osakaal lugeja / nimetaja * 100 iga riigi ja aasta kohta. Märge tuleb lugejalt või nimetajalt (mõlemad, kui erinevad)."""
    with urllib.request.urlopen(f"{API}{tabel}?format=JSON&{paring}", timeout=60) as v:
        d = json.load(v)
    ids, suurus = d["id"], d["size"]
    kat = [{i: k for k, i in d["dimension"][m]["category"]["index"].items()} for m in ids]
    margis = d.get("status") or {}
    vaartus = {}
    for k, x in d["value"].items():
        n, pos = int(k), []
        for s in reversed(suurus):
            pos.append(n % s)
            n //= s
        kood = dict(zip(ids, (kat[j][i] for j, i in enumerate(reversed(pos)))))
        vaartus[(kood["geo"], int(kood["time"]), kood[moode])] = (x, margis.get(k, ""))
    read = []
    for (g, a, m), (x, mg) in vaartus.items():
        if m != lugeja or (g, a, nimetaja) not in vaartus:
            continue
        y, my = vaartus[(g, a, nimetaja)]
        if y:
            read.append((g, a, round(x / y * 100, 2), ",".join(sorted({mg, my} - {""}))))
    return read, d.get("updated", "")[:10]


def main():
    sys.path.insert(0, str(SIIN))
    import andmekiht
    el = set(andmekiht.lae()["el_riigid"])
    keskmised = {}
    with open(SISU / "el-jarjestus.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["naitaja", "geo", "aasta", "vaartus", "tabel", "kirjeldus", "uuendatud", "margis"])
        for nimi, (tabel, paring, kirjeldus) in NAITAJAD.items():
            read, uuendatud = lae(tabel, paring)
            read = sorted(r for r in read if r[0] in el)
            if not read:
                sys.exit(f"{tabel}: Eurostat ei andnud ridu")
            for g, a, v, m in read:
                w.writerow([nimi, g, a, v, tabel, kirjeldus, uuendatud, m])
            print(nimi, len(read), "rida, uuendatud", uuendatud)
        for nimi, (tabel, paring, moode, lugeja, nimetaja, kirjeldus) in SUHTED.items():
            read, uuendatud = lae_suhe(tabel, paring + "&geo=EU27_2020" + "".join(f"&geo={g}" for g in sorted(el)), moode, lugeja, nimetaja)
            # ELi keskmine (EU27_2020; Eurostati „EL“ on Kreeka) läheb eraldi faili, et see ei saaks pingereas kohta
            keskmised[nimi] = {str(a): v for g, a, v, _ in sorted(read) if g == "EU27_2020"}
            read = sorted(r for r in read if r[0] in el)
            if not read:
                sys.exit(f"{tabel}: Eurostat ei andnud ridu")
            for g, a, v, m in read:
                w.writerow([nimi, g, a, v, tabel, kirjeldus, uuendatud, m])
            print(nimi, len(read), "rida, uuendatud", uuendatud)
    if any(not v for v in keskmised.values()):
        sys.exit("EU27_2020 keskmine puudub")
    (SISU / "el-keskmised.json").write_text(json.dumps(keskmised, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
