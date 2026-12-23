"""Ameti kaardi plokid „Mis praegu toimub?“ ja „Kuhu liikuda?“ (ring „Ameti kaart töövooks“, A2 ja A3; Kadri otsus
21.12.2026 projektivestluses: „kõik sobib, jah.“).

Kõik siin on arvutus olemasolevatest andmetest; uusi allikaid ei lisandu:
  * kuulutused: sisu/toopakkumised-valdkonnad.csv (CV.ee ja CV Keskus, loetud iga päev) ja kuulutuste oskuste loendus
    (kasvavad.oskused). Ametit ei saa kuulutusega siduda, seepärast näitab kaart ametile lähimat CV.ee valdkonda.
    Seos (CV_VALDKOND) on seire oma ja on kaardil nii märgitud.
  * uudised: koguja väli „sektor“ (vaba tekst) → tööliik (UUDISTE_ALAD). Kaardil on ainult arv ja link uudiste lehele
    (otsus O3; uudised ise on ainult uudiste lehel).
  * sarnased ametid: ESCO põhioskuste kattuvus kahe ametirühma vahel (Jaccardi indeks). See on seire arvutus.

Tekstid pannakse kokku siin, mitte skriptis, et lauseid saaks testida ja keeletoimetada. Tulemus läheb faili
oskused.json (laaditakse alles kaardi avamisel).
"""
import datetime
import re
import sys
from pathlib import Path

SIIN = Path(__file__).resolve().parent
sys.path.insert(0, str(SIIN.parent / "sait"))
sys.path.insert(0, str(SIIN))

import kasvavad  # noqa: E402
from andmekiht import AndmeViga  # noqa: E402
from komponendid import e, kp, pr  # noqa: E402

# ---------------------------------------------------------------- amet → CV.ee valdkond

