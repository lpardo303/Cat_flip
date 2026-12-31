from flask import Flask, render_template, request, jsonify, send_file, Response, make_response, has_request_context
import pandas as pd
import csv
import datetime
import io
import os
import re
import json
import base64
import secrets
import threading
import time
import urllib.error
import urllib.request
import zipfile
from urllib.parse import urlsplit

# Formatos de entrada: única fuente de verdad (la usan también cli.py y la
# plantilla, que recibe este módulo como contexto Jinja).
import formats

# i18n mínimo: español fuente, catálogo inglés en static/i18n/en.json.
import i18n

# Temas visuales (Aurora y Solar), libres para todos: /themes y
# /themes/<id>.css, sin licencia ni gating
import themes as themes_pkg

# Auto-update: detección del formato, descarga, verificación e instalación
# (Flatpak nunca se auto-reemplaza; ver updater.py).
import updater

# Biblioteca local de recetas guardadas y plantillas integradas de limpieza
import recipes

# Conectores reales: lógica pura + driver opcional
# (psycopg / boto3 / google-cloud-bigquery)
from connectors import (
    ConnectorError,
    clean_bq_params,
    clean_conn_params,
    clean_import_limit,
    clean_s3_params,
    export_to_bigquery,
    export_to_postgres,
    export_to_s3,
    import_from_bigquery,
    import_from_postgres,
    import_from_s3,
    test_bq_connection,
    test_connection,
    test_s3_connection,
)

from operations import (
    OPS,
    NUL_REGEX,
    COLUMNA_ORIGEN,
    consolidate_batch,
    detect_pii_columns,
    detect_type_suggestions,
    normalize_read_nulls,
    validate_rules,
    validate_schema,
    validate_template_columns,
)

app = Flask(__name__)

# ── SEGURIDAD DEL SERVIDOR LOCAL ───────────────────────────────────────
# El servidor solo escucha en 127.0.0.1, pero cualquier proceso local o
# cualquier página web del navegador puede intentar hablar con él. Tres
# puertas antes de tocar una ruta:
#   1. Host: solo localhost / 127.0.0.1 / ::1 (corta DNS rebinding).
#   2. Origin: si viene, debe ser el mismo servidor local.
#   3. Token por arranque: cabecera `X-Catflip-Token`; el índice lo inyecta
#      en la página desde HTML (mismo origen), así que una web ajena no
#      puede leerlo. La raíz `/` y los ficheros estáticos no lo exigen.
# El token se puede fijar con CATFLIP_TOKEN (tests y smoke de paquetes); en
# uso normal se genera uno nuevo en cada arranque.
APP_TOKEN = os.environ.get("CATFLIP_TOKEN", "").strip() or secrets.token_urlsafe(32)

# Límite de subida: 200 MB por defecto, ajustable con CATFLIP_MAX_UPLOAD_MB.
MAX_UPLOAD_MB = max(1, int(os.environ.get("CATFLIP_MAX_UPLOAD_MB", "200") or 200))
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

_LOCAL_HOSTNAMES = {"localhost", "127.0.0.1", "::1"}
# `theme_css` se sirve a un <link rel="stylesheet"> del front, que no puede
# mandar la cabecera X-Catflip-Token: sin esto Aurora/Solar nunca cargaban.
_RUTAS_SIN_TOKEN = {"index", "static", "theme_css"}


def _host_name(host_header):
    """Nombre de host de una cabecera Host (sin puerto), en minúsculas."""
    host = (host_header or "").strip().lower()
    if host.startswith("["):
        fin = host.find("]")
        if fin == -1:
            return None
        nombre = host[1:fin]
        resto = host[fin + 1:]
    else:
        nombre, _, puerto = host.partition(":")
        resto = ":" + puerto if puerto else ""
    if resto:
        if not resto.startswith(":") or not resto[1:].isdigit():
            return None
    return nombre or None


def _host_permitido(host_header):
    return _host_name(host_header) in _LOCAL_HOSTNAMES


def _origin_permitido(origin, host_header):
    """Origin debe ser http:// y exactamente el mismo host local de la petición."""
    try:
        parts = urlsplit(origin)
    except ValueError:
        return False
    if parts.scheme != "http" or parts.username or parts.password or parts.path not in ("", "/"):
        return False
    if parts.query or parts.fragment:
        return False
    if (parts.hostname or "").lower() not in _LOCAL_HOSTNAMES:
        return False
    # Mismo puerto que el Host de la petición (si viene).
    return parts.netloc.lower() == (host_header or "").strip().lower()


@app.before_request
def _idioma_peticion():
    """Fija el idioma de la petición (?lang= → cookie → Accept-Language → es)."""
    i18n.set_lang(i18n.lang_from_request(request))


@app.teardown_request
def _limpiar_idioma(_exc):
    i18n.reset_lang()


@app.after_request
def _traducir_mensajes_backend(response):
    """Traduce al inglés los mensajes visibles de las respuestas JSON."""
    if i18n.current_lang() != "en" or not response.is_json:
        return response
    payload = response.get_json(silent=True)
    if not isinstance(payload, dict):
        return response
    changed = False
    for key in ("error", "message", "update_hint"):
        value = payload.get(key)
        if isinstance(value, str):
            translated = i18n.translate_message(value)
            if translated != value:
                payload[key] = translated
                changed = True
    if changed:
        response.set_data(json.dumps(payload, ensure_ascii=False))
    return response


@app.before_request
def _guardia_servidor_local():
    """Host local, Origin local y token por arranque en todas las rutas."""
    if not _host_permitido(request.host):
        return jsonify({
            "error": "Host no permitido: Cat_flip solo acepta peticiones a localhost / 127.0.0.1."
        }), 400
    origin = request.headers.get("Origin")
    if origin and not _origin_permitido(origin, request.host):
        return jsonify({
            "error": "Origen no permitido: la petición no viene de este servidor local."
        }), 403
    if request.endpoint in _RUTAS_SIN_TOKEN:
        return None
    enviado = request.headers.get("X-Catflip-Token", "") or ""
    if not secrets.compare_digest(enviado, APP_TOKEN):
        return jsonify({
            "error": "Token de sesión ausente o inválido. Abre la app en http://127.0.0.1:5050."
        }), 403
    return None


@app.errorhandler(413)
def _demasiado_grande(_error):
    """413 con mensaje accionable en vez de la página HTML de Werkzeug."""
    limite_mb = max(1, int(app.config.get("MAX_CONTENT_LENGTH", 0)) // (1024 * 1024))
    return jsonify({
        "error": (
            f"El archivo o la petición supera el límite de {limite_mb} MB. "
            "Divide el archivo o arranca con CATFLIP_MAX_UPLOAD_MB=<MB>."
        )
    }), 413


# Caracteres peligrosos en un nombre de descarga: controles, separadores de
# ruta y reservados de Windows. Se sustituyen por «_» y se corta a 100.
_NOMBRE_PELIGROSO = re.compile(r'[\x00-\x1f\x7f/\\:*?"<>|]')


def nombre_descarga(raw, por_defecto):
    """Nombre de fichero seguro para `send_file(download_name=...)`.

    Usa solo el basename (tras normalizar '\\'), sustituye caracteres
    peligrosos, quita puntos/espacios de los extremos y rechaza vacío, «.»
    y «..». Un valor no texto cae al nombre por defecto.
    """
    if not isinstance(raw, str):
        return por_defecto
    nombre = raw.replace("\\", "/").rsplit("/", 1)[-1]
    nombre = _NOMBRE_PELIGROSO.sub("_", nombre).strip(" .")
    if not nombre or nombre in (".", "..") or set(nombre) <= {"."}:
        return por_defecto
    return nombre[:100].strip(" .") or por_defecto


def _json_objeto(permitir_vacio=False):
    """Lee el cuerpo JSON y exige un objeto. → (data, respuesta_error|None)."""
    if permitir_vacio and not request.get_data(cache=True):
        return {}, None
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify({
            "error": "Cuerpo JSON inválido: se espera un objeto JSON."
        }), 400)
    return data, None


# Almacenamiento temporal en memoria
current_df = None
history = []  # Para undo
code_log = []  # Log de código generado
op_history = []  # Pasos estructurados {op, params} para el linaje (F3.3)
# Pila de rehacer: cada entrada es (snapshot_df, code_frag, op_step) popeados
# por /undo. Se vacía en cualquier avance del pipeline (op nueva, upload,
# receta) — semántica estándar de redo: solo se rehace lo último deshecho.
redo_history = []
# Reglas de validación de esquema — SOLO anotan: no transforman el df y no
# entran en la receta ni en el script. Se limpian al cargar un archivo
# nuevo; las violaciones se recalculan on-demand contra el df vigente.
schema_rules = []
# Tiempo por paso (barra de benchmark del roadmap): paralelo a
# `op_history` — se trunca en cada avance y se rebana con zip al leer, así
# un undo deja el valor disponible para que /redo lo recupere idéntico y
# una op nueva descarta la cola de rehacer. Nunca entra en la receta ni
# en el linaje.
step_ms = []

# Frame derecho para el cruce Join/Merge (op #19): fuente independiente del
# pipeline (no participa en undo) más su expresión de carga para el script.
right_df = None
right_name = ""
right_code = ""

def _celda_json(value):
    """Valor de una celda listo para el front.

    Nulos reales como JSON null (Bug 4): el front los pinta con la etiqueta
    "null" tenue. Antes fillna("") los ocultaba como celda vacía
    indistinguible de un string vacío legítimo.

    Un JSON anidado deja listas/objetos dentro de la celda; `pd.isna` sobre
    una lista devuelve un array y el `if` reventaba con «truth value of an
    array is ambiguous». Se serializan como texto JSON, que es lo que el grid
    y las operaciones de texto pueden manejar; el DataFrame conserva la
    estructura para las exportaciones.
    """
    if pd.api.types.is_list_like(value):
        return json.dumps(value, ensure_ascii=False, default=str)
    return None if pd.isna(value) else str(value)


def df_to_json(df, max_rows=5000):
    """Convierte DataFrame a JSON seguro para el frontend.

    `max_rows=5000` (antes 500): el grid virtualiza el render (F3.6), así
    que el preview puede ampliarse sin coste de DOM. `truncated` marca si
    el dataset tiene MÁS filas que este tope.
    """
    preview = df.head(max_rows)

    # Clasificar cada columna en una categoría semántica para los badges del UI
    def classify_dtype(series):
        dt = series.dtype
        if pd.api.types.is_bool_dtype(dt):
            return "BOOL"
        if pd.api.types.is_datetime64_any_dtype(dt):
            return "DATE"
        if pd.api.types.is_integer_dtype(dt):
            return "INT"
        if pd.api.types.is_float_dtype(dt):
            return "FLOAT"
        return "STR"

    rows = [[_celda_json(v) for v in row]
            for row in preview.itertuples(index=False, name=None)]

    return {
        "columns": list(df.columns),
        "dtypes": {col: classify_dtype(df[col]) for col in df.columns},
        "nulls": {col: int(df[col].isna().sum()) for col in df.columns},
        "total_rows": len(df),
        "data": rows,
        "shape": [len(df), len(df.columns)],
        "truncated": len(df) > max_rows
    }

@app.route("/")
def index():
    # `fmt` → la plantilla deriva de ahí los `accept=` y los textos de formato:
    # ninguna extensión se escribe a mano en HTML ni en JS.
    lang = i18n.current_lang()
    resp = make_response(render_template(
        "index.html",
        fmt=formats,
        token=APP_TOKEN,
        lang=lang,
        catalog=i18n.catalog_for(lang),
        t=i18n.tr,
    ))
    # `?lang=en|es` fija la cookie para que las siguientes peticiones (API,
    # recarga sin query) usen el mismo idioma que la plantilla.
    if i18n.normalize_lang(request.args.get("lang")):
        resp.set_cookie(
            i18n.COOKIE_NAME,
            lang,
            max_age=i18n.COOKIE_MAX_AGE,
            path="/",
            samesite="Lax",
        )
    return resp

# Separadores candidatos de CSV. El orden es el desempate de la regla de
# consistencia ("," gana a ";" — conserva el comportamiento histórico).
_DELIM_CANDIDATES = ",;\t|"


def _detect_delimiter(text):
    """Detecta el separador de un CSV: coma, punto y coma, tab o pipe.

    1) `csv.Sniffer` con lista blanca de candidatos: respeta las comillas
       (un ';' o ',' dentro de "..." no cuenta como separador).
    2) Fallback si el Sniffer no puede decidir (pocas líneas, filas
       irregulares): regla de consistencia — candidato con conteo >0 y el
       MISMO número de apariciones en ≥60% de las líneas no vacías; gana la
       mejor consistencia (desempate por orden: ',' antes que ';').
    3) Último recurso: máximo conteo total (generaliza la regla histórica
       conteo(',') vs conteo(';')). Sin apariciones → ',' (default).
    """
    sample = text[:65536]
    try:
        return csv.Sniffer().sniff(sample, delimiters=_DELIM_CANDIDATES).delimiter
    except csv.Error:
        pass
    lines = [ln for ln in sample.splitlines() if ln.strip()]
    if len(lines) < 2:
        return ","
    scores = {}
    for cand in _DELIM_CANDIDATES:
        counts = [ln.count(cand) for ln in lines]
        top = max(counts)
        scores[cand] = (sum(1 for c in counts if c == top) / len(lines)
                        if top else 0.0)
    qualified = [c for c in _DELIM_CANDIDATES if scores[c] >= 0.6]
    if qualified:
        # max() con empate se queda con el primero → orden ',':\t|
        return max(qualified, key=lambda c: scores[c])
    totals = {c: sum(ln.count(c) for ln in lines) for c in _DELIM_CANDIDATES}
    best_c, best_n = max(totals.items(), key=lambda kv: kv[1])
    return best_c if best_n else ","


