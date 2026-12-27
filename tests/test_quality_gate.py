"""Tests de la compuerta de calidad (reglas de esquema → exportar/enviar).

Las reglas de esquema ya marcaban celdas; ahora además bloquean la salida:

* `POST /export` devuelve 409 con el reporte (`code: "quality_gate"`,
  `total`, `counts`, `violations`, `rules`) mientras haya violaciones.
* Los envíos reales a destino (`/connectors/{postgres,s3,bigquery}/export`)
  devuelven el mismo 409 y no llaman a la función de exportación.
* `{"force": true}` (solo el booleano JSON) permite continuar con aviso;
  el archivo lleva cabecera `X-Catflip-Quality-Override` y la respuesta del
  conector `quality_override: true`.
* Sin reglas o con cero violaciones nada se bloquea.
"""
import io

import pytest

import app as app_module


BASE_CSV = (
    "Nombre,Ciudad\n"
    "Ana,Madrid\n"
    "Luis,\n"
    "Carla,Sevilla\n"
)


def upload(client, csv_text=BASE_CSV, filename="data.csv"):
    resp = client.post(
        "/upload",
        data={"file": (io.BytesIO(csv_text.encode("utf-8")), filename)},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200, resp.get_json()
    return resp


def set_rules(client, rules):
    resp = client.post("/schema_rules", json={"rules": rules})
    assert resp.status_code == 200, resp.get_json()
    return resp


def export(client, fmt="csv", **extra):
    body = {"format": fmt, "filename": "resultado", **extra}
    return client.post("/export", json=body)


@pytest.fixture()
def con_violacion(client):
    """Dataset con 1 nulo en Ciudad y la regla not_null activa."""
    upload(client)
    set_rules(client, [{"column": "Ciudad", "rule": "not_null"}])
    return client


# ── POST /export ─────────────────────────────────────────────────────────
@pytest.mark.parametrize("fmt", ["csv", "tsv", "json", "xlsx", "parquet", "sql"])
def test_export_blocked_returns_409_with_report(con_violacion, fmt):
    resp = export(con_violacion, fmt)
    assert resp.status_code == 409
    body = resp.get_json()
    assert body["code"] == "quality_gate"
    assert body["total"] == 1
    assert body["rules"] == [{"column": "Ciudad", "rule": "not_null"}]
    assert body["counts"] == [{"column": "Ciudad", "rule": "not_null", "count": 1}]
    assert body["violations"] == [{"row": 1, "column": "Ciudad", "rule": "not_null"}]
    assert "Compuerta de calidad" in body["error"]
    assert "force" in body["error"]
    assert "attachment" not in resp.headers.get("Content-Disposition", "")


def test_export_force_true_allows_download(con_violacion):
    resp = export(con_violacion, "csv", force=True)
    assert resp.status_code == 200
    assert resp.mimetype == "text/csv"
    assert resp.headers["X-Catflip-Quality-Override"] == "1"
    text = resp.get_data(as_text=True)
    assert "Ana,Madrid" in text
    assert "Luis," in text


@pytest.mark.parametrize("force", ["true", 1, "yes", [True], {"ok": True}, None])
def test_export_force_requires_json_boolean_true(con_violacion, force):
    resp = export(con_violacion, "csv", force=force)
    assert resp.status_code == 409
    assert resp.get_json()["code"] == "quality_gate"


def test_export_force_false_stays_blocked(con_violacion):
    resp = export(con_violacion, "csv", force=False)
    assert resp.status_code == 409


def test_export_without_rules_is_not_blocked(client):
    upload(client)
    resp = export(client, "csv")
    assert resp.status_code == 200
    assert "X-Catflip-Quality-Override" not in resp.headers


def test_export_with_rules_and_zero_violations_is_not_blocked(client):
    upload(client)
    set_rules(client, [{"column": "Nombre", "rule": "not_null"}])
    resp = export(client, "json")
    assert resp.status_code == 200
    assert "X-Catflip-Quality-Override" not in resp.headers


def test_export_blocked_does_not_mutate_pipeline(con_violacion):
    before = {
        "history": len(app_module.history),
        "code_log": len(app_module.code_log),
        "op_history": len(app_module.op_history),
        "rules": list(app_module.schema_rules),
    }
    assert export(con_violacion, "json").status_code == 409
    assert len(app_module.history) == before["history"]
    assert len(app_module.code_log) == before["code_log"]
    assert len(app_module.op_history) == before["op_history"]
    assert app_module.schema_rules == before["rules"]


# ── Envíos reales a destino ─────────────────────────────────────────────
def _stub_connectors(monkeypatch):
    """Sustituye validadores y exportadores por dobles que registran llamadas."""
    calls = []
    monkeypatch.setattr(app_module, "clean_conn_params", lambda data: {"ok": True})
    monkeypatch.setattr(app_module, "clean_s3_params", lambda data: {"ok": True})
    monkeypatch.setattr(app_module, "clean_bq_params", lambda data: {"ok": True})

    def fake_pg(df, params, table, schema="public", mode="replace"):
        calls.append(("postgres", table))
        return {"rows": len(df), "table": table, "schema": schema, "mode": mode}

    def fake_s3(df, params, key, mode="overwrite"):
        calls.append(("s3", key))
        return {"rows": len(df), "bytes": 10, "bucket": "b", "key": key, "mode": mode}

    def fake_bq(df, params, table, mode="replace"):
        calls.append(("bigquery", table))
        return {"rows": len(df), "dataset": "d", "table": table, "mode": mode}

    monkeypatch.setattr(app_module, "export_to_postgres", fake_pg)
    monkeypatch.setattr(app_module, "export_to_s3", fake_s3)
    monkeypatch.setattr(app_module, "export_to_bigquery", fake_bq)
    return calls


CONNECTOR_CALLS = [
    ("postgres", "/connectors/postgres/export", {"table": "destino"}),
    ("s3", "/connectors/s3/export", {"key": "salida.csv"}),
    ("bigquery", "/connectors/bigquery/export", {"table": "destino"}),
]


@pytest.mark.parametrize("base,path,extra", CONNECTOR_CALLS)
def test_destination_blocked_returns_409_and_does_not_export(
    con_violacion, monkeypatch, base, path, extra
):
    calls = _stub_connectors(monkeypatch)
    resp = con_violacion.post(path, json=extra)
    assert resp.status_code == 409
    body = resp.get_json()
    assert body["code"] == "quality_gate"
    assert body["total"] == 1
    assert body["counts"] == [{"column": "Ciudad", "rule": "not_null", "count": 1}]
    assert calls == []  # ninguna escritura al destino


@pytest.mark.parametrize("base,path,extra", CONNECTOR_CALLS)
def test_destination_force_true_exports_with_override(
    con_violacion, monkeypatch, base, path, extra
):
    calls = _stub_connectors(monkeypatch)
    resp = con_violacion.post(path, json={**extra, "force": True})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["quality_override"] is True
    assert body["rows"] == 3
    assert len(calls) == 1 and calls[0][0] == base


@pytest.mark.parametrize("base,path,extra", CONNECTOR_CALLS)
def test_destination_force_must_be_boolean_true(
    con_violacion, monkeypatch, base, path, extra
):
    calls = _stub_connectors(monkeypatch)
    resp = con_violacion.post(path, json={**extra, "force": "true"})
    assert resp.status_code == 409
    assert calls == []


@pytest.mark.parametrize("base,path,extra", CONNECTOR_CALLS)
def test_destination_allowed_without_violations(
    client, monkeypatch, base, path, extra
):
    upload(client)
    calls = _stub_connectors(monkeypatch)
    resp = client.post(path, json=extra)
    assert resp.status_code == 200
    assert "quality_override" not in resp.get_json()
    assert len(calls) == 1


@pytest.mark.parametrize("base,path,extra", CONNECTOR_CALLS)
def test_destination_allowed_with_rules_and_zero_violations(
    client, monkeypatch, base, path, extra
):
    upload(client)
    set_rules(client, [{"column": "Nombre", "rule": "not_null"}])
    calls = _stub_connectors(monkeypatch)
    resp = client.post(path, json=extra)
    assert resp.status_code == 200
    assert len(calls) == 1


def test_connector_error_still_reported_after_gate(con_violacion, monkeypatch):
    """Con force, un error del conector sigue siendo un error del conector."""
    from connectors import ConnectorError

    monkeypatch.setattr(app_module, "clean_conn_params", lambda data: {})
    monkeypatch.setattr(
        app_module, "export_to_postgres",
        lambda *a, **k: (_ for _ in ()).throw(ConnectorError("fallo de red")),
    )
    resp = con_violacion.post(
        "/connectors/postgres/export",
        json={"table": "destino", "force": True},
    )
    assert resp.status_code == 400
    assert "fallo de red" in resp.get_json()["error"]
