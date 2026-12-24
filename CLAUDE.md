# ai-work-observatory

Kaks uurimissuunda, ühine andmekiht (arhitektuur C, kinnitatud 30.10.2026):
- `tehisaru-seire/`: tehisaru kasutus ja oskused + ÜHINE KIHT (`seire/`, `allikad/`, `kataloog/`)
- `tooelu-seire/`: tehisaru mõju tööturule. Praegu kogujate proovirežiim; kõik kirjed on kontrollimata kandidaadid
- `turvakontroll/`: mis tohib repo minna

Suuna oma reeglid on selle kausta `CLAUDE.md`-s. Siin on ainult ühised reeglid; neid seal ei korrata.

## Projekti juhis (kinnitatud 23.12.2026)

See juhis käib seire kohta: sait, andmed ja uudised. Kõik allpool olevad reeglid on tööriistad selle eesmärgi jaoks.
Kontrollija töökord (märked, algallika mõiste, fail `vead.csv`) on failis `tehisaru-seire/sait2/KONTROLL.md`.

**Eesmärk.** Seire hoiab lugeja kursis sellega, mis tehisaru ja tööga praegu muutub, ja aitab kiiresti otsustada, mis suund võtta: mida õppida, kuhu end rakendada, kas ametit vahetada. Ees on see, mis muutub kiiresti ja on samas oluline; aeglaselt muutuv info on taustaks. Sait uueneb pidevalt (Kadri 24.12.2026). Lugeja on töötaja, kelle tööd tehisaru puudutab (kontori- ja spetsialistiametid, arendajad kõige kiiremini), ja inimene, kes kaalub oma ettevõtet. Info on võimalikult täpne, lihtsalt leitav, usaldusväärne ja ilma mürata.

**Koodi tervis** (Kadri 24.12.2026: „keep the code base healthy … on and on forever till I say something else“). Kood püsib terve, kuni Kadri ütleb teisiti. Iga päev tehakse üks väike korrastus: surnud kood välja, topeltkood kokku, liiga pikk fail või test osadeks, katkine töö korda. Korrastus ei muuda saidi sisu: ehitatud lehed on enne ja pärast ühesugused ning testid on rohelised.

**Kui juhis vaikib.** Enne iga tööd küsi, kas see aitab lugejal oma suunda valida, ja lähtu eesmärgist. Testid, turvakontroll, valikureegel ja keelereeglid on tööriistad ning jäävad failidesse CLAUDE.md ja README ning oskustesse. Kui mõni neist läheb selle juhisega vastuollu, kehtib juhis; ütle Kadrile, mis reegel alla jäi.

**Alati kehtib**

1. Igal arvul ja väitel on algallika link ja kuupäev. Algallikas on päriselt avatud ja läbi loetud.
2. Fakt, prognoos ja arvamus on eraldi märgitud. Ettevõtte enda põhjendus ei ole tõend.
3. Võrreldamatuid mõõdikuid ei liideta ega võrrelda.
4. Saidile läheb ainult kõige olulisem. Kahtluse korral jääb asi välja.
5. Saidil ei ole privaatset infot, Kadri nime ega võtmeid. Võtmeid ei ole ka repos ega vestluses.

**Kontroll.** Iga uue väite algallika avab enne avaldamist kontrollija: teine agent, kes ei näe koguja põhjendust. Märge on KORRAS, PARANDA või EI SAA KONTROLLIDA. Saidile läheb ainult KORRAS. Vead lähevad faili vead.csv.

**Tee ise ja ütle pärast.** Loe allikaid, kogu andmeid kehtiva valikureegli järgi, paranda keele- ja faktivigu, tee haru, testid, eelvaade ja PR. Igapäevased uudised lähevad saidile ilma Kadri loata, kui märge on KORRAS. Avaldatud viga võta kohe maha ja kirjuta Kadrile iga kord, mis oli valesti.

**Küsi enne.** PR-i liitmine ja kõik muu, mis muudab avaldatud saiti (erand on vea mahavõtmine). Uus leht, teema või andmeallikas. Lehe või teema eemaldamine. Ülesehituse või kujunduse muutus. Reegli muutus. Kõik, mis läheb projektist välja või maksab raha.

**Peatu ja kirjuta Kadrile, kui**

- algallikat ei saa avada või lugeda (väide jääb välja, ümbernurga teed ei otsita);
- arv ei klapi algallikaga või kaks allikat on vastuolus;
- töö vajaks privaatset materjali, võtmeid või luba, mida ei ole;
- testid või turvakontroll on punased;
- sama viga tuleb pärast kahte parandust tagasi;
- ülesanne läheb vastuollu eesmärgi või viie reegliga.

**Valmis.** Töö on valmis, kui eesmärk on täidetud ja kontroll läbitud. Edasi ei lihvita.

**Keel.** Eesti keel, lihtsad täislaused, kõigepealt tulemus.

## Keel
Kirjuta eesti keeles, lihtsalt ja täislausetega. Koodi nimed jäävad nagu on.

## Turvalisus (kõige tähtsam)
- Selles kaustas on ainult avalik või lubatud sisu. Tundlikud materjalid on mujal: ära otsi, loe ega kopeeri
  midagi väljastpoolt seda kausta. Kui ülesanne seda vajab, küsi Kadrilt.
- Ära lisa repo isiklikke fotosid, dokumente, tabeleid (`.xlsx`) ega võtmeid. API-võtmed on keskkonnamuutujates
  või GitHubi saladustes, mitte failides ega vestluses.
- Uus kaust läheb repo ainult siis, kui see lisatakse `.gitignore` lubatud nimekirja. Ära kasuta `git add -f`.
- Enne commit'i: `python3 turvakontroll/kontrolli.py`. Viga = ära commit'i. Konksu ei lülitata välja.
- Ära loo GitHubi repot, ära muuda selle seadeid ega tee push'i ilma Kadri selge loata.

## Muutmine
- Failiteid ära muuda ilma testideta, mis muutust kontrollivad.
- Ühine kiht: pärast muutmist jooksuta kõik testid. Kuldfailitesti viidet uuenda ainult teadlikult
  (`python tests/kuld/ehita.py --uuenda`) ja kirjuta põhjus faili `UUENDUSED.md`.
- `tehisaru-seire/tests/liides.json` kirjeldab faile, mida loeb väline leht. Ära muuda neid veerge märkamatult.
- Avaldatud lehtede sisu ei muudeta ega avaldata uuesti ilma Kadri loata. Erand on vea mahavõtmine (vt projekti juhis).
- Ära liida ega võrdle võrreldamatuid mõõdikuid (võrreldavusklassid: `tehisaru-seire/kataloog/README.md`).
- Iga muudatus, mis muudab seisu: rida faili `UUENDUSED.md` (uuemad üleval).

## Testid
```
python3 turvakontroll/arvuti.py                       # kas arvuti on korras
python3 -m pytest -q -p no:cacheprovider turvakontroll/tests
python3 -m pytest -q -p no:cacheprovider tooelu-seire/tests
cd tehisaru-seire && python3 -m pytest -q
ruff check --no-cache .                               # koodi tervis (pip install ruff==0.17.8), repo juurest
```
Samad testid jooksevad GitHub Actionsis (`.github/workflows/testid.yml`).
