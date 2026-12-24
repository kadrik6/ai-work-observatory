"""Prototüübi joonised: lihtsad, ühe fookusega, ilma legendita. HTML-ribad ja väike SVG.

Reeglid (andmedisain): tulbad algavad nullist; sildid on otse andmete juures; fookusvärv on ühel asjal; iga joonis on
role="img" koos tekstikirjeldusega; numbrid on nähtavad, mitte ainult hiirega.
"""
import datetime
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sait"))
from komponendid import e, pr  # noqa: E402


def ribad(read, lopp, kirjeldus, uhik="%", k=0, fookus=None):
    """Horisontaalsed tulbad nullist. read: [(silt, väärtus, alamtekst)]; fookus: rea indeks või silt."""
    out = [f'<div class="v2-ribad" role="img" aria-label="{e(kirjeldus)}">']
    for i, (silt, v, alam) in enumerate(read):
        f = " f" if fookus is not None and (i == fookus or silt == fookus) else ""
        laius = max(0.0, min(v, lopp)) / lopp * 100
        out.append(f'<div class="r{f}"><span class="s">{e(silt)}{f"<small>{e(alam)}</small>" if alam else ""}</span>'
                   f'<span class="rada"><span class="t" style="width:{laius:.1f}%"></span></span>'
                   f'<span class="v">{pr(v, k)}{e(uhik)}</span></div>')
    out.append("</div>")
    return "".join(out)


def muutus(read, alg, lopp, kirjeldus, k=1, fookus=None):
    """Muutus nullist mõlemale poole. read: [(silt, väärtus %, alamtekst)]."""
    pos = lambda x: (x - alg) / (lopp - alg) * 100  # noqa: E731
    null = pos(0)
    out = [f'<div class="v2-ribad v2-muutus" role="img" aria-label="{e(kirjeldus)}">']
    for i, (silt, v, alam) in enumerate(read):
        f = " f" if fookus is not None and i == fookus else ""
        a, b = sorted((null, pos(max(alg, min(lopp, v)))))
        out.append(f'<div class="r{f}"><span class="s">{e(silt)}{f"<small>{e(alam)}</small>" if alam else ""}</span>'
                   f'<span class="rada"><i class="null" style="left:{null:.1f}%"></i>'
                   f'<span class="t {"neg" if v < 0 else "pos"}" style="left:{a:.1f}%;width:{max(b - a, 0.6):.1f}%"></span></span>'
                   f'<span class="v">{"+" if v > 0 else "−" if v < 0 else ""}{pr(abs(v), k)}%</span></div>')
    out.append("</div>")
    return "".join(out)


