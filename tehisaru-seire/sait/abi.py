"""Vaadete ühised tükid: lehe algus, vastuse kast, pealkirja kontroll ja vaatelink.

Pealkirjad, mida mall {näitaja|riik|aasta|vorm} ei kata (loendid, tähtajad, uuringute numbrid), kontrollitakse siin:
ehitaja arvutab väärtuse andmetest ja kontrolli() kukub, kui vaated.json pealkiri ütleb muud.
"""
from andmekiht import AndmeViga
from komponendid import e
from kest import sellel_lehel
from pealkiri import taida

ARVSONAD = {0: "null", 1: "üks", 2: "kaks", 3: "kolm", 4: "neli", 5: "viis", 6: "kuus", 7: "seitse", 8: "kaheksa",
            9: "üheksa", 10: "kümme", 11: "üksteist", 12: "kaksteist", 13: "kolmteist",
            14: "neliteist", 15: "viisteist"}
OMASTAV = {1: "ühe", 2: "kahe", 3: "kolme", 4: "nelja", 5: "viie", 6: "kuue", 7: "seitsme", 8: "kaheksa",
           9: "üheksa", 10: "kümne"}
SEESTYTLEV = {2: "kahest", 3: "kolmest", 4: "neljast", 5: "viiest", 6: "kuuest", 7: "seitsmest", 8: "kaheksast",
              9: "üheksast", 10: "kümnest", 11: "üheteistkümnest", 12: "kaheteistkümnest",
              13: "kolmeteistkümnest", 14: "neljateistkümnest", 15: "viieteistkümnest"}
ALALEYTLEV = {1: "ühel", 2: "kahel", 3: "kolmel", 4: "neljal", 5: "viiel", 6: "kuuel", 7: "seitsmel", 8: "kaheksal",
              9: "üheksal", 10: "kümnel"}


def sonaga(n, kaane=None):
    """Väike arv tekstis sõnaga (EKI arvukirjutus; keeletoimetus 10.11.2026), suurem numbriga.
    kaane: None = nimetav, "omastav", "seestytlev" või "alaleytlev"."""
    tabel = {None: ARVSONAD, "omastav": OMASTAV, "seestytlev": SEESTYTLEV, "alaleytlev": ALALEYTLEV}[kaane]
    if n in tabel:
        return tabel[n]
    lopp = {None: "", "omastav": "", "seestytlev": "-st", "alaleytlev": "-l"}[kaane]
    return f"{n}{lopp}"


def kontrolli(vaade, *jupid):
    """Iga jupp (andmetest arvutatud tekst) peab olema vaate h1 mallis. Nii ei jää pealkiri andmetest maha."""
    for j in jupid:
        if j.lower() not in vaade["h1"].lower():
            raise AndmeViga(f"Vaate {vaade['id']} pealkiri ei klapi andmetega: oodatud „{j}“, mall: {vaade['h1']}")


def vastus(read, silt="Peamised numbrid"):
    """read: [(suur_html, tekst_html, allikas_html)]"""
    osad = "".join(f'<div><span class="big">{b}</span><p>{t}</p><p class="src">{s}</p></div>' for b, t, s in read)
    return f'<aside class="vastus" aria-label="{e(silt)}">{osad}</aside>'


def pea(A, vaade, lead, lingid, vastuse_read, aside=None):
    """aside: valmis numbriplaatide HTML (lukustatud KPI valik ver1); muidu vastus(vastuse_read).
    Kui kumbagi pole (nt teemalehe tahvel, 14.11.2026), on päis ühes veerus ja tühja kõrvalkasti ei tehta."""
    parem = aside or (vastus(vastuse_read) if vastuse_read else "")
    return f"""
<div class="pea{"" if parem else " yks"}">
  <div class="pea-tekst">
    <h1>{taida(vaade["h1"], A)}</h1>
    {f'<p class="lead">{lead}</p>' if lead else ""}
    {sellel_lehel(lingid)}
  </div>
  {parem}
</div>"""


