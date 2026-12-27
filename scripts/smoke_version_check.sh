#!/usr/bin/env bash
# Backoff de /version/check compartido por los tres smokes de
# packaging.yml (AppImage, .exe y Flatpak): el mismo bloque estaba
# triplicado en el workflow.
#
# Uso:
#   scripts/smoke_version_check.sh [--una-llamada] <url> [log_del_app] [versión] [formato]
#
#   --una-llamada     UNA sola petición, sin reintentos ni backoff. Lo usan los
#                     jobs de PR (ver más abajo).
#   url               p. ej. http://127.0.0.1:5050/version/check
#   log_del_app       log del binario arrancado; se vuelca si el check falla
#   versión           si se pasa, `current` debe coincidir: fallo duro SIN
#                     reintentar (reintentar solo vuelve a consultar a
#                     GitHub, la versión ya la sabe el propio bundle). Si se
#                     omite, solo se exige checked:true.
#   formato           si se pasa (appimage|flatpak|windows), exige que
#                     /version/check informe ese `install_kind` y que
#                     `can_self_update` sea true solo en appimage/windows:
#                     detecta un updater.py ausente del bundle o una
#                     detección de Flatpak rota.
#
# Sale con 0 si el check pasa y con 1 si no (imprimiendo ::error::, que la
# CI interpreta como anotación de error).
#
# ── Modo --una-llamada (PRs) ─────────────────────────────────────────
# El backoff de abajo existe para no fallar por un rate limit pasajero, pero
# cuesta hasta 305 s por intento: en cada PR no cabe. Una sola llamada sí
# detecta la regresión que importa —el bundle sin CAs, que no puede hablar
# HTTPS con api.github.com— si se distingue de «GitHub nos está limitando».
# El endpoint /version/check solo devuelve checked true/false, así que ante
# checked:false se consulta https://api.github.com/rate_limit (NO consume
# cuota):
#   cuota agotada          → aviso (::warning::) y se omite: no es el bundle
#   runner sin acceso      → aviso y se omite: tampoco es el bundle
#   cuota y acceso OK      → fallo duro: este bundle no llega a GitHub
# `SMOKE_RATE_URL` solo existe para probar esa atribución en local.
#
# Por qué backoff y no «3 × sleep 3» (lo que reventó el job de Windows en
# el PR #46 con tres checked:false en 9 s):
#   1. El servidor cachea el fallo de GitHub 300 s (_RELEASE_TTL_ERR de
#      app.py): una espera menor que ese TTL solo relee la caché y NO vuelve
#      a consultar a api.github.com — los reintentos serían el mismo fallo.
#      Por eso la espera arranca en 305 s (TTL + margen).
#   2. La ventana del rate limit anónimo (60/h por IP del runner) puede
#      durar más que ese TTL: si /rate_limit la reporta agotada
#      (remaining=0), la espera se estira hasta su reset (+15 s) sin pasar
#      de SMOKE_MAX_WAIT. /rate_limit NO consume cuota.
# La espera crece ~10 % por intento (305 → 335 → 366). SMOKE_BASE_DELAY y
# SMOKE_MAX_WAIT solo existen para probar este script en local con esperas
# cortas.
#
# Compatible con Git Bash (job de Windows): solo curl/grep/date/head/sleep
# — grep y NO python sobre /tmp, porque en Windows /tmp no es la ruta que
# ve un Python nativo.
set -uo pipefail

MODO="backoff"
if [ "${1:-}" = "--una-llamada" ]; then
  MODO="una"
  shift
fi

URL="${1:?Uso: scripts/smoke_version_check.sh [--una-llamada] <url> [log_del_app] [versión]}"
APPLOG="${2:-}"
# El servidor local exige el token por arranque; smoke_package.sh lo fija en
# CATFLIP_TOKEN para el bundle y para este script.
AUTH_HEADER="X-Catflip-Token: ${CATFLIP_TOKEN:-}"
EXPECT="${3:-}"
FORMATO="${4:-}"
RATE_URL="${SMOKE_RATE_URL:-https://api.github.com/rate_limit}"

# Formato esperado en /version/check (auto-update). Ver cabecera.
comprobar_formato() {
  [ -n "$FORMATO" ] || return 0
  if ! grep -Eq "\"install_kind\"[[:space:]]*:[[:space:]]*\"$FORMATO\"" /tmp/version.json 2>/dev/null; then
    echo "::error::$URL no informa install_kind=$FORMATO — falta updater.py en el bundle o la detección de formato está rota"
    if [ -n "$APPLOG" ]; then cat "$APPLOG" 2>/dev/null || true; fi
    return 1
  fi
  if [ "$FORMATO" = "flatpak" ]; then
    if ! grep -Eq '"can_self_update"[[:space:]]*:[[:space:]]*false' /tmp/version.json 2>/dev/null; then
      echo "::error::$URL con install_kind=flatpak debe dar can_self_update=false (el Flatpak no se auto-reemplaza)"
      return 1
    fi
  else
    if ! grep -Eq '"can_self_update"[[:space:]]*:[[:space:]]*true' /tmp/version.json 2>/dev/null; then
      echo "::error::$URL con install_kind=$FORMATO debe dar can_self_update=true"
      return 1
    fi
  fi
  return 0
}

