"""Privacidad al arrancar: sin red, fuentes locales y versión manual.

Propiedades que defender:

1. La página no carga Google Fonts ni hace preconnect externo.
2. Las fuentes locales existen, son woff2 válidos y se sirven por /static/fonts/.
3. La comprobación de versión no se lanza sola al cargar: solo la llama el
   botón manual del pie.
4. Abrir la página no hace ninguna petición HTTP desde el servidor.
"""
import re
from pathlib import Path

import app as app_module

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "static" / "fonts"
APP_JS = ROOT / "static" / "js" / "app.js"


def test_plantilla_usa_fuentes_locales_y_boton_manual(client):
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "fonts.googleapis.com" not in html
    assert "fonts.gstatic.com" not in html
    assert "/static/fonts/fonts.css" in html
    assert 'id="version-check-btn"' in html


def test_fuentes_locales_existen_y_se_sirven(client):
    css_path = FONTS / "fonts.css"
    assert css_path.is_file()
    css = css_path.read_text(encoding="utf-8")
    assert "fonts.googleapis" not in css
    assert "fonts.gstatic" not in css

    urls = sorted(set(re.findall(r"url\(([^)]+)\)", css)))
    assert len(urls) >= 8, "faltan subconjuntos latin y latin-ext"

    resp_css = client.get("/static/fonts/fonts.css")
    assert resp_css.status_code == 200
    assert "text/css" in resp_css.content_type

    for raw in urls:
        nombre = raw.strip().strip("'\"")
        assert not nombre.startswith(("http://", "https://", "//", "/"))
        archivo = FONTS / nombre
        assert archivo.is_file(), f"falta {nombre}"
        assert archivo.stat().st_size > 1000
        assert archivo.read_bytes()[:4] == b"wOF2"
        resp = client.get(f"/static/fonts/{nombre}")
        assert resp.status_code == 200
        assert resp.data[:4] == b"wOF2"


def test_js_no_comprueba_version_al_arrancar():
    fuente = APP_JS.read_text(encoding="utf-8")
    assert not re.search(r"setTimeout\s*\(\s*checkNewVersion", fuente)
    assert not re.search(r"(?m)^\s*checkNewVersion\(\s*\)\s*;", fuente)
    assert "fonts.googleapis" not in fuente
    assert "versionCheckBtn.addEventListener('click'" in fuente


def test_abrir_la_pagina_no_hace_peticiones_http(client, monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("petición de red al abrir la app")

    monkeypatch.setattr(app_module.urllib.request, "urlopen", boom)
    assert client.get("/").status_code == 200
    assert client.get("/static/fonts/fonts.css").status_code == 200


def test_documentacion_privacidad_refleja_arranque_sin_red():
    readme_en = (ROOT / "README.md").read_text(encoding="utf-8")
    readme_es = (ROOT / "README.es.md").read_text(encoding="utf-8")
    referencia = (ROOT / "docs" / "REFERENCIA_TECNICA.md").read_text(encoding="utf-8")

    assert "On start, the app makes no network connections" in readme_en
    assert "Check for updates" in readme_en
    assert "fonts from Google Fonts and asks the GitHub API" not in readme_en
    assert "Al arrancar, la app no hace ninguna conexión de red" in readme_es
    assert "Buscar actualizaciones" in readme_es
    assert "fuentes de Google Fonts y consulta a la API" not in readme_es
    assert "Al arrancar: ninguna" in referencia
    assert "Buscar actualizaciones" in referencia
    assert "carga la hoja de estilos de\n  `fonts.googleapis.com`" not in referencia
