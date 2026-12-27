"""Tests del servidor MCP local (`mcp_server.py`), sin red ni subproceso.

El cliente oficial `mcp.Client` se conecta al `MCPServer` en el mismo
proceso (transporte en memoria): ejercita el protocolo MCP de verdad
(list_tools / call_tool) sin abrir sockets ni lanzar `stdio`. El estado del
servidor es una `CatflipSession` con una raíz temporal, así que los tests no
dependen del directorio de trabajo ni de archivos del repo.
"""
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import anyio
import pandas as pd
import pytest
from mcp import Client

import app as app_module
from mcp_server import CatflipSession, build_server

CSV = "Nombre,Edad,Ciudad\n Ana ,30,Madrid\nLuis,25,Bogotá\nO'Connor,35,Lima\n"
BASE_CSV = (
    "Region,Producto,Ventas\n"
    "Norte,Teclado,100\n"
    "Sur,Ratón,200\n"
    "Este,Monitor,150\n"
)
RIGHT_CSV = (
    "Region,Meta\n"
    "Norte,120\n"
    "Sur,250\n"
    "Oeste,80\n"
)
RIGHT_RENAMED_CSV = (
    "Zona,Meta\n"
    "Norte,120\n"
    "Sur,250\n"
    "Oeste,80\n"
)
RIGHT_OVERLAP_CSV = (
    "Region,Ventas,Meta\n"
    "Norte,999,120\n"
    "Sur,888,250\n"
    "Oeste,777,80\n"
)
EXPECTED_TOOLS = {
    "list_operations",
    "load_dataset",
    "load_right_dataset",
    "apply_operation",
    "export_dataset",
    "describe_dataset",
    "preview_code",
    "save_recipe",
}


@pytest.fixture()
def mcp(tmp_path):
    """(carpeta raíz, sesión, servidor MCP) aislados en tmp_path."""
    session = CatflipSession(root=tmp_path)
    server = build_server(session)
    return tmp_path, session, server


def call(server, nombre, argumentos=None):
    """Llama a una herramienta MCP en proceso y devuelve el CallToolResult."""
    async def go():
        async with Client(server) as client:
            return await client.call_tool(nombre, argumentos or {})

    return anyio.run(go)


def data(result):
    """Resultado correcto → dict JSON devuelto por la herramienta."""
    assert not result.is_error, result.content[0].text
    return json.loads(result.content[0].text)


def error_text(result):
    """Resultado de error → texto del mensaje para comprobar."""
    assert result.is_error, result.content[0].text
    return result.content[0].text


def _escribir_csv(tmp_path, nombre="datos.csv", contenido=CSV):
    ruta = tmp_path / nombre
    ruta.write_text(contenido, encoding="utf-8")
    return str(ruta)


# ── Protocolo y catálogo ───────────────────────────────────────────────
def test_lista_exactamente_las_ocho_herramientas(mcp):
    _, _, server = mcp

    async def go():
        async with Client(server) as client:
            return await client.list_tools()

    resultado = anyio.run(go)
    nombres = {t.name for t in resultado.tools}
    assert nombres == EXPECTED_TOOLS
    for tool in resultado.tools:
        assert tool.description
        assert tool.input_schema.get("type") == "object"


def test_herramientas_sin_dataset_devuelven_error_claro(mcp):
    _, _, server = mcp
    for nombre, args in (
        ("describe_dataset", {}),
        ("preview_code", {}),
        ("apply_operation", {"operation": "trim", "params": {"columns": ["Nombre"]}}),
        ("export_dataset", {"format": "csv", "path": "salida.csv"}),
        ("save_recipe", {"path": "receta.catflip.json"}),
    ):
        texto = error_text(call(server, nombre, args))
        assert "No hay datos cargados" in texto, (nombre, texto)


