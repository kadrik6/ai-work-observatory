"""Leht „Kuhu liikuda?“: vabad ametikohad, IT-sse liikumine, kasvanud ametirühmad ja suurettevõtete ootused (kuni 1.01.2027
failis lehed2.py)."""
import joonised as J
import kaart
import kasvavad
from ametikaart import KUULUTUSTE_ARVUD
from andmekiht import AndmeViga, faktiread
from komponendid import e, kp, pr
from lehed2 import PIIR_HOIVE_PR, WEF_EI, _arvuks, eelmine, kys, wef_allikas
from osad import figuur, jaotis, nr_kast, pea, viide
from register import CV_URL, TT2109_URL, _csv, arv, mtekst, tuhat, wef

def wef_vordlus(W):
    """Eesti ja maailma võrdlus ühes tabelis (ainult siin, klõpsu taga)."""
    we, wm = W["eesti"], W["maailm"]
    read = [("Ootab oma valdkonnas töötajate arvu kasvu", we["kasvu_ootab_pr"], wm["kasvu_ootab_pr"], "%"),
            ("Peab tööjõu piirangut oluliseks", we["inimkapitali_piirang_pr"], wm["inimkapitali_piirang_pr"], "%"),
            ("Ametitest muutub struktuurselt", we["struktuurne_muutus_pr"], wm["struktuurne_muutus_pr"], "%"),
            ("Põhioskustest muutub", we["oskuste_muutus_pr"], wm["oskuste_muutus_pr"], "%"),
            ("Saab tehisarust kasu eelkõige automatiseerides", we["automatiseerib_pr"], wm["automatiseerib_pr"], "%"),
            ("Kasvatab väljasttellimist", we["valjasttellimine_pr"], wm["valjasttellimine_pr"], "%"),
            ("Vajab koolitust (töötajat 100-st)", 100 - we["koolitus_100"]["ei_vaja"], 100 - wm["koolitus_100"]["ei_vaja"], ""),
            ("Jääb koolituseta (töötajat 100-st)", we["koolitus_100"]["jaab_ilma"], wm["koolitus_100"]["jaab_ilma"], "")]
    rows = "".join(f'<tr><td>{e(n)}</td><td class="v">{a}{u}</td><td class="v">{b}{u}</td></tr>' for n, a, b, u in read)
    return (f'<div class="tbl"><table><thead><tr><th>Suurettevõtete ootus aastaks 2032</th><th class="v">Eesti</th>'
            f'<th class="v">Maailm</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p>Maailmas ootab {wm["vastajaid"]} suurettevõtet 55 riigist, et aastaks 2032 tekib {wm["loodavad_mln"]} miljonit '
            f'ja kaob {wm["kaovad_mln"]} miljonit töökohta. Tehisaru loob nende hinnangul umbes {wm["tehisaru_loob_mln"]} ja kaotab '
            f'{wm["tehisaru_kaotab_mln"]} miljonit. Kõige rohkem kahanevad kontori- ja klienditööd, aga ka veebiarendajate '
            f'({mtekst(wm["veebiarendajad_pr"])}) ja tarkvaratestijate ({mtekst(wm["tarkvaratestijad_pr"])}) töökohad.</p>'
            f'<p>WEF ise märgib, et seni mõõdetud mõju on vastuoluline: Taani registriandmetes ei leitud mõju palgale ega töötundidele '
            f'ja USA-s ei ole tehisarule kõige avatumates ametites töötus süstemaatiliselt tõusnud.</p>'
            f'<p class="allikas">Allikas: <a href="{e(W["url"])}">WEF, Future of Jobs Report 2027</a> ({kp(W["avaldatud"])}), '
            f'Eesti profiil lk {W["eesti"]["lk"]}. Küsitlus {W["kusitlus"]}.</p>')


# ---------------------------------------------------------------- IT-töö lehel „Kuhu liikuda?“

OSKA_IKT_URL = "https://oska.kutsekoda.ee/ikt-spetsialistide-hoive-valjaspool-ikt-sektorit-veidi-kasvab/"


