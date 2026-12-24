"""„Kus on võimalus?“ (uus ülesehitus, Kadri 30.11.2026: „hakkame soovituste järgi ehitama“, otsus O6).

Lugeja küsimus on „mis suunda võtta, kui tehisaru muudab minu tööd“. Leht jagab vastuse kolmeks suunaks:
samas ametis edasi, teine amet või valdkond, oma ettevõte. Iga suuna kohta näitab leht, mida andmed ütlevad ja
mida mitte. Leht ei anna nõu (tooni reegel O7); tegevuse lingid (kuulutus, toetus, hange) on ainult siin.

Ülevaatel on kolm väikest tahvlit (üks suuna kohta). Suuna lehel on plokid, mis olid varem Töö lehel
(vaated.json, jaotis „too:võti“), ja selle mooduli lühikesed plokid. Numbrid rühmade kohta on ainult lehel
„Kes mida teeb?“: siit viib sinna link.

Kõik laused arvutatakse andmetest. Käsitsi hooldatav on ainult toetuste seis (sisu/toetused.json, otsus O10):
iga rea juures on kontrollimise kuupäev ja üle 14 päeva vana seis saab märkuse.
"""
import datetime
import json
from pathlib import Path

import teemamall as tm
import oskused_maailm
from andmekiht import AndmeViga
from komponendid import allikarida, e, kp, pr, tbl_div

SISU = Path(__file__).resolve().parent / "sisu"
F_SAMAS, F_TEINE, F_OMA = "voimalus-samas-ametis.html", "voimalus-teine-amet.html", "voimalus-oma-ettevote.html"
TOETUS_VANA_PAEVI = 14


def _lopu_ette(html, lisa):
    """Ring 7: võrdlusplokk läheb jaotise sisse, viimase </section> ette."""
    if not html or not lisa:
        return html
    i = html.rfind("</section>")
    return html[:i] + lisa + "\n" + html[i:]


def _arvt(n):
    # sidumistühik: arv ei murdu kahele reale; neljakohaline arv rühmitamata (R36, keeletoimetus 20.12.2026)
    n = int(round(n))
    return f"{n:,}".replace(",", "\u00a0") if abs(n) >= 10000 else str(n)


def kuulutused(A):
    """CV.ee: mitu muu ameti kuulutust mainib tehisaru (rühm ai_oskus) ja mitu kuulutust on kokku."""
    K = A.get("ai_kuulutused") or {}
    R = K.get("ruhmad") or {}
    if "ai_oskus" not in R or not K.get("kuulutusi_kokku"):
        return None
    # tekstiga = kuulutused, mille teksti koguja lugeda saab (ülejäänud on pildina); None, kui koguja seda veel ei kirjuta
    tekstiga = K.get("tekstiga_kokku")
    mainib = R["ai_oskus"].get("tekstiga", R["ai_oskus"]["arv"]) if tekstiga else R["ai_oskus"]["arv"]  # lugeja samast hulgast mis jagaja
    if tekstiga and not 0 < mainib <= tekstiga <= K["kuulutusi_kokku"]:
        raise AndmeViga("ai-tookuulutused.json: loetava tekstiga kuulutuste arvud ei klapi (mainib ≤ loetavad ≤ kõik)")
    return {"mainib": mainib, "kokku": K["kuulutusi_kokku"], "kuup": K["uuendatud"][:10], "tekstiga": tekstiga,
            "ametid": R["ai_amet"]["arv"] + R["andmeamet"]["arv"],
            "ametid_tekstiga": (R["ai_amet"]["tekstiga"] + R["andmeamet"]["tekstiga"]
                                if tekstiga and "tekstiga" in R["ai_amet"] and "tekstiga" in R["andmeamet"] else None),
            "yldnoue": (R.get("ai_firma_noue") or {}).get("arv", 0)}


