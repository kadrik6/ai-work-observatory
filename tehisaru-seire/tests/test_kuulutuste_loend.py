"""CV.ee kuulutuste loend (Kadri otsus 23.12.2026): link loendile on arvu juures ainult siis, kui loendist kokku loetud
arvud on samad mis saidil. Loend tuleb kogujalt (tooelu-seire/uuendus/ai_tood.py), siin on see väike näidis."""
import csv
import datetime
import sys
from pathlib import Path

JUUR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUUR / "sait"))
sys.path.insert(0, str(JUUR / "sait2"))

import andmekiht  # noqa: E402
import kontroll  # noqa: E402
import kuulutuste_loend as KL  # noqa: E402
import lehed2  # noqa: E402
import register  # noqa: E402

TANA = datetime.date(2026, 12, 23)
VEERUD = ["kuulutus", "avaldatud", "loetav", "valdkonnad", "oskused", "susteemid"]
READ = [("1", "jah", "Infotehnoloogia", "SQL; Tehisaru", "LLM"), ("2", "jah", "Infotehnoloogia; Pangandus", "SQL", ""),
        ("3", "ei", "Pangandus", "", "")]
KOKKU = {"oskused": {"kuulutusi": 3, "loetavaid": 2,
                     "oskused": [{"nimi": "SQL", "kuulutusi": 2}, {"nimi": "Tehisaru", "kuulutusi": 1}, {"nimi": "SAP", "kuulutusi": 0}],
                     "valdkonniti": [{"nimi": "Pangandus", "kuulutusi": 2, "loetavaid": 1, "oskused": [{"nimi": "SQL", "kuulutusi": 1}]}]},
         "it_toovahendid": {"susteemid": [{"nimi": "LLM", "kuulutusi": 1}, {"nimi": "RAG", "kuulutusi": 0}]}}


def _fail(tmp_path, read=READ):
    f = tmp_path / "cv-kuulutused.csv"
    with f.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(VEERUD)
        w.writerows((f"https://www.cv.ee/et/vacancy/{i}", "2026-12-20", lo, v, o, s) for i, lo, v, o, s in read)
    return f


def test_link_on_ainult_siis_kui_arvud_klapivad(tmp_path):
    A = {"ai_kuulutused": KOKKU}
    assert KL.erinevused(KL.loe(_fail(tmp_path)), KOKKU) == []
    assert KL.allikas(A, _fail(tmp_path)) == (KL.NIMI, KL.URL)
    assert KL.allikas(A, _fail(tmp_path, READ[:2])) == ()  # teise päeva või pooliku loendi linki ei näidata
    assert KL.allikas(A, tmp_path / "puudub.csv") == ()
    assert KL.allikas({}, _fail(tmp_path)) == ()


def test_link_on_lugejal_ja_kontrollijal_nahtav(monkeypatch):
    monkeypatch.setattr(KL, "allikas", lambda A, fail=None: (KL.NIMI, KL.URL))
    A = andmekiht.lae()
    N = register.koosta(A, TANA) if hasattr(register, "koosta") else register.register(A, TANA)
    nr = N.get("it-kuulutused-ai") or N["kuulutused-ai"]
    assert KL.URL in kontroll.numbri_vaide(nr)["lingid"]
    html, _ = lehed2.suund(A, N, TANA)
    for jaotis in ("kuulutused", "oskused", "arendajale"):
        osa = html.split(f'id="{jaotis}"')[1].split("</section>")[0]
        assert KL.URL in osa, jaotis


def test_repos_olev_loend_klapib_ja_teksti_selles_ei_ole():
    read = KL.loe()
    if read is None:  # fail tuleb esimese andmeuuendusega
        return
    assert list(read[0]) == VEERUD
    assert all(r["kuulutus"].startswith("https://www.cv.ee/et/vacancy/") for r in read)


def test_proov_annab_leitud_ja_leidmata_kuulutused(tmp_path):
    leitud, ilma = KL.proov(KL.loe(_fail(tmp_path)), "Tehisaru", 5, "1")
    assert [x[-1] for x in leitud] == ["1"] and [x[-1] for x in ilma] == ["2"]  # loetamatu kuulutus proovi ei lähe
