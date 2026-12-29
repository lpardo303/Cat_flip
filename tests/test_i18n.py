"""Tests de i18n: backend mínimo, catálogo, plantilla, selector y mensajes.

Propiedades que defender:

1. Idioma de la petición: `?lang=` → cookie → `Accept-Language` → español.
2. El catálogo inglés (`static/i18n/en.json`) cubre todas las claves que usa la
   plantilla, con los mismos marcadores `{nombre}` y sin textos vacíos.
3. `/` renderiza la plantilla en el idioma activo (`lang`, textos y atributos),
   inyecta `CATFLIP_LANG`/`CATFLIP_I18N` e incluye el selector de idioma.
4. `?lang=en|es` fija la cookie `catflip_lang` para las siguientes peticiones;
   valores no soportados se ignoran.
5. `i18n.tr()` y `static/js/i18n.js` traducen, interpolan y caen al español.
6. Los mensajes visibles del backend se traducen al inglés con el catálogo
   (`error`, `message`, `update_hint`), incluidas plantillas y mensajes anidados;
   en español se devuelve el texto original.
"""
import ast
import io
import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

import app as app_module
import i18n

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "index.html"
CATALOG = ROOT / "static" / "i18n" / "en.json"
I18N_JS = ROOT / "static" / "js" / "i18n.js"
JS_DIR = ROOT / "static" / "js"
JS_MODULOS = ("app.js", "state.js", "api.js", "grid.js", "modals.js", "dashboard.js")


@pytest.fixture(autouse=True)
def refrescar_catalogo(monkeypatch):
    """Cada test parte de la caché limpia y de español fuera de petición."""
    i18n.reset_lang()
    i18n.reset_catalog_cache()
    yield
    i18n.reset_lang()


# ── Resolución de idioma ─────────────────────────────────────────────
@pytest.mark.parametrize("entrada,esperado", [
    ("es", "es"), ("es-ES", "es"), ("ES_mx", "es"),
    ("en", "en"), ("en-US", "en"), ("EN-gb", "en"),
    ("fr", None), ("", None), (None, None),
])
def test_normalize_lang(entrada, esperado):
    assert i18n.normalize_lang(entrada) == esperado


@pytest.mark.parametrize("cabecera,esperado", [
    ("en-US,en;q=0.9,es;q=0.8", "en"),
    ("es-ES,es;q=0.9,en;q=0.8", "es"),
    ("fr-FR,fr;q=0.9,en;q=0.7", "en"),
    ("fr-FR,de;q=0.9", None),
    ("es;q=0.5,en;q=0.9", "en"),
    ("en;q=0, es;q=0.9", "es"),
    ("en;q=0", None),
    ("", None),
])
def test_parse_accept_language(cabecera, esperado):
    assert i18n.parse_accept_language(cabecera) == esperado


def test_resolve_lang_prioridad_query_cookie_cabecera():
    assert i18n.resolve_lang(query="en", cookie="es", accept_language="es-ES") == "en"
    assert i18n.resolve_lang(query="fr", cookie="en", accept_language="es-ES") == "en"
    assert i18n.resolve_lang(query=None, cookie="fr", accept_language="en-US") == "en"
    assert i18n.resolve_lang(query=None, cookie=None, accept_language="en-US") == "en"
    assert i18n.resolve_lang() == "es"


# ── Catálogo y tr() ──────────────────────────────────────────────────
def test_catalogo_ingles_es_json_objeto_no_vacio():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    assert isinstance(data, dict) and len(data) > 100
    for clave, valor in data.items():
        assert isinstance(clave, str) and clave.strip()
        assert isinstance(valor, str) and valor.strip(), f"traducción vacía para {clave!r}"


def test_catalogo_conserva_los_marcadores_de_cada_clave():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    for clave, valor in data.items():
        marcadores_clave = set(re.findall(r"\{(\w+)\}", clave))
        marcadores_valor = set(re.findall(r"\{(\w+)\}", valor))
        assert marcadores_clave == marcadores_valor, (clave, valor)


def _claves_t(fuente):
    patron = r"""(?<![A-Za-z0-9_])t\(\s*(['"])((?:\\.|(?!\1).)*)\1"""
    return {
        ast.literal_eval(comilla + clave + comilla)
        for comilla, clave in re.findall(patron, fuente, re.S)
        if clave.strip()
    }