# ── load_dataset ───────────────────────────────────────────────────────
def test_load_dataset_csv_y_describe(mcp):
    tmp_path, _, server = mcp
    ruta = _escribir_csv(tmp_path)

    info = data(call(server, "load_dataset", {"path": ruta}))
    assert info["rows"] == 3
    assert info["columns"] == 3
    assert info["column_names"] == ["Nombre", "Edad", "Ciudad"]
    assert info["dtypes"]["Edad"] in ("int64", "Int64")
    assert info["path"] == ruta

    desc = data(call(server, "describe_dataset", {"sample_rows": 2}))
    assert desc["total_rows"] == 3
    assert desc["shape"] == [3, 3]
    assert desc["truncated"] is True  # 3 filas > 2 de muestra
    assert len(desc["data"]) == 2
    assert desc["data"][0][0] == " Ana "  # sin trim todavía
    assert desc["nulls"] == {"Nombre": 0, "Edad": 0, "Ciudad": 0}
    assert desc["source"] == ruta


def test_load_dataset_ruta_relativa_usa_la_raiz(mcp):
    tmp_path, _, server = mcp
    _escribir_csv(tmp_path, "relativo.csv")
    info = data(call(server, "load_dataset", {"path": "relativo.csv"}))
    assert info["rows"] == 3
    assert info["path"] == str(tmp_path / "relativo.csv")


def test_load_dataset_excel_con_hoja(mcp):
    tmp_path, _, server = mcp
    ruta = tmp_path / "libro.xlsx"
    with pd.ExcelWriter(ruta, engine="openpyxl") as xw:
        pd.DataFrame({"A": [1]}).to_excel(xw, sheet_name="Otra", index=False)
        pd.DataFrame({"Nombre": ["Ana"], "Edad": [30]}).to_excel(
            xw, sheet_name="Datos", index=False
        )
    info = data(call(server, "load_dataset", {"path": str(ruta), "sheet": "Datos"}))
    assert info["column_names"] == ["Nombre", "Edad"]
    assert info["rows"] == 1


def test_load_dataset_json_anidado_se_aplana(mcp):
    tmp_path, _, server = mcp
    ruta = tmp_path / "anidado.json"
    ruta.write_text(
        '[{"a": 1, "c": {"ciudad": "Madrid"}}, {"a": 2, "c": {"ciudad": "Lima"}}]',
        encoding="utf-8",
    )
    info = data(call(server, "load_dataset", {"path": str(ruta)}))
    assert "c.ciudad" in info["column_names"]


# ── Seguridad de load_dataset ──────────────────────────────────────────
def test_load_dataset_rechaza_rutas_fuera_de_la_raiz(mcp, tmp_path):
    _, _, server = mcp
    fuentes = [
        "../secreto.csv",
        str(tmp_path.parent / "fuera.csv"),
        "/etc/passwd",
        "sub/../../fuera.csv",
    ]
    for ruta in fuentes:
        texto = error_text(call(server, "load_dataset", {"path": ruta}))
        assert "fuera de la raíz" in texto or "Formato no soportado" in texto, ruta


def test_load_dataset_rechaza_symlink_que_sale_de_la_raiz(mcp, tmp_path):
    _, _, server = mcp
    fuera = tmp_path.parent / "fuera_symlink.csv"
    fuera.write_text(CSV, encoding="utf-8")
    enlace = tmp_path / "enlace.csv"
    enlace.symlink_to(fuera)
    texto = error_text(call(server, "load_dataset", {"path": str(enlace)}))
    assert "fuera de la raíz" in texto


def test_load_dataset_errores_de_archivo(mcp):
    tmp_path, session, server = mcp
    # No existe
    assert "No existe el archivo" in error_text(
        call(server, "load_dataset", {"path": str(tmp_path / "nope.csv")})
    )
    # Formato no soportado
    malo = tmp_path / "malo.txt"
    malo.write_text("a,b\n1,2\n", encoding="utf-8")
    assert "Formato no soportado" in error_text(
        call(server, "load_dataset", {"path": str(malo)})
    )
    # JSON inválido: el error de read_table llega como ToolError
    roto = tmp_path / "roto.json"
    roto.write_text('{"a": 1,', encoding="utf-8")
    assert "JSON inválido" in error_text(
        call(server, "load_dataset", {"path": str(roto)})
    )
    # Ruta vacía o no texto
    assert "Ruta inválida" in error_text(call(server, "load_dataset", {"path": "  "}))


def test_load_dataset_respeta_el_limite_de_tamano(mcp):
    tmp_path, session, server = mcp
    ruta = _escribir_csv(tmp_path)
    session.max_bytes = 10
    texto = error_text(call(server, "load_dataset", {"path": ruta}))
    assert "supera el límite" in texto


