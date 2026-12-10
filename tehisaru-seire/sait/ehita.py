"""Tehisaru seire sait: üks generaator kogu saidile (ehitatud nullist 4.11.2026).

Kes loeb: kodanik, ajakirjanik, ministeeriumi analüütik, ettevõtja; esimene lugeja on Kadri.
Mis küsimusele sait vastab: kui palju tehisaru kasutatakse, kas see mõjutab tööd ja kas numbrit võib usaldada.
Mida lugeja pärast teab: Eesti uusima numbri, koha ELis, allika ja selle, mida number ei näita.
Põhiline: pealkirja number ja võrdlus. Toetav: graafik ja piirangud. Valikuline: andmetabel ja määratlused.

Sisu: sisuloogika hinnang (doc VZ3PrrjkCpDpvc4PXocAG6, Kadri kinnitas 4.11.2026).
Arhitektuur: doc 9U9shhAfRvuJb2Uvbz7SSy. Graafikud: seire-uus-versioon/GRAAFIKUD.md.

Moodulid: andmekiht.py (arhitektuuris andmed.py; nimi muudetud, sest kaust andmed/ varjaks seda), pealkiri.py (h1 mallid), komponendid.py, kest.py, lehed.py (vaadete sisu).
Käivitus (kaustast tehisaru-seire):  python3 sait/ehita.py [VÄLJUND]   (vaikimisi valjund/sait/)
Ainult Pythoni standardteek. Ehitus kukub, kui number, link või pealkiri ei ole korras.
"""
import json
import re
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path

SIIN = Path(__file__).resolve().parent
sys.path.insert(0, str(SIIN))

import andmekiht as andmed  # noqa: E402
import kest  # noqa: E402
import lehed  # noqa: E402
from pealkiri import taida  # noqa: E402

VALJUND = SIIN.parent / "valjund" / "sait"


class EhitusViga(Exception):
    pass


NIME_KONTROLL = re.compile(r"Kadri(?!oru)|Kungla")  # Kadrioru on kohanimi (koolid, linnaosa)


def ilma_markmeteta(nimi, tekst):
    """Eemaldab CSS-ist /* … */ ja JS-ist /* … */, terve rea // ja koodi järel oleva // märkme."""
    tekst = re.sub(r"/\*.*?\*/", "", tekst, flags=re.S)
    if nimi.endswith(".js"):
        tekst = re.sub(r"(?m)^[ \t]*//[^\n]*\n", "", tekst)
        tekst = re.sub(r"(?m)(?<=[;{}),])[ \t]+//[^\n]*$", "", tekst)
    return tekst


def nime_kontroll(valjund):
    """Ehitus kukub, kui avaldatavas failis on Kadri nimi (Kadri 27.11.2026)."""
    for f in sorted(valjund.rglob("*")):
        if f.suffix in (".html", ".css", ".js", ".txt", ".xml", ".json", ".csv"):
            m = NIME_KONTROLL.search(f.read_text(encoding="utf-8"))
            if m:
                raise EhitusViga(f"{f.relative_to(valjund)}: avaldataval lehel on nimi ({m.group(0)})")


def lae_vaated():
    v = json.loads((SIIN / "vaated.json").read_text(encoding="utf-8"))["vaated"]
    failid = [x["fail"] for x in v]
    if len(set(failid)) != len(failid):
        raise EhitusViga("vaated.json: kaks vaadet sama failinimega")
    # „plokid_lehele“: vaade ei ole enam oma leht, tema plokid on teise vaate lehel (otsus O3, 1.12.2026: „Inimesed“ on
    # lehe „Kes mida teeb?“ osa). Lingid sellele vaatele viivad uuele lehele ja vana aadress suunab ümber.
    for x in v:
        if x.get("plokid_lehele"):
            siht = next((y for y in v if y["id"] == x["plokid_lehele"]), None)
            if siht is None or siht.get("plokid_lehele"):
                raise EhitusViga(f"vaated.json: vaate {x['id']} „plokid_lehele“ viitab olematule vaatele {x['plokid_lehele']}")
            if not x.get("ankur"):
                raise EhitusViga(f"vaated.json: vaatel {x['id']} on „plokid_lehele“, aga puudub „ankur“ (kuhu lingid viivad)")
            x["vana_fail"], x["fail"] = x["fail"], siht["fail"]
    return v


