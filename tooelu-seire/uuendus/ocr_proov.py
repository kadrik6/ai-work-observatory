#!/usr/bin/env python3
"""OCR-proov: kas CV.ee pildina avaldatud kuulutused saab tekstituvastusega loetavaks.

Kadri valis 3.12.2026 kaardil „OCR proov GitHubis“. Proov 2.12.2026 kuulutustega näitas järgmist: 199 kuulutusest
54 olid loetamatud (`ai_tood._loetav`). Neist 5 oli tööandja värbamissüsteemis, 1 Töötukassa vahendatud ja umbes 48
pildina. Pilte ei saa Claude'i keskkonnast alla laadida, seega jookseb see proov GitHub Actionsis
(.github/workflows/ocr-proov.yml).

Mida skript teeb:
1. Loeb CV.ee avalikust otsingust ühe päeva kuulutused ja valib loetamatud.
2. Avab iga kuulutuse lehe. Kui seal on tööandja värbamissüsteemi aken (iframe), loeb selle teksti. Muidu võtab
   lehel olevad pildid (peale tööandja logo) ja loeb need tesseractiga (eesti + inglise keel).
3. Otsib tekstist samu oskusi, mida koguja (`ai_tood.OSKUSED`).

Kuulutuse teksti ega pilte ei salvestata. Väljundis on iga kuulutuse kohta link, pealkiri, tööandja, kust tekst
tuli, mitu märki leiti, tesseracti keskmine kindlus ja leitud oskuste nimed. Isikuandmeid (kontaktisik, telefon)
väljundisse ei kirjutata.

Kasutus: python3 ocr_proov.py [--paev AAAA-KK-PP] [--piir 80] [--valjund valjund]
"""
import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_tood  # noqa: E402

OTSING = "https://www.cv.ee/api/v1/vacancy-search-service/search?limit=350&offset={}&showHidden=true&sorting=LATEST"
LEHT = "https://www.cv.ee/et/vacancy/{}"
FAIL = "https://www.cv.ee/api/v1/files-service/{}"
PAUS = 1.0  # sekundit päringute vahel, et CV.ee-d mitte koormata
PILTE_KUULUTUSES = 4  # rohkem pilte ei loeta: ülejäänud on sarnaste kuulutuste logod
EI_ATS = ("youtube.com", "youtu.be", "googletagmanager.com", "vimeo.com", "google.com/maps")
UUID = re.compile(r"files-service/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})")
IFRAME = re.compile(r"<iframe[^>]*\ssrc=[\"'](https?://[^\"']+)[\"']", re.I)


def _get(url, binaarne=False):
    # User-Agenti ei muudeta (tooelu-seire/CLAUDE.md): päring läheb Pythoni tavalise päisega.
    with urllib.request.urlopen(url, timeout=40) as r:
        b = r.read()
    time.sleep(PAUS)
    return b if binaarne else b.decode("utf-8", errors="replace")


def paeva_kuulutused(paev, get=_get):
    """Päeval `paev` avaldatud kuulutused. Otsing on uusimad ees, seega lõpetame, kui lehe kõik kuulutused on vanemad."""
    leitud, offset = {}, 0
    while True:
        j = json.loads(get(OTSING.format(offset)))
        vv = j.get("vacancies") or []
        for v in vv:
            if (v.get("publishDate") or "")[:10] == paev:
                leitud[v["id"]] = v
        if not vv or all((v.get("publishDate") or "")[:10] < paev for v in vv):
            break
        offset += len(vv)
        if offset >= (j.get("total") or 0):
            break
    return list(leitud.values())


def pildid_ja_aknad(leht, logo_id):
    """Lehe pildid (logo välja arvatud, järjekord säilib) ja värbamissüsteemi aknad (videod ja jälgijad välja)."""
    pildid = []
    for u in UUID.findall(leht):
        if u != logo_id and u not in pildid:
            pildid.append(u)
    aknad = [html.unescape(s) for s in IFRAME.findall(leht) if not any(x in s for x in EI_ATS)]
    return pildid, aknad