def test_load_dataset_no_cambia_estado_si_falla(mcp):
    tmp_path, session, server = mcp
    _escribir_csv(tmp_path, "bueno.csv")
    data(call(server, "load_dataset", {"path": "bueno.csv"}))
    antes = session.df.copy()
    error_text(call(server, "load_dataset", {"path": "no-existe.csv"}))
    assert session.df is not None
    pd.testing.assert_frame_equal(session.df, antes)


# ── apply_operation, describe y preview_code ───────────────────────────
def test_apply_operation_trim_actualiza_estado_y_codigo(mcp):
    tmp_path, session, server = mcp
    _escribir_csv(tmp_path)
    data(call(server, "load_dataset", {"path": "datos.csv"}))

    res = data(call(server, "apply_operation", {
        "operation": "trim", "params": {"columns": ["Nombre"]},
    }))
    assert res["rows"] == 3
    assert res["steps"] == 1
    assert "str.strip()" in res["last_code"]

    desc = data(call(server, "describe_dataset", {}))
    assert desc["data"][0][0] == "Ana"
    assert desc["data"][2][0] == "O'Connor"

    codigo = data(call(server, "preview_code", {}))
    assert codigo["steps"] == 1
    assert "import pandas as pd" in codigo["code"]
    assert "pd.read_csv" in codigo["code"]
    assert "# trim" in codigo["code"]
    assert session.op_history == [{"op": "trim", "params": {"columns": ["Nombre"]}}]


def test_apply_operation_drop_column_y_filter(mcp):
    tmp_path, _, server = mcp
    _escribir_csv(tmp_path)
    data(call(server, "load_dataset", {"path": "datos.csv"}))
    res = data(call(server, "apply_operation", {
        "operation": "drop_column", "params": {"column": "Ciudad"},
    }))
    assert res["column_names"] == ["Nombre", "Edad"]
    res = data(call(server, "apply_operation", {
        "operation": "filter",
        "params": {"column": "Edad", "operator": ">", "value": "25"},
    }))
    assert res["rows"] == 2
    assert res["steps"] == 2


def test_apply_operation_rechaza_desconocida_y_merge_sin_frame_derecho(mcp):
    tmp_path, session, server = mcp
    _escribir_csv(tmp_path)
    data(call(server, "load_dataset", {"path": "datos.csv"}))

    texto = error_text(call(server, "apply_operation", {
        "operation": "eval_magico", "params": {},
    }))
    assert "no reconocida" in texto
    texto = error_text(call(server, "apply_operation", {
        "operation": "merge", "params": {},
    }))
    assert "frame derecho" in texto and "load_right_dataset" in texto
    # El esquema de entrada del SDK exige un objeto para `params`
    texto = error_text(call(server, "apply_operation", {
        "operation": "trim", "params": ["no", "es", "dict"],
    }))
    assert "validation error" in texto or "valid dictionary" in texto
    assert session.df is not None
    assert session.op_history == []


def test_apply_operation_fallida_no_deja_estado_parcial(mcp):
    tmp_path, session, server = mcp
    _escribir_csv(tmp_path)
    data(call(server, "load_dataset", {"path": "datos.csv"}))
    data(call(server, "apply_operation", {
        "operation": "trim", "params": {"columns": ["Nombre"]},
    }))
    df_antes = session.df.copy()
    codigo_antes = list(session.code_log)

    texto = error_text(call(server, "apply_operation", {
        "operation": "filter",
        "params": {"column": "NoExiste", "operator": "==", "value": "1"},
    }))
    assert "falló" in texto
    pd.testing.assert_frame_equal(session.df, df_antes)
    assert session.code_log == codigo_antes
    assert session.op_history == [{"op": "trim", "params": {"columns": ["Nombre"]}}]


def test_describe_dataset_valida_sample_rows(mcp):
    tmp_path, _, server = mcp
    _escribir_csv(tmp_path)
    data(call(server, "load_dataset", {"path": "datos.csv"}))
    for malo in (-1, 101, "dos"):
        texto = error_text(call(server, "describe_dataset", {"sample_rows": malo}))
        assert "sample_rows" in texto


