"""Ettevõtlusega alustajad (Kadri 28.11.2026: „kuhu inimesed liiguvad ja millesse nad energia panevad“; ploki valik
„Jah, lisa Töö lehele“). Uurimus ja allikad: projekti kaust seire-leiud/uued-ettevotted (LOE-MIND.md).

Kirjutab sisu/ettevotlus.json:
  tt217   Statistikaamet TT217 (tööjõu-uuring, aasta): ettevõtjad palgatöötajateta ja palgatöötajatega, tuhat ja % hõivatutest
  tt2170  Statistikaamet TT2170 (tööjõu-uuring, kvartal): üksikettevõtjad ja hõivatud, tuhat. Värske signaal aasta sees
          (ring 6, 1.12.2026): aastatabel TT217 näitab viimasena lõppenud aastat
  sbs     Eurostat sbs_sc_ovw: hõivatud ettevõtte suurusklassi järgi (EE, EL, FI, LV, LT)
  teine   Eurostat lfsa_e2gps ja lfsa_egaps: palgatöötajad, kelle teine töö on ettevõtja, tuhat, ja kõik hõivatud
  er033   Statistikaamet ER033: registreeritud uued ettevõtted kvartalis (kokku, info ja side, programmeerimine)
  tks05   Statistikaamet TKS05: aasta jooksul asutatud Eesti osanikega ettevõtted ja naiste osalusega ettevõtete osa, %
  esgan2  Eurostat lfsa_esgan2: ettevõtjad tegevusala järgi, tuhat
Iga tabeli juures on allika uuendamise kuupäev. ER034/ER061U sünde ei kasutata (2021. aasta metoodika murrang).
Käivita: python3 sait/lae_ettevotlus.py   (andmed.stat.ee ja ec.europa.eu on lubatud võrgus)
"""
import datetime
import itertools
import json
import sys
import urllib.request
from pathlib import Path

SA = "https://andmed.stat.ee/api/v1/et/stat/"
ES = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
SISU = Path(__file__).resolve().parent / "sisu"
VALJUND = SISU / "ettevotlus.json"


def _read(d):
    """json-stat2 → (read [{mõõde: kood, …, "v": väärtus}], uuendatud)."""
    ids = d["id"]
    cats = []
    for i in ids:
        idx = d["dimension"][i]["category"]["index"]
        cats.append(sorted(idx, key=lambda k: idx[k]) if isinstance(idx, dict) else idx)
    v = d["value"]
    out = []
    for n, c in enumerate(itertools.product(*cats)):
        x = v[n] if isinstance(v, list) else v.get(str(n))
        if x is not None:
            out.append(dict(zip(ids, c), v=x))
    return out, (d.get("updated") or "")[:10]


def _json(url, keha=None):
    req = urllib.request.Request(url, data=json.dumps(keha).encode() if keha else None,
                                 headers={"Content-Type": "application/json"} if keha else {})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def sa(path, valik):
    keha = {"query": [{"code": k, "selection": {"filter": "all" if v == "*" else "item", "values": ["*"] if v == "*" else v}}
                      for k, v in valik.items()], "response": {"format": "json-stat2"}}
    read, _ = _read(_json(SA + path, keha))
    # avaldamise kuupäev tuleb otsingust (json-stat2 „updated“ on tühi väärtus 9999-12-31; nagu lae_vabad.py)
    tabel = path.rsplit("/", 1)[1].split(".")[0]
    otsing = _json(SA + "?query=" + tabel)
    return read, next((x["published"][:10] for x in otsing if x["id"].upper().startswith(tabel.upper() + ".")), "")


def es(q):
    return _read(_json(ES + q))