def test_todas_las_claves_de_la_plantilla_estan_en_el_catalogo():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    claves = _claves_t(TEMPLATE.read_text(encoding="utf-8"))
    assert len(claves) > 100
    faltan = sorted(k for k in claves if k not in data)
    assert not faltan, f"claves de la plantilla sin traducir: {faltan}"


def _claves_js(fuente):
    return _claves_t(fuente)


def test_todas_las_claves_de_los_modulos_js_estan_en_el_catalogo():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    claves = set()
    for nombre in JS_MODULOS:
        claves |= _claves_js((JS_DIR / nombre).read_text(encoding="utf-8"))
    assert len(claves) > 300
    faltan = sorted(k for k in claves if k not in data)
    assert not faltan, f"claves JS sin traducir: {faltan}"


def test_conectores_usan_valores_estables_del_backend():
    fuente = (JS_DIR / "modals.js").read_text(encoding="utf-8")
    # Las etiquetas se traducen, pero los valores enviados al backend son
    # códigos estables y no dependen del idioma de la interfaz.
    for valor in ("replace", "append", "overwrite", "fail"):
        assert re.search(rf"value:\s*['\"]{valor}['\"]", fuente), valor


def test_tr_es_devuelve_texto_fuente_e_interpola():
    i18n.set_lang("es")
    assert i18n.tr("Cargar archivo") == "Cargar archivo"
    assert i18n.tr("Carga un archivo {fmts} desde el panel izquierdo para empezar tu pipeline.",
                   fmts="CSV") == "Carga un archivo CSV desde el panel izquierdo para empezar tu pipeline."
    # Sin variables no se formatean llaves literales (regex, código)
    assert i18n.tr("^[A-Z]{2}\\d{4}$") == "^[A-Z]{2}\\d{4}$"


def test_tr_en_traduce_formatea_y_cae_al_espanol():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    i18n.set_lang("en")
    assert i18n.tr("Cargar archivo") == data["Cargar archivo"]
    clave = "{fmt} · arrastra varios para fusionarlos"
    assert i18n.tr(clave, fmt=".CSV") == data[clave].replace("{fmt}", ".CSV")
    assert i18n.tr("Texto que no está en el catálogo") == "Texto que no está en el catálogo"


def test_tr_en_catalogo_roto_o_ausente_no_rompe(tmp_path, monkeypatch):
    monkeypatch.setattr(i18n, "_CATALOG_PATH", tmp_path / "no_existe.json")
    i18n.reset_catalog_cache()
    i18n.set_lang("en")
    assert i18n.tr("Cargar archivo") == "Cargar archivo"


# ── Plantilla servida por `/` ────────────────────────────────────────
def test_index_por_defecto_es_espanol(client):
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert '<html lang="es">' in html
    assert "Cargar archivo" in html
    assert 'id="lang-toggle"' in html
    assert 'window.CATFLIP_LANG = "es"' in html
    assert "Upload file" not in html
    assert "catflip_lang" not in resp.headers.get("Set-Cookie", "")


def test_index_con_accept_language_en_sale_en_ingles(client):
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    resp = client.get("/", headers={"Accept-Language": "en-US,en;q=0.9"})
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert '<html lang="en">' in html
    assert f'>{data["Cargar archivo"]}<' in html
    assert f'>{data["Fuente de datos"]}<' in html
    assert ">Cargar archivo<" not in html
    assert 'placeholder="Buscar en tabla..."' not in html
    assert 'window.CATFLIP_LANG = "en"' in html
    assert f'"Cargar archivo": "{data["Cargar archivo"]}"' in html
    # Atributos traducidos (title, aria-label, placeholder, options)
    assert f'placeholder="{data["Buscar en tabla..."]}"' in html
    assert f'aria-label="{data["Panel de transformaciones"]}"' in html
    assert f'title="{data["Colapsar/expandir panel izquierdo"]}"' in html
    assert f'>{data["no-nulo — sin celdas vacías"]}<' in html


def test_index_accept_language_es_queda_en_espanol(client):
    resp = client.get("/", headers={"Accept-Language": "es-ES,es;q=0.9"})
    html = resp.get_data(as_text=True)
    assert '<html lang="es">' in html
    assert "Cargar archivo" in html
    assert "Upload file" not in html


