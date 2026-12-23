#!/usr/bin/env bash
# Viib saidi igapäevaste kogumiste hetkeseisu (uudised, väited, koondajad, AI-kuulutused, hanked, publikatsioonid)
# main harusse, et Vercel ehitaks saidi uuesti. Kadri otsus 8.11.2026: igapäevane töö push'ib ise.
#
#   bash tehisaru-seire/sait/sisu_maini.sh [PROJEKTI_KAUST] [--ilma-pushita]
#
# Käivita PUHTAS koopias (nt git worktree origin/main peal), mitte töökaustas, kus on pooleli muudatusi.
# Commit'i tuleb ainult kaust tehisaru-seire/sait/sisu/. Enne commit'i: sait ehitub, testid ja turvakontroll läbivad.
# Kui midagi kukub, commit'i ega push'i ei tule ja skript lõpetab veakoodiga.
# Kui keegi teine jõuab samal ajal main'i ette, algab kogu ring uue main'i pealt otsast (kuni 3 korda):
# sait ehitatakse ja testid jooksutatakse uuesti. Main'i ajalugu ei kirjutata kunagi üle.
set -euo pipefail
PROJ="${1:-${PROJEKTI_KAUST:-/mnt/project-files}}"
PUSH=1
[ "${2:-}" = "--ilma-pushita" ] && PUSH=0
cd "$(git rev-parse --show-toplevel)"
if [ -n "$(git status --porcelain)" ]; then echo "VIGA: koopias on pooleli muudatusi" >&2; exit 1; fi
KATSEID=3
for katse in $(seq 1 "$KATSEID"); do
  git fetch -q origin main
  git checkout -q --detach origin/main
  alus="$(git rev-parse HEAD)"
  python3 tehisaru-seire/sait/vota_kaasa.py "$PROJ"
  ( cd tehisaru-seire; python3 sait/ehita.py > /dev/null; python3 -m pytest -q -p no:cacheprovider )
  git add tehisaru-seire/sait/sisu
  if git diff --cached --quiet; then echo "SISU muutusi pole"; exit 0; fi
  python3 turvakontroll/kontrolli.py
  muud="$(git status --porcelain | grep -v '^M  tehisaru-seire/sait/sisu/' | grep -v '^A  tehisaru-seire/sait/sisu/' || true)"
  if [ -n "$muud" ]; then echo "VIGA: muutus ka midagi peale sait/sisu:" >&2; echo "$muud" >&2; exit 1; fi
  git -c user.name="seire-igapaevane" -c user.email="seire-igapaevane@users.noreply.github.com" \
      commit -q -m "Andmed: uudised, hanked ja publikatsioonid $(date -u +%F)"
  git diff --stat HEAD~1 HEAD | tail -1
  if [ "$PUSH" = 0 ]; then echo "SISU commit tehtud, push jäi vahele"; exit 0; fi
  if git push -q origin HEAD:main; then echo "SISU main harus: $(git rev-parse --short HEAD)"; exit 0; fi
  git fetch -q origin main
  if [ "$(git rev-parse origin/main)" = "$alus" ]; then echo "VIGA: push kukkus, aga main ei ole muutunud" >&2; exit 1; fi
  echo "Main muutus vahepeal (katse $katse/$KATSEID)" >&2
done
echo "VIGA: main muutus $KATSEID korda järjest, andmed jäid saatmata" >&2
exit 1