def link(vaated, vid, tekst, ankur=""):
    """Link teisele vaatele ainult siis, kui see on valmis; muidu tavaline tekst (ehitus ei luba katkist linki)."""
    v = next((x for x in (vaated or []) if x["id"] == vid), None)
    if v and v["olek"] == "valmis":
        ankur = ankur or v.get("ankur", "")  # vaade, mille plokid on teise vaate lehel: link viib ploki, mitte lehe algusesse
        return f'<a href="{v["fail"]}{"#" + ankur if ankur else ""}">{e(tekst)}</a>'
    return e(tekst)


def a(url, tekst):
    if not url:
        raise AndmeViga(f"Lingil „{tekst}“ puudub aadress")
    return f'<a href="{e(url)}">{e(tekst)}</a>'


class Jagatud(str):
    """Vaade, mis on jagatud alamlehtedeks (Kadri 6.11.2026: pikad teemad eraldi lehtedeks).

    Sõnena on see kõigi alamlehtede sisu kokku (testid saavad otsida nagu varem); .lehed = {fail: sisu}.
    """
    lehed: dict

    def __new__(cls, lehed):
        s = super().__new__(cls, "".join(lehed.values()))
        s.lehed = lehed
        return s


def laenud(vaated):
    """Plokid, mille mõni vaade võtab teiselt vaatelt: alamlehe jaotis kujul „vaate-id:võti“ (uus ülesehitus 30.11.2026).
    Tagastab {"vaate-id:võti"}. Nii saab leht koosneda mitme ehitaja plokkidest ja iga plokk on saidil ühes kohas."""
    return {j for v in vaated for s in v.get("alamlehed", []) if "vaade" not in s for j in s.get("jaotised") or [] if ":" in j}


