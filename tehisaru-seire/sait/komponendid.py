"""Lehe komponendid: skaala (tulbad ja hantlid), tabel, allikarida, faktid, „Mida see ei näita“.

Graafikud tehakse ehitamise ajal staatiliseks HTML-iks (div-tulbad, mitte JS). Nii jääb tekst päris suuruseks ka
390 px laiusel, töötab ilma JavaScriptita ja on testitav. Skaala keeldub panemast eri võrreldavusklassi numbreid
samale teljele: jaga_klassid() paneb võrdlusaluse skaalale ja teised loendisse skaala alla.
"""
import html
import json
import re
from pathlib import Path

from andmekiht import EL, JUUR, VORRELDAVAD, AndmeViga

RIIGID = {
    "EE": "Eesti", "FI": "Soome", "SE": "Rootsi", "DK": "Taani", "NO": "Norra", "DE": "Saksamaa", "NL": "Holland",
    EL: "ELi keskmine", "UK": "Ühendkuningriik", "US": "USA", "CA": "Kanada",
    "AT": "Austria", "BE": "Belgia", "BG": "Bulgaaria", "CY": "Küpros", "CZ": "Tšehhi", "EL": "Kreeka",
    "ES": "Hispaania", "FR": "Prantsusmaa", "HR": "Horvaatia", "HU": "Ungari", "IE": "Iirimaa", "IT": "Itaalia",
    "LT": "Leedu", "LU": "Luksemburg", "LV": "Läti", "MT": "Malta", "PL": "Poola", "PT": "Portugal",
    "RO": "Rumeenia", "SI": "Sloveenia", "SK": "Slovakkia",
}
MARGENDID = {"b": "aegrea katkestus", "p": "esialgne", "e": "hinnang", "d": "määratlus erineb", "ep": "hinnang, esialgne"}
KUUD = ["jaanuar", "veebruar", "märts", "aprill", "mai", "juuni", "juuli", "august", "september", "oktoober",
        "november", "detsember"]


class VorreldavusViga(AndmeViga):
    """Eri võrreldavusklassi numbrid ühel teljel."""


def e(t):
    return html.escape(str(t), quote=True)


def pr(x, k=1):
    """Eesti kirjaviis, ümardus pooled üles (19,95 → 20,0), mitte kahendmurru järgi."""
    from decimal import ROUND_HALF_UP, Decimal
    d = Decimal(str(x)).quantize(Decimal(1).scaleb(-k), rounding=ROUND_HALF_UP)
    return f"{d:.{k}f}".replace(".", ",").replace("-", "−")


KUUD_SEES = ["jaanuaris", "veebruaris", "märtsis", "aprillis", "mais", "juunis", "juulis", "augustis", "septembris",
             "oktoobris", "novembris", "detsembris"]
KUUD_OM = ["jaanuari", "veebruari", "märtsi", "aprilli", "mai", "juuni", "juuli", "augusti", "septembri", "oktoobri",
           "novembri", "detsembri"]


def _kuu_aasta(x):
    """„2026-10“ või „oktoober 2026“ → (10, „2026“)"""
    x = str(x).strip()
    if "-" in x:
        a, k = x.split("-")[:2]
        return int(k), a
    k, a = x.lower().split()
    return KUUD.index(k) + 1, a


def kuus(x):
    """Kuu lause sees, nt „2026. aasta oktoobris“ (16.12.2026: „oli oktoober 2026 37 567“ oli käändeviga)."""
    k, a = _kuu_aasta(x)
    return f"{a}. aasta {KUUD_SEES[k - 1]}"


def kuu_om(x):
    """→ "2026. aasta novembri" (omastav, nt „… kohta“)"""
    k, a = _kuu_aasta(x)
    return f"{a}. aasta {KUUD_OM[k - 1]}"


def kp(iso):
    """2026-09-16 → 16.09.2026; 2026-06 → juuni 2026"""
    osad = str(iso).split("-")
    if len(osad) == 3:
        return f"{int(osad[2])}.{osad[1]}.{osad[0]}"
    if len(osad) == 2:
        return f"{KUUD[int(osad[1]) - 1]} {osad[0]}"
    return str(iso)


def riik(g):
    return RIIGID.get(g, g)


def margend(m):
    return f' <small>{e(MARGENDID.get(m, m))}</small>' if m else ""


def uks_klass(vaatlused):
    """Ühel teljel tohib olla ainult üks klass; „alus“ ja „sama“ loetakse üheks (sama küsitlus ja määratlus)."""
    klassid = {"alus/sama" if v["klass"] in VORRELDAVAD else v["klass"] for v in vaatlused}
    if len(klassid) > 1:
        raise VorreldavusViga(f"Ühel teljel on eri võrreldavusklassid: {sorted(klassid)} "
                              f"({sorted({(v['naitaja'], v['geo'], v['aasta']) for v in vaatlused})})")


