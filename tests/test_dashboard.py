"""Tests del endpoint de datos del Dashboard (prototipo Perspective).

`GET /dashboard/data` entrega el dataframe vigente en Arrow IPC:

* Solo lectura: no altera pipeline ni reglas de esquema.
* No aplica la compuerta de calidad (no es una descarga de archivo).
* Conserva columnas, tipos, valores y nulos; un objeto mixto cae a texto.
* Refleja la operación aplicada, no el dataset original.
* Los assets de Perspective se sirven locales desde `static/vendor`.
"""
import io

import pandas as pd
import pyarrow as pa
import pytest

import app as app_module


BASE_CSV = (
    "Fecha,Region,Unidades,Precio,Total\n"
    "2026-01-01,Norte,3,10.5,31.5\n"
    "2026-01-02,,2,9.0,18.0\n"
)


def upload(client, csv_text=BASE_CSV, filename="ventas.csv"):
    resp = client.post(
        "/upload",
        data={"file": (io.BytesIO(csv_text.encode("utf-8")), filename)},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200, resp.get_json()
    return resp


def read_arrow(resp):
    table = pa.ipc.open_stream(pa.BufferReader(resp.get_data())).read_all()
    return table.to_pandas()


def test_dashboard_data_without_dataset_is_error(client):
    resp = client.get("/dashboard/data")
    assert resp.status_code == 400
    assert "No hay datos cargados" in resp.get_json()["error"]


def test_dashboard_data_returns_current_df_as_arrow(client):
    upload(client)
    resp = client.get("/dashboard/data")
    assert resp.status_code == 200
    assert resp.mimetype == "application/vnd.apache.arrow.stream"
    assert resp.headers["Cache-Control"] == "no-store"

    back = read_arrow(resp)
    df = app_module.current_df
    assert list(back.columns) == list(df.columns)
    assert len(back) == len(df) == 2
    assert back["Region"].tolist()[0] == "Norte"
    assert pd.isna(back["Region"].tolist()[1])
    assert back["Unidades"].tolist() == [3, 2]
    assert back["Total"].tolist() == [31.5, 18.0]


def test_dashboard_data_reflects_pipeline_operation(client):
    upload(client)
    resp = client.post(
        "/operation",
        json={"operation": "drop_nulls", "params": {"columns": ["Region"], "how": "any"}},
    )
    assert resp.status_code == 200, resp.get_json()

    back = read_arrow(client.get("/dashboard/data"))
    assert len(back) == 1
    assert back["Region"].tolist() == ["Norte"]


def test_dashboard_data_is_not_blocked_by_quality_gate(client):
    upload(client)
    client.post("/schema_rules", json={"rules": [{"column": "Region", "rule": "not_null"}]})
    assert client.post("/export", json={"format": "csv"}).status_code == 409

    resp = client.get("/dashboard/data")
    assert resp.status_code == 200
    assert len(read_arrow(resp)) == 2


def test_dashboard_data_does_not_mutate_pipeline(client):
    upload(client)
    client.post(
        "/operation",
        json={"operation": "trim", "params": {"columns": ["Region"]}},
    )
    before = {
        "history": len(app_module.history),
        "code_log": len(app_module.code_log),
        "op_history": len(app_module.op_history),
        "lineage": client.get("/lineage").get_json(),
    }
    assert client.get("/dashboard/data").status_code == 200
    assert len(app_module.history) == before["history"]
    assert len(app_module.code_log) == before["code_log"]
    assert len(app_module.op_history) == before["op_history"]
    assert client.get("/lineage").get_json() == before["lineage"]


def test_dashboard_data_converts_mixed_object_column_to_text(client):
    df = pd.DataFrame({
        "mezcla": [1, "x", None],
        "lista": [[1, 2], {"k": 1}, None],
        "n": [10, 20, 30],
    })
    app_module.current_df = df
    resp = client.get("/dashboard/data")
    assert resp.status_code == 200, resp.get_json()
    back = read_arrow(resp)
    assert back["mezcla"].tolist()[:2] == ["1", "x"]
    assert pd.isna(back["mezcla"].tolist()[2])
    assert back["n"].tolist() == [10, 20, 30]
    assert back["lista"].tolist()[0] == "[1, 2]"


@pytest.mark.parametrize("path,ctype", [
    ("/static/vendor/@perspective-dev/client/dist/cdn/perspective.js", "javascript"),
    ("/static/vendor/@perspective-dev/viewer/dist/cdn/perspective-viewer.js", "javascript"),
    ("/static/vendor/@perspective-dev/viewer-datagrid/dist/cdn/perspective-viewer-datagrid.js", "javascript"),
    ("/static/vendor/@perspective-dev/viewer-charts/dist/cdn/perspective-viewer-charts.js", "javascript"),
    ("/static/vendor/@perspective-dev/viewer/dist/wasm/perspective-viewer.wasm", "wasm"),
    ("/static/vendor/@perspective-dev/client/dist/wasm/perspective-js.wasm", "wasm"),
    ("/static/vendor/@perspective-dev/server/dist/wasm/perspective-server.wasm", "wasm"),
    ("/static/vendor/@perspective-dev/viewer/dist/css/themes.css", "css"),
])
def test_dashboard_perspective_assets_are_served_locally(client, path, ctype):
    resp = client.get(path)
    assert resp.status_code == 200, path
    assert ctype in resp.mimetype, resp.mimetype
    assert len(resp.get_data()) > 1000
