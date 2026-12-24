"""Väliste allikalinkide kontroll ehitatud saidil (24.12.2026, Kadri valik „Jah, kõik neli valdkonda“).

Projekti juhise 1. reegel: igal arvul ja väitel on algallika link. Link võib aja jooksul surra. See skript avab kõik
ehitatud saidi välised lingid ja annab vea ainult siis, kui link on kindlalt surnud: vastus 404 või 410 või serverit pole
enam olemas (nimi ei lahendu). Vastused 401, 403, 429 ja 5xx ei ole viga, sest paljud saidid tõrjuvad automaatseid päringuid.
Tööportaalide kuulutused aeguvad loomulikult, seega neid ei kontrollita.

Käivitus pärast ehitust: python3 tervis/lingid.py valjund/sait2
"""
import os
import re
import socket
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

KLIENT = "Mozilla/5.0 (compatible; ai-work-observatory-lingikontroll)"
OMA = ("tehisaruseire.ee", "vercel.app")
AEGUVAD = ("cv.ee", "cvkeskus.ee")  # tööportaalide kuulutused aeguvad loomulikult
SURNUD = {404, 410}


def lingid(kaust):
    """{url: [lehed]} kõigi väliste http(s) linkide kohta."""
    leitud = {}
    for f in sorted(Path(kaust).rglob("*.html")):
        for u in re.findall(r'<a\s[^>]*href="(https?://[^"]+)"', f.read_text(encoding="utf-8")):
            u = u.replace("&amp;", "&").split("#")[0]
            host = urlsplit(u).hostname or ""
            if any(host == d or host.endswith("." + d) for d in OMA + AEGUVAD):
                continue
            leitud.setdefault(u, []).append(f.name)
    return leitud


def olek(url):
    """HTTP olek; 0 = server pole kättesaadav, -1 = nimi ei lahendu (server on kadunud)."""
    for meetod in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=meetod, headers={"User-Agent": KLIENT, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if meetod == "HEAD" and e.code in (400, 403, 404, 405, 501):  # osa servereid ei vasta HEAD-ile õigesti
                continue
            return e.code
        except urllib.error.URLError as e:
            if isinstance(e.reason, socket.gaierror):
                return -1
            return 0
        except (TimeoutError, OSError):
            return 0
    return 0


def surnud(tulemused, kordus):
    """Surnud on link, mis andis kindla vea ja andis sama vea ka teisel katsel."""
    teine = {u: kordus(u) for u, o in tulemused.items() if o in SURNUD or o == -1}
    return {u: o for u, o in teine.items() if o in SURNUD or o == -1}


def main(kaust):
    leitud = lingid(kaust)
    with ThreadPoolExecutor(8) as ex:
        tulemused = dict(zip(leitud, ex.map(olek, leitud)))
    halvad = surnud(tulemused, olek)
    read = [f"| {u} | {'serverit pole' if o == -1 else o} | {', '.join(sorted(set(leitud[u])))} |" for u, o in sorted(halvad.items())]
    tekst = (f"Kontrollitud {len(leitud)} välist linki, surnud {len(halvad)}.\n\n"
             + ("| Link | Vastus | Leht |\n|---|---|---|\n" + "\n".join(read) if read else "Kõik allikalingid avanevad."))
    print(tekst)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("## Allikalingid\n\n" + tekst + "\n")
    return 1 if halvad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "valjund/sait2"))
