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
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))  # `formats` vive en la raíz del repo

import formats  # noqa: E402 — después de ajustar sys.path
import premium  # noqa: E402 — manifiesto de temas, para saber qué exigir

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
            f"✘ {ruta}: HTTP {error.code} — el bundle no trae premium/themes "
            "(revisa el `datas` de premium en el .spec)"
        )


def _comprobar_premium(base, exigir):
    """Superficie Open Core: contrato de /premium/status y, con licencia, CSS.

    Sin --exigir-premium solo se valida el contrato (sin licencia las listas
    van vacías). Con el flag, el smoke corre con una licencia de prueba y
    exige que el manifiesto liste los temas reales y que cada CSS responda: es
    lo único que toca los ficheros de `premium/themes`, que solo usan quienes
    pagan.
    """
    estado = json.loads(_get(base, "/premium/status"))
    if set(estado) != {"licensed", "themes", "connectors"}:
        raise SystemExit(f"✘ /premium/status devolvió las claves {sorted(estado)}")
    if not exigir:
        print(f"✅ /premium/status (licensed={estado['licensed']})")
        return
    if not estado["licensed"]:
        raise SystemExit(
            "✘ /premium/status dice licensed=false: el smoke arranca el bundle "
            "con CATFLIP_PREMIUM_KEY, así que o no llega al proceso o el "
            "paquete no lee la licencia"
        )
    esperados = [t["id"] for t in premium.THEMES]
    obtenidos = [t["id"] for t in estado["themes"]]
    if obtenidos != esperados:
        raise SystemExit(f"✘ /premium/status lista {obtenidos} ≠ {esperados}")
    print(f"✅ /premium/status con licencia: {len(esperados)} temas ({', '.join(esperados)})")
    for tema in premium.THEMES:
        ruta = f"/premium/themes/{tema['id']}.css"
        tipo, css = _get_css(base, ruta)
        if "text/css" not in tipo:
            raise SystemExit(f"✘ {ruta} servido como «{tipo}», no text/css")
        if len(css.strip()) < 50:
            raise SystemExit(f"✘ {ruta} devuelve {len(css.strip())} bytes: CSS vacío")
        print(f"✅ {ruta} → {len(css)} bytes de CSS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:5050")
    parser.add_argument(
        "--exigir-premium",
        action="store_true",
        help="exige licencia activa, manifiesto con todos los temas y CSS servido",
    )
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

    # 4) Superficie Open Core: el contrato de /premium/status y, con
    #    --exigir-premium (lo que hace smoke_package.sh con una licencia de
    #    prueba), el manifiesto de temas y el CSS real de cada uno.
    _comprobar_premium(base, args.exigir_premium)

    checks = 3 + len(CASOS) + (2 + len(premium.THEMES) if args.exigir_premium else 1)
    print(f"\n{checks} comprobaciones OK contra {base}")


if __name__ == "__main__":
    main()