# ISCO-08 koodi algus → CV.ee valdkond; pikim sobiv algus võidab. Rühma tasemel reegel ja selle all erandid.
# Juhid on kõik valdkonnas „Juhtimine“, sest CV.ee-s on juhtide kuulutused seal sõltumata tegevusalast.
CV_VALDKOND = (
    ("1", "Juhtimine"),
    ("21", "Tehnika"), ("2120", "Infotehnoloogia"), ("213", "Põllumajandus / keskkonnakaitse"),
    ("2142", "Ehitus / kinnisvara"), ("2151", "Energeetika / elekter"), ("2152", "Elektroonika / telekommunikatsioon"),
    ("2153", "Elektroonika / telekommunikatsioon"), ("216", "Ehitus / kinnisvara"), ("2163", "Tootmine / töötlemine"),
    ("2166", "Turundus / reklaam"),
    ("22", "Tervishoid ja sotsiaaltöö"), ("225", "Põllumajandus / keskkonnakaitse"), ("2262", "Farmaatsia"),
    ("23", "Haridus / teadus"),
    ("241", "Finants / raamatupidamine"), ("2421", "Juhtimine"), ("2422", "Avalik sektor"),
    ("2423", "Personalijuhtimine"), ("2424", "Personalijuhtimine"),
    ("2431", "Turundus / reklaam"), ("2432", "Meedia / avalikud suhted"), ("2433", "Müük"), ("2434", "Müük"),
    ("25", "Infotehnoloogia"),
    ("261", "Õigusabi / juura"), ("262", "Kultuur / kunst / meelelahutus / sport"), ("263", "Haridus / teadus"),
    ("2634", "Tervishoid ja sotsiaaltöö"), ("2635", "Tervishoid ja sotsiaaltöö"),
    ("264", "Meedia / avalikud suhted"), ("265", "Kultuur / kunst / meelelahutus / sport"),
    ("31", "Tehnika"), ("3112", "Ehitus / kinnisvara"), ("3113", "Energeetika / elekter"),
    ("3114", "Elektroonika / telekommunikatsioon"), ("312", "Tootmine / töötlemine"), ("3123", "Ehitus / kinnisvara"),
    ("313", "Tootmine / töötlemine"), ("3131", "Energeetika / elekter"), ("314", "Põllumajandus / keskkonnakaitse"),
    ("3143", "Metsandus / puidutöötlemine"), ("315", "Logistika / transport"),
    ("32", "Tervishoid ja sotsiaaltöö"), ("3213", "Farmaatsia"), ("324", "Põllumajandus / keskkonnakaitse"),
    ("331", "Finants / raamatupidamine"), ("3311", "Pangandus / kindlustus"), ("3312", "Pangandus / kindlustus"),
    ("3315", "Pangandus / kindlustus"), ("332", "Müük"), ("3321", "Pangandus / kindlustus"), ("3323", "Kaubandus"),
    ("3324", "Kaubandus"), ("333", "Müük"), ("3331", "Logistika / transport"),
    ("3332", "Kultuur / kunst / meelelahutus / sport"), ("3333", "Personalijuhtimine"), ("3334", "Ehitus / kinnisvara"),
    ("334", "Administratiivtöö"), ("3342", "Õigusabi / juura"), ("3344", "Tervishoid ja sotsiaaltöö"),
    ("335", "Avalik sektor"), ("3355", "Korrakaitse / päästeteenistus / julgeolek"),
    ("3411", "Õigusabi / juura"), ("3412", "Tervishoid ja sotsiaaltöö"), ("3413", "Tervishoid ja sotsiaaltöö"),
    ("342", "Kultuur / kunst / meelelahutus / sport"), ("343", "Kultuur / kunst / meelelahutus / sport"),
    ("3434", "Turism / hotellindus / toitlustus"),
    ("35", "Infotehnoloogia"), ("352", "Elektroonika / telekommunikatsioon"),
    ("41", "Administratiivtöö"), ("42", "Teenindus"), ("421", "Pangandus / kindlustus"),
    ("4221", "Turism / hotellindus / toitlustus"), ("4224", "Turism / hotellindus / toitlustus"),
    ("431", "Finants / raamatupidamine"), ("432", "Logistika / transport"), ("44", "Administratiivtöö"),
    ("511", "Turism / hotellindus / toitlustus"), ("512", "Turism / hotellindus / toitlustus"),
    ("513", "Turism / hotellindus / toitlustus"), ("514", "Teenindus"), ("515", "Teenindus"), ("516", "Teenindus"),
    ("52", "Kaubandus"), ("524", "Müük"), ("5245", "Kaubandus"), ("5246", "Turism / hotellindus / toitlustus"),
    ("53", "Tervishoid ja sotsiaaltöö"), ("531", "Haridus / teadus"),
    ("54", "Korrakaitse / päästeteenistus / julgeolek"),
    ("6", "Põllumajandus / keskkonnakaitse"), ("621", "Metsandus / puidutöötlemine"),
    ("71", "Ehitus / kinnisvara"), ("72", "Tehnika"), ("73", "Tootmine / töötlemine"), ("74", "Energeetika / elekter"),
    ("742", "Elektroonika / telekommunikatsioon"), ("75", "Tootmine / töötlemine"), ("752", "Metsandus / puidutöötlemine"),
    ("81", "Tootmine / töötlemine"), ("817", "Metsandus / puidutöötlemine"), ("82", "Tootmine / töötlemine"),
    ("83", "Logistika / transport"),
    ("91", "Teenindus"), ("92", "Põllumajandus / keskkonnakaitse"), ("931", "Ehitus / kinnisvara"),
    ("932", "Tootmine / töötlemine"), ("933", "Logistika / transport"), ("94", "Turism / hotellindus / toitlustus"),
    ("95", "Kaubandus"), ("96", "Teenindus"),
)
PORTAAL = "CV.ee"
TEINE_PORTAAL = "CV Keskus"
MIN_SUUND = 20  # kui mõlemas aknas on keskmiselt alla 20 kuulutuse, ei öelda suunda: üks-kaks kuulutust muudaks selle
PROTSENT_PAEVI = 90  # protsenti näidatakse alles siis, kui aegrida on vähemalt kolm kuud pikk (Kadri otsus A2, 21.12.2026)


def cv_valdkond(kood):
    """CV.ee valdkond ametikoodile: pikim sobiv ISCO koodi algus."""
    parim = max(((len(p), v) for p, v in CV_VALDKOND if kood.startswith(p)), default=None)
    if parim is None:
        raise AndmeViga(f"Ameti kaart: ametil {kood} ei ole CV.ee valdkonda (kaart.CV_VALDKOND)")
    return parim[1]


