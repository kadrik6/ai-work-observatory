# Kontrollija töökord

Kinnitatud 23.12.2026 koos projekti juhisega (juurkausta `CLAUDE.md`). Saidile läheb ainult väide, mille algallika on
avanud teine agent ja mille märge on KORRAS.

## Kes on kontrollija

Kontrollija on eraldi agent eraldi lõimes, mitte koguja ega saidi lõim. Ta saab ainult väite sellisel kujul, nagu
lugeja seda näeb, ja lingi. Koguja põhjendust ega koguja enda märget „kontrollitud“ ta ei näe.

- Ta ei paranda ise ega hinda olulisust. Olulisuse üle otsustab valikureegel.
- Märge kehtib täpselt selle teksti ja lingi kohta (räsi). Kui väide muutub, ootab see uut kontrolli.
- Kontrollija on samuti tehisaru ja võib eksida. Kord kuus avab ta 10 juhuslikku KORRAS väidet uuesti ja tulemus
  läheb faili `vead.csv`.

## Mis on algallikas

Algallikas on koht, kus arv või otsus esimest korda avaldati: statistikatabel, aruanne, õigusakt, asutuse või ettevõtte
enda teade. Kui inimene ütles seda ajakirjanikule ja oma teadet ei ole, on algallikas esmane lugu, kus ütleja on nimega.
Teise väljaande ümberjutustus algallikas ei ole.

## Märked

| Märge | Millal | Mis juhtub |
|---|---|---|
| KORRAS | Algallikas avanes. Arv, ühik, periood, kuupäev ja ütleja klapivad. Sõnastus ei ütle rohkem kui allikas. Link viib algallikale. | Väide võib saidile minna. |
| PARANDA | Algallikas avanes, aga midagi ei klapi, väidet seal ei ole või link viib ümberjutustusele. | Väide ei lähe saidile. Faili `vead.csv` läheb rida sellega, mida allikas ütleb. Autor parandab ja kontrollija vaatab uuesti. |
| EI SAA KONTROLLIDA | Algallikas ei avane: tasuline lugu, robotitõke või katkine link. | Väide ei lähe saidile. Faili `vead.csv` läheb rida põhjusega. Teist teed ei otsita. |

## Mida kontrollija avab

| Väite liik | Kus see on | Kontroll |
|---|---|---|
| Uudis, riigi otsus, tähtaeg, koondamisteade | `uudised.jsonl`, tase „sait“ | Avab algallika ja võrdleb arvu, kuupäeva, nime ja ütleja. |
| Uuring või aruanne | uudiste rida liigiga „uuring“ või „aruanne“ | Avab uuringu enda, mitte uudise. Võrdleb arvud, meetodi, valimi ja sildi (eelretsenseeritud, töödokument, ametlik aruanne, prognoos). |
| Ametlik statistika ja küsitlus | numbrite register | Avab tabeli või aruande ja võrdleb väärtuse, perioodi ja filtri. Uuesti iga kord, kui arv muutub. |
| Seire enda loendus | kuulutuste ja hangete arvud | Välist allikat ei ole. Arvutab arvu toorandmetest uuesti ja avab 10 juhuslikku kirjet. CV.ee kuulutused: `python3 sait2/kuulutuste_loend.py Tehisaru 10 SEEME` loeb arvud loendist uuesti kokku ja annab 10 kuulutust, kus oskus leiti, ja 10, kus ei leitud. Lõppenud kuulutust avada ei saa; siis võtab järgmise. |
| Hinnang | ILO avatus, METR-i mõõtmised | Avab andmestiku või artikli ja võrdleb väärtuse. |
| Lause lehe tekstis | PR-i eelvaade | Kontroll käib eelvaate peal enne, kui PR jõuab Kadrini. |

## Failid

Väidete nimekirja annab saidi kood, et kontrollija ja sait räägiksid samast tekstist:

```
cd tehisaru-seire
python3 sait2/ehita2.py --avalik
python3 sait2/kontroll.py valjund/sait2 > inventuur.jsonl
```

