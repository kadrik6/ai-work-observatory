"""Töölaud: praeguse saidi tehnilised lauad prototüübi sees (Kadri 11.12.2026 kaardil „Töölaud samal saidil“).

Põhivaade on viis küsimust. Töölaud on üks alamleht, mille all on praeguse saidi lauad nii, nagu need praegu ehituvad:
sama generaator (sait/ehita.py), samad andmed ja joonised. Prototüüp võtab igast lauast lehe <main> sisu ja paneb selle
uue päise alla. Lingid lehtedele, mida töölauas ei ole, viivad päris saidile.
"""
import csv
import re
import shutil
import tempfile
from pathlib import Path

from aadressid import SAMA, VANAD

SAIDI_AADRESS = "https://www.tehisaruseire.ee/"

# uus fail, praeguse saidi fail, nimi menüüs, küsimus põhivaates (või None)
LAUAD = [
    ("laud-tooriistad.html", "analuusilaud.html", "Tööriistad ja ELi pingeread", "kasutus.html"),
    ("laud-arendajad.html", "too-toovahendid.html", "Arendajad ja IT", "kasutus.html"),
    ("laud-oskused.html", "voimalus-samas-ametis.html", "Oskused kuulutustes", "suund.html"),
    ("laud-mudelid.html", "mudelid.html", "Mudelid", "kasutus.html"),
    ("laud-ettevotlus.html", "ettevotluslaud.html", "Ettevõtlus", "ettevote.html"),
    # 13.12.2026: päris saidi hangete ja avaliku sektori lehe sisu (hankijad, litsentsid, täpsus; ametnike juhendid ja
    # asutuste kord) prototüübis mujal ei ole. Vahetuse järel viib vana aadress siia, nii et sisu ei kao.
    ("laud-hanked.html", "hanked.html", "Riigihanked", "reeglid.html"),
    ("laud-avalik.html", "avalik-sektor.html", "Avalik sektor", "reeglid.html"),
]
# Kui laua pealkiri on ainult nimi (numbrita), ütleb töölaua loend, mis laual on.
KIRJELDUS = {
    "laud-tooriistad.html": "Tööriistade kasutus maailmas ja Eesti IT-kuulutustes kõrvuti; ELi riikide pingeread aastate kaupa",
    "laud-ettevotlus.html": "Tehisaru kasutus tegevusala järgi, uued ettevõtted, alustajad ja Eesti koht ELis",
    "laud-avalik.html": "Avaliku sektori uuendajate tehisaru kasutus, ametnike juhendid ja asutuste kord",
}
VANA_UUS = {vana: uus for uus, vana, _, _ in LAUAD}
# Keeletoimetus 20.12.2026 (R6, R19). Praeguse saidi lehenimed, mida selle saidi menüüs enam ei ole: lingi tekstiks saab
# sihtlehe praegune nimi. Kui praeguse saidi pealkiri on ainult laua vana nimi, on Töölaual pealkirjaks menüü nimi.
VANAD_LINGITEKSTID = ("Minu amet", "Kes mida teeb?")
VANAD_PEALKIRJAD = ("Analüüsilaud", "Ettevõtluse laud")
# Uurimus 12.12.2026: iga laua all andmed CSV-na (Our World in Data ja Epoch AI tava). Ainult failid, mida laua kood loeb.
ANDMED = {
    "laud-tooriistad.html": ["el-jarjestus.csv", "cli-allalaadimised.csv", "indeed-tarkvara.csv"],
    "laud-arendajad.html": ["it-toovahendid.csv", "so2026-kogemus.csv", "cli-allalaadimised.csv"],
    "laud-ettevotlus.html": ["el-jarjestus.csv"],
}
KUUPAEVA_VEERUD = ("laaditud", "uuendatud", "loetud")
ANDMETE_MARGE = ("Failid on selle saidi väljavõtted algallikatest; iga rea allikas ja link on failis. "
                 "Andmete kasutamisel kehtivad algallika tingimused.")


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
        elif fail in VANAD:
            # 15.12.2026: vana lehe uus koht samal saidil (aadressid.VANAD), mitte päris saidi suunamine ringiga
            uus, _, uus_ankur = VANAD[fail].partition("#")
            ankur = uus_ankur or ankur
        elif fail in SAMA:
            uus = fail
        else:
            uus = SAIDI_AADRESS + ("" if fail == "index.html" else fail.removesuffix(".html"))
        return f'{attr}="{uus}{"#" + ankur if ankur else ""}"'
    return re.sub(r'(href)="([^"]*)"', asenda, html)


def _lingitekstid(sisu, uus, kysimused):
    """Vana lehenimi lingi tekstina → sihtlehe praegune nimi jutumärkides; link lehelt iseendale (vana nimega) kaob."""
    nimed = {f: m for _, f, m, _ in kysimused}
    muster = (r'<a href="(' + "|".join(map(re.escape, nimed)) + r')(#[^"]*)?">(?:'
              + "|".join(map(re.escape, VANAD_LINGITEKSTID)) + r")</a>")
    # „Minu amet“ ei ole enam oma leht: ameti valik on lehel „Kas töö kaob?“ (26.12.2026)
    sisu = re.sub(r'\bleht <a href="too\.html">Minu amet</a>', 'leht <a href="too.html#minu-amet">„Kas töö kaob?“</a>', sisu)
    sisu = re.sub(muster, lambda m: f'<a href="{m.group(1)}{m.group(2) or ""}">„{nimed[m.group(1)]}“</a>', sisu)
    return re.sub(r'\s*<a href="' + re.escape(uus) + r'">[^<]*</a>', "", sisu)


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
    sisu = _lingitekstid(_lingid(sisu), uus, kysimused)
    uus_rada = rada + f'<nav class="laud-vahetus" aria-label="Töölauad">{vahetus}</nav>'
    if '<nav class="rada"' in sisu:
        sisu = re.sub(r'<nav class="rada".*?</nav>', lambda _: uus_rada, sisu, count=1, flags=re.S)
    else:
        sisu = uus_rada + sisu
    h1 = re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", sisu, re.S).group(1)).strip()
    if h1 in VANAD_PEALKIRJAD:
        sisu = re.sub(r"(<h1[^>]*>).*?(</h1>)", lambda m: m.group(1) + nimi + m.group(2), sisu, count=1, flags=re.S)
        h1 = nimi
    return (teema.group(1) if teema else "laud"), sisu, h1