def lae():
    T = {}
    r, u = sa("sotsiaalelu/tooturg/heivatud/aastastatistika/TT217.PX",
              {"Näitaja": "*", "Isikute rühm": ["IND_TOTAL"], "Tööalane seisund": ["SELF_NS", "SELF_S", "EMP"], "Vaatlusperiood": "*"})
    a = {}
    for x in r:
        a.setdefault(x["Vaatlusperiood"], {})[f'{x["Tööalane seisund"]}_{"pc" if x["Näitaja"] == "EMP_PC_ES" else "nr"}'] = x["v"]
    T["tt217"] = {"uuendatud": u, "url": "https://andmed.stat.ee/et/stat/sotsiaalelu__tooturg__heivatud__aastastatistika/TT217.PX",
                  "aastad": {k: a[k] for k in sorted(a) if "SELF_NS_pc" in a[k]}}

    r, u = sa("sotsiaalelu/tooturg/heivatud/luhiajastatistika/TT2170.px",
              {"Näitaja": ["EMP_NR"], "Tööalane seisund": ["SELF_NS", "EMP"], "Vaatlusperiood": "*"})
    k = {}
    for x in r:
        if x["Vaatlusperiood"] >= "2023Q1":
            k.setdefault(x["Vaatlusperiood"], {})[x["Tööalane seisund"]] = x["v"]
    T["tt2170"] = {"uuendatud": u, "url": "https://andmed.stat.ee/et/stat/sotsiaalelu__tooturg__heivatud__luhiajastatistika/TT2170.px",
                   "kvartalid": {q: k[q] for q in sorted(k) if "SELF_NS" in k[q] and "EMP" in k[q]}}

    r, u = es("sbs_sc_ovw?geo=EE&geo=EU27_2020&geo=FI&geo=LV&geo=LT&indic_sbs=EMP_NR&nace_r2=B-S_X_O_S94&format=JSON&lang=EN")
    s = {}
    for x in r:
        s.setdefault(x["geo"], {}).setdefault(x["time"], {})[x["size_emp"]] = x["v"]
    T["sbs"] = {"uuendatud": u, "url": "https://ec.europa.eu/eurostat/databrowser/view/sbs_sc_ovw/default/table", "riigid": s}

    r, u = es("lfsa_e2gps?geo=EE&geo=EU27_2020&sex=T&age=Y15-74&wstatus=SAL&wstatus2=SELF&format=JSON&lang=EN&sinceTimePeriod=2010")
    r2, u2 = es("lfsa_egaps?geo=EE&geo=EU27_2020&sex=T&age=Y15-74&wstatus=EMP&format=JSON&lang=EN&sinceTimePeriod=2010")
    t = {}
    for x in r:
        t.setdefault(x["time"], {})[f'{x["geo"]}_sal_self'] = x["v"]
    for x in r2:
        t.setdefault(x["time"], {})[f'{x["geo"]}_emp'] = x["v"]
    T["teine"] = {"uuendatud": max(u, u2), "url": "https://ec.europa.eu/eurostat/databrowser/view/lfsa_e2gps/default/table",
                  "aastad": {k: t[k] for k in sorted(t)}}

    r, u = sa("majandus/majandusuksused/ettevetluse-demograafia/ER033.px",
              {"Näitaja": ["BURE"], "Tegevusala": ["TOTAL", "J", "J62"], "Vaatlusperiood": "*"})
    q = {}
    for x in r:
        q.setdefault(x["Vaatlusperiood"], {})[x["Tegevusala"]] = x["v"]
    T["er033"] = {"uuendatud": u, "url": "https://andmed.stat.ee/et/stat/majandus__majandusuksused__ettevetluse-demograafia/ER033.px",
                  "kvartalid": {k: q[k] for k in sorted(q)}}

    r, u = sa("sotsiaalelu/tooelukvaliteet/sooline-vordsus/TKS05.PX", {"Aasta": "*", "Asutaja/Sugu": ["1"], "Näitaja": ["1"]})
    # Ring 19 (ettevõtluse töölaud): naiste enamusosalusega ettevõtete osa (Asutaja/Sugu 3 = „Naised“, Näitaja 2 = osatähtsus, %)
    rn, _ = sa("sotsiaalelu/tooelukvaliteet/sooline-vordsus/TKS05.PX", {"Aasta": "*", "Asutaja/Sugu": ["3"], "Näitaja": ["2"]})
    T["tks05"] = {"uuendatud": u, "url": "https://andmed.stat.ee/et/stat/sotsiaalelu__tooelukvaliteet__sooline-vordsus/TKS05.PX",
                  "aastad": {x["Aasta"]: x["v"] for x in sorted(r, key=lambda x: x["Aasta"])},
                  "naised_pc": {x["Aasta"]: x["v"] for x in sorted(rn, key=lambda x: x["Aasta"])}}

    r, u = es("lfsa_esgan2?geo=EE&sex=T&age=Y15-74&wstatus=SELF&format=JSON&lang=EN&sinceTimePeriod=2015")
    g = {}
    for x in r:
        g.setdefault(x["nace_r2"], {})[x["time"]] = x["v"]
    T["esgan2"] = {"uuendatud": u, "url": "https://ec.europa.eu/eurostat/databrowser/view/lfsa_esgan2/default/table", "tegevusalad": g}
    T["laaditud"] = datetime.date.today().isoformat()
    return T


def kontroll(T):
    """Ploki laused eeldavad neid andmeid; puudumisel jääb eelmine fail alles."""
    if len(T["tt217"]["aastad"]) < 10 or "2010" not in T["tt217"]["aastad"]:
        raise ValueError("TT217: ettevõtjate aastarida on lühike")
    if len([k for k in T["er033"]["kvartalid"] if k[:4] == max(T["er033"]["kvartalid"])[:4]]) < 1:
        raise ValueError("ER033: kvartaleid pole")
    if len(T["tt2170"]["kvartalid"]) < 8:
        raise ValueError("TT2170: kvartalirida on lühike")
    if "EE" not in T["sbs"]["riigid"] or "EU27_2020" not in T["sbs"]["riigid"]:
        raise ValueError("sbs_sc_ovw: Eesti või EL puudub")
    if set(T["tks05"]["naised_pc"]) != set(T["tks05"]["aastad"]) or not all(0 < v < 100 for v in T["tks05"]["naised_pc"].values()):
        raise ValueError("TKS05: naiste osa aastad ei klapi arvudega või osa ei ole 0–100%")


if __name__ == "__main__":
    try:
        T = lae()
        kontroll(T)
    except Exception as viga:  # noqa: BLE001
        print(f"HOIATUS ettevõtluse andmed jäid eelmise seisuga: {viga}", file=sys.stderr)
        sys.exit(1)
    VALJUND.write_text(json.dumps(T, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"ettevotlus.json: TT217 {max(T['tt217']['aastad'])}, ER033 {max(T['er033']['kvartalid'])}, "
          f"SBS {max(T['sbs']['riigid']['EE'])}, lfsa_e2gps {max(T['teine']['aastad'])}")
