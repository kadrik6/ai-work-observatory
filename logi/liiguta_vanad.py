"""Liigutab failist UUENDUSED.md vanemad kui 7 päeva read kuu kaupa faili logi/uuendused-AAAA-KK.md.

Ridu ei kustutata ega muudeta, ainult liigutatakse. Kuupäev on real kujul 24.12.2026 või 2026-11-04.
Käivita repo juurest: python3 logi/liiguta_vanad.py
"""
import datetime
import re
from pathlib import Path

JUUR = Path(__file__).resolve().parent.parent
PAEVI = 7
EESTI = re.compile(r"^\| (\d{1,2})\.(\d{1,2})\.(\d{4}) \|")
ISO = re.compile(r"^\| (\d{4})-(\d{2})-(\d{2}) \|")
PAIS = "| Aeg | Mis muutus |\n|---|---|\n"


def kuupaev(rida):
    """Logirea kuupäev; None, kui rida ei ole logirida."""
    if m := EESTI.match(rida):
        return datetime.date(int(m[3]), int(m[2]), int(m[1]))
    if m := ISO.match(rida):
        return datetime.date(int(m[1]), int(m[2]), int(m[3]))
    return None


def arhiveeri(juur, tana):
    """Tagastab {kuu: liigutatud ridade arv}. Uued read lähevad kuu faili tabeli algusesse, järjekord jääb samaks."""
    logi = juur / "UUENDUSED.md"
    piir = tana - datetime.timedelta(days=PAEVI)
    jaab, liigub = [], {}
    for rida in logi.read_text(encoding="utf-8").splitlines(keepends=True):
        k = kuupaev(rida)
        if k and k < piir:
            liigub.setdefault(f"{k:%Y-%m}", []).append(rida if rida.endswith("\n") else rida + "\n")
        else:
            jaab.append(rida)
    for kuu, read in liigub.items():
        fail = juur / "logi" / f"uuendused-{kuu}.md"
        vana = fail.read_text(encoding="utf-8") if fail.exists() else f"# Muudatuste logi, {kuu}\n\nLiigutatud failist `UUENDUSED.md`. Uuemad üleval.\n\n{PAIS}"
        pea, pais, keha = vana.partition(PAIS)
        if not pais:
            raise ValueError(f"{fail.name}: tabeli päist ei leitud, midagi ei liigutatud")
        fail.parent.mkdir(exist_ok=True)
        fail.write_text(pea + pais + "".join(read) + keha, encoding="utf-8")
    if liigub:
        logi.write_text("".join(jaab), encoding="utf-8")
    return {kuu: len(read) for kuu, read in liigub.items()}


if __name__ == "__main__":
    print(arhiveeri(JUUR, datetime.date.today()) or "Midagi pole arhiveerida.")
