"""Päris saidi vanad aadressid ja nende uus koht prototüübis (Kadri „jah kõik“ 13.12.2026, kontrollnimekirja jaotis
„Sisu: iga vana lehe uus koht“). Päris saidil on 41 aadressi: 26 sisulehte ja 15 vana aadressi, mis suunavad edasi.

Vahetuse PR paneb need faili vercel.json püsiva suunamisena (301): `python3 sait2/aadressid.py` trükib ploki „redirects“.
Kuni vahetuseni ei muuda see moodul päris saiti. Ehitus (ehita2.kontrolli_aadressid) peatub, kui siht puudub.

Reeglid:
  - sama nimega leht (index, too, uudised) jääb oma aadressile ja suunamist ei vaja;
  - siht on lähim jaotis; kui leht kadus (kirjandus, saidikaart), viib aadress teema lehele või avalehele;
  - sihis on ankur ainult siis, kui vana lehe enda ankrud (#amet-2411) ei ole olulised; ankruga siht kirjutab need üle.
"""
import json
import sys

SAMA = ("index.html", "too.html", "uudised.html")

VANAD = {
    # päris saidi sisulehed (sait/vaated.json, olek „valmis“)
    "analuusilaud.html": "laud-tooriistad.html",
    "avalik-sektor.html": "laud-avalik.html",
    "ennustused.html": "too.html#ennustused",
    "ettevotluslaud.html": "laud-ettevotlus.html",
    "ettevotted.html": "kasutus.html#ettevotted",
    "hanked-naited.html": "reeglid.html#hanked",
    "hanked.html": "laud-hanked.html",
    "kes-mida-teeb.html": "kasutus.html",
    "kontoritoo.html": "kasutus.html#tool",
    "kuidas-lugeda.html": "numbrid.html#liigid",
    "kuula-ja-vaata.html": "uudised.html#kuula",
    "lahknevused.html": "numbrid.html#lahtised",
    "mudelid.html": "kasutus.html#mudelid",
    "oppijad.html": "kasutus.html#kes",
    "saidikaart.html": "index.html",
    "saidist.html": "numbrid.html",  # Kadri 24.12.2026: lehte „Saidist“ enam ei ole
    "tehisaru-maarus.html": "reeglid.html#maarus",
    "too-kirjandus.html": "too.html",
    "too-minu-amet.html": "too.html",  # ilma ankruta: jagatud link #amet-2411 jääb alles ja avab ameti kaardi
    "too-toovahendid.html": "laud-arendajad.html",
    "voimalus-oma-ettevote.html": "ettevote.html",
    "voimalus-samas-ametis.html": "suund.html#kuulutused",
    "voimalus-teine-amet.html": "liikuda.html#ametid",
    # leht, mis kadus 3. ringis (23.12.2026): sisu jagunes lehtede „Kuidas töö muutub?“ ja „Kas töö kaob?“ vahel
    "suudab.html": "kasutus.html#mudelid",
    # päris saidi vanad aadressid, mis juba praegu suunavad edasi (sait/ehita.VANAD_AADRESSID)
    "eesti-otsused.html": "reeglid.html#eesti",
    "ettekanded.html": "uudised.html#kuula",
    "ettevotted-voimekus.html": "kasutus.html#ettevotted",
    "inimesed.html": "kasutus.html",
    "inimesed-oskused.html": "kasutus.html#kes",
    "kas-see-on-tosi.html": "uudised.html",
    "kus-on-voimalus.html": "suund.html",
    "podcastid.html": "uudised.html#kuula",
    "reeglid-ja-sihid.html": "reeglid.html",
    "riikide-strateegiad.html": "reeglid.html#strateegiad",
    "too-ametid.html": "too.html#hoive",
    "too-uuringud.html": "too.html",
    "uritused.html": "uudised.html#kuula",
    "uudised-vaited.html": "uudised.html",
    "varskus.html": "numbrid.html#varskus",
}


# Jaotised, mis 3. ringis (23.12.2026) teisele lehele kolisid. Server ankrut ei näe, seepärast suunab skript (v2.js, KOLIS);
# test hoiab kaks loendit ühesugused ja kontrollib, et vana ankrut enam ei ole ja uus on olemas.
KOLIS = {
    "too.html#tooandjad": "liikuda.html#tooandjad",
    "too.html#it": "liikuda.html#it",
    "suund.html#it": "liikuda.html#it",
    "suund.html#ametid": "liikuda.html#ametid",
    "suund.html#oskus": "kasutus.html#pohjused",
    "index.html#suurus": "ettevote.html#suurus",
    "index.html#minu-amet": "too.html#minu-amet",  # 26.12.2026: ametite kaart ja ettevõtete tabel avalehelt
    "index.html#ettevotja": "ettevote.html#ettevotja",
    "kasutus.html#usaldus": "kasutus.html#pohjused",
    "kasutus.html#ennustused": "too.html#ennustused",
}


def _puhas(tee):
    """Verceli cleanUrls: /kasutus, mitte /kasutus.html; avaleht on /."""
    leht, _, ankur = tee.partition("#")
    leht = "" if leht == "index.html" else leht.removesuffix(".html")
    return "/" + leht + (f"#{ankur}" if ankur else "")


def vercel_suunad():
    """Plokk „redirects“ faili vercel.json: iga vana aadress nii .html-iga kui ilma (cleanUrls), püsiv suunamine."""
    out = []
    for vana, uus in sorted(VANAD.items()):
        for allikas in ("/" + vana, _puhas(vana)):
            out.append({"source": allikas, "destination": _puhas(uus), "permanent": True})
    return out


if __name__ == "__main__":
    json.dump(vercel_suunad(), sys.stdout, ensure_ascii=False, indent=2)
    print()