def _suund(k0, k1):
    """Sõna selle kohta, kuidas oli VAREM võrreldes praegusega; None, kui kuulutusi on suuna ütlemiseks liiga vähe."""
    if k0 is None or k1 is None or max(k0, k1) < MIN_SUUND:
        return None
    p = (k1 / k0 - 1) * 100 if k0 else 100.0
    return "vähem" if round(p) >= kasvavad.PIIR_PORTAAL else "rohkem" if round(p) <= -kasvavad.PIIR_PORTAAL else "umbes sama palju"


def _pm(k0, k1):
    p = round((k1 / k0 - 1) * 100)
    return f'{"+" if p > 0 else "−" if p < 0 else ""}{abs(p)}%'


def kuulutused_valdkonniti(O=None, read=None):
    """{CV.ee valdkond: {"k": lause kuulutuste arvu ja suuna kohta, "t": lause tehisaru nimetavate kuulutuste kohta}}.
    Aknad on samad mis päris saidi tööportaalide võrdluses (kasvavad.portaalide_aknad): viimased 7 mõõtmispäeva ja 7
    mõõtmispäeva neli nädalat varem. Portaale ei liideta; CV Keskuse kohta öeldakse ainult suund ja ainult valdkonnas,
    mis on mõlemas portaalis sama sisuga (kasvavad.PAARID). O = kasvavad.oskused(A) või None; read = testide aegrida."""
    aknad = kasvavad.portaalide_aknad(read)
    if aknad is None:
        return {"seis": "", "valdkonnad": {}}
    arv, paevad, uus, vanad = aknad
    paevi = (datetime.date.fromisoformat(uus[-1]) - datetime.date.fromisoformat(vanad[-1])).days
    pikk = (datetime.date.fromisoformat(paevad[-1]) - datetime.date.fromisoformat(paevad[0])).days >= PROTSENT_PAEVI
    vahe = "Nelja nädalaga" if paevi == kasvavad.VAHE_PAEVI else f"{paevi} päevaga"
    # _suund ütleb, kui palju kuulutusi oli VAREM; lugeja küsib, kuhu see on liikunud (saidi ülevaatus 24.12.2026:
    # „Neli nädalat varem oli neid rohkem. CV Keskuses oli neid siis vähem.“ sai aru alles teisel lugemisel).
    muutus = {"rohkem": "on neid jäänud vähemaks", "vähem": "on neid lisandunud", "umbes sama palju": "on nende arv jäänud umbes samaks"}

    def kesk(p, v, dd):
        x = arv.get((p, v), {})
        return sum(x[d] for d in dd) / len(dd) if all(d in x for d in dd) else None

    teine = {a: b for _, a, b in kasvavad.PAARID}
    kokku = _suund(kesk(PORTAAL, "KOKKU", vanad), kesk(PORTAAL, "KOKKU", uus))
    ai = {}
    for f in (O or {}).get("valdkonniti") or []:
        ai[f["nimi"]] = (next((r["kuulutusi"] for r in f["oskused"] if r["nimi"] == "Tehisaru"), 0), f["loetavaid"])
    periood = f"{kp(uus[0])[:-5]}–{kp(uus[-1])}"
    out = {}
    for v in sorted({v for (p, v) in arv if p == PORTAAL and v != "KOKKU"}):
        k0, k1 = kesk(PORTAAL, v, vanad), kesk(PORTAAL, v, uus)
        if k1 is None:
            continue
        n = int(round(k1))
        t = (f'CV.ee valdkonnas „{e(v)}“ oli korraga üleval keskmiselt <b>{n} kuulutus{"" if n == 1 else "t"}</b> '
             f'(seitsme mõõtmispäeva keskmine, {periood}). ')
        s = _suund(k0, k1)
        if s is None:
            t += "Kuulutusi on nii vähe, et muutuse suunda ei saa öelda."
        else:
            t += f"{vahe} {muutus[s]}" + (f" (muutus {_pm(k0, k1)})" if pikk and s != "umbes sama palju" else "") + "."
            if v in teine:
                s2 = _suund(kesk(TEINE_PORTAAL, teine[v], vanad), kesk(TEINE_PORTAAL, teine[v], uus))
                if s2:
                    t += f" CV Keskuse samas valdkonnas {muutus[s2]}."
            if kokku:
                t += f" Kõigis CV.ee valdkondades kokku {muutus[kokku]}."
        if v in ai:
            a, b = ai[v]
            tt = (f"Selle valdkonna {b} loetava tekstiga kuulutusest " +
                  (f"nimetab tehisaru <b>{a}</b>" if a else "ei nimeta tehisaru <b>ükski</b>") + f" ({kp(O['kuupaev'])}).")
        elif O:
            tt = (f"Tehisaru nimetavaid kuulutusi selles valdkonnas eraldi ei loendata: loetava tekstiga kuulutusi on alla "
                  f"{O['valdkonna_miinimum']}.")
        else:
            tt = ""
        out[v] = {"k": t, "t": tt}
    return {"seis": uus[-1], "valdkonnad": out}


