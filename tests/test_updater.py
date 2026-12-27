# -*- coding: utf-8 -*-
"""Tests del auto-update (`updater.py` + `POST /update/install`).

Propiedades que se defienden:

1. **Flatpak nunca se auto-reemplaza**: `detect_install_kind` lo detecta
   antes que nada y `apply_update` responde con el comando de fuera. El
   sandbox no necesita permisos nuevos.
2. **Nada se instala sin SHA-256 publicado**: digest de la API o
   `SHA256SUMS.<formato>`; una descarga que no coincide no toca el original.
3. **Un AppImage en desarrollo no cuenta como AppImage**: `$APPIMAGE`
   heredado sin binario congelado → `dev`.
4. **Todo error es JSON con estado**, sin dejar temporales.
5. **Ningún test toca la red ni lanza procesos reales.**
"""
import hashlib
import io
import json
import os

import pytest

import app as app_module
import updater

TAG = "v99.0.0"
APPIMAGE_BYTES = b"soy-el-appimage-nuevo"


# ── Utilidades ──────────────────────────────────────────────────────────
class FakeResp:
    def __init__(self, data, chunk=None):
        self._buf = io.BytesIO(data)
        self._chunk = chunk

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self, n=-1):
        return self._buf.read(self._chunk if self._chunk else n)


def fake_release(kind="appimage", digest=None, sums=None, include_asset=True):
    """Release con forma real (assets de GitHub) para el formato pedido."""
    version = TAG.lstrip("v")
    if kind == "appimage":
        name, url = f"CatFlip-{version}-x86_64.AppImage", "https://example.test/a.AppImage"
    elif kind == "windows":
        name, url = f"CatFlip-{version}-x64.exe", "https://example.test/CatFlip.exe"
    else:
        name, url = f"CatFlip-{version}.flatpak", "https://example.test/CatFlip.flatpak"
    assets = []
    if include_asset:
        asset = {"name": name, "browser_download_url": url, "size": 123}
        if digest:
            asset["digest"] = digest
        assets.append(asset)
    if sums is not None:
        sums_name = updater.SUMS_ASSET[kind]
        assets.append({
            "name": sums_name,
            "browser_download_url": f"https://example.test/{sums_name}",
            "size": len(sums),
        })
    return {
        "tag_name": TAG,
        "html_url": "https://github.com/lpardo303/Cat_flip/releases/tag/v99.0.0",
        "published_at": "2026-12-27T00:00:00Z",
        "assets": assets,
    }


def fresh_version_cache(monkeypatch, release):
    monkeypatch.setattr(
        app_module, "_RELEASE_CACHE", {"at": 0.0, "release": None, "failed": False}
    )
    monkeypatch.setattr(app_module, "_fetch_release", lambda repo: release)


# ── Detección del formato ───────────────────────────────────────────────
def test_detecta_flatpak_por_flatpak_info():
    kind = updater.detect_install_kind(
        environ={}, platform_name="linux", frozen=True,
        exists=lambda p: p == "/.flatpak-info",
    )
    assert kind == "flatpak"


def test_detecta_flatpak_por_flatpak_id_y_manda_sobre_appimage():
    kind = updater.detect_install_kind(
        environ={"FLATPAK_ID": updater.FLATPAK_APP_ID, "APPIMAGE": "/x.AppImage"},
        platform_name="linux", frozen=True, exists=lambda p: False,
    )
    assert kind == "flatpak"


def test_detecta_appimage_solo_si_esta_congelado():
    assert updater.detect_install_kind(
        environ={"APPIMAGE": "/home/u/CatFlip.AppImage"}, platform_name="linux",
        frozen=True, exists=lambda p: False, exe_path="/tmp/.mount_x/usr/bin/CatFlip/CatFlip",
    ) == "appimage"
    # Regresión: $APPIMAGE heredado de otro AppImage en desarrollo → dev.
    assert updater.detect_install_kind(
        environ={"APPIMAGE": "/home/u/freebuff.appimage"}, platform_name="linux",
        frozen=False, exists=lambda p: False, exe_path="/home/u/Cat_flip/.venv/bin/python",
    ) == "dev"


