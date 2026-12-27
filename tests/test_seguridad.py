# -*- coding: utf-8 -*-
"""Tests del blindaje del servidor local (fase 1 de seguridad).

Cubre las tres puertas (Host, Origin y token por arranque), el límite de
subida con mensaje claro y la validación de entradas de las rutas que
descargan ficheros o leen JSON.
"""
import io

import pytest

import app as app_module

CSV = "Nombre,Edad\nAna,30\nLuis,25\n"


def _cliente_sin_token():
    """Cliente de Flask limpio: sin la cabecera que inyecta conftest."""
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def _upload(client, csv=CSV, nombre="data.csv"):
    return client.post(
        "/upload",
        data={"file": (io.BytesIO(csv.encode("utf-8")), nombre)},
        content_type="multipart/form-data",
    )


# ── Host ────────────────────────────────────────────────────────────────
def test_host_externo_rechazado(client):
    resp = client.get("/", headers={"Host": "evil.example"})
    assert resp.status_code == 400
    assert "Host no permitido" in resp.get_json()["error"]


@pytest.mark.parametrize("host", ["127.0.0.1.evil.com", "localhost.evil.com", "192.168.1.10"])
def test_hosts_hostiles_rechazados(client, host):
    assert client.get("/", headers={"Host": host}).status_code == 400


def test_host_local_con_puerto_permitido(client):
    assert client.get("/", headers={"Host": "127.0.0.1:5050"}).status_code == 200
    assert client.get("/", headers={"Host": "localhost:5050"}).status_code == 200


# ── Origin ──────────────────────────────────────────────────────────────
def test_origin_externo_rechazado(client):
    resp = client.post(
        "/operation",
        json={"operation": "trim", "params": {"columns": ["Nombre"]}},
        headers={"Origin": "http://evil.example"},
    )
    assert resp.status_code == 403
    assert "Origen no permitido" in resp.get_json()["error"]


def test_origin_null_rechazado(client):
    resp = client.get("/right_info", headers={"Origin": "null"})
    assert resp.status_code == 403


def test_origin_local_mismo_puerto_permitido(client):
    resp = client.get(
        "/right_info",
        headers={"Host": "127.0.0.1:5050", "Origin": "http://127.0.0.1:5050"},
    )
    assert resp.status_code == 200


def test_origin_local_otro_puerto_rechazado(client):
    resp = client.get(
        "/right_info",
        headers={"Host": "127.0.0.1:5050", "Origin": "http://127.0.0.1:9999"},
    )
    assert resp.status_code == 403


# ── Token por arranque ──────────────────────────────────────────────────
def test_ruta_protegida_sin_token_da_403():
    resp = _cliente_sin_token().get("/right_info")
    assert resp.status_code == 403
    assert "Token" in resp.get_json()["error"]


def test_ruta_protegida_con_token_incorrecto_da_403():
    resp = _cliente_sin_token().get("/right_info", headers={"X-Catflip-Token": "otro"})
    assert resp.status_code == 403


def test_ruta_protegida_con_token_correcto_pasa(client):
    assert client.get("/right_info").status_code == 200


def test_token_se_genera_por_arranque():
    assert isinstance(app_module.APP_TOKEN, str)
    assert len(app_module.APP_TOKEN) >= 32


def test_indice_publica_token_sin_exigirlo():
    resp = _cliente_sin_token().get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert app_module.APP_TOKEN in html
    assert "X-Catflip-Token" in html


def test_estaticos_no_exigen_token():
    assert _cliente_sin_token().get("/static/css/base.css").status_code == 200


def test_temas_css_no_exigen_token():
    """El <link rel="stylesheet"> del front no puede mandar la cabecera."""
    for theme_id in ("aurora", "solar", "aurora-dark", "solar-dark"):
        resp = _cliente_sin_token().get(f"/themes/{theme_id}.css")
        assert resp.status_code == 200, theme_id
        assert resp.headers["Content-Type"].startswith("text/css")


# ── Límite de subida (MAX_CONTENT_LENGTH) ───────────────────────────────
def test_limite_por_defecto_es_200_mb():
    assert app_module.app.config["MAX_CONTENT_LENGTH"] == 200 * 1024 * 1024


def test_subida_grande_devuelve_413_con_mensaje_claro(client, monkeypatch):
    monkeypatch.setitem(app_module.app.config, "MAX_CONTENT_LENGTH", 32)
    resp = _upload(client, csv=CSV * 10)
    assert resp.status_code == 413
    error = resp.get_json()["error"]
    assert "supera el límite" in error
    assert "CATFLIP_MAX_UPLOAD_MB" in error