# ── JSON de entrada ──────────────────────────────────────────────────────
# Un `.json` puede venir en cinco formas y pandas adivina mal algunas (un
# objeto indexado se convertía en columnas si se le pasaba `orient='records'`),
# así que la estructura se decide aquí y el `orient` va explícito tanto en la
# lectura como en el código exportado.

def _detect_json_orient(obj):
    """Orientación pandas de un JSON ya parseado (records/columns/index/values)."""
    if isinstance(obj, list):
        if not obj:
            raise ValueError("El JSON no contiene registros.")
        if all(isinstance(x, dict) for x in obj):
            return "records"
        if all(isinstance(x, list) for x in obj):
            return "values"
        raise ValueError(
            "JSON no soportado: el array mezcla objetos y valores. "
            "Usa un array de objetos o un array de filas."
        )
    if isinstance(obj, dict):
        if not obj:
            raise ValueError("El JSON no contiene registros.")
        if all(isinstance(v, list) for v in obj.values()):
            return "columns"  # {"col": [valores]}
        if all(isinstance(v, dict) for v in obj.values()):
            return "index"  # {"fila": {"col": valor}}
        raise ValueError(
            "JSON no soportado: el objeto mezcla listas y objetos. "
            'Usa {"columna": [valores]} o envuelve el registro en un array: '
            '[{...}].'
        )
    raise ValueError(
        "JSON no soportado: la raíz debe ser un array de objetos, un objeto "
        'de columnas ({"col": [...]}) o un objeto de filas ({"fila": {...}}).'
    )


def _is_flat_records(registros):
    """True si son registros planos (sin objetos anidados que aplanar).

    `pd.json_normalize` es el camino lento (~3× el coste de construir el
    DataFrame, medido en la Fase 0): para registros sin dicts dentro basta
    `pd.DataFrame(registros)`, que da el mismo resultado. Listas como celda
    se conservan tal cual en ambos caminos, así que no impiden el atajo.
    """
    return all(
        isinstance(r, dict) and all(not isinstance(v, dict) for v in r.values())
        for r in registros
    )


def _read_json(text):
    """Lee un JSON de texto y devuelve (df, orient, lines).

    Soporta las cuatro orientaciones de pandas más NDJSON (un objeto por
    línea, que es lo que exportan muchas APIs y herramientas de logs): si el
    documento entero no parsea, se reintenta línea a línea.

    Los registros planos evitan `pd.json_normalize` (camino rápido de la
    Fase 0); los anidados conservan el aplanado clásico (objetos → columnas
    con punto) y el resto de orientaciones siguen con `pd.read_json`.
    """
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as error:
        registros = _json_lines(text)
        if registros is None:
            raise ValueError(
                f"JSON inválido: {error.msg} (línea {error.lineno}, "
                f"columna {error.colno})."
            ) from None
        if _is_flat_records(registros):
            return pd.DataFrame(registros), "records", True
        df = pd.read_json(io.StringIO(text), lines=True)
        return pd.json_normalize(df.to_dict(orient="records")), "records", True
    orient = _detect_json_orient(obj)
    if orient == "records" and _is_flat_records(obj):
        return pd.DataFrame(obj), orient, False
    df = pd.read_json(io.StringIO(text), orient=orient)
    return pd.json_normalize(df.to_dict(orient="records")), orient, False


def _json_lines(text):
    """Filas de un NDJSON (una por línea), o None si no lo es."""
    lineas = [ln for ln in text.splitlines() if ln.strip()]
    if len(lineas) < 2:
        return None
    try:
        registros = [json.loads(ln) for ln in lineas]
    except json.JSONDecodeError:
        return None
    return registros if all(isinstance(r, dict) for r in registros) else None


# Cola que encadena la expresión de carga con la normalización de nulos
# (Bug 4 al cargar): el código generado y el script exportado deben
# reproducir el MISMO df que quedó en memoria, celda de solo espacios incluida.
_NULLS_TAIL = (
    f".replace(r'{NUL_REGEX}', float('nan'), regex=True)"
    "  # vacíos/solo-espacios → nulo real (Bug 4)"
)


def excel_engine(filename):
    """Motor explícito de pandas para hojas de cálculo: `calamine`, siempre.

    Un solo motor para `.xlsx`, `.xls`, `.xlsb` y `.ods`, fijado a propósito
    en vez de dejar que lo elija pandas: el default de `.xlsx` es hoy
    `openpyxl` y va a cambiar, y `.ods`/`.xlsb` pedirían `odf`/`pyxlsb`. Sin
    fijarlo, el mismo archivo se leería con un motor distinto según la versión
    de pandas (y el script exportado dejaría de reproducir la carga).

    Se eligió calamine midiendo: sobre 50.000×8 idéntico en columnas, dtypes
    y valores que openpyxl (fechas, horas, booleanos, enteros >2^53, errores
    de fórmula, combinadas, encabezados raros), 7× más rápido (0,8 s frente a
    6,0 s) y además lee cuadernos con hoja de gráfico, que hacen fallar a
    openpyxl 3.1.5. Coste: ~25 % más de pico de memoria al leer.

    `openpyxl` sigue siendo dependencia porque es quien **escribe** `.xlsx`
    (`to_excel`); aquí solo cambia la lectura. Este es el único interruptor:
    devolver `"openpyxl"` para `.xlsx` revierte al comportamiento anterior.
    """
    return "calamine"


def read_table(file, sheet=None):
    """Lee un archivo de entrada y devuelve (df, expresión pandas, encoding).

    La expresión es el RHS listo para el código generado: en /upload se usa
    como `df = <expr>` y en el cruce como `df_right = <expr>`. El formato lo
    valida el endpoint que llama; aquí se autodetecta el separador del CSV
    (`,`, `;`, `\t`, `|` vía _detect_delimiter), la codificación (UTF-8 si el
    decode pasa; si no, charset-normalizer) o se lee la hoja de Excel.

    `encoding` es la codificación no-utf8 detectada (ej. 'cp1252') o None.
    El script exportado la incluye para reproducir la misma carga. Fallback:
    latin-1 (nunca lanza UnicodeDecodeError) si la detección no sirve.

    `sheet`: hoja de Excel. None (default) = comportamiento histórico:
    se lee `request.form['sheet']` si hay contexto Flask; sin contexto
    (modo CLI, cli.py) → hoja 0. El CLI puede pasarla explícita (--sheet).
    """
    low = file.filename.lower()
    if low.endswith(formats.TEXT_EXTS):
        content = file.read()
        file.seek(0)
        encoding = None
        try:
            # utf-8 estricto: si el decode pasa, no se toca nada (caso normal)
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            # CSV en latin-1/cp1252: sin esto, pandas lanza UnicodeDecodeError
            # y el upload entero devolvía 500 con texto mojibake o error críptico.
            from charset_normalizer import detect
            detected = detect(content) or {}
            encoding = (detected.get("encoding") or "latin-1")
            # charset-normalizer confunde las familias windows-125x entre sí
            # (empate real: el byte 0xF1 es 'ñ' en cp1252 y 'ń' en cp1250).
            # Este público escribe en español → se normaliza la familia 125x
            # a cp1252, el mapeo correcto para acentos españoles; el resto de
            # familias (shift_jis, koi8-r…) se respeta tal cual.
            if re.fullmatch(r"(?:windows|cp|ibm)?-?125[0-9]", encoding.lower().replace("_", "-")):
                encoding = "cp1252"
            try:
                text = content.decode(encoding)
            except (UnicodeDecodeError, LookupError):
                encoding = "latin-1"  # decode total: latin-1 mapea todo byte
                text = content.decode("latin-1")
        sep = _detect_delimiter(text)
        if encoding:
            df = normalize_read_nulls(
                pd.read_csv(io.StringIO(text), sep=sep, encoding=encoding)
            )
            return (
                df,
                f"pd.read_csv({file.filename!r}, sep={sep!r}, encoding={encoding!r})"
                + _NULLS_TAIL,
                encoding,
            )
        df = normalize_read_nulls(pd.read_csv(io.StringIO(text), sep=sep))
        return df, f"pd.read_csv({file.filename!r}, sep={sep!r})" + _NULLS_TAIL, None
    if low.endswith(".parquet"):
        # Parquet trae los tipos puestos y no tiene hojas ni codificación: se
        # lee tal cual, con la misma normalización de vacíos que CSV/Excel
        # para que una celda de solo espacios no burle el resto del pipeline.
        df = normalize_read_nulls(pd.read_parquet(file))
        return df, f"pd.read_parquet({file.filename!r})" + _NULLS_TAIL, None
    if low.endswith(".json"):
        content = file.read()
        file.seek(0)
        try:
            # utf-8-sig: un BOM al inicio (export de Excel/Windows) rompe el
            # parseo si se decodifica como utf-8 puro.
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError(
                "JSON no legible: el archivo debe estar en UTF-8 "
                "(un .json de otra codificación no es JSON válido)."
            ) from None
        # Objetos anidados → columnas con punto (Direccion.Ciudad). Las listas
        # se quedan como celda: no se explotan filas por debajo del usuario.
        # El aplanado ocurre dentro de _read_json (con atajo si son planos).
        df, orient, lines = _read_json(text)
        args = f"orient={orient!r}" + (", lines=True" if lines else "")
        expr = (
            f"pd.json_normalize(pd.read_json({file.filename!r}, {args})"
            ".to_dict(orient='records'))"
        )
        return normalize_read_nulls(df), expr + _NULLS_TAIL, None
    if sheet is None:
        sheet = request.form.get("sheet", 0) if has_request_context() else 0
    engine = excel_engine(file.filename)
    df = normalize_read_nulls(
        pd.read_excel(
            file,
            sheet_name=int(sheet) if str(sheet).isdigit() else sheet,
            engine=engine,
        )
    )
    expr = f"pd.read_excel({file.filename!r}, sheet_name={repr(sheet)}"
    # El motor usado va explícito en el código exportado: el default de
    # pandas no es el nuestro (`.xlsx` → openpyxl hoy, y cambiará; `.ods` →
    # odfpy; `.xlsb` → pyxlsb), así que sin esto el script leería con otro
    # motor y dejaría de reproducir la carga.
    expr += f", engine={engine!r}"
    return df, expr + ")" + _NULLS_TAIL, None


