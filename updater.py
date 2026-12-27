# -*- coding: utf-8 -*-
"""Auto-update integrado: detecta el formato, descarga, verifica e instala.

Lógica pura (sin Flask) para poder probarla sin red ni tocar el disco real:

* **Detección del formato** (`detect_install_kind`): `flatpak` (sandbox),
  `appimage` (`$APPIMAGE`), `windows` (`.exe` congelado) o `dev` (código).
* **Selección del asset** (`pick_asset`): nombre exacto `CatFlip-<ver>-…`
  de la release; nunca se acepta una URL que no sea HTTPS.
* **Verificación** (`expected_sha256`): SHA-256 del asset desde el campo
  `digest` de la API de GitHub o, si falta, desde el `SHA256SUMS.<formato>`
  publicado en la misma release. Sin hash conocido no se instala nada.
* **Instalación** (`apply_update`):
  - AppImage: descarga al mismo directorio, verifica, `chmod +x` y
    `os.replace` atómico sobre el AppImage en uso.
  - Windows `.exe`: descarga a `%LOCALAPPDATA%\\CatFlip\\updates`, verifica
    y deja un `.cmd` que espera a que termine el proceso, reemplaza el
    ejecutable y relanza la nueva versión.
  - Flatpak: **nunca se auto-reemplaza**. Dentro del sandbox la app no
    puede escribir en /app y un `flatpak install` desde dentro no es el
    camino: se devuelve el comando para que el usuario actualice desde
    fuera (`flatpak update io.github.lpardo303.CatFlip`) o el enlace a la
    release. Esto mantiene intacto el empaquetado (`--share=network`).
  - `dev`: no se actualiza sola; se enlaza a la release.
"""
import hashlib
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

FLATPAK_APP_ID = "io.github.lpardo303.CatFlip"
# Tope de descarga: holgado sobre el AppImage actual (~115 MiB) y el .exe
# (~70 MiB), pero corta un asset corrupto o inesperado.
MAX_UPDATE_BYTES = 512 * 1024 * 1024
CHUNK = 64 * 1024
SUMS_ASSET = {
    "appimage": "SHA256SUMS.appimage",
    "windows": "SHA256SUMS.windows",
    "flatpak": "SHA256SUMS.flatpak",
}