def test_cookie_de_idioma_manda_sobre_accept_language(client):
    client.set_cookie(i18n.COOKIE_NAME, "en")
    resp = client.get("/", headers={"Accept-Language": "es-ES,es;q=0.9"})
    html = resp.get_data(as_text=True)
    assert '<html lang="en">' in html
    assert "Upload file" in html


def test_query_lang_manda_y_fija_cookie(client):
    client.set_cookie(i18n.COOKIE_NAME, "es")
    resp = client.get("/?lang=en", headers={"Accept-Language": "es-ES,es;q=0.9"})
    html = resp.get_data(as_text=True)
    assert '<html lang="en">' in html
    assert "Upload file" in html
    cookie = resp.headers.get("Set-Cookie", "")
    assert "catflip_lang=en" in cookie
    assert "Path=/" in cookie
    assert "SameSite=Lax" in cookie
    # La cookie queda fijada: la siguiente petición sin query sigue en inglés
    resp2 = client.get("/", headers={"Accept-Language": "es-ES,es;q=0.9"})
    assert '<html lang="en">' in resp2.get_data(as_text=True)


def test_query_lang_invalido_se_ignora_y_no_fija_cookie(client):
    client.set_cookie(i18n.COOKIE_NAME, "es")
    resp = client.get("/?lang=fr")
    html = resp.get_data(as_text=True)
    assert '<html lang="es">' in html
    assert "catflip_lang" not in resp.headers.get("Set-Cookie", "")


def test_hay_selector_de_idioma_accesible_en_ambos_idiomas(client):
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    es = client.get("/").get_data(as_text=True)
    assert 'id="lang-toggle"' in es
    assert "toggleLanguage()" in es
    assert 'title="Cambiar a inglés"' in es
    assert 'aria-label="Cambiar a inglés"' in es
    assert 'id="lang-label">EN<' in es
    en = client.get("/?lang=en").get_data(as_text=True)
    assert f'title="{data["Cambiar a español"]}"' in en
    assert f'aria-label="{data["Cambiar a español"]}"' in en
    assert 'id="lang-label">ES<' in en


def test_el_catalogo_estatico_se_sirve_por_http(client):
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    resp = client.get("/static/i18n/en.json")
    assert resp.status_code == 200
    assert json.loads(resp.get_data(as_text=True)) == data


def test_el_script_i18n_se_sirve_por_http(client):
    resp = client.get("/static/js/i18n.js")
    assert resp.status_code == 200
    assert "toggleLanguage" in resp.get_data(as_text=True)


# ── JS del front (Node + VM, sin navegador) ──────────────────────────
def _run_node(script):
    node = shutil.which("node")
    if not node:
        pytest.skip("node no está instalado")
    return subprocess.run(
        [node, "-e", script, str(I18N_JS)],
        capture_output=True, text=True, check=True,
    ).stdout.strip().splitlines()[-1]


def test_js_t_traduce_interpola_y_cae_al_espanol():
    script = r"""
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const ctx = {
  window: { CATFLIP_LANG: 'en', CATFLIP_I18N: { 'Cargar archivo': 'Upload file',
    '{fmt} · arrastra varios para fusionarlos': '{fmt} · drag several to merge them' } },
  document: { documentElement: { lang: 'en' }, cookie: '' },
};
ctx.window.location = { reloaded: 0, reload() { this.reloaded += 1; } };
vm.createContext(ctx);
vm.runInContext(src, ctx);
const out = {
  tr: ctx.window.t('Cargar archivo'),
  interp: ctx.window.t('{fmt} · arrastra varios para fusionarlos', { fmt: '.CSV' }),
  fallback: ctx.window.t('no está en catálogo'),
};
ctx.window.setLanguage('es');
out.cookie = ctx.document.cookie;
out.reloaded = ctx.window.location.reloaded;
ctx.window.CATFLIP_LANG = 'es';
out.es = ctx.window.t('Cargar archivo');
console.log(JSON.stringify(out));
"""
    res = json.loads(_run_node(script))
    assert res["tr"] == "Upload file"
    assert res["interp"] == ".CSV · drag several to merge them"
    assert res["fallback"] == "no está en catálogo"
    assert "catflip_lang=es" in res["cookie"]
    assert "Path=/" in res["cookie"] and "SameSite=Lax" in res["cookie"]
    assert res["reloaded"] == 1
    assert res["es"] == "Cargar archivo"


