"""OCR-proov (Kadri 3.12.2026 kaart „OCR proov GitHubis“): ilma võrgu ja tesseractita.

Kontrollib, et proov valib õiged pildid ja aknad, loeb tesseracti TSV-d õigesti, leiab samad oskused mis koguja
ega kirjuta väljundisse kuulutuse teksti.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "uuendus"))
import ocr_proov  # noqa: E402

LOGO = "15f14659-8fbe-42ec-bc9e-d83307e489bc"
PILT = "1bf5105b-ed16-4ef7-b001-98b6a58d8619"
LEHT = (f'<img src="https://www.cv.ee/api/v1/files-service/{LOGO}"><img src="/api/v1/files-service/{PILT}">'
        f'<img src="/api/v1/files-service/{PILT}">'
        '<iframe src="https://www.youtube.com/embed/x"></iframe>'
        '<iframe src="https://www.googletagmanager.com/ns.html?id=GTM-1"></iframe>')
TEKST = ("Otsime analüütikut. Nõuded: SQL ja Python, Power BI kasutamise oskus, hea suhtlemisoskus ja "
         "meeskonnatöö. Kasutame tehisaru tööriistu igapäevaselt. Pakume head palka ja arenguvõimalusi meie "
         "kasvavas ettevõttes Tallinnas. Kontakt: Mari Maasikas, telefon 5555 5555.")


def test_pildid_ilma_logota_ja_aknad_ilma_videota():
    pildid, aknad = ocr_proov.pildid_ja_aknad(LEHT, LOGO)
    assert pildid == [PILT] and aknad == []
    leht = LEHT + '<iframe src="https://jobs.eu.lever.co/seb/abc?x=1&amp;y=2"></iframe>'
    assert ocr_proov.pildid_ja_aknad(leht, LOGO)[1] == ["https://jobs.eu.lever.co/seb/abc?x=1&y=2"]


def test_tsv_tekst_jatab_mittesonad_valja():
    tsv = ("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
           "1\t1\t0\t0\t0\t0\t0\t0\t10\t10\t-1\t\n"
           "5\t1\t1\t1\t1\t1\t0\t0\t10\t10\t90\tSQL\n"
           "5\t1\t1\t1\t1\t2\t0\t0\t10\t10\t70\tPython\n")
    assert ocr_proov.tsv_tekst(tsv) == ("SQL Python", 80.0)
    assert ocr_proov.tsv_tekst("") == ("", 0.0)


def test_oskused_samad_mis_kogujal():
    assert {"SQL", "Python", "Power BI", "Tehisaru", "Suhtlemisoskus", "Meeskonnatöö"} <= set(
        ocr_proov.oskused_tekstis("Analüütik", TEKST))


def _vale_get(lehed):
    def get(url, binaarne=False):
        return lehed[url]
    return get


def test_pildikuulutus_saab_loetavaks_ja_tekst_ei_jaa_valjundisse():
    v = {"id": 1, "positionTitle": "Analüütik", "positionContent": "", "employerName": "Firma OÜ", "logoId": LOGO}
    get = _vale_get({ocr_proov.LEHT.format(1): LEHT, ocr_proov.FAIL.format(PILT): b"pilt"})
    t = ocr_proov.uuri(v, get=get, loe_pilt=lambda b: (TEKST, 88.0))
    assert t["allikas"] == "pilt" and t["loetav"] and t["kindlus"] == 88.0 and t["pilte"] == 1
    assert "SQL" in t["oskused"]
    valjund = json.dumps(t, ensure_ascii=False)
    assert "Maasikas" not in valjund and "5555" not in valjund and "Otsime" not in valjund


def test_varbamissusteemi_aken_loetakse_enne_pilte():
    leht = LEHT + '<iframe src="https://firma.teamdash.com/p/job/1"></iframe>'
    v = {"id": 2, "positionTitle": "Arendaja", "positionContent": "", "employerName": "Firma OÜ", "logoId": LOGO}
    get = _vale_get({ocr_proov.LEHT.format(2): leht, "https://firma.teamdash.com/p/job/1": f"<main><p>{TEKST}</p></main>"})

    def ei_tohi(b):
        raise AssertionError("pilti ei pea lugema, kui aknas on tekst")
    t = ocr_proov.uuri(v, get=get, loe_pilt=ei_tohi)
    assert t["allikas"] == "värbamissüsteem" and t["susteem"] == "firma.teamdash.com" and t["loetav"]


def test_logo_suurune_tekst_ei_tee_loetavaks():
    v = {"id": 3, "positionTitle": "Kokk", "positionContent": "", "employerName": "Amet", "logoId": LOGO}
    get = _vale_get({ocr_proov.LEHT.format(3): LEHT, ocr_proov.FAIL.format(PILT): b"pilt"})
    t = ocr_proov.uuri(v, get=get, loe_pilt=lambda b: ("KANDIDEERI", 95.0))
    assert not t["loetav"] and t["allikas"] == "ei leitud" and t["oskused"] == []


def test_paeva_kuulutused_lopetab_vanemate_juures():
    lehed = {ocr_proov.OTSING.format(0): json.dumps({"total": 700, "vacancies": [
        {"id": 1, "publishDate": "2026-12-02T10:00:00"}, {"id": 2, "publishDate": "2026-12-01T10:00:00"}]}),
        ocr_proov.OTSING.format(2): json.dumps({"total": 700, "vacancies": [
            {"id": 3, "publishDate": "2026-11-30T10:00:00"}]})}
    assert [v["id"] for v in ocr_proov.paeva_kuulutused("2026-12-01", get=_vale_get(lehed))] == [2]


def test_kokkuvote_arvutab_osa():
    koik = [{"id": i} for i in range(10)]
    tul = [{"id": 1, "url": "u", "pealkiri": "P", "tooandja": "T", "allikas": "pilt", "loetav": True, "kindlus": 80.0,
            "oskused": ["SQL"]},
           {"id": 2, "url": "u", "pealkiri": "P", "tooandja": "T", "allikas": "ei leitud", "loetav": False,
            "kindlus": None, "oskused": []}]
    md = ocr_proov.kokkuvote("2026-12-02", koik, koik[:2], tul)
    assert "80% → **90%**" in md and "- SQL: 1" in md
