#!/usr/bin/env python3
"""Servidor MCP local de Cat_flip (Model Context Protocol, transporte stdio).

Expone el motor de Cat_flip como herramientas para un host MCP (Claude
Desktop, Cursor, VS Code…): listar el catálogo `OPS`, cargar un dataset
y un frame derecho opcional para `merge`, aplicar operaciones (incluida
`merge`), describirlo, ver el código pandas generado, exportarlo y
guardar la receta `.catflip.json`. Reutiliza `read_table`, `OPS`,
`validate_recipe`, `df_to_xlsx_bytes` y `df_to_sql_script`: el resultado es
el mismo que el de la web y el CLI, sin `eval` ni código arbitrario.

Uso local (sin puerto ni red):
    python mcp_server.py

Configuración del host (ejemplo):
    {"command": "/ruta/al/repo/.venv/bin/python",
     "args": ["/ruta/al/repo/mcp_server.py"],
     "env": {"CATFLIP_MCP_ROOT": "/ruta/a/mis/datos"}}

El host no hereda el entorno virtual: usa la **ruta absoluta** del
intérprete que tiene `mcp` y `pandas` instalados, no `python` a secas.

Seguridad:
- **Raíz confinada:** toda ruta se resuelve y debe quedar dentro de
  `CATFLIP_MCP_ROOT` (por defecto, el directorio de trabajo). `..` y
  enlaces que salgan de la raíz se rechazan.
- **Tamaño máximo:** `CATFLIP_MAX_UPLOAD_MB` (200 MB por defecto), igual
  que la subida web.
- **Lista blanca de operaciones:** solo las de `operations.OPS`, incluida
  `merge`, que cruza con el frame derecho cargado por
  `load_right_dataset` (mismo contrato que `/upload_right` en la web).
- **Escritura atómica:** export y receta se escriben a `.tmp` y se
  renombran con `os.replace`; un fallo no deja archivos a medias.
- **Estado propio:** el servidor MCP tiene su propio dataset y pipeline;
  no toca el estado global de la app web.

Requiere el SDK oficial `mcp` (v2, `MCPServer`): `pip install mcp==2.4.1`.
"""
import io
import json
import os
import sys
from pathlib import Path


def _abortar_falta_dependencia(exc):
    """Mensaje legible para el host cuando el intérprete no tiene las deps."""
    paquete = exc.name or "dependencias"
    sys.stderr.write(
        f"Cat_flip MCP no puede arrancar: falta el paquete '{paquete}' "
        f"en {sys.executable}.\n"
        "Instálalo con ese mismo intérprete:\n"
        f"  {sys.executable} -m pip install -r requirements.txt -r requirements-dev.txt\n"
        "y configura el host MCP con la ruta absoluta de ese intérprete "
        "(por ejemplo .venv/bin/python), no con 'python' a secas.\n"
    )
    raise SystemExit(1)


try:
    import pandas as pd
    from mcp.server import MCPServer
    from mcp.server.mcpserver.exceptions import ToolError
except ModuleNotFoundError as exc:
    _abortar_falta_dependencia(exc)

import app as app_module
import formats
from operations import OPS

# Límite de lectura: mismo valor y variable de entorno que la subida web.
MAX_UPLOAD_MB = max(1, int(os.environ.get("CATFLIP_MAX_UPLOAD_MB", "200") or 200))

# Formatos de exportación y su extensión; mismos formatos que POST /export.
EXPORT_FORMATS = {
    "csv": ".csv",
    "tsv": ".tsv",
    "xlsx": ".xlsx",
    "parquet": ".parquet",
    "json": ".json",
    "sql": ".sql",
}


class _NamedFile(io.BytesIO):
    """BytesIO con `.filename`, la interfaz mínima que espera `read_table`."""

    def __init__(self, content, filename):
        super().__init__(content)
        self.filename = filename


# Descripción corta de cada operación para `list_operations` (el host MCP
# la usa al elegir herramienta; las claves deben cubrir todo `OPS`).
_OP_DESCRIPTIONS = {
    "unpivot": "Convierte columnas en filas (melt).",
    "pivot": "Crea una tabla pivote.",
    "split_column": "Separa una columna en varias por un delimitador.",
    "split_to_rows": "Separa valores por delimitador en varias filas.",
    "set_header": "Usa una fila como cabecera de columnas.",
    "drop_nulls": "Elimina filas con nulos.",
    "drop_duplicates": "Quita filas duplicadas.",
    "drop_rows": "Elimina filas del inicio o del final.",
    "trim": "Quita espacios al inicio y al final de columnas de texto.",
    "clean_newlines": "Reemplaza saltos de línea por espacios.",
    "change_case": "Cambia mayúsculas/minúsculas de una columna.",
    "replace": "Reemplaza un valor de texto.",
    "rename_column": "Renombra una columna.",
    "drop_column": "Elimina una columna.",
    "change_type": "Cambia el tipo de dato de una o varias columnas.",
    "regex_mask": "Enmascara o extrae datos con una expresión regular.",
    "concatenar_columnas": "Une columnas de texto en una nueva.",
    "reorder_columns": "Reordena las columnas.",
    "filter": "Filtra filas por una condición.",
    "sort": "Ordena filas por una columna.",
    "group_by": "Agrupa y agrega por columnas.",
    "merge": "Cruza con el frame derecho cargado por load_right_dataset.",
    "calculated_column": "Crea una columna con una expresión aritmética segura.",
    "detectar_outliers": "Detecta valores atípicos.",
    "sampling": "Toma una muestra de filas.",
}