def test_detecta_appimage_extraido_sin_appimage():
    """El smoke de CI lanza AppRun extraído, sin $APPIMAGE exportado."""
    assert updater.detect_install_kind(
        environ={}, platform_name="linux", frozen=True, exists=lambda p: False,
        exe_path="/tmp/scratch/squashfs-root/usr/bin/CatFlip/CatFlip",
    ) == "appimage"
    # El onedir suelto de dist/CatFlip no es un AppImage
    assert updater.detect_install_kind(
        environ={}, platform_name="linux", frozen=True, exists=lambda p: False,
        exe_path="/repo/dist/CatFlip/CatFlip",
    ) == "dev"


def test_detecta_windows_congelado():
    assert updater.detect_install_kind(
        environ={}, platform_name="win32", frozen=True, exists=lambda p: False,
    ) == "windows"
    assert updater.detect_install_kind(
        environ={}, platform_name="win32", frozen=False, exists=lambda p: False,
    ) == "dev"


def test_solo_appimage_y_windows_pueden_actualizarse_solos():
    assert updater.can_self_update("appimage") is True
    assert updater.can_self_update("windows") is True
    assert updater.can_self_update("flatpak") is False
    assert updater.can_self_update("dev") is False


def test_hint_de_flatpak_y_dev():
    assert "flatpak update io.github.lpardo303.CatFlip" in updater.update_hint("flatpak")
    assert "git pull" in updater.update_hint("dev")
    assert updater.update_hint("appimage") is None
    assert updater.update_hint("windows") is None


# ── Asset y SHA-256 ─────────────────────────────────────────────────────
def test_nombres_de_asset_por_formato():
    assert updater.asset_name("appimage", "v1.6.3") == "CatFlip-1.6.3-x86_64.AppImage"
    assert updater.asset_name("windows", "v1.6.3") == "CatFlip-1.6.3-x64.exe"
    assert updater.asset_name("flatpak", "1.6.3") == "CatFlip-1.6.3.flatpak"
    assert updater.asset_name("dev", "v1.6.3") is None
    assert updater.asset_name("appimage", "nightly") is None
    assert updater.asset_name("appimage", None) is None


def test_pick_asset_elige_el_exacto_y_exige_https():
    rel = fake_release("appimage")
    asset = updater.pick_asset(rel, "appimage")
    assert asset["name"] == "CatFlip-99.0.0-x86_64.AppImage"
    assert updater.pick_asset(rel, "windows") is None
    assert updater.pick_asset(rel, "flatpak") is None
    # URL http (no https) → no se acepta
    rel["assets"][0]["browser_download_url"] = "http://example.test/a.AppImage"
    assert updater.pick_asset(rel, "appimage") is None
    assert updater.pick_asset(None, "appimage") is None
    assert updater.pick_asset({"tag_name": TAG, "assets": "no-lista"}, "appimage") is None


def test_expected_sha256_usa_el_digest_de_la_api():
    digest = hashlib.sha256(APPIMAGE_BYTES).hexdigest()
    rel = fake_release("appimage", digest=f"sha256:{digest}")
    asset = updater.pick_asset(rel, "appimage")
    assert updater.expected_sha256(rel, asset, "appimage") == digest


def test_expected_sha256_cae_al_sha256sums_si_falta_digest():
    digest = hashlib.sha256(APPIMAGE_BYTES).hexdigest()
    sums = (
        f"{'0' * 64}  otro.AppImage\n"
        f"{digest}  *CatFlip-99.0.0-x86_64.AppImage\n"
    )
    rel = fake_release("appimage", sums=sums)
    asset = updater.pick_asset(rel, "appimage")
    calls = []

    def open_url(url):
        calls.append(url)
        return FakeResp(sums.encode("utf-8"))

    assert updater.expected_sha256(rel, asset, "appimage", open_url=open_url) == digest
    assert calls == ["https://example.test/SHA256SUMS.appimage"]


def test_expected_sha256_sin_fuente_devuelve_none():
    rel = fake_release("appimage")  # sin digest ni SHA256SUMS
    asset = updater.pick_asset(rel, "appimage")
    assert updater.expected_sha256(rel, asset, "appimage") is None
    # SHA256SUMS que no menciona el asset → None
    rel2 = fake_release("appimage", sums=f"{'1' * 64}  otro.AppImage\n")
    asset2 = updater.pick_asset(rel2, "appimage")
    assert updater.expected_sha256(
        rel2, asset2, "appimage", open_url=lambda u: FakeResp(b"x")
    ) is None