# ── Validación de entradas JSON ─────────────────────────────────────────
@pytest.mark.parametrize(
    "ruta",
    ["/operation", "/export", "/export_script", "/recipes", "/recipes/use"],
)
def test_json_no_objeto_da_400(client, ruta):
    assert _upload(client).status_code == 200
    client.post("/operation", json={"operation": "trim", "params": {"columns": ["Nombre"]}})
    resp = client.post(ruta, json=["no", "es", "objeto"])
    assert resp.status_code == 400
    assert "objeto JSON" in resp.get_json()["error"]


@pytest.mark.parametrize(
    "ruta",
    ["/operation", "/export_script", "/export_recipe", "/recipe_export", "/step_diff",
     "/recipes", "/recipes/use"],
)
def test_json_corrupto_da_400(client, ruta):
    assert _upload(client).status_code == 200
    client.post("/operation", json={"operation": "trim", "params": {"columns": ["Nombre"]}})
    resp = client.post(ruta, data="{roto", content_type="application/json")
    assert resp.status_code == 400
    assert "objeto JSON" in resp.get_json()["error"]


def test_operation_sin_nombre_da_400(client):
    assert _upload(client).status_code == 200
    resp = client.post("/operation", json={"params": {}})
    assert resp.status_code == 400
    assert "operation" in resp.get_json()["error"]


def test_operation_params_no_objeto_da_400(client):
    assert _upload(client).status_code == 200
    resp = client.post("/operation", json={"operation": "trim", "params": ["x"]})
    assert resp.status_code == 400
    assert "params" in resp.get_json()["error"]


def test_export_formato_raro_sigue_siendo_csv(client):
    """Contrato existente: un formato desconocido cae a CSV, no rompe."""
    assert _upload(client).status_code == 200
    resp = client.post("/export", json={"format": ["x"], "filename": "x"})
    assert resp.status_code == 200
    assert resp.mimetype == "text/csv"


@pytest.mark.parametrize(
    "ruta",
    [
        "/connectors/postgres/test",
        "/connectors/postgres/import",
        "/connectors/s3/test",
        "/connectors/s3/import",
        "/connectors/bigquery/test",
        "/connectors/bigquery/import",
    ],
)
def test_conectores_json_no_objeto_da_400(client, ruta):
    resp = client.post(ruta, json=["x"])
    assert resp.status_code == 400
    assert "objeto JSON" in resp.get_json()["error"]


# ── Nombres de descarga (rutas send_file) ───────────────────────────────
@pytest.mark.parametrize(
    "hostil",
    ["../../etc/passwd", "..\\..\\evil", "a/b/c", "mal\r\nX-Inject: 1", "", ".."],
)
def test_nombre_descarga_export_script_es_seguro(client, hostil):
    assert _upload(client).status_code == 200
    resp = client.post("/export_script", json={"filename": hostil})
    assert resp.status_code == 200
    cd = resp.headers["Content-Disposition"]
    assert ".." not in cd
    assert "/" not in cd
    assert "\\" not in cd
    assert "\r" not in cd and "\n" not in cd
    assert "X-Inject:" not in cd


@pytest.mark.parametrize(
    "hostil",
    ["../../etc/passwd", "..\\..\\evil", "a/b/c", "mal\r\nX-Inject: 1"],
)
def test_nombre_descarga_export_es_seguro(client, hostil):
    assert _upload(client).status_code == 200
    resp = client.post("/export", json={"format": "csv", "filename": hostil})
    assert resp.status_code == 200
    cd = resp.headers["Content-Disposition"]
    assert ".." not in cd
    assert "/" not in cd
    assert "\\" not in cd
    assert "\r" not in cd and "\n" not in cd
    assert "X-Inject:" not in cd


@pytest.mark.parametrize("hostil", ["../../evil", "a/b", "..\\x"])
def test_nombre_descarga_export_recipe_es_seguro(client, hostil):
    assert _upload(client).status_code == 200
    client.post("/operation", json={"operation": "trim", "params": {"columns": ["Nombre"]}})
    resp = client.post("/export_recipe", json={"filename": hostil})
    assert resp.status_code == 200
    cd = resp.headers["Content-Disposition"]
    assert ".." not in cd
    assert "/" not in cd
    assert "\\" not in cd


def test_nombre_descarga_unidad():
    assert app_module.nombre_descarga("normal", "x") == "normal"
    assert app_module.nombre_descarga(123, "x") == "x"
    assert app_module.nombre_descarga(",,,", "x") == ",,,"
    assert app_module.nombre_descarga("/", "x") == "x"
    assert app_module.nombre_descarga("..", "x") == "x"
    assert app_module.nombre_descarga("a" * 300, "x") == "a" * 100