def _vordle(uus, vana):
    """„vähem kui“ / „rohkem kui“ / „umbes sama palju kui“: alla PIIR_HOIVE_PR protsendi suurust vahet ei tõlgendata."""
    p = (uus / vana - 1) * 100
    return "vähem kui" if p <= -PIIR_HOIVE_PR else "rohkem kui" if p >= PIIR_HOIVE_PR else "umbes sama palju kui"


def oska_ikt(uudised):
    """Loendirida OSKA 10.12.2026 IKT-aruande arvudega (noorte hõive, lõpetajate tööleasumine, prognoos). Arvud on lehel
    ainult siis, kui uudiste loendi kontrollitud kirjes on samad arvud; muidu tuleb rida ilma arvudeta ja ehitus ei kuku."""
    u = next((x for x in uudised if x.get("url") == OSKA_IKT_URL and x.get("kontrollitud")), None)
    link = f'<a href="{OSKA_IKT_URL}">OSKA aruanne, 10.12.2026</a>'
    at, po = (u or {}).get("arv_tekst", ""), (u or {}).get("pohjus", "")
    if "−23,5%" in at and "−3,6%" in at and "+7,7% aastaks 2029" in at and "ligi 48%" in po:
        return ('<li><b>Noored ja prognoos.</b> Alla 25-aastaste hõive IKT-ametites vähenes 23,5% aastatel 2022–2025 (kogu tööturul 3,6%) '
                'ja 2023. aasta IKT-lõpetajatest töötas kaks aastat hiljem erialal ligi 48% (varem 53–57%). '
                'IKT-spetsialistide koguhõive kasvab prognoosi järgi 2029. aastaks 7,7%.'
                f'<small>{link}: arvutused ja prognoos on OSKA omad, seire ei ole neid algandmetest kontrollinud</small></li>')
    return (f'<li><b>Noored.</b> Alla 25-aastaste hõivet IKT-ametites ja IKT-lõpetajate tööleasumist kirjeldab {link}.'
            '<small>Seire ei ole neid arve algandmetest kontrollinud</small></li>')