def test_expected_sha256_suma_malformada_o_error_de_red():
    rel = fake_release("appimage", sums="no-es-una-linea-valida\n")
    asset = updater.pick_asset(rel, "appimage")
    assert updater.expected_sha256(
        rel, asset, "appimage", open_url=lambda u: FakeResp(b"no-es-una-linea-valida\n")
    ) is None

    def boom(url):
        raise OSError("sin red")

    with pytest.raises(updater.UpdateError) as exc:
        updater.expected_sha256(rel, asset, "appimage", open_url=boom)
    assert exc.value.status == 502


# ── Descarga y verificación ─────────────────────────────────────────────
def test_download_verifica_sha256_y_reporta_progreso(tmp_path):
    digest = hashlib.sha256(APPIMAGE_BYTES).hexdigest()
    dest = tmp_path / "paquete"
    progreso = []
    asset = {"name": "a", "url": "https://example.test/a"}
    size = updater._download(
        asset, str(dest), digest,
        open_url=lambda u: FakeResp(APPIMAGE_BYTES, chunk=4),
        on_progress=progreso.append,
    )
    assert size == len(APPIMAGE_BYTES)
    assert dest.read_bytes() == APPIMAGE_BYTES
    assert progreso[-1] == len(APPIMAGE_BYTES)


def test_download_hash_incorrecto_borra_el_temporal(tmp_path):
    dest = tmp_path / "paquete"
    asset = {"name": "a", "url": "https://example.test/a"}
    with pytest.raises(updater.UpdateError) as exc:
        updater._download(
            asset, str(dest), "0" * 64, open_url=lambda u: FakeResp(APPIMAGE_BYTES)
        )
    assert exc.value.status == 502
    assert "SHA-256" in str(exc.value)
    assert not dest.exists()


def test_download_error_de_red_borra_el_temporal(tmp_path):
    dest = tmp_path / "paquete"

    def boom(url):
        raise OSError("timeout")

    with pytest.raises(updater.UpdateError) as exc:
        updater._download({"url": "https://example.test/a"}, str(dest), "0" * 64, open_url=boom)
    assert exc.value.status == 502
    assert not dest.exists()


def test_download_respeta_el_tope_de_tamano(tmp_path, monkeypatch):
    monkeypatch.setattr(updater, "MAX_UPDATE_BYTES", 3)
    dest = tmp_path / "paquete"
    with pytest.raises(updater.UpdateError) as exc:
        updater._download(
            {"url": "https://example.test/a"}, str(dest),
            hashlib.sha256(APPIMAGE_BYTES).hexdigest(),
            open_url=lambda u: FakeResp(APPIMAGE_BYTES),
        )
    assert exc.value.status == 502
    assert not dest.exists()


def test_url_no_https_se_rechaza():
    with pytest.raises(updater.UpdateError):
        updater._default_open_url("http://example.test/a")


# ── Instalación por formato ─────────────────────────────────────────────
def test_apply_update_flatpak_nunca_instala():
    with pytest.raises(updater.UpdateError) as exc:
        updater.apply_update(fake_release("flatpak"), "flatpak", environ={})
    assert exc.value.status == 409
    assert "flatpak update" in str(exc.value)


def test_apply_update_dev_no_instala():
    with pytest.raises(updater.UpdateError) as exc:
        updater.apply_update(fake_release("appimage"), "dev", environ={})
    assert exc.value.status == 409
    assert "git pull" in str(exc.value)


def test_apply_update_sin_asset_publicado():
    with pytest.raises(updater.UpdateError) as exc:
        updater.apply_update(fake_release("appimage", include_asset=False), "appimage", environ={})
    assert exc.value.status == 404


def test_apply_update_sin_sha256_no_instala():
    with pytest.raises(updater.UpdateError) as exc:
        updater.apply_update(fake_release("appimage"), "appimage", environ={})
    assert exc.value.status == 502
    assert "SHA-256" in str(exc.value)


def test_appimage_se_reemplaza_atomico(tmp_path):
    target = tmp_path / "CatFlip-1.6.2-x86_64.AppImage"
    target.write_bytes(b"viejo")
    digest = hashlib.sha256(APPIMAGE_BYTES).hexdigest()
    rel = fake_release("appimage", digest=f"sha256:{digest}")
    res = updater.apply_update(
        rel, "appimage", environ={"APPIMAGE": str(target)},
        open_url=lambda u: FakeResp(APPIMAGE_BYTES),
    )
    assert res["ok"] is True
    assert res["restart_required"] is True
    assert res["version"] == "99.0.0"
    assert target.read_bytes() == APPIMAGE_BYTES
    assert os.access(target, os.X_OK)
    # No quedan temporales de descarga
    assert sorted(p.name for p in tmp_path.iterdir()) == [target.name]