def jaga_klassid(vaatlused, klass="alus"):
    """Skaalale ainult üks klass, teised loendina skaala alla märkega „ei ole otse võrreldav“."""
    return [v for v in vaatlused if v["klass"] == klass], [v for v in vaatlused if v["klass"] != klass]


def _telg(alg, lopp, samm, uhik, k=0):
    tick, x = [], alg
    while x <= lopp + 1e-9:
        tick.append(f'<span style="left:{(x - alg) / (lopp - alg) * 100:.2f}%">{pr(x, k)}</span>')
        x += samm
    return f'<div class="telg" aria-hidden="true"><span></span><span class="rada">{"".join(tick)}</span><span>{e(uhik)}</span></div>'


def ribad(vaatlused, lopp, fookus="EE", viide=None, viite_nimi="", samm=10, uhik="%", viite_liik=""):
    """Sorditud horisontaalsed tulbad nullist. vaatlused peavad olema ühes võrreldavusklassis."""
    uks_klass(vaatlused)
    jarjest = sorted(vaatlused, key=lambda v: -v["vaartus"])
    out = ['<div class="ribad" aria-hidden="true">']
    for v in jarjest:
        liik = "fookus" if v["geo"] == fookus else ("ref" if v["geo"] == EL else "")
        joon = f'<i class="joon {viite_liik}" style="left:{viide / lopp * 100:.2f}%"></i>' if viide is not None else ""
        pealkiri = f'{riik(v["geo"])} {v["aasta"]}: {pr(v["vaartus"])}{uhik} ({v["allikas"]})'
        out.append(f'<div class="rida {liik}" title="{e(pealkiri)}"><span class="n">{e(riik(v["geo"]))}</span><span class="rada">'
                   f'<span class="tulp" style="width:{v["vaartus"] / lopp * 100:.2f}%"></span>{joon}</span>'
                   f'<span class="v">{pr(v["vaartus"])}</span></div>')
    out.append(_telg(0, lopp, samm, uhik))
    out.append("</div>")
    if viide is not None:
        out.append(f'<p class="margis"><i class="{viite_liik}"></i>{e(viite_nimi)}</p>')
    return "".join(out)


def hantlid(paarid, alg, lopp, samm, uhik, k=1, fookus="EE", ref=EL, viide=None, viite_nimi="", lisa=None):
    """Kaks aastat ühel teljel. paarid: [(vana, uus)] vaatlusi; kõik ühes klassis. lisa: {geo: vaatlus} kriipsring."""
    koik = [v for p in paarid for v in p] + list((lisa or {}).values())
    uks_klass(koik)
    pos = lambda x: (x - alg) / (lopp - alg) * 100  # noqa: E731
    out = ['<div class="ribad hantlid" aria-hidden="true">']
    for v0, v1 in sorted(paarid, key=lambda p: -p[1]["vaartus"]):
        g = v1["geo"]
        liik = "fookus" if g == fookus else ("ref" if g == ref else "")
        a, b = sorted((pos(v0["vaartus"]), pos(v1["vaartus"])))
        joon = f'<i class="joon siht" style="left:{pos(viide):.2f}%"></i>' if viide is not None else ""
        lv = (lisa or {}).get(g)
        lisa_html = f'<span class="tapp lisa" style="left:{pos(lv["vaartus"]):.2f}%"></span>' if lv else ""
        pealkiri = f'{riik(g)}: {v0["aasta"]} {pr(v0["vaartus"], k)} → {v1["aasta"]} {pr(v1["vaartus"], k)}{"" if uhik.startswith("%") else " "}{uhik}'
        out.append(f'<div class="rida {liik}" title="{e(pealkiri)}"><span class="n">{e(riik(g))}</span><span class="rada">{joon}'
                   f'<span class="hant" style="left:{a:.2f}%;width:{b - a:.2f}%"></span>'
                   f'<span class="tapp vana" style="left:{pos(v0["vaartus"]):.2f}%"></span>'
                   f'<span class="tapp uus" style="left:{pos(v1["vaartus"]):.2f}%"></span>{lisa_html}</span>'
                   f'<span class="v">{pr(v0["vaartus"], k)} → {pr(v1["vaartus"], k)}</span></div>')
    out.append(_telg(alg, lopp, samm, uhik, 0 if samm >= 1 else 1))
    out.append("</div>")
    if viide is not None:
        out.append(f'<p class="margis"><i class="siht"></i>{e(viite_nimi)}</p>')
    return "".join(out)


