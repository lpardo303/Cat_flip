#!/usr/bin/env bash
# Descarga los assets de una release por la API de GitHub, incluidos los
# borradores. `gh release download <tag>` resuelve el tag con
# GET /releases/tags/{tag}, que devuelve 404 para un borrador: en el tag v1.6.2
# falló con «release not found» en los dos jobs de verificación. Listar las
# releases y bajar cada asset por su id sí funciona con borradores y publicadas.
#
# El filtrado se hace en Python y no en `--jq` de gh: gojq rechazó el patrón
# `\.exe$` dentro de una cadena jq («invalid escape sequence»).
#
# Uso:
#   scripts/descargar_assets_release.sh <tag> <directorio> [patron-regex]
#
# Necesita GH_TOKEN y GITHUB_REPOSITORY en el entorno (los pone Actions).
set -euo pipefail

if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then
  echo "Uso: $0 <tag> <directorio> [patron-regex]" >&2
  exit 2
fi

TAG="$1"
DESTINO="$2"
PATRON="${3:-.}"

mkdir -p "$DESTINO"

# [id, nombre] de cada asset de la release cuyo nombre case con el patrón.
LISTA="$(
  gh api "repos/${GITHUB_REPOSITORY}/releases?per_page=100" |
    TAG="$TAG" PATRON="$PATRON" python3 -c '
import json, os, re, sys

tag = os.environ["TAG"]
patron = re.compile(os.environ["PATRON"])
for release in json.load(sys.stdin):
    if release.get("tag_name") != tag:
        continue
    for asset in release.get("assets", []):
        if patron.search(asset["name"]):
            print(asset["id"], asset["name"])
'
)"

if [ -z "$LISTA" ]; then
  echo "::error::No hay assets para el tag ${TAG} que casen con '${PATRON}'" >&2
  exit 1
fi

while read -r id nombre; do
  [ -z "$id" ] && continue
  gh api -H "Accept: application/octet-stream" \
    "repos/${GITHUB_REPOSITORY}/releases/assets/${id}" > "${DESTINO}/${nombre}"
done <<< "$LISTA"

echo "→ ${TAG}: $(find "${DESTINO}" -maxdepth 1 -type f | wc -l) assets descargados en ${DESTINO}"