def indeks(lauad_h1, e):
    """toolaud.html: üks rida laua kohta, laua enda pealkiri on vastus."""
    # Python 3.10 ja 3.11 ei luba f-stringi avaldises kaldkriipsu (CI jooksutab 3.10), seega vastus arvutatakse eraldi.
    def vastus(f):
        return lauad_h1[f] if re.search(r"\d", lauad_h1[f]) else KIRJELDUS.get(f, lauad_h1[f])
    read = "".join(f'<li><a class="kysimus" href="{f}"><span class="q">{e(n)}</span><span class="a">{e(vastus(f))}</span></a></li>' for f, _, n, _ in LAUAD)
    return (f'<div class="pea"><h1>Töölaud</h1>'
            f'<p class="lead">Kogu tehniline pilt ühes kohas: tööriistad, kuulutuste oskused, mudelid, ettevõtlus, riigihanked ja avalik sektor. '
            f'Küsimuste lehed ütlevad vastuse, siin on selle taga olevad andmed.</p></div>'
            f'<section class="jaotis laudade-loend" aria-label="Lauad"><ul class="kysimused">{read}</ul></section>')


def kopeeri_varad(kaust, valjund, sisud):
    """Praeguse saidi stiil, skript ja pildid, mida laudade sisu kasutab."""
    shutil.copy(kaust / "stiil.css", valjund / "stiil.css")
    # 14.12.2026 (Kadri: „Sellel lehel“ rida liigub kaasa, aga eristav taust puudub): skript otsib päist header.top,
    # aga töölaual on prototüübi päis header.v2top. Ilma selleta jäi --top-h seadmata, rida ei saanud klassi
    # „kleepub“ ja selle taust jäi läbipaistvaks (stiil.css: .pea + .lehel-rida:not(.kleepub)).
    js = (kaust / "sait.js").read_text(encoding="utf-8")
    assert js.count("querySelector('header.top')") == 1, "sait.js: päise otsing muutus"
    (valjund / "sait.js").write_text(js.replace("querySelector('header.top')", "querySelector('header.top, header.v2top')"),
                                     encoding="utf-8")
    for src in sorted(set(re.findall(r'src="(pilt/[^"?]+)"', "".join(sisud)))):
        siht = valjund / src
        siht.parent.mkdir(parents=True, exist_ok=True)
        if (kaust / src).exists() and not siht.exists():
            shutil.copy(kaust / src, siht)


def andmefailid(sisu_kaust, valjund, kp):
    """Kopeerib laudade CSV-failid kausta andmed/ ja tagastab (laua plokk faili kaupa, töölaua tabeli read).
    Kuupäev on failis endas (veerg laaditud, uuendatud või loetud), mitte faili muutmise aeg."""
    (valjund / "andmed").mkdir(exist_ok=True)
    info = {}
    for nimi in sorted({f for ff in ANDMED.values() for f in ff}):
        src = sisu_kaust / nimi
        with src.open(encoding="utf-8", newline="") as fh:
            read = list(csv.DictReader(fh))
        if not read:
            raise ValueError(f"Töölaua andmefail on tühi: {nimi}")
        veerg = next((v for v in KUUPAEVA_VEERUD if v in read[0]), None)
        paev = max((r[veerg] for r in read if r.get(veerg)), default="") if veerg else ""
        shutil.copy(src, valjund / "andmed" / nimi)
        info[nimi] = (len(read), list(read[0]), paev[:10])

    def kirjeldus(nimi):
        n, _, paev = info[nimi]
        return f'<a href="andmed/{nimi}" download>{nimi}</a> ({n} rida{", loetud " + kp(paev) if paev else ""})'

    plokid = {laud: (f'<p class="laud-andmed" id="laud-andmed">Andmed CSV-na: {"; ".join(kirjeldus(f) for f in ff)}. '
                     f'{ANDMETE_MARGE}</p>') for laud, ff in ANDMED.items()}
    tabel = [(nimi, *info[nimi]) for nimi in info]
    return plokid, tabel


def andmete_tabel(tabel, e, kp):
    """toolaud.html: kõik andmefailid ühes tabelis."""
    rr = "".join(f'<tr><td><a href="andmed/{e(n)}" download>{e(n)}</a></td><td class="num">{k}</td>'
                 f'<td>{e(", ".join(v))}</td><td>{kp(p) if p else "iga rea juures"}</td></tr>' for n, k, v, p in tabel)
    return (f'<section class="jaotis" id="andmed" aria-labelledby="h-andmed"><h2 id="h-andmed">Andmed CSV-na</h2>'
            f'<p>{ANDMETE_MARGE}</p><div class="tbl"><table><thead><tr><th>Fail</th><th>Ridu</th><th>Veerud</th>'
            f'<th>Loetud</th></tr></thead><tbody>{rr}</tbody></table></div></section>')