def it_liikuda(A, N, O):
    """„Kas IT-sse tasub liikuda?“ (Kadri otsus A4, 21.12.2026 „Kas IT-d tasub õppida?“; 23.12.2026 sama küsimus kolmelt
    lehelt ühes kohas): töökohtade ja lõpetajate arv, mujal elavad numbrid viitena. Arvamust ega soovitust plokk ei anna; ütleb, mida Eesti andmed ei näita (algajate värbamine)."""
    lp, it, kas = N["ikt-lopetajad"], N["ikt-spetsialistid"], N["ikt-tool"]
    ope = lp.lisa["ope"]
    lop = ope["lopetajad"]
    y0, y1 = min(lop), max(lop)
    suurim = lop[y1] == max(lop.values()) and list(lop.values()).count(lop[y1]) == 1
    rida = dict(it.lisa["rida"])
    mu = (rida[int(it.periood)] / rida[2022] - 1) * 100
    selge = abs(mu) >= PIIR_HOIVE_PR
    vastus = (f'<b>IKT tippspetsialiste oli {it.periood}. aastal {it.tekst}</b>'
              + (', 2022. aastast ei ole see arv selgelt muutunud.' if not selge else
                 f', {pr(abs(mu))}% {"rohkem" if mu > 0 else "vähem"} kui 2022. aastal.')
              + (f' IKT õppevaldkonna lõpetajate arv on viimase {len(lop)} aasta suurim.' if suurim else ""))

    joonis = figuur("IKT õppevaldkonna lõpetajad kõrghariduses", f"Kõik õppetasemed kokku, {y0}–{y1}; aasta on õppeaasta lõpp",
                    J.joon([(str(y), v) for y, v in sorted(lop.items())],
                           f"IKT õppevaldkonna kõrghariduse lõpetajaid oli {y0}. aastal {arv(lop[y0])} ja {y1}. aastal {arv(lop[y1])}",
                           y_silt=arv, w=400, h=150, y0=0), [(lp.allikas, lp.url, "")])

    kv = kaart.kuulutused_valdkonniti(O)["valdkonnad"].get("Infotehnoloogia")
    aknad = kasvavad.portaalide_aknad()
    read = [f'<li><b>Tehisaru.</b> {viide(kas, f"IKT-spetsialistidest kasutas seda tööl {kas.tekst}")}, '
            f'teistest hõivatutest {pr(kas.lisa["muu"], 0)}%.<small><a href="{e(kas.url)}">{e(kas.allikas)}</a>, {e(kas.periood)}</small></li>',
            '<li><b>Oskused.</b> Kahe katse tulemused lähevad lahku: '
            f'<a href="suund.html#arendajale">„Mis muutub arendaja oskustes?“</a><small>Katsed ja IT-kuulutuste loendus on lehel „{kys("suund")[2]}“</small></li>']
    if kv:
        read.insert(0, f'<li><b>Kuulutused.</b> {kv["k"]}<small><a href="{CV_URL}">CV.ee</a>, seire loendus (<a href="{KUULUTUSTE_ARVUD}">iga päeva arvud</a>). Signaal, mitte statistika: kuulutus ei ole töökoht'
                    + (f' ja seire on portaale lugenud alates {kp(aknad[1][0])}, nii et pühade ja aastaaja mõju ei ole teada' if aknad else '') + '</small></li>')
    read.append(oska_ikt(faktiread(A)))

    # Üksikasjad: õppetasemed ja vastuvõtt (HT301) ning Eurostati vanuserühmad. Eurostati arve ei võrrelda TT2109 arvuga.
    T, vv = ope["tasemed"], ope["vastuvoetud"]
    lisa = ""
    if T:
        osad = [(T["bakalaureus"], "bakalaureuseõppest"), (T["magister"] + T["integreeritud"], "magistriõppest"),
                (T["rakendus"], "rakenduskõrgharidusõppest"), (T["doktor"], "doktoriõppest")]
        osad = [f"{arv(n)} {nimi}" for n, nimi in osad if n]
        lisa += (f'<p>{y1 - 1}/{y1}. õppeaasta lõpetajatest oli {", ".join(osad[:-1])} ja {osad[-1]}. '
                 + (f'Kõigist kõrghariduse lõpetajatest ({arv(ope["koik_lopetajad"])}) oli IKT õppevaldkonnast '
                    f'{pr(lop[y1] / ope["koik_lopetajad"] * 100, 0)}%. ' if ope["koik_lopetajad"] else "")
                 + (f'IKT õppevaldkonda võeti {max(vv)}/{max(vv) + 1}. õppeaastal vastu {arv(vv[max(vv)])} inimest'
                    + (f' (aasta varem {arv(vv[max(vv) - 1])})' if max(vv) - 1 in vv and max(vv) - 1 >= 2023 else "")
                    + '. Varasemate aastatega seda arvu ei võrrelda: alates 2023/2024. õppeaastast loetakse vastuvõetuks '
                      'ka need, kes ei alusta esimeselt kursuselt.' if vv else "") + '</p>')
    no, va = ope["noored"], ope["vanemad"]
    if no and va and max(no) == max(va):
        e1 = max(no)
        aastad = [y for y in sorted(no) if y in va and y >= e1 - 6]
        rows = "".join(f'<tr{" class=f" if y == e1 else ""}><td>{y}</td><td class="v">{tuhat(no[y][0])}</td>'
                       f'<td class="v">{tuhat(va[y][0])}</td></tr>' for y in aastad)
        vrd = [y for y in (2022, 2019) if y in no and y in va and y < e1]
        laused = ""

        def vrdlus(r):
            # sama võrdlussõna kahe aasta kohta öeldakse üks kord („rohkem kui 2022. aastal (…) ja 2019. aastal (…)“)
            sonad = [_vordle(r[e1][0], r[y][0]) for y in vrd]
            return " ja ".join(("" if i and s_ == sonad[i - 1] else s_ + " ") + f"{y}. aastal ({tuhat(r[y][0])})"
                               for i, (y, s_) in enumerate(zip(vrd, sonad)))
        if vrd:
            laused = (f'Eurostati järgi oli Eestis {e1}. aastal {tuhat(no[e1][0])} IKT-spetsialisti vanuses 15–34: {vrdlus(no)}. '
                      f'Vanuses 35–74 oli neid {tuhat(va[e1][0])}: {vrdlus(va)}. ')
        katkestus = sorted({y for y in aastad for r in (no, va) if "b" in r[y][1]})
        hinnang = sum(1 for y in aastad for r in (no, va) if "e" in r[y][1])
        marge = ""
        if hinnang:
            marge = (f'Tabeli {2 * len(aastad)} arvust {hinnang} on Eurostati märke järgi hinnangud'
                     + (f' ja {", ".join(str(y) for y in katkestus)}. aastal on aegreas katkestus' if katkestus else "") + '. ')
        lisa += (f'<p>{laused}See ei näita värbamist: töötaja, kes saab 35-aastaseks, liigub nooremast rühmast vanemasse. '
                 f'Rühmad on väikesed, nii et ühe aasta muutus võib olla valimi kõikumine. {marge}'
                 f'Eurostati määratlus hõlmab rohkem ameteid kui Statistikaameti ametirühm 25, seepärast ei võrrelda neid arve '
                 f'ülal oleva IKT tippspetsialistide arvuga.</p>'
                 f'<div class="tbl"><table><thead><tr><th>Aasta</th><th class="v">15–34-aastased</th><th class="v">35–74-aastased</th></tr></thead>'
                 f'<tbody>{rows}</tbody></table></div>'
                 f'<p class="allikas">Allikas: <a href="{e(lp.url)}">{e(lp.allikas)}</a> (õppetasemed ja vastuvõtt); '
                 f'<a href="https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspa/default/table">Eurostat, isoc_sks_itspa</a> '
                 f'(hõivatud IKT-spetsialistid Eestis, uuendatud {kp(ope["es_uuendatud"])}).</p>')
    elif lisa:
        lisa += f'<p class="allikas">Allikas: <a href="{e(lp.url)}">{e(lp.allikas)}</a>.</p>'

    return jaotis("it", "Kas IT-sse tasub liikuda?", vastus,
                  f'<div class="kaks it-kaks"><div>{joonis}{nr_kast(lp)}</div><div>{nr_kast(it, True)}<ul class="loend it-neli">{"".join(read)}</ul></div></div>',
                  ei_naita=("Seda, kas algajaid võetakse tööle. Statistika näitab töötajate arvu, mitte värbamisi, ja seire ei loenda, "
                            "mitu IT-kuulutust otsib algajat."),
                  lisa=lisa, lisa_pealkiri="Õppetasemed ning noored ja vanemad IKT-spetsialistid")


