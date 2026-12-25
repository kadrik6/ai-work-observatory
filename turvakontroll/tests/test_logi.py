"""Logi arhiveerimine ei kaota ega muuda ühtki rida."""
import datetime
import importlib.util
from pathlib import Path

JUUR = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("liiguta_vanad", JUUR / "logi" / "liiguta_vanad.py")
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

PEA = "# Muudatuste logi\n\nUuemad üleval.\n\n| Aeg | Mis muutus |\n|---|---|\n"


def test_vanad_read_lahevad_kuu_faili_ja_uued_jaavad(tmp_path):
    (tmp_path / "UUENDUSED.md").write_text(
        PEA + "| 25.12.2026 | uus |\n| 18.12.2026 | piiri peal |\n| 17.12.2026 | vana a |\n| 03.11.2026 | vana b |\n| 2026-11-02 | vana c |",
        encoding="utf-8")
    assert A.arhiveeri(tmp_path, datetime.date(2026, 12, 25)) == {"2026-12": 1, "2026-11": 2}
    assert (tmp_path / "UUENDUSED.md").read_text(encoding="utf-8") == PEA + "| 25.12.2026 | uus |\n| 18.12.2026 | piiri peal |\n"
    nov = (tmp_path / "logi" / "uuendused-2026-11.md").read_text(encoding="utf-8")
    assert nov.endswith("|---|---|\n| 03.11.2026 | vana b |\n| 2026-11-02 | vana c |\n")
    # teine kord: uuem rida läheb sama kuu faili algusesse ja vana jääb alles
    assert A.arhiveeri(tmp_path, datetime.date(2026, 12, 26)) == {"2026-12": 1}
    dets = (tmp_path / "logi" / "uuendused-2026-12.md").read_text(encoding="utf-8")
    assert dets.endswith("|---|---|\n| 18.12.2026 | piiri peal |\n| 17.12.2026 | vana a |\n")
    assert A.arhiveeri(tmp_path, datetime.date(2026, 12, 26)) == {}