# ── Mensajes visibles del backend (fase 3) ───────────────────────────
BACKEND_MODULOS = ("app.py", "operations.py", "recipes.py", "connectors.py", "updater.py")


def test_translate_message_es_devuelve_el_texto_original():
    i18n.set_lang("es")
    texto = "No hay datos cargados."
    assert i18n.translate_message(texto) == texto


def test_translate_message_en_exacto_plantilla_y_fallback():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    i18n.set_lang("en")
    assert i18n.translate_message("No hay datos cargados.") == data["No hay datos cargados."]
    clave = "Modo desconocido: {mode} (usa 'dynamic' o 'template')."
    esperado = data[clave].replace("{mode}", "'x'")
    assert i18n.translate_message("Modo desconocido: 'x' (usa 'dynamic' o 'template').") == esperado
    assert i18n.translate_message("Texto ajeno al catálogo") == "Texto ajeno al catálogo"


def test_translate_message_en_traduce_mensajes_anidados_y_etiquetas():
    i18n.set_lang("en")
    anidado = i18n.translate_message(
        "El paso 2 (merge) falló: La columna 'x' no existe en el dataset."
    )
    assert anidado.startswith("Step 2 (merge) failed: Column 'x' does not exist")
    etiqueta = i18n.translate_message(
        "La regla 1: el mínimo debe ser numérico, got 'x'."
    )
    assert "minimum" in etiqueta and "mínimo" not in etiqueta
    assert i18n.translate_message("Falta el campo obligatorio «base de datos» (dbname).") == (
        "Missing required field «database» (dbname)."
    )


def test_errores_en_ingles_no_traducen_nombres_de_columna_ni_datos(client):
    en = {"Accept-Language": "en-US,en;q=0.9"}
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    # El nombre de la columna es una clave del catálogo; no debe traducirse.
    assert "Cargar archivo" in data
    resp = client.post(
        "/upload",
        data={"file": (io.BytesIO(b"a,b\n1,2\n"), "datos.csv")},
        content_type="multipart/form-data",
        headers=en,
    )
    assert resp.status_code == 200
    resp = client.post(
        "/operation",
        json={"operation": "change_type", "params": {"column": "Cargar archivo", "dtype": "int"}},
        headers=en,
    )
    assert resp.get_json()["error"] == "Missing column(s): Cargar archivo"
    # Mensaje anidado: se traduce el mensaje, no el nombre de columna.
    receta = {
        "version": 1,
        "steps": [{"op": "change_type", "params": {"column": "Cargar archivo", "dtype": "int"}}],
    }
    error = client.post("/recipe_preview", json=receta, headers=en).get_json()["error"]
    assert error == "Step 1 (change_type) failed: Missing column(s): Cargar archivo"
    # Datos del usuario en un mensaje de plantilla: tampoco se traducen.
    i18n.set_lang("en")
    assert i18n.translate_message(
        "La columna 'Ventas Q4' no existe en el dataset."
    ) == "Column 'Ventas Q4' does not exist in the dataset."
    assert i18n.translate_message(
        "La columna 'No hay datos cargados.' no existe en el dataset."
    ) == "Column 'No hay datos cargados.' does not exist in the dataset."
    i18n.reset_lang()


def test_plantillas_integradas_en_ingles_y_columna_origen_coherente(client, tmp_path, monkeypatch):
    monkeypatch.setenv("CATFLIP_RECIPES_PATH", str(tmp_path / "recipes.json"))
    en = {"Accept-Language": "en-US,en;q=0.9"}
    data = client.get("/recipes", headers=en).get_json()
    por_id = {t["id"]: t for t in data["templates"]}
    assert por_id["limpieza_basica"]["name"] == "Basic cleanup"
    assert por_id["limpieza_basica"]["description"].startswith("Trims spaces")
    assert por_id["texto_limpio"]["name"] == "Clean text"
    assert por_id["sin_duplicados"]["name"] == "No duplicates or empty rows"
    assert por_id["solo_duplicados"]["name"] == "Remove duplicates"
    usado = client.post(
        "/recipes/use", json={"kind": "template", "id": "texto_limpio"}, headers=en
    ).get_json()
    assert usado["name"] == "Clean text"
    assert usado["description"].startswith("Trims extra spaces")
    html = client.get("/?lang=en").get_data(as_text=True)
    assert "«Archivo de origen» column" in html
    assert "Source file" not in html