def leiu_ribad(read, lopp, fookus_silt, samm=10, uhik="%"):
    """Uuringu numbrid (mitte statistika vaatlused). read: [(silt, väärtus või None, olulisus)]."""
    out = []
    for silt, v, ol in read:
        liik = "fookus" if silt == fookus_silt else ""
        vt = "ei olnud oluline" if v is None else "+" + pr(v) + ("*" if ol == "nõrk" else "")
        out.append(f'<div class="rida {liik}"><span class="n">{e(silt)}</span><span class="rada">'
                   f'<span class="tulp" style="width:{(v or 0) / lopp * 100:.2f}%"></span></span>'
                   f'<span class="v">{e(vt)}</span></div>')
    return "".join(out)


def telg(alg, lopp, samm, uhik):
    return _telg(alg, lopp, samm, uhik)


def lihtribad(read, lopp, samm=10, uhik="%", fookus=None, k=0):
    """Uuringu või raporti numbrid (mitte aegrea vaatlused), tulbad nullist. read: [(silt, väärtus, tekst)]."""
    out = ['<div class="ribad lihtne" aria-hidden="true">']
    for i, (silt, v, tekst) in enumerate(read):
        liik = "fookus" if fookus is not None and (i == fookus or silt == fookus) else ""
        out.append(f'<div class="rida {liik}"><span class="n" title="{e(silt)}">{e(silt)}</span><span class="rada">'
                   f'<span class="tulp" style="width:{min(v, lopp) / lopp * 100:.2f}%"></span></span>'
                   f'<span class="v">{e(tekst if tekst is not None else pr(v, k) + uhik)}</span></div>')
    out.append(_telg(0, lopp, samm, uhik))
    out.append("</div>")
    return "".join(out)


def muutus(read, alg, lopp, samm, uhik="%", fookus=None):
    """Muutus nullist mõlemale poole (uuringute leiud). read: [(silt, alamtekst, väärtus või (alg, lõpp), tekst)].
    Vahemik (näiteks −20…50%) on hele riba, mitte üks number."""
    pos = lambda x: (x - alg) / (lopp - alg) * 100  # noqa: E731
    null = pos(0)
    out = ['<div class="ribad muutus" aria-hidden="true">']
    for i, (silt, alam, v, tekst) in enumerate(read):
        liik = "fookus" if fookus is not None and i == fookus else ""
        if isinstance(v, tuple):
            a, b = sorted((pos(v[0]), pos(v[1])))
            riba = f'<span class="tulp vahemik" style="left:{a:.2f}%;width:{b - a:.2f}%"></span>'
        elif v == 0:
            riba = f'<span class="nullmark" style="left:{null:.2f}%"></span>'
        else:
            a, b = sorted((null, pos(v)))
            riba = f'<span class="tulp {"neg" if v < 0 else "pos"}" style="left:{a:.2f}%;width:{b - a:.2f}%"></span>'
        alam_html = f"<small>{e(alam)}</small>" if alam else ""
        out.append(f'<div class="rida {liik}"><span class="n">{e(silt)}{alam_html}</span><span class="rada">'
                   f'<i class="null" style="left:{null:.2f}%"></i>{riba}</span><span class="v">{e(tekst)}</span></div>')
    tick, x = [], alg
    while x <= lopp + 1e-9:
        tick.append(f'<span style="left:{pos(x):.2f}%">{"+" if x > 0 else ""}{pr(x, 0)}</span>')
        x += samm
    out.append(f'<div class="telg"><span></span><span class="rada">{"".join(tick)}</span><span>{e(uhik)}</span></div></div>')
    return "".join(out)


def aastatulbad(read, lopp, samm, uhik="%", k=1):
    """Püsttulbad aastate kaupa. read: [(aasta, väärtus, tegelik)]; prognoos on hele ja katkendäärega."""
    tulbad = []
    for a, v, tegelik in read:
        tulbad.append(f'<div class="at {"" if tegelik else "prognoos"}"><span class="v">{pr(v, k)}</span>'
                      f'<span class="tulp" style="height:{v / lopp * 100:.2f}%"></span><span class="a">{a}</span></div>')
    return f'<div class="aastatulbad" aria-hidden="true">{"".join(tulbad)}</div>'


def osad(osad_, pealdis=""):
    """Üks 100% riba osadest. osad_: [(nimi, arv, klass, kirjeldus)]. Arvud on tükid, mitte protsendid."""
    kokku = sum(o[1] for o in osad_)
    riba = "".join(f'<span class="osa {k}" style="width:{n / kokku * 100:.2f}%"><b>{n}</b></span>' for _, n, k, _ in osad_)
    selgitus = "".join(f'<li><i class="osa {k}"></i><span><b>{e(nimi)}: {n}</b> {kirj}</span></li>' for nimi, n, k, kirj in osad_)
    return (f'<div class="osad" aria-hidden="true">{riba}</div><ul class="osad-selgitus">{selgitus}</ul>'
            + (f'<p class="peidus">{e(pealdis)}</p>' if pealdis else ""))


