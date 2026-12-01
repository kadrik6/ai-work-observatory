"""Ettevõtete lehe tahvel „Kasutab või saab ka kasu?“ (Kadri 30.11.2026, ehitatud 1.12.2026).

Kasutus on riiklikus statistikas mõõdetud, kasu mitte. Tahvel paneb need kõrvuti ja iga rida ütleb oma tõendi liigi:
  1. kui paljud kasutavad (mõõdetud, rida tuleb lehed.ettevotted-ist);
  2. kui paljud saavad kasu: Statistikaameti tabeli näitajate loendis sellist näitajat ei ole (sisu/it-naitajad.json,
     loeb sait/lae_it_naitajad.py);
  3. kas kasu on Eesti ettevõtetes näha (registriandmete uuring, sisu/leiud-arvud.csv);
  4. mida näitavad katsed (rida tuleb lehed.ettevotted-ist).
Eesti kohta ei ole ühtki numbrit „nii paljud said kasu“ ja siin seda ka ei arvutata.
"""
import re

from andmekiht import AndmeViga
from komponendid import e, kp, pr

# Rühm = mida näitaja kirjeldab. Iga näitaja peab sobima täpselt ühte rühma; muidu on tabel muutunud ja rida tuleb üle vaadata.
RUHMAD = [
    ("tehnoloogia", "mis tehnoloogiat kasutatakse", r"kasutanud ettevõtted"),
    ("otstarve", "milleks", r"^Tehisintellekti kasutamine "),
    ("hankimine", "kuidas see hangiti", r"töötasid välja|kohandati|omandas|arendati|[Kk]asutati suletud"),
    ("kaalumine", "kas kasutamist kaaluti", r"kaalunud"),
    ("takistus", "miks ei kasutata", r"ei kasutata|ei ole ettevõttele vajalik"),
]
# Sõnad, millega näitaja küsiks tulemuse kohta. „kasutanud“ ja „kasutamine“ siia ei sobi (\bkasu\b on terve sõna).
TULEMUS = re.compile(r"\bkasu\b|kasum|mõju|tulemus|tootlik|sääst|\btulu|käive|käibe|efektiiv|tõhus|kokkuhoi|tasuv", re.I)
KOOS = "Tehisaru + töökorralduse muutus"
YKSI = "Tehisaru üksi"


def ruhmita(nimed):
    """Näitajate nimed → [(rühma võti, selgitus, arv)]. Peatab ehituse, kui mõni näitaja küsib tulemuse kohta või ei sobi ühtegi rühma."""
    tulemus = [n for n in nimed if TULEMUS.search(n)]
    if tulemus:
        raise AndmeViga("Statistikaameti tabelis on näitaja, mis võib küsida tehisaru tulemuse kohta: "
                        + "; ".join(tulemus) + ". Rida „Kui paljud saavad kasu?“ tuleb üle vaadata (sait/kasu_rida.py).")
    arvud = {v: 0 for v, _, _ in RUHMAD}
    for n in nimed:
        sobib = [v for v, _, muster in RUHMAD if re.search(muster, n)]
        if len(sobib) != 1:
            raise AndmeViga(f"Statistikaameti näitaja „{n}“ ei sobi täpselt ühte rühma ({sobib or 'ei ühtki'}); vaata üle sait/kasu_rida.py")
        arvud[sobib[0]] += 1
    tyhjad = [v for v, n in arvud.items() if not n]
    if tyhjad:
        raise AndmeViga(f"Statistikaameti näitajate loendis pole enam rühma {tyhjad}; vaata üle sait/kasu_rida.py")
    return [(v, selgitus, arvud[v]) for v, selgitus, _ in RUHMAD]