@app.route("/upload", methods=["POST"])
def upload():
    global current_df, history, code_log, op_history, redo_history, schema_rules, step_ms
    file = request.files["file"]
    filename = file.filename.lower()
    
    try:
        if not formats.is_readable(filename):
            return jsonify({"error": f"Formato no soportado. Usa {formats.read_plain()}."}), 400

        current_df, expr, encoding = read_table(file)
        code = f"df = {expr}"
        
        history = [current_df.copy()]
        code_log = [f"import pandas as pd\n\n# Cargar archivo\n{code}"]
        op_history = []
        redo_history = []  # dataset nuevo → la pila de rehacer no aplica
        schema_rules = []  # las reglas del dataset anterior no aplican
        step_ms = []  # benchmark vacío con el dataset nuevo
        
        return jsonify({
            "success": True,
            "data": df_to_json(current_df),
            "sheets": [],
            "code": code_log[-1],
            "type_suggestions": detect_type_suggestions(current_df),
            "pii_suggestions": detect_pii_columns(current_df),
            # Codificación no-utf8 detectada (ej. cp1252); null en el caso
            # normal → el front solo avisa cuando hubo una.
            "detected_encoding": encoding
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/upload_right", methods=["POST"])
def upload_right():
    """Carga el frame derecho para el cruce Join/Merge (op #19)."""
    global right_df, right_name, right_code
    file = request.files["file"]
    filename = file.filename.lower()

    if not formats.is_readable(filename):
        return jsonify({"error": f"Formato no soportado. Usa {formats.read_plain()}."}), 400

    try:
        right_df, right_code, _ = read_table(file)
        right_name = file.filename
        return jsonify({
            "success": True,
            "name": right_name,
            "data": df_to_json(right_df),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/right_info", methods=["GET"])
def right_info():
    """Estado del frame derecho: pre-pobla el select del modal de Join."""
    if right_df is None:
        return jsonify({"loaded": False})
    return jsonify({
        "loaded": True,
        "name": right_name,
        "columns": list(right_df.columns),
        "shape": [int(right_df.shape[0]), int(right_df.shape[1])],
    })


@app.route("/get_sheets", methods=["POST"])
def get_sheets():
    file = request.files["file"]
    if not formats.has_sheets(file.filename):
        # Parquet (y cualquier formato sin hojas) no tiene selector: se
        # responde vacío en vez de error para que el front siga su flujo.
        return jsonify({"sheets": []})
    try:
        xl = pd.ExcelFile(file, engine=excel_engine(file.filename))
        return jsonify({"sheets": xl.sheet_names})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Multi-File Batch Merge (consolidación de N archivos) ─────────────────
# Es una carga, no una op del pipeline: el resultado reemplaza el dataset
# activo y resetea el historial igual que /upload. `consolidate_batch`
# (operations.py) hace la unión outer + alineación; aquí solo se leen los
# archivos con read_table (mismos detectores de separador/encoding/Excel).
# Las extensiones son las mismas de siempre: formats.READ_EXTS.


def _read_batch(files):
    """Lee N archivos con read_table → (dfs, exprs, names, encodings).

    Las extensiones se validan ANTES de llamar (endpoint → 400); aquí
    cualquier fallo de lectura propaga y el endpoint lo traduce a 500.
    """
    dfs, exprs, names, encodings = [], [], [], []
    for f in files:
        df, expr, enc = read_table(f)
        dfs.append(df)
        exprs.append(expr)
        names.append(f.filename)
        encodings.append(enc)
    return dfs, exprs, names, encodings


def _batch_template_file():
    """Archivo de plantilla del form, o None si no llegó (o llegó vacío)."""
    f = request.files.get("template")
    return f if (f is not None and f.filename) else None


@app.route("/batch_preview", methods=["POST"])
def batch_preview():
    """Previsualiza encabezados y diferencias de N archivos, sin tocar estado."""
    files = request.files.getlist("files")
    if len(files) < 2:
        return jsonify({"error": "Selecciona al menos 2 archivos para consolidar."}), 400

    template_file = _batch_template_file()
    if template_file is not None and not formats.is_readable(template_file.filename):
        return jsonify({"error": f"Formato de plantilla no soportado: {template_file.filename}. Usa {formats.read_plain()}."}), 400
    for f in files:
        if not formats.is_readable(f.filename):
            return jsonify({"error": f"Formato no soportado: {f.filename}. Usa {formats.read_plain()}."}), 400

    try:
        dfs, _, names, encodings = _read_batch(files)
        template = None
        if template_file is not None:
            tdf, _, _ = read_table(template_file)
            tcols = list(tdf.columns)
            validate_template_columns(tcols)  # mismo contrato que el merge
            union_tmp = []
            for d in dfs:
                for c in d.columns:
                    if c not in union_tmp:
                        union_tmp.append(c)
            template = {
                "name": template_file.filename,
                "columns": tcols,
                # diferencias contra la unión: qué se descarta y qué se rellena
                "dropped": [c for c in union_tmp if c not in set(tcols)],
                "missing": [c for c in tcols if c not in union_tmp],
            }

        union = []
        for d in dfs:
            for c in d.columns:
                if c not in union:
                    union.append(c)
        common = [c for c in union if all(c in d.columns for d in dfs)]

        return jsonify({
            "files": [
                {
                    "name": n,
                    "rows": int(d.shape[0]),
                    "columns": list(d.columns),
                    "dtypes": {c: str(d[c].dtype) for c in d.columns},
                }
                for n, d in zip(names, dfs)
            ],
            "union": union,
            "common": common,
            "columns": [
                {
                    "column": c,
                    "present": [n for n, d in zip(names, dfs) if c in d.columns],
                    "missing": [n for n, d in zip(names, dfs) if c not in d.columns],
                }
                for c in union
            ],
            "total_rows": int(sum(d.shape[0] for d in dfs)),
            "template": template,
            # codificaciones no-utf8 detectadas (ej. cp1252) por archivo
            "encodings": [n for n, e in zip(names, encodings) if e],
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/batch_merge", methods=["POST"])
def batch_merge():
    """Consolida N archivos en el dataset activo (reset de estado = /upload)."""
    global current_df, history, code_log, op_history, redo_history, schema_rules, step_ms
    files = request.files.getlist("files")
    if len(files) < 2:
        return jsonify({"error": "Selecciona al menos 2 archivos para consolidar."}), 400

    mode = request.form.get("mode", "dynamic")
    if mode not in ("dynamic", "template"):
        return jsonify({"error": f"Modo desconocido: {mode!r} (usa 'dynamic' o 'template')."}), 400
    rest = request.form.get("rest", "append")
    if rest not in ("append", "alpha"):
        return jsonify({"error": f"Orden del resto desconocido: {rest!r} (usa 'append' o 'alpha')."}), 400
    try:
        first = json.loads(request.form.get("first", "[]") or "[]")
    except (TypeError, ValueError):
        first = None
    if not isinstance(first, list):
        return jsonify({"error": "`first` debe ser una lista JSON de columnas."}), 400

    # Columna de procedencia: encendida salvo que se pida lo contrario, que es
    # la excepción (quien consolida quiere saber de qué archivo viene cada fila).
    add_source = (
        str(request.form.get("add_source", "1")).strip().lower()
        not in ("0", "false", "no", "off")
    )

    template_file = _batch_template_file()
    if template_file is not None and not formats.is_readable(template_file.filename):
        return jsonify({"error": f"Formato de plantilla no soportado: {template_file.filename}. Usa {formats.read_plain()}."}), 400
    if mode == "template" and template_file is None:
        return jsonify({"error": "Modo plantilla: sube el archivo de esquema maestro."}), 400
    if mode == "dynamic" and template_file is not None:
        return jsonify({"error": "Subiste una plantilla pero el modo es Dinámico: cambia de modo o quita la plantilla."}), 400
    for f in files:
        if not formats.is_readable(f.filename):
            return jsonify({"error": f"Formato no soportado: {f.filename}. Usa {formats.read_plain()}."}), 400

    template_cols = None
    if template_file is not None:
        try:
            tdf, _, _ = read_table(template_file)
            template_cols = list(tdf.columns)
            validate_template_columns(template_cols)
        except ValueError as e:
            return jsonify({"error": f"Plantilla inválida ({template_file.filename}): {e}"}), 400
        except Exception as e:
            return jsonify({"error": f"No se pudo leer la plantilla ({template_file.filename}): {e}"}), 500

    try:
        dfs, exprs, names, encodings = _read_batch(files)
    except Exception as e:
        return jsonify({"error": f"No se pudieron leer los archivos: {e}"}), 500

    try:
        df, order = consolidate_batch(
            dfs,
            first=first,
            rest=rest,
            template_columns=template_cols,
            source_names=names if add_source else None,
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    # El código generado reproduce la consolidación completa en un script
    # portátil: N lecturas + concat outer + alineación (paridad con exec).
    reads = "\n".join(f"df_{i} = {expr}" for i, expr in enumerate(exprs, start=1))
    if add_source:
        # Misma asignación que hace consolidate_batch: filename como literal JSON
        # (lleva comillas y barras sin escapar) y el nombre de columna con repr.
        reads += "\n" + "\n".join(
            f"df_{i}[{COLUMNA_ORIGEN!r}] = {json.dumps(n, ensure_ascii=False)}"
            for i, n in enumerate(names, start=1)
        )
    concat = (
        "df = pd.concat(["
        + ", ".join(f"df_{i}" for i in range(1, len(exprs) + 1))
        + "], axis=0, join='outer', ignore_index=True)"
    )
    align = f"df = df.reindex(columns={order!r})"

    current_df = df
    history = [current_df.copy()]
    code_log = [
        "import pandas as pd\n\n"
        "# Consolidar archivos (Multi-File Batch Merge)\n"
        f"{reads}\n{concat}  # unión outer: las columnas extra no se pierden\n{align}"
    ]
    op_history = []
    redo_history = []  # dataset nuevo → la pila de rehacer no aplica
    schema_rules = []  # las reglas del dataset anterior no aplican
    step_ms = []  # benchmark vacío con el dataset nuevo

    union_all = []
    for d in dfs:
        for c in d.columns:
            if c not in union_all:
                union_all.append(c)
    # La procedencia es metadato, no un dato del usuario: un archivo llamado
    # «juan@x.com.csv» ofrecería enmascarar la columna entera como email y
    # «612345678.csv» se leería como teléfono (el sufijo de la extensión no
    # frena al detector). Se sugiere sobre el df sin esa columna; las columnas
    # reales del archivo se siguen mirando igual.
    df_sugerencias = (
        current_df.drop(columns=[COLUMNA_ORIGEN]) if add_source else current_df
    )
    return jsonify({
        "success": True,
        "data": df_to_json(current_df),
        "code": code_log[-1],
        "type_suggestions": detect_type_suggestions(df_sugerencias),
        "pii_suggestions": detect_pii_columns(df_sugerencias),
        "merged": {
            "files": names,
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            # en modo plantilla lo que sobre del esquema maestro se descarta
            "dropped": [c for c in union_all if c not in set(order)],
            "source_column": COLUMNA_ORIGEN if add_source else None,
        },
        "encodings": [n for n, e in zip(names, encodings) if e],
    })

@app.route("/operation", methods=["POST"])
def operation():
    global current_df, history, code_log, op_history, redo_history, step_ms
    if current_df is None:
        return jsonify({"error": "No hay datos cargados."}), 400
    
    data, error = _json_objeto()
    if error:
        return error
    op = data.get("operation")
    params = data.get("params", {})
    if not isinstance(op, str) or not op.strip():
        return jsonify({"error": "Falta el campo «operation» (texto) en el JSON."}), 400
    if params is None:
        params = {}
    if not isinstance(params, dict):
        return jsonify({"error": "El campo «params» debe ser un objeto JSON."}), 400
    
    try:
        # Dispatch por registro (refactor P2): los handlers viven en operations.py
        handler = OPS.get(op)
        if handler is None:
            return jsonify({"error": f"Operación '{op}' no reconocida."}), 400

        # Join/Merge (op #19): inyecta el frame derecho al handler. El
        # DataFrame nunca entra en op_history (rompería la serialización de
        # /lineage); el historial solo guarda el nombre de la fuente.
        handler_params = params
        history_params = params
        if op == "merge":
            if right_df is None:
                return jsonify({"error": "No hay frame derecho cargado. Carga un segundo dataset desde el modal de Join."}), 400
            handler_params = {**(params or {}), "right_df": right_df, "right_code": right_code}
            history_params = {**(params or {}), "right_name": right_name}

        _t0 = time.perf_counter()
        df, code = handler(current_df.copy(), handler_params)
        ms = round((time.perf_counter() - _t0) * 1000, 1)

        # Guardar en historial
        history.append(df.copy())
        op_history.append({"op": op, "params": history_params})
        del step_ms[len(op_history) - 1:]  # descarta la cola de rehacer
        step_ms.append(ms)
        current_df = df
        code_log.append(f"# {op}\n{code}")
        # Avance del pipeline → rama de rehacer descartada (semántica estándar)
        redo_history = []
        
        return jsonify({
            "success": True,
            "data": df_to_json(current_df),
            "code": "\n\n".join(code_log),
            "last_code": code
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/undo", methods=["POST"])
def undo():
    """Revierte el último paso y lo guarda en `redo_history` para /redo.

    Los tres registros (snapshot, fragmento de código, paso estructurado)
    se desapilan juntos: /redo los re-appendea idénticos, así que script,
    receta y linaje vuelven byte a byte al estado previo.
    """
    global current_df, history, code_log, op_history, redo_history
    if len(history) > 1:
        snap = history.pop()
        code_frag = None
        op_step = None
        if len(code_log) > 1:
            code_frag = code_log.pop()
        if len(op_history) > 0:
            op_step = op_history.pop()
        redo_history.append((snap, code_frag, op_step))
        current_df = history[-1].copy()
        return jsonify({
            "success": True,
            "data": df_to_json(current_df),
            "code": "\n\n".join(code_log),
            "can_undo": len(history) > 1,
            "can_redo": True,
        })
    return jsonify({"error": "No hay más pasos para deshacer."}), 400

@app.route("/redo", methods=["POST"])
def redo():
    """Re-aplica el último paso deshecho (LIFO sobre `redo_history`)."""
    global current_df, history, code_log, op_history, redo_history
    if not redo_history:
        return jsonify({"error": "No hay pasos para rehacer."}), 400

    snap, code_frag, op_step = redo_history.pop()
    history.append(snap)
    if code_frag is not None:
        code_log.append(code_frag)
    if op_step is not None:
        op_history.append(op_step)
    current_df = history[-1].copy()
    return jsonify({
        "success": True,
        "data": df_to_json(current_df),
        "code": "\n\n".join(code_log),
        "can_undo": True,
        "can_redo": len(redo_history) > 0,
    })

@app.route("/export_recipe", methods=["POST"])
def export_recipe():
    """Serializa la receta (op_history) a `.catflip.json` descargable.

    Fuente de verdad: `op_history` ({op, params} serializables — los
    DataFrames nunca entran, ver comentario en operation()). Los
    fragments de código se regeneran al reproducir, no se guardan.
    """
    global current_df, op_history
    if current_df is None:
        return jsonify({"error": "No hay datos cargados."}), 400
    if not op_history:
        return jsonify({"error": "No hay pasos en la receta para exportar."}), 400

    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    filename = nombre_descarga(data.get("filename"), "receta_catflip")
    filename = filename.removesuffix(".catflip.json").removesuffix(".json") or "receta_catflip"

    recipe = {
        "version": 1,
        "app": "catflip",
        "steps": [{"op": s["op"], "params": s["params"]} for s in op_history],
    }
    buf = io.BytesIO(json.dumps(recipe, ensure_ascii=False, indent=2).encode("utf-8"))
    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/json",
        as_attachment=True,
        download_name=f"{filename}.catflip.json",
    )

def validate_recipe(data):
    """Valida la estructura de una receta `.catflip.json` y devuelve `steps`.

    Compartida por el endpoint /apply_recipe y el modo CLI (cli.py):
    mensaje idéntico en ambos (los tests de recipe actúan de red de
    paridad). Lanza ValueError en el primer problema — nada se ejecuta
    antes de que toda la receta valide.
    """
    if not isinstance(data, dict):
        raise ValueError("La receta no es JSON válido.")
    if data.get("version") != 1:
        raise ValueError(
            f"Versión de receta no soportada: {data.get('version')!r} (se espera 1)."
        )
    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("La receta no contiene pasos válidos ('steps' ausente o vacío).")

    for i, step in enumerate(steps, 1):
        if not isinstance(step, dict):
            raise ValueError(f"El paso {i} no es un objeto válido.")
        sop = step.get("op")
        if not isinstance(sop, str) or sop not in OPS:
            raise ValueError(f"El paso {i} usa una operación desconocida: {sop!r}.")
        if not isinstance(step.get("params", {}), dict):
            raise ValueError(f"El paso {i} ({sop}) tiene 'params' que no son un objeto.")
    return steps


def apply_recipe_df(df, steps, right_df=None, right_code=None, on_step=None):
    """Reproduce `steps` sobre `df` y devuelve (df_final, snaps, codes, applied).

    Ejecuta SOLO sobre copias de trabajo: si un paso falla lanza
    ValueError citando el paso y no devuelve nada parcial (el caller
    decide si hay globals que escribir — en el endpoint, nada se toca;
    en el CLI, no se escribe el archivo de salida).

    `on_step` (opcional, F3.5) se invoca tras cada paso con
    `(i, op, params, shape_in, shape_out, ms)` para alimentar la consola
    del ExecutePipelineModal. Dos reglas:
      * `params` es el de la receta (serializable), nunca `handler_params`,
        que en `merge` arrastra el DataFrame derecho;
      * el tiempo solo se mide si hay callback: el CLI pasa `None` y sigue
        costando exactamente lo que costaba; `/apply_recipe` pasa el suyo
        para alimentar la barra de benchmark.
    """
    df_work = df
    snaps, codes, applied = [], [], []
    for i, step in enumerate(steps, 1):
        sop = step["op"]
        params = step.get("params", {})
        handler = OPS[sop]
        handler_params = params
        if sop == "merge":
            if right_df is None:
                raise ValueError(
                    f"El paso {i} (merge): No hay frame derecho cargado. Carga un segundo dataset desde el modal de Join."
                )
            handler_params = {**params, "right_df": right_df, "right_code": right_code}
        shape_in = df_work.shape
        started = time.perf_counter() if on_step is not None else None
        try:
            df_work, code = handler(df_work.copy(), handler_params)
        except Exception as e:
            # 400 en endpoint / exit 1 en CLI: el problema lo trae la receta
            raise ValueError(f"El paso {i} ({sop}) falló: {e}") from e
        if on_step is not None:
            on_step(
                i, sop, params, shape_in, df_work.shape,
                round((time.perf_counter() - started) * 1000, 1),
            )
        snaps.append(df_work.copy())
        codes.append(f"# {sop}\n{code}")
        applied.append({"op": sop, "params": params})
    return df_work, snaps, codes, applied


# ── F3.4: exportar la receta como script Python reproducible ────────────

# Nombre legible de cada op para el comentario de cabecera del script.
# Claves exactas del registro OPS (operations.py); el fallback en el
# generador es el nombre crudo de la op para que una op futura sin etiqueta
# no rompa la exportación.
_OP_LABELS = {
    "unpivot": "Unpivot",
    "pivot": "Pivot",
    "split_column": "Separar en columnas",
    "split_to_rows": "Separar por filas",
    "set_header": "Fijar cabecera",
    "drop_nulls": "Eliminar filas con nulos",
    "drop_duplicates": "Quitar duplicados",
    "drop_rows": "Eliminar filas",
    "trim": "Quitar espacios",
    "clean_newlines": "Limpiar saltos de línea",
    "change_case": "Cambio de mayúsculas/minúsculas",
    "replace": "Reemplazar valores",
    "rename_column": "Renombrar columna",
    "drop_column": "Eliminar columna",
    "change_type": "Cambio de tipo",
    "regex_mask": "Enmascarar / extraer PII",
    "concatenar_columnas": "Concatenar columnas",
    "reorder_columns": "Reordenar columnas",
    "filter": "Filtrar filas",
    "sort": "Ordenar",
    "group_by": "Agrupar",
    "merge": "Cruce Join/Merge",
    "calculated_column": "Columna calculada",
    "detectar_outliers": "Detectar outliers",
    "sampling": "Muestreo",
}


# Primer argumento (la ruta) de cualquier lector de pandas: cadena con
# comillas simples o dobles, con escapes incluidos (p.ej. "O'Brien.csv").
_LOAD_ARG_RE = re.compile(
    r"\bpd\.(read_csv|read_excel|read_parquet|read_json)\(\s*"
    r"(?:'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")"
)


def _load_line_with_argv(load_line):
    """Reescribe la carga para leer de `entrada` (argv[1]) en vez del nombre grabado.

    Conserva el resto de argumentos detectados (sep, encoding, sheet_name):
    solo se sustituye el primer parámetro (la ruta) por la variable `entrada`
    del guion, que es lo que hace el script portable entre máquinas. Cubre
    CSV, Excel, Parquet y JSON (incluido `pd.json_normalize(pd.read_json(...))`).
    """
    return _LOAD_ARG_RE.sub(
        lambda m: f"pd.{m.group(1)}(entrada",
        load_line,
        count=1,
    )


def receta_a_codigo(steps, load_code="df = pd.read_csv(entrada)"):
    """Traduce `steps` (ya validados) a un script pandas autocontenido.

    Reutiliza el MISMO generador de código que /operation y /apply_recipe
    (llama a cada handler de OPS encadenando sobre una copia que arranca
    en el snapshot original), así que cada paso ve el mismo df que vio al
    ejecutarse y lo que sale aquí es exactamente lo que la app ejecutó —
    si un paso genera código, ese código está en el script. Un paso que
    truene al regenerar (p.ej. merge sin frame derecho o params que ya no
    aplican) lanza ValueError citando el paso, con el mismo estilo que
    apply_recipe_df.

    El script NUNCA lleva rutas absolutas: la carga usa un nombre de
    archivo relativo (basename) para que sea portable entre máquinas.
    """
    header = (
        "# ============================================================\n"
        "# Pipeline generado por Cat_flip — Studio ETL\n"
        "# Reproduce la receta exacta que ejecutaste en la app.\n"
        "# Requiere: pandas y numpy (+ python-calamine para leer hojas de\n"
        "#            cálculo y openpyxl para escribir el .xlsx de salida)\n"
        "# Uso: python pipeline_catflip.py datos_entrada.xlsx salida_resultante.xlsx\n"
        "# ============================================================\n\n"
        "import sys\n\n"
        "import numpy as np\n"
        "import pandas as pd\n\n"
        "# Argumentos: [entrada] [salida] — valores por defecto solo para pruebas\n"
        "entrada = sys.argv[1] if len(sys.argv) > 1 else 'datos_entrada.xlsx'\n"
        "salida = sys.argv[2] if len(sys.argv) > 2 else 'salida_resultante.xlsx'\n\n"
        "# Cargar archivo (nombre relativo: el script es portable entre máquinas)\n"
        f"{load_code}\n"
    )
    # Cuerpo: un bloque por paso, con el fragmento de código REAL del
    # handler. La cadena arranca en el snapshot del upload (history[0]):
    # ops con comentarios dependientes del estado (drop_duplicates cuenta
    # los duplicados que quitó) solo son paridad exacta si cada paso ve el
    # mismo df que vio al ejecutarse por primera vez.
    df_work = history[0].copy() if history else current_df.copy()
    body = []
    for i, step in enumerate(steps, 1):
        sop = step["op"]
        params = step.get("params", {})
        handler = OPS[sop]
        handler_params = params
        if sop == "merge":
            if right_df is None:
                raise ValueError(
                    f"El paso {i} (merge): No hay frame derecho cargado. Carga un segundo dataset desde el modal de Join."
                )
            handler_params = {**params, "right_df": right_df, "right_code": right_code}
        try:
            df_work, op_code = handler(df_work.copy(), handler_params)
        except Exception as e:
            # 400 citando el paso, mismo estilo que apply_recipe_df
            raise ValueError(f"El paso {i} ({sop}) falló: {e}") from e
        label = _OP_LABELS.get(sop, sop)
        # Sin indentar: cada línea debe ser BYTE A BYTE el mismo código que
        # ejecutó la app (code_log), así la paridad es comprobable en tests
        body.append(f"# {i}. {label} ({sop})\n{op_code}")

    footer = "\n# Guardar resultado\ndf.to_excel(salida, index=False)\nprint(f'Listo: {salida} — {df.shape[0]} filas × {df.shape[1]} columnas')\n"
    return header + "\n\n".join(body) + "\n\n" + footer


@app.route("/recipe_export", methods=["POST"])
def recipe_export():
    """Exporta la receta del pipeline como script Python (F3.4).

    Misma validación estructural que /apply_recipe (validate_recipe →
    mensajes idénticos), pero sin ejecutar nada sobre los datos: solo
    regenera el código de cada op con el MISMO generador que la app.
    /recipe_preview sigue siendo el gate de reproducibilidad; aquí lo que
    se descarga es la traducción a pandas para ejecutar fuera de Cat_flip.
    """
    global current_df
    if current_df is None:
        return jsonify({"error": "No hay datos cargados."}), 400
    if not op_history:
        return jsonify({"error": "No hay pasos en la receta para exportar."}), 400

    # La receta sale de op_history (la fuente de verdad del pipeline)
    payload = {
        "version": 1,
        "steps": [{"op": s["op"], "params": s.get("params", {})} for s in op_history],
    }
    try:
        steps = validate_recipe(payload)
        # La carga del guion sale del code_log del upload (mismo detector de
        # sep/encoding/sheet) reescrita para leer de argv[1]
        load_line = "df = pd.read_csv(entrada)"
        if code_log:
            for line in code_log[0].splitlines():
                if line.startswith("df = "):
                    load_line = _load_line_with_argv(line)
                    break
        script = receta_a_codigo(steps, load_code=load_line)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    # download_name viene del cliente → nombre seguro (sin rutas, controles ni
    # caracteres reservados; vacío → nombre por defecto)
    filename = nombre_descarga(data.get("filename"), "pipeline_catflip")
    buf = io.BytesIO(script.encode("utf-8"))
    buf.seek(0)
    return send_file(
        buf,
        mimetype="text/x-python",
        as_attachment=True,
        download_name=f"{filename}.py",
    )


@app.route("/recipe_preview", methods=["POST"])
def recipe_preview():
    """Dry-run de una receta: ejecuta en copia y devuelve un log por paso.

    Alimenta la consola del ExecutePipelineModal (F3.5). Repite la misma
    validación y los mismos mensajes de error que /apply_recipe porque
    comparte `validate_recipe` y `apply_recipe_df`, pero NUNCA escribe los
    globals: no puede dejar estado parcial. El front solo llama a
    /apply_recipe cuando la barra de progreso llega al 100%.
    """
    global current_df
    if current_df is None:
        return jsonify({"error": "No hay datos cargados. Carga un archivo antes de aplicar la receta."}), 400

    # Misma validación estructural que /apply_recipe → mismo mensaje
    try:
        steps = validate_recipe(request.get_json(silent=True))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    in_rows, in_cols = current_df.shape
    logs = []

    def collect(i, op, params, shape_in, shape_out, ms):
        logs.append({
            "i": i,
            "n": len(steps),
            "op": op,
            "params": params,
            "rows_in": int(shape_in[0]),
            "cols_in": int(shape_in[1]),
            "rows_out": int(shape_out[0]),
            "cols_out": int(shape_out[1]),
            "ms": ms,
        })

    # Mismo ValueError del motor ("El paso N (op) falló: …") → 400
    try:
        df_work, *_ = apply_recipe_df(current_df, steps, right_df, right_code, on_step=collect)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify({
        "success": True,
        "steps": len(logs),
        "input_shape": [int(in_rows), int(in_cols)],
        "output_shape": [int(df_work.shape[0]), int(df_work.shape[1])],
        "total_ms": round(sum(l["ms"] for l in logs), 1),
        "logs": logs,
    })


@app.route("/apply_recipe", methods=["POST"])
def apply_recipe():
    """Reproduce una receta `.catflip.json` sobre el dataset actual.

    Atomicidad: TODA la receta se ejecuta sobre copias de trabajo y los
    globals (history/code_log/op_history/current_df) solo se escriben si
    ningún paso falla → imposible dejar estado parcial. Si todo pasa,
    `history` recibe un snapshot por paso: Deshacer revierte paso a paso
    y el linaje muestra cada paso individual, igual que ops manuales.
    """
    global current_df, history, code_log, op_history, redo_history, step_ms
    if current_df is None:
        return jsonify({"error": "No hay datos cargados. Carga un archivo antes de aplicar la receta."}), 400

    # Validación estructural ANTES de ejecutar nada: un paso malformado
    # ni siquiera llega al motor. Errores → 400 (lo trae la receta del
    # cliente, no el servidor).
    # on_step alimenta el benchmark; si la receta truena, `mss` se tira a
    # la basura con todo lo demás (step_ms solo se toca en el commit)
    mss = []

    def _bench(i, op, params, shape_in, shape_out, ms):
        mss.append(ms)

    try:
        steps = validate_recipe(request.get_json(silent=True))
        df_work, snaps, codes, applied = apply_recipe_df(
            current_df, steps, right_df, right_code, on_step=_bench
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    # Commit único: solo aquí se tocan los globals (ya se validó todo ⇒ no
    # puede quedar estado parcial por un paso a mitad de camino)
    history.extend(snaps)
    op_history.extend(applied)
    del step_ms[len(op_history) - len(applied):]  # descarta la cola de rehacer
    step_ms.extend(mss)
    code_log.extend(codes)
    current_df = df_work
    redo_history = []  # avance del pipeline → rama de rehacer descartada

    return jsonify({
        "success": True,
        "applied": len(applied),
        "steps": applied,
        "data": df_to_json(current_df),
        "code": "\n\n".join(code_log),
        "last_code": codes[-1],
    })

@app.route("/recipes", methods=["GET"])
def recipes_library():
    """Lista la biblioteca local: guardadas, recientes y plantillas."""
    return jsonify({"success": True, **recipes.library()})


@app.route("/recipes", methods=["POST"])
def recipes_save():
    """Guarda la receta actual (o una enviada en `recipe`) en la biblioteca local.

    Acepta `{name, description}` y toma los pasos de `op_history`; si llega
    `recipe` con formato `.catflip.json`, se valida y se guardan sus pasos
    (útil para guardar una plantilla o una receta sin cargar datos).
    """
    data, error = _json_objeto()
    if error:
        return error

    if "recipe" in data:
        try:
            steps = validate_recipe(data.get("recipe"))
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
    else:
        if current_df is None:
            return jsonify({
                "error": "No hay datos cargados. Carga un archivo y aplica pasos antes de guardar la receta."
            }), 400
        if not op_history:
            return jsonify({
                "error": "No hay pasos en la receta para guardar."
            }), 400
        payload = {
            "version": 1,
            "steps": [
                {"op": s["op"], "params": s.get("params", {})} for s in op_history
            ],
        }
        try:
            steps = validate_recipe(payload)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

    try:
        saved = recipes.save_recipe(data.get("name"), data.get("description"), steps)
    except recipes.RecipeError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"success": True, "recipe": saved, **recipes.library()}), 201


@app.route("/recipes/use", methods=["POST"])
def recipes_use():
    """Devuelve una receta guardada o plantilla y la marca como reciente."""
    data, error = _json_objeto()
    if error:
        return error
    try:
        result = recipes.use_recipe(data.get("kind"), data.get("id"))
    except recipes.RecipeNotFound as e:
        return jsonify({"error": str(e)}), 404
    except recipes.RecipeError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"success": True, **result})


@app.route("/recipes/<recipe_id>", methods=["PUT"])
def recipes_update(recipe_id):
    """Edita nombre, descripción y/o pasos de una receta guardada.

    Acepta `{name?, description?}` y, para los pasos, `recipe` (formato
    `.catflip.json` validado) o `use_pipeline: true` para copiar el pipeline
    actual (`op_history`). No cambia el orden de recientes.
    """
    data, error = _json_objeto()
    if error:
        return error

    use_pipeline = data.get("use_pipeline")
    if use_pipeline is not None and not isinstance(use_pipeline, bool):
        return jsonify(
            {"error": "El campo 'use_pipeline' debe ser booleano."}
        ), 400
    if use_pipeline and "recipe" in data:
        return jsonify(
            {"error": "Usa 'recipe' o 'use_pipeline', no ambos."}
        ), 400

    kwargs = {}
    if "name" in data:
        kwargs["name"] = data.get("name")
    if "description" in data:
        kwargs["description"] = data.get("description")
    if "recipe" in data:
        try:
            kwargs["steps"] = validate_recipe(data.get("recipe"))
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
    elif use_pipeline:
        if current_df is None:
            return jsonify({
                "error": "No hay datos cargados. Carga un archivo y aplica pasos antes de actualizar la receta."
            }), 400
        if not op_history:
            return jsonify({
                "error": "No hay pasos en el pipeline actual para actualizar la receta."
            }), 400
        payload = {
            "version": 1,
            "steps": [
                {"op": s["op"], "params": s.get("params", {})} for s in op_history
            ],
        }
        try:
            kwargs["steps"] = validate_recipe(payload)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

    try:
        saved = recipes.update_recipe(recipe_id, **kwargs)
    except recipes.RecipeNotFound as e:
        return jsonify({"error": str(e)}), 404
    except recipes.RecipeError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"success": True, "recipe": saved, **recipes.library()})


@app.route("/recipes/<recipe_id>", methods=["DELETE"])
def recipes_delete(recipe_id):
    """Elimina una receta guardada de la biblioteca local."""
    try:
        recipes.delete_recipe(recipe_id)
    except recipes.RecipeNotFound as e:
        return jsonify({"error": str(e)}), 404
    except recipes.RecipeError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"success": True, "deleted": recipe_id, **recipes.library()})


