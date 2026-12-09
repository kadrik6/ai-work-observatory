"""Rühmalehed menüüpunkti „Kes mida teeb?“ all (uus ülesehitus, teine ring, 30.11.2026):
„Kontoritöö ja spetsialistid“ (kontoritoo.html) ning „Õppijad ja tööotsijad“ (oppijad.html).

Iga leht vastab kolmele küsimusele: mida rühm teeb, mis on aastaga muutunud ja mis takistab. Reeglid:
  - leht on Eesti kohta (Kadri 30.11.2026): esikohal on Eesti uusim number ja Eesti enda muutus; ELi keskmine ja Soome
    on ainult plokis „Võrdlus ELiga“ klõpsu taga, sama aasta Eurostati ridadest;
  - jagaja sobib küsimusega (Kadri 26.11.2026): tööl kasutamine on hõivatutest või ametirühmast, mitte kõigist inimestest;
  - ametirühmade lõige on ainult Eurostatis ja ainult ühe aasta kohta. Muutus aastaga ja takistused on seepärast kõigi
    hõivatute kohta (Statistikaamet IT71 ja IT72) ning leht ütleb seda välja;
  - mittekasutamise põhjuseid (IT72) ei liideta: üks inimene võib olla mitme põhjuse all. Neid ei võrrelda ka Eurostati
    tabeliga isoc_ai_iaiuxr (lahknevus C6 on selgitamata);
  - lahter, mida Statistikaamet ei avalda (väike rühm), jääb tühjaks ja leht ütleb seda; arvu ei tuletata.
Kogu elanikkonna numbrid, digioskused ja Eesti koht ELis on lehe kes-mida-teeb.html üksikasjades.
"""
import teema_tahvel as tt
import teemamall as tm
from andmekiht import AndmeViga
from avaleht_tahvel import osariba
from kes_mida_teeb import (EE, ELK, EUROSTAT, FI, INIMESED, KASUTAS, LYLITI, OPPES, SA_INIM, TOOL, Ryhmad, _allikas, _vaike, a_rida,
                           hantliread, laiad_ribad, muutuse_tabel, p0, suur, vordlus)
from komponendid import e, kp, pr, tabel

ISIKLIK = "I_IUAIPR"
F_KONTOR, F_OPPIJAD = "kontoritoo.html", "oppijad.html"
# Kasutuse eesmärk (Statistikaameti sõnastus: „isiklikes tegevustes“, „tööalaselt“, „õpingutega seoses“): (nimi joonisel, sõna lauses)
EESMARK = {KASUTAS: ("Mis tahes eesmärgil", "mis tahes eesmärgil"), ISIKLIK: ("Isiklikes tegevustes", "isiklikes tegevustes"),
           TOOL: ("Tööl", "tööl"), OPPES: ("Õpingutes", "õpingutes")}
# Statistikaameti tabeli IT72 põhjused (sõnastus on allika oma): (nimi joonisel, vastus tahvlil)
POHJUS = {"I_IUAIR_0": ("Puudus vajadus", "puudub vajadus"), "I_IUAIR_2": ("Puudus oskus", "puudub oskus"),
          "I_IUAIR_3": ("Mure privaatsuse või turvalisuse pärast", "mure privaatsuse pärast"),
          "I_IUAIR_1": ("Ei teadnud tööriista olemasolust", "ei tea tööriistast"), "I_IUAIR_4": ("Muu põhjus", "muu põhjus")}
PIIR_MUUTUS = 2  # protsendipunkti: väiksemat muutust ei nimetata kasvuks ega languseks (veapiire tabelis ei ole)


def _paar(R, tabel_, naitaja, ryhm):
    """(aasta varem, uusim) Statistikaameti tabelist; puuduv lahter on None (avaldamata)."""
    y = R.aasta[tabel_]
    return tuple(R.v(tabel_, naitaja, "inimesed", ryhm, EE, a_) for a_ in (y - 1, y))


def _vaja(R, tabel_, naitaja, ryhm):
    paar = _paar(R, tabel_, naitaja, ryhm)
    if None in paar:
        raise AndmeViga(f"ryhmad.csv: Statistikaameti {tabel_} rida puudub ({naitaja}, {ryhm}); käivita sait/lae_ryhmad.py")
    return paar


def _muutuse_sona(v0, v1):
    d = v1 - v0
    return "Peaaegu sama" if abs(d) < PIIR_MUUTUS else f"{'Kasv' if d > 0 else 'Langus'} {p0(abs(d))} punkti"


def _muutus(yn, v0, v1):
    return f"{yn}; aasta varem {p0(v0)}% ({'+' if v1 >= v0 else '−'}{p0(abs(v1 - v0))} punkti)"


def _pohjused(R, ryhm):
    """[(kood, nimi, aasta varem või None, uusim või None)] selles järjekorras, nagu POHJUS; täiesti tühi rida jääb välja."""
    out = [(k, POHJUS[k][0], *_paar(R, "IT72", k, ryhm)) for k in POHJUS]
    return [r for r in out if r[2] is not None or r[3] is not None]