def jaga(A, vaade, lead, ree, plokid, aside=None):
    """plokid: [(võti, [(ankur, lühike nimi)], html)]. vaade["alamlehed"]: [{fail, nimi, h1?, lead?, jaotised:[võti]}].

    Esimene alamleht saab vaate pealkirja ja numbrikastid. Tühi html (nt andmeid pole) jäetakse välja.
    Ehitus kukub, kui mõni plokk jääb alamlehest välja või on kahes kohas.

    Laenamine: jaotis „teine-vaade:võti“ võtab ploki teise vaate ehitajalt. Laenatud plokk ei jää andja lehele.
    Andja peab olema ehitatud enne võtjat (ehita.py järjestab vaated); A["_laenatud"] ja A["_plokid"] täidab ehitus.

    Klõpsu taga (Kadri 1.12.2026, otsus O2): alamlehe „klopsu_taga“: {võti: [küsimus, mis sees on]} paneb need plokid
    lehe lõppu kokkupandud jaotisesse „Üksikasjad“. Ankrud jäävad tööle, sest sait.js avab ploki, kui link sinna viib.
    """
    vid = vaade["id"]
    laenatud = A.get("_laenatud", set())
    ladu = A.setdefault("_plokid", {})
    ladu[vid] = {p[0]: p for p in plokid}  # ka tühjad: võtja teab, et plokk on olemas, aga andmeid pole
    valja = {k for k in ladu[vid] if f"{vid}:{k}" in laenatud}
    plokid = [p for p in plokid if p[2].strip() and p[0] not in valja]
    alamad = [s for s in vaade.get("alamlehed", []) if "vaade" not in s]  # {"vaade": id} = teine vaade sama teema all
    if not alamad:
        return pea(A, vaade, lead, [l for _, ll, _ in plokid for l in ll], ree, aside=aside) + "".join(h for *_, h in plokid)
    voti = {p[0]: p for p in plokid}

    def vota(j):
        """Jaotise plokk: oma võti või „vaade:võti“. None = plokk on olemas, aga tühi."""
        if ":" not in j:
            return voti.get(j)
        andja, _, k = j.partition(":")
        if andja not in ladu:
            raise AndmeViga(f"Vaade {vid} võtab ploki {j}, aga vaade {andja} ei ole veel ehitatud (või pole „valmis“)")
        if k not in ladu[andja]:
            raise AndmeViga(f"Vaade {vid} võtab ploki {j}, aga vaatel {andja} sellist plokki pole: {sorted(ladu[andja])}")
        p = ladu[andja][k]
        return p if p[2].strip() else None

    omad = [k for s in alamad for k in s["jaotised"] if ":" not in k and k in voti]
    if sorted(omad) != sorted(voti) or len(set(omad)) != len(omad):
        raise AndmeViga(f"Vaate {vid} alamlehed ei jaga plokke täpselt: {sorted(voti)} vs {omad}")
    koik = [k for s in alamad for k in s["jaotised"]]
    if len(set(koik)) != len(koik):
        raise AndmeViga(f"Vaate {vid} alamlehtedel on sama plokk kaks korda: {sorted(k for k in set(koik) if koik.count(k) > 1)}")
    lehed = {}
    for i, s in enumerate(alamad):
        taga = s.get("klopsu_taga") or {}
        if set(taga) - set(s["jaotised"]):
            raise AndmeViga(f"Lehe {s['fail']} „klopsu_taga“ nimetab plokki, mida lehel pole: {sorted(set(taga) - set(s['jaotised']))}")
        koik_p = [(k, p) for k, p in ((k, vota(k)) for k in s["jaotised"]) if p]
        oma = [p for k, p in koik_p if k not in taga]
        peidus = [(k, p) for k, p in koik_p if k in taga]
        lingid = [l for _, ll, _ in oma for l in ll]
        if peidus:
            import teema_tahvel as tt
            uued = [(k.replace(":", "-"), taga[k][0], taga[k][1], p[2]) for k, p in peidus]
            on = [i for i, p in enumerate(oma) if tt.UKS_PEA in p[2]]
            if on:  # lehel on juba jaotis „Üksikasjad“: uued plokid lähevad selle algusesse, teist jaotist ei tehta
                oma[on[0]] = (oma[on[0]][0], oma[on[0]][1], tt.uksikasjade_ette(oma[on[0]][2], uued))
            else:
                oma.append(("klopsu-taga", [("h-uksikasjad", "Üksikasjad")], tt.uksikasjad(uued)))
                lingid.append(("h-uksikasjad", "Üksikasjad"))
        lingid = lingid if len(lingid) > 1 else []
        if i == 0:
            algus = pea(A, vaade, lead, lingid, ree, aside=aside)
        else:
            algus = f"""
<div class="pea yks alam-pea">
  <div class="pea-tekst">
    <h1>{taida(s["h1"], A)}</h1>
    {f'<p class="lead">{s["lead"]}</p>' if s.get("lead") else ""}
    {sellel_lehel(lingid) if lingid else ""}
  </div>
</div>"""
        lehed[s["fail"]] = algus + "".join(h for *_, h in oma)
    return Jagatud(lehed)


def alam_h1(vaade, fail, tekst):
    """Alamlehe h1 andmetest (sisuloogika 8.11.2026: h1 on vastuse lause, mitte teema nimi)."""
    s = next((s for s in vaade.get("alamlehed", []) if s.get("fail") == fail), None)
    if s is None:
        raise AndmeViga(f"Vaatel {vaade['id']} pole alamlehte {fail}")
    s["h1"] = tekst


def seotud(vaated, lingid):
    """Rida „Seotud“ lehe lõpus (Kadri 6.11.2026 22:27, ettepanek 8): lingid [(vaate id, tekst)] lähedastele teemadele."""
    li = " · ".join(link(vaated, vid, tekst) for vid, tekst in lingid)
    return f'<nav class="seotud" aria-label="Seotud teemad"><p><span>Seotud</span> {li}</p></nav>'