def joon(punktid, kirjeldus, x_silt=str, y_silt=lambda v: pr(v, 0), w=560, h=180, y0=None):
    """Üks joon. punktid: [(x_tekst, y)], võrdsete vahedega. Sildid: esimene ja viimane punkt ning madalaim ja kõrgeim."""
    ys = [y for _, y in punktid]
    lo = y0 if y0 is not None else min(ys)
    hi = max(ys)
    if hi == lo:
        hi = lo + 1
    pad = (hi - lo) * 0.12
    lo2, hi2 = (lo if y0 is not None else lo - pad), hi + pad
    ml, mr, mt, mb = 8, 8, 22, 26
    X = lambda i: ml + i / max(1, len(punktid) - 1) * (w - ml - mr)  # noqa: E731
    Y = lambda y: mt + (1 - (y - lo2) / (hi2 - lo2)) * (h - mt - mb)  # noqa: E731
    d = " ".join(f"{X(i):.1f},{Y(y):.1f}" for i, (_, y) in enumerate(punktid))
    osad = [f'<line class="alus" x1="{ml}" x2="{w - mr}" y1="{h - mb}" y2="{h - mb}"/>',
            f'<polyline class="j" points="{d}"/>']
    margid = []
    for i in (0, len(punktid) - 1, ys.index(max(ys)), ys.index(min(ys))):
        # Silte ei panda üksteise peale: lähedane punkt jääb sildita.
        if all(abs(X(i) - X(j)) >= 70 for j in margid):
            margid.append(i)
    for i in sorted(margid):
        x, y = X(i), Y(punktid[i][1])
        anc = "start" if i == 0 else "end" if i == len(punktid) - 1 else "middle"
        # Langeva joone lõpus kataks punkti kohal olev silt joont: siis on silt punkti all (23.12.2026)
        all_ = i == len(punktid) - 1 and i > 0 and ys[i - 1] > ys[i] and y + 20 < h - mb
        # Tõusva joone algus läheks läbi punkti kohal oleva sildi (24.12.2026)
        all_ = all_ or (i == 0 and len(ys) > 1 and ys[1] > ys[0] and y + 20 < h - mb)
        ty = y + 20 if all_ else y - 8
        osad.append(f'<circle class="{"p f" if i == len(punktid) - 1 else "p"}" cx="{x:.1f}" cy="{y:.1f}" r="3.2"/>'
                    f'<text class="vt" x="{x:.1f}" y="{ty:.1f}" text-anchor="{anc}">{e(y_silt(punktid[i][1]))}</text>')
    for i in (0, len(punktid) - 1):
        osad.append(f'<text class="xt" x="{X(i):.1f}" y="{h - 8}" text-anchor="{"start" if i == 0 else "end"}">{e(x_silt(punktid[i][0]))}</text>')
    return (f'<svg class="v2-joon" viewBox="0 0 {w} {h}" role="img" aria-label="{e(kirjeldus)}" '
            f'preserveAspectRatio="xMidYMid meet">{"".join(osad)}</svg>')


def metr(mudelid, kirjeldus, w=560, h=220):
    """METR: iga mudel on punkt, y logaritmiline (minutid), x ilmumise kuupäev. Viimane punkt on fookus."""
    p = lambda s: datetime.date.fromisoformat(s)  # noqa: E731
    x0, x1 = p(mudelid[0]["ilmus"]), p(mudelid[-1]["ilmus"])
    lo, hi = math.log10(1), math.log10(max(m["min"] for m in mudelid) * 1.6)
    ml, mr, mt, mb = 70, 12, 14, 26
    X = lambda d: ml + (d - x0).days / max(1, (x1 - x0).days) * (w - ml - mr)  # noqa: E731
    Y = lambda m: mt + (1 - (math.log10(m) - lo) / (hi - lo)) * (h - mt - mb)  # noqa: E731
    osad = []
    for m, silt in ((1, "1 min"), (10, "10 min"), (60, "1 tund"), (600, "10 tundi"), (6000, "100 tundi")):
        if math.log10(m) <= hi:
            osad.append(f'<line class="v" x1="{ml}" x2="{w - mr}" y1="{Y(m):.1f}" y2="{Y(m):.1f}"/>'
                        f'<text class="xt" x="{ml - 6}" y="{Y(m) + 4:.1f}" text-anchor="end">{silt}</text>')
    for y in range(x0.year, x1.year + 1):
        d = max(x0, datetime.date(y, 1, 1))
        osad.append(f'<text class="xt" x="{X(d):.1f}" y="{h - 8}" text-anchor="{"start" if d == x0 else "middle"}">{y}</text>')
    for i, m in enumerate(mudelid):
        f = i == len(mudelid) - 1
        osad.append(f'<circle class="{"p f" if f else "p"}" cx="{X(p(m["ilmus"])):.1f}" cy="{Y(m["min"]):.1f}" r="{4 if f else 3}"/>')
    v = mudelid[-1]
    osad.append(f'<text class="vt" x="{X(p(v["ilmus"])) - 8:.1f}" y="{Y(v["min"]) + 4:.1f}" text-anchor="end">{e(v["nimi"])}</text>')
    return (f'<svg class="v2-joon" viewBox="0 0 {w} {h}" role="img" aria-label="{e(kirjeldus)}" '
            f'preserveAspectRatio="xMidYMid meet">{"".join(osad)}</svg>')