# ── Compuerta de calidad (reglas de esquema → salida) ───────────────────
# Las reglas de esquema bloquean /export y los envíos reales a destino
# mientras haya celdas incumplidas: 409 con el reporte (total, counts,
# violations, rules). El cliente puede repetir con {"force": true} para
# continuar bajo su responsabilidad; solo el booleano JSON true salta.
_QUALITY_GATE_STATUS = 409


def _quality_gate_error():
    """Respuesta 409 con el reporte si las reglas bloquean la salida, o None."""
    if current_df is None or not schema_rules:
        return None
    result = validate_schema(current_df, schema_rules)
    if result["total"] == 0:
        return None
    total = result["total"]
    verbo = "celda incumple" if total == 1 else "celdas incumplen"
    return jsonify({
        "error": (
            f"Compuerta de calidad: {total} {verbo} las reglas de esquema. "
            "Corrige los datos o repite con «force» para continuar con aviso."
        ),
        "code": "quality_gate",
        "rules": schema_rules,
        "total": total,
        "counts": result["counts"],
        "violations": result["violations"],
    }), _QUALITY_GATE_STATUS


def _quality_force(data):
    """Solo el booleano JSON true autoriza a saltar la compuerta."""
    return data.get("force") is True


@app.route("/export", methods=["POST"])
def export():
    global current_df
    if current_df is None:
        return jsonify({"error": "No hay datos."}), 400
    
    data, error = _json_objeto()
    if error:
        return error
    forced = _quality_force(data)
    if not forced:
        gate = _quality_gate_error()
        if gate:
            return gate
    fmt = data.get("format", "xlsx")
    if not isinstance(fmt, str):
        fmt = "csv"
    filename = nombre_descarga(data.get("filename"), "resultado")
    
    buf = io.BytesIO()
    if fmt == "xlsx":
        buf.write(df_to_xlsx_bytes(current_df))
        mimetype = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ext = "xlsx"
    elif fmt == "parquet":
        # pyarrow escribe el buffer directamente; el mágico PAR1 al inicio y
        # al final garantiza un archivo legible por pandas.read_parquet.
        current_df.to_parquet(buf, index=False)
        mimetype = "application/vnd.apache.parquet"
        ext = "parquet"
    elif fmt == "json":
        # JSON Records: array de objetos (una fila = un objeto). Nulos →
        # null y fechas en ISO legible (date_format="iso"; el default de
        # pandas es epoch ms). force_ascii=False conserva ñ/acentos.
        # Round-trip: pd.read_json(orient="records").
        json_text = current_df.to_json(orient="records", date_format="iso", force_ascii=False)
        buf.write(json_text.encode("utf-8"))
        mimetype = "application/json"
        ext = "json"
    elif fmt == "sql":
        # DDL + INSERT: script portable (Postgres/SQLite) generado del
        # dtype real de cada columna — ver df_to_sql_script().
        script = df_to_sql_script(current_df, _sql_ident(filename))
        buf.write(script.encode("utf-8"))
        mimetype = "text/sql"
        ext = "sql"
    else:
        current_df.to_csv(buf, index=False)
        mimetype = "text/csv"
        ext = "csv"
    
    buf.seek(0)
    resp = send_file(
        buf,
        mimetype=mimetype,
        as_attachment=True,
        download_name=f"{filename}.{ext}",
    )
    if forced:
        resp.headers["X-Catflip-Quality-Override"] = "1"
    return resp


