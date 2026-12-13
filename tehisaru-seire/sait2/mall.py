"""Jinja2 mallide keskkond (Kadri 13.12.2026 „jah“: HTML tõstetakse Pythonist mallidesse leht korraga).

Mallid on kaustas sait2/mallid/. Automaatne escape on sees: andmed lähevad mallis läbi escape'i, valmis HTML-plokk
(nt komponentide pea() ja jaotis() väljund) läheb läbi „| safe“. StrictUndefined: puuduv muutuja peatab ehituse,
mitte ei jäta lehele tühja kohta. Kontrollid (h1 pikkus, number, lausete arv) jäävad Pythoni komponentidesse.
"""
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

MALLID = Environment(loader=FileSystemLoader(Path(__file__).resolve().parent / "mallid"), autoescape=True,
                     keep_trailing_newline=True, undefined=StrictUndefined)


def renderda(nimi, **andmed):
    return MALLID.get_template(nimi).render(**andmed)