def kohariba(read, n=27):
    """Eesti koht mitmes näitajas, 1 = parim. read: [(nimi, koht, alamtekst, link)]."""
    pos = lambda k: (k - 1) / (n - 1) * 100  # noqa: E731
    out = ['<div class="kohad">']
    for nimi, koht, alam, link in read:
        nimi_html = f'<a href="{e(link)}">{e(nimi)}</a>' if link else e(nimi)
        out.append(f'<div class="koht-rida"><span class="n">{nimi_html}<small>{e(alam)}</small></span>'
                   f'<span class="rada" aria-hidden="true"><i class="kesk" style="left:{pos((n + 1) / 2):.2f}%"></i>'
                   f'<span class="punkt" style="left:{pos(koht):.2f}%"></span></span>'
                   f'<span class="v"><b>{koht}.</b> / {n}</span></div>')
    margid = "".join(f'<span style="left:{pos(k):.2f}%">{k}.</span>' for k in (1, 7, 14, 20, 27))
    out.append(f'<div class="koht-rida telg" aria-hidden="true"><span></span><span class="rada">{margid}</span><span></span></div></div>')
    return "".join(out)


def ajajoon(sundmused, tana):
    """Tähtajad aja järjekorras. sundmused: [(kuupäev ISO, kuupäeva tekst, nimi, html, kellele)]. tana: ISO kuupäev."""
    out, aasta = ['<ol class="ajajoon">'], None
    jargmine = next((s[0] for s in sundmused if s[0] >= tana), None)
    for iso, kp_tekst, nimi, sisu, kellele in sundmused:
        a = iso[:4]
        liik = "moodas" if iso < tana else ("jargmine" if iso == jargmine else "tulekul")
        aasta_html = f'<span class="aasta">{a}</span>' if a != aasta else ""
        aasta = a
        olek = {"moodas": "kehtib", "jargmine": "järgmine", "tulekul": "tulekul"}[liik]
        # Möödunud tähtaeg on üks rida; selgitus on all klõpsu taga. Ees olevatel on selgitus kohe näha.
        kirjeldus = "" if liik == "moodas" else f"<p>{sisu}</p>"
        out.append(f'<li class="{liik}">{aasta_html}<span class="kp">{e(kp_tekst)}</span><div><h3>{e(nimi)}</h3>'
                   f'{kirjeldus}<p class="kellele"><span class="olek-{liik}">{olek}</span> · {e(kellele)}</p></div></li>')
    out.append("</ol>")
    moodas = [s for s in sundmused if s[0] < tana]
    if moodas:
        read = "".join(f"<tr><td>{e(s[1])}</td><td><b>{e(s[2])}</b><br>{s[3]}</td></tr>" for s in moodas)
        out.append(f'<details class="lisa"><summary>Mida möödunud tähtajad tähendavad ({len(moodas)})</summary>'
                   f'<div class="tbl"><table><thead><tr><th scope="col">Kuupäev</th><th scope="col">Mida tähendab</th></tr></thead>'
                   f'<tbody>{read}</tbody></table></div></details>')
    return "".join(out)


def sihiriba(praegu, siht, lopp, uhik, k=1, fookus=False):
    """Kui kaugel sihist: praegune tulp ja sihi joon ühel oma teljel (iga siht oma real, ei liideta).
    Fookusvärv ainult vaate pealkirjas nimetatud sihil, teised on halli kontekstina."""
    return (f'<span class="sihiriba{" fookus" if fookus else ""}" aria-hidden="true"><span class="tulp" style="width:{praegu / lopp * 100:.2f}%"></span>'
            f'<i class="joon siht" style="left:{siht / lopp * 100:.2f}%"></i></span>')


def tbl_div(tel="", lisa=""):
    """Tabeli ümbrise algus. `tel` ütleb, kuidas lai tabel telefonis ära mahub (Kadri 25.11.2026: külgsuunas ei kerita,
    tabeli rida jääb üheks reaks). Sõnad tühikuga: „-3“ peidab telefonis 3. veeru, „1:6em“ annab 1. veerule laiuse,
    „v3“ jätab aastatabelist alles esimese veeru ja kolm viimast aastat. Peidetud veerud toob tagasi nupp
    „Näita kõiki veerge“ (sait.js). Reeglid on failis stiil.css (.tbl.tf)."""
    kl, stiil = ["tbl"] + lisa.split(), []
    for osa in tel.split():
        if osa == "v3":
            kl.append("tv3")
        elif osa.startswith("-"):
            kl.append(f"tp-{int(osa[1:])}")
        else:
            nr, laius = osa.split(":")
            stiil.append(f"--t{int(nr)}:{laius}")
    if tel:
        kl.insert(1, "tf")
    st = f' style="{";".join(stiil)}"' if stiil else ""
    return f'<div class="{" ".join(kl)}"{st}>'


