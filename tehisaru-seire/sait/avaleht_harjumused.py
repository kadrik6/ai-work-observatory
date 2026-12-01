"""Avalehe algus (ring 9, Kadri 2.12.2026 01:12 ja kaart „A: harjumused ees“): „avaleht on megaigav … tahaks näha rohkem,
mis uusi harjumusi inimesed kujundamas on ja mida nad õppimas on“.

Järjekord: kui paljud kasutavad (h1) → mis harjumused muutuvad (vanus ja eesmärk) → mida õpitakse ja küsitakse
(kuulutuste oskused, õppijad ja töötud, oskuse puudus) → mis viimati juhtus (avaleht_tahvel.aja_jaotis).

Reeglid:
  - Eesti esimesena (Kadri 30.11.2026): kõik numbrid on Statistikaameti tabelitest IT71 ja IT72 ning CV.ee loendusest;
    teisi riike siin ei ole;
  - igal joonisel on üks jagaja: vanuse joonisel vanuserühm, eesmärgi joonisel kõik 16–74-aastased, õppijate joonisel
    rühm ise. Tööl kasutajate osakaal hõivatutest on lehel „Kes mida teeb?“, et samal joonisel ei oleks kahte jagajat;
  - mittekasutamise põhjuseid (IT72) ei liideta, sest üks inimene võib nimetada mitut;
  - laused arvutatakse andmetest: kui suurim kasv liigub teise vanuserühma, muutub ka lause;
  - iga number on lehel üks kord: h1 ütleb kogu rahvastiku, joonised rühmad.
"""
import re

from abi import link
from andmekiht import AndmeViga
from kes_mida_teeb import (EE, INIMESED, KASUTAS, OPPES, SA_INIM, TOOL, VANUSED, Ryhmad, _allikas, hantliread, laiad_ribad,
                           muutuse_tabel)
from komponendid import e, kp, pr

ISIKLIK = "I_IUAIPR"
EESMARGID = ((ISIKLIK, "Isiklikes tegevustes"), (TOOL, "Tööl"), (OPPES, "Õpingutes"))  # Statistikaameti sõnastus
PIIR = 2  # protsendipunkti: väiksemat muutust ei nimetata kasvuks (Statistikaamet veapiire tabelis ei avalda)
VAJADUS, OSKUS = "I_IUAIR_0", "I_IUAIR_2"
OSKUSI_JOONISEL = 8


def _seas(nimi):
    """„55–64-aastased“ → „55–64-aastaste“ (omastav mitmus lause „kõige rohkem … seas“ jaoks)."""
    return re.sub(r"aastased$", "aastaste", nimi)


def _vanus(R):
    read = [(nimi, "", *paar) for g, nimi in VANUSED.items() if (paar := R.eesti_paar(KASUTAS, g))]
    if len(read) < 4:
        raise AndmeViga("Avaleht: Statistikaameti IT71 vanuserühmi on alla nelja; käivita sait/lae_ryhmad.py")
    return read


def h1(A):
    """Pealkiri: kui paljud Eesti inimesed kasutavad tehisaru ja kuidas see aastaga muutus. Lead ütleb, kus muutus oli suurim."""
    R = Ryhmad(A)
    v0, v1 = R.eesti_vaja(KASUTAS, "IND_TOTAL")
    vanus = _vanus(R)
    kasv = sorted(vanus, key=lambda r: r[3] - r[2])
    koik = all(r[3] - r[2] >= PIIR for r in vanus)
    suurim, vahim = kasv[-1], kasv[0]
    lisa = (f" Kõige vähem lisandus kasutajaid {_seas(vahim[0])} seas, kellest enamik kasutas seda juba aasta varem."
            if vahim[2] > 50 else "")
    return (f"**{pr(v1)}% Eesti inimestest kasutab tehisaru**, aasta varem {pr(v0)}% ¦ "
            f"Aastaga kasvas kasutus {'igas vanuserühmas' if koik else 'enamikus vanuserühmades'}, "
            f"kõige rohkem {_seas(suurim[0])} seas.{lisa}")


