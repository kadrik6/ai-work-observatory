"""Töölaud: praeguse saidi tehnilised lauad prototüübi sees (Kadri 11.12.2026 kaardil „Töölaud samal saidil“).

Põhivaade on viis küsimust. Töölaud on üks alamleht, mille all on praeguse saidi lauad nii, nagu need praegu ehituvad:
sama generaator (sait/ehita.py), samad andmed ja joonised. Prototüüp võtab igast lauast lehe <main> sisu ja paneb selle
uue päise alla. Lingid lehtedele, mida töölauas ei ole, viivad päris saidile.
"""
import re
import shutil
import tempfile
from pathlib import Path

SAIDI_AADRESS = "https://www.tehisaruseire.ee/"

# uus fail, praeguse saidi fail, nimi menüüs, küsimus põhivaates (või None)
LAUAD = [
    ("laud-tooriistad.html", "analuusilaud.html", "Tööriistad ja ELi pingeread", "kasutus.html"),
    ("laud-arendajad.html", "too-toovahendid.html", "Arendajad ja IT", "kasutus.html"),
    ("laud-oskused.html", "voimalus-samas-ametis.html", "Oskused kuulutustes", "suund.html"),
    ("laud-mudelid.html", "mudelid.html", "Mudelid", "suudab.html"),
    ("laud-ettevotlus.html", "ettevotluslaud.html", "Ettevõtlus", "suund.html"),
]
# Kui laua pealkiri on ainult nimi (numbrita), ütleb töölaua loend, mis laual on.
KIRJELDUS = {
    "laud-tooriistad.html": "Tööriistade kasutus maailmas ja Eesti IT-kuulutustes kõrvuti; ELi riikide pingeread aastate kaupa",
    "laud-ettevotlus.html": "Uued ettevõtted ja e-residentide ettevõtted, kes alustab ning kuidas Eesti ELis paistab",
}
VANA_UUS = {vana: uus for uus, vana, _, _ in LAUAD}


def ehita_praegune():
    """Praeguse saidi ehitus ajutisse kausta. Tagastab kausta (kutsuja kustutab)."""
    # Laetakse failitee järgi: nimi „ehita“ võib testides olla juba teine moodul (tests/kuld/ehita.py).
    import importlib.util
    spec = importlib.util.spec_from_file_location("seire_praegune_ehita", Path(__file__).resolve().parent.parent / "sait" / "ehita.py")
    praegune = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(praegune)
    kaust = Path(tempfile.mkdtemp(prefix="seire-laud-"))
    praegune.ehita(kaust / "sait")
    return kaust


def _lingid(html):
    """Töölaua lingid töölauale, muud praeguse saidi lingid päris saidile."""
    def asenda(m):
        attr, h = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:|#|data:)", h):
            return m.group(0)
        fail, _, ankur = h.partition("#")
        if fail in VANA_UUS:
            uus = VANA_UUS[fail]
        else:
            uus = SAIDI_AADRESS + ("" if fail == "index.html" else fail.removesuffix(".html"))
        return f'{attr}="{uus}{"#" + ankur if ankur else ""}"'
    return re.sub(r'(href)="([^"]*)"', asenda, html)


def laua_sisu(lahe_html, uus, kysimused):
    """<main> sisu ja atribuudid praeguse saidi lehelt; asukohariba ja laudade vahetus on töölaua omad."""
    m = re.search(r"<main([^>]*)>(.*)</main>", lahe_html, re.S)
    attrs, sisu = m.group(1), m.group(2)
    teema = re.search(r'data-teema="([^"]*)"', attrs)
    nimi = next(n for f, _, n, _ in LAUAD if f == uus)
    kys = next(k for f, _, _, k in LAUAD if f == uus)
    kys_nimi = next(m for _, f, m, _ in kysimused if f == kys)
    vahetus = "".join(f'<a href="{f}"{" aria-current=page" if f == uus else ""}>{n}</a>' for f, _, n, _ in LAUAD)
    rada = (f'<nav class="rada" aria-label="Asukoht"><p><a href="toolaud.html">Töölaud</a> › <span>{nimi}</span>'
            f' · põhivaates <a href="{kys}">{kys_nimi}</a></p></nav>')
    # Praeguse saidi menüüosa alamlehtede rida ja laudade vahetus: töölaual on oma laudade rida.
    sisu = re.sub(r'<nav class="(laud-vahetus|alam)".*?</nav>', "", sisu, flags=re.S)
    sisu = _lingid(sisu)
    uus_rada = rada + f'<nav class="laud-vahetus" aria-label="Töölauad">{vahetus}</nav>'
    if '<nav class="rada"' in sisu:
        sisu = re.sub(r'<nav class="rada".*?</nav>', lambda _: uus_rada, sisu, count=1, flags=re.S)
    else:
        sisu = uus_rada + sisu
    h1 = re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", sisu, re.S).group(1)).strip()
    return (teema.group(1) if teema else "laud"), sisu, h1


def indeks(lauad_h1, e):
    """toolaud.html: üks rida laua kohta, laua enda pealkiri on vastus."""
    read = "".join(f'<li><a class="kysimus" href="{f}"><span class="q">{e(n)}</span><span class="a">{e(lauad_h1[f] if re.search(r"\d", lauad_h1[f]) else KIRJELDUS.get(f, lauad_h1[f]))}</span></a></li>' for f, _, n, _ in LAUAD)
    return (f'<div class="pea"><h1>Töölaud</h1>'
            f'<p class="lead">Kogu tehniline pilt ühes kohas: tööriistad, kuulutuste oskused, mudelid ja ettevõtlus. '
            f'Lauad uuenevad samade andmetega nagu põhivaade; põhivaade näitab neist ainult vastuse.</p></div>'
            f'<section class="jaotis laudade-loend" aria-label="Lauad"><ul class="kysimused">{read}</ul></section>')


def kopeeri_varad(kaust, valjund, sisud):
    """Praeguse saidi stiil, skript ja pildid, mida laudade sisu kasutab."""
    for f in ("stiil.css", "sait.js"):
        shutil.copy(kaust / f, valjund / f)
    for src in sorted(set(re.findall(r'src="(pilt/[^"?]+)"', "".join(sisud)))):
        siht = valjund / src
        siht.parent.mkdir(parents=True, exist_ok=True)
        if (kaust / src).exists() and not siht.exists():
            shutil.copy(kaust / src, siht)