Iga rida on üks väide: `id`, `liik` (uudis, nr, rida või jaotis), `koht`, `vaide_tekst`, `lingid` ja `rasi`.
Vaikimisi nähtav on kõik, mis ei ole kinnise ploki sees; kinnise ploki pealkiri on nähtav. Jaotise `lingid` on
kõik vaikimisi nähtavad allikalingid (allikarida, lause sees olev link, numbrikast); kinnise ploki sees olevad
allikad on väljal `lingid_klopsuga`. Jaotise räsi sõltub tekstist ja mõlemast lingiloendist: kui link lisandub
või muutub, tuleb jaotis uuesti kontrollida. Numbrite leht kordab
registrit ja jääb inventuurist välja.

Kontrollija kirjutab projekti failide kausta `seire-uks-sait/kontroll/`, mitte avalikku reposse:

- `kontroll.jsonl`: iga kontroll, ka KORRAS. Väljad: `kuupaev`, `id`, `rasi`, `marge`, `algallikas` (link, mille
  kontrollija avas) ja `pohjus`. Kehtib sama räsi viimane rida.
- `vead.csv`: kõik märked PARANDA ja EI SAA KONTROLLIDA ning iga mahavõtmine. Veerud:
  `kuupaev,id,koht,vaide_tekst,algallikas,marge,pohjus,avaldatud,tegevus,lahendatud`. Veerg `pohjus` ütleb, mida
  allikas tegelikult ütleb või miks ei saanud kontrollida. Veerg `tegevus` on „parandatud“, „maha võetud“ või „jäi välja“.

## Päevakord

1. Koguja kirjutab uue rea kell 7.23, 12.53 ja 17.53.
2. Kontrollija avab umbes pool tundi hiljem iga uue rea algallika ja kirjutab märke.
3. Kontrollija käivitab andmeuuenduse (`sait/sisu_maini.sh`), mis viib saidile ainult KORRAS read.

## Värav

Värav on saidi andmekihis (`sait/andmekiht.py`, `rakenda_varav`). Kui värav on sees, jäävad saidile ainult need uudiste
read, mille räsi viimane märge on KORRAS: valitud uudised, arhiivi read ja kõik, mis neist loetakse (koondamisteated,
riigi otsused, tähtajad, voog, loendurid). Räsi arvutatakse reast sellisel kujul, nagu lugeja seda näeb. Kui koguja
muudab rea teksti või linki, ootab rida uut kontrolli.

- Andmeuuendus (`sait/vota_kaasa.py`) loeb faili `kontroll.jsonl` ja kirjutab reposse faili `sait/sisu/kontroll.json`:
  ainult KORRAS räsid ja väli `varav`. Põhjused ja `vead.csv` jäävad projekti kausta.
- Värav lülitub sisse, kui kaustas `seire-uks-sait/kontroll/` on fail `varav.json` sisuga `{"sees": true}`.
  Välja lülitab selle sama faili `"sees": false` või faili kustutamine.
- Kui värav on sees ja ühelgi valitud uudisel ei ole märget KORRAS, kukub ehitus ja avaldatud sait jääb nagu oli.
- Mis ootab kontrolli: `python3 sait2/kontroll.py valjund/sait2 --ootel KONTROLL.JSONL > ootel.jsonl`.
- Kui uudise link viib väljaande loole, on real ka algallika link (väli `algallikas`).

Registri arvud, muud lingiga read ja lehejaotised on koodis, mitte andmetes. Neid värav ei peida: nende viga
parandatakse PR-iga ja muutunud räsi käib kontrollijast uuesti läbi samal päeval.

Seis 23.12.2026: värav on koodis olemas, aga ei ole veel sees. Enne käib kontrollijast läbi kõik, mis on saidil
vaikimisi nähtav (ühekordne läbivaatus); muidu oleks sait vahepeal tühi.

## Avaldatud viga

Kui viga leitakse juba avaldatud väites, kaob rida saidilt kohe järgmise andmeuuendusega. Kadri saab samal ajal sõnumi:
mis oli valesti, mida allikas ütleb ja mis maha läks. Kui viga on lehe koodis olevas lauses või arvus, tuleb kohe PR.