# ¿Por qué este bundle no ve GitHub? Ver la cabecera.
atribuir_fallo() {
  local rl remain
  rl="$(curl -s --max-time 10 "$RATE_URL" || true)"
  remain="$(grep -oE '"remaining"[[:space:]]*:[[:space:]]*[0-9]+' <<< "$rl" \
    | head -1 | grep -oE '[0-9]+$' || true)"
  if [ -z "$remain" ]; then
    echo "::warning::checked:false y el runner tampoco pudo consultar $RATE_URL:" \
      "sin acceso a api.github.com desde el runner, no se puede atribuir al bundle"
    return 0
  fi
  if [ "$remain" = 0 ]; then
    echo "::warning::checked:false por rate limit agotado (remaining=0):" \
      "no se puede atribuir al bundle (la CI lo comprobará en el tag)"
    return 0
  fi
  echo "::error::$URL da checked:false pero el runner SÍ tiene cuota" \
    "(remaining=$remain): este bundle no llega a api.github.com — sin" \
    "almacén de CAs, la regresión de 1.4.0 → 1.4.1"
  if [ -n "$APPLOG" ]; then cat "$APPLOG" 2>/dev/null || true; fi
  return 1
}

if [ "$MODO" = "una" ]; then
  rm -f /tmp/version.json
  curl -sf -H "$AUTH_HEADER" -o /tmp/version.json "$URL" || true
  cat /tmp/version.json 2>/dev/null || true
  echo
  if ! grep -Eq '"checked"[[:space:]]*:[[:space:]]*true' /tmp/version.json 2>/dev/null; then
    if atribuir_fallo; then
      exit 0
    fi
    exit 1
  fi
  if [ -n "$EXPECT" ] && \
    ! grep -Eq "\"current\"[[:space:]]*:[[:space:]]*\"$EXPECT\"" /tmp/version.json 2>/dev/null; then
    echo "::error::$URL da current ≠ $EXPECT — el package.json EMPAQUETADO no es el de la release"
    if [ -n "$APPLOG" ]; then cat "$APPLOG" 2>/dev/null || true; fi
    exit 1
  fi
  comprobar_formato || exit 1
  echo "✓ /version/check checked:true${EXPECT:+ con current=$EXPECT}${FORMATO:+ · install_kind=$FORMATO} (una sola llamada)"
  exit 0
fi

BASE="${SMOKE_BASE_DELAY:-305}"
CAP="${SMOKE_MAX_WAIT:-600}"
OK=0

for i in 1 2 3 4; do
  rm -f /tmp/version.json
  curl -sf -H "$AUTH_HEADER" -o /tmp/version.json "$URL" || true
  cat /tmp/version.json 2>/dev/null || true
  echo
  if grep -Eq '"checked"[[:space:]]*:[[:space:]]*true' /tmp/version.json 2>/dev/null; then
    if [ -n "$EXPECT" ] && \
       ! grep -Eq "\"current\"[[:space:]]*:[[:space:]]*\"$EXPECT\"" /tmp/version.json 2>/dev/null; then
      echo "::error::$URL da current ≠ $EXPECT — el package.json EMPAQUETADO no es el de la release"
      if [ -n "$APPLOG" ]; then cat "$APPLOG" 2>/dev/null || true; fi
      exit 1
    fi
    OK=1
    break
  fi
  if [ "$i" = 4 ]; then break; fi
  WAIT=$(( BASE + (i - 1) * BASE / 10 ))
  # pipefail: sin coincidencia grep sale 1, por eso cada extracción de las
  # cabeceras va con || true dentro del $().
  RL="$(curl -s --max-time 10 https://api.github.com/rate_limit || true)"
  REMAIN="$(grep -oE '"remaining"[[:space:]]*:[[:space:]]*[0-9]+' <<< "$RL" | head -1 | grep -oE '[0-9]+$' || true)"
  RESET="$(grep -oE '"reset"[[:space:]]*:[[:space:]]*[0-9]+' <<< "$RL" | head -1 | grep -oE '[0-9]+$' || true)"
  if [ "$REMAIN" = 0 ] && [ -n "$RESET" ]; then
    TILLRESET=$(( RESET - $(date +%s) + 15 ))
    if [ "$TILLRESET" -gt "$WAIT" ] && [ "$TILLRESET" -le "$CAP" ]; then
      WAIT=$TILLRESET
    fi
  fi
  echo "→ reintento $i/3 tras ${WAIT}s (rate limit remaining=${REMAIN:-desconocido})"
  sleep "$WAIT"
done

if [ "$OK" != 1 ]; then
  echo "::error::$URL sigue en checked:false tras 4 intentos con backoff — rate limit sostenido de api.github.com, sin CAs en el bundle o sin red en el sandbox"
  if [ -n "$APPLOG" ]; then cat "$APPLOG" 2>/dev/null || true; fi
  exit 1
fi
comprobar_formato || exit 1
exit 0