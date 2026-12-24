# Turvalisus

*In English: please report security issues privately via the repository's Security tab → "Report a vulnerability". Do not open a public issue.*

## Kuidas turvaviast teatada

Kasuta repo lehel **Security → Report a vulnerability**. Teade jõuab ainult repo omanikuni. Ära ava turvavea kohta avalikku
teadet (issue), sest siis näevad seda kõik. Kirjuta, mis on viga, kuidas seda korrata ja millist lehte või faili see puudutab.

## Mis on kaitstud ja kuidas

| Kiht | Mis see teeb | Kus |
|---|---|---|
| Turvakontroll | Iga commit'i eel ja CI-s: keelatud kaustad ja failitüübid, võtmetaolised read, privaatsed sõnad | `turvakontroll/` |
| Saladuste otsing | GitHub peatab push'i, milles on võti või parool | repo seaded |
| Testid ja koodikontroll | 3 Pythoni versiooni, kuldfailid, ruff, turvapäiste test | `.github/workflows/testid.yml` |
| Koodi turvaskannimine | CodeQL otsib Pythoni koodist ja töövoogudest turvaauke | `.github/workflows/codeql.yml` |
| Sõltuvused | Dependabot pakub kord kuus uuendusi, turvaaugu korral kohe | `.github/dependabot.yml` |
| Turvapäised | CSP lubab ainult saidi enda faile; leht ei laadi midagi kolmanda osapoole serverist | `vercel.json`, `tehisaru-seire/tests/test_turvapaised.py` |
| Avaliku saidi valve | Kas sait vastab, kas viimane versioon on avaldatud, kas andmed on värsked | `.github/workflows/tervis.yml`, `valve.yml` |

## Mida Dependabot ei näe

Jinja2 3.1.6 ja MarkupSafe on repo sees kaustas `tehisaru-seire/sait2/kaasas` (Verceli ehitus ei paigalda midagi). Selle uuendus käib käsitsi:
kontrolli kord kvartalis [Jinja2 turvateateid](https://github.com/pallets/jinja/security/advisories) ja asenda kaust uue
versiooniga, kui seal on viga, mis puudutab malle, mida sait kasutab.