def kiirus(A):
    """Juhuslikud katsed: kui palju kiiremini tehti ülesanne tehisaruga (tooelu-seire leiud)."""
    kz = A["tooelu"]["kiirus"]
    pos = [r for r in kz if r["kiiremini"] > 0]
    neg = [r for r in kz if r["kiiremini"] < 0]
    return {"n": len(kz), "pos": pos, "neg": neg, "max": max(r["kiiremini"] for r in kz),
            "min_pos": min(r["kiiremini"] for r in pos) if pos else None}


def kiireim_ala(A):
    """Tegevusala, kus ettevõtete tehisaru kasutus kasvas kõige rohkem (IT149, kaks viimast aastat sama liigitusega)."""
    import kes_mida_teeb as k
    R = k.Ryhmad(A)
    y1 = R.aasta["IT149"]
    y0 = y1 - 1
    read = []
    for g in k.POHIALAD + ["K"]:
        v0, v1 = R.v("IT149", "E_AI_TANY", "tegevusala", g, aasta=y0), R.v("IT149", "E_AI_TANY", "tegevusala", g, aasta=y1)
        if v0 is not None and v1 is not None:
            read.append((k.EMTAK2008[g], v0, v1))
    if len(read) < 5:
        return None
    nimi, v0, v1 = max(read, key=lambda r: r[2] - r[1])
    return {"nimi": nimi, "v0": v0, "v1": v1, "y0": y0, "y1": y1, "kuup": R.kuup["IT149"]}


def alustajad():
    import ettevotlus
    T = ettevotlus.lae()
    D = ettevotlus.andmed(T)
    return T, D, (D["k_uus"] / D["k_eel"] - 1) * 100


def toetused(tana=None):
    """Käsitsi hooldatav toetuste seis. Tagastab (read, avatud, vanim kontroll, kas vananenud)."""
    f = SISU / "toetused.json"
    if not f.exists():
        return None
    J = json.loads(f.read_text(encoding="utf-8"))
    read = J["toetused"]
    for r in read:
        if r["seis"] not in ("avatud", "suletud", "lõppenud"):
            raise AndmeViga(f"toetused.json: toetuse „{r['nimi']}“ seis peab olema avatud, suletud või lõppenud")
        if not r["url"].startswith("https://"):
            raise AndmeViga(f"toetused.json: toetusel „{r['nimi']}“ puudub allika link")
    vanim = min(r["kontrollitud"] for r in read)
    tana = tana or datetime.date.today()
    vana = (tana - datetime.date.fromisoformat(vanim)).days > TOETUS_VANA_PAEVI
    return read, [r for r in read if r["seis"] == "avatud"], vanim, vana


def hanked(A):
    HL = A.get("hanked_leht") or {}
    if not HL.get("aastad"):
        return None
    u = HL["aastad"][-1]
    return {"aasta": u["aasta"], "n": u["ai_andmed"], "osa": u["ai_andmed_osakaal"], "seis": HL.get("seis", {}).get("kuupaev", "")}


def _vabad(A):
    import too_tahvel
    return too_tahvel.Andmed(A)


def _vahem(muut):
    return f'{abs(muut):.0f}% {"vähem" if muut < 0 else "rohkem"} kui aasta varem'