def test_appimage_hash_incorrecto_no_toca_el_original(tmp_path):
    target = tmp_path / "CatFlip.AppImage"
    target.write_bytes(b"viejo")
    rel = fake_release("appimage", digest="sha256:" + "0" * 64)
    with pytest.raises(updater.UpdateError):
        updater.apply_update(
            rel, "appimage", environ={"APPIMAGE": str(target)},
            open_url=lambda u: FakeResp(APPIMAGE_BYTES),
        )
    assert target.read_bytes() == b"viejo"
    assert sorted(p.name for p in tmp_path.iterdir()) == [target.name]


def test_appimage_sin_archivo_o_carpeta_no_escribible(tmp_path, monkeypatch):
    rel = fake_release("appimage", digest="sha256:" + "0" * 64)
    with pytest.raises(updater.UpdateError) as exc:
        updater.apply_update(rel, "appimage", environ={})
    assert exc.value.status == 409
    target = tmp_path / "CatFlip.AppImage"
    target.write_bytes(b"x")
    monkeypatch.setattr(updater.os, "access", lambda p, m: False)
    with pytest.raises(updater.UpdateError) as exc:
        updater.apply_update(rel, "appimage", environ={"APPIMAGE": str(target)})
    assert exc.value.status == 409
    assert "escribible" in str(exc.value)


def test_appimage_fallo_al_reemplazar_limpia_temporal(tmp_path, monkeypatch):
    target = tmp_path / "CatFlip.AppImage"
    target.write_bytes(b"viejo")
    digest = hashlib.sha256(APPIMAGE_BYTES).hexdigest()
    rel = fake_release("appimage", digest=f"sha256:{digest}")

    def boom(src, dst):
        raise OSError("disco lleno")

    monkeypatch.setattr(updater.os, "replace", boom)
    with pytest.raises(updater.UpdateError) as exc:
        updater.apply_update(
            rel, "appimage", environ={"APPIMAGE": str(target)},
            open_url=lambda u: FakeResp(APPIMAGE_BYTES),
        )
    assert exc.value.status == 500
    assert target.read_bytes() == b"viejo"
    assert sorted(p.name for p in tmp_path.iterdir()) == [target.name]


def test_windows_script_espera_al_pid_reemplaza_y_relanza():
    script = updater.windows_updater_script(
        r"C:\Users\u\AppData\Local\CatFlip\updates\CatFlip-99.0.0-x64.exe",
        r"C:\Apps\CatFlip-1.6.2-x64.exe",
        4321,
    )
    assert 'tasklist /FI "PID eq 4321"' in script
    assert 'copy /Y "C:\\Users\\u\\AppData\\Local\\CatFlip\\updates\\CatFlip-99.0.0-x64.exe"' in script
    assert 'start "" "C:\\Apps\\CatFlip-1.6.2-x64.exe"' in script
    assert 'del "%~f0"' in script


def test_windows_descarga_verifica_y_lanza_actualizador(tmp_path, monkeypatch):
    target = tmp_path / "CatFlip-1.6.2-x64.exe"
    target.write_bytes(b"exe-viejo")
    digest = hashlib.sha256(APPIMAGE_BYTES).hexdigest()
    rel = fake_release("windows", digest=f"sha256:{digest}")
    lanzados = []

    class FakePopen:
        def __init__(self, args, **kwargs):
            lanzados.append((args, kwargs))

    monkeypatch.setattr(updater.subprocess, "Popen", FakePopen)
    res = updater.apply_update(
        rel, "windows",
        environ={"LOCALAPPDATA": str(tmp_path)},
        open_url=lambda u: FakeResp(APPIMAGE_BYTES),
        exe_path=str(target), pid=777,
    )
    assert res["ok"] is True
    assert res["restart_required"] is True
    updates = tmp_path / "CatFlip" / "updates"
    nuevo = updates / "CatFlip-99.0.0-x64.exe"
    script = updates / "aplicar_actualizacion.cmd"
    assert nuevo.read_bytes() == APPIMAGE_BYTES
    assert script.exists()
    texto = script.read_text(encoding="utf-8")
    assert str(nuevo) in texto and str(target) in texto and "PID eq 777" in texto
    assert lanzados and lanzados[0][0][:2] == ["cmd", "/c"]
    assert lanzados[0][0][2] == str(script)
    # El original no se toca hasta que el proceso termine (lo hace el .cmd)
    assert target.read_bytes() == b"exe-viejo"