# ---------------------------------------------------------------- Kuhu liikuda?

def ametiryhmad_jaotis(am):
    """Kasvanud ja kahanenud ametirühmad (Statistikaamet TT2109). Kuni 23.12.2026 lehe „Mida õppida?“ viimane jaotis."""
    kv = am.lisa["kv"]
    rr = sorted(am.lisa["kasv"] + kv["langus"], key=lambda r: -r["p"])
    read = [(r["nimi"], r["p"], f'{"avatud" if r["avatud"] >= 50 else "vähe avatud"} · {pr(r["v1"])} tuh'
             + (" · ühe aastaga" if r["hype"] else "")) for r in rr]
    yhe = am.lisa["hype"]
    enim = max(am.lisa["kasv"], key=lambda r: r["d"])
    return jaotis("ametid", "Millistes ametites on tööd juurde tulnud?",
                  f'Hõive kasvas {am.periood} selgelt <b>{am.tekst} ametirühmas</b>, neist {sum(r["avatud"] < 50 for r in am.lisa["kasv"])} on tehisarule vähe avatud. '
                  f'Kõige rohkem inimesi lisandus rühma „{e(enim["nimi"])}“: {tuhat(enim["v0"])}-lt {tuhat(enim["v1"])}-le.',
                  f'<div class="kaks">{figuur(f"Hõive muutus {am.periood}, %", "Ametirühmad, kus muutus oli vähemalt 2000 inimest ja 10%; „avatud“ = üle poole töötajatest on ILO astmega 1–4 ametites", J.muutus(read, -40, 45, "Selgelt kasvanud ja kahanenud ametirühmad", k=0, fookus=rr.index(enim)), [(am.allikas, am.url, "")])}'
                  f'<div>{nr_kast(am, True, suur=False)}</div></div>',
                  ei_naita="Seda, kas muutus jätkub või kas nendesse ametitesse on lihtne liikuda."
                  + (f' Märkega „ühe aastaga“ {"rühmas" if len(yhe) == 1 else "rühmades"} ({", ".join(r["nimi"].lower() for r in yhe)}) tuli üle {pr(kasvavad.HYPE_OSA * 100, 0)}% '
                     f'muutusest aastaga {am.lisa["R"]["uusim"] - 1}–{am.lisa["R"]["uusim"]}; see võib olla valimi kõikumine.' if yhe else ""))


