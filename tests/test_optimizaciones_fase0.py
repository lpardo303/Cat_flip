"""Tests de las optimizaciones de la Fase 0 (normalización JSON, XLSX, SQL).

Cada atajo debe dar EXACTAMENTE el mismo resultado que el camino anterior:

1. JSON: los registros planos se montan con `pd.DataFrame` (sin
   `pd.json_normalize`); los anidados siguen por el camino clásico.
2. XLSX: `df_to_xlsx_bytes` escribe OOXML directo; calamine, openpyxl y
   `/export` deben leer los mismos datos y tipos que `to_excel`.
3. SQL: `_sql_column_literals` por columna debe coincidir celda a celda con
   `_sql_literal` (el camino viejo) y el script debe ejecutarse en SQLite.
"""
import io
import sqlite3
from pathlib import Path

import openpyxl
import pandas as pd
import pytest

import app as app_module
from app import _sql_column_literals, _sql_literal, df_to_sql_script, df_to_xlsx_bytes, read_table

RAIZ = Path(__file__).resolve().parent.parent
FIXTURES = RAIZ / "tests" / "fixtures"


class _ArchivoConNombre(io.BytesIO):
    def __init__(self, contenido, filename="datos.json"):
        super().__init__(contenido)
        self.filename = filename


def _legacy_json_df(texto, orient="records", lines=False):
    """Camino anterior a la Fase 0: read_json → to_dict → json_normalize."""
    args = {"orient": orient}
    if lines:
        args["lines"] = True
    df = pd.read_json(io.StringIO(texto), **args)
    return pd.json_normalize(df.to_dict(orient="records"))


# ── 1. Normalización JSON ─────────────────────────────────────────────
def test_json_plano_coincide_con_json_normalize():
    texto = (FIXTURES / "ventas.json").read_text(encoding="utf-8")
    df, _, _ = read_table(_ArchivoConNombre(texto.encode("utf-8"), "ventas.json"))
    esperado = _legacy_json_df(texto)
    pd.testing.assert_frame_equal(df, esperado)


@pytest.mark.parametrize(
    "texto",
    [
        # Listas en la celda: el atajo no debe explotarlas ni romperlas
        '[{"a": 1, "tags": ["x", "y"]}, {"a": 2, "tags": []}]',
        # Claves ausentes y null → NaN; texto vacío → nulo (normalize_read_nulls)
        '[{"a": 1, "b": null, "c": "x"}, {"a": 2, "c": "   "}]',
        '[{"a": 1, "b": ""}, {"a": 2, "b": "null"}]',
        # Columnas con acentos/ñ y booleanos
        '[{"Nombre": "Ana Muñiz", "ok": true}, {"Nombre": "Luis", "ok": false}]',
    ],
)
def test_json_plano_casos_limite_coincide_con_el_camino_clasico(texto):
    df, _, _ = read_table(_ArchivoConNombre(texto.encode("utf-8")))
    esperado = _legacy_json_df(texto)
    # El camino clásico no pasa normalize_read_nulls; comparar contra la versión
    # normalizada para aislar el atajo de normalización.
    from operations import normalize_read_nulls

    pd.testing.assert_frame_equal(df, normalize_read_nulls(esperado))


def test_ndjson_plano_coincide_con_el_camino_clasico():
    texto = '{"a":1,"b":"x"}\n{"a":2,"b":"y"}'
    df, _, _ = read_table(_ArchivoConNombre(texto.encode("utf-8"), "lineas.json"))
    esperado = _legacy_json_df(texto, lines=True)
    from operations import normalize_read_nulls

    pd.testing.assert_frame_equal(df, normalize_read_nulls(esperado))


def test_json_anidado_sigue_aplanando_por_el_camino_clasico():
    contenido = (FIXTURES / "anidado.json").read_bytes()
    texto = contenido.decode("utf-8")
    df, expr, _ = read_table(_ArchivoConNombre(contenido, "anidado.json"))
    assert "Contacto.Ciudad" in df.columns
    assert "json_normalize" in expr
    from operations import normalize_read_nulls

    pd.testing.assert_frame_equal(
        df, normalize_read_nulls(_legacy_json_df(texto))
    )


# ── 2. Exportación XLSX ───────────────────────────────────────────────
def _df_mixto():
    return pd.DataFrame({
        "Nombre": ["Ana López", "Luis Pérez", " Marta ", "A&B <C>", 'Con "comillas"'],
        "Edad": [30, 41, 25, 0, -7],
        "Salario": [2500.5, 3200.0, float("nan"), float("inf"), 0.0],
        "Activo": [True, False, True, False, True],
        "Fecha": pd.to_datetime(
            ["2024-01-31", "2024-02-29 13:45:12", "2025-06-01", "2024-12-31 23:59:59", "2020-02-29"],
            format="mixed",
        ),
    })


def test_xlsx_roundtrip_con_calamine_conserva_datos_y_tipos():
    original = _df_mixto()
    leido = pd.read_excel(io.BytesIO(df_to_xlsx_bytes(original)), engine="calamine")
    pd.testing.assert_frame_equal(leido, original, check_dtype=False)
    for columna in ("Nombre", "Edad", "Salario", "Activo", "Fecha"):
        assert str(leido[columna].dtype) == str(original[columna].dtype), columna