def harjumused(A, vaated):
    """„Mis harjumused muutuvad?“: kasutus vanuse ja eesmärgi järgi, kaks aastat kõrvuti."""
    R = Ryhmad(A)
    yn = R.aasta["IT71"]
    url = SA_INIM.format("IT71")
    allikas = _allikas([("Statistikaamet, IT71", url, "avaldatud " + kp(R.kuup["IT71"]))])
    vanus = _vanus(R)
    eesm = [(nimi, "", *R.eesti_vaja(k, "IND_TOTAL")) for k, nimi in EESMARGID]
    suurim = max(eesm, key=lambda r: r[3] - r[2])
    if suurim[3] - suurim[2] < PIIR:
        raise AndmeViga("Avaleht: ükski kasutuse eesmärk ei kasvanud; kirjuta „Mis harjumused muutuvad?“ pealkiri ümber")
    pohjus = ""
    if "IT72" in R.aasta:
        y72 = R.aasta["IT72"]
        vaj0, vaj1 = (R.v("IT72", VAJADUS, "inimesed", "IND_TOTAL", EE, a_) for a_ in (y72 - 1, y72))
        if vaj0 is not None and vaj1 is not None:
            pohjus = (f"Kes tehisaru ei kasutanud, nimetas kõige sagedamini, et vajadust pole: {pr(vaj1)}% kõigist 16–74-aastastest, "
                      f"aasta varem {pr(vaj0)}% (Statistikaamet, IT72).")
    fig = lambda gid, pealkiri, alam, read, tabeli_nimi, esimene, fookus: f"""
    <figure aria-labelledby="{gid}">
      <figcaption><span class="gt" id="{gid}">{pealkiri}</span><span class="gs">{alam}</span></figcaption>
      {hantliread(read, 100, 20, fookus=fookus)}
      <p class="peidus">{e("; ".join(f"{n}: {pr(v0)}% → {pr(v1)}%" for n, _, v0, v1 in read))}.</p>
      {allikas}
      <details><summary>Näita andmetabelit</summary><div>{muutuse_tabel(yn, read, tabeli_nimi, esimene)}</div></details>
    </figure>"""  # noqa: E731
    return f"""
<section class="jaotis av-harj" id="harjumused" aria-labelledby="h-harjumused">
  <header><h2 id="h-harjumused"><span class="kys">Mis harjumused muutuvad?</span> <b>Kõige rohkem kasvas kasutus {e(suurim[0].lower())}</b></h2>
  <p class="alam">Generatiivse tehisaru tööriistad viimase kolme kuu jooksul, {yn - 1} ja {yn}. Tühi ring on {yn - 1}, täidetud {yn}.</p></header>
  <div class="kaks vordne">{fig("g-av-vanus", f"Kasutus vanuse järgi, % vanuserühmast", "Statistikaameti vanuserühmad", vanus,
                               f"Tehisaru kasutanud inimesed vanuse järgi, {yn - 1} ja {yn}", "Vanus", max(vanus, key=lambda r: r[3] - r[2])[0])}{fig(
      "g-av-eesm", "Milleks kasutati, % kõigist 16–74-aastastest", "Üks inimene võib kasutada mitmel eesmärgil", eesm,
      f"Tehisaru kasutanud inimesed eesmärgi järgi, {yn - 1} ja {yn}", "Eesmärk", suurim[0])}
  </div>
  <p class="ps">{pohjus} Tööl kasutajate osa hõivatutest ja ametirühmad: {link(vaated, "kes", "Kes mida teeb?")}.</p>
</section>"""