def tabel(pais, read, fookus_rida=None, piir=False, pealdis="", numbrid=None, tel=""):
    """numbrid: veergude indeksid, mis joondatakse paremale (vaikimisi kõik peale esimese). tel: vt tbl_div."""
    numbrid = set(range(1, len(pais))) if numbrid is None else set(numbrid)
    th = "".join(f'<th scope="col"{" class=v" if i in numbrid else ""}>{e(p)}</th>' for i, p in enumerate(pais))
    tr = []
    for i, r in enumerate(read):
        kl = ' class="fookus"' if fookus_rida is not None and i == fookus_rida else ""
        tr.append(f"<tr{kl}>" + "".join(f'<td{" class=v" if j in numbrid else ""}>{c}</td>' for j, c in enumerate(r)) + "</tr>")
    cap = f'<caption class="peidus">{e(pealdis)}</caption>' if pealdis else ""
    return (f'{tbl_div(tel)}<table{" data-piir" if piir else ""}>{cap}<thead><tr>{th}</tr></thead>'
            f'<tbody>{"".join(tr)}</tbody></table></div>')


def allikarida(osad):
    """osad: [(tekst, url, lisatekst)]"""
    jupid = []
    for tekst, url, lisa in osad:
        if not url:
            raise AndmeViga(f"Allikal „{tekst}“ puudub link")
        # sulud sulgudes ei ole loetavad: „(1. peatükk, joonis 1.5 (lk 22))“ → „(1. peatükk, joonis 1.5, lk 22)“
        lisa = re.sub(r" \(([^()]*)\)", r", \1", lisa) if lisa else lisa
        jupid.append(f'<a href="{e(url)}">{e(tekst)}</a>' + (f" ({e(lisa)})" if lisa else ""))
    return '<p class="allikas">Allikas: ' + "; ".join(jupid) + ".</p>"


def faktid(read, koik_lahti=False):
    """read: [(märgis, klass, html)]; klass ∈ {"", "risk", "s"}.

    Hoiatused („risk“) ja tõlgendused („s“) jäävad nähtavale. Neutraalsed täpsustused (piirang, ümardus, kes vastas)
    lähevad klõpsu taha, et paneelis oleks vähem teksti (Kadri 7.11.2026: „teksti on liiga palju“). Kui hoiatust ega
    tõlgendust pole, jääb esimene rida nähtavale, et paneel ei jääks ilma selgituseta."""
    li = lambda m, k, t: f'<li><span class="mark-l {k}">{e(m)}</span><span>{t}</span></li>'  # noqa: E731
    if koik_lahti:
        return '<ul class="faktid">' + "".join(li(*r) for r in read) + "</ul>"
    naha = [r for r in read if r[1]]
    peida = [r for r in read if not r[1]]
    if not naha and peida:
        naha, peida = peida[:1], peida[1:]
    out = '<ul class="faktid">' + "".join(li(*r) for r in naha) + "</ul>" if naha else ""
    if peida:
        nimed = ", ".join(e(r[0][:1].lower() + r[0][1:]) for r in peida)
        out += (f'<details class="faktid-lisa"><summary>Täpsustused: {nimed}</summary>'
                f'<ul class="faktid">{"".join(li(*r) for r in peida)}</ul></details>')
    return out


def vastavus(hinnang, tekst):
    """Kas andmed vastavad küsimusele: jah / osaliselt / ei, joon ja lühike silt (Kadri 7.11.2026: vähem korduvat teksti)."""
    silt = {"jah": "Vastab küsimusele.", "osaliselt": "Vastab osaliselt.", "ei": "Ei vasta küsimusele."}[hinnang]
    return f'<p class="vastab {e(hinnang)}"><b>{silt}</b> {tekst}</p>'


def ei_naita(piirangud, lisa=""):
    return f'<ul>{"".join(f"<li>{e(p)}</li>" for p in piirangud)}</ul>{lisa}'


# ---------------------------------------------------------------- ELi kaart

KUJU = JUUR / "raportid" / "euroopa.json"  # Natural Earth (avalik omand), tehtud raportid/tee_euroopa_kaart.py
_kuju = None


def _dp(pts, tol):
    """Douglas–Peucker: jätab alles punktid, mis muudavad kuju rohkem kui tol ühikut."""
    if len(pts) < 3:
        return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    dx, dy = x1 - x0, y1 - y0
    pikk = (dx * dx + dy * dy) ** 0.5 or 1e-9
    kaugus = [abs(dy * x - dx * y + x1 * y0 - y1 * x0) / pikk for x, y in pts[1:-1]]
    i = max(range(len(kaugus)), key=kaugus.__getitem__)
    if kaugus[i] <= tol:
        return [pts[0], pts[-1]]
    return _dp(pts[:i + 2], tol)[:-1] + _dp(pts[i + 1:], tol)