class CatflipSession:
    """Estado de una sesión MCP: dataset vigente, código y receta.

    Aislado a propósito del estado global de `app.py`: el servidor MCP y la
    web pueden convivir en el mismo proceso sin pisarse.
    """

    def __init__(self, root=None, max_bytes=None):
        raiz = root if root is not None else os.environ.get("CATFLIP_MCP_ROOT", ".")
        self.root = Path(raiz).expanduser().resolve()
        if max_bytes is None:
            max_bytes = MAX_UPLOAD_MB * 1024 * 1024
        self.max_bytes = int(max_bytes)
        self.reset()

    def reset(self):
        self.df = None
        self.source = None
        self.code_log = []
        self.op_history = []
        self.right_df = None
        self.right_source = None
        self.right_code = None

    # ── Utilidades internas ────────────────────────────────────────────
    def _require_df(self):
        if self.df is None:
            raise ToolError("No hay datos cargados. Usa primero load_dataset(path).")

    def _resolve(self, raw, *, must_exist):
        """Ruta de usuario → absoluta dentro de `self.root` (o ToolError)."""
        if not isinstance(raw, str) or not raw.strip():
            raise ToolError("Ruta inválida: se espera una ruta de archivo (texto no vacío).")
        if "\x00" in raw:
            raise ToolError("Ruta inválida: contiene un byte nulo.")
        p = Path(raw).expanduser()
        if not p.is_absolute():
            p = self.root / p
        try:
            resuelta = p.resolve(strict=False)
        except (OSError, RuntimeError) as exc:
            raise ToolError(f"Ruta inválida: {raw} ({exc})") from None
        try:
            resuelta.relative_to(self.root)
        except ValueError:
            raise ToolError(
                f"Ruta fuera de la raíz permitida ({self.root}): {raw}. "
                "Usa una ruta dentro de la raíz o configura CATFLIP_MCP_ROOT."
            ) from None
        if must_exist and not resuelta.is_file():
            raise ToolError(f"No existe el archivo: {raw}")
        return resuelta

    def _summary(self, extra=None):
        """Resumen compacto del dataset vigente (sin volcar filas)."""
        df = self.df
        datos = {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            "column_names": [str(c) for c in df.columns],
            "dtypes": {str(c): str(df[c].dtype) for c in df.columns},
            "source": self.source,
            "steps": len(self.op_history),
        }
        if extra:
            datos.update(extra)
        return datos

    def _write_atomic(self, path, data):
        """Escribe `data` (bytes) de forma atómica: `.tmp` y `os.replace`."""
        tmp = path.with_name(path.name + ".tmp")
        try:
            tmp.write_bytes(data)
            os.replace(tmp, path)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise

    def _load_frame(self, path, sheet=None):
        """Lee un archivo dentro de la raíz → (ruta, df, expr, encoding)."""
        p = self._resolve(path, must_exist=True)
        if p.suffix.lower() not in formats.READ_EXTS:
            raise ToolError(
                f"Formato no soportado: {p.suffix or '(sin extensión)'}. "
                f"Usa {formats.read_plain()}."
            )
        try:
            tamano = p.stat().st_size
        except OSError as exc:
            raise ToolError(f"No se pudo leer el archivo: {path} ({exc})") from None
        if tamano > self.max_bytes:
            raise ToolError(
                f"El archivo supera el límite de {self.max_bytes // (1024 * 1024)} MB "
                f"({tamano} bytes)."
            )
        try:
            contenido = p.read_bytes()
            df, expr, encoding = app_module.read_table(
                _NamedFile(contenido, p.name), sheet=sheet
            )
        except ToolError:
            raise
        except Exception as exc:
            raise ToolError(f"No se pudo cargar '{path}': {exc}") from None
        return p, df, expr, encoding

    # ── Herramientas MCP ───────────────────────────────────────────────
    def list_operations(self):
        """Catálogo de operaciones disponibles para `apply_operation`."""
        operaciones = [
            {
                "name": name,
                "description": _OP_DESCRIPTIONS.get(name, ""),
                "needs_right_dataset": name == "merge",
            }
            for name in OPS
        ]
        return {"count": len(operaciones), "operations": operaciones}

    def load_dataset(self, path, sheet=None):
        """Carga un CSV/TSV/XLSX/XLS/XLSB/ODS/Parquet/JSON dentro de la raíz."""
        p, df, expr, encoding = self._load_frame(path, sheet=sheet)
        self.df = df
        self.source = str(p)
        self.code_log = [
            f"import pandas as pd\n\n# Cargar archivo\ndf = {expr}"
        ]
        self.op_history = []
        extra = {"path": str(p), "encoding": encoding}
        return self._summary(extra)

    def load_right_dataset(self, path, sheet=None):
        """Carga el frame derecho del cruce Join/Merge.

        No toca el dataset activo, su pipeline ni el código: solo sustituye
        el frame derecho, igual que `/upload_right` en la web.
        """
        p, df, expr, encoding = self._load_frame(path, sheet=sheet)
        self.right_df = df
        self.right_source = str(p)
        self.right_code = expr
        return {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            "column_names": [str(c) for c in df.columns],
            "dtypes": {str(c): str(df[c].dtype) for c in df.columns},
            "path": str(p),
            "encoding": encoding,
        }

    def apply_operation(self, operation, params=None):
        """Aplica una operación del registro OPS al dataset vigente."""
        self._require_df()
        if not isinstance(operation, str) or operation not in OPS:
            raise ToolError(
                f"Operación no reconocida: {operation!r}. "
                f"Disponibles: {', '.join(sorted(OPS))}."
            )
        if params is None:
            params = {}
        if not isinstance(params, dict):
            raise ToolError("El campo 'params' debe ser un objeto JSON.")
        if operation == "merge":
            if self.right_df is None:
                raise ToolError(
                    "La operación 'merge' necesita un frame derecho. "
                    "Usa primero load_right_dataset(path) con el segundo dataset."
                )
            # El DataFrame derecho va al handler, nunca a op_history/receta:
            # la receta guarda solo su nombre, igual que la web.
            handler_params = {
                **params,
                "right_df": self.right_df,
                "right_code": self.right_code,
            }
            history_params = {**params, "right_name": self.right_source}
        else:
            handler_params = params
            history_params = params
        handler = OPS[operation]
        try:
            df_nuevo, code = handler(self.df.copy(), handler_params)
        except Exception as exc:
            raise ToolError(f"La operación '{operation}' falló: {exc}") from None
        # Commit único: solo si el paso terminó bien cambia el estado.
        self.df = df_nuevo
        self.op_history.append({"op": operation, "params": history_params})
        self.code_log.append(f"# {operation}\n{code}")
        return self._summary({"last_code": code})

    def describe_dataset(self, sample_rows=5):
        """Esquema, tipos, nulos y unas filas de muestra del dataset."""
        self._require_df()
        if not isinstance(sample_rows, int) or sample_rows < 0 or sample_rows > 100:
            raise ToolError("sample_rows debe ser un entero entre 0 y 100.")
        info = app_module.df_to_json(self.df, max_rows=sample_rows)
        info["source"] = self.source
        info["steps"] = len(self.op_history)
        return info

    def preview_code(self):
        """Código pandas generado hasta ahora (carga + pasos aplicados)."""
        self._require_df()
        return {
            "code": "\n\n".join(self.code_log),
            "steps": len(self.op_history),
            "source": self.source,
        }

    def export_dataset(self, format="csv", path=None):  # noqa: A002 — nombre MCP
        """Exporta el dataset vigente a un archivo dentro de la raíz."""
        self._require_df()
        fmt = format.strip().lower() if isinstance(format, str) else ""
        if fmt not in EXPORT_FORMATS:
            raise ToolError(
                f"Formato de exportación no soportado: {format!r}. "
                f"Usa: {', '.join(EXPORT_FORMATS)}."
            )
        if path is None:
            raise ToolError("Falta 'path': ruta del archivo de salida.")
        p = self._resolve(path, must_exist=False)
        esperado = EXPORT_FORMATS[fmt]
        if p.suffix.lower() != esperado:
            raise ToolError(
                f"La ruta debe terminar en {esperado} para format='{fmt}': {path}"
            )
        if not p.parent.is_dir():
            raise ToolError(f"No existe el directorio de salida: {p.parent}")

        df = self.df
        try:
            if fmt == "xlsx":
                data = app_module.df_to_xlsx_bytes(df)
            elif fmt == "parquet":
                buf = io.BytesIO()
                df.to_parquet(buf, index=False)
                data = buf.getvalue()
            elif fmt == "json":
                data = df.to_json(
                    orient="records", date_format="iso", force_ascii=False
                ).encode("utf-8")
            elif fmt == "sql":
                data = app_module.df_to_sql_script(
                    df, app_module._sql_ident(p.stem)
                ).encode("utf-8")
            elif fmt == "tsv":
                data = df.to_csv(index=False, sep="\t").encode("utf-8")
            else:
                data = df.to_csv(index=False).encode("utf-8")
            self._write_atomic(p, data)
        except OSError as exc:
            raise ToolError(f"No se pudo escribir '{path}': {exc}") from None
        return {
            "path": str(p),
            "format": fmt,
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            "bytes": len(data),
        }

    def save_recipe(self, path):
        """Guarda la receta `.catflip.json` con los pasos aplicados."""
        self._require_df()
        if not self.op_history:
            raise ToolError("No hay pasos en la receta para guardar.")
        if path is None or (isinstance(path, str) and not path.strip()):
            raise ToolError("Falta 'path': ruta del archivo de receta.")
        p = self._resolve(path, must_exist=False)
        if not p.parent.is_dir():
            raise ToolError(f"No existe el directorio de salida: {p.parent}")
        receta = {
            "version": 1,
            "app": "catflip",
            "steps": [
                {"op": s["op"], "params": s["params"]} for s in self.op_history
            ],
        }
        try:
            app_module.validate_recipe(receta)
            data = json.dumps(receta, ensure_ascii=False, indent=2).encode("utf-8")
            self._write_atomic(p, data)
        except ValueError as exc:
            raise ToolError(f"Receta inválida: {exc}") from None
        except OSError as exc:
            raise ToolError(f"No se pudo escribir '{path}': {exc}") from None
        return {
            "path": str(p),
            "steps": len(receta["steps"]),
            "bytes": len(data),
        }


