"""Avaliku saidi tervisekontroll (24.12.2026, Kadri valik „Jah, kõik neli valdkonda“).

Valve (`.github/workflows/valve.yml`) märkab ainult töövoogu, mis kukub. See kontroll vaatab avalikku saiti ennast:
1. sait vastab ja põhilehed avanevad;
2. turvapäis on avaldatud saidil päriselt olemas;
3. Vercel on avaldanud viimase saidimuudatuse (versioon.json vs main), muidu on Verceli ehitus kukkunud;
4. uudised ei ole vanemad kui UUDISED_PAEVI päeva;
5. iga päev tehtavad tööd (TOOD) on viimasel ajal õnnestunud: kukkunud või käivitamata töö. Hangete tööl oma ajakava ei ole ja
   30.11–24.12.2026 ei märganud keegi, et seda ei käivitatud (lisatud 2.01.2027);
6. uudiste kogumise seis (UUDISTE_SEIS) on jõudnud main'i: uudiste saatmine jääb seisma, kui test kukub.

Kui midagi on valesti, lõpeb skript koodiga 1. Siis avab valve GitHubis teate ja sulgeb selle, kui kontroll jälle läbib.
Ainult standardteek. Käivitus: python3 tervis/tervis.py [--aadress URL]
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request

AADRESS = "https://ai-work-observatory.vercel.app"
LEHED = ["/", "/uudised", "/numbrid", "/fondid/fondid.css"]
UUDISED_PAEVI = 5
TOOD = {"sait-andmed": "igapäevane statistikatöö", "hanked": "riigihangete laadimine"}  # töövoog: nimi teates
TOO_TUNDI = 48
UUDISTE_SEIS = "tehisaru-seire/sait/sisu/uudiste-olek.json"  # muutub iga uudiste saatmisega, tavaliselt kaks korda päevas
UUDISTE_TUNDI = 30
AVALDAMISE_OOTEAEG_TUNDI = 3  # Vercel ehitab mõne minutiga; nii kaua ootame enne, kui ütleme, et ehitus jäi tegemata
SAIDI_TEED = ["tehisaru-seire", "vercel.json"]  # nende muutus käivitab saidi ehituse (vercel-ehita.yml)
KLIENT = "ai-work-observatory-tervisekontroll"


def lae(url, paised=None):
    """(olek, päised väikeste tähtedega, sisu). Võrguviga = olek 0."""
    p = {"User-Agent": KLIENT, **(paised or {})}
    for katse in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=p), timeout=30) as r:
                return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
        except urllib.error.HTTPError as e:
            return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            viga = e
    return 0, {}, str(viga).encode()


class GitHub:
    def __init__(self, repo, token):
        self.repo, self.token = repo, token

    def _get(self, tee):
        olek, _, sisu = lae(f"https://api.github.com/repos/{self.repo}/{tee}",
                            {"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json"})
        if olek != 200:
            raise RuntimeError(f"GitHubi päring {tee} andis vastuse {olek}")
        return json.loads(sisu)

    def viimane_commit(self, *teed):
        """(sha, aeg) uusima main'i commit'i kohta, mis muutis mõnda neist teedest."""
        koik = []
        for tee in teed:
            c = self._get(f"commits?sha=main&path={tee}&per_page=1")
            if c:
                koik.append((c[0]["commit"]["committer"]["date"], c[0]["sha"]))
        aeg, sha = max(koik)
        return sha, aeg_utc(aeg)

    def vordle(self, alus, siht):
        """GitHubi compare olek: ahead = siht on alusest ees (avaldamata muudatus), identical, behind, diverged."""
        return self._get(f"compare/{alus}...{siht}")["status"]

    def viimane_onnestunud(self, too):
        r = self._get(f"actions/workflows/{too}/runs?branch=main&status=success&per_page=1")["workflow_runs"]
        return aeg_utc(r[0]["created_at"]) if r else None


def aeg_utc(tekst):
    return dt.datetime.fromisoformat(tekst.replace("Z", "+00:00")).astimezone(dt.timezone.utc)


def kontrolli_lehti(laadija, aadress):
    vead = []
    for tee in LEHED:
        olek, paised, sisu = laadija(aadress + tee)
        if olek != 200:
            vead.append(f"{tee} ei avane (vastus {olek or 'võrguviga'})")
            continue
        if tee == "/":
            if b"<h1" not in sisu:
                vead.append("avalehel pole pealkirja h1: leht võib olla tühi või vigane")
            if "content-security-policy" not in paised:
                vead.append("avalikul saidil puudub turvapäis Content-Security-Policy (vercel.json pole avaldatud?)")
    return vead


def kontrolli_uudiseid(xml, nyyd):
    m = re.search(rb"<updated>([^<]+)</updated>", xml or b"")
    if not m:
        return ["uudiste voos (uudised.xml) pole kuupäeva"]
    vanus = nyyd - aeg_utc(m.group(1).decode())
    if vanus > dt.timedelta(days=UUDISED_PAEVI):
        return [f"uusim uudis on {vanus.days} päeva vana (piir {UUDISED_PAEVI}): uudiste kogumine või kontroll võib seisma jääda"]
    return []


def kontrolli_avaldamist(versioon, gh, nyyd):
    try:
        avaldatud = json.loads(versioon)["commit"]
    except (ValueError, KeyError, TypeError):
        return ["versioon.json puudub või on vigane: ei saa kontrollida, milline versioon on avaldatud"]
    sha, aeg = gh.viimane_commit(*SAIDI_TEED)
    if sha == avaldatud or nyyd - aeg < dt.timedelta(hours=AVALDAMISE_OOTEAEG_TUNDI):
        return []
    if gh.vordle(avaldatud, sha) in ("ahead", "diverged"):
        return [f"Vercel pole avaldanud saidi muudatust {sha[:7]} ({aeg:%d.%m %H:%M} UTC); avaldatud on {avaldatud[:7]}. "
                "Verceli ehitus võis kukkuda: vaata Verceli Deployments lehte."]
    return []


def kontrolli_toid(gh, nyyd):
    vead = []
    for too, nimi in TOOD.items():
        viimane = gh.viimane_onnestunud(f"{too}.yml")
        if viimane is None or nyyd - viimane > dt.timedelta(hours=TOO_TUNDI):
            millal = "mitte kunagi" if viimane is None else f"viimati {viimane:%d.%m %H:%M} UTC"
            vead.append(f"{nimi} ({too}) pole {TOO_TUNDI} tunni jooksul õnnestunud ({millal})")
    return vead


def kontrolli_uudiste_saatmist(gh, nyyd):
    _, aeg = gh.viimane_commit(UUDISTE_SEIS)
    if nyyd - aeg > dt.timedelta(hours=UUDISTE_TUNDI):
        return [f"uudiste seis pole {UUDISTE_TUNDI} tunni jooksul main'i jõudnud (viimati {aeg:%d.%m %H:%M} UTC): "
                "sait/sisu_maini.sh jäi käivitamata või peatus testi taga"]
    return []


def kontrolli(aadress, laadija, gh, nyyd):
    vead = kontrolli_lehti(laadija, aadress)
    olek, _, xml = laadija(aadress + "/uudised.xml")
    vead += kontrolli_uudiseid(xml if olek == 200 else b"", nyyd)
    olek, _, versioon = laadija(aadress + "/versioon.json")
    vead += kontrolli_avaldamist(versioon if olek == 200 else b"", gh, nyyd)
    vead += kontrolli_toid(gh, nyyd)
    vead += kontrolli_uudiste_saatmist(gh, nyyd)
    return vead


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aadress", default=AADRESS)
    a = ap.parse_args()
    gh = GitHub(os.environ.get("GITHUB_REPOSITORY", "kadrik6/ai-work-observatory"), os.environ.get("GITHUB_TOKEN", ""))
    vead = kontrolli(a.aadress.rstrip("/"), lae, gh, dt.datetime.now(dt.timezone.utc))
    tekst = "\n".join(f"- {v}" for v in vead) if vead else "Kõik korras: sait vastab, uusim versioon on avaldatud, andmed on värsked."
    print(tekst)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(f"## Saidi tervis ({a.aadress})\n\n{tekst}\n")
    return 1 if vead else 0


if __name__ == "__main__":
    sys.exit(main())
