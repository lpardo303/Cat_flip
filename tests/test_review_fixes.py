"""Regresiones de la revisión de calidad: los 3 Must fix y los 3 Should fix.

Un test por fallo:
1. filter con nulos (no los convierte en "nan" ni deja pasar nulos).
2. group_by genera código con as_index=False (mismas columnas que la app).
3. recipe_export reescribe la carga de Parquet/JSON a `entrada` y acepta
   apóstrofos en el nombre del archivo.
4. el código generado escapa apóstrofos (no da SyntaxError).
5. drop_rows con n=0 no borra todas las filas.
6. split_to_rows con strip=False no mete `.str.strip()` en el código.
"""
import io
from pathlib import Path

import pandas as pd
import pytest

from operations import OPS

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _ejecutar(code, df):
    ns = {"pd": pd, "df": df.copy()}
    exec(code, ns)
    return ns["df"]


def _upload(client, data, filename):
    resp = client.post(
        "/upload",
        data={"file": (io.BytesIO(data), filename)},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200, resp.get_json()
    return resp


def _op(client, op, params):
    resp = client.post("/operation", json={"operation": op, "params": params})
    assert resp.status_code == 200, resp.get_json()
    return resp.get_json()


# ── Must fix 1: filtros con nulos ──────────────────────────────────────

def test_filter_no_convierte_nulos_en_texto():
    df = pd.DataFrame({"Ciudad": ["Madrid", "Barcelona", None]})
    casos = [
        ("contiene", "a", {"Madrid", "Barcelona"}),
        ("no contiene", "a", set()),
        ("==", "Madrid", {"Madrid"}),
        ("!=", "Madrid", {"Barcelona"}),
    ]
    for operator, value, esperado in casos:
        out, code = OPS["filter"](
            df.copy(), {"column": "Ciudad", "operator": operator, "value": value}
        )
        assert set(out["Ciudad"]) == esperado, operator
        assert set(_ejecutar(code, df)["Ciudad"]) == esperado, operator


# ── Must fix 2: group_by en el código generado ─────────────────────────

def test_group_by_codigo_conserva_columnas_de_grupo():
    df = pd.DataFrame({"Region": ["Norte", "Sur", "Norte"], "Ventas": [1, 2, 3]})
    out, code = OPS["group_by"](
        df.copy(), {"by": ["Region"], "column": "Ventas", "func": "sum"}
    )
    assert "as_index=False" in code
    script = _ejecutar(code, df)
    assert list(out.columns) == ["Region", "Ventas"]
    assert list(script.columns) == list(out.columns)
    assert script["Ventas"].tolist() == out["Ventas"].tolist()


# ── Must fix 3: carga de Parquet/JSON y apóstrofos en recipe_export ────

def test_recipe_export_parquet_json_y_apostrofo_en_el_nombre(client):
    for filename, lectura in [
        ("ventas.parquet", "pd.read_parquet(entrada"),
        ("ventas.json", "pd.read_json(entrada"),
    ]:
        data = (FIXTURES / filename).read_bytes()
        _upload(client, data, filename)
        _op(client, "trim", {"columns": ["Nombre"]})
        script = client.post("/recipe_export", json={}).get_data(as_text=True)
        assert lectura in script
        assert filename not in script

    # CSV con apóstrofo en el nombre: la carga y el script son válidos
    _upload(client, b"Nombre\nAna\n", "O'Brien.csv")
    _op(client, "trim", {"columns": ["Nombre"]})
    script = client.post("/recipe_export", json={}).get_data(as_text=True)
    assert "pd.read_csv(entrada" in script
    assert "O'Brien.csv" not in script
    compile(script, "pipeline.py", "exec")


# ── Should fix 4: apóstrofos en el código generado ─────────────────────

@pytest.mark.parametrize(
    "op, params, df",
    [
        (
            "filter",
            {"column": "O'Brien", "operator": "==", "value": "O'Brien"},
            pd.DataFrame({"O'Brien": ["O'Brien", "x"]}),
        ),
        (
            "rename_column",
            {"old_name": "O'Brien", "new_name": "D'Artagnan"},
            pd.DataFrame({"O'Brien": [1, 2]}),
        ),
        (
            "drop_column",
            {"column": "O'Brien"},
            pd.DataFrame({"O'Brien": [1, 2], "keep": [3, 4]}),
        ),
        (
            "replace",
            {"column": "O'Brien", "old_value": "O'Brien", "new_value": "D'Art"},
            pd.DataFrame({"O'Brien": ["O'Brien", "x"]}),
        ),
        (
            "change_case",
            {"column": "O'Brien", "case": "upper"},
            pd.DataFrame({"O'Brien": ["o'brien", "x"]}),
        ),
        (
            "sort",
            {"column": "O'Brien", "ascending": True},
            pd.DataFrame({"O'Brien": [2, 1]}),
        ),
        (
            "split_column",
            {"column": "O'Brien", "delimiter": "'", "col_prefix": "p", "max_split": 1},
            pd.DataFrame({"O'Brien": ["a'b", "c'd"]}),
        ),
        (
            "pivot",
            {"index": "O'Brien", "columns": "Cat", "values": "V"},
            pd.DataFrame({"O'Brien": ["a", "b"], "Cat": ["x", "y"], "V": [1, 2]}),
        ),
        (
            "unpivot",
            {"id_cols": ["O'Brien"], "var_name": "D'Var", "value_name": "D'Val"},
            pd.DataFrame({"O'Brien": ["a"], "D'1": [1], "D'2": [2]}),
        ),
    ],
    ids=["filter", "rename", "drop", "replace", "case", "sort",
         "split_column", "pivot", "unpivot"],
)
def test_codigo_generado_escapa_apostrofos(op, params, df):
    out, code = OPS[op](df.copy(), params)
    script = _ejecutar(code, df).reset_index(drop=True)  # antes: SyntaxError
    app = out.reset_index(drop=True)
    assert list(script.columns) == list(app.columns)
    assert script.astype(str).values.tolist() == app.astype(str).values.tolist()


# ── Should fix 5: drop_rows con n=0 ────────────────────────────────────

def test_drop_rows_con_cero_no_borra_todo():
    df = pd.DataFrame({"a": [1, 2, 3]})
    for position in ("bottom", "top"):
        out, code = OPS["drop_rows"](df.copy(), {"position": position, "n": 0})
        assert len(out) == 3, position
        assert len(_ejecutar(code, df)) == 3, position
    # n mayor que las filas tampoco falla ni deja filas por error
    out, code = OPS["drop_rows"](df.copy(), {"position": "bottom", "n": 10})
    assert len(out) == 0
    assert len(_ejecutar(code, df)) == 0


# ── Should fix 6: split_to_rows con strip=False ────────────────────────

def test_split_to_rows_sin_strip_no_genera_strip():
    df = pd.DataFrame({"x": ["a, b"]})
    out, code = OPS["split_to_rows"](
        df.copy(), {"column": "x", "delimiter": ",", "strip": False}
    )
    assert list(out["x"]) == ["a", " b"]
    assert ".str.strip()" not in code
    script = _ejecutar(code, df)
    assert list(script["x"]) == ["a", " b"]

    out2, code2 = OPS["split_to_rows"](
        df.copy(), {"column": "x", "delimiter": ",", "strip": True}
    )
    assert list(out2["x"]) == ["a", "b"]
    assert ".str.strip()" in code2
    assert list(_ejecutar(code2, df)["x"]) == ["a", "b"]