def test_cargar_otro_dataset_resetea_pipeline(mcp):
    tmp_path, session, server = mcp
    _escribir_csv(tmp_path, "uno.csv")
    _escribir_csv(tmp_path, "dos.csv")
    data(call(server, "load_dataset", {"path": "uno.csv"}))
    data(call(server, "apply_operation", {
        "operation": "trim", "params": {"columns": ["Nombre"]},
    }))
    assert len(session.op_history) == 1
    info = data(call(server, "load_dataset", {"path": "dos.csv"}))
    assert info["steps"] == 0
    codigo = data(call(server, "preview_code", {}))
    assert "# trim" not in codigo["code"]


# ── export_dataset ─────────────────────────────────────────────────────
def test_export_dataset_en_los_seis_formatos(mcp):
    tmp_path, session, server = mcp
    _escribir_csv(tmp_path)
    data(call(server, "load_dataset", {"path": "datos.csv"}))
    data(call(server, "apply_operation", {
        "operation": "trim", "params": {"columns": ["Nombre"]},
    }))

    for fmt in ("csv", "tsv", "xlsx", "parquet", "json", "sql"):
        ruta = tmp_path / f"salida.{fmt}"
        res = data(call(server, "export_dataset", {
            "format": fmt, "path": str(ruta),
        }))
        assert res["format"] == fmt
        assert res["rows"] == 3
        assert res["columns"] == 3
        assert ruta.is_file()
        assert res["bytes"] == ruta.stat().st_size
        # Sin temporales huérfanos
        assert not (tmp_path / f"salida.{fmt}.tmp").exists()

    leido_csv = pd.read_csv(tmp_path / "salida.csv")
    assert list(leido_csv.columns) == ["Nombre", "Edad", "Ciudad"]
    assert leido_csv["Nombre"].tolist() == ["Ana", "Luis", "O'Connor"]

    leido_tsv = pd.read_csv(tmp_path / "salida.tsv", sep="\t")
    pd.testing.assert_frame_equal(leido_tsv, leido_csv)

    leido_xlsx = pd.read_excel(tmp_path / "salida.xlsx", engine="calamine")
    assert leido_xlsx["Nombre"].tolist() == ["Ana", "Luis", "O'Connor"]

    leido_pq = pd.read_parquet(tmp_path / "salida.parquet")
    assert leido_pq["Nombre"].tolist() == ["Ana", "Luis", "O'Connor"]

    filas_json = json.loads((tmp_path / "salida.json").read_text(encoding="utf-8"))
    assert len(filas_json) == 3
    assert filas_json[0]["Nombre"] == "Ana"

    script = (tmp_path / "salida.sql").read_text(encoding="utf-8")
    assert 'CREATE TABLE "salida"' in script
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(script)
        assert con.execute('SELECT COUNT(*) FROM "salida"').fetchone()[0] == 3
    finally:
        con.close()


def test_export_dataset_valida_formato_ruta_y_extension(mcp):
    tmp_path, session, server = mcp
    _escribir_csv(tmp_path)
    data(call(server, "load_dataset", {"path": "datos.csv"}))

    assert "Formato de exportación" in error_text(call(server, "export_dataset", {
        "format": "pdf", "path": "salida.pdf",
    }))
    assert "debe terminar en .csv" in error_text(call(server, "export_dataset", {
        "format": "csv", "path": "salida.xlsx",
    }))
    assert "Ruta inválida" in error_text(call(server, "export_dataset", {
        "format": "csv", "path": "",
    }))
    assert "fuera de la raíz" in error_text(call(server, "export_dataset", {
        "format": "csv", "path": str(tmp_path.parent / "fuera.csv"),
    }))
    assert "No existe el directorio" in error_text(call(server, "export_dataset", {
        "format": "csv", "path": "no_existe/salida.csv",
    }))
    # Nada de lo rechazado dejó archivos
    assert not list(tmp_path.glob("*.csv")) or (tmp_path / "datos.csv").is_file()
    assert not (tmp_path / "salida.xlsx").exists()


def test_export_dataset_acepta_ruta_relativa(mcp):
    tmp_path, _, server = mcp
    _escribir_csv(tmp_path)
    data(call(server, "load_dataset", {"path": "datos.csv"}))
    res = data(call(server, "export_dataset", {
        "format": "json", "path": "relativo.json",
    }))
    assert res["path"] == str(tmp_path / "relativo.json")
    assert (tmp_path / "relativo.json").is_file()