# ── Export SQL: DDL + INSERT (F3.4 ampliación) ────────────────────────

def _sql_ident(name):
    """Normaliza un nombre a identificador SQL seguro (letras/dígitos/_).

    El nombre del archivo lo pide el usuario (prompt del front) — no puede
    entrar crudo en el DDL. Minúsculas, sin espacios ni símbolos; vacío →
    'tabla'.
    """
    ident = re.sub(r"\W+", "_", str(name).strip()).strip("_").lower()
    return ident or "tabla"


def _sql_type(series):
    """Mapea el dtype de pandas al tipo SQL más cercano (DDL portable)."""
    dt = series.dtype
    if pd.api.types.is_bool_dtype(dt):
        return "BOOLEAN"
    if pd.api.types.is_datetime64_any_dtype(dt):
        return "TIMESTAMP"
    if pd.api.types.is_integer_dtype(dt):
        return "BIGINT"
    if pd.api.types.is_float_dtype(dt):
        return "DOUBLE PRECISION"
    return "TEXT"


def _sql_literal(v):
    """Celda → literal SQL: NULL, TRUE/FALSE, número o texto con '' escapado.

    Escalares numpy → Python (mismo truco que `_diff_value`), fechas a ISO
    con comillas, infinidades → NULL (no son literales SQL estándar) y
    cualquier cosa no escalar → texto entre comillas con su representación.
    """
    try:
        if pd.isna(v):
            return "NULL"
    except (TypeError, ValueError):
        pass  # valores no escalares → str() abajo
    if hasattr(v, "item"):
        try:
            v = v.item()
        except Exception:
            pass
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, float) and (v != v or v in (float("inf"), float("-inf"))):
        return "NULL"  # nan ya sale arriba; inf/-inf no son SQL estándar
    if isinstance(v, (int, float)):
        return str(v)
    s = v.isoformat(sep=" ") if hasattr(v, "isoformat") else str(v)
    return "'" + s.replace("'", "''") + "'"


# ── Export XLSX: escritor OOXML directo (Fase 0, rendimiento) ──────────
# `df.to_excel(engine="openpyxl")` tarda ~10-21 s en 100.000 filas porque
# openpyxl crea un objeto Cell por celda y serializa con su modelo en
# memoria. El .xlsx es un ZIP con XML: aquí se arma la hoja como texto
# (inlineStr para textos, número para números, fecha como serial con
# formato 164) y se comprime en un solo paso, sin objetos intermedios.
# Medido en la Fase 0: ~1,3 s para 100.000×8 (~8-16× más rápido) y lo leen
# igual calamine, openpyxl y Excel. Contrato: mismas columnas, tipos y
# valores que `to_excel(index=False)`; NaN/inf → celda vacía.

_XLSX_EPOCH = datetime.datetime(1899, 12, 30)
_XLSX_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_XLSX_HEAD = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
    "<sheetData>"
)
_XLSX_STYLES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
    '<numFmts count="2">'
    '<numFmt numFmtId="164" formatCode="yyyy-mm-dd hh:mm:ss"/>'
    '<numFmt numFmtId="165" formatCode="hh:mm:ss"/>'
    "</numFmts>"
    '<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
    '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
    '<borders count="1"><border/></borders>'
    '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
    '<cellXfs count="3">'
    '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
    '<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
    '<xf numFmtId="165" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
    "</cellXfs>"
    '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
    "</styleSheet>"
)
_XLSX_PACKAGE = (
    (
        "[Content_Types].xml",
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        "</Types>",
    ),
    (
        "_rels/.rels",
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>",
    ),
    (
        "xl/workbook.xml",
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>",
    ),
    (
        "xl/_rels/workbook.xml.rels",
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>",
    ),
    ("xl/styles.xml", _XLSX_STYLES),
)


def _xlsx_col_letter(index):
    """0 → A, 25 → Z, 26 → AA (referencia de celda OOXML)."""
    letras = ""
    index += 1
    while index:
        index, resto = divmod(index - 1, 26)
        letras = chr(65 + resto) + letras
    return letras