def samas_h1(A):
    """„Kus on võimalus?“ pealkiri. Kadri 2.12.2026 01:52: ülevaateleht oli „väga õnnetu“ ja kadus; menüü avab esimese
    suuna lehe „Samas ametis edasi“, nii et vaate pealkiri on selle lehe pealkiri. Avalehe uks näitab esimest poolt."""
    import kasvavad as kv
    K, Z = kuulutused(A), kiirus(A)
    if K is None:
        raise AndmeViga("„Kus on võimalus?“ pealkiri vajab CV.ee kuulutuste rühma ai_oskus")
    neg = Z["neg"][0] if Z["neg"] else None
    neg_l = (f" {neg['nimi']} tegid tööd aga {pr(abs(neg['kiiremini']), 0)}% aeglasemalt." if neg else "")
    kokku_l = (f"CV.ee-s oli {kp(K['kuup'])} kokku {_arvt(K['kokku'])} kuulutust"
               + (f", neist {_arvt(K['tekstiga'])} kuulutuse teksti saab lugeda" if K["tekstiga"] else "") + ".")
    O = kv.oskused(A)
    AV = kv.ai_valdkonniti(O) if O is not None else None
    if AV:  # Kadri 2.12.2026 11:44: pealkiri ütleb osakaalu valdkonna kaupa, mitte järjestust seire nimestikus
        it_k, it_n = AV["it"]
        # Kadri 9.12.2026 (pealkirjade läbivaatus): pealkirja all kaks lauset ja allikas; katsete kiirus on omas jaotises
        return (f"{kv.ai_valdkonniti_lause(AV, paks=True)} ¦ "
                f"Arvesse läksid kuulutused, mille teksti saab lugeda: IT-s {it_k} kuulutust {it_n}-st, nende seas ka tehisaru- ja andmeametid. "
                f"{kv.vaiksemad_valdkonnad(O, AV, luhike=True)} ¶ "
                f'[CV.ee avalik otsing](https://www.cv.ee/et/search), {kp(O["kuupaev"])}')
    if O is not None:
        # 20.12.2026: loetavaid IT-kuulutusi oli 99 (piir kv.SUUR_VALDKOND); pealkiri ütleb kõigi kuulutuste arvu ja
        # lause ütleb, miks valdkondade osa ei ole. Üks allikas (CV.ee), seega katsete kiirus siia ei tule.
        it = next((f for f in O.get("valdkonniti") or [] if f["nimi"] == "Infotehnoloogia"), None)
        return (f"Tehisaru mainib **{K['mainib']} kuulutust** väljaspool tehisaru- ja andmeameteid ¦ "
                f"{kokku_l} Loetavaid IT-kuulutusi oli {it.get('loetavaid', 0) if it else 0}, "
                f"valdkonna osakaaluks on vaja vähemalt {kv.SUUR_VALDKOND}. ¶ "
                f"[CV.ee avalik otsing](https://www.cv.ee/et/search), {kp(K['kuup'])}")
    return (f"Tehisaru mainib **{K['mainib']} kuulutust** väljaspool tehisaru- ja andmeameteid ¦ "
            f"{kokku_l} Katsetes tehti ülesanne tehisaruga kuni {pr(Z['max'], 0)}% kiiremini.{neg_l}")


h1 = samas_h1