def oppimine(A, vaated):
    """„Mida õpitakse ja mida küsitakse?“: kuulutuste sagedasemad oskused (CV.ee), õppijad ja töötud, oskuse puudus."""
    import kasvavad as kv
    R = Ryhmad(A)
    yn = R.aasta["IT71"]
    O = kv.oskused(A)
    vasak = ""
    vastus = ""
    if O is not None:
        V = kv.oskuste_vastus(O)
        n = O["loetavaid"]
        tipp = kv._tipp(O["oskused"], OSKUSI_JOONISEL, kv.YLDISED)
        read = [(r["nimi"], "", r["kuulutusi"] / n * 100) for r in tipp]
        lopp = max(10, -(-max(v for *_, v in read) // 10) * 10)
        vastus = re.sub(r"\*\*", "", kv.oskuste_pealkiri(V, algus="Töökuulutustes on"))
        vasak = f"""
    <figure aria-labelledby="g-av-osk">
      <figcaption><span class="gt" id="g-av-osk">Mida tööandjad kuulutustes nimetavad, % kuulutustest</span>
        <span class="gs">{kv._arvt(n)} CV.ee kuulutust, mille teksti saab lugeda, {kp(O["kuupaev"])}{f"; {V['eraldi_nim']} on eraldi" if V["uldoskused"] else ""}</span></figcaption>
      {laiad_ribad(read, lopp, 10 if lopp <= 50 else 20)}
      <p class="peidus">{e("; ".join(f"{nimi}: {pr(v)}%" for nimi, _, v in read))}.</p>
      <p class="allikas">Allikas: CV.ee avalik otsing, seire loendus. Loendus on märksõna järgi seire koostatud nimestikust ja käsitsi kontrollimata; nimetamine ei tähenda alati nõuet.</p>
      <p class="ps">{link(vaated, "voimalus", "Oskused valdkonna järgi →", "oskused")}</p>
    </figure>"""
    oppijad = [(INIMESED[g][0], "", *R.eesti_vaja(KASUTAS, g)) for g in ("STUD", "UNE")]
    stud_oppes = R.eesti_paar(OPPES, "STUD")
    osk = None
    if "IT72" in R.aasta:
        y72 = R.aasta["IT72"]
        osk = tuple(R.v("IT72", OSKUS, "inimesed", "IND_TOTAL", EE, a_) for a_ in (y72 - 1, y72))
    lause = []
    if stud_oppes:
        lause.append(f"Õppetöös kasutas tehisaru {pr(stud_oppes[1])}% õppijatest, aasta varem {pr(stud_oppes[0])}%.")
    if osk and None not in osk:
        lause.append(f"Oskuse puudust nimetas mittekasutamise põhjusena {pr(osk[1])}% kõigist 16–74-aastastest, aasta varem {pr(osk[0])}% (IT72).")
    parem = f"""
    <figure aria-labelledby="g-av-opp">
      <figcaption><span class="gt" id="g-av-opp">Kes kasutavad tehisaru, % rühmast</span>
        <span class="gs">Õppijad on mittetöötavad õpilased ja üliõpilased; töötud vastasid, et on töötud. Tühi ring {yn - 1}, täidetud {yn}.</span></figcaption>
      {hantliread(oppijad, 100, 20)}
      <p class="peidus">{e("; ".join(f"{n}: {pr(v0)}% → {pr(v1)}%" for n, _, v0, v1 in oppijad))}.</p>
      <p class="ps">{" ".join(lause)}</p>
      {_allikas([("Statistikaamet, IT71 ja IT72", SA_INIM.format("IT71"), "avaldatud " + kp(R.kuup["IT71"]))])}
      <p class="ps">{link(vaated, "oppijad", "Õppijad ja tööotsijad →")}</p>
    </figure>"""
    vastus = vastus or "Õppijad ja töötud kasutavad tehisaru aasta varasemast rohkem"
    return f"""
<section class="jaotis av-opp" id="oppimine" aria-labelledby="h-oppimine">
  <header><h2 id="h-oppimine"><span class="kys">Mida õpitakse ja mida küsitakse?</span> <b>{e(vastus)}</b></h2></header>
  <div class="kaks vordne">{vasak}{parem}
  </div>
</section>"""