# ── save_recipe ────────────────────────────────────────────────────────
def test_save_recipe_guarda_receta_valida_y_reproducible(mcp):
    tmp_path, session, server = mcp
    _escribir_csv(tmp_path)
    data(call(server, "load_dataset", {"path": "datos.csv"}))
    data(call(server, "apply_operation", {
        "operation": "trim", "params": {"columns": ["Nombre"]},
    }))
    data(call(server, "apply_operation", {
        "operation": "filter",
        "params": {"column": "Edad", "operator": ">", "value": "25"},
    }))

    ruta = tmp_path / "mi_receta.catflip.json"
    res = data(call(server, "save_recipe", {"path": str(ruta)}))
    assert res["steps"] == 2
    assert res["path"] == str(ruta)
    assert ruta.is_file()
    assert not (tmp_path / "mi_receta.catflip.json.tmp").exists()

    receta = json.loads(ruta.read_text(encoding="utf-8"))
    assert receta["version"] == 1
    assert receta["app"] == "catflip"
    assert [s["op"] for s in receta["steps"]] == ["trim", "filter"]

    # La receta valida con el mismo validador que la web/CLI y reproduce el df
    steps = app_module.validate_recipe(receta)
    df_inicial = pd.read_csv(tmp_path / "datos.csv")
    df_final, _, _, _ = app_module.apply_recipe_df(df_inicial, steps)
    pd.testing.assert_frame_equal(df_final, session.df)


def test_save_recipe_sin_pasos_o_ruta_invalida(mcp):
    tmp_path, _, server = mcp
    _escribir_csv(tmp_path)
    data(call(server, "load_dataset", {"path": "datos.csv"}))

    assert "No hay pasos" in error_text(call(server, "save_recipe", {
        "path": "receta.catflip.json",
    }))
    data(call(server, "apply_operation", {
        "operation": "trim", "params": {"columns": ["Nombre"]},
    }))
    assert "fuera de la raíz" in error_text(call(server, "save_recipe", {
        "path": str(tmp_path.parent / "fuera.catflip.json"),
    }))
    assert "No existe el directorio" in error_text(call(server, "save_recipe", {
        "path": "no_existe/receta.catflip.json",
    }))
    assert "Falta 'path'" in error_text(call(server, "save_recipe", {"path": ""}))


# ── list_operations ────────────────────────────────────────────────────
def test_list_operations_devuelve_todo_el_registro_sin_dataset(mcp):
    _, _, server = mcp
    from operations import OPS

    res = data(call(server, "list_operations", {}))
    nombres = [o["name"] for o in res["operations"]]
    assert nombres == list(OPS)
    assert res["count"] == len(OPS)
    for op in res["operations"]:
        assert op["description"], op["name"]
        assert op["needs_right_dataset"] is (op["name"] == "merge")


# ── load_right_dataset y merge ─────────────────────────────────────────
def _escribir_csv_con(tmp_path, nombre, contenido):
    ruta = tmp_path / nombre
    ruta.write_text(contenido, encoding="utf-8")
    return ruta


def test_load_right_dataset_no_toca_el_pipeline_activo(mcp):
    tmp_path, session, server = mcp
    _escribir_csv_con(tmp_path, "datos.csv", CSV)
    _escribir_csv_con(tmp_path, "regiones.csv", RIGHT_CSV)
    data(call(server, "load_dataset", {"path": "datos.csv"}))
    data(call(server, "apply_operation", {
        "operation": "trim", "params": {"columns": ["Nombre"]},
    }))
    df_antes = session.df.copy()

    info = data(call(server, "load_right_dataset", {"path": "regiones.csv"}))
    assert info["rows"] == 3
    assert info["columns"] == 2
    assert info["column_names"] == ["Region", "Meta"]
    assert info["path"] == str(tmp_path / "regiones.csv")
    assert info["encoding"] is None
    # El dataset activo, su código y su historial quedan intactos
    pd.testing.assert_frame_equal(session.df, df_antes)
    assert session.op_history == [{"op": "trim", "params": {"columns": ["Nombre"]}}]
    assert session.right_source == str(tmp_path / "regiones.csv")