# ---------------------------------------------------------------- uudised → tööliik

UUDISTE_PAEVI = 30
# Tööliik → sõnad uudise väljal „sektor“ (koguja vaba tekst ettevõtte või teema tegevusala kohta). Sõna sobib, kui
# sektori mõni sõna ALGAB sellega; kahetäheline lühend peab olema terve sõna. Üldine tööturu-uudis („tööturg“) ei kuulu
# ühegi tööliigi alla. Tööliigid „Juhid“, „Kontor ja klienditeenindus“ ning „Põllumajandus ja lihttöö“ jäävad ilma,
# sest sektor ütleb tegevusala, mitte ametit.
UUDISTE_ALAD = {
    "it": ("it", "ikt", "tarkvara", "küberturv", "andmekesk", "tehnoloogia", "tehisaru", "pilveteenus", "mänguarendus",
           "videomäng", "digiriik", "andmed", "avaandmed"),
    "finants": ("pangandus", "finants", "kindlustus", "raamatupidami", "keskpank"),
    "oigus": ("avalik", "digiriik", "riik", "omavalitsus", "regulatsioon"),
    "haridus": ("haridus", "täiskasvanuharidus", "teadus", "digioskus"),
    "tervis": ("tervishoid", "tervis", "farmaatsia"),
    "toostus": ("tööstus", "mäetööstus", "energeetika", "tootmine", "transport", "masinaehitus", "lennundus"),
    "kommunikatsioon": ("meedia", "kirjast", "film", "kultuur", "mängutööstus", "raamatukogu"),
    "myyk": ("jaekaubandus", "kaubandus", "kiirkaubandus", "tarbekaubad", "turism", "ärireisi"),
    "insenerid": ("telekom", "side", "kiibid", "elektroonika"),
}


def uudise_alad(u):
    """Tööliigid, mille alla uudis käib (järjestatud loend, võib olla tühi)."""
    sonad = [s for s in re.split(r"[^a-zõäöüšž]+", (u.get("sektor") or "").lower()) if s]
    return [t for t, tyved in UUDISTE_ALAD.items()
            if any((s == ty if len(ty) <= 3 else s.startswith(ty)) for s in sonad for ty in tyved)]


def uudiste_arv(uudised, tana):
    """{tööliik: uudiseid viimase UUDISTE_PAEVI päeva jooksul} (päev loetakse uudise kuupäevast, mida lugeja näeb)."""
    piir = (tana - datetime.timedelta(days=UUDISTE_PAEVI)).isoformat()
    out = {t: 0 for t in UUDISTE_ALAD}
    for u in uudised:
        if piir < u["kuupaev"] <= tana.isoformat():
            for t in uudise_alad(u):
                out[t] += 1
    return out


# ---------------------------------------------------------------- sarnased ametid (ESCO oskuste kattuvus)

SARNASEID = 5        # kaardil kuni viis ametirühma
MIN_YHISEID = 5      # vähemalt nii palju ühiseid põhioskusi, muidu on kattuvus juhus
MIN_KATTUVUS = 0.07  # nõrgemat kattuvust ei näidata (21.12.2026 proov: veoautojuhi naabriks tuli „lemmikloomade hooldaja“)