def vabad_kohad(n):
    """Vabad ametikohad tegevusala järgi (PAV011). Osa alade arvu Statistikaamet ei avalda; lause „kõige rohkem“ on lubatud
    ainult siis, kui avaldamata alad kokku on väiksemad kui suurim avaldatud ala."""
    alad = n.lisa["alad"]
    suurim = max(alad, key=lambda r: r["arv"])
    peidus = n.vaartus - sum(r["arv"] for r in alad)
    if peidus < 0:
        raise AndmeViga("PAV011: tegevusalade summa on suurem kui kokku")
    kindel = suurim["arv"] > peidus
    read = [(r["nimi"], r["arv"], (f'varem {arv(r["eel"])} kohta' if r["eel"] is not None else "varem ei avaldatud")
             + (f' · tööle võeti {arv(r["voeti"])}' if r["voeti"] is not None else "")) for r in sorted(alad, key=lambda r: -r["arv"])]
    lopp = (int(suurim["arv"]) // 500 + 1) * 500
    # Muutus ees (Kadri 24.12.2026): kus kohti juurde tuli. Suurim ala jääb samasse vastusesse, sest seda näitab ka joonis.
    juurde = sorted((r for r in alad if r["eel"] is not None and r["arv"] > r["eel"]), key=lambda r: r["eel"] - r["arv"])
    vastus = (f'{n.periood.replace("kvartal", "kvartalis")} oli {"kõige rohkem vabu ametikohti" if kindel else "avaldatud aladest kõige rohkem vabu ametikohti"} '
              f'alal „{e(suurim["nimi"])}“: <b>{arv(suurim["arv"])} kohta {n.tekst}-st</b>.')
    if juurde:
        j = juurde[0]
        vastus += (f' Aastaga lisandus neid avaldatud aladest kõige rohkem alal „{e(j["nimi"])}“: {arv(j["eel"])} → {arv(j["arv"])}.')
    return jaotis("vabad", "Kus on praegu vabu kohti?", vastus,
                  f'<div class="kaks">{figuur("Vabad ametikohad tegevusala järgi", f"Eesti, {n.periood}; hallis reas on vabade kohtade arv aasta varem ja kvartali jooksul tööle võetud inimesed", J.ribad(read, lopp, "Vabad ametikohad tegevusala järgi", uhik="", fookus=0), [(n.allikas, n.url, "")])}'
                  f'<div>{nr_kast(n, True)}</div></div>',
                  ei_naita="Ametit ega palka: statistika on tööandja tegevusala järgi. "
                           "Osa alade vabade kohtade arvu Statistikaamet ei avalda, need alad jäävad joonisest välja.")


def liikuda(A, N, tana):
    """Kas vahetada ametit ja kuhu (projekti juhise eesmärk, 23.12.2026). Kuni 3. ringini oli vastus kolmel lehel."""
    am, vk = N["kasvavad-ametid"], N["vabad-kohad"]
    import minu_amet as M
    kasv = am.lisa["kasv"]
    vahe = sum(r["avatud"] < 50 for r in kasv)
    if vahe * 2 <= len(kasv):
        raise AndmeViga("Leht „Kuhu liikuda?“ ütleb, et enamik kasvanud rühmi on tehisarule vähe avatud; andmed seda ei näita")
    # Ees on see, mis muutub kord kvartalis ja sagedamini; hõive ametirühmade kaupa uueneb kord aastas ja on allpool
    # (Kadri 24.12.2026: põhifookuses on see, mis muutub kiiresti ja on samas oluline).
    eel = eelmine(vk)[1]
    p = (vk.vaartus / _arvuks(eel) - 1) * 100
    if round(abs(p)) == 0:
        h1 = f'Vabu ametikohti oli sama palju kui aasta varem: <b>{vk.tekst}</b>'
    else:
        h1 = f'Vabade ametikohtade arv {"kasvas" if p > 0 else "vähenes"} aastaga <b>{pr(abs(p), 0)}%</b>'
    lause = (f'{vk.periood.replace("kvartal", "kvartalis")} oli neid {vk.tekst}, aasta varem {eel}. '
             'Allpool on vabad kohad tegevusala järgi, IT kohta ka värsked kuulutused, ja ametid, kus töötajaid on aastatega juurde tulnud.')
    out = [pea(h1, lause, [(vk.allikas, vk.url, f"uuendatud {kp(vk.uuendatud)}")], kys("liikuda")[3])]
    out.append('<p class="oma-amet">Otsid enda ametile lähedasi ameteid? <a href="too.html#minu-amet">Vali oma amet kaardilt</a>: '
               'kaart näitab ametirühmi, mille oskused kattuvad sinu ameti oskustega. '
               f'Töötukassa <a href="{M.TK_NOUSTAMINE}">karjäärinõustamine</a> on tasuta ka töötavale inimesele.</p>')
    kk = N.get("it-kuulutused-ai") or N["kuulutused-ai"]
    out += [vabad_kohad(vk), it_liikuda(A, N, kk.lisa["O"]), ametiryhmad_jaotis(am)]
    W = wef()
    we = W["eesti"]
    rr_ = [(a["nimi"], a["neto"], "") for a in sorted(we["ametid"], key=lambda a: -a["neto"])]
    kl = {int(r["aasta"]): float(r["tuhat"]) for r in _csv("ee-hoive-ametid-aastad.csv") if r["isco"] == "OC42"}
    kl_y = max(kl)
    kt = next(a for a in we["ametid"] if a["en"] == "Customer service workers")
    out.append(jaotis("tooandjad", "Mida suurettevõtted Eestis ootavad?",
                      f'Eestis tegutsevatest suurettevõtetest <b>{we["kasvu_ootab_pr"]}%</b> ootab, et töötajate arv nende valdkonnas kasvab aastaks 2032. '
                      f'Klienditeenindajate arv väheneb nende hinnangul {abs(kt["neto"])}%.',
                      f'<div class="kaks">{figuur("Oodatav töökohtade netomuutus 2027–2032, %", "Eestis tegutsevad suurettevõtted; ametid, mida nad kõige sagedamini nimetasid", J.muutus(rr_, -30, 40, "Ametite oodatav netomuutus Eestis", k=0, fookus=len(rr_) - 1), wef_allikas(W))}'
                      f'<div>{nr_kast(N["wef-ee-kasv"], True)}'
                      f'<p class="viide">Statistika seni: klienditeenindajaid (ISCO 42) oli Eestis 2022. aastal {pr(kl[2022])}, 2023. aastal {pr(kl[2023])} '
                      f'ja {kl_y}. aastal {pr(kl[kl_y])} tuhat (<a href="{e(TT2109_URL)}">Statistikaamet, TT2109</a>). '
                      f'Nii väikese rühma aastamuutusi tööjõu-uuring täpselt ei mõõda, seepärast seire suunda ei tõlgenda.</p></div></div>',
                      ei_naita=WEF_EI + " Statistikaameti klienditeenindajate rühm ei ole täpselt sama mis WEF-i „customer service workers“.",
                      lisa=wef_vordlus(W), lisa_pealkiri="Võrdlus maailmaga"))
    return "".join(out), h1
