"""E-residentide Eesti ettevõtted (ring 6; Kadri 1.12.2026: „kui on eri näitajad siis kõik peaks olema esindatud“).

Allikas on e-residentsuse programmi avalik andmelaud https://www.e-resident.gov.ee/dashboard/ (programmi viib ellu
Ettevõtluse ja Innovatsiooni Sihtasutus). Andmefaili ega API-t ei ole: arvud on lehe HTML-is Next.js-i voos
(self.__next_f.push), plokis "statistics". Enne oli lehel ERR Newsi vahendatud arv; nüüd tuleb arv algallikast.

Kirjutab sisu/e-residentsus.json:
  kuud      {"2015-02": 5, …}: ettevõtete koguarv kuu ESIMESE päeva seisuga
  kokku     andmelaua päises olev koguarv (peab võrduma rea viimase väärtusega)
  riigid    [{riik, e_residente, ettevotteid}]: kodakondsuse järgi, kogu programmi aeg
  alad      [{nimi, arv}]: tegevusala järgi, kogu programmi aeg (summa võrdub koguarvuga)
  uuendatud andmelaua enda uuendamise päev; loetud = päev, mil seire lehte luges

Kuu silt tähendab kuu algust, mitte lõppu. Kontrollitud 1.12.2026 kolmel viisil:
  1) jaanuarist jaanuarini annab rida 2025. aasta kohta 5560 ja 2024. aasta kohta 4824; programm ise teatas
     5556 (6.02.2026) ja 4818 (27.05.2026). Detsembrist detsembrini tuleks 5500 ja 4751;
  2) 1. jaanuarist 1. augustini 2026 annab rida 4216 ja kasvu 35,9%; programmi teade 15.09.2026 ütles
     „üle 4200“ ja „umbes 36%“;
  3) päise arv „uusi ettevõtteid eelmisel kuul“ võrdub rea kahe viimase väärtuse vahega.

Kasutajaagenti ei seata (projekti reegel). Kui leht ei vasta või selle ülesehitus muutub, jääb eelmine fail alles.
Käivita: python3 sait/lae_e_residentsus.py
"""
import datetime
import json
import re
import sys
import urllib.request
from pathlib import Path

URL = "https://www.e-resident.gov.ee/dashboard/"
SISU = Path(__file__).resolve().parent / "sisu"
VALJUND = SISU / "e-residentsus.json"
P_KUUD = "number-of-estonian-companies-established-by-e-residents"
P_RIIGID = "search-e-residency-numbers-by-country"
P_ALAD = "field-of-activity-of-estonian-companies-established-by-e-residents"
P_PAIS = "top-figures"
PAISE_RIDA = "Number of Estonian companies established by e-residents"
PAISE_KUU = "New Estonian companies established by e-residents last month"


def lahti(html):
    """Lehe HTML → plokk "statistics" ({"update_time": …, "entries": {…}})."""
    tykid = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', html, re.S)
    if not tykid:
        raise ValueError("lehel ei ole Next.js-i andmevoogu")
    voog = "".join(json.loads('"' + t + '"') for t in tykid)
    algus = voog.find('"statistics":{"update_time"')
    if algus < 0:
        raise ValueError("andmevoos ei ole plokki statistics")
    return json.JSONDecoder().raw_decode(voog[algus + len('"statistics":'):])[0]


def teisenda(S, tana=None):
    E = S["entries"]
    kuud = {x["date"][:7]: int(x["nr of companies"]) for x in E[P_KUUD]}
    pais = {x["names"]: x["values"] for x in E.get(P_PAIS, [])}
    riigid = [{"riik": x["citizenship"], "e_residente": int(x.get("e-residents") or 0), "ettevotteid": int(x["number of companies"])}
              for x in E[P_RIIGID] if x.get("number of companies")]
    # üks rida on allikas ilma nimeta (tegevusala määramata): see jääb loendisse, et summa võrduks koguarvuga
    alad = [{"nimi": x.get("Description") or "", "arv": int(x["value"])} for x in E[P_ALAD] if x.get("value")]
    return {"url": URL, "uuendatud": S["update_time"][:10], "loetud": (tana or datetime.date.today()).isoformat(),
            "kuud": {k: kuud[k] for k in sorted(kuud)}, "kokku": pais.get(PAISE_RIDA), "eelmisel_kuul": pais.get(PAISE_KUU),
            "riigid": sorted(riigid, key=lambda r: (-r["ettevotteid"], r["riik"])),
            "alad": sorted(alad, key=lambda r: (-r["arv"], r["nimi"]))}


def _kuu_jarel(k):
    a, m = int(k[:4]), int(k[5:])
    return f"{a + (m == 12)}-{m % 12 + 1:02d}"


def kontroll(T):
    """Lehe laused eeldavad neid omadusi; kui mõni ei kehti, jääb eelmine fail alles."""
    kuud = T["kuud"]
    k = sorted(kuud)
    if len(k) < 100:
        raise ValueError("kuurida on lühike")
    if any(_kuu_jarel(a) != b for a, b in zip(k, k[1:])):
        raise ValueError("kuureas on auk")
    if any(kuud[a] > kuud[b] for a, b in zip(k, k[1:])):
        raise ValueError("koguarv väheneb: rida ei ole enam kumulatiivne")
    if T["kokku"] is not None and T["kokku"] != kuud[k[-1]]:
        raise ValueError("päise koguarv ei võrdu rea viimase väärtusega: kuu sildi tähendus võib olla muutunud")
    if T["eelmisel_kuul"] is not None and T["eelmisel_kuul"] != kuud[k[-1]] - kuud[k[-2]]:
        raise ValueError("päise „eelmisel kuul“ ei võrdu rea viimase vahega: kuu sildi tähendus võib olla muutunud")
    if len(T["riigid"]) < 50 or len(T["alad"]) < 20:
        raise ValueError("riikide või tegevusalade loend on lühike")
    if abs(sum(r["arv"] for r in T["alad"]) - kuud[k[-1]]) > 0.01 * kuud[k[-1]]:
        raise ValueError("tegevusalade summa ei võrdu ettevõtete koguarvuga")
    datetime.date.fromisoformat(T["uuendatud"])


def lae():
    with urllib.request.urlopen(URL, timeout=90) as r:
        return teisenda(lahti(r.read().decode("utf-8")))


if __name__ == "__main__":
    try:
        T = lae()
        kontroll(T)
    except Exception as viga:  # noqa: BLE001
        print(f"HOIATUS e-residentsuse andmelaud jäi eelmise seisuga: {viga}", file=sys.stderr)
        sys.exit(1)
    VALJUND.write_text(json.dumps(T, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    viimane = max(T["kuud"])
    print(f"e-residentsus.json: {T['kuud'][viimane]} ettevõtet seisuga {viimane}-01, andmelaud uuendatud {T['uuendatud']}, "
          f"{len(T['riigid'])} riiki, {len(T['alad'])} tegevusala")