def _takistuse_sona(pohjused, mittekasutajaid):
    """Suurim uusima aasta põhjus sõnaga. „Enamasti“ ainult siis, kui seda nimetas üle poole mittekasutajatest."""
    uued = [r for r in pohjused if r[3] is not None]
    if not uued:
        raise AndmeViga("IT72: uusima aasta kohta ei ole ühtki põhjust avaldatud")
    k, _nimi, _v0, v1 = max(uued, key=lambda r: r[3])
    return ("Enamasti " if v1 > mittekasutajaid / 2 else "Kõige sagedamini ") + POHJUS[k][1], k, v1


def _pohjuste_tabel(yn, pohjused, pealdis):
    def lahter(v):
        return pr(v) if v is not None else '<span class="va-p">ei ole avaldatud</span>'
    return tabel(["Põhjus", f"{yn - 1}, %", f"{yn}, %", "Muutus, punkti"],
                 [[e(n), lahter(v0), lahter(v1), (("+" if v1 >= v0 else "−") + pr(abs(v1 - v0))) if None not in (v0, v1) else "–"]
                  for _k, n, v0, v1 in pohjused], pealdis=pealdis, tel="1:46%")


def _piirangud(read):
    return "".join(f"<li><b>{e(t.split('. ')[0])}.</b> {e(t.split('. ', 1)[1])}</li>" for t in read)


def _rida(kys, sona, v, all_, ank, ava, mrk, allikas, kuup, eel=None, leht=""):
    d = dict(kys=kys, ank=ank, ava=ava, sona=sona, arv=f"{p0(v)}%", all=all_,
             pilt=osariba(v, 100, eu=eel, silt=f"{p0(v)}%" + (f", aasta varem {p0(eel)}%" if eel is not None else "")),
             mrk=mrk, liik="mõõdetud", allikas=allikas, kuup=kuup)
    if leht:
        d["leht"] = leht
    return d


KRIIPS = '<span class="tv-lg eu"></span>kriips = aasta varem. '


# ---------------------------------------------------------------- Kontoritöö ja spetsialistid

def kontoritoo_h1(A):
    R = Ryhmad(A)
    v = R.inimene(TOOL, "ISCO0_5")
    if v is None:
        raise AndmeViga("ryhmad.csv: kontori- ja teenindusametite tööalane kasutus puudub")
    h0, h1_ = R.eesti_vaja(TOOL, "SAL_SELF_FAM")
    return (f"Kontori- ja teenindusametites kasutab tehisaru tööl **{p0(v)}%** ¦ See on {R.aasta['isoc_ai_iaiu']}. aasta number, ametirühmade kohta uuemat ei ole; "
            f"rühma kuuluvad juhid, spetsialistid, ametnikud ning teenindus- ja müügitöötajad. "
            f"Kõigist hõivatutest kasutas tehisaru tööl {R.aasta['IT71']}. aastal {p0(h1_)}%, aasta varem {p0(h0)}%. ¶ "
            f'[Eurostat, isoc_ai_iaiu]({EUROSTAT.format("isoc_ai_iaiu")}) ({R.aasta["isoc_ai_iaiu"]}); '
            f'[Statistikaamet, tabel IT71]({SA_INIM.format("IT71")}) ({R.aasta["IT71"]})')