def test_catalogo_cubre_mensajes_estaticos_del_backend():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    faltan = set()
    for nombre in BACKEND_MODULOS:
        tree = ast.parse((ROOT / nombre).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            valores = []
            if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
                valores = node.exc.args[:1]
            elif isinstance(node, ast.Dict):
                for k, v in zip(node.keys, node.values):
                    if isinstance(k, ast.Constant) and k.value in (
                        "error", "warning", "message", "msg", "detail"
                    ):
                        valores.append(v)
            for v in valores:
                if isinstance(v, ast.Constant) and isinstance(v.value, str):
                    if v.value not in data:
                        faltan.add((nombre, v.value))
    assert not faltan, f"mensajes del backend sin traducir: {sorted(faltan)}"
    # Etiquetas y motivos que se insertan dentro de otros mensajes
    for clave in ("mínimo", "máximo", "base de datos", "usuario", "región",
                  "proyecto", "ruta destino", "ruta del objeto", "nombre",
                  "descripción", "no se permiten f-strings"):
        assert clave in data, clave


def _subir_csv(client, headers):
    return client.post(
        "/upload",
        data={"file": (io.BytesIO(b"a,b\n1,2\n"), "datos.csv")},
        content_type="multipart/form-data",
        headers=headers,
    )


def test_api_en_devuelve_errores_en_ingles_y_es_en_espanol(client):
    en = {"Accept-Language": "en-US,en;q=0.9"}
    es = {"Accept-Language": "es-ES,es;q=0.9"}

    assert client.post("/undo", headers=en).get_json()["error"] == "No more steps to undo."
    assert client.post("/undo", headers=es).get_json()["error"] == "No hay más pasos para deshacer."
    assert client.post("/operation", json={}, headers=en).get_json()["error"] == "No data loaded."
    assert client.post("/connectors/postgres/test", json={"host": "localhost"}, headers=en).get_json()["error"] == (
        "Missing required field «database» (dbname)."
    )
    assert client.post("/connectors/s3/test", json={"bucket": "abc"}, headers=en).get_json()["error"] == (
        "Missing required field «region» (region)."
    )

    assert _subir_csv(client, en).status_code == 200
    assert client.post("/apply_recipe", json={"version": 2}, headers=en).get_json()["error"] == (
        "Unsupported recipe version: 2 (expected 1)."
    )
    assert client.post("/operation", json={"operation": "nope"}, headers=en).get_json()["error"] == (
        "Unrecognized operation 'nope'."
    )
    assert client.post("/operation", json={"operation": "nope"}, headers=es).get_json()["error"] == (
        "Operación 'nope' no reconocida."
    )

    receta = {"version": 1, "steps": [{"op": "merge", "params": {}}]}
    error = client.post("/recipe_preview", json=receta, headers=en).get_json()["error"]
    assert error == (
        "Step 1 (merge): No right frame loaded. Load a second dataset from the Join modal."
    )
    receta_mala = {"version": 1, "steps": [{"op": "change_type", "params": {"column": "zzz", "dtype": "int"}}]}
    error = client.post("/recipe_preview", json=receta_mala, headers=en).get_json()["error"]
    assert error.startswith("Step 1 (change_type) failed: ") and "no existe" not in error


def test_version_check_traduce_update_hint(client, monkeypatch):
    monkeypatch.setattr(app_module, "_cached_release", lambda: None)
    monkeypatch.setattr(app_module.updater, "detect_install_kind", lambda: "dev")
    en = {"Accept-Language": "en-US"}
    es = {"Accept-Language": "es-ES"}
    assert client.get("/version/check", headers=en).get_json()["update_hint"] == (
        "You are running Cat_flip from source; update with git pull."
    )
    assert client.get("/version/check", headers=es).get_json()["update_hint"] == (
        "Estás ejecutando Cat_flip desde el código; actualiza con git pull."
    )


def test_js_toggle_language_cambia_del_idioma_actual_al_otro():
    script = r"""
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const ctx = {
  window: { CATFLIP_LANG: 'es', CATFLIP_I18N: {} },
  document: { documentElement: { lang: 'es' }, cookie: '' },
};
ctx.window.location = { reload() {} };
vm.createContext(ctx);
vm.runInContext(src, ctx);
ctx.window.toggleLanguage();
console.log(ctx.document.cookie);
"""
    assert "catflip_lang=en" in _run_node(script)
