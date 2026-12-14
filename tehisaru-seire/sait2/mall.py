"""Jinja2 mallide keskkond (Kadri 13.12.2026 „jah“: HTML tõstetakse Pythonist mallidesse leht korraga).

Mallid on kaustas sait2/mallid/. Automaatne escape on sees: andmed lähevad mallis läbi escape'i, valmis HTML-plokk
(nt komponentide pea() ja jaotis() väljund) läheb läbi „| safe“. StrictUndefined: puuduv muutuja peatab ehituse,
mitte ei jäta lehele tühja kohta. Kontrollid (h1 pikkus, number, lausete arv) jäävad Pythoni komponentidesse.
"""
import sys
from pathlib import Path

# 14.12.2026: Verceli ehituses „python3 -m pip install jinja2“ kukkus (exit 1), seega on Jinja2 3.1.6 ja MarkupSafe
# 3.0.4 (puhas Python, BSD-3, litsentsid kaustas) repo kaustas sait2/kaasas/. Ehitus ei vaja paigaldust ega võrku,
# ja igal pool (Vercel, CI, kohalik) on sama versioon.
KAASAS = str(Path(__file__).resolve().parent / "kaasas")
if KAASAS not in sys.path:
    sys.path.insert(0, KAASAS)

from jinja2 import Environment, FileSystemLoader, StrictUndefined

MALLID = Environment(loader=FileSystemLoader(Path(__file__).resolve().parent / "mallid"), autoescape=True,
                     keep_trailing_newline=True, undefined=StrictUndefined)


def renderda(nimi, **andmed):
    return MALLID.get_template(nimi).render(**andmed)
