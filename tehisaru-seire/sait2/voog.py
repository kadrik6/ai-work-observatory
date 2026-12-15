"""Uudiste Atom-voog (uurimus 12.12.2026: lugeja saab uudised oma voolugejasse, ilma küpsiste ja e-posti teenuseta).

Voog võtab samad read mis uudiste leht, välja arvatud üldised päevakorrad: uusimad ees, kuni VOO_PIKKUS rida. Iga kirje link viib algallikasse,
pealkiri on eestikeelne pealkiri (pealkiri_et), kui see on olemas, muidu algne pealkiri. Autoriks on sait,
mitte inimene. Ainult Pythoni standardteek.
"""
import datetime
import re
from xml.sax.saxutils import escape

VOO_PIKKUS = 40
SAIDI_AADRESS = "https://www.tehisaruseire.ee/"
# Üldised päevakorrad ei ütle lugejale midagi; sama reegel mis praeguse saidi avalehe lühiloendis (avaleht_tahvel.ULDINE)
ULDINE = re.compile(r"^(valitsuse [\d.]+ istungi kommenteeritud päevakord|.*\bpäevakord\b.*)$", re.I)


def _aeg(paev):
    """Atom nõuab täielikku ajatemplit; uudise kuupäevale paneme keskpäeva Eesti aja järgi."""
    return f"{paev}T12:00:00+02:00"


def atom(uudised, tana, kysimus_uudisele, kysimuste_nimed, aadress=SAIDI_AADRESS, kokkuvote=None):
    """uudised: andmekihi uudiste read. kysimus_uudisele(u) annab küsimuse id või None, kysimuste_nimed id → nimi.
    kokkuvote(u) annab sama kokkuvõtte mis uudiste lehel (tekstina); voolugejas on siis näha, millest artikkel räägib."""
    U = [u for u in uudised if not ULDINE.match(u.get("pealkiri_et") or u["pealkiri"])]
    U = sorted(U, key=lambda u: (u["kuupaev"], u.get("url", "")), reverse=True)[:VOO_PIKKUS]
    if not U:
        raise ValueError("Uudiste voog: ridu pole")
    kirjed = []
    for u in U:
        pk = u.get("pealkiri_et") or u["pealkiri"]
        keel = "et" if u.get("pealkiri_et") or u.get("piirkond") == "EE" else "en"
        kid = kysimus_uudisele(u)
        kat = f'<category term="{escape(kid)}" label="{escape(kysimuste_nimed[kid])}"/>' if kid else ""
        sisu = kokkuvote(u) if kokkuvote else ""
        kokku = escape(f'{u.get("allikas", "")}. {sisu}' if sisu else f'{u.get("allikas", "")}, {u.get("liik", "uudis")}'.strip(", "))
        kirjed.append(
            f'<entry xml:lang="{keel}"><title>{escape(pk)}</title>'
            f'<link rel="alternate" href="{escape(u["url"], {chr(34): "&quot;"})}"/>'
            f'<id>{escape(u["url"])}</id><updated>{_aeg(u["kuupaev"])}</updated>'
            f'<summary>{kokku}</summary>{kat}</entry>')
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="et">'
            '<title>Tehisaru seire: uudised, uuringud ja otsused</title>'
            f'<subtitle>Tehisaru ja töö Eestis ning maailmas. Uusim rida {U[0]["kuupaev"]}.</subtitle>'
            f'<link rel="self" href="{aadress}uudised.xml"/><link rel="alternate" href="{aadress}uudised.html"/>'
            f'<id>{aadress}uudised.xml</id><updated>{_aeg(U[0]["kuupaev"])}</updated>'
            '<author><name>Tehisaru seire</name></author>'
            + "".join(kirjed) + "</feed>\n")


if __name__ == "__main__":  # käsitsi proov: python3 sait2/voog.py
    print(atom([{"kuupaev": datetime.date.today().isoformat(), "pealkiri": "Proov", "url": "https://example.org/"}],
               datetime.date.today(), lambda u: None, {}))