class _Pealkirjad(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tasemed, self.lingid, self.ankrud = [], [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if re.fullmatch(r"h[1-6]", tag):
            self.tasemed.append(int(tag[1]))
        if tag == "a" and a.get("href"):
            self.lingid.append(a["href"])
        if a.get("id"):
            self.ankrud.add(a["id"])


def kontrolli(failinimi, html_tekst, olemas):
    """Üks h1, tasemed ei hüppa, sisemised lingid viivad olemasolevale lehele või ankrule."""
    p = _Pealkirjad()
    p.feed(html_tekst)
    if p.tasemed.count(1) != 1:
        raise EhitusViga(f"{failinimi}: h1 on {p.tasemed.count(1)} korda, peab olema 1")
    for eelmine, jargmine in zip(p.tasemed, p.tasemed[1:]):
        if jargmine > eelmine + 1:
            raise EhitusViga(f"{failinimi}: pealkirja tase hüppab h{eelmine} → h{jargmine}")
    for href in p.lingid:
        if href.startswith(("http://", "https://", "mailto:")):
            continue
        leht, _, ankur = href.partition("#")
        if leht and leht not in olemas:
            raise EhitusViga(f"{failinimi}: link viib olematule lehele {href}")
        if not leht and ankur and ankur not in p.ankrud:
            raise EhitusViga(f"{failinimi}: ankur #{ankur} puudub")
    if "{" in re.sub(r"<(script|style)[^>]*>.*?</\1>", "", html_tekst, flags=re.S):
        raise EhitusViga(f"{failinimi}: lehel on täitmata mall")


# Välislingid (uudised, allikad) avanevad uues vahelehes, et sait jääks lahti (Kadri 11.11.2026).
# Saidi enda lingid jäävad samasse vahelehte.
_VALISLINK = re.compile(r'<a (?![^>]*\btarget=)([^>]*\bhref="https?://[^"]*"[^>]*)>')


def valislingid(html):
    return _VALISLINK.sub(lambda m: f'<a {m.group(1)} target="_blank" rel="noopener">', html)


def suuna_ankrud(lehed, vaated):
    """Link vaate põhilehe ankrule (too.html#hoive) suunatakse teema alamlehele, kus see ankur tegelikult on
    (too-ametid.html#hoive). Nii ei pea iga link teadma, millisele alamlehele jaotis jäi. Mitmeti mõistetav = viga."""
    ankrud = {}
    for f, t in lehed.items():
        p = _Pealkirjad()
        p.feed(t)
        ankrud[f] = set(p.ankrud)
    grupp = {}
    for v in vaated:
        failid = [v["fail"]] + [s["fail"] for s in v.get("alamlehed", [])]
        for f in failid:
            grupp.setdefault(f, set()).update(failid)

    def asenda(m, f):
        leht, ankur = m.group(1), m.group(2)
        if leht not in ankrud or ankur in ankrud[leht]:
            return m.group(0)
        kus = [g for g in sorted(grupp.get(leht, ())) if g in ankrud and ankur in ankrud[g]]
        if not kus:  # plokk on laenatud teise vaate lehele (abi.jaga): ankur on saidil mujal
            kus = [g for g in sorted(ankrud) if ankur in ankrud[g]]
        if len(kus) > 1:
            raise EhitusViga(f"{f}: ankur #{ankur} on mitmel lehel: {kus}")
        return f'href="{kus[0]}#{ankur}"' if kus else m.group(0)

    def paljas(m, f):
        """Lehe sisene link (#x), mille sihtplokk on laenatud teisele lehele: link viib sinna, kus plokk on."""
        ankur = m.group(1)
        if ankur in ankrud[f]:
            return m.group(0)
        kus = [g for g in sorted(ankrud) if ankur in ankrud[g]]
        if len(kus) > 1:
            raise EhitusViga(f"{f}: ankur #{ankur} puudub sellel lehel ja on mitmel teisel: {kus}")
        return f'href="{kus[0]}#{ankur}"' if kus else m.group(0)

    lehed = {f: re.sub(r'href="([a-z0-9-]+\.html)#([^"]+)"', lambda m, f=f: asenda(m, f), t) for f, t in lehed.items()}
    return {f: re.sub(r'href="#([^"]+)"', lambda m, f=f: paljas(m, f), t) for f, t in lehed.items()}


def kontrolli_ankrud(lehed):
    """Link teise lehe ankrule (leht.html#x) peab leidma sellel lehel id="x"; muidu viib link lehe algusesse."""
    ankrud = {}
    for f, t in lehed.items():
        p = _Pealkirjad()
        p.feed(t)
        ankrud[f] = p.ankrud
    for f, t in lehed.items():
        for leht, ankur in re.findall(r'href="([a-z0-9-]+\.html)#([^"]+)"', t):
            if leht in ankrud and ankur not in ankrud[leht]:
                raise EhitusViga(f"{f}: link {leht}#{ankur} viib olematule ankrule")


# Vana aadress jääb tööle ja viitab uuele (oskus andmesaidi-ulesehitus, samm 5; struktuuri kontroll 6.11.2026)
VANAD_AADRESSID = {"kus-on-voimalus.html": "voimalus-samas-ametis.html",  # Kadri 2.12.2026: ülevaateleht kadus
                   "reeglid-ja-sihid.html": "tehisaru-maarus.html", "uudised-vaited.html": "uudised.html", "kas-see-on-tosi.html": "uudised.html",
                   # Kadri 14.11.2026 („Jah, kõigil teemadel“): väikesed alamlehed on nüüd teemalehe plokid
                   "inimesed-oskused.html": "kes-mida-teeb.html#digi", "ettevotted-voimekus.html": "ettevotted.html#kasu",
                   "too-uuringud.html": "too.html#maailm", "too-ametid.html": "too.html#kokkupuude",
                   "eesti-otsused.html": "tehisaru-maarus.html#eesti-otsused",
                   "riikide-strateegiad.html": "tehisaru-maarus.html#strateegiad", "varskus.html": "lahknevused.html#varskus",
                   # Uus ülesehitus 30.11.2026: kolm lehte on üks leht „Kuula ja vaata“; ankur avab õige saki
                   "ettekanded.html": "kuula-ja-vaata.html#ettekanded", "podcastid.html": "kuula-ja-vaata.html#podcastid",
                   "uritused.html": "kuula-ja-vaata.html#tulekul"}

# Jagatud link vanale ankrule (too.html#vabad-kohad) pärast ploki kolimist teisele lehele (30.11.2026, uus ülesehitus):
# server ankrut ei näe, seepärast viib sait.js lugeja õigele lehele. {leht: {ankur: uus leht}}; ehitus kontrollib sihti.
KOLINUD_ANKRUD = {
    "too.html": {"ai-kuulutused": "voimalus-samas-ametis.html", "ulesanded": "voimalus-samas-ametis.html",
                 "vabad-kohad": "voimalus-teine-amet.html",
                 # tööpakkumiste plokk on ära (Kadri 2.12.2026); vana link viib portaalide muutuse juurde
                 "toopakkumised": "voimalus-teine-amet.html#portaalid-muutus",
                 "ettevotlus": "voimalus-oma-ettevote.html"},
    "index.html": {"koondajad": "too.html",  # ring 10: #kuulutused ja #tooriistad on taas avalehel
                   "harjumused": "kes-mida-teeb.html#seisund", "oppimine": "voimalus-samas-ametis.html#oskused"},
}
# Teemalehtede väite- ja reegliplokid on 30.11.2026 üks viiteplokk; vana ankur viib samal lehel uue ploki juurde.
# Siht kujul „leht.html#uus-ankur“ tähendab, et ankur sai ka uue nime.
for _leht in ("kes-mida-teeb.html", "ettevotted.html", "too.html", "avalik-sektor.html", "hanked.html"):
    KOLINUD_ANKRUD.setdefault(_leht, {}).update({"t-vaited": f"{_leht}#t-viited", "t-reeglid": f"{_leht}#t-viited"})


def kolinud_ankrud(lehed):
    """Lisab lehele kolinud ankrute kaardi (sait.js loeb seda). Ankur ei tohi vanal lehel alles olla ja peab uuel olemas olema.
    Siht „leht.html#nimi“ annab ankrule ka uue nime."""
    for leht, kaart in KOLINUD_ANKRUD.items():
        if leht not in lehed:
            continue
        for ankur, uus in kaart.items():
            if f'id="{ankur}"' in lehed[leht]:
                raise EhitusViga(f"Kolinud ankur #{ankur} on lehel {leht} alles (KOLINUD_ANKRUD)")
            sihtleht, _, uus_ankur = uus.partition("#")
            if f'id="{uus_ankur or ankur}"' not in lehed.get(sihtleht, ""):
                raise EhitusViga(f"Kolinud ankur #{uus_ankur or ankur} puudub sihtlehel {sihtleht} (KOLINUD_ANKRUD)")
        silt = f'<script type="application/json" id="kolinud">{json.dumps(kaart, ensure_ascii=False, sort_keys=True)}</script>'
        if lehed[leht].count("</body>") != 1:
            raise EhitusViga(f"{leht}: kolinud ankrute kaarti ei saa lisada (</body> ei ole üks kord)")
        lehed[leht] = lehed[leht].replace("</body>", silt + "\n</body>")
    return lehed


def suunaja(uus, kanna_ankur=None):
    """Vana aadressi leht. „kanna_ankur“: kui vana leht kolis tervikuna teise lehe sisse, läheb jagatud lingi ankur kaasa
    (inimesed.html#digi → kes-mida-teeb.html#digi); ilma ankruta link viib sihti „uus“."""
    leht = uus.partition("#")[0]
    kanoon = kest.aadress(leht)
    if kanna_ankur is None:
        kanna_ankur = "#" not in uus
    ankruga = f'<script>if(location.hash)location.replace({json.dumps(leht)}+location.hash)</script>' if kanna_ankur else ""
    return (f'<!doctype html>\n<html lang="et"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'{ankruga}<meta http-equiv="refresh" content="0; url={uus}"><meta name="robots" content="noindex">'
            f'<link rel="canonical" href="{kanoon}"><title>Leht on kolinud · Tehisaru seire</title></head>'
            f'<body style="font-family:system-ui,sans-serif;margin:2rem;background:#fff;color:#222"><p>Leht on kolinud: <a href="{uus}">{uus}</a>.</p></body></html>\n')


def ehita(valjund=VALJUND, A=None):
    A = A or andmed.lae()
    vaated = lae_vaated()
    for v in vaated:
        if v["id"] == "lahknevused":  # selgitamata lahknevuste arv tuleb andmetest (Kadri 2.12.2026: väidete leht on ära)
            from lehed_usaldus import lahknevused_h1
            v["h1"] = lahknevused_h1(A)
        if v["id"] == "avaleht":  # „Täna“ (Kadri 27.11.2026): pealkiri arvutatakse andmetest ja kontrollitakse
            from lehed_ulevaade import tana_h1  # uus ülesehitus 30.11.2026: avaleht ütleb tänase seisu, arendajate tahvel on oma lehel
            v["h1"] = tana_h1(A)
        if v["id"] == "too":  # Töö (9.12.2026): pealkiri, lause ja allikas arvutatakse andmetest
            from lehed_teemad import too_h1
            v["h1"] = too_h1(A)
        if v["id"] == "kes":  # „Kes mida teeb?“ (30.11.2026): pealkirja numbrid tulevad failist sisu/ryhmad.csv
            from kes_mida_teeb import h1 as kes_h1
            v["h1"] = kes_h1(A)
        if v["id"] == "voimalus":  # „Kus on võimalus?“ (30.11.2026): pealkirja numbrid tulevad andmetest
            from voimalus import h1 as voimaluse_h1
            v["h1"] = voimaluse_h1(A)
        if v["id"] in ("kontoritoo", "oppijad"):  # rühmalehed (30.11.2026, teine ring): pealkirja numbrid tulevad failist sisu/ryhmad.csv
            import ryhmalehed
            v["h1"] = {"kontoritoo": ryhmalehed.kontoritoo_h1, "oppijad": ryhmalehed.oppijad_h1}[v["id"]](A)
        taida(v["h1"], A)  # iga h1 mall peab olema täidetav, ka ehitamata vaatel
    valjund = Path(valjund)
    valjund.mkdir(parents=True, exist_ok=True)
    valmis = [v for v in vaated if v["olek"] == "valmis"]
    olemas = {v["fail"] for v in valmis} | {s["fail"] for v in valmis for s in v.get("alamlehed", [])}
    kirjutatud = {}
    # Plokkide laenamine vaadete vahel (abi.jaga): andja ehitatakse enne võtjat; sama plokki ei võta kaks vaadet
    from abi import laenud
    A["_laenatud"], A["_plokid"] = laenud(valmis), {}
    votjad = [j for v in valmis for s in v.get("alamlehed", []) if "vaade" not in s for j in s.get("jaotised") or [] if ":" in j]
    if len(set(votjad)) != len(votjad):
        raise EhitusViga(f"Sama plokk on laenatud kahte kohta: {sorted(j for j in set(votjad) if votjad.count(j) > 1)}")
    valmis = sorted(valmis, key=lambda v: any(":" in j for s in v.get("alamlehed", []) if "vaade" not in s for j in s.get("jaotised") or []))
    for v in valmis:
        if v["id"] == "saidikaart":
            sisu = lehed.saidikaart(A, v, vaated)
        elif v["id"] in lehed.EHITAJAD:
            sisu = lehed.EHITAJAD[v["id"]](A, v, vaated)
        else:
            raise EhitusViga(f"Vaade {v['id']} on „valmis“, aga sellel pole ehitajat (lehed.EHITAJAD)")
        if v.get("plokid_lehele"):  # ehitaja täitis ploklao (abi.jaga); lehte ei kirjutata
            continue
        nimi = v["menuu"] or {"avaleht": "Avaleht", "laud": "Analüüsilaud", "ettevotluslaud": "Ettevõtluse laud", "saidist": "Mis see sait on", "kuidas": "Kuidas lugeda", "saidikaart": "Saidikaart", "lahknevused": "Lahknevused ja värskus"}[v["id"]]
        pealkiri_ = "SEIRE · Tehisaru seire" if v["id"] == "avaleht" else f"{nimi} · Tehisaru seire"  # artefakti nimi „ID · Nimi“
        if getattr(sisu, "lehed", None):  # teema on jagatud alamlehtedeks
            nimed = {s["fail"]: s["nimi"] for s in v["alamlehed"]}
            for f, osa in sisu.lehed.items():
                t = pealkiri_ if f == v["fail"] else f"{nimi} · {nimed[f]} · Tehisaru seire"
                kirjutatud[f] = kest.leht(A, vaated, v, osa, t, fail=f)
        else:
            kirjutatud[v["fail"]] = kest.leht(A, vaated, v, sisu, pealkiri_)
    kirjutatud = suuna_ankrud(kirjutatud, vaated)
    kirjutatud = {f: valislingid(t) for f, t in kirjutatud.items()}
    for f, t in kirjutatud.items():
        kontrolli(f, t, olemas)
    kontrolli_ankrud(kirjutatud)
    kirjutatud = kolinud_ankrud(kirjutatud)
    for f, t in kirjutatud.items():
        (valjund / f).write_text(t, encoding="utf-8")
    import margendid  # andmestiku märgendid viitavad lehe ankrule: see peab olemas olema
    for leht, ankur in margendid.ankrud(A):
        if f'id="{ankur}"' not in kirjutatud.get(leht, ""):
            raise EhitusViga(f"Andmestiku märgend viitab olematule kohale {leht}#{ankur} (margendid.KOHAD)")
    kolinud = {v["vana_fail"]: f'{v["fail"]}#{v["ankur"]}' for v in valmis if v.get("plokid_lehele")}
    vanad = {**VANAD_AADRESSID, **kolinud}
    for vana, uus in vanad.items():
        leht, _, ankur = uus.partition("#")
        if leht not in kirjutatud or (ankur and f'id="{ankur}"' not in kirjutatud[leht]):
            raise EhitusViga(f"Vana aadress {vana} suunab olematule lehele või ankrule {uus}")
        (valjund / vana).write_text(suunaja(uus, vana in kolinud or None), encoding="utf-8")
    # Kadri 27.11.2026: saidil ei ole tema nime. Lähtekoodi märkmed („Kadri 8.11.2026 …“) jäävad repo, aga
    # avaldatud CSS-i ja JS-i lähevad ilma kommentaarideta.
    for nimi in ("tokenid.css", "stiil.css", "sait.js"):
        (valjund / nimi).write_text(ilma_markmeteta(nimi, (SIIN / nimi).read_text(encoding="utf-8")), encoding="utf-8")
    nime_kontroll(valjund)
    # Avalehe päise pilt (Kadri 8.11.2026, B7)
    (valjund / "pilt").mkdir(exist_ok=True)
    # Kadri 9.11.2026 07:18: heledas ja pehmes teemas pilt B (avaleht.jpg), tumedas pilt A (avaleht-tume.jpg)
    for nimi in ("avaleht.jpg", "avaleht-tume.jpg"):
        shutil.copyfile(SIIN / "pilt" / nimi, valjund / "pilt" / nimi)
    # Uudiste allikate logod (sait/lae_logod.py); kui kausta pole, on allikad tekstina
    if (SIIN / "pilt" / "logod").is_dir():
        shutil.copytree(SIIN / "pilt" / "logod", valjund / "pilt" / "logod", dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("*.json"))
    # Kadri 21.11.2026: sait on otsingumootoritele avatud (enne 8.11 alates keelatud). robots.txt näitab sisukaarti;
    # vercel.app aadressil jääb X-Robots-Tag noindex (vercel.json), et põhiaadress oleks ainult www.tehisaruseire.ee.
    (valjund / "robots.txt").write_text(ROBOTS, encoding="utf-8")
    (valjund / "sitemap.xml").write_text(sisukaart(kirjutatud), encoding="utf-8")
    return sorted(kirjutatud)


ROBOTS = f"User-agent: *\nAllow: /\nSitemap: {kest.SAIDI_AADRESS}sitemap.xml\n"


def sisukaart(kirjutatud):
    """Otsingumootorite sisukaart: ainult päris lehed (vanade aadresside suunajad mitte), avaleht esimesena."""
    lehed = sorted(kirjutatud, key=lambda f: (f != "index.html", f))
    read = "".join(f"<url><loc>{kest.aadress(f)}</loc></url>\n" for f in lehed)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{read}</urlset>\n'


if __name__ == "__main__":
    siht = Path(sys.argv[1]) if len(sys.argv) > 1 else VALJUND
    for f in ehita(siht):
        print(siht / f)