def kontoritoo(A, vaade, vaated):
    from abi import jaga, link
    R = Ryhmad(A)
    y, yn = R.aasta["isoc_ai_iaiu"], R.aasta["IT71"]
    if R.aasta["IT72"] != yn:
        raise AndmeViga("Kontoritöö leht: Statistikaameti tabelid IT71 ja IT72 on eri aastast")
    G = "ISCO0_5"
    nimi, _lyh, maaratlus = INIMESED[G]
    kuup_in, url_in = kp(R.kuup["isoc_ai_iaiu"]), EUROSTAT.format("isoc_ai_iaiu")
    kuup_sa, url_sa = kp(R.kuup["IT71"]), SA_INIM.format("IT71")
    kuup_72, url_72 = kp(R.kuup["IT72"]), SA_INIM.format("IT72")

    # ---- mida nad teevad: ametirühm, Eurostati aasta
    ee = {n: R.inimene(n, G) for n in (TOOL, KASUTAS, OPPES)}
    if None in ee.values():
        raise AndmeViga("ryhmad.csv: kontori- ja teenindusametite read puuduvad")
    if ee[TOOL] > ee[KASUTAS]:
        raise AndmeViga("Kontoritöö leht: tööl kasutajaid ei saa olla rohkem kui kasutajaid kokku")
    ainult_mujal = ee[KASUTAS] - ee[TOOL]  # sama rühm ja küsitlus; tööl kasutajad on kasutajate osa
    vrd = [(EESMARK[n][0], "", ee[n], R.inimene(n, G, ELK), R.inimene(n, G, FI)) for n in (TOOL, KASUTAS, OPPES)
           if R.inimene(n, G, ELK) is not None]
    ametid = sorted(((INIMESED[g][0], INIMESED[g][1], R.inimene(TOOL, g)) for g in ("ISCO_ICT", G, "SAL_SELF_FAM", "ISCO6_9")
                     if R.inimene(TOOL, g) is not None), key=lambda r: -r[2])

    # ---- mis on aastaga muutunud: kõik hõivatud, Statistikaamet
    H = "SAL_SELF_FAM"
    hoiv = {n: _vaja(R, "IT71", n, H) for n in (KASUTAS, ISIKLIK, TOOL, OPPES)}
    hoiv_read = [(EESMARK[n][0], "", *hoiv[n]) for n in (KASUTAS, ISIKLIK, TOOL, OPPES)]
    t0, t1 = hoiv[TOOL]

    # ---- mis takistab: kõik hõivatud, Statistikaamet IT72
    pohj = _pohjused(R, H)
    mitte0, mitte1 = 100 - hoiv[KASUTAS][0], 100 - hoiv[KASUTAS][1]
    tak_sona, tak_kood, tak_v = _takistuse_sona(pohj, mitte1)
    oskus = _paar(R, "IT72", "I_IUAIR_2", H)
    tak_eel = _paar(R, "IT72", tak_kood, H)[0]

    read = [
        _rida("Kui paljud kasutavad tehisaru tööl?", _vaike(ee[TOOL]), ee[TOOL], f"{y}, {nimi.lower()}", "ametis", "Ava kasutus ametirühmas",
              f"{e(suur(maaratlus))}. Ametirühmade kohta uuemat numbrit ei ole. ELi võrdlus ({y}): ELi keskmine {p0(vrd[0][3])}%.",
              "Eurostat isoc_ai_iaiu", kuup_in),
        _rida("Mis on aastaga muutunud?", _muutuse_sona(t0, t1), t1, f"kõik hõivatud tööl, {_muutus(yn, t0, t1)}", "muutus", "Ava muutus aastaga",
              KRIIPS + "Ametirühmade lõiget Statistikaamet ei avalda, seepärast on muutus kõigi hõivatute kohta: "
              + e(INIMESED[H][2]) + ".", "Statistikaamet IT71", kuup_sa, eel=t0),
        _rida("Mis takistab?", tak_sona, tak_v, f"hõivatutest, {yn}" + (f"; aasta varem {p0(tak_eel)}%" if tak_eel is not None else "")
              + (f"; oskuse puudust nimetas {p0(oskus[1])}%" if oskus[1] is not None and tak_kood != "I_IUAIR_2" else ""),
              "takistab", "Ava mittekasutamise põhjused",
              (KRIIPS if tak_eel is not None else "") + f"Tehisaru ei kasutanud {yn}. aastal {p0(mitte1)}% hõivatutest (aasta varem {p0(mitte0)}%). "
              "Üks inimene võib olla mitme põhjuse all, seepärast põhjuseid ei liideta.", "Statistikaamet IT72", kuup_72, eel=tak_eel),
    ]
    a_read = [a_rida(f"{nimi}: tööl", y, "Eurostat", ee[TOOL], el=vrd[0][3])]
    a_read += [a_rida(f"Kõik hõivatud: {EESMARK[n][1]}", yn, "Statistikaamet", hoiv[n][1], hoiv[n][0], R.inimene(n, H, ELK) if n != ISIKLIK else None)
               for n in (TOOL, KASUTAS, ISIKLIK, OPPES)]
    a_read += [a_rida(f"Ei kasuta: {n.lower()}", yn, "Statistikaamet", v1, v0) for _k, n, v0, v1 in pohj if v1 is not None]
    analuus = (tabel(["Näitaja", "Uusim, %", "Aasta varem, %", "Muutus, punkti", f"ELi keskmine {y}, %"], a_read,
                     pealdis=f"{nimi} ja kõik hõivatud Eestis: uusim number, aasta varasem tase, muutus ja ELi keskmine", tel="1:34% -3")
               + f'<p class="alam">Muutus on protsendipunktides sama allika kahe aasta vahel. Ametirühma kohta on avaldatud ainult {y}. aasta. '
                 f"ELi keskmine on {y}. aasta kohta (Eurostat); mittekasutamise põhjuseid ELiga ei võrrelda, sest Eurostati ja Statistikaameti arvud lahknevad ja põhjus on selgitamata. "
                 "Kasutuse kasv ei ole iseenesest hea ega halb, seepärast näitab nool ainult suunda.</p>")
    sec_tahvel = tt.vastustahvel(
        "tahvel", "Kuidas kasutavad tehisaru kontoritöötajad ja spetsialistid?",
        f'Kõik numbrid on Eesti kohta. Ametirühma number on {y}. aastast, hõivatute read {yn}. aastast<span class="v-kokku"> ja kriips ribal näitab aasta varasemat taset</span>.',
        read, ees=LYLITI, lisa=analuus)

    sec_ametis = f"""
<section class="jaotis" id="ametis" aria-labelledby="h-ametis">
  <header>
    <h2 id="h-ametis">{tm.kys("Kui paljud kasutavad tehisaru tööl?", f"{p0(ee[TOOL])}%; veel {p0(ainult_mujal)}% kasutab seda ainult väljaspool tööd")}</h2>
    <p class="alam">{y}. aasta, {e(nimi.lower())}: {e(maaratlus)}. Mis tahes eesmärgil kasutas tehisaru {p0(ee[KASUTAS])}% rühmast.</p>
  </header>
  <div class="kaks vordne">
    <figure aria-labelledby="g-ametis">
      <figcaption><span class="gt" id="g-ametis">{e(nimi)}: tehisaru kasutus eesmärgi järgi, Eesti, {y}, % rühmast</span>
        <span class="gs">Generatiivse tehisaru tööriistad viimase kolme kuu jooksul, inimeste enda vastused. Üks inimene võib olla mitmel real.</span></figcaption>
      {laiad_ribad([(EESMARK[n][0], "", ee[n]) for n in (KASUTAS, TOOL, OPPES)], 100, 20, fookus=EESMARK[TOOL][0], k=0)}
      <p class="peidus">{e("; ".join(f"{EESMARK[n][0]}: {p0(ee[n])}%" for n in (KASUTAS, TOOL, OPPES)))}.</p>
      {_allikas([("Eurostat, isoc_ai_iaiu, Eesti rida", url_in, "uuendatud " + kuup_in)])}
      <details><summary>Näita võrdlust ELiga ja rühma määratlust</summary><div>
        {vordlus(vrd, y, f"{nimi}: tehisaru kasutus eesmärgi järgi, {y}", f"ELi võrdlus on {y}. aasta kohta.", url_in, "Eurostat, isoc_ai_iaiu", kuup_in, "Eesmärk")}
        <ul class="kmt-piir"><li><b>{e(nimi)}</b>: {e(maaratlus)}.</li></ul></div></details>
    </figure>
    <figure aria-labelledby="g-ametid-k">
      <figcaption><span class="gt" id="g-ametid-k">Tehisaru tööl kasutanud inimesed Eestis ametirühma järgi, {y}, % rühmast</span>
        <span class="gs">Rühmad kattuvad osaliselt: IT-spetsialistid on kontori- ja teenindusametite sees. Ridu ei liideta.</span></figcaption>
      {laiad_ribad(ametid, 100, 20, fookus=nimi, k=0)}
      <p class="peidus">{e("; ".join(f"{n}: {p0(v)}%" for n, _, v in ametid))}.</p>
      {_allikas([("Eurostat, isoc_ai_iaiu, Eesti rida", url_in, "uuendatud " + kuup_in)])}
    </figure>
  </div>
  <p class="ps">Ametirühmade võrdlus ELiga: {link(vaated, "kes", "ülevaate leht", "ametid")}. Oma ameti hinnang ja töötajate arv: <a href="too-minu-amet.html">Minu amet</a>.</p>
</section>"""

    kasv = max(hoiv_read, key=lambda r: r[3] - r[2])
    sec_muutus = f"""
<section class="jaotis" id="muutus" aria-labelledby="h-muutus">
  <header>
    <h2 id="h-muutus">{tm.kys("Mis on aastaga muutunud?", f"Tööl kasutab tehisaru {p0(t1)}% hõivatutest, aasta varem {p0(t0)}%")}</h2>
    <p class="alam">Ametirühmade kohta on avaldatud ainult {y}. aasta, seepärast on muutus kõigi hõivatute kohta. Kõige rohkem kasvas kasutus
      {e(EESMARK[next(n for n in EESMARK if EESMARK[n][0] == kasv[0])][1])}: {p0(kasv[2])}%-lt {p0(kasv[3])}%-le.</p>
  </header>
  <figure aria-labelledby="g-muutus">
    <figcaption><span class="gt" id="g-muutus">Tehisaru kasutanud hõivatud Eestis eesmärgi järgi, {yn - 1} → {yn}, % hõivatutest</span>
      <span class="gs">Tühi ring on {yn - 1}, täidetud {yn}. Üks inimene võib olla mitmel real; ridu ei liideta.</span></figcaption>
    {hantliread(hoiv_read, 100, 20, fookus=EESMARK[TOOL][0])}
    <p class="peidus">{e("; ".join(f"{n}: {pr(v0)}% → {pr(v1)}%" for n, _, v0, v1 in hoiv_read))}.</p>
    {_allikas([("Statistikaamet, IT71", url_sa, "avaldatud " + kuup_sa)])}
    <details><summary>Näita andmetabelit</summary><div>{muutuse_tabel(yn, hoiv_read, f"Tehisaru kasutanud hõivatud eesmärgi järgi, {yn - 1} ja {yn}", "Eesmärk")}</div></details>
  </figure>
</section>"""

    pohj_joon = [(n, "", v0, v1) for _k, n, v0, v1 in pohj if None not in (v0, v1)]
    lopp = 10 * -(-max(max(r[2], r[3]) for r in pohj_joon) // 10)
    summa = sum(v1 for *_r, v1 in pohj if v1 is not None)
    kattub = (f" Põhjuste osakaalud annavad kokku {p0(summa)}%, rohkem kui on mittekasutajaid ({p0(mitte1)}%): osa inimesi on mitme põhjuse all."
              if summa > mitte1 else "")
    sec_takistab = f"""
<section class="jaotis" id="takistab" aria-labelledby="h-takistab">
  <header>
    <h2 id="h-takistab">{tm.kys("Mis takistab?", f"{e(tak_sona)}: nii vastas {p0(tak_v)}% hõivatutest")}</h2>
    <p class="alam">Tehisaru ei kasutanud {yn}. aastal {p0(mitte1)}% hõivatutest, aasta varem {p0(mitte0)}%. Mittekasutajaid jäi vähemaks
      ja iga põhjuse osakaal kõigist hõivatutest vähenes.{f" Oskuse puudust nimetas {p0(oskus[1])}% hõivatutest (aasta varem {p0(oskus[0])}%)." if None not in oskus else ""}</p>
  </header>
  <figure aria-labelledby="g-takistab">
    <figcaption><span class="gt" id="g-takistab">Miks hõivatud tehisaru ei kasuta, Eesti, {yn - 1} → {yn}, % kõigist hõivatutest</span>
      <span class="gs">Tühi ring on {yn - 1}, täidetud {yn}. Jagaja on kõik hõivatud, mitte ainult mittekasutajad.</span></figcaption>
    {hantliread(pohj_joon, lopp, 10, fookus=POHJUS[tak_kood][0])}
    <p class="peidus">{e("; ".join(f"{n}: {pr(v0)}% → {pr(v1)}%" for n, _, v0, v1 in pohj_joon))}.</p>
    {_allikas([("Statistikaamet, IT72", url_72, "avaldatud " + kuup_72)])}
    <details><summary>Näita andmetabelit ja selgitust</summary><div>
      {_pohjuste_tabel(yn, pohj, f"Tehisaru mittekasutamise põhjused, hõivatud, {yn - 1} ja {yn}, % kõigist hõivatutest")}
      <p class="alam">Küsiti internetikasutajatelt, kes tehisaru ei kasutanud.{kattub} Eurostati tabeli arvud on teised ja
        lahknevus on selgitamata, seepärast neid kahte allikat ei võrrelda ({link(vaated, "lahknevused", "lahknevused", "lahknevused")}).</p></div></details>
  </figure>
  <p class="ps">Tööandja pool: {link(vaated, "ettevotted", "milleks ettevõtted tehisaru kasutavad ja mis neid takistab", "milleks")} ning
    {link(vaated, "ettevotted", "mida firmad töötajatele lubavad", "ligipaas")}. Tehisaru töökuulutustes ja tööriistad: <a href="voimalus-samas-ametis.html">Samas ametis edasi</a>.</p>
</section>"""

    sec_piir = f"""
<section class="jaotis" id="ei-naita" aria-labelledby="h-ei-naita">
  <header><h2 id="h-ei-naita">Mida need numbrid ei näita</h2></header>
  <ul class="kmt-piir">{_piirangud([
      "Täpset ametit. Kontori- ja teenindusametite sees on nii juhid, raamatupidajad ja juristid kui ka müüjad ja klienditeenindajad; eraldi ameti kohta küsitlus numbrit ei anna.",
      f"Ametirühma {yn}. aasta numbrit. Statistikaamet ametirühmade lõiget ei avalda; see tuleb Eurostatist umbes aasta hiljem.",
      "Kui sageli ja milleks täpselt. Kasutajaks loetakse igaüks, kes kasutas generatiivse tehisaru tööriista viimase kolme kuu jooksul vähemalt korra.",
      "Kas kasutamine teeb tööd paremaks. Seda näitavad katsed ja uuringud, mitte kasutuse osakaal.",
      "Miks vajadust ei nähta. Küsitlus ei küsi, kas töös ei ole sobivaid ülesandeid, kas tööandja ei luba või kas inimene ei ole proovinud.",
  ])}</ul>
  <p class="ps">Kõigi 16–74-aastaste numbrid, digioskused ja Eesti koht ELis: {link(vaated, "inimesed", "kõik inimesed")}.</p>
</section>"""

    t_allikad = tm.allikate_plokk([
        ("Ametirühm ja ELi võrdlus, Eurostat isoc_ai_iaiu", url_in, R.kuup["isoc_ai_iaiu"], f"{y}, 16–74-aastased; Eesti, ELi keskmine ja Soome"),
        ("Hõivatud eesmärgi järgi, Statistikaamet IT71", url_sa, R.kuup["IT71"], f"{yn - 1} ja {yn}; % kõigist hõivatutest"),
        ("Mittekasutamise põhjused, Statistikaamet IT72", url_72, R.kuup["IT72"], f"{yn - 1} ja {yn}; % kõigist hõivatutest, põhjuseid ei liideta"),
    ])
    lead = ""  # Kadri 9.12.2026: kes rühma kuulub, on nüüd pealkirja all esimeses lauses
    return jaga(A, vaade, lead, [], [
        ("tahvel", [("tahvel", "Ülevaade")], sec_tahvel),
        ("ametis", [("ametis", "Kasutus tööl")], sec_ametis),
        ("muutus", [("muutus", "Muutus aastaga")], sec_muutus),
        ("takistab", [("takistab", "Mis takistab")], sec_takistab),
        ("ei-naita", [("ei-naita", "Mida ei näita")], sec_piir),
        ("allikad", [("t-allikad", "Allikad")], t_allikad),
    ])


# ---------------------------------------------------------------- Õppijad ja tööotsijad

def oppijad_h1(A):
    R = Ryhmad(A)
    s0, s1 = R.eesti_vaja(KASUTAS, "STUD")
    u0, u1 = R.eesti_vaja(KASUTAS, "UNE")
    # Kadri 9.12.2026 (pealkirjade läbivaatus): muutus on pealkirjas (töötutel on see lehe suurim), lause all ütleb numbrite piiri
    return (f"Tehisaru kasutab **{p0(s1)}% õppijatest** ja {p0(u1)}% töötutest; aasta varem {p0(s0)}% ja {p0(u0)}% ¦ "
            f"{R.aasta['IT71']}. aasta küsitlus; mõlemad rühmad on selles väikesed, seepärast on numbrid suurema veaga. "
            f"Küsitlus ei küsi, kas tehisaru kasutati töö otsimiseks. ¶ "
            f'[Statistikaamet, tabel IT71]({SA_INIM.format("IT71")}), avaldatud {kp(R.kuup["IT71"])}')


def oppijad(A, vaade, vaated):
    from abi import jaga, link
    R = Ryhmad(A)
    y, yn = R.aasta["isoc_ai_iaiu"], R.aasta["IT71"]
    if R.aasta["IT72"] != yn:
        raise AndmeViga("Õppijate leht: Statistikaameti tabelid IT71 ja IT72 on eri aastast")
    kuup_in, url_in = kp(R.kuup["isoc_ai_iaiu"]), EUROSTAT.format("isoc_ai_iaiu")
    kuup_sa, url_sa = kp(R.kuup["IT71"]), SA_INIM.format("IT71")
    kuup_72, url_72 = kp(R.kuup["IT72"]), SA_INIM.format("IT72")
    S, U = "STUD", "UNE"
    JRK = (KASUTAS, OPPES, ISIKLIK, TOOL)
    stud = {n: _vaja(R, "IT71", n, S) for n in JRK}
    tootu = {n: _vaja(R, "IT71", n, U) for n in JRK}
    stud_read = [(EESMARK[n][0], "", *stud[n]) for n in JRK]
    tootu_read = [(EESMARK[n][0], "", *tootu[n]) for n in (KASUTAS, ISIKLIK, TOOL, OPPES)]

    def peamine(d):
        n = max((k for k in d if k != KASUTAS), key=lambda k: d[k][1])
        return n, d[n][1]
    s_n, s_v = peamine(stud)
    u_n, u_v = peamine(tootu)

    pohj_u = _pohjused(R, U)
    pohj_s = _pohjused(R, S)
    mitte_u0, mitte_u1 = 100 - tootu[KASUTAS][0], 100 - tootu[KASUTAS][1]
    mitte_s1 = 100 - stud[KASUTAS][1]
    tak_sona, tak_kood, tak_v = _takistuse_sona(pohj_u, mitte_u1)
    tak_eel = _paar(R, "IT72", tak_kood, U)[0]
    oskus_u = _paar(R, "IT72", "I_IUAIR_2", U)
    oskus_lause = ""
    if oskus_u[0] is not None and oskus_u[1] is None:
        oskus_lause = f" Oskuse puudust nimetas {yn - 1}. aastal {p0(oskus_u[0])}% töötutest; {yn}. aasta arvu Statistikaamet ei avaldanud."
    elif None not in oskus_u:
        oskus_lause = f" Oskuse puudust nimetas {p0(oskus_u[1])}% töötutest (aasta varem {p0(oskus_u[0])}%)."

    read = [
        _rida("Kui paljud õppijad kasutavad tehisaru?", _vaike(stud[KASUTAS][1]), stud[KASUTAS][1], _muutus(yn, *stud[KASUTAS]), "milleks", "Ava õppijate kasutus eesmärgi järgi",
              KRIIPS + e(suur(INIMESED[S][2])) + ". Töötav õpilane või üliõpilane on hõivatute seas.", "Statistikaamet IT71", kuup_sa, eel=stud[KASUTAS][0]),
        _rida("Kui paljud õppijad kasutavad seda õpingutes?", _vaike(stud[OPPES][1]), stud[OPPES][1], _muutus(yn, *stud[OPPES]), "milleks", "Ava õppijate kasutus eesmärgi järgi",
              KRIIPS + "Kasutamine õpingutega seoses viimase kolme kuu jooksul. Küsitlus ei näita, kas kool seda lubas ega mida tehisaruga tehti.",
              "Statistikaamet IT71", kuup_sa, eel=stud[OPPES][0]),
        _rida("Kui paljud töötud kasutavad tehisaru?", _vaike(tootu[KASUTAS][1]), tootu[KASUTAS][1], _muutus(yn, *tootu[KASUTAS]), "milleks", "Ava töötute kasutus eesmärgi järgi",
              KRIIPS + e(suur(INIMESED[U][2])) + ". Rühm on väike, seepärast on number suurema veaga.", "Statistikaamet IT71", kuup_sa, eel=tootu[KASUTAS][0]),
        _rida("Mis töötuid takistab?", tak_sona, tak_v, f"töötutest, {yn}" + (f"; aasta varem {p0(tak_eel)}%" if tak_eel is not None else ""), "takistab", "Ava mittekasutamise põhjused",
              (KRIIPS if tak_eel is not None else "") + f"Tehisaru ei kasutanud {yn}. aastal {p0(mitte_u1)}% töötutest (aasta varem {p0(mitte_u0)}%).{oskus_lause}",
              "Statistikaamet IT72", kuup_72, eel=tak_eel),
    ]
    a_read = [a_rida(f"Õppijad: {EESMARK[n][1]}", yn, "Statistikaamet", stud[n][1], stud[n][0], R.inimene(n, S, ELK) if n != ISIKLIK else None) for n in JRK]
    a_read += [a_rida(f"Töötud: {EESMARK[n][1]}", yn, "Statistikaamet", tootu[n][1], tootu[n][0], R.inimene(n, U, ELK) if n != ISIKLIK else None)
               for n in (KASUTAS, ISIKLIK, TOOL, OPPES)]
    a_read += [a_rida(f"Töötud ei kasuta: {n.lower()}", yn, "Statistikaamet", v1, v0) for _k, n, v0, v1 in pohj_u if v1 is not None]
    analuus = (tabel(["Näitaja", "Uusim, %", "Aasta varem, %", "Muutus, punkti", f"ELi keskmine {y}, %"], a_read,
                     pealdis="Õppijad ja töötud Eestis: uusim number, aasta varasem tase, muutus ja ELi keskmine", tel="1:34% -3")
               + f'<p class="alam">Muutus on protsendipunktides Statistikaameti sama tabeli kahe aasta vahel. ELi keskmine on {y}. aasta kohta (Eurostat); '
                 "isiklike tegevuste ja mittekasutamise põhjuste kohta ELi võrdlust siin ei ole. "
                 "Kasutuse kasv ei ole iseenesest hea ega halb, seepärast näitab nool ainult suunda.</p>")
    sec_tahvel = tt.vastustahvel(
        "tahvel", "Kuidas kasutavad tehisaru õppijad ja töötud?",
        f'Kõik numbrid on Eesti kohta ja {yn}. aastast<span class="v-kokku">; kriips ribal näitab aasta varasemat taset</span>.',
        read, ees=LYLITI, lisa=analuus)

    def joonis(gid, pealkiri, read_, fookus, tabeli_pealdis):
        return f"""
    <figure aria-labelledby="{gid}">
      <figcaption><span class="gt" id="{gid}">{pealkiri}, {yn - 1} → {yn}, % rühmast</span>
        <span class="gs">Tühi ring on {yn - 1}, täidetud {yn}. Üks inimene võib olla mitmel real; ridu ei liideta.</span></figcaption>
      {hantliread(read_, 100, 20, fookus=fookus)}
      <p class="peidus">{e("; ".join(f"{n}: {pr(v0)}% → {pr(v1)}%" for n, _, v0, v1 in read_))}.</p>
      {_allikas([("Statistikaamet, IT71", url_sa, "avaldatud " + kuup_sa)])}
      <details><summary>Näita andmetabelit</summary><div>{muutuse_tabel(yn, read_, tabeli_pealdis, "Eesmärk")}</div></details>
    </figure>"""

    sec_milleks = f"""
<section class="jaotis" id="milleks" aria-labelledby="h-milleks">
  <header>
    <h2 id="h-milleks">{tm.kys("Milleks õppijad ja töötud tehisaru kasutavad?", f"Õppijad kõige rohkem {e(EESMARK[s_n][1])} ({p0(s_v)}%), töötud {e(EESMARK[u_n][1])} ({p0(u_v)}%)")}</h2>
    <p class="alam">Kasutust küsitakse viimase kolme kuu kohta. Töötutest {p0(tootu[TOOL][1])}% vastas, et kasutas tehisaru tööalaselt; küsitlus ei täpsusta, mis töö see oli.</p>
  </header>
  <div class="kaks vordne">{joonis("g-oppijad", "Tehisaru kasutanud õppijad Eestis eesmärgi järgi", stud_read, EESMARK[s_n][0], f"Tehisaru kasutanud õppijad eesmärgi järgi, {yn - 1} ja {yn}")}
    {joonis("g-tootud", "Tehisaru kasutanud töötud Eestis eesmärgi järgi", tootu_read, EESMARK[u_n][0], f"Tehisaru kasutanud töötud eesmärgi järgi, {yn - 1} ja {yn}")}
  </div>
</section>"""

    s_vajadus = _paar(R, "IT72", "I_IUAIR_0", S)
    stud_lause = f"Õppijatest ei kasutanud tehisaru {yn}. aastal {p0(mitte_s1)}%."
    if any(v1 is not None for *_r, v1 in pohj_s):
        stud_lause += " Põhjused on andmetabelis."
    else:
        stud_lause += (f" Õppijate kohta Statistikaamet {yn}. aasta põhjuseid ei avaldanud"
                       + (f"; {yn - 1}. aastal vastas {p0(s_vajadus[0])}% õppijatest, et puudus vajadus." if s_vajadus[0] is not None else "."))
    summa = sum(v1 for *_r, v1 in pohj_u if v1 is not None)
    sec_takistab = f"""
<section class="jaotis" id="takistab" aria-labelledby="h-takistab">
  <header>
    <h2 id="h-takistab">{tm.kys("Mis takistab?", f"Töötutel {e(tak_sona[0].lower() + tak_sona[1:])}: nii vastas {p0(tak_v)}% töötutest")}</h2>
    <p class="alam">Tehisaru ei kasutanud {yn}. aastal {p0(mitte_u1)}% töötutest, aasta varem {p0(mitte_u0)}%.{oskus_lause} {stud_lause}</p>
  </header>
  {_pohjuste_tabel(yn, pohj_u, f"Tehisaru mittekasutamise põhjused, töötud, {yn - 1} ja {yn}, % kõigist töötutest")}
  {_allikas([("Statistikaamet, IT72", url_72, "avaldatud " + kuup_72)])}
  <p class="alam">Jagaja on kõik töötud, mitte ainult mittekasutajad. Üks inimene võib olla mitme põhjuse all, seepärast põhjuseid ei liideta.
    „Ei ole avaldatud“: Statistikaameti tabelis on see lahter tühi. Tavaliselt jääb arv avaldamata siis, kui vastajaid on usaldusväärse hinnangu jaoks liiga vähe.</p>
</section>""" if summa else ""

    vrd = [(f"{INIMESED[g][0]}: {EESMARK[n][1]}", "", R.inimene(n, g), R.inimene(n, g, ELK), R.inimene(n, g, FI))
           for g, n in ((S, KASUTAS), (S, OPPES), (U, KASUTAS)) if R.inimene(n, g) is not None and R.inimene(n, g, ELK) is not None]
    sec_vrd = f"""
<section class="jaotis" id="vordlus" aria-labelledby="h-vordlus">
  <details class="tt-pl v-ava" id="d-vordlus"><summary><b id="h-vordlus">Võrdlus ELiga</b><span>õppijad ja töötud, {y}: Eesti, ELi keskmine ja Soome</span></summary>
    {vordlus(vrd, y, f"Tehisaru kasutanud õppijad ja töötud, {y}", f"ELi võrdlus on {y}. aasta kohta; {yn}. aasta numbreid teiste riikide kohta veel ei ole.", url_in, "Eurostat, isoc_ai_iaiu", kuup_in)}
  </details>
</section>""" if len(vrd) >= 2 else ""

    sec_piir = f"""
<section class="jaotis" id="ei-naita" aria-labelledby="h-ei-naita">
  <header><h2 id="h-ei-naita">Mida need numbrid ei näita</h2></header>
  <ul class="kmt-piir">{_piirangud([
      "Tööotsimist. Küsitlus ei küsi, kas tehisaru kasutati töö otsimiseks, näiteks elulookirjelduse või kaaskirja kirjutamiseks.",
      "Registreeritud töötuid. Siin on töötud need, kes küsitluses nii vastasid; Töötukassas arvel olijate arv on tööturu lehel.",
      "Töötavaid õppijaid. Õppijad on siin ainult mittetöötavad õpilased ja üliõpilased; töötav üliõpilane on hõivatute seas.",
      "Alla 16-aastaseid. Küsitlus algab 16. eluaastast, nooremate õpilaste kasutust see ei mõõda.",
      "Kas kasutamine aitab õppida või tööd leida. Kasutuse osakaal ei näita tulemust.",
  ])}</ul>
  <p class="ps">Registreeritud töötus: {link(vaated, "too", "tööturu leht", "reg-tootud")}. Vabad töökohad ja ametid, kuhu liikuda:
    <a href="voimalus-teine-amet.html">Teine amet või valdkond</a>. Kõigi 16–74-aastaste numbrid ja Eesti koht ELis: {link(vaated, "inimesed", "kõik inimesed")}.</p>
</section>"""

    t_allikad = tm.allikate_plokk([
        ("Õppijad ja töötud eesmärgi järgi, Statistikaamet IT71", url_sa, R.kuup["IT71"], f"{yn - 1} ja {yn}; % kõigist rühma inimestest"),
        ("Mittekasutamise põhjused, Statistikaamet IT72", url_72, R.kuup["IT72"], f"{yn - 1} ja {yn}; % kõigist rühma inimestest, põhjuseid ei liideta"),
        ("ELi võrdlus, Eurostat isoc_ai_iaiu", url_in, R.kuup["isoc_ai_iaiu"], f"{y}, 16–74-aastased; Eesti, ELi keskmine ja Soome"),
    ])
    lead = ""  # Kadri 9.12.2026: pealkirja all kuni kaks lauset; kes on õppija ja kes töötu, ütleb tahvli märkus
    return jaga(A, vaade, lead, [], [
        ("tahvel", [("tahvel", "Ülevaade")], sec_tahvel),
        ("milleks", [("milleks", "Milleks")], sec_milleks),
        ("takistab", [("takistab", "Mis takistab")], sec_takistab),
        ("vordlus", [("vordlus", "Võrdlus ELiga")], sec_vrd),
        ("ei-naita", [("ei-naita", "Mida ei näita")], sec_piir),
        ("allikad", [("t-allikad", "Allikad")], t_allikad),
    ])