def _ala(pts):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))) / 2


def _rongad(tee):
    """Tee rõngasteks; punktid jäävad algse tekstina, et naabrite ühised punktid oleksid täpselt võrdsed."""
    out = []
    for alam in re.findall(r"M[^M]*", tee):
        pts = re.findall(r"(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)", alam)
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts = pts[:-1]
        if len(pts) >= 3:
            out.append(pts)
    return out


def _f(pts):
    return [(float(x), float(y)) for x, y in pts]


def lihtsusta_koik(teed, tol=1.8, min_ala=6.0):
    """Kõik riigid korraga, nii et naabrite ühine piir lihtsustub mõlemal pool ühtemoodi (Kadri 4.11.2026:
    piirjooned ühtlase laiusega). Rõngas lõigatakse kohtades, kus punkti omanike hulk muutub; iga lõik
    lihtsustatakse üks kord ja sama lõik naabril saab sama tulemuse. Väikesed saared kaovad, aga iga riigi
    suurim osa jääb alles (Malta, Luksemburg)."""
    from collections import defaultdict
    rongad = {g: _rongad(t) for g, t in teed.items()}
    omanik = defaultdict(set)
    for g, rr in rongad.items():
        for pts in rr:
            for q in pts:
                omanik[q].add(g)
    vahemalu = {}

    def loik(seg):
        votme = tuple(seg) if seg[0] <= seg[-1] else tuple(reversed(seg))
        if votme not in vahemalu:
            vahemalu[votme] = [q for q in _dp(_f(votme), tol)]
        tul = vahemalu[votme]
        return tul if votme == tuple(seg) else list(reversed(tul))

    out = {}
    for g, rr in rongad.items():
        if not rr:
            out[g] = ""
            continue
        suurim = max(rr, key=lambda pts: _ala(_f(pts)))
        osad = []
        for pts in rr:
            if pts is not suurim and _ala(_f(pts)) < min_ala:
                continue
            n = len(pts)
            soled = [i for i in range(n) if omanik[pts[i]] != omanik[pts[i - 1]] or omanik[pts[i]] != omanik[pts[(i + 1) % n]]]
            if len(soled) < 2:
                soled = [0, n // 2]
            lihtne = []
            for j, i0 in enumerate(soled):
                i1 = soled[(j + 1) % len(soled)]
                seg = pts[i0:i1 + 1] if i1 > i0 else pts[i0:] + pts[:i1 + 1]
                lihtne += loik(seg)[:-1]
            if len(lihtne) < 3:  # väike saar (Malta): DP ahendaks selle jooneks, jäta algsed punktid
                lihtne = _f(pts)
            ymar = []
            for x, y in lihtne:
                q = (round(x, 1), round(y, 1))
                if not ymar or ymar[-1] != q:
                    ymar.append(q)
            if len(ymar) >= 3:
                osad.append("M" + "L".join(f"{x:g},{y:g}" for x, y in ymar) + "Z")
        out[g] = "".join(osad)
    return out


def lae_kuju(fail=KUJU, tol=1.8):
    global _kuju
    if _kuju is None:
        d = json.loads(Path(fail).read_text(encoding="utf-8"))
        koik = lihtsusta_koik({**d["el"], **{"bg-" + g: t for g, t in d["taust"].items()}}, tol)
        _kuju = {"viewBox": d["viewBox"], "el": {g: koik[g] for g in d["el"]},
                 "taust": {g: koik["bg-" + g] for g in d["taust"]}}
    return _kuju


def kaart(vaatlused, piirid, fookus="EE", viide=None, viite_nimi="", uhik="%", kuju=None):
    """ELi riikide kaart, värv näitab suurust (üks toon, hele → tume). Kõik vaatlused ühes klassis.

    piirid: klasside alumised piirid, nt (0, 10, 20, 30, 40); viimane klass on „ja üle“.
    Legend on HTML-is, et tekst jääks päris suuruseks ka telefonis. Eesti eraldi silti kaardil ei ole (Kadri 11.11.2026):
    Eesti on piirjoonega ja legendil, riigi nimi ja number tulevad hõljudes või koputades, samuti kõrvalolevast tabelist
    või graafikust (sait.js seob kaardi sama jaotise ridadega). Taustariikidel nime ei ole: need ei ole ELi skaalal.
    """
    uks_klass(vaatlused)
    kuju = kuju or lae_kuju()
    vv = {v["geo"]: v for v in vaatlused}
    puudu = sorted(set(vv) - set(kuju["el"]))
    if puudu:
        raise AndmeViga(f"Kaardil pole kuju: {puudu}")
    if min(v["vaartus"] for v in vaatlused) < piirid[0]:
        raise AndmeViga("Kaardi klassid ei kata kõiki väärtusi")
    klass = lambda x: max(i for i, p in enumerate(piirid) if x >= p)  # noqa: E731
    osad = [f'<path class="bg" d="{t}"/>' for _, t in sorted(kuju["taust"].items())]
    viimane = ""
    for g, tee in sorted(kuju["el"].items()):
        v = vv.get(g)
        if v is None:
            osad.append(f'<path class="na" d="{tee}" data-n="{e(riik(g))}" data-v="andmeid pole" data-a=""/>')
            continue
        # Hõljuksilt (sait.js): riik ja number suurelt, aasta väikselt. Allikat siin pole: see on kõigil riikidel sama ja
        # on graafiku all allikareal (Kadri 12.11.2026: „it does not give any information there, and it wastes space“).
        tk = (f'<path class="k{klass(v["vaartus"])}{" fookus" if g == fookus else ""}" d="{tee}" data-n="{e(riik(g))}" '
              f'data-v="{pr(v["vaartus"])}{e(uhik)}" data-a="{v["aasta"]}"/>')
        if g == fookus:
            viimane = tk  # Eesti viimasena, et piirjoon jääks peale
        else:
            osad.append(tk)
    osad.append(viimane)


    # Legend: astmeline riba 0 … ülemine piir, peal ELi keskmine ja Eesti
    lopp = piirid[-1] + (piirid[-1] - piirid[-2])
    pos = lambda x: min(x, lopp) / lopp * 100  # noqa: E731
    lahtrid = "".join(f'<i class="k{i}" style="left:{pos(p):.2f}%;width:{pos(piirid[i + 1] if i + 1 < len(piirid) else lopp) - pos(p):.2f}%"></i>'
                      for i, p in enumerate(piirid))
    margid = "".join(f'<span style="left:{pos(p):.2f}%">{pr(p, 0)}</span>' for p in piirid)
    margid += f'<span class="lopp" style="left:100%">{e(uhik)}</span>'
    noolid = ""
    ee = vv[fookus]["vaartus"] if fookus in vv else None
    if viide is not None:
        pool = "v" if ee is None or ee >= viide else "p"  # sildid lähevad eri suunda, et ei kattuks
        noolid += f'<em class="viit {pool}" style="left:{pos(viide):.2f}%"><span>{e(viite_nimi)}</span></em>'
    if ee is not None:
        pool = "p" if viide is None or ee >= viide else "v"
        noolid += f'<em class="viit fookus {pool}" style="left:{pos(ee):.2f}%"><span>{e(riik(fookus))}</span></em>'
    legend = (f'<div class="kaart-legend" aria-hidden="true"><div class="riba">{lahtrid}{noolid}</div>'
              f'<div class="margid">{margid}</div></div>')
    return (f'<div class="kaart-ala"><div class="kaart"><div class="kaart-vihje" hidden></div><svg viewBox="{kuju["viewBox"]}" aria-hidden="true" focusable="false">'
            f'{"".join(osad)}</svg></div>{legend}</div>')


def _esimesed(n, n_koik, nupp=False):
    """Nupu ja aria nimi omasõnaga (keeletoimetus 10.11.2026): esiviisik, esikümme, esimesed 15, kõik (27)."""
    if n >= n_koik:
        return f"kõik ({n})" if nupp else f"kõik {n}"
    return {5: "esiviisik", 10: "esikümme"}.get(n, f"esimesed {n}")


def jarjestuse_muutus(seeriad, aastad, fookus, teine=None, piirid=(5, 10), silt="Järjestus", lai=(1040, 240, 260),
                      kitsas=(358, 24, 200), vaikimisi=10, rida_lai=28):
    """Järjestuse muutuse graafik (bump chart) aastate kaupa (Kadri 7.11.2026, näidise järgi).

    seeriad: {nimi: {aasta: koht}}; koht puudub = Statistikaamet ei avaldanud (joon katkeb).
    Iga Top N kohta (piirid + kõik) kaks SVG-d: lai (sildid mõlemal pool) ja kitsas (telefon, sildid paremal).
    Top N vaates joonistatakse ainult kohad 1…N: rida, mis kukub välja või tuleb sisse, algab või lõpeb seal, kus ta esimeses N-s
    on (Kadri 2.12.2026 12:40: punktiirjooned „allpool“ olid segane puntras). sait.js: nupud ja klõps esiletõstmiseks.
    """
    n_koik = max(k for s in seeriad.values() for k in s.values())
    tasemed = [p for p in piirid if p < n_koik] + [n_koik]
    idd = {n: f"s{i}" for i, n in enumerate(seeriad)}

    def svg(N, on_lai):
        aastad_v = aastad if on_lai else aastad[-6:]  # telefonis viimased 6 aastat, muidu jääb aastate vahe liiga kitsaks
        W, vasak, parem = lai if on_lai else kitsas
        rida, ulal = (rida_lai, 40) if on_lai else (26, 34)  # rida_lai: kaardi kõrval tihedam (Kadri 5.12.2026)
        H = ulal + N * rida + (12 if on_lai else 10)
        samm = (W - vasak - parem) / (len(aastad_v) - 1)
        X = lambda i: vasak + i * samm  # noqa: E731
        Y = lambda k: ulal + (k - 0.5) * rida  # noqa: E731
        o = [f'<svg class="bump {"lai" if on_lai else "kitsas"}" viewBox="0 0 {W} {H}" style="max-width:{W}px" role="group" aria-label="{e(silt)}, {_esimesed(N, n_koik)}">']
        for i, a in enumerate(aastad_v):
            o.append(f'<text class="bump-a" x="{X(i):.1f}" y="{ulal - 18}" text-anchor="middle">{a if on_lai else "’" + str(a)[2:]}</text>')
        jrk = sorted(seeriad, key=lambda n: (n == fookus, n == teine))  # esiletõstetud joonistatakse viimasena (peal)
        esimene = True  # üks Tab-peatus SVG kohta (roving tabindex, kasutusloogika 11.11.2026); nooled liiguvad sait.js-is
        for n in jrk:
            s = seeriad[n]
            kl = "bs" + (" f" if n == fookus else "") + (" t" if n == teine else "")
            g = [f'<g class="{kl}" data-s="{idd[n]}" tabindex="{0 if esimene else -1}" role="button" aria-label="{e(n)}">']
            punktid = [(i, s[a]) for i, a in enumerate(aastad_v) if a in s and s[a] <= N]
            if not punktid:
                continue
            esimene = False
            for (i0, k0), (i1, k1) in zip(punktid, punktid[1:]):
                if i1 != i0 + 1:
                    continue  # aasta puudub või rida oli esimesest N-st väljas: joon katkeb
                x0, y0, x1, y1 = X(i0), Y(k0), X(i1), Y(k1)
                m = (x0 + x1) / 2
                tee = f"M{x0:.1f},{y0:.1f} C{m:.1f},{y0:.1f} {m:.1f},{y1:.1f} {x1:.1f},{y1:.1f}"
                g.append(f'<path class="bj" d="{tee}"/>')
                # Nähtamatu lai joon hõljumiseks (Kadri 12.11.2026: peenikest joont oli raske tabada)
                g.append(f'<path class="bh" d="{tee}"/>')
            for i, k in punktid:
                y = Y(k)
                g.append(f'<circle class="bp" cx="{X(i):.1f}" cy="{y:.1f}" r="3.5"/>')
                g.append(f'<circle class="bk" cx="{X(i):.1f}" cy="{y:.1f}" r="10"/><text class="bkn" x="{X(i):.1f}" y="{y + 4:.1f}" text-anchor="middle">{k}</text>')
            # sildid: vasakul esimese aasta koht, paremal viimase aasta koht
            i0, k0 = punktid[0]
            if on_lai and i0 == 0:
                g.append(f'<text class="bl" x="{vasak - 14}" y="{Y(k0) + 4.5:.1f}" text-anchor="end">{e(n)} {k0}</text>')
            elif not on_lai and i0 == 0:
                g.append(f'<text class="bl" x="{vasak - 12}" y="{Y(k0) + 4.5:.1f}" text-anchor="end">{k0}</text>')
            i1, k1 = punktid[-1]
            if i1 == len(aastad_v) - 1:
                g.append(f'<text class="bl" x="{W - parem + 14}" y="{Y(k1) + 4.5:.1f}">{k1} {e(n)}</text>')
            g.append("</g>")
            o.extend(g)
        o.append("</svg>")
        return "".join(o)

    vaike = vaikimisi if vaikimisi in tasemed else tasemed[-1]
    nupud = "".join(f'<button type="button" data-n="{N}" aria-pressed="{"true" if N == vaike else "false"}">'
                    f'{_esimesed(N, n_koik, nupp=True)}</button>' for N in tasemed)
    vaated = "".join(f'<div class="bump-v" data-n="{N}"{"" if N == vaike else " hidden"}>{svg(N, True)}{svg(N, False)}</div>'
                     for N in tasemed)
    return f'<div class="bump-k"><div class="kogus bump-n" role="group" aria-label="Mitu rida näidata">Näita{nupud}</div>{vaated}</div>'