def html_tekst(leht):
    leht = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", leht)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", leht))).strip()


def tsv_tekst(tsv):
    """Tesseracti TSV-st tekst ja sõnade keskmine kindlus (0–100). Kindlus -1 tähendab, et rida pole sõna."""
    sonad, kindlused = [], []
    for rida in tsv.splitlines()[1:]:
        osad = rida.split("\t")
        if len(osad) < 12 or not osad[11].strip():
            continue
        try:
            k = float(osad[10])
        except ValueError:
            continue
        if k < 0:
            continue
        sonad.append(osad[11].strip())
        kindlused.append(k)
    return " ".join(sonad), (sum(kindlused) / len(kindlused) if kindlused else 0.0)


def ocr(baidid):
    with tempfile.NamedTemporaryFile(suffix=".img") as f:
        f.write(baidid)
        f.flush()
        r = subprocess.run(["tesseract", f.name, "stdout", "-l", "est+eng", "tsv"], capture_output=True, text=True, timeout=120)
    return tsv_tekst(r.stdout) if r.returncode == 0 else ("", 0.0)


def oskused_tekstis(pealkiri, tekst):
    v = {"positionTitle": pealkiri, "positionContent": tekst}
    return [nimi for nimi, _ruhm, rx in ai_tood.OSKUSED if ai_tood._nimetab(v, nimi, rx)]


def uuri(v, get=_get, loe_pilt=ocr):
    """Ühe loetamatu kuulutuse tulemus. Tekst jääb ainult mällu."""
    tulemus = {"id": v["id"], "url": LEHT.format(v["id"]), "pealkiri": v.get("positionTitle") or "",
               "tooandja": (v.get("employerName") or "").strip(), "allikas": "ei leitud", "pilte": 0, "marke": 0,
               "kindlus": None, "oskused": []}
    if (v.get("employerName") or "").strip() == ai_tood.TK_VAHENDAJA:
        tulemus["allikas"] = "töötukassa"
    try:
        leht = get(LEHT.format(v["id"]))
    except Exception as e:  # noqa: BLE001  proov peab jätkama ka siis, kui üks leht ei avane
        tulemus["viga"] = f"leht: {type(e).__name__}"
        return tulemus
    pildid, aknad = pildid_ja_aknad(leht, v.get("logoId"))
    tekst = ""
    if aknad:
        try:
            tekst = html_tekst(get(aknad[0]))
            tulemus["allikas"] = "värbamissüsteem"
            tulemus["susteem"] = re.sub(r"^https?://([^/]+).*$", r"\1", aknad[0])
        except Exception as e:  # noqa: BLE001
            tulemus["viga"] = f"aken: {type(e).__name__}"
    if len(tekst) < ai_tood.LOETAV_TEKST and pildid:
        osad, kindlused = [], []
        for pid in pildid[:PILTE_KUULUTUSES]:
            try:
                t, k = loe_pilt(get(FAIL.format(pid), binaarne=True))
            except Exception as e:  # noqa: BLE001
                tulemus["viga"] = f"pilt: {type(e).__name__}"
                continue
            if len(t) >= 40:  # logo või nupp annab paar sõna; need jäävad välja
                osad.append(t)
                kindlused.append(k)
        tulemus["pilte"] = len(osad)
        if osad:
            tekst = " ".join(osad)
            tulemus["allikas"] = "pilt"
            tulemus["kindlus"] = round(sum(kindlused) / len(kindlused), 1)
    tulemus["marke"] = len(tekst)
    tulemus["loetav"] = len(tekst) >= ai_tood.LOETAV_TEKST
    tulemus["oskused"] = oskused_tekstis(tulemus["pealkiri"], tekst) if tulemus["loetav"] else []
    return tulemus