def test_load_right_dataset_valida_ruta_formato_y_tamano(mcp):
    tmp_path, session, server = mcp
    assert "fuera de la raíz" in error_text(call(server, "load_right_dataset", {
        "path": "../fuera.csv",
    }))
    _escribir_csv_con(tmp_path, "malo.txt", "a,b\n1,2\n")
    assert "Formato no soportado" in error_text(call(server, "load_right_dataset", {
        "path": "malo.txt",
    }))
    assert "No existe el archivo" in error_text(call(server, "load_right_dataset", {
        "path": "nope.csv",
    }))
    _escribir_csv_con(tmp_path, "regiones.csv", RIGHT_CSV)
    session.max_bytes = 5
    assert "supera el límite" in error_text(call(server, "load_right_dataset", {
        "path": "regiones.csv",
    }))
    assert session.right_df is None


def test_load_right_dataset_acepta_hoja_de_excel(mcp):
    tmp_path, _, server = mcp
    ruta = tmp_path / "libro.xlsx"
    with pd.ExcelWriter(ruta, engine="openpyxl") as xw:
        pd.DataFrame({"Otra": [1]}).to_excel(xw, sheet_name="Otra", index=False)
        pd.DataFrame({"Region": ["Norte"], "Meta": [120]}).to_excel(
            xw, sheet_name="Datos", index=False
        )
    info = data(call(server, "load_right_dataset", {
        "path": str(ruta), "sheet": "Datos",
    }))
    assert info["column_names"] == ["Region", "Meta"]
    assert info["rows"] == 1


def _cargar_par(server, tmp_path, right_csv=RIGHT_CSV, right_name="regiones.csv"):
    _escribir_csv_con(tmp_path, "base.csv", BASE_CSV)
    _escribir_csv_con(tmp_path, right_name, right_csv)
    data(call(server, "load_dataset", {"path": "base.csv"}))
    data(call(server, "load_right_dataset", {"path": right_name}))
    return str(tmp_path / right_name)


def test_merge_con_frame_derecho_actualiza_dataset_codigo_y_receta(mcp):
    tmp_path, session, server = mcp
    right_path = _cargar_par(server, tmp_path)
    params = {
        "left_on": "Region", "right_on": "Region",
        "how": "left", "suffixes": ["_x", "_y"],
    }
    res = data(call(server, "apply_operation", {
        "operation": "merge", "params": params,
    }))
    assert res["rows"] == 3
    assert res["column_names"] == ["Region", "Producto", "Ventas", "Meta"]
    assert res["steps"] == 1
    assert "df_right = pd.read_csv" in res["last_code"]
    assert "df.merge(df_right, how='left', on=['Region']" in res["last_code"]
    # El DataFrame derecho nunca entra en op_history: solo su nombre
    assert session.op_history == [{
        "op": "merge", "params": {**params, "right_name": right_path},
    }]
    codigo = data(call(server, "preview_code", {}))
    assert "df_right = pd.read_csv" in codigo["code"]
    assert "# merge" in codigo["code"]

    ruta_receta = tmp_path / "merge.catflip.json"
    receta_res = data(call(server, "save_recipe", {"path": str(ruta_receta)}))
    assert receta_res["steps"] == 1
    receta = json.loads(ruta_receta.read_text(encoding="utf-8"))
    paso = receta["steps"][0]
    assert paso["op"] == "merge"
    assert paso["params"]["right_name"] == right_path
    assert "right_df" not in paso["params"]
    assert app_module.validate_recipe(receta) == receta["steps"]
    # La receta reproduce el mismo df con el frame derecho
    df_final, _, _, _ = app_module.apply_recipe_df(
        pd.read_csv(tmp_path / "base.csv"), receta["steps"],
        right_df=session.right_df, right_code=session.right_code,
    )
    pd.testing.assert_frame_equal(df_final, session.df)


@pytest.mark.parametrize(
    "how,expected_rows",
    [("inner", 2), ("left", 3), ("right", 3), ("outer", 4)],
)
def test_merge_tipos_de_cruce(mcp, how, expected_rows):
    tmp_path, _, server = mcp
    _cargar_par(server, tmp_path)
    res = data(call(server, "apply_operation", {
        "operation": "merge",
        "params": {"left_on": "Region", "right_on": "Region", "how": how},
    }))
    assert res["rows"] == expected_rows
    assert f"how='{how}'" in res["last_code"]