def tyhjad_ruudud(n, veerge=11, r=8, vahe=3):
    """Üks ruut = üks näitaja; kõik on tühjad, sest ükski ei käsitle kasu. Sama märk mis tahvli teistel ruutudel (tt-r9 maas)."""
    ridu = -(-n // veerge)
    out = "".join(f'<rect class="tt-r9 maas" x="{1 + (i % veerge) * (r + vahe)}" y="{1 + (i // veerge) * (r + vahe)}" width="{r}" height="{r}" rx="2"/>'
                  for i in range(n))
    w, h = veerge * (r + vahe) - vahe + 2, ridu * (r + vahe) - vahe + 2
    return (f'<svg class="tt-svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{n} näitajat, ükski ei käsitle kasu">{out}</svg>')


def statistika_rida(A, kasutus):
    """Rida „Kui paljud saavad kasu?“. `kasutus` on sama vaatlus, millest tuleb rea „Kui paljud kasutavad?“ number."""
    N = A.get("it_naitajad")
    if not N or not N.get("naitajad"):
        raise AndmeViga("Ettevõtete leht vajab faili sisu/it-naitajad.json (sait/lae_it_naitajad.py)")
    if N["tabel"] not in kasutus["allikas"]:
        raise AndmeViga(f"Näitajate loend on tabelist {N['tabel']}, aga kasutuse number allikast „{kasutus['allikas']}“; "
                        "lae loend samast tabelist (sait/lae_it_naitajad.py)")
    if str(kasutus["aasta"]) not in N["aastad"]:
        raise AndmeViga(f"Näitajate loend on aastate {N['aastad']} kohta, kasutuse number aastast {kasutus['aasta']}")
    R = ruhmita(N["naitajad"])
    n = len(N["naitajad"])
    loend = ", ".join(f"{e(selgitus)} ({arv})" for _, selgitus, arv in R[:-1]) + f" ja {e(R[-1][1])} ({R[-1][2]})"
    return dict(
        kys="Kui paljud saavad kasu?", ank="milleks", ava="Vaata, milleks tehisaru kasutatakse", sona="Statistika seda ei näita",
        arv=f"0 / {n}", all=f"näitajat käsitleb kasu; Statistikaameti ettevõtete tabel, {kasutus['aasta']}",
        pilt=tyhjad_ruudud(n),
        mrk=(f"Tabeli näitajad ütlevad, {loend}. Ükski ei ütle, kas ettevõte kasu mõõtis või sai. "
             "Seepärast ei saa statistikast lugeda, kui suur osa kasutajatest kasu saab; see ei tähenda, et kasu ei ole."),
        liik="näitajate loend", allikas=f"Statistikaamet {N['tabel']}", kuup="loend loetud " + kp(N["loetud"]))


def _ribad(read, skaala=30, w=120):
    """Kaks riba ühel skaalal (0…skaala %): üks tegevusala real."""
    osad, silt = [], []
    for i, (nimi, v) in enumerate(read):
        y = 2 + i * 10
        osad.append(f'<rect class="tv-bg" x="0" y="{y}" width="{w}" height="6" rx="3"/>'
                    f'<rect class="tv-v" x="0" y="{y}" width="{max(0.0, min(w, v / skaala * w)):.1f}" height="6" rx="3"><title>{e(nimi)} {pr(v)}%</title></rect>')
        silt.append(f"{nimi} {pr(v)}%")
    h = len(read) * 10
    return (f'<svg class="tv-osa" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{e("Koos töökorralduse muutusega: " + ", ".join(silt))}">{"".join(osad)}</svg>')


def eesti_rida(A):
    """Rida „Kas kasu on Eesti ettevõtetes näha?“: Eesti ettevõtete registriandmete uuring (Arenguseire, Vahter jt).
    Vastus sõnaga tuleb tabelist: kas seos leiti tehisaru üksi või ainult koos töökorralduse muutusega."""
    L = A["leiud"]["ars-tootlikkus"]
    arvud = [r for r in A["leiud_arvud"] if r["leid"] == L["id"]]
    koos = [(r["ruhm"], float(r["vaartus"]), r["olulisus"]) for r in arvud if r["silt"] == KOOS and r["vaartus"]]
    yksi = [r for r in arvud if r["silt"] == YKSI]
    if not koos or not yksi:
        raise AndmeViga(f"ars-tootlikkus: puudub rida „{KOOS}“ või „{YKSI}“")
    if any(r["vaartus"] for r in yksi):
        raise AndmeViga("ars-tootlikkus: tehisaru üksi on nüüd numbriga; rea „Kas kasu on Eesti ettevõtetes näha?“ vastus tuleb üle vaadata")
    kv = sorted(round(v) for _, v, _ in koos)
    vahemik = f"{kv[0]}–{kv[-1]}" if kv[0] != kv[-1] else str(kv[0])
    U = A["uuringud"].get("vahter2026") or {}
    m = re.search(r"andmed (\d{4})–(\d{4})", U.get("valim", ""))
    if not m:
        raise AndmeViga("vahter2026: valimi kirjeldusest ei leitud andmete aastaid")
    lopp = m.group(2)
    norgad = all(o == "nõrk" for _, _, o in koos)
    osad = ", ".join(f"{e(g[:1].lower() + g[1:])} +{pr(v)}%" for g, v, _ in koos)
    return dict(
        kys="Kas kasu on Eesti ettevõtetes näha?", ank="tootlikkus", ava="Ava Eesti ettevõtete uuring",
        sona="Ainult koos töökorralduse muutusega", arv=f"{vahemik}%",
        all=f"suurem tootlikkus; üks uuring, andmed kuni {lopp}",
        pilt=_ribad([(g, v) for g, v, _ in koos]),
        mrk=(f"Koos töökorralduse muutusega: {osad}"
             + ("; mõlemad on tabeli nõrgima statistilise olulisusega" if norgad and len(koos) == 2 else "") + ". "
             "Ilma töökorralduse muutuseta uuring statistiliselt olulist seost ei leidnud; see ei tähenda, et mõju oli null. "
             f"Andmed lõpevad {lopp}. aastaga, enne generatiivse tehisaru laia levikut" + ("" if U.get("retsenseeritud") else "; uuring on retsenseerimata") + "."),
        liik="registriandmed", allikas="Arenguseire Keskus (Vahter jt), " + L["koht"], kuup=kp(L["avaldatud"]))