def kokkuvote(paev, koik, loetamatud, tulemused):
    from collections import Counter
    loetud = [t for t in tulemused if t["loetav"]]
    allikad = Counter(t["allikas"] for t in tulemused)
    loetud_allikad = Counter(t["allikas"] for t in loetud)
    kindlused = sorted(t["kindlus"] for t in loetud if t["kindlus"] is not None)
    oskused = Counter(o for t in loetud for o in t["oskused"])
    enne = len(koik) - len(loetamatud)
    p = lambda a, b: f"{a / b * 100:.0f}%" if b else "–"  # noqa: E731
    read = [f"# OCR-proov: CV.ee kuulutused {paev}", "",
            f"- Kuulutusi kokku: **{len(koik)}**, loetamatuid: **{len(loetamatud)}** ({p(len(loetamatud), len(koik))}).",
            f"- Proovis uuriti: {len(tulemused)} loetamatut kuulutust.",
            f"- Pärast proovi loetavaid: **{len(loetud)}** uuritud {len(tulemused)}-st.",
            f"- Loetavate osa kõigist kuulutustest: {p(enne, len(koik))} → **{p(enne + len(loetud), len(koik))}**"
            + (" (uuriti ainult osa loetamatutest)" if len(tulemused) < len(loetamatud) else "") + ".", "",
            "| Allikas | Kuulutusi | Neist loetavaks |", "|---|---:|---:|"]
    for a, n in allikad.most_common():
        read.append(f"| {a} | {n} | {loetud_allikad.get(a, 0)} |")
    if kindlused:
        kesk = kindlused[len(kindlused) // 2]
        read += ["", f"Tesseracti sõnade keskmine kindlus pildikuulutustes: mediaan **{kesk:.0f}**, "
                 f"vahemik {kindlused[0]:.0f}–{kindlused[-1]:.0f} (0–100; alla 70 on tekstis palju vigu)."]
    read += ["", "## Leitud oskused (ainult proovis loetavaks saanud kuulutused)", ""]
    read += [f"- {o}: {n}" for o, n in oskused.most_common()] or ["- ei leitud"]
    read += ["", "## Kontrolli käsitsi (ava kuulutus ja vaata, kas oskused klapivad)", "",
             "| Kuulutus | Tööandja | Allikas | Kindlus | Leitud oskused |", "|---|---|---|---:|---|"]
    for t in [t for t in tulemused if t["loetav"]][:15]:
        k = "" if t["kindlus"] is None else f"{t['kindlus']:.0f}"
        read.append(f"| [{t['pealkiri'][:50]}]({t['url']}) | {t['tooandja'][:30]} | {t['allikas']} | {k} | "
                    f"{', '.join(t['oskused']) or '–'} |")
    vead = Counter(t["viga"] for t in tulemused if t.get("viga"))
    if vead:
        read += ["", "## Vead", ""] + [f"- {v}: {n}" for v, n in vead.most_common()]
    return "\n".join(read) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--paev", default="")
    ap.add_argument("--piir", type=int, default=80)
    ap.add_argument("--valjund", default="valjund")
    a = ap.parse_args(argv)
    paev = a.paev or (datetime.now(timezone(timedelta(hours=2))).date() - timedelta(days=1)).isoformat()
    date.fromisoformat(paev)  # vale kuupäev = viga kohe
    koik = paeva_kuulutused(paev)
    loetamatud = [v for v in koik if not ai_tood._loetav(v)]
    tulemused = [uuri(v) for v in loetamatud[:a.piir]]
    out = Path(a.valjund)
    out.mkdir(parents=True, exist_ok=True)
    (out / "tulemus.json").write_text(json.dumps({"paev": paev, "kuulutusi": len(koik), "loetamatuid": len(loetamatud),
                                                  "uuritud": tulemused}, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "kokkuvote.md").write_text(kokkuvote(paev, koik, loetamatud, tulemused), encoding="utf-8")
    print((out / "kokkuvote.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