def test_windows_sin_ejecutable_es_error(tmp_path):
    rel = fake_release("windows", digest="sha256:" + "0" * 64)
    with pytest.raises(updater.UpdateError) as exc:
        updater.apply_update(
            rel, "windows", environ={"LOCALAPPDATA": str(tmp_path)},
            exe_path=str(tmp_path / "no-existe.exe"),
        )
    assert exc.value.status == 409


def test_windows_fallo_de_popen_es_error(tmp_path, monkeypatch):
    target = tmp_path / "CatFlip.exe"
    target.write_bytes(b"x")
    digest = hashlib.sha256(APPIMAGE_BYTES).hexdigest()
    rel = fake_release("windows", digest=f"sha256:{digest}")

    def boom(*a, **k):
        raise OSError("no se puede lanzar")

    monkeypatch.setattr(updater.subprocess, "Popen", boom)
    with pytest.raises(updater.UpdateError) as exc:
        updater.apply_update(
            rel, "windows", environ={"LOCALAPPDATA": str(tmp_path)},
            open_url=lambda u: FakeResp(APPIMAGE_BYTES),
            exe_path=str(target),
        )
    assert exc.value.status == 500


# ── Endpoint /update/install ────────────────────────────────────────────
def test_endpoint_sin_actualizacion_disponible(client, monkeypatch):
    fresh_version_cache(monkeypatch, fake_release())  # v99.0.0 > current
    # Simula que la release es la actual: no hay nada que instalar
    monkeypatch.setattr(
        app_module, "_fetch_release",
        lambda repo: {"tag_name": "v" + (app_module.app_version() or "0.0.0"), "assets": []},
    )
    resp = client.post("/update/install", json={})
    assert resp.status_code == 409
    assert "No hay ninguna actualización" in resp.get_json()["error"]


def test_endpoint_flatpak_responde_409_con_ayuda(client, monkeypatch):
    fresh_version_cache(monkeypatch, fake_release("flatpak"))
    monkeypatch.setattr(app_module.updater, "detect_install_kind", lambda: "flatpak")
    resp = client.post("/update/install", json={})
    assert resp.status_code == 409
    assert "flatpak update" in resp.get_json()["error"]


def test_endpoint_instala_appimage(client, monkeypatch):
    fresh_version_cache(monkeypatch, fake_release())
    monkeypatch.setattr(app_module.updater, "detect_install_kind", lambda: "appimage")
    visto = {}

    def apply_update(release, kind):
        visto["kind"] = kind
        visto["latest"] = release["tag_name"]
        return {"ok": True, "installed": True, "restart_required": True,
                "message": "listo", "version": "99.0.0"}

    monkeypatch.setattr(app_module.updater, "apply_update", apply_update)
    resp = client.post("/update/install", json={})
    assert resp.status_code == 200
    assert resp.get_json()["ok"] is True
    assert visto == {"kind": "appimage", "latest": "v99.0.0"}


def test_endpoint_propaga_update_error(client, monkeypatch):
    fresh_version_cache(monkeypatch, fake_release())
    monkeypatch.setattr(app_module.updater, "detect_install_kind", lambda: "appimage")

    def boom(release, kind):
        raise updater.UpdateError("el paquete no coincide", 502)

    monkeypatch.setattr(app_module.updater, "apply_update", boom)
    resp = client.post("/update/install", json={})
    assert resp.status_code == 502
    assert resp.get_json()["error"] == "el paquete no coincide"


def test_endpoint_una_actualizacion_a_la_vez(client, monkeypatch):
    fresh_version_cache(monkeypatch, fake_release())
    assert app_module._UPDATE_LOCK.acquire(blocking=False)
    try:
        resp = client.post("/update/install", json={})
        assert resp.status_code == 409
        assert "actualización en curso" in resp.get_json()["error"]
    finally:
        app_module._UPDATE_LOCK.release()


def test_endpoint_rechaza_cuerpo_no_objeto(client):
    resp = client.post("/update/install", data="no-json", content_type="application/json")
    assert resp.status_code == 400
    assert "JSON" in resp.get_json()["error"]


def test_endpoint_exige_token(client, monkeypatch):
    """La ruta no está exenta del token de sesión como las estáticas."""
    fresh_version_cache(monkeypatch, fake_release())
    resp = client.post(
        "/update/install", json={}, environ_base={"HTTP_X_CATFLIP_TOKEN": ""}
    )
    assert resp.status_code == 403