def test_xlsx_lo_abre_openpyxl_con_los_mismos_valores():
    original = pd.DataFrame({"A": ["x&y", "", "ñ"], "B": [1, 2, 3]})
    libro = openpyxl.load_workbook(io.BytesIO(df_to_xlsx_bytes(original)))
    hoja = libro.active
    assert hoja["A1"].value == "A"
    assert hoja["A2"].value == "x&y"
    assert hoja["A4"].value == "ñ"
    assert [hoja[f"B{i}"].value for i in (2, 3, 4)] == [1, 2, 3]


def test_xlsx_sin_filas_solo_tiene_encabezados():
    original = pd.DataFrame({"a": pd.Series([], dtype="int64"), "b": pd.Series([], dtype="object")})
    leido = pd.read_excel(io.BytesIO(df_to_xlsx_bytes(original)), engine="calamine")
    assert list(leido.columns) == ["a", "b"]
    assert len(leido) == 0


def test_xlsx_columnas_no_texto_y_object_mixto():
    # Encabezados numéricos (vienen de .xlsb) y columna object con tipos varios
    original = pd.DataFrame({
        1: ["t", None, "ñ"],
        2: [3, 4.0, float("nan")],
        "mixta": ["texto", 7, None],
    })
    leido = pd.read_excel(io.BytesIO(df_to_xlsx_bytes(original)), engine="calamine")
    assert len(leido) == 3
    assert list(leido.columns) == [1, 2, "mixta"]
    assert leido.iloc[0, 0] == "t" and leido.iloc[0, 1] == 3
    assert leido.iloc[1, 2] == 7
    assert pd.isna(leido.iloc[2, 2])


def test_xlsx_cli_usa_el_escritor_nuevo(tmp_path):
    import cli

    original = _df_mixto()
    destino = tmp_path / "salida.xlsx"
    cli._write_output(original, destino)
    leido, _, _ = cli._load_frame(destino)
    pd.testing.assert_frame_equal(leido, original, check_dtype=False)


def test_export_xlsx_por_http_es_legible(client):
    resp = client.post(
        "/upload",
        data={
            "file": (
                io.BytesIO(b"Nombre,Edad\nAna,30\nLuis,41\n"),
                "datos.csv",
            )
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200, resp.get_json()
    resp = client.post("/export", json={"format": "xlsx", "filename": "salida"})
    assert resp.status_code == 200
    leido = pd.read_excel(io.BytesIO(resp.data), engine="calamine")
    assert list(leido.columns) == ["Nombre", "Edad"]
    assert leido["Nombre"].tolist() == ["Ana", "Luis"]


# ── 3. Exportación SQL ────────────────────────────────────────────────
def _df_sql():
    return pd.DataFrame({
        "texto": ["O'Connor", "  Ana ", "", None],
        "entero": pd.Series([1, -2, 0, None], dtype="Int64"),
        "flotante": [1.5, float("nan"), float("inf"), -3.25],
        "booleano": pd.Series([True, False, None, True], dtype="boolean"),
        "fecha": pd.to_datetime(["2026-01-05 10:00:00", None, "2026-12-31", "2024-02-29 23:59:59"], format="mixed"),
        "mezcla": ["x", 7, None, ["lista"]],
    })


def test_sql_literales_vectorizados_igual_que_celda_a_celda():
    df = _df_sql()
    for columna in df.columns:
        esperado = [_sql_literal(v) for v in df[columna]]
        assert _sql_column_literals(df[columna]) == esperado, columna


def test_sql_literales_float_y_entero_exactos():
    df = pd.DataFrame({"f": [0.1, -0.0, 1e20], "i": [2**60, -2**60, 0]})
    for columna in df.columns:
        assert _sql_column_literals(df[columna]) == [
            _sql_literal(v) for v in df[columna]
        ]


def test_sql_script_sigue_ejecutando_en_sqlite():
    df = pd.DataFrame({
        "Nombre": ["O'Connor", "Luis", None],
        "Edad": [25, 30, None],
        "Activo": [True, False, True],
        "Fecha": pd.to_datetime(["2026-01-05", None, "2026-03-15"]),
    })
    script = df_to_sql_script(df, "resultado", batch=2)
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(script)
        filas = con.execute(
            'SELECT "Nombre", "Edad", "Activo", "Fecha" FROM "resultado" ORDER BY rowid'
        ).fetchall()
    finally:
        con.close()
    assert filas[0][0] == "O'Connor" and filas[0][1] == 25 and filas[0][2] == 1
    assert filas[0][3].startswith("2026-01-05")
    assert filas[2] == (None, None, 1, "2026-03-15 00:00:00")


def test_sql_script_columnas_vacias_y_sin_filas():
    vacio = pd.DataFrame({"a": pd.Series([], dtype="int64")})
    assert "INSERT INTO" not in df_to_sql_script(vacio, "t")
    con_filas = pd.DataFrame(index=range(2))
    script = df_to_sql_script(con_filas, "t", batch=1)
    assert script.count("INSERT INTO") == 2
    assert "()" in script