def sarnased_ametid(O, koodid):
    """{kood: [[teine kood, kattuvus %], …]} PA633 ametirühmadele, suurim kattuvus ees.
    Ametirühma oskuste kaal = kui suures osas rühma ESCO ametitest on oskus põhioskus (rühma tüüpiline oskus kaalub
    rohkem kui ühe kitsa ameti oma). Kattuvus = kaalutud Jaccardi indeks: ühiste oskuste väiksemate kaalude summa
    jagatud kõigi oskuste suuremate kaalude summaga. Lihtne ühiste oskuste arv ei sobinud: suure oskuste loendiga rühm
    (kümned müüja- ja poejuhatajaametid) oli siis iga ameti esimene naaber."""
    from collections import Counter
    sag, n_am = {}, Counter()
    for _, k, ii in O["ametid"]:
        if k in koodid:
            sag.setdefault(k, Counter()).update(set(ii))
            n_am[k] += 1
    kaal = {k: {i: c / n_am[k] for i, c in sag[k].items()} for k in sag}
    summa = {k: sum(w.values()) for k, w in kaal.items()}
    out = {}
    for k, a in kaal.items():
        rr = []
        for k2, b in kaal.items():
            if k2 == k:
                continue
            yhis = set(a) & set(b)
            if len(yhis) < MIN_YHISEID:
                continue
            lug = sum(min(a[i], b[i]) for i in yhis)
            s = lug / (summa[k] + summa[k2] - lug)
            if s >= MIN_KATTUVUS:
                rr.append((s, k2))
        rr.sort(key=lambda r: (-r[0], r[1]))
        if rr:
            out[k] = [[k2, int(round(s * 100))] for s, k2 in rr[:SARNASEID]]
    return out


def hoive_muutused():
    """({ISCO kahekohaline rühm: [nimi, lühitekst]}, periood) Statistikaameti tööjõu-uuringust (TT2109), sama reegel mis
    lehel „Mida õppida?“: muutus on selge, kui see on vähemalt 2000 inimest ja 10% (kasvavad.ametiryhmad)."""
    R = kasvavad.ametiryhmad()
    out = {}
    for r in R["read"]:
        tekst = (("kasvas " if r["p"] > 0 else "kahanes ") + pr(abs(r["p"]), 0) + "%") if r["selge"] else "selget muutust ei olnud"
        for osa in r["isco"][2:].split("_"):
            out[osa] = [r["nimi"], tekst]
    return out, f'{R["alus"]}–{R["uusim"]}'


# ---------------------------------------------------------------- kõik koos faili oskused.json

def kaardi_andmed(A, tana, esco, ametid, tooliik_koodile, tooliigid):
    """Lisa failile oskused.json: plokid „Mis praegu toimub?“ (p) ja „Kuhu liikuda?“ (l, h).
    esco = ESCO oskuste fail, ametid = PA633 ametid, tooliigid = [(id, nimi)]."""
    koodid = {a["kood"] for a in ametid}
    O = kasvavad.oskused(A) if A.get("ai_kuulutused") else None
    K = kuulutused_valdkonniti(O)
    vv = sorted(K["valdkonnad"])
    arvud = uudiste_arv(A["uudised"], tana)
    hoive, periood = hoive_muutused()
    return {
        "p": {
            "seis": kp(K["seis"]) if K["seis"] else "",
            "v": [[v, K["valdkonnad"][v]["k"], K["valdkonnad"][v]["t"]] for v in vv],
            # amet → valdkonna indeks; −1, kui CV.ee-s sellist valdkonda sel päeval ei olnud
            "a": {k: (vv.index(cv_valdkond(k)) if cv_valdkond(k) in vv else -1) for k in sorted(koodid)},
            # None = tööliigil pole uudiste valdkonda (UUDISTE_ALAD), 0 = valdkond on, uudiseid ei olnud
            "u": {t: [nimi, arvud.get(t)] for t, nimi in tooliigid},
            "ua": {k: tooliik_koodile(k) for k in sorted(koodid)},
            "paevi": UUDISTE_PAEVI,
            "tana": kp(tana.isoformat()),
        },
        "l": sarnased_ametid(esco, koodid),
        "h": hoive,
        "hp": periood,
    }
