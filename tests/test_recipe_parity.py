"""Paridad app ↔ script exportado para las 25 operaciones y casos raros.

Cada caso sube un CSV, aplica sus pasos por `/operation`, exporta el script
con `/recipe_export` y comprueba dos cosas:

1. El fragmento de código de cada paso está BYTE A BYTE en el script.
2. Ejecutar esos fragmentos en orden sobre el snapshot original del upload
   produce el mismo DataFrame que la app.

También hay una ejecución completa del `.py` exportado con un pipeline que
usa columnas con apóstrofo, nulos, funciones numpy y muestreo.
"""
import io
import runpy
import sys

import numpy as np
import pandas as pd
import pytest

import app as app_module
from operations import OPS


def _upload(client, csv_text, filename="datos.csv"):
    resp = client.post(
        "/upload",
        data={"file": (io.BytesIO(csv_text.encode("utf-8")), filename)},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200, resp.get_json()
    return resp


def _upload_right(client, csv_text, filename="der.csv"):
    resp = client.post(
        "/upload_right",
        data={"file": (io.BytesIO(csv_text.encode("utf-8")), filename)},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200, resp.get_json()
    return resp


def _apply(client, op, params):
    resp = client.post("/operation", json={"operation": op, "params": params})
    assert resp.status_code == 200, resp.get_json()
    return resp.get_json()


def _export(client):
    resp = client.post("/recipe_export", json={})
    assert resp.status_code == 200, resp.get_json()
    return resp.get_data(as_text=True)


def _caso(id, csv_text, steps, right_csv=None):
    return {"id": id, "csv": csv_text, "steps": steps, "right_csv": right_csv}


CASES = [
    # Estructural
    _caso(
        "unpivot_comillas_y_nulos",
        "A B,Anio 1,Anio 2\nO'Brien,1,2\nx,,3\n",
        [("unpivot", {"id_cols": ["A B"], "var_name": "Año's", "value_name": "Val'or"})],
    ),
    _caso(
        "pivot_basico",
        "idx,cat,v\nA,x,1\nA,y,2\nB,x,3\n",
        [("pivot", {"index": "idx", "columns": "cat", "values": "v"})],
    ),
    _caso(
        "pivot_columnas_numericas",
        "idx,anio,v\nA,2024,1\nB,2025,2\n",
        [("pivot", {"index": "idx", "columns": "anio", "values": "v"})],
    ),
    _caso(
        "pivot_comillas",
        "O'Brien,Grupo's,Ventas\na,x,1\nb,y,2\n",
        [("pivot", {"index": "O'Brien", "columns": "Grupo's", "values": "Ventas"})],
    ),
    _caso(
        "split_column_comillas_y_nulos",
        "O'Brien,ID\n\"a'b-c\",1\nd,2\n",
        [("split_column", {
            "column": "O'Brien", "delimiter": "'", "col_prefix": "P'", "max_split": 0,
        })],
    ),
    _caso(
        "split_column_max_split",
        'Par,ID\n"a-b-c",1\n',
        [("split_column", {
            "column": "Par", "delimiter": "-", "col_prefix": "p", "max_split": 1,
        })],
    ),
    _caso(
        "split_to_rows_sin_strip",
        "O'Brien,ID\n\"a, b,\",1\n",
        [("split_to_rows", {"column": "O'Brien", "delimiter": ",", "strip": False})],
    ),
    _caso(
        "split_to_rows_con_strip",
        'Tags,ID\n"a, b",1\n',
        [("split_to_rows", {"column": "Tags", "delimiter": ",", "strip": True})],
    ),
    _caso(
        "set_header_comillas",
        "c1,c2\nO'Brien,Val\n1,2\n",
        [("set_header", {"row_index": 0})],
    ),
    # Limpieza & Filtrado
    _caso(
        "drop_nulls_columna_con_comilla",
        "A'O,B\n1,\n,x\n, \n",
        [("drop_nulls", {"columns": ["A'O"], "how": "any"})],
    ),
    _caso(
        "drop_nulls_all",
        "A,B\n,\n1,\n",
        [("drop_nulls", {"columns": ["A", "B"], "how": "all"})],
    ),
    _caso(
        "drop_duplicates_subset",
        "A,B\n1,x\n1,x\n2,y\n",
        [("drop_duplicates", {"columns": ["A"]})],
    ),
    _caso(
        "drop_rows_bottom_cero",
        "a\n1\n2\n3\n",
        [("drop_rows", {"position": "bottom", "n": 0})],
    ),
    _caso(
        "drop_rows_bottom_mayor",
        "a\n1\n2\n3\n",
        [("drop_rows", {"position": "bottom", "n": 10})],
    ),
    _caso(
        "drop_rows_top",
        "a\n1\n2\n3\n",
        [("drop_rows", {"position": "top", "n": 1})],
    ),
    _caso(
        "trim_espacios_nulos_comillas",
        "A'O,B\n  x  ,  y \n ,z\n",
        [("trim", {"columns": ["A'O", "B"]})],
    ),
    _caso(
        "clean_newlines_comillas",
        'Text\'O,ID\n"line1\nline2",1\n',
        [("clean_newlines", {"columns": ["Text'O"]})],
    ),
    # Texto & Tipos
    _caso(
        "change_case_lower",
        "Nombre,ID\nANA LÓPEZ,1\n,2\n",
        [("change_case", {"column": "Nombre", "case": "lower"})],
    ),
    _caso(
        "change_case_upper",
        "Nombre\nana lópez\n",
        [("change_case", {"column": "Nombre", "case": "upper"})],
    ),
    _caso(
        "change_case_title",
        "Nombre\nana lópez\n",
        [("change_case", {"column": "Nombre", "case": "title"})],
    ),
    _caso(
        "change_case_capitalize",
        "Nombre\nana lópez\n",
        [("change_case", {"column": "Nombre", "case": "capitalize"})],
    ),
    _caso(
        "replace_comillas",
        "Ciudad'O\nO'Brien\nx\n",
        [("replace", {
            "column": "Ciudad'O", "old_value": "O'Brien", "new_value": "D'Art",
        })],
    ),
    _caso(
        "replace_a_vacio",
        "Ciudad\nMadrid\nx\n",
        [("replace", {"column": "Ciudad", "old_value": "x", "new_value": ""})],
    ),
    _caso(
        "rename_column_comillas",
        "O'Brien,x\n1,2\n",
        [("rename_column", {"old_name": "O'Brien", "new_name": "D'Artagnan"})],
    ),
    _caso(
        "drop_column_comillas",
        "O'Brien,keep\n1,2\n",
        [("drop_column", {"column": "O'Brien"})],
    ),
    _caso(
        "change_type_str",
        "Valor,ID\n1,a\n,b\n",
        [("change_type", {"columns": ["Valor"], "dtype": "str"})],
    ),
    _caso(
        "change_type_int_invalido",
        "Valor,ID\n1,a\nx,b\n,c\n",
        [("change_type", {"column": "Valor", "dtype": "int"})],
    ),
    _caso(
        "change_type_float",
        "Valor\n1.5\n2\n",
        [("change_type", {"column": "Valor", "dtype": "float"})],
    ),
    _caso(
        "change_type_datetime",
        "Fecha,ID\n2026-01-05,1\nno-fecha,2\n,3\n",
        [("change_type", {"column": "Fecha", "dtype": "datetime"})],
    ),
    _caso(
        "change_type_bool",
        "Activo,ID\ntrue,1\nno,2\n?,3\n,4\n",
        [("change_type", {"column": "Activo", "dtype": "bool"})],
    ),
    _caso(
        "change_type_category",
        "Cat'O,ID\na,1\n,2\nb,3\n",
        [("change_type", {"column": "Cat'O", "dtype": "category"})],
    ),
    _caso(
        "regex_mask_email",
        "Email,ID\nana@x.com,1\nsin-correo,2\n,3\n",
        [("regex_mask", {
            "column": "Email", "pattern": "email", "mode": "mask", "mask": "D'Art",
        })],
    ),
    _caso(
        "regex_mask_extract_telefono",
        "Tel,ID\n+34 600 123 456,1\nnada,2\n,3\n",
        [("regex_mask", {
            "column": "Tel", "pattern": "phone", "mode": "extract", "new_column": "Tel'O",
        })],
    ),
    _caso(
        "regex_mask_custom_vacio",
        "Cod,ID\nAB-12,1\nxx,2\n",
        [("regex_mask", {
            "column": "Cod", "pattern": "custom", "custom_pattern": "[A-Z]{2}-\\d{2}",
            "mode": "mask", "mask": "",
        })],
    ),
    _caso(
        "concatenar_comillas_nulos",
        "A,B\nx,\n,y\n,\n",
        [("concatenar_columnas", {
            "columns": ["A", "B"], "delimiter": "'", "new_name": "C'",
            "drop_sources": True,
        })],
    ),
    _caso(
        "concatenar_sobrescribe_origen",
        "A,B\nx,y\n",
        [("concatenar_columnas", {
            "columns": ["A", "B"], "delimiter": "-", "new_name": "A",
            "drop_sources": True,
        })],
    ),
    _caso(
        "reorder_block_comillas",
        "Zeta,Alpha,O'Brien\n1,2,3\n",
        [("reorder_columns", {"mode": "block", "first": ["O'Brien"]})],
    ),
    _caso(
        "reorder_move_posiciones",
        "A,B,C,D\n1,2,3,4\n",
        [
            ("reorder_columns", {"mode": "move", "column": "A", "position": "end"}),
            ("reorder_columns", {"mode": "move", "column": "D", "position": "start"}),
            ("reorder_columns", {"mode": "move", "column": "B", "after": "C"}),
            ("reorder_columns", {"mode": "move", "column": "C", "before": "D"}),
        ],
    ),
    # Reglas & Operaciones
    _caso(
        "filter_igual",
        "Ciudad'O,ID\nMadrid,1\nBarcelona,2\n,3\n",
        [("filter", {"column": "Ciudad'O", "operator": "==", "value": "Madrid"})],
    ),
    _caso(
        "filter_distinto",
        "Ciudad'O,ID\nMadrid,1\nBarcelona,2\n,3\n",
        [("filter", {"column": "Ciudad'O", "operator": "!=", "value": "Madrid"})],
    ),
    _caso(
        "filter_contiene",
        "Ciudad'O,ID\nMadrid,1\nBarcelona,2\n,3\n",
        [("filter", {"column": "Ciudad'O", "operator": "contiene", "value": "a"})],
    ),
    _caso(
        "filter_no_contiene",
        "Ciudad'O,ID\nMadrid,1\nBarcelona,2\n,3\n",
        [("filter", {"column": "Ciudad'O", "operator": "no contiene", "value": "a"})],
    ),
    _caso(
        "filter_mayor",
        "Valor,ID\n10,1\nabc,2\n,3\n",
        [("filter", {"column": "Valor", "operator": ">", "value": "5"})],
    ),
    _caso(
        "filter_menor",
        "Valor,ID\n10,1\n3,2\n,3\n",
        [("filter", {"column": "Valor", "operator": "<", "value": "5"})],
    ),
    _caso(
        "sort_desc_nulos_comillas",
        "O'Brien,ID\nb,1\na,2\n,3\n",
        [("sort", {"column": "O'Brien", "ascending": False})],
    ),
    _caso(
        "sort_mixtos",
        "A,B,C\nx,10,p\ny,20,q\n",
        [
            ("unpivot", {"id_cols": ["A"]}),
            ("sort", {"column": "Valor", "ascending": True}),
        ],
    ),
    _caso(
        "group_by_string_nulos_comillas",
        "Dept,Sal'O\nx,10\n,20\nx,\n",
        [("group_by", {"by": "Dept", "column": "Sal'O", "func": "sum"})],
    ),
    _caso(
        "group_by_nunique",
        "Dept,V\nx,a\nx,b\ny,a\n",
        [("group_by", {"by": ["Dept"], "column": "V", "func": "nunique"})],
    ),
    _caso(
        "merge_misma_clave",
        "Nombre,Ciudad\nAna,Madrid\nLuis,Barcelona\n",
        [("merge", {
            "left_on": "Nombre", "right_on": "Nombre", "how": "outer",
            "suffixes": ["_x", "_y"],
        })],
        right_csv="Nombre,Dept\nAna,Ops\nEva,RRHH\n",
    ),
    _caso(
        "merge_claves_distintas_comillas",
        "Nombre'O,Pais\nAna,ES\nLuis,PT\n",
        [("merge", {
            "left_on": "Nombre'O", "right_on": "Name'O", "how": "left",
            "suffixes": ["_izq", "_der"],
        })],
        right_csv="Name'O,Depto\nAna,OPS\nEva,RRHH\n",
    ),
    _caso(
        "calc_aritmetica_nulos",
        "Ventas,ID\n2,1\n,2\n3,3\n",
        [("calculated_column", {"name": "Doble", "expression": "Ventas * 2"})],
    ),
    _caso(
        "calc_col_comillas",
        "Ventas'O,Precio\n2,10\n3,20\n",
        [("calculated_column", {"name": "Doble'V", "expression": "col(\"Ventas'O\") * 2"})],
    ),
    _caso(
        "calc_where_y_round",
        "Valor\n1\n4\n9\n",
        [
            ("calculated_column", {"name": "Nivel", "expression": "where(Valor > 2, 'alto', 'bajo')"}),
            ("calculated_column", {"name": "Raiz", "expression": "round(sqrt(Valor) + log(Valor), 3)"}),
        ],
    ),
    _caso(
        "outliers_zscore_constante",
        "A,B\n1,1\n2,1\n3,1\n,1\n",
        [("detectar_outliers", {
            "columns": ["A", "B"], "method": "zscore", "threshold": "1.5",
        })],
    ),
    _caso(
        "outliers_iqr",
        "A,B\n1,1\n2,2\n3,3\n100,100\n",
        [("detectar_outliers", {
            "columns": ["A"], "method": "iqr", "threshold": "1.5",
        })],
    ),
    _caso(
        "sampling_head",
        "O'Brien,V\n1,a\n2,b\n3,c\n",
        [("sampling", {"mode": "head", "n": 2})],
    ),
    _caso(
        "sampling_tail",
        "O'Brien,V\n1,a\n2,b\n3,c\n",
        [("sampling", {"mode": "tail", "n": 2})],
    ),
    _caso(
        "sampling_head_mayor",
        "O'Brien,V\n1,a\n2,b\n",
        [("sampling", {"mode": "head", "n": 99})],
    ),
    _caso(
        "sampling_random",
        "O'Brien,V\n1,a\n2,b\n3,c\n4,d\n5,e\n",
        [("sampling", {"mode": "random", "n": 2})],
    ),
    _caso(
        "sampling_stratified_nulos",
        "G,V\na,1\na,2\n,3\n,4\n",
        [("sampling", {"mode": "stratified", "n": 1, "by": "G"})],
    ),
    _caso(
        "sampling_stratified_vacio",
        "G,V\n",
        [("sampling", {"mode": "stratified", "n": 1, "by": "G"})],
    ),
]


def test_los_casos_cubren_todas_las_operaciones():
    cubiertas = {op for caso in CASES for op, _ in caso["steps"]}
    assert cubiertas == set(OPS)


@pytest.mark.parametrize(
    "caso", CASES, ids=[caso["id"] for caso in CASES],
)
def test_fragmentos_exportados_reproducen_la_app(client, caso, tmp_path, monkeypatch):
    _upload(client, caso["csv"])
    if caso["right_csv"] is not None:
        _upload_right(client, caso["right_csv"])

    fragmentos = []
    for op, params in caso["steps"]:
        payload = _apply(client, op, params)
        fragmentos.append(payload["last_code"])

    script = _export(client)
    for fragmento in fragmentos:
        assert fragmento in script

    df = app_module.history[0].copy()
    if caso["right_csv"] is not None:
        (tmp_path / "der.csv").write_text(caso["right_csv"], encoding="utf-8")
        monkeypatch.chdir(tmp_path)
    ns = {"df": df, "pd": pd, "np": np}
    for fragmento in fragmentos:
        exec(fragmento, ns)  # noqa: S102 — es el código del script exportado

    pd.testing.assert_frame_equal(ns["df"], app_module.current_df)


def test_script_exportado_completo_reproduce_app(client, tmp_path):
    """Ejecuta el .py real con columnas con apóstrofo, filtro, numpy y sampling."""
    csv_text = (
        "Nombre,Ventas,Dept\n"
        "O'Brien,9,Ops\n"
        "Ana,4,RRHH\n"
        "Luis,16,Ops\n"
    )
    _upload(client, csv_text)
    _apply(client, "filter", {"column": "Dept", "operator": "!=", "value": "RRHH"})
    _apply(client, "calculated_column", {
        "name": "Doble", "expression": "round(sqrt(Ventas) * 2, 3)",
    })
    _apply(client, "sampling", {"mode": "tail", "n": 1})

    script = _export(client)
    assert "import numpy as np" in script
    assert "np.sqrt(df['Ventas'])" in script
    assert "df.tail(1).reset_index(drop=True)" in script

    csv_path = tmp_path / "datos.csv"
    csv_path.write_text(csv_text, encoding="utf-8")
    out_path = tmp_path / "salida.xlsx"
    script_path = tmp_path / "pipeline.py"
    script_path.write_text(script, encoding="utf-8")

    old_argv = sys.argv
    sys.argv = ["pipeline.py", str(csv_path), str(out_path)]
    try:
        runpy.run_path(str(script_path), run_name="__main__")
    finally:
        sys.argv = old_argv

    result = pd.read_excel(out_path)
    expected = app_module.current_df
    assert list(result.shape) == list(expected.shape)
    assert list(result.columns) == list(expected.columns)
    for col in expected.columns:
        if pd.api.types.is_numeric_dtype(expected[col]):
            # Excel puede guardar 8.0 como 8: comparar el valor numérico.
            assert result[col].astype(float).tolist() == expected[col].astype(float).tolist()
        else:
            assert list(result[col].astype(str)) == list(expected[col].astype(str))