def _xlsx_escape(texto):
    """Texto → contenido XML seguro (y sin caracteres de control ilegales)."""
    texto = _XLSX_ILLEGAL.sub("", texto)
    return (
        texto.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _xlsx_serial(valor):
    """fecha/hora Python → serial de Excel (días desde 1899-12-30)."""
    if isinstance(valor, datetime.time):
        return (valor.hour * 3600 + valor.minute * 60 + valor.second + valor.microsecond / 1e6) / 86400.0
    if isinstance(valor, datetime.date) and not isinstance(valor, datetime.datetime):
        valor = datetime.datetime(valor.year, valor.month, valor.day)
    return (valor - _XLSX_EPOCH).total_seconds() / 86400.0


def _xlsx_value_kind(valor):
    """Valor de columna object → (tipo, valor) por celda (None = vacío).

    Mismos tipos que acepta `to_excel`: bool, número, fecha/hora, texto.
    NaN/inf/NaT/None → celda vacía.
    """
    if valor is None or valor is pd.NaT or valor is pd.NA:
        return None
    if isinstance(valor, float) and valor != valor:
        return None
    if isinstance(valor, float) and valor in (float("inf"), float("-inf")):
        # Igual que openpyxl/pandas: el infinito no es número Excel → texto
        return ("s", "inf" if valor > 0 else "-inf")
    if isinstance(valor, bool):
        return ("b", valor)
    if isinstance(valor, (int, float)):
        return ("n", valor)
    if isinstance(valor, (pd.Timestamp, datetime.datetime, datetime.date)):
        if valor is pd.NaT or (isinstance(valor, pd.Timestamp) and valor is pd.NaT):
            return None
        return ("d", _xlsx_serial(valor))
    if isinstance(valor, datetime.time):
        return ("t", _xlsx_serial(valor))
    if isinstance(valor, datetime.timedelta):
        return ("n", valor.total_seconds() / 86400.0)
    if hasattr(valor, "item"):
        try:
            return _xlsx_value_kind(valor.item())
        except Exception:
            pass
    if isinstance(valor, str):
        return ("s", valor)
    return ("s", str(valor))


def _xlsx_column_cells(series):
    """Columna → lista de celdas listas para la hoja (None o (kind, valor)).

    Por dtype se evita el despacho por celda en los tipos comunes; las
    columnas object/mezcladas pasan por `_xlsx_value_kind`.
    """
    dt = series.dtype
    if pd.api.types.is_bool_dtype(dt):
        mask = series.isna().to_numpy()
        vals = series.fillna(False).to_numpy(dtype=bool)
        return [None if m else ("b", bool(v)) for m, v in zip(mask, vals)]
    if pd.api.types.is_integer_dtype(dt):
        mask = series.isna().to_numpy()
        vals = series.fillna(0).tolist()
        return [None if m else ("n", v) for m, v in zip(mask, vals)]
    if pd.api.types.is_float_dtype(dt):
        vals = series.to_numpy(dtype="float64", na_value=float("nan")).tolist()
        out = []
        for v in vals:
            if v != v:
                out.append(None)
            elif v in (float("inf"), float("-inf")):
                out.append(("s", "inf" if v > 0 else "-inf"))
            else:
                out.append(("n", v))
        return out
    if isinstance(dt, pd.DatetimeTZDtype):
        serie = series.dt.tz_convert("UTC").dt.tz_localize(None)
        return _xlsx_column_cells(serie)
    if pd.api.types.is_datetime64_any_dtype(dt):
        mask = series.isna().to_numpy()
        vals = series.to_numpy(dtype="datetime64[us]").tolist()
        out = []
        for m, v in zip(mask, vals):
            if m:
                out.append(None)
            else:
                out.append(("d", _xlsx_serial(v)))
        return out
    return [_xlsx_value_kind(v) for v in series.tolist()]


def _xlsx_cell_xml(ref, kind, valor, texto=False):
    """Una celda OOXML; `texto` fuerza inlineStr (encabezados de texto)."""
    if kind == "s" or texto:
        return (
            f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">'
            f"{_xlsx_escape(str(valor))}</t></is></c>"
        )
    if kind == "b":
        return f'<c r="{ref}" t="b"><v>{1 if valor else 0}</v></c>'
    if kind == "d":
        return f'<c r="{ref}" s="1"><v>{valor!r}</v></c>'
    if kind == "t":
        return f'<c r="{ref}" s="2"><v>{valor!r}</v></c>'
    return f'<c r="{ref}"><v>{valor!r}</v></c>'


def df_to_xlsx_bytes(df):
    """DataFrame → bytes de un .xlsx mínimo (hoja única, sin índice).

    Equivale a `df.to_excel(index=False, engine="openpyxl")` en datos
    (encabezados en la fila 1, tipos y fechas legibles con calamine y
    openpyxl) pero arma el XML como texto: ~8-16× más rápido en 100k filas.
    """
    columnas = list(df.columns)
    letras = [_xlsx_col_letter(i) for i in range(len(columnas))]
    trozos = [_XLSX_HEAD, '<row r="1">']
    for letra, col in zip(letras, columnas):
        if isinstance(col, bool):
            celda = _xlsx_cell_xml(f"{letra}1", "b", col)
        elif isinstance(col, (int, float)):
            celda = _xlsx_cell_xml(f"{letra}1", "n", col)
        else:
            celda = _xlsx_cell_xml(f"{letra}1", "s", col, texto=True)
        trozos.append(celda)
    trozos.append("</row>")

    celdas = [_xlsx_column_cells(df.iloc[:, j]) for j in range(len(columnas))]
    for fila, valores in enumerate(zip(*celdas), start=2):
        trozos.append(f'<row r="{fila}">')
        for letra, celda in zip(letras, valores):
            if celda is None:
                continue
            trozos.append(_xlsx_cell_xml(f"{letra}{fila}", celda[0], celda[1]))
        trozos.append("</row>")
    trozos.append("</sheetData></worksheet>")
    hoja = "".join(trozos).encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for nombre, contenido in _XLSX_PACKAGE:
            zf.writestr(nombre, contenido)
        zf.writestr("xl/worksheets/sheet1.xml", hoja)
    return buf.getvalue()


def _sql_column_literals(series):
    """Literales SQL de una columna entera (equivale a `_sql_literal` celda a celda).

    Camino rápido de la Fase 0: en los dtypes comunes (bool, entero, float,
    fecha) se evita `pd.isna` y el despacho de tipos por celda; las columnas
    object/texto usan un atajo para `str` y caen a `_sql_literal` para el
    resto (para conservar exactamente el comportamiento anterior).
    """
    if len(series) == 0:
        return []
    dt = series.dtype
    if pd.api.types.is_bool_dtype(dt):
        mask = series.isna().to_numpy()
        vals = series.fillna(False).to_numpy(dtype=bool)
        return ["NULL" if m else ("TRUE" if bool(v) else "FALSE") for m, v in zip(mask, vals)]
    if pd.api.types.is_integer_dtype(dt):
        mask = series.isna().to_numpy()
        vals = series.fillna(0).tolist()
        return ["NULL" if m else str(v) for m, v in zip(mask, vals)]
    if pd.api.types.is_float_dtype(dt):
        vals = series.to_numpy(dtype="float64", na_value=float("nan")).tolist()
        return [
            "NULL" if (v != v or v in (float("inf"), float("-inf"))) else str(v)
            for v in vals
        ]
    if pd.api.types.is_datetime64_any_dtype(dt):
        out = []
        for v, m in zip(series.tolist(), series.isna().tolist()):
            out.append("NULL" if m else "'" + v.isoformat(sep=" ") + "'")
        return out
    out = []
    for v in series.tolist():
        if isinstance(v, str):
            out.append("'" + v.replace("'", "''") + "'")
        else:
            out.append(_sql_literal(v))
    return out


def df_to_sql_script(df, table, batch=100):
    """Genera un script DDL + INSERT del DataFrame (F3.4, formato sql).

    Portátil entre Postgres y SQLite: identificadores entrecomillados con
    `"` (y escapados), tipos derivados del dtype real (TEXT/BIGINT/
    DOUBLE PRECISION/BOOLEAN/TIMESTAMP) y `INSERT` multi-fila en lotes de
    `batch` filas. Nulos e infinidades → NULL. Un df de 0 filas genera solo
    el CREATE TABLE. Solo LEE el DataFrame.
    """
    cols = list(df.columns)
    dquote = '"'
    quoted = [dquote + str(c).replace(dquote, dquote * 2) + dquote for c in cols]
    col_list = ", ".join(quoted)

    lines = [
        "-- ============================================================",
        "-- Script generado por Cat_flip — Studio ETL (DDL + INSERT)",
        f"-- Tabla: {table} · {len(df)} fila(s) × {len(cols)} columna(s)",
        "-- Compatible con PostgreSQL y SQLite",
        "-- ============================================================",
        "",
        f'CREATE TABLE "{table}" (',
    ]
    for i, c in enumerate(cols):
        comma = "," if i < len(cols) - 1 else ""
        lines.append(f"    {quoted[i]} {_sql_type(df[c])}{comma}")
    lines.append(");")

    if len(df):
        # Literales por columna (vectorizado por dtype) y ensamblado en lotes
        col_lits = [_sql_column_literals(df.iloc[:, j]) for j in range(len(cols))]
        values_blocks = []
        for start in range(0, len(df), batch):
            end = min(start + batch, len(df))
            rows = [
                "(" + ", ".join(fila) + ")"
                for fila in zip(*(lits[start:end] for lits in col_lits))
            ]
            values_blocks.append(
                f"INSERT INTO \"{table}\" ({col_list}) VALUES\n" + ",\n".join(rows) + ";"
            )
        lines.append("")
        lines.extend(values_blocks)

    return "\n".join(lines) + "\n"

@app.route("/export_script", methods=["POST"])
def export_script():
    global code_log
    if not code_log:
        return jsonify({"error": "No hay pasos en el pipeline para exportar."}), 400

    data, error = _json_objeto()
    if error:
        return error
    filename = nombre_descarga(data.get("filename"), "pipeline_catflip")

    # Encabezado del script generado
    header = (
        "# ============================================================\n"
        "# Script generado por Cat_flip — Studio ETL\n"
        "# https://github.com/lpardo303/Cat_flip\n"
        "# ============================================================\n\n"
    )
    script_content = header + "\n\n".join(code_log)

    buf = io.BytesIO(script_content.encode("utf-8"))
    buf.seek(0)
    return send_file(
        buf,
        mimetype="text/x-python",
        as_attachment=True,
        download_name=f"{filename}.py"
    )


# ── Dashboard (prototipo Perspective): dataframe actual en Arrow IPC ────
# La pestaña Dashboard consume el dataframe vigente con Perspective local
# (WASM). Este endpoint es solo lectura: no toca el pipeline ni aplica la
# compuerta de calidad (no descarga un archivo). Devuelve un stream Arrow
# para conservar dtypes, nulos y fechas; si una columna object no es
# convertible, se convierte a texto para no romper el dashboard.

def _dashboard_cell_text(value):
    """Celda no escalar → texto o None (para el fallback de columnas object)."""
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass  # listas/dicts: pd.isna devuelve array o falla
    return str(value)


def _df_to_arrow_stream(df):
    import pyarrow as pa

    try:
        table = pa.Table.from_pandas(df, preserve_index=False)
    except Exception:
        safe = df.copy(deep=False)
        for col in safe.columns:
            if safe[col].dtype == object:
                safe[col] = pd.Series(
                    [_dashboard_cell_text(v) for v in safe[col].tolist()],
                    index=safe.index,
                    dtype="string",
                )
        table = pa.Table.from_pandas(safe, preserve_index=False)
    sink = pa.BufferOutputStream()
    with pa.ipc.new_stream(sink, table.schema) as writer:
        writer.write_table(table)
    return sink.getvalue().to_pybytes()


@app.route("/dashboard/data", methods=["GET"])
def dashboard_data():
    if current_df is None:
        return jsonify({"error": "No hay datos cargados."}), 400
    try:
        payload = _df_to_arrow_stream(current_df)
    except Exception as e:
        return jsonify({
            "error": f"No se pudo preparar el dataframe para el dashboard: {e}"
        }), 500
    resp = Response(payload, mimetype="application/vnd.apache.arrow.stream")
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route("/stats", methods=["GET"])
def stats():
    global current_df
    if current_df is None:
        return jsonify({"error": "No hay datos."}), 400
    
    stats = {}
    for col in current_df.columns:
        series = current_df[col]
        col_stats = {"dtype": str(series.dtype)}

        # Nulos: nunca debería fallar, pero se protege igual.
        try:
            col_stats["nulls"] = int(series.isna().sum())
        except Exception:
            col_stats["nulls"] = None

        # Únicos: en columnas de tipos mixtos/no hasheables se cuenta como texto.
        try:
            col_stats["unique"] = int(series.nunique())
        except TypeError:
            try:
                col_stats["unique"] = int(series.astype(str).nunique())
            except Exception:
                col_stats["unique"] = None

        # Métricas numéricas solo para columnas realmente numéricas.
        # Se normalizan a float y se captura cualquier error por tipos mixtos
        # (evita el TypeError: '<' not supported en columnas object).
        if pd.api.types.is_numeric_dtype(series):
            try:
                if series.isna().all():
                    col_stats["min"] = col_stats["max"] = col_stats["mean"] = None
                else:
                    col_stats["min"] = float(series.min())
                    col_stats["max"] = float(series.max())
                    col_stats["mean"] = round(float(series.mean()), 2)
            except (TypeError, ValueError):
                col_stats["min"] = col_stats["max"] = col_stats["mean"] = None

        # Top-5 valores para columnas categóricas (F3.2 Diagnostics):
        # texto/objeto + bool (pandas trata bool como numérico) + columnas
        # todas nulas (para que el front las muestre vacías, no ausentes).
        if (
            not pd.api.types.is_numeric_dtype(series)
            or pd.api.types.is_bool_dtype(series)
            or (not series.notna().any())
        ):
            try:
                vc = series.dropna().astype(str).value_counts().head(5)
                col_stats["top"] = [[str(v), int(c)] for v, c in vc.items()]
            except Exception:
                col_stats["top"] = []

        stats[col] = col_stats

    # Filas duplicadas exactas (F3.2 — KPI "Duplicados Excluidos")
    try:
        duplicates = int(current_df.duplicated().sum())
    except Exception:
        duplicates = None

    return jsonify({"columns": current_df.columns.tolist(), "stats": stats, "duplicates": duplicates})


@app.route("/lineage", methods=["GET"])
def lineage():
    """Grafo de linaje del pipeline (F3.3): cadena de pasos con su shape.

    Nodo 0 = dataset original (snapshot `history[0]`); nodo i = operación
    `op_history[i-1]` con el shape del snapshot `history[i]`. Los shapes
    salen gratis del historial de undo, así que no se guarda estado extra.
    """
    global current_df
    if current_df is None:
        return jsonify({"error": "No hay datos."}), 400

    nodes = []
    # Nodo fuente: snapshot original
    src_rows, src_cols = (list(history[0].shape) if history else list(current_df.shape))
    nodes.append({"id": 0, "op": "dataset", "params": {}, "rows": int(src_rows), "cols": int(src_cols)})

    # Nodos de operaciones (zip defensivo por si history y op_history difieren)
    for i, step in enumerate(op_history):
        snap_idx = i + 1
        if snap_idx < len(history):
            rows, cols = history[snap_idx].shape
        else:
            rows, cols = current_df.shape
        nodes.append({
            "id": snap_idx,
            "op": step.get("op", "?"),
            "params": step.get("params", {}) or {},
            "rows": int(rows),
            "cols": int(cols),
        })

    edges = [[i, i + 1] for i in range(len(nodes) - 1)]
    return jsonify({"nodes": nodes, "edges": edges})


# ── Diff entre dos estados del pipeline (roadmap "¿Qué cambió este paso?") ─


def _diff_value(v):
    """Celda o etiqueta → valor JSON seguro (null para nulos, str para el resto).

    Mismo criterio visible que `df_to_json` (el grid muestra strings), con
    los escalares numpy convertidos a Python para que `jsonify` no truene.
    """
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass  # valores no escalares (listas, arrays) → str() abajo
    if hasattr(v, "item"):
        try:
            v = v.item()
        except Exception:
            pass
    if isinstance(v, (bool, int, float, str)):
        return v
    return str(v)


def diff_snapshots(before, after, max_sample=20):
    """Resume qué cambió entre dos snapshots consecutivos de `history[]`.

    Alineación por etiqueta de índice: las operaciones de filtrado/limpieza
    conservan el índice original del upload, así que comparar por posición
    inventaría cambios en filas que solo se movieron de sitio. Con índice no
    único en alguno de los dos frames no hay alineación honesta posible →
    `aligned: false` y solo resumen de columnas (sin diff fila a fila).

    Devuelve: formas, filas/columnas añadidas y quitadas, deltas por columna
    (tipo, nulos, únicos, celdas cambiadas) y hasta `max_sample` celdas
    realmente cambiadas con su valor antes/después. Solo LEE los frames.
    """
    b_rows, b_cols = before.shape
    a_rows, a_cols = after.shape

    b_colset, a_colset = set(before.columns), set(after.columns)
    common_cols = [c for c in before.columns if c in a_colset]
    columns_added = [str(c) for c in after.columns if c not in b_colset]
    columns_removed = [str(c) for c in before.columns if c not in a_colset]

    aligned = bool(before.index.is_unique and after.index.is_unique)
    rows_added = rows_removed = None
    reordered = False
    columns = []
    columns_unchanged = 0
    changed_cells = None
    sample = []
    sample_truncated = False

    if aligned:
        common_idx = before.index.intersection(after.index)
        rows_removed = int(len(before.index.difference(after.index)))
        rows_added = int(len(after.index.difference(before.index)))
        # Mismo conjunto de filas pero en otro orden → solo reordenamiento
        reordered = (rows_added == 0 and rows_removed == 0
                     and not before.index.equals(after.index))
        b_part = before.loc[common_idx, common_cols]
        a_part = after.loc[common_idx, common_cols]
        changed_cells = 0

    for col in common_cols:
        b_s, a_s = before[col], after[col]
        entry = {
            "column": str(col),
            "dtype_before": str(b_s.dtype),
            "dtype_after": str(a_s.dtype),
            "nulls_before": int(b_s.isna().sum()),
            "nulls_after": int(a_s.isna().sum()),
            "unique_before": _nunique_safe(b_s),
            "unique_after": _nunique_safe(a_s),
            "changed": None,
        }
        if aligned:
            bc, ac = b_part[col], a_part[col]
            try:
                same = bc.eq(ac).fillna(False) | (bc.isna() & ac.isna())
            except (TypeError, ValueError):
                # Tipos incompatibles para == (p.ej. datetime vs str):
                # se comparan sus representaciones textuales.
                same = (bc.astype(str).eq(ac.astype(str)).fillna(False)
                        | (bc.isna() & ac.isna()))
            n = int((~same).sum())
            entry["changed"] = n
            changed_cells += n
            if n and len(sample) < max_sample:
                labels = (~same)[~same].index[: max_sample - len(sample)]
                for lab in labels:
                    sample.append({
                        "row": _diff_value(lab),
                        "column": str(col),
                        "before": _diff_value(bc.loc[lab]),
                        "after": _diff_value(ac.loc[lab]),
                    })
        differs = (entry["dtype_before"] != entry["dtype_after"]
                   or entry["nulls_before"] != entry["nulls_after"]
                   or entry["unique_before"] != entry["unique_after"]
                   or (entry["changed"] or 0) > 0)
        if differs:
            columns.append(entry)
        else:
            columns_unchanged += 1

    if changed_cells is not None:
        sample_truncated = changed_cells > len(sample)

    return {
        "before_shape": [int(b_rows), int(b_cols)],
        "after_shape": [int(a_rows), int(a_cols)],
        "aligned": aligned,
        "reordered": reordered,
        "rows_added": rows_added,
        "rows_removed": rows_removed,
        "columns_added": columns_added,
        "columns_removed": columns_removed,
        "columns": columns,
        "columns_unchanged": columns_unchanged,
        "changed_cells": changed_cells,
        "sample": sample,
        "sample_truncated": sample_truncated,
    }


def _nunique_safe(series):
    """Únicos con el mismo fallback anti-tipos-mixtos que /stats."""
    try:
        return int(series.nunique())
    except TypeError:
        try:
            return int(series.astype(str).nunique())
        except Exception:
            return None


@app.route("/step_diff", methods=["POST"])
def step_diff():
    """Diff entre el estado antes y después de un paso del pipeline.

    `index` (base 0) es la posición del paso en `op_history` — la misma que
    muestran las tarjetas del panel derecho. Compara `history[index]`
    (antes) con `history[index + 1]` (después): esos snapshots ya existen
    para el undo, así que no se guarda estado extra. SOLO LEE — consultar
    el diff jamás altera el pipeline.
    """
    global current_df
    if current_df is None:
        return jsonify({"error": "No hay datos cargados."}), 400

    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    index = data.get("index")
    if isinstance(index, bool) or not isinstance(index, int):
        return jsonify({"error": "Se requiere el índice del paso (entero)."}), 400
    if index < 0 or index >= len(op_history) or index + 1 >= len(history):
        return jsonify({"error": f"El paso {index + 1} no existe en el historial."}), 400

    step = op_history[index]
    result = diff_snapshots(history[index], history[index + 1])
    result.update({
        "success": True,
        "index": index,
        "op": step.get("op", "?"),
        "params": step.get("params", {}) or {},
    })
    return jsonify(result)


@app.route("/schema_rules", methods=["POST"])
def schema_rules_post():
    """Guarda la lista completa de reglas de validación de esquema.

    Valida TODA la lista antes de tocar `schema_rules` (fail-fast, sin
    estado parcial — patrón /apply_recipe): una regla mala → 400 citando
    «regla N» y la lista vigente queda intacta. Lista vacía = limpiar.
    Devuelve las reglas normalizadas y las violaciones ya calculadas.
    """
    global schema_rules, current_df
    if current_df is None:
        return jsonify({"error": "No hay datos cargados."}), 400

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("rules"), list):
        return jsonify({
            "error": "Se requiere JSON válido con la clave 'rules' (lista de reglas)."
        }), 400

    try:
        clean = validate_rules(current_df, data["rules"])
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    schema_rules = clean
    result = validate_schema(current_df, schema_rules)
    return jsonify({"success": True, "rules": schema_rules, **result})


