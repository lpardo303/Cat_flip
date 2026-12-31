# 🛠️ Referencia técnica de Cat_flip

Detalle técnico completo del proyecto: catálogo de operaciones, orígenes y
destinos, servidor MCP, paquetes, auto-update, tests y arquitectura.
Para una visión rápida, vuelve al [README en inglés](../README.md) o al
[README en español](../README.es.md).

## Cat_flip - Studio ETL

[![Ko-fi](https://img.shields.io/badge/Ko-fi-%23FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/lpardo303)
[![GitHub Sponsors](https://img.shields.io/badge/GitHub-Sponsors-f0f2f4?logo=githubsponsors&logoColor=black)](https://github.com/sponsors/lpardo303)

> Plataforma local de transformación de datos para Linux y Windows, construida con Python (Flask + pandas) y una interfaz web moderna.

**Cat_flip** es una alternativa ligera, diáfana y rápida a herramientas ETL pesadas (como Power Query), diseñada para ingenieros de datos y analistas que quieren procesar datos sin escribir código. Permite construir pipelines empresariales mediante una interfaz visual intuitiva, generando código Python/Pandas en tiempo real a medida que se aplican las transformaciones.

## 🖼️ Vista previa

<p align="center">
  <img src="img/Tema_claro_oscuro.png" alt="Cat_flip Studio ETL con una base DEMO cargada: mitad izquierda de la interfaz en tema oscuro y mitad derecha en tema claro" width="100%">
</p>

Data Grid con una base **DEMO** cargada: a la izquierda el catálogo de transformaciones, en el centro la tabla con el tipo detectado en cada columna y a la derecha el control de flujo (exportaciones, recetas, destinos y validación de esquema). El **tema es ortogonal al contenido**: la misma vista, sin tocar los datos, en **oscuro** (mitad izquierda) y en **claro** (mitad derecha).

<p align="center">
  <img src="img/Vista_previa_Modulo_Python.png" alt="Módulo Python de Cat_flip con el código pandas generado por las transformaciones aplicadas a la base DEMO" width="100%">
</p>

Pestaña **Python**: el código pandas que Cat_flip escribe en vivo mientras aplicas las transformaciones a la base DEMO (carga con limpieza de marcadores de nulo, `change_case`, `change_type`, `drop_nulls`, `regex_mask` de PII, `concatenar_columnas` y `reorder_columns`), listo para **copiar**, exportar como pipeline `.py` o guardar como receta `.catrecipe`.

## ✨ Características Principales

* 🚀 **25 Operaciones ETL:** Herramientas de limpieza, filtrado, transformación estructural (Pivot/Unpivot), reordenación de columnas (bloque fijo + resto alfabético, o mover a una posición exacta), manejo de texto y cambio de tipo en masa (selección múltiple con catálogo str/int/float/datetime/bool/category), enmascaramiento de PII (Regex Mask), concatenación de columnas, detección de outliers (Z-Score / IQR) y muestreo reproducible (head/tail/random/stratified con semilla fija).
* 🧩 **Consolidación Multi-Archivo (Batch Merge):** Arrastra **varios** archivos a la vez —o usa «Fusionar varios archivos…» del selector de fuente— y unifica N archivos de entrada (CSV, TSV, XLSX, XLS, XLSB, ODS, Parquet o JSON) en un solo dataset: matriz de encabezados por archivo antes de tocar nada, modo **Dinámico** (unión outer: lo que falte en un archivo queda vacío y **nada se pierde**, con bloque estructural fijo y resto por aparición o alfabético) y modo **Plantilla** (esquema maestro exacto que descarta lo que sobre y rellena vacío lo que falte). La consolidación queda en el código generado y el script exportado la reproduce. Por defecto añade al principio la columna **Archivo de origen** con el nombre del archivo de cada fila —para ver una anomalía en el consolidado y buscarla en el original—; se puede desmarcar en el modal y el script exportado la incluye igual. Esa columna queda fuera de las sugerencias de tipo y de PII al consolidar: el nombre de un archivo no es un dato del dataset, así que un `juan@x.com.csv` o un `612345678.csv` no ofrece convertirse ni enmascararse (las columnas reales se siguen escaneando). Con una celda marcada (un clic), el menú de esa columna ofrece **Filtrar por este valor**: salta de una fila del consolidado a las de su archivo original sin escribir en el buscador.
* 🐍 **Generador de Código en Vivo:** Aprende y audita con el visor que muestra el código de Pandas autogenerado en tiempo real.
* 💾 **Recetas Reproducibles:** Guarda tu pipeline como `.catrecipe` y revívelo con un clic sobre cualquier dataset — el ExecutePipelineModal muestra consola y barra de progreso paso a paso, y la receta se aplica sola al llegar al 100% (reproducción atómica: un paso fallido o un Cancelar a mitad no toca tus datos), con deshacer/rehacer paso a paso (`Ctrl+Z` / `Ctrl+Shift+Z`). Un `.catrecipe` arrastrado al grid abre el mismo modal.
* 📥 **Receta desde CSV:** Elige un CSV sucio y Cat_flip **propone** una receta de limpieza (quitar espacios, filas con nulos, cambio de tipo donde todas las celdas casan, duplicados al final — máx. 4 pasos); el modal de preview lista pasos y avisos, y solo «Aplicar» la ejecuta vía el ExecutePipelineModal con dry-run previo.
* 📚 **Biblioteca local de recetas:** Guarda tu pipeline con nombre y descripción en un JSON local del equipo (`~/.catflip/recipes.json`, configurable con `CATFLIP_RECIPES_PATH`), con lista de **recientes** que mezcla tus recetas guardadas y las plantillas usadas. Incluye **plantillas integradas de limpieza** (limpieza básica, texto limpio, sin duplicados ni vacíos, quitar duplicados) aplicables a cualquier dataset. Cada receta guardada se puede **editar** (nombre, descripción y, si se marca la casilla, reemplazar sus pasos por el pipeline actual) sin cambiar su sitio en recientes. Las recetas se abren en el mismo ExecutePipelineModal (dry-run y barra de progreso) y nunca salen del equipo.
* 🐍 **Receta como `.py` portátil:** Exporta la receta como script con argumentos de línea de comandos (`python pipeline.py entrada.xlsx salida.xlsx`), pasos numerados con nombre legible y código idéntico al que ejecutó la app (mismo generador, incluido el frame derecho de un `merge`).
* 🔍 **Diff por Paso:** Pregunta «¿Qué cambió este paso?» a cualquier tarjeta de tu pipeline: formas antes/después, columnas altas/bajas, deltas de nulos y únicos por columna, y una muestra de hasta 20 celdas realmente cambiadas (antes tachado, después en verde) — comparación por etiqueta de fila y 100% de solo lectura.
* 💻 **Modo CLI:** La misma receta corre en terminal, sin navegador: `python cli.py run receta.catflip.json --input datos.csv --output limpio.csv` — autodetección de separador/encoding, salidas `.csv`/`.tsv`/`.xlsx`/`.parquet` con escritura atómica y exit codes para CI.
* ⏱️ **Benchmark por paso:** barra proporcional sobre el pipeline con el tiempo de cada operación, chip «N ms» en cada tarjeta y leyenda con el paso más lento y su porcentaje — medido en el servidor, alineado con deshacer/rehacer y con la receta aplicada.
* 🌗 **Tech Labs (interfaz neo-brutalista mínima):** Rediseño completo sobre tokens: triada tipográfica **Plus Jakarta Sans + Space Mono**, grid técnico de fondo con cruces de registro en las esquinas, cabecera con el logo de Cat_flip en caja de acento y **canvas isométrico animado dentro de la propia cabecera** teñido con el acento vigente (se dibuja estático si el sistema pide `prefers-reduced-motion`). Soporte persistente de modo claro y oscuro, más un modo **Automático** por defecto que sigue `prefers-color-scheme` del sistema y reacciona en vivo sin recargar. El botón de tema abre un panel con la **vista previa real** de cada opción antes de elegirla, agrupado en **Claro / Oscuro / Sistema**.
* 🖌️ **Catálogo de color de énfasis:** Sección «Color de énfasis» dentro del panel de tema — 6 presets + color personalizado (selector nativo) — que recalcula en vivo `--accent`, `--accent-hover`, `--accent-contrast`, `--accent-text` (texto derivado con **≥5.2:1** sobre las superficies del tema), `--accent-subtle` y `--accent-glow`. El acento es **ortogonal** al tema: funciona igual en claro, oscuro, Aurora y Solar (claras y oscuras), tiñe botones, badges, esquinas de sección, iconos y la malla isométrica de la cabecera, y persiste entre sesiones.
* 🎨 **Temas Aurora y Solar:** El selector de tema incluye dos paletas fijas — **Aurora** (violeta) y **Solar** (ámbar) — independientes del sistema, dentro del grupo *Claro*, y sus variantes **Aurora oscuro** y **Solar oscuro** dentro del grupo *Oscuro*, libres para todos.
* 📅 **Auto-Mapeo de Tipos:** Al cargar un archivo, un motor heurístico analiza cada columna de texto del esquema completo y una barra te ofrece convertirlas con un clic a `datetime`, `int` o `float` cuando ≥90% de los valores lo permiten — cada conversión queda como paso deshacible en la receta.
* 📤 **Exportación en 5 formatos:** CSV, Excel XLSX, **Parquet** (columnar, preserva tipos), **JSON Records** (array de objetos con nulos `null` y fechas ISO, round-trip con `pd.read_json(orient='records')`) y **SQL** (script DDL + INSERT portable a PostgreSQL/SQLite con tipos derivados del dtype real, lotes de 100 filas y escapado de comillas — se ejecuta tal cual).
* 🧪 **Destinos (demo):** Simulador visual de conectores **Snowflake** y **Webhook REST**: configura cuenta/tabla o URL, valida el formulario y verás en consola el paquete que se enviaría — sin que nada salga de tu equipo (cero peticiones de red, badge DEMO permanente).
* 🐘 **Destino real PostgreSQL:** La sección *Destino real* conecta con tu servidor mediante [psycopg](https://www.psycopg.org/) y exporta el dataset completo a una tabla: **Probar conexión** (`SELECT version()`) y exportación en modos **Reemplazar tabla** (DDL con tipos derivados de los dtypes de pandas) o **Añadir filas**, transaccional, con identificadores comillados y valores parametrizados. El driver es opcional (`pip install -r requirements-connectors.txt`): sin él la app arranca igual y la ruta te dice cómo instalarlo.
* 🪣 **Destino real S3:** La tarjeta **S3** de *Destino real* sube el dataset completo como CSV a `s3://bucket/prefijo/ruta`: **Probar conexión** (`head_bucket`) y exportación en modos **Sobrescribir objeto** o **Fallar si existe**, con prefijo opcional, `endpoint_url` compatible MinIO/R2 y credenciales opcionales (si las dejas vacías manda la cadena por defecto de AWS). Mismo paquete de drivers opcional (`requirements-connectors.txt`, ahora con `boto3`).
* ☁️ **Destino real BigQuery:** La tarjeta **BigQuery** de *Destino real* carga el dataset completo en `dataset.tabla` de Google BigQuery: **Probar conexión** (`SELECT 1`) y exportación en modos **Reemplazar tabla** (`WRITE_TRUNCATE` + `autodetect`, crea la tabla si no existe) o **Añadir filas** (`WRITE_APPEND`, avisa si la tabla no existe), con proyecto, dataset y tabla validados y clave de cuenta de servicio opcional — si la dejas vacía manda la cadena por defecto del SDK (Application Default Credentials). Mismo paquete opcional (`requirements-connectors.txt`, ahora con `google-cloud-bigquery`, `db-dtypes` y `pyarrow`) y misma acción del driver ausente; la clave privada nunca se muestra y queda enmascarada en los errores.
* 🔌 **Orígenes reales (solo lectura):** La sección *Origen real* del panel izquierdo importa datos desde **PostgreSQL**, **Amazon S3** (`.csv`/`.tsv`/`.json`/`.parquet`) o **Google BigQuery** directo como dataset activo. Postgres consulta con `read_only=True` y `LIMIT` parametrizado; S3 solo usa `GetObject`; BigQuery solo ejecuta un `SELECT` limitado con identificadores validados. El **límite de filas** (1–100000, por defecto 1000) recorta la importación y avisa si el origen tenía más filas. Usa credenciales de solo lectura; los secretos se enmascaran en los errores.
* 📊 **Dashboard (prototipo):** pestaña *Dashboard* con [Perspective](https://perspective.dev/) local (WASM vendorizado en `static/vendor`, sin CDN ni red). `GET /dashboard/data` entrega el dataframe vigente en Arrow IPC y `<perspective-viewer>` permite pivotar, filtrar, ordenar y cambiar entre tabla, barras, líneas y más; la vista arranca con barras agrupadas por la primera columna categórica y suma de la primera numérica, se refresca al aplicar operaciones/deshacer/rehacer/recetas sin perder la configuración si el esquema no cambia, e incluye *Restablecer vista* y *Recargar*. Carga perezosa: los assets solo se importan al abrir la pestaña.
* 🛡️ **Validación de esquema:** Define reglas por columna — **no-nulo**, **único**, **regex** y **rango** (mín/máx inclusivo) — y Cat_flip pinta de rojo las celdas que las incumplen con el motivo en el tooltip, con badge de conteo y resumen por columna. Solo marcan: nunca tocan los datos ni entran en la receta, se revalidan solas tras cada operación/deshacer y se limpian al cargar otro archivo. Además son una **compuerta de calidad**: con violaciones activas, la exportación y el envío a destino se bloquean con un reporte (conteo por columna/regla y muestra de celdas) y opción de continuar bajo aviso.
* 📊 **Perfilado de Datos:** Diagnóstico estadístico instantáneo de tus columnas (nulos, valores únicos, mínimos, máximos) y **heatmap de correlaciones de Pearson** entre columnas numéricas — teal para positivas, rojo para negativas, celdas sin variación como «—» — con refresco automático tras cada operación.
* 💻 **Privacidad:** los datos se procesan en tu equipo (en memoria RAM) y solo salen si los exportas o los envías a un destino externo que configures. La app no hace conexiones al arrancar ni tiene telemetría. Lista completa de conexiones en [Privacidad y conexiones de red](#-privacidad-y-conexiones-de-red).

## 🚀 Instalación y Uso

Asegúrate de tener **Python 3.10+** instalado en tu sistema.

1. **Clona el repositorio:**
   ```bash
   git clone https://github.com/lpardo303/Cat_flip.git
   cd Cat_flip
   ```

2. **Crea y activa un entorno virtual:**

   **Linux / macOS:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Bash/Zsh
   source .venv/bin/activate.fish   # Fish shell
   ```

   **Windows:**
   ```bat
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. **Instala las dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

   *Opcional — conectores reales de Postgres, S3 y BigQuery (drivers
   opcionales; sin ellos la app funciona igual):*
   ```bash
   pip install -r requirements-connectors.txt
   ```

4. **Ejecuta la aplicación:**

   **Linux (Bash/Zsh):**
   ```bash
   ./launch.sh
   ```
   **Linux (Fish):**
   ```fish
   ./launch.fish
   ```
   **Windows (doble clic o cmd):**
   ```bat
   launch.bat
   ```
   **Windows (PowerShell):**
   ```powershell
   .\launch.ps1
   ```
   O directamente en cualquier sistema:
   ```bash
   python app.py
   ```

5. **Abre tu navegador:** Visita `http://127.0.0.1:5050`

> **Modo CLI (sin navegador):**
> ```bash
> python cli.py run receta.catflip.json --input datos.csv --output limpio.csv
> ```
> Exit codes: `0` OK · `1` receta/datos (cita el paso) · `2` flags. Ver *Modo CLI* en `manual_de_usuario.md`.

> **Nota Windows — PowerShell:** Si al ejecutar `launch.ps1` aparece un error de política de ejecución, corre este comando una sola vez en PowerShell como administrador:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

## 🔌 Servidor MCP (local, opcional)

`mcp_server.py` expone Cat_flip por Model Context Protocol con transporte **stdio** (sin puerto ni red) para hosts como Claude Desktop, Cursor o VS Code. Usa las mismas operaciones, recetas y exportadores que la web y el CLI; las rutas quedan confinadas a `CATFLIP_MCP_ROOT` (por defecto, el directorio de trabajo del host) y el tamaño máximo es `CATFLIP_MAX_UPLOAD_MB` (200 MB por defecto).

```bash
pip install -r requirements.txt -r requirements-dev.txt   # incluye el SDK mcp
```

El host no hereda el entorno virtual: usa la **ruta absoluta** del intérprete que instaló `mcp` y `pandas`, no `python` a secas. Claude Desktop (`claude_desktop_config.json`) y Cursor (`mcp.json`) usan `mcpServers`:

```json
{
  "mcpServers": {
    "catflip": {
      "type": "stdio",
      "command": "/ruta/al/repo/.venv/bin/python",
      "args": ["/ruta/al/repo/mcp_server.py"],
      "env": {"CATFLIP_MCP_ROOT": "/ruta/a/mis/datos"}
    }
  }
}
```

En VS Code (`.vscode/mcp.json`) la clave raíz es `servers` en vez de `mcpServers`, o se añade con `code --add-mcp '{"name":"catflip","command":"/ruta/al/repo/.venv/bin/python","args":["/ruta/al/repo/mcp_server.py"]}'`. Herramientas: `list_operations`, `load_dataset`, `load_right_dataset`, `apply_operation`, `export_dataset`, `describe_dataset`, `preview_code` y `save_recipe`. Para `merge`, carga primero el segundo dataset con `load_right_dataset(path)` y pasa `left_on`, `right_on`, `how` y `suffixes` en `params` de `apply_operation`. Si faltan dependencias en el intérprete, el servidor escribe en stderr qué paquete falta y con qué intérprete instalarlo.

## 📦 Paquetes (AppImage y Flatpak)

El core MIT se empaqueta en dos formatos **firmados con GPG** desde [`packaging/`](../packaging/):

```bash
packaging/appimage/build.sh   # dist/appimage/CatFlip-<ver>-x86_64.AppImage (+ .asc y SHA256SUMS firmados)
packaging/flatpak/build.sh    # dist/flatpak/repo (ostree firmado) + CatFlip-<ver>.flatpak (+ .asc)
```

Ambos formatos envuelven el mismo binario congelado de PyInstaller y, al arrancar, **abren tu navegador por defecto** en `http://127.0.0.1:5050` (con `CATFLIP_NO_BROWSER=1` no lo hacen). Requisitos, verificación de firmas, instalación y las decisiones técnicas (runtime 26.08, SDK a nivel de sistema) están en **[packaging/README.md](../packaging/README.md)**.

**Auto-update (manual):** al pulsar **Buscar actualizaciones** en el pie, la app consulta la última release de GitHub (`GET https://api.github.com/repos/lpardo303/Cat_flip/releases/latest`, con `User-Agent: CatFlip/<versión>`, timeout de 4 s y caché de 1 h) y, si hay una versión más nueva, muestra un aviso con **Actualizar** (AppImage y `.exe`) o las instrucciones para hacerlo desde fuera (Flatpak: `flatpak update io.github.lpardo303.CatFlip`). Esa consulta no envía datos del usuario; sin red, el aviso indica que no se pudo comprobar. La descarga del paquete sale de `github.com` solo cuando el usuario pulsa **Actualizar**, y se verifica con el SHA-256 publicado en la release antes de instalar; en AppImage reemplaza el fichero de forma atómica y en Windows deja un actualizador que espera a que cierres la app, cambia el ejecutable y relanza la nueva versión. El Flatpak nunca se auto-reemplaza desde dentro del sandbox.

## 🧪 Tests

El proyecto usa `pytest` con cobertura. Los fixtures de `tests/conftest.py` resetean el estado global de `app` en cada test, así que los tests son independientes entre sí.

```bash
pip install -r requirements-dev.txt   # pytest + pytest-cov
pytest                                # suite completa
coverage gate (lo que usa CI):
pytest tests/ --cov=app --cov=operations --cov=cli --cov-report=term-missing --cov-fail-under=93
```

Los tests originales siguen siendo unittest y también corren con `python -m unittest discover -s tests`.

El workflow de CI (`.github/workflows/ci.yml`) ejecuta la suite con el gate de cobertura y añade `node --check` sobre los 6 módulos de `static/js/` en cada push/PR a `main`. Un job (**windows-exe**, `windows-latest`) construye el `.exe` sin firmar con el spec de PyInstaller y le sube los fixtures reales con `scripts/smoke_package.sh windows --version-check-una-llamada`, el mismo script que usan los bundles de Linux: es lo único que detecta que el paquete perdió `formats.py`, `python_calamine`, las plantillas o las fuentes locales, porque el venv nunca los necesitaría. El smoke vive en `scripts/smoke_lecturas.py` y sirve también contra el binario de Linux; los tres paquetes del release (AppImage, Flatpak y `.exe`) pasan ese mismo smoke con `scripts/smoke_package.sh` **antes** de firmarse. En cada PR, un job **linux-bundles** construye el AppImage y el Flatpak sin firmar (un solo runner, el binario congelado se construye una vez) y les pasa ese mismo smoke con `--version-check-una-llamada`: **una** petición a `/version/check` que exige `checked:true`, sin el backoff de 305 s por intento del tag. Así una regresión de CAs —sin almacén de CAs el bundle no habla HTTPS con api.github.com— se ve en el PR. Si `checked:false`, el script consulta `/rate_limit` (no consume cuota) para no fallar por un límite ajeno al bundle. Ese job se salta cuando el diff no toca nada que acabe dentro del bundle —solo documentación, tests o metadatos—, y ante la duda construye. Un segundo job (**axe**) levanta la app, la abre con Playwright y ejecuta [axe-core](https://github.com/dequelabs/axe-core) (WCAG 2.0 A/AA) en 26 corridas: la página base en modo Automático con el sistema en oscuro (`prefers-color-scheme`, perfil sin localStorage); tema claro/oscuro explícitos sobre 10 superficies — página base, los modales *Receta desde CSV*, *Biblioteca de recetas*, *Multi-File Batch Merge*, conectores demo, origen real y *Validación de esquema*, la pestaña Diagnóstico con el heatmap, el panel del selector de tema abierto y la pestaña Dashboard con Perspective local y un CSV cargado —; y las 4 paletas extra (**Aurora**, **Solar**, **Aurora oscuro** y **Solar oscuro**), comprobando en cada una su paleta real aplicada; además verifica que el cambio en vivo del sistema re-aplica el tema. Si hay violaciones o fallos el job falla y sube `violations.json` como artefacto. Para correrlo localmente (con la app en `127.0.0.1:5050`):

```bash
npm ci && npx playwright install chromium
npm run test:axe
npm run test:dashboard  # smoke del Dashboard: CSV, vista, operación y refresco
```

Un job (**dashboard-smoke**) levanta la app y corre `scripts/dashboard_smoke.mjs`: carga un CSV por el input real, abre la pestaña Dashboard, exige que Perspective pinte la vista (plugin activo y canvas WebGL con tamaño), aplica «Elim. dupl.» desde su botón y su modal, verifica que el estado pasa de 4 a 3 filas sin perder la vista y falla ante cualquier error de consola, error de página, HTTP ≥ 400 o petición fallida.

## 🛠️ Arquitectura

* **Backend:** `Flask` expone los endpoints REST. `Pandas` funciona como el motor de cálculo en memoria.
* **Frontend:** Vanilla JS, HTML5 y CSS3. Cero dependencias pesadas en el cliente. Interfaz reactiva comunicada vía `fetch()`.

## 🔒 Privacidad y conexiones de red

Los datos se procesan en el equipo. No hay cuentas, telemetría ni analítica.
El servidor de la app escucha solo en `127.0.0.1:5050` y las recetas se guardan
en un JSON local (`~/.catflip/recipes.json`). Estas son todas las conexiones
de red, comprobadas en el código:

**Al arrancar: ninguna.**

* **Fuentes locales:** `templates/index.html` enlaza `static/fonts/fonts.css` y
  los ficheros `.woff2` se sirven desde el propio servidor local
  (`static/fonts/`), junto con sus licencias OFL. No se pide nada a Google
  Fonts.
* **Sin comprobación automática de versión:** al cargar la página no se llama a
  GitHub. El botón **Buscar actualizaciones** del pie es el único que lanza la
  comprobación.

**Solo si el usuario las elige:**

* **Buscar actualizaciones:** al pulsar el botón del pie, `static/js/app.js`
  llama a `/version/check` y `app.py` hace `GET` a
  `https://api.github.com/repos/lpardo303/Cat_flip/releases/latest` con
  `User-Agent: CatFlip/<versión>` (timeout 4 s, caché de 1 h). Solo envía esa
  petición; no manda datos del usuario.
* **Actualizar:** el botón **Actualizar** llama a `/update/install`; `updater.py`
  descarga el paquete de la release desde `github.com` por HTTPS, verifica el
  SHA-256 y reemplaza el AppImage o el `.exe` (Flatpak y código fuente solo
  muestran instrucciones).
* **Orígenes y destinos reales** (`connectors.py`, drivers opcionales en
  `requirements-connectors.txt`): leer de PostgreSQL, S3 o BigQuery, y enviar
  el dataset completo a PostgreSQL, S3 o BigQuery. El endpoint de S3 admite
  `http://` o `https://` para servicios compatibles (MinIO/R2).
* **Enlaces externos:** Ko-fi, GitHub Sponsors y la página de la release se
  abren en el navegador cuando el usuario hace clic.

**Sin red:** los conectores demo (Snowflake, Webhook) son una simulación sin
peticiones; el Dashboard y sus assets de Perspective son locales (sin CDN);
el servidor MCP usa stdio (sin puerto ni red); el CLI no abre conexiones.

Desde fuente, `git clone`, `pip install` y `./launch.sh`/`launch.bat` pueden
usar red para descargar el código o las dependencias.

## ☕ Apoya el proyecto

Cat_flip es y seguirá siendo **gratuito y de código abierto (MIT)**: nada de esto se traslada a funciones de pago ni telemetría. Si el proyecto te ahorra tiempo, puedes invitarme un café por [**Ko-fi**](https://ko-fi.com/lpardo303) o apoyar su desarrollo con [**GitHub Sponsors**](https://github.com/sponsors/lpardo303) — los mismos enlaces viven en el footer de la app. El apoyo es voluntario y solo sostiene el ritmo de desarrollo del core.

Los **temas Aurora y Solar** (`themes/`, con sus variantes oscuras), los **conectores reales de Postgres, S3 y BigQuery** (`/connectors/{postgres,s3,bigquery}/*`, drivers opcionales en `requirements-connectors.txt`) y el packaging firmado de [`packaging/`](../packaging/README.md) —Linux (Flatpak/AppImage) y Windows (`.exe` onefile), con auto-update para AppImage y `.exe`— están disponibles para todos sin licencia.

## 🤝 Contribuir

Las contribuciones son bienvenidas. Lee [CONTRIBUTING.md](../CONTRIBUTING.md) para el flujo completo: puesta en marcha, verificación obligatoria antes del PR (suite con gate de cobertura, `node --check` y gate de axe) y convenciones de código, diseño y accesibilidad.

## 📋 Changelog

Los cambios por versión se documentan en [CHANGELOG.md](../CHANGELOG.md) (formato Keep a Changelog, versionado semántico).

## 📄 Licencia

Este proyecto se distribuye bajo la licencia [MIT](../LICENSE). Eres libre de utilizarlo, modificarlo y distribuirlo.
