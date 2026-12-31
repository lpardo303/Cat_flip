#!/usr/bin/env python3
"""Smoke de un paquete ya arrancado: ¿lee de verdad los fixtures?

Lo que un entorno de desarrollo da por hecho no está garantizado dentro de un
bundle: los `hiddenimports` (`formats`, `python_calamine`) y los `datas`
(plantillas, `static`) son justo lo que el venv no necesita y el paquete sí.
Si falta, el binario arranca, sirve `/` y luego devuelve 500 al subir un
`.xls`, o pinta una página sin los formatos. Por eso el smoke no se conforma
con que `/` responda.

Este script no construye nada ni sabe de sistemas operativos: se apunta a una
URL ya levantada y comprueba, con los fixtures reales del repo, que el
paquete lee cada formato. Lo usan los tres formatos del release (AppImage,
Flatpak y `.exe`) a través de `scripts/smoke_package.sh`, y también sirve
contra `dist/CatFlip` sin empaquetar.

Uso:
    python scripts/smoke_lecturas.py [--base-url http://127.0.0.1:5050]

Sale 1 con el error exacto si algo falla.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))  # `formats` vive en la raíz del repo

import formats  # noqa: E402 — después de ajustar sys.path
import themes  # noqa: E402 — manifiesto de temas (Aurora y Solar)

# En Windows, con stdout redirigido el codec es cp1252 y un «✅» lanza
# UnicodeEncodeError justo cuando el smoke acaba de pasar. UTF-8 explícito:
# los emoji son parte de la salida legible y el log de la CI los muestra bien.
for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        _flujo.reconfigure(encoding="utf-8", errors="replace")

FIXTURES = RAIZ / "tests" / "fixtures"

# Formato → (columnas esperadas, filas). Los nombres salen de los fixtures
# reales, así que un cambio de motor que altere el contrato de lectura se ve
# aquí, en el artefacto, no solo en los tests.
CASOS = [
    ("ventas.xls", ["Nombre", "Edad", "Ciudad", "Salario"], 3),
    ("ventas.ods", ["Nombre", "Edad", "Ciudad", "Salario"], 3),
    ("hojas.xlsb", [1, 2], 4),
    ("ventas.parquet", ["Nombre", "Edad", "Ciudad", "Salario"], 3),
    ("ventas.json", ["Nombre", "Edad", "Ciudad", "Salario"], 3),
    (
        "contrato.xlsx",
        ["Nombre", "Edad", "Salario", "Activo", "Fecha", "Ciudad", "Vacio", "Nota"],
        3,
    ),
]


def _multipart(nombre, contenido):
    limite = uuid.uuid4().hex
    cuerpo = (
        f"--{limite}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{nombre}"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode() + contenido + f"\r\n--{limite}--\r\n".encode()
    return cuerpo, f"multipart/form-data; boundary={limite}"


def _auth_headers():
    """Cabecera con el token de arranque (el servidor local lo exige)."""
    return {"X-Catflip-Token": os.environ.get("CATFLIP_TOKEN", "")}


def _post(base, ruta, nombre, contenido):
    cuerpo, tipo = _multipart(nombre, contenido)
    peticion = urllib.request.Request(
        f"{base}{ruta}", data=cuerpo, method="POST",
        headers={"Content-Type": tipo, **_auth_headers()},
    )
    try:
        with urllib.request.urlopen(peticion, timeout=180) as respuesta:
            return json.loads(respuesta.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detalle = error.read().decode("utf-8", "replace")[:400]
        raise SystemExit(f"✘ {ruta} con {nombre}: HTTP {error.code} → {detalle}")


def _get(base, ruta):
    peticion = urllib.request.Request(f"{base}{ruta}", headers=_auth_headers())
    with urllib.request.urlopen(peticion, timeout=30) as respuesta:
        return respuesta.read().decode("utf-8", "replace")


def _get_css(base, ruta):
    """Devuelve (Content-Type, texto). Un 404 aquí es un `datas` olvidado."""
    try:
        peticion = urllib.request.Request(f"{base}{ruta}", headers=_auth_headers())
        with urllib.request.urlopen(peticion, timeout=30) as respuesta:
            return (
                respuesta.headers.get("Content-Type", ""),
                respuesta.read().decode("utf-8", "replace"),
            )
    except urllib.error.HTTPError as error:
        raise SystemExit(
            f"✘ {ruta}: HTTP {error.code} — falta el recurso en el bundle "
            "(revisa los `datas` del .spec)"
        )


def _get_bytes(base, ruta):
    peticion = urllib.request.Request(f"{base}{ruta}", headers=_auth_headers())
    with urllib.request.urlopen(peticion, timeout=30) as respuesta:
        return respuesta.read()


def _comprobar_fuentes_locales(base):
    """Fuentes locales: sin Google Fonts y con todos los woff2 servidos.

    Si falta `static/fonts` en el bundle, la página cae a fuentes del sistema
    (parece funcionar) o intenta salir a Google Fonts. Este check exige el CSS
    local, sus URLs relativas y que cada woff2 viaje de verdad.
    """
    html = _get(base, "/")
    if "fonts.googleapis.com" in html or "fonts.gstatic.com" in html:
        raise SystemExit("✘ la página apunta a Google Fonts: faltan las fuentes locales")
    if "/static/fonts/fonts.css" not in html:
        raise SystemExit("✘ la página no enlaza /static/fonts/fonts.css")
    tipo, css = _get_css(base, "/static/fonts/fonts.css")
    if "text/css" not in tipo:
        raise SystemExit(f"✘ /static/fonts/fonts.css servido como «{tipo}», no text/css")
    if "fonts.googleapis" in css or "fonts.gstatic" in css:
        raise SystemExit("✘ fonts.css todavía apunta a Google Fonts")
    urls = sorted(set(re.findall(r"url\(([^)]+)\)", css)))
    if len(urls) < 8:
        raise SystemExit(f"✘ fonts.css declara solo {len(urls)} fuentes woff2; faltan subconjuntos")
    for url in urls:
        nombre = url.strip().strip("'\"")
        if nombre.startswith(("http://", "https://", "//", "/")):
            raise SystemExit(f"✘ fonts.css debe usar rutas relativas locales: {nombre}")
        datos = _get_bytes(base, f"/static/fonts/{nombre}")
        if not datos.startswith(b"wOF2") or len(datos) < 1000:
            raise SystemExit(f"✘ /static/fonts/{nombre} no es un woff2 válido ({len(datos)} bytes)")
    print(f"✅ fuentes locales: {len(urls)} woff2 servidos sin Google Fonts")


def _comprobar_temas(base):
    """Manifiesto de /themes y CSS de cada tema (Aurora y Solar).

    Los temas son libres para todos, así que el smoke los exige siempre: un
    `datas` olvidado de `themes/` en el .spec daría 404 y cortaría aquí.
    """
    estado = json.loads(_get(base, "/themes"))
    if set(estado) != {"themes", "connectors"}:
        raise SystemExit(f"✘ /themes devolvió las claves {sorted(estado)}")
    esperados = [t["id"] for t in themes.THEMES]
    obtenidos = [t["id"] for t in estado["themes"]]
    if obtenidos != esperados:
        raise SystemExit(f"✘ /themes lista {obtenidos} ≠ {esperados}")
    if estado["connectors"] != ["postgres", "s3", "bigquery"]:
        raise SystemExit(f"✘ /themes anuncia conectores {estado['connectors']}")
    print(f"✅ /themes: {len(esperados)} temas ({', '.join(esperados)}) y conectores")
    for tema in themes.THEMES:
        ruta = f"/themes/{tema['id']}.css"
        tipo, css = _get_css(base, ruta)
        if "text/css" not in tipo:
            raise SystemExit(f"✘ {ruta} servido como «{tipo}», no text/css")
        if len(css.strip()) < 50:
            raise SystemExit(f"✘ {ruta} devuelve {len(css.strip())} bytes: CSS vacío")
        print(f"✅ {ruta} → {len(css)} bytes de CSS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:5050")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    # 1) La página debe anunciar los formatos: formats.py + Jinja en el bundle.
    html = _get(base, "/")
    if formats.read_accept() not in html:
        raise SystemExit(
            f"✘ la página no anuncia {formats.read_accept()}: el bundle no "
            "trajo formats.py o la plantilla quedó vieja"
        )
    if "window.CATFLIP_FORMATS" not in html:
        raise SystemExit("✘ la página no inyecta window.CATFLIP_FORMATS")
    print(f"✅ página con los {len(formats.READ_EXTS)} formatos")

    # 1b) Fuentes incluidas en el paquete: sin peticiones a Google Fonts.
    _comprobar_fuentes_locales(base)

    # 2) Cada fixture real tiene que leerse con el binario.
    for nombre, columnas, filas in CASOS:
        ruta = FIXTURES / nombre
        datos = _post(base, "/upload", ruta.name, ruta.read_bytes())
        if not datos.get("success"):
            raise SystemExit(f"✘ {nombre}: respuesta sin success → {datos}")
        obtenidas = datos["data"]["columns"]
        if obtenidas != columnas:
            raise SystemExit(f"✘ {nombre}: columnas {obtenidas} ≠ {columnas}")
        if datos["data"]["total_rows"] != filas:
            raise SystemExit(
                f"✘ {nombre}: {datos['data']['total_rows']} filas ≠ {filas}"
            )
        print(f"✅ {nombre} → {len(columnas)} columnas × {filas} filas")

    # 3) El selector de hoja también vive en el paquete (y descarta la de gráfico)
    hojas = _post(
        base, "/get_sheets", "contrato.xlsx", (FIXTURES / "contrato.xlsx").read_bytes()
    )
    if hojas.get("sheets") != ["ventas", "combinadas", "Oculta"]:
        raise SystemExit(f"✘ /get_sheets devolvió {hojas.get('sheets')}")
    print("✅ /get_sheets lista las 3 hojas de trabajo y descarta la de gráfico")

    # 4) Temas (Aurora y Solar), libres para todos: manifiesto y CSS real.
    _comprobar_temas(base)

    checks = 4 + len(CASOS) + 1 + len(themes.THEMES)
    print(f"\n{checks} comprobaciones OK contra {base}")


if __name__ == "__main__":
    main()