@app.route("/schema_validate", methods=["GET"])
def schema_validate():
    """Violaciones actuales, recalculadas contra el df vigente.

    SOLO LEE — consultar la validación jamás altera el pipeline. Las
    reglas sobreviven a operaciones/undo/recarga; solo un upload nuevo las
    limpia (se recalculan contra el estado actual del dataset).
    """
    if current_df is None:
        return jsonify({"error": "No hay datos."}), 400
    result = validate_schema(current_df, schema_rules)
    return jsonify({"rules": schema_rules, **result})


@app.route("/correlations", methods=["GET"])
def correlations():
    """Matriz de correlación de Pearson de las columnas numéricas (roadmap).

    Alimenta el heatmap del tab Diagnóstico. SOLO LEE, como /stats.
    Excluye booleanos (pandas los trata como numéricos en `.corr()`),
    redondea a 4 decimales y convierte los NaN (columna constante o par sin
    variación) en `null` — nunca un NaN suelto, que rompería el
    `response.json()` del navegador. Con menos de 2 columnas numéricas
    devuelve `matrix` vacía y el front muestra su aviso.
    """
    global current_df
    if current_df is None:
        return jsonify({"error": "No hay datos."}), 400

    numeric = [
        c for c in current_df.columns
        if pd.api.types.is_numeric_dtype(current_df[c])
        and not pd.api.types.is_bool_dtype(current_df[c])
    ]
    if len(numeric) < 2:
        return jsonify({"columns": [str(c) for c in numeric], "matrix": []})

    # `.corr()` usa borrado por pares: cada par se calcula sobre las filas
    # donde ambos valores no son nulos (misma semántica que pandas).
    corr = current_df[numeric].corr()
    matrix = [
        [None if pd.isna(v) else round(float(v), 4) for v in row]
        for row in corr.to_numpy()
    ]
    return jsonify({"columns": [str(c) for c in numeric], "matrix": matrix})


@app.route("/benchmark", methods=["GET"])
def benchmark():
    """Tiempo por paso para la barra de benchmark (roadmap). SOLO LEE.

    `step_ms` es paralelo a `op_history` y se rebana con `zip`: un undo
    (que vacía `op_history` sin tocar `step_ms`) muestra solo los pasos
    vivos y un `/redo` recupera el MISMO tiempo medido originalmente.
    """
    global current_df
    if current_df is None:
        return jsonify({"error": "No hay datos."}), 400
    steps = [
        {"op": s.get("op", "?"), "ms": m}
        for s, m in zip(op_history, step_ms)
    ]
    return jsonify({
        "steps": steps,
        "total_ms": round(sum(st["ms"] for st in steps), 2),
    })


# ── TEMAS Y CONECTORES (libres para todos) ────────────────────────────
@app.route("/themes", methods=["GET"])
def themes_status():
    """Manifiesto de temas (Aurora y Solar) y conectores disponibles.

    Sin licencia ni gating: todo lo que anuncia esta ruta está disponible
    para cualquier instalación. SOLO LEE.
    """
    return jsonify({
        "themes": themes_pkg.theme_manifest(),
        "connectors": ["postgres", "s3", "bigquery"],
    })


@app.route("/themes/<theme_id>.css", methods=["GET"])
def theme_css(theme_id):
    """CSS de un tema — 404 si el id no está en el manifiesto.

    `themes.theme_css` valida el id contra el manifiesto antes de leer
    el fichero (la ruta sale del manifiesto, nunca del usuario).
    """
    css = themes_pkg.theme_css(theme_id)
    if css is None:
        return jsonify({"error": "No encontrado."}), 404
    return css, 200, {"Content-Type": "text/css; charset=utf-8"}