def test_merge_claves_distintas_y_sufijos(mcp):
    tmp_path, _, server = mcp
    _cargar_par(server, tmp_path, RIGHT_RENAMED_CSV, "zonas.csv")
    res = data(call(server, "apply_operation", {
        "operation": "merge",
        "params": {"left_on": "Region", "right_on": "Zona", "how": "inner"},
    }))
    assert res["column_names"] == ["Region", "Producto", "Ventas", "Zona", "Meta"]
    assert "left_on=['Region'], right_on=['Zona']" in res["last_code"]
    assert res["rows"] == 2

    tmp_path2, _, server2 = mcp
    _cargar_par(server2, tmp_path2, RIGHT_OVERLAP_CSV, "overlap.csv")
    res2 = data(call(server2, "apply_operation", {
        "operation": "merge",
        "params": {
            "left_on": "Region", "right_on": "Region",
            "how": "inner", "suffixes": ["_izq", "_der"],
        },
    }))
    assert "Ventas_izq" in res2["column_names"]
    assert "Ventas_der" in res2["column_names"]
    assert "suffixes=['_izq', '_der']" in res2["last_code"]


def test_merge_fallida_no_deja_estado_parcial(mcp):
    tmp_path, session, server = mcp
    _cargar_par(server, tmp_path)
    df_antes = session.df.copy()
    codigo_antes = list(session.code_log)

    texto = error_text(call(server, "apply_operation", {
        "operation": "merge",
        "params": {"left_on": "NoExiste", "right_on": "Region", "how": "left"},
    }))
    assert "falló" in texto and "NoExiste" in texto
    pd.testing.assert_frame_equal(session.df, df_antes)
    assert session.code_log == codigo_antes
    assert session.op_history == []


def test_cargar_otro_frame_derecho_reemplaza_el_anterior(mcp):
    tmp_path, session, server = mcp
    _cargar_par(server, tmp_path)
    _escribir_csv_con(tmp_path, "otro.csv", "Region,Extra\nNorte,x\nSur,y\n")
    data(call(server, "load_right_dataset", {"path": "otro.csv"}))
    res = data(call(server, "apply_operation", {
        "operation": "merge",
        "params": {"left_on": "Region", "right_on": "Region", "how": "inner"},
    }))
    assert "Extra" in res["column_names"]
    assert "Meta" not in res["column_names"]


def test_reset_limpia_tambien_el_frame_derecho(mcp):
    tmp_path, session, server = mcp
    _cargar_par(server, tmp_path)
    session.reset()
    assert session.right_df is None
    assert session.right_source is None
    assert session.right_code is None


# ── Aislamiento del estado global de la app ────────────────────────────
def test_sesion_mcp_no_toca_el_estado_global_de_app(mcp):
    tmp_path, _, server = mcp
    _escribir_csv(tmp_path)
    app_module.current_df = None
    data(call(server, "load_dataset", {"path": "datos.csv"}))
    data(call(server, "apply_operation", {
        "operation": "trim", "params": {"columns": ["Nombre"]},
    }))
    assert app_module.current_df is None
    assert app_module.op_history == []


def test_arranque_sin_dependencias_explica_que_falta_y_sale_con_error():
    """El host recibe un mensaje claro si el intérprete no tiene las deps."""
    script = Path(__file__).resolve().parent.parent / "mcp_server.py"
    proc = subprocess.run(
        [sys.executable, "-S", str(script)],
        capture_output=True, text=True, timeout=30,
    )
    assert proc.returncode == 1
    assert "Cat_flip MCP no puede arrancar" in proc.stderr
    assert "requirements.txt" in proc.stderr
    assert "Traceback" not in proc.stderr


def test_raiz_por_defecto_sale_de_variable_de_entorno(tmp_path, monkeypatch):
    monkeypatch.setenv("CATFLIP_MCP_ROOT", str(tmp_path))
    sesion = CatflipSession()
    assert sesion.root == tmp_path.resolve()
    ruta = _escribir_csv(tmp_path)
    info = sesion.load_dataset(ruta)
    assert info["rows"] == 3