class UpdateError(Exception):
    """Error de actualización con mensaje para el usuario y estado HTTP."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


# ── Detección del formato ───────────────────────────────────────────────
def _exe_parece_appimage(exe_path):
    """True si el ejecutable vive en el AppDir de un AppImage.

    Cubre el AppImage montado (`/tmp/.mount_…/usr/bin/CatFlip/CatFlip`, con
    `$APPIMAGE`) y el extraído (`squashfs-root/usr/bin/CatFlip/CatFlip`,
    como lo lanza el smoke en CI y en `--appimage-extract-and-run`), donde
    el runtime no exporta `$APPIMAGE`. El onedir suelto de `dist/CatFlip`
    o el binario del Flatpak no tienen ese sufijo.
    """
    return "/usr/bin/catflip/" in (exe_path or "").replace("\\", "/").lower()


def detect_install_kind(environ=None, platform_name=None, exists=None, frozen=None,
                        exe_path=None):
    """Formato de esta instalación: flatpak | appimage | windows | dev."""
    env = os.environ if environ is None else environ
    sysname = sys.platform if platform_name is None else platform_name
    exists = os.path.exists if exists is None else exists
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    exe_path = getattr(sys, "executable", "") if exe_path is None else exe_path
    # El sandbox del Flatpak crea /.flatpak-info y exporta FLATPAK_ID; se
    # comprueba ANTES que $APPIMAGE (no debería coexistir, pero manda el
    # sandbox: dentro de Flatpak nunca se reemplaza nada).
    if env.get("FLATPAK_ID") == FLATPAK_APP_ID or exists("/.flatpak-info"):
        return "flatpak"
    # Solo un binario congelado dentro de un AppImage es AppImage: en
    # desarrollo `$APPIMAGE` puede venir heredado de otro AppImage (p. ej.
    # lanzar la app desde un editor empaquetado así) y no somos ese paquete.
    if frozen and (env.get("APPIMAGE") or _exe_parece_appimage(exe_path)):
        return "appimage"
    if sysname.startswith("win") and frozen:
        return "windows"
    return "dev"


def can_self_update(kind):
    """Solo AppImage y el .exe congelado pueden reemplazarse solos."""
    return kind in ("appimage", "windows")


def update_hint(kind):
    """Texto de ayuda para formatos sin auto-actualización (None si la hay)."""
    if kind == "flatpak":
        return (
            "Flatpak no se actualiza desde dentro de la app: actualiza desde "
            f"fuera con «flatpak update {FLATPAK_APP_ID}» o instala el bundle "
            "nuevo."
        )
    if kind == "dev":
        return "Estás ejecutando Cat_flip desde el código; actualiza con git pull."
    return None


# ── Selección del asset y verificación ──────────────────────────────────
def _version_from_tag(tag):
    """«v1.6.3» → «1.6.3»; un tag no numérico → None."""
    if not isinstance(tag, str):
        return None
    m = re.match(r"^v?(\d+(?:\.\d+)*)", tag.strip())
    return m.group(1) if m else None


def asset_name(kind, tag):
    """Nombre exacto del asset publicado para ese formato y versión."""
    version = _version_from_tag(tag)
    if not version:
        return None
    if kind == "appimage":
        return f"CatFlip-{version}-x86_64.AppImage"
    if kind == "windows":
        return f"CatFlip-{version}-x64.exe"
    if kind == "flatpak":
        return f"CatFlip-{version}.flatpak"
    return None


def pick_asset(release, kind):
    """Asset de la release para este formato, o None si no está publicado."""
    if not isinstance(release, dict):
        return None
    name = asset_name(kind, release.get("tag_name"))
    if not name:
        return None
    assets = release.get("assets")
    if not isinstance(assets, list):
        return None
    for asset in assets:
        if not isinstance(asset, dict) or asset.get("name") != name:
            continue
        url = asset.get("browser_download_url")
        if isinstance(url, str) and url.startswith("https://"):
            return {
                "name": name,
                "url": url,
                "size": asset.get("size"),
                "digest": asset.get("digest"),
            }
    return None


def _default_open_url(url, timeout=20):
    """Abre una URL HTTPS (rechaza cualquier otro esquema)."""
    if not isinstance(url, str) or not url.startswith("https://"):
        raise UpdateError("URL de actualización no permitida: solo HTTPS.", 502)
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "CatFlip-Updater",
            "Accept": "application/octet-stream, text/plain, */*",
        },
    )
    return urllib.request.urlopen(req, timeout=timeout)


def _read_text(url, open_url=None, limit=1024 * 1024):
    """Lee un fichero pequeño de la release (el SHA256SUMS) como texto."""
    opener = _default_open_url if open_url is None else open_url
    try:
        with opener(url) as resp:
            data = resp.read(limit + 1)
    except UpdateError:
        raise
    except Exception as exc:  # noqa: BLE001 — cualquier fallo de red es error de update
        raise UpdateError(f"No se pudo leer {url}: {exc}", 502)
    if len(data) > limit:
        raise UpdateError("El fichero de sumas de la release es demasiado grande.", 502)
    return data.decode("utf-8", errors="replace")


def expected_sha256(release, asset, kind, open_url=None):
    """SHA-256 esperado del asset (digest de la API o SHA256SUMS.<formato>)."""
    digest = asset.get("digest") if isinstance(asset, dict) else None
    m = re.match(r"^sha256:([0-9a-fA-F]{64})$", digest.strip()) if isinstance(digest, str) else None
    if m:
        return m.group(1).lower()
    assets = release.get("assets") if isinstance(release, dict) else None
    sums_name = SUMS_ASSET.get(kind)
    if not sums_name or not isinstance(assets, list):
        return None
    sums = next(
        (
            a
            for a in assets
            if isinstance(a, dict) and a.get("name") == sums_name
        ),
        None,
    )
    url = sums.get("browser_download_url") if sums else None
    if not isinstance(url, str) or not url.startswith("https://"):
        return None
    for line in _read_text(url, open_url=open_url).splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        candidate, name = parts[0], parts[1].lstrip("*")
        if name == asset.get("name") and re.fullmatch(r"[0-9a-fA-F]{64}", candidate):
            return candidate.lower()
    return None


def _download(asset, dest, digest, open_url=None, on_progress=None):
    """Descarga `asset` en `dest`, verifica SHA-256 y devuelve el tamaño."""
    opener = _default_open_url if open_url is None else open_url
    hasher = hashlib.sha256()
    total = 0
    try:
        with opener(asset["url"]) as resp, open(dest, "wb") as fh:
            while True:
                chunk = resp.read(CHUNK)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_UPDATE_BYTES:
                    raise UpdateError("El paquete de actualización supera el tamaño máximo.", 502)
                hasher.update(chunk)
                fh.write(chunk)
                if on_progress:
                    on_progress(total)
    except UpdateError:
        _remove(dest)
        raise
    except Exception as exc:  # noqa: BLE001 — red, disco, timeout…
        _remove(dest)
        raise UpdateError(f"No se pudo descargar la actualización: {exc}", 502)
    if hasher.hexdigest() != digest:
        _remove(dest)
        raise UpdateError(
            "El paquete descargado no coincide con el SHA-256 publicado; "
            "actualización cancelada.",
            502,
        )
    return total


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


# ── Instalación por formato ─────────────────────────────────────────────
def _apply_appimage(asset, digest, environ, open_url=None, on_progress=None):
    target = environ.get("APPIMAGE")
    if not target or not os.path.isfile(target):
        raise UpdateError("No se encontró el AppImage en ejecución ($APPIMAGE).", 409)
    target = os.path.abspath(target)
    directory = os.path.dirname(target)
    if not os.access(directory, os.W_OK):
        raise UpdateError(
            f"La carpeta del AppImage no es escribible ({directory}). "
            "Mueve el AppImage a tu carpeta personal o actualiza a mano.",
            409,
        )
    tmp = os.path.join(directory, f".{asset['name']}.descarga")
    size = _download(asset, tmp, digest, open_url=open_url, on_progress=on_progress)
    try:
        os.chmod(tmp, 0o755)
        os.replace(tmp, target)
    except OSError as exc:
        _remove(tmp)
        raise UpdateError(f"No se pudo reemplazar el AppImage: {exc}", 500)
    return {
        "ok": True,
        "installed": True,
        "restart_required": True,
        "version": _version_from_tag(asset["name"].split("-")[1]) or "",
        "path": target,
        "bytes": size,
        "message": (
            "AppImage actualizado. Cierra y vuelve a abrir Cat_flip para usar "
            "la nueva versión."
        ),
    }


def windows_updater_script(new_exe, target_exe, pid):
    """Contenido del .cmd que espera al proceso, reemplaza y relanza.

    Se usa `tasklist` + `find` (comandos de serie de Windows) y no se
    interpola nada del usuario: solo rutas entrecomilladas y un PID entero.
    """
    def _q(path):
        return '"' + str(path).replace('"', "") + '"'

    return (
        "@echo off\r\n"
        "setlocal\r\n"
        ":wait\r\n"
        f'tasklist /FI "PID eq {int(pid)}" 2>nul | find /I "{int(pid)}" >nul\r\n'
        "if not errorlevel 1 (\r\n"
        "  timeout /t 1 /nobreak >nul\r\n"
        "  goto wait\r\n"
        ")\r\n"
        f"copy /Y {_q(new_exe)} {_q(target_exe)} >nul\r\n"
        "if errorlevel 1 exit /b 1\r\n"
        f'start "" {_q(target_exe)}\r\n'
        'del "%~f0"\r\n'
    )


def _apply_windows(asset, digest, environ, open_url=None, on_progress=None,
                   exe_path=None, pid=None):
    target = exe_path or getattr(sys, "executable", "")
    if not target or not os.path.isfile(target):
        raise UpdateError("No se encontró el ejecutable en uso.", 409)
    base = environ.get("LOCALAPPDATA") or environ.get("TEMP") or os.path.expanduser("~")
    updates_dir = os.path.join(base, "CatFlip", "updates")
    try:
        os.makedirs(updates_dir, exist_ok=True)
    except OSError as exc:
        raise UpdateError(f"No se pudo crear la carpeta de actualizaciones: {exc}", 500)
    new_exe = os.path.join(updates_dir, asset["name"])
    size = _download(asset, new_exe, digest, open_url=open_url, on_progress=on_progress)
    script = os.path.join(updates_dir, "aplicar_actualizacion.cmd")
    contenido = windows_updater_script(new_exe, target, os.getpid() if pid is None else pid)
    try:
        with open(script, "w", encoding="utf-8", newline="") as fh:
            fh.write(contenido)
    except OSError as exc:
        raise UpdateError(f"No se pudo preparar el actualizador: {exc}", 500)
    try:
        flags = 0
        if sys.platform.startswith("win"):
            flags = (
                getattr(subprocess, "CREATE_NO_WINDOW", 0)
                | getattr(subprocess, "DETACHED_PROCESS", 0)
                | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            )
        subprocess.Popen(["cmd", "/c", script], creationflags=flags, close_fds=True)
    except OSError as exc:
        raise UpdateError(f"No se pudo lanzar el actualizador: {exc}", 500)
    return {
        "ok": True,
        "installed": True,
        "restart_required": True,
        "version": _version_from_tag(asset["name"].split("-")[1]) or "",
        "path": target,
        "bytes": size,
        "message": (
            "Actualización descargada. Cierra Cat_flip: el actualizador "
            "reemplazará el ejecutable y abrirá la nueva versión."
        ),
    }


def apply_update(release, kind, environ=None, open_url=None, on_progress=None,
                 exe_path=None, pid=None):
    """Descarga, verifica e instala la release para el formato detectado."""
    env = os.environ if environ is None else environ
    if kind == "flatpak":
        raise UpdateError(update_hint("flatpak"), 409)
    if not can_self_update(kind):
        raise UpdateError(update_hint(kind) or "Este formato no se actualiza solo.", 409)
    asset = pick_asset(release, kind)
    if not asset:
        raise UpdateError(
            "La última release no publica el paquete para este formato.", 404
        )
    digest = expected_sha256(release, asset, kind, open_url=open_url)
    if not digest:
        raise UpdateError(
            "La release no publica un SHA-256 para el paquete; no se instala.",
            502,
        )
    if kind == "appimage":
        return _apply_appimage(asset, digest, env, open_url=open_url, on_progress=on_progress)
    return _apply_windows(
        asset,
        digest,
        env,
        open_url=open_url,
        on_progress=on_progress,
        exe_path=exe_path,
        pid=pid,
    )