# ── AVISO DE VERSIÓN NUEVA ────────────────────────────────────────
# El servidor compara la ÚLTIMA release publicada en GitHub con
# `package.json` y el front pinta un toast con enlace solo si hay algo
# más nuevo. Best-effort: sin red, con rate limit o con un tag ilegible
# se responde 200 sin aviso — jamás bloquea ni rompe la app. SOLO LEE.
# El resultado queda cacheado (1 h si fue OK, 5 min si falló) para no
# agotar el rate limit anónimo de api.github.com (60 req/h por IP).
_RELEASE_TTL_OK = 3600
_RELEASE_TTL_ERR = 300
_RELEASE_REPO = os.environ.get("CATFLIP_GITHUB_REPO", "lpardo303/Cat_flip")
_RELEASE_CACHE = {"at": 0.0, "release": None, "failed": False}


def app_version():
    """Versión actual desde `package.json` (None si no se puede leer).

    Los builds congelados lo incluyen como dato en ambos specs, y en
    desarrollo y en el bundle comparten patrón: el fichero vive junto a
    `app.py`, así que basta la ruta relativa a `__file__`.
    """
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "package.json")
    try:
        with open(path, encoding="utf-8") as f:
            version = json.load(f).get("version")
    except (OSError, ValueError):
        return None
    return version if isinstance(version, str) and version else None


def parse_version(tag):
    """«v1.4.0» → (1, 4, 0); cualquier tag no numérico → None."""
    if not isinstance(tag, str):
        return None
    m = re.match(r"^v?(\d+(?:\.\d+)*)", tag.strip())
    if not m:
        return None
    return tuple(int(p) for p in m.group(1).split("."))


def is_newer(latest_tag, current_version):
    """True SOLO si `latest_tag` es estrictamente más nueva.

    Comparación numérica por componente (1.10 > 1.9 — nada lexicográfico)
    con relleno de longitudes distintas («1.4» == «1.4.0»). Si cualquiera
    de las dos no se puede interpretar, no se anuncia nada: ante la duda
    el usuario no ve un aviso falso.
    """
    a, b = parse_version(latest_tag), parse_version(current_version)
    if a is None or b is None:
        return False
    n = max(len(a), len(b))
    a += (0,) * (n - len(a))
    b += (0,) * (n - len(b))
    return a > b


def _fetch_release(repo):
    """Última release de GitHub o None — CUALQUIER fallo es None.

    Best-effort a propósito: sin red, timeout, 403 por rate limit o JSON
    inesperado significan simplemente «esta vez no hay aviso».
    """
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": f"CatFlip/{app_version() or 'dev'}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None
    return data if isinstance(data, dict) else None


def _cached_release():
    """Release con caché: 1 h si fue OK, 5 min si falló (reintentar pronto)."""
    now = time.time()
    ttl = _RELEASE_TTL_ERR if _RELEASE_CACHE["failed"] else _RELEASE_TTL_OK
    if _RELEASE_CACHE["at"] and now - _RELEASE_CACHE["at"] < ttl:
        return _RELEASE_CACHE["release"]
    release = _fetch_release(_RELEASE_REPO)
    _RELEASE_CACHE.update(at=now, release=release, failed=release is None)
    return release


@app.route("/version/check", methods=["GET"])
def version_check():
    """Comprobación manual de versión: última release de GitHub vs `package.json`.

    La llama el botón «Buscar actualizaciones» del pie; al arrancar la app no
    se hace ninguna petición. `update_available` solo es True si la release es
    interpretablemente más nueva; `checked=False` significa que GitHub no se
    pudo consultar (sin red, rate limit…).

    `?dismissed=<tag>` es la versión que el usuario ya descartó (la
    guarda el front en localStorage): el aviso no vuelve a aparecer
    mientras la release no supere TAMBIÉN a esa. Solo suprime si el tag
    descartado es interpretable — un valor corrupto en localStorage no
    puede callar los avisos para siempre. La caché solo guarda el fetch
    de GitHub, así que este cálculo es por petición y no la contamina.
    """
    current = app_version()
    release = _cached_release()
    latest = release.get("tag_name") if release else None
    update = bool(release and current and is_newer(latest, current))
    dismissed = (request.args.get("dismissed") or "").strip()
    if update and dismissed and parse_version(dismissed) is not None:
        update = is_newer(latest, dismissed)
    kind = updater.detect_install_kind()
    return jsonify({
        "current": current,
        "latest": latest,
        "html_url": release.get("html_url") if release else None,
        "published_at": release.get("published_at") if release else None,
        "update_available": update,
        "checked": release is not None,
        "install_kind": kind,
        "can_self_update": updater.can_self_update(kind),
        "update_hint": updater.update_hint(kind),
    })


# Una sola actualización a la vez (descarga + instalación).
_UPDATE_LOCK = threading.Lock()


@app.route("/update/install", methods=["POST"])
def update_install():
    """Descarga, verifica e instala la última release si hay una más nueva.

    Solo AppImage y el `.exe` de Windows pueden reemplazarse solos; en
    Flatpak la ruta responde 409 con las instrucciones para actualizar
    desde fuera (el sandbox no puede tocar /app y no se pide ningún
    permiso extra al manifiesto). Todo fallo es Best-effort: JSON con
    `error` y estado accionable, sin dejar ficheros temporales.
    """
    if not _UPDATE_LOCK.acquire(blocking=False):
        return jsonify({"error": "Ya hay una actualización en curso."}), 409
    try:
        current = app_version()
        release = _cached_release()
        latest = release.get("tag_name") if release else None
        if not (release and current and is_newer(latest, current)):
            return jsonify({"error": "No hay ninguna actualización disponible."}), 409
        kind = updater.detect_install_kind()
        try:
            resultado = updater.apply_update(release, kind)
        except updater.UpdateError as e:
            return jsonify({"error": str(e)}), e.status
        return jsonify(resultado)
    finally:
        _UPDATE_LOCK.release()


# ── CONECTORES REALES (libres para todos) ───────────────────────
# Sin gating: las rutas existen siempre; si falta el driver opcional, el
# conector responde con el error accionable que explica cómo instalarlo.
# La lógica pura (validación, quoting de identificadores, dtypes y driver
# opcional) vive en `connectors.py`; aquí solo se monta la respuesta.

def _imported_dataset_response(df, code, name, info, source):
    """Carga un df importado como dataset activo (mismo reset que /upload)."""
    global current_df, history, code_log, op_history, redo_history, schema_rules, step_ms
    current_df = normalize_read_nulls(df)
    full_code = f"import pandas as pd\n\n# Cargar archivo\n{code}"
    history = [current_df.copy()]
    code_log = [full_code]
    op_history = []
    redo_history = []
    schema_rules = []
    step_ms = []
    payload = {
        "success": True,
        "data": df_to_json(current_df),
        "sheets": [],
        "code": code_log[-1],
        "type_suggestions": detect_type_suggestions(current_df),
        "pii_suggestions": detect_pii_columns(current_df),
        "detected_encoding": None,
        "name": name,
        "source": source,
    }
    payload.update(info)
    return jsonify(payload)


@app.route("/connectors/postgres/import", methods=["POST"])
def connectors_postgres_import():
    """Lee una tabla de Postgres con SELECT limitado y la vuelve dataset."""
    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    try:
        params = clean_conn_params(data)
        table = data.get("table")
        if not isinstance(table, str) or not table.strip():
            raise ConnectorError("Falta el campo obligatorio «tabla» (table).")
        schema = data.get("schema") or "public"
        if not isinstance(schema, str) or not schema.strip():
            raise ConnectorError("El esquema debe ser texto (por defecto «public»).")
        limit = clean_import_limit(data.get("limit"))
        df, info = import_from_postgres(
            params, table.strip(), schema=schema.strip(), limit=limit
        )
    except ConnectorError as e:
        return jsonify({"error": str(e)}), e.status
    name = f"Postgres · {info['schema']}.{info['table']}"
    code = (
        f"# Cargado desde Postgres: {info['schema']}.{info['table']} "
        f"(SELECT, límite {info['limit']} filas, solo lectura)"
    )
    return _imported_dataset_response(df, code, name, info, "postgres")


@app.route("/connectors/s3/import", methods=["POST"])
def connectors_s3_import():
    """Descarga un objeto S3 (GET) y lo vuelve el dataset activo."""
    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    try:
        params = clean_s3_params(data)
        limit = clean_import_limit(data.get("limit"))
        df, info = import_from_s3(params, data.get("key"), limit=limit)
    except ConnectorError as e:
        return jsonify({"error": str(e)}), e.status
    name = f"S3 · s3://{info['bucket']}/{info['key']}"
    code = (
        f"# Cargado desde S3: s3://{info['bucket']}/{info['key']} "
        f"(GET, límite {info['limit']} filas, solo lectura)"
    )
    return _imported_dataset_response(df, code, name, info, "s3")


@app.route("/connectors/bigquery/import", methods=["POST"])
def connectors_bigquery_import():
    """Lee una tabla de BigQuery con SELECT limitado y la vuelve dataset."""
    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    try:
        params = clean_bq_params(data)
        table = data.get("table")
        if not isinstance(table, str) or not table.strip():
            raise ConnectorError("Falta el campo obligatorio «tabla» (table).")
        limit = clean_import_limit(data.get("limit"))
        df, info = import_from_bigquery(params, table.strip(), limit=limit)
    except ConnectorError as e:
        return jsonify({"error": str(e)}), e.status
    name = f"BigQuery · {info['project']}.{info['dataset']}.{info['table']}"
    code = (
        f"# Cargado desde BigQuery: {info['project']}.{info['dataset']}.{info['table']} "
        f"(SELECT, límite {info['limit']} filas, solo lectura)"
    )
    return _imported_dataset_response(df, code, name, info, "bigquery")


@app.route("/connectors/postgres/test", methods=["POST"])
def connectors_postgres_test():
    """Prueba de conexión (`SELECT version()`) — no toca el dataset."""
    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    try:
        return jsonify(test_connection(clean_conn_params(data)))
    except ConnectorError as e:
        return jsonify({"error": str(e)}), e.status


@app.route("/connectors/postgres/export", methods=["POST"])
def connectors_postgres_export():
    """Escribe `current_df` (el dataset completo, no el preview) en la tabla."""
    if current_df is None:
        return jsonify({"error": "No hay datos cargados."}), 400
    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    forced = _quality_force(data)
    if not forced:
        gate = _quality_gate_error()
        if gate:
            return gate
    try:
        params = clean_conn_params(data)
        table = data.get("table")
        if not isinstance(table, str) or not table.strip():
            raise ConnectorError("Falta el campo obligatorio «tabla» (table).")
        schema = data.get("schema") or "public"
        if not isinstance(schema, str) or not schema.strip():
            raise ConnectorError("El esquema debe ser texto (por defecto «public»).")
        mode = data.get("mode") or "replace"
        result = export_to_postgres(
            current_df, params, table.strip(), schema=schema.strip(), mode=mode
        )
    except ConnectorError as e:
        return jsonify({"error": str(e)}), e.status
    if forced:
        result["quality_override"] = True
    return jsonify(result)


@app.route("/connectors/s3/test", methods=["POST"])
def connectors_s3_test():
    """Prueba de acceso (`head_bucket`) — no toca el dataset."""
    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    try:
        return jsonify(test_s3_connection(clean_s3_params(data)))
    except ConnectorError as e:
        return jsonify({"error": str(e)}), e.status


@app.route("/connectors/s3/export", methods=["POST"])
def connectors_s3_export():
    """Sube `current_df` (el dataset completo) como CSV al objeto del bucket."""
    if current_df is None:
        return jsonify({"error": "No hay datos cargados."}), 400
    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    forced = _quality_force(data)
    if not forced:
        gate = _quality_gate_error()
        if gate:
            return gate
    try:
        params = clean_s3_params(data)
        result = export_to_s3(
            current_df, params, data.get("key"), mode=data.get("mode") or "overwrite"
        )
    except ConnectorError as e:
        return jsonify({"error": str(e)}), e.status
    if forced:
        result["quality_override"] = True
    return jsonify(result)


@app.route("/connectors/bigquery/test", methods=["POST"])
def connectors_bigquery_test():
    """Prueba de conexión (`SELECT 1`) — no toca el dataset."""
    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    try:
        return jsonify(test_bq_connection(clean_bq_params(data)))
    except ConnectorError as e:
        return jsonify({"error": str(e)}), e.status


@app.route("/connectors/bigquery/export", methods=["POST"])
def connectors_bigquery_export():
    """Carga `current_df` (el dataset completo) en `<dataset>.<tabla>`."""
    if current_df is None:
        return jsonify({"error": "No hay datos cargados."}), 400
    data, error = _json_objeto(permitir_vacio=True)
    if error:
        return error
    forced = _quality_force(data)
    if not forced:
        gate = _quality_gate_error()
        if gate:
            return gate
    try:
        params = clean_bq_params(data)
        table = data.get("table")
        if not isinstance(table, str) or not table.strip():
            raise ConnectorError("Falta el campo obligatorio «tabla» (table).")
        result = export_to_bigquery(
            current_df, params, table.strip(), mode=data.get("mode") or "replace"
        )
    except ConnectorError as e:
        return jsonify({"error": str(e)}), e.status
    if forced:
        result["quality_override"] = True
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=False, port=5050, host="127.0.0.1")