def voimalus(A, vaade, vaated):
    from abi import alam_h1, jaga
    import toovahendid as tv
    import eresidendid
    import ettevotlus
    import kes_mida_teeb as kmt
    import kasvavad as kv
    D = _vabad(A)
    K, _Z, ALA, H = kuulutused(A), kiirus(A), kiireim_ala(A), hanked(A)
    T, E, kasv = alustajad()
    TOE = toetused()
    if K is None:
        raise AndmeViga("„Kus on võimalus?“ vajab CV.ee kuulutuste rühma ai_oskus")

    # ------------------------------------------------ suund 1: samas ametis edasi
    U = tv.uuring()
    levinuim = next((r for r in tv.tahvli_read(U) if r["kys"] == "Milline tööriist on tööl kõige levinum?"), None)
    if levinuim is None:
        raise AndmeViga("„Kus on võimalus?“: Arendajate tööriistade tahvlist ei leitud levinuima tööriista rida")

    # ------------------------------------------------ suund 2: teine amet või valdkond
    AR = kv.ametiryhmad()
    AV = kv.kasvavad_vastus(AR)

    # ------------------------------------------------ suund 3: oma ettevõte
    kv_sona = ettevotlus.KV_SONA[len(E["kv"])]
    tk0 = E["tk"][str(int(E["tk1"]) - 1)]
    ER = eresidendid.andmed(eresidendid.lae(), T)
    er_eel, er_uus = ER["read"][-2], ER["read"][-1]

    sec_ei = f"""
<section class="jaotis" id="ei-naita" aria-labelledby="h-ei-naita">
  <header><h2 id="h-ei-naita">{tm.kys("Mida need lehed ei näita?", "Lehed ei ütle, mis suund on õige")}</h2></header>
  <ul>
    <li>Lehed ei anna nõu. Need näitavad, mida andmed iga suuna kohta ütlevad; otsus jääb lugejale.</li>
    <li>Kuulutused on ühest portaalist ja liigitatud märksõna järgi, käsitsi kontrollimata.</li>
    <li>Ametirühma kasv ei näita põhjust ega seda, kas kasv jätkub. Aastaarvud lõpevad {AR["uusim"]}. aastaga.</li>
    <li>Oskuste loendus kuulutustest on märksõna järgi ja näitab, mida tööandjad praegu nimetavad, mitte seda, mis oskused on aasta pärast olulised.</li>
    <li>Vabad ametikohad ja tehisaru kasutus tegevusalal ei näita, keda palgatakse.</li>
    <li>Katsed mõõdavad kitsaid ülesandeid. Kiirem ülesanne ei tähenda veel kiiremat tööd tervikuna.</li>
    <li>Ettevõtte registreerimine ei tähenda tegutsemist ja registreerimisel ei küsita põhjust.</li>
    <li>Üksiku ameti kohta tehisaru kasutuse numbrit ei ole. Ameti avatust näitab leht <a href="too-minu-amet.html">Minu amet</a>, rühmade kasutust leht <a href="kes-mida-teeb.html">Kes mida teeb?</a></li>
  </ul>
</section>"""

    # ------------------------------------------------ suuna lehtede lühikesed plokid
    sec_samas_lingid = f"""
<section class="jaotis" id="tooriistad" aria-labelledby="h-tooriistad">
  <header><h2 id="h-tooriistad">{tm.kys("Mis tööriistad levivad?", e(levinuim["sona"]) + " on arendajate seas kõige levinum")}</h2>
  <p class="alam">Tööriistade kasutus on mõõdetud arendajate küsitlustes; teiste ametite kohta sellist küsitlust ei ole. Kõik andmed ja Eesti IT-kuulutuste märksõnad on lehel <a href="too-toovahendid.html">Arendajad ja IT</a>. Oma ameti avatust näitab leht <a href="too-minu-amet.html">Minu amet</a>.</p></header>
</section>"""

    sec_alad = ""
    if ALA:
        sec_alad = f"""
<section class="jaotis" id="kasutuselevott" aria-labelledby="h-kasutuselevott">
  <header><h2 id="h-kasutuselevott">{tm.kys("Kus võtavad ettevõtted tehisaru kõige kiiremini kasutusele?", e(f"{ALA['nimi']}: {pr(ALA['v0'])}% → {pr(ALA['v1'])}% ettevõtetest ({ALA['y0']} → {ALA['y1']})"))}</h2>
  <p class="alam">Kõik tegevusalad on lehel <a href="ettevotted.html#muutus">Ettevõtted</a>. See näitab kasutuselevõttu, mitte palkamist. Kes praegu koondab ja kes samal ajal palkab, on lehel <a href="too.html#koondamised">Tööturg</a>.</p></header>
  {allikarida([("Statistikaamet, IT149", kmt.SA.format("IT149"), "vähemalt 10 hõivatuga ettevõtted, avaldatud " + kp(ALA["kuup"]))])}
</section>"""

    j_osa = (E["j_uus"] - E["j_eel"]) / (E["k_uus"] - E["k_eel"]) * 100
    arv = ettevotlus._arvt
    ala0 = eresidendid._nimi(eresidendid.ALA, ER["alad"][0]["nimi"])
    sec_vaide = f"""
<section class="jaotis" id="vaide" aria-labelledby="h-vaide">
  <header><h2 id="h-vaide">{tm.kys("Kas tehisaru elavdab ettevõtlust?", "Registreerimisi on rohkem, aga põhjust andmed ei näita")}</h2>
  <p class="alam">Seda väidet kuuleb sageli. Leht näitab, mida numbrid selle kohta ütlevad ja kus nende piir on.</p></header>
  {eresidendid.joonis_a(ER, T)}
  {eresidendid.joonis_b(ER, T)}
  <div class="kaks vordne er-loendid">
    <div><h3>Mis on veel teada</h3>
      <ul>
        <li>{E["q_aasta"]}. aasta {eresidendid.KV_OM[len(E["kv"])]} kasvust {pr(j_osa, 0)}% tuli tegevusalalt info ja side: {arv(E["j_uus"])} registreerimist, aasta varem {arv(E["j_eel"])}.</li>
        <li>Ka e-residentide ettevõtete seas on suurim tegevusala {ala0[0].lower() + ala0[1:]}; jaotus on selle jaotise lõpus.</li>
        <li>Eesti osanikega uusi ettevõtteid oli {E["tk1"]}. aastal {arv(E["tk"][E["tk1"]])}, aasta varem {arv(tk0)}. Hilisema aja kohta seda arvu veel ei ole.</li>
      </ul></div>
    <div><h3>Mida see ei näita</h3>
      <ul>
        <li>Registreerimisel ei küsita põhjust. Kui suur osa alustajatest tuli tehisaru pärast, ei ole teada.</li>
        <li>Tegevusalade loendis ei ole tehisaru koodi ja registreerimine ei tähenda tegutsemist.</li>
        <li>E-residentsus on mõeldud inimestele, kes ei ela Eestis. Nende ettevõtete lisandumine ei näita, mida teevad Eesti töötajad.</li>
      </ul></div>
  </div>
  {allikarida([("Statistikaamet TKS05", T["tks05"]["url"], "Eesti osanikega ettevõtted")])}
  {eresidendid.plokk_d(ER)}
</section>"""

    sec_toetused = ""
    if TOE:
        tread, avatud, vanim, vana = TOE
        vastus = ("Praegu ei ole ükski jälgitud toetus avatud" if not avatud
                  else f"Avatud on {avatud[0]['nimi'].lower()}" if len(avatud) == 1 else f"Avatud on {len(avatud)} toetust")
        tr = "".join(
            f'<tr><th scope="row"><a href="{e(r["url"])}">{e(r["nimi"])}</a><br><small>{e(r["andja"])}</small></th><td>{e(r["kellele"])}</td><td>{e(r["summa"])}</td>'
            f'<td><b>{e(r["seis"].capitalize())}</b><br><small>{e(r["seisu_tekst"])}</small></td><td>{kp(r["kontrollitud"])}</td></tr>' for r in tread)
        sec_toetused = f"""
<section class="jaotis" id="toetused" aria-labelledby="h-toetused">
  <header><h2 id="h-toetused">{tm.kys("Mis toetus on alustajale avatud?", e(vastus))}</h2>
  <p class="alam">Seis on kontrollitud käsitsi toetuse andja lehelt. Enne otsust vaata seisu allikast: taotlusvoor võib avaneda või sulguda.{" Kontroll on üle kahe nädala vana." if vana else ""}</p></header>
  {tbl_div("1:11em")}<table class="tabel"><caption class="peidus">Alustaja toetuste seis</caption>
  <thead><tr><th scope="col">Toetus</th><th scope="col">Kellele</th><th scope="col">Summa</th><th scope="col">Seis</th><th scope="col">Kontrollitud</th></tr></thead>
  <tbody>{tr}</tbody></table></div>
</section>"""

    sec_hanked = ""
    if H:
        sec_hanked = f"""
<section class="jaotis" id="riik-ostab" aria-labelledby="h-riik-ostab">
  <header><h2 id="h-riik-ostab">{tm.kys("Mida riik hangib?", e(f"{H['aasta']}. aastal umbes {H['n']} tehisaru- ja andmehanget"))}</h2>
  <p class="alam">Riigihange on väikesele ettevõttele üks viis esimese kliendi leidmiseks. Kes hangib, mida ja mis tingimustel, on lehel <a href="hanked.html">Riigihanked</a>; hanked on leidnud klassifikaator, seega on arv ligikaudne (seis {kp(H["seis"])}).</p></header>
</section>"""

    # ------------------------------------------------ alamlehtede pealkirjad
    alam_h1(vaade, F_SAMAS, samas_h1(A))
    suurim = AV["kasv"][0]
    # Kadri 9.12.2026 (pealkirjade läbivaatus): pealkirjas on periood; pealkirja all kaks lauset ja allikas
    from lehed_ulevaade import PAV_URL
    alam_h1(vaade, F_TEINE, f"Kõige rohkem kasvas {AR['alus']}–{AR['uusim']} rühm „{kv._lyhi(suurim)}“: **{kv._tuh(suurim['d'])}** hõivatut ¦ "
            f"{AV['teine']}. Vabu ametikohti on {_arvt(D.v_n)}, {_vahem(D.v_muut)} ({D.v_kv}). ¶ "
            f'Statistikaamet, tabelid [TT2109]({kv.TT2109_URL}) ja [PAV011]({PAV_URL})')
    # Kadri 9.12.2026 (pealkirjade läbivaatus): peamine leid (e-residendid) on pealkirjas. Kumbki rida võrdleb ainult iseennast
    # aasta varasemaga; kahte allikat ei liideta ega jagata, sest need loevad ettevõtteid eri moodi.
    if ER["n"] != len(E["kv"]) or str(er_uus["a"]) != str(E["q_aasta"]):
        raise AndmeViga("Oma ettevõtte h1: registreerimiste ja e-residentide rida ei ole samast perioodist")
    er_kasv = (er_uus["eres"] - er_eel["eres"]) / er_eel["eres"] * 100
    if er_kasv <= kasv:
        raise AndmeViga("Oma ettevõtte h1 ütleb, et e-residentide ettevõtteid lisandus kiiremini; andmed seda enam ei näita")
    alam_h1(vaade, F_OMA, f"Ettevõtteid registreeriti **{pr(kasv)}% rohkem**, e-residentide ettevõtteid {pr(er_kasv, 0)}% rohkem ¦ "
            f"{E['q_aasta']}. aasta {kv_sona} võrreldes aasta varasemaga; need on kaks eri allikat, mida omavahel ei liideta. ¶ "
            f'[Statistikaamet, tabel ER033]({T["er033"]["url"]}); '
            f'[e-residentsuse programmi andmelaud]({eresidendid.lae()["url"]})')

    return jaga(A, vaade, "", [], [
        ("ei-naita", [("ei-naita", "Mida ei näita")], sec_ei),
        ("v-oskused", [("oskused", "Oskused kuulutustes")], _lopu_ette(kv.sec_oskused(A), oskused_maailm.vordlus_riigid(A))),
        # Ring 7 (Kadri 1.12.2026, oskuste katselehe C1): uuring ülesannete ümberjagunemisest, klõpsu taga
        ("v-umberjaotus", [("umberjaotus", "Ülesannete ümberjagunemine")], oskused_maailm.sec_umberjaotus()),
        ("v-kasvavad", [("kasvavad", "Mis kasvab")], kv.sec_kasvavad(AR)),
        ("v-portaalid-muutus", [("portaalid-muutus", "Portaalid praegu")], kv.sec_portaalid_muutus()),
        ("v-tooriistad", [("tooriistad", "Tööriistad")], sec_samas_lingid),
        ("v-alad", [("kasutuselevott", "Kasutuselevõtt")], sec_alad),
        ("v-vaide", [("vaide", "Kas tehisaru elavdab ettevõtlust?")], sec_vaide),
        ("v-toetused", [("toetused", "Toetused")], sec_toetused),
        ("v-hanked", [("riik-ostab", "Riigihanked")], sec_hanked),
    ])