def build_server(session=None):
    """Crea el MCPServer con las ocho herramientas sobre una sesión."""
    session = session or CatflipSession()
    server = MCPServer(
        name="catflip",
        instructions=(
            "Herramientas locales de Cat_flip (ETL con pandas). Flujo típico: "
            "list_operations() → load_dataset(path) → describe_dataset() → "
            "apply_operation(op, params) → preview_code() → "
            "export_dataset(format, path) / save_recipe(path). Para 'merge' "
            "carga antes el segundo dataset con load_right_dataset(path). "
            "Todas las rutas deben quedar dentro de la raíz configurada."
        ),
    )

    @server.tool()
    def list_operations() -> dict:
        """Lista las operaciones disponibles para apply_operation.

        Devuelve nombre, descripción y si necesita frame derecho (`merge`).
        """
        return session.list_operations()

    @server.tool()
    def load_dataset(path: str, sheet: int | str | None = None) -> dict:
        """Carga un archivo (CSV, TSV, Excel, Parquet o JSON) dentro de la raíz.

        Devuelve filas, columnas, nombres y dtypes. `sheet` elige la hoja de
        Excel (número o nombre; por defecto la primera).
        """
        return session.load_dataset(path, sheet=sheet)

    @server.tool()
    def load_right_dataset(path: str, sheet: int | str | None = None) -> dict:
        """Carga el segundo dataset que usará apply_operation('merge', …).

        No cambia el dataset activo ni el pipeline. `sheet` elige la hoja de
        Excel (número o nombre; por defecto la primera).
        """
        return session.load_right_dataset(path, sheet=sheet)

    @server.tool()
    def apply_operation(operation: str, params: dict | None = None) -> dict:
        """Aplica una operación de Cat_flip (trim, filter, group_by, …) al dataset.

        `operation` debe ser un nombre exacto de list_operations() (p. ej.
        'trim', 'drop_column', 'change_type', 'filter', 'group_by', 'merge').
        Para 'merge' usa load_right_dataset(path) antes y pasa left_on,
        right_on, how y suffixes en `params`.
        Devuelve el resumen actualizado y el código pandas del paso.
        """
        return session.apply_operation(operation, params)

    @server.tool()
    def describe_dataset(sample_rows: int = 5) -> dict:
        """Describe el dataset vigente: columnas, tipos, nulos y muestra."""
        return session.describe_dataset(sample_rows=sample_rows)

    @server.tool()
    def preview_code() -> dict:
        """Devuelve el código pandas generado (carga y pasos aplicados)."""
        return session.preview_code()

    @server.tool()
    def export_dataset(format: str = "csv", path: str = "") -> dict:  # noqa: A002
        """Exporta el dataset vigente a csv, tsv, xlsx, parquet, json o sql.

        `path` es la ruta de salida dentro de la raíz y debe llevar la extensión
        del formato elegido (p. ej. format='xlsx', path='salida.xlsx').
        """
        return session.export_dataset(format=format, path=path)

    @server.tool()
    def save_recipe(path: str) -> dict:
        """Guarda la receta `.catflip.json` con los pasos aplicados."""
        return session.save_recipe(path)

    return server


def main():
    build_server().run("stdio")


if __name__ == "__main__":
    main()
