# 📋 Changelog

Cambios notables de Cat_flip, en orden inverso cronológico.

Formato basado en [Keep a Changelog](https://keepachangelog.com/es/1.1.0/) y
versionado semántico ([SemVer](https://semver.org/lang/es/)): la versión vive
en `package.json` y las funciones nuevas van a **Sin publicar** hasta el
siguiente corte.

## [1.6.4] — 2026-12-31

### Añadido

- **Guía de inicio:** botón visible **Probar con datos de ejemplo** en la
  pantalla inicial, que carga el dataset de empleados y muestra tres recetas
  guiadas de un clic (limpieza exprés, columna calculada y resumen por
  departamento). Cada receta parte del mismo ejemplo, pasa por el modal con
  dry-run y al aplicarse abre la pestaña Python para ver el código generado.

### Cambiado

- **Arranque sin conexiones de red:** las fuentes (Plus Jakarta Sans, Space
  Mono y JetBrains Mono) se incluyen en el paquete en `static/fonts/` con sus
  licencias OFL, y el HTML ya no carga Google Fonts. La comprobación de versión
  pasa a ser manual con el botón **Buscar actualizaciones** del pie;
  `/version/check` y la actualización automática siguen disponibles solo cuando
  el usuario los pulsa.

### Arreglados

- **Filtros con nulos:** los operadores de texto (`==`, `!=`, `contiene`,
  `no contiene`) excluyen las filas nulas en vez de convertir las en texto
  `"nan"`.
- **Código generado de Group By:** incluye `as_index=False`, igual que la
  app.
- **Carga en `recipe_export`:** Parquet y JSON se leen desde `entrada`; los
  nombres con apóstrofos se citan de forma segura.
- **Apóstrofos en el código generado:** los nombres y valores se citan con
  `repr` en las operaciones que generan código.
- **Drop rows con `n=0`:** ya no borra todas las filas por abajo; con `n`
  mayor que el dataset tampoco deja filas por error.
- **Split to rows con `strip=false`:** el código generado ya no añade
  `.str.strip()`.
- **Índice de Sampling:** `head`, `tail` y `random` reinician el índice en el
  código generado, igual que la app.
- **Modal de Trim spaces:** valida que haya al menos una columna marcada.
- **Paridad del script exportado:** Pivot convierte los encabezados a texto;
  Calculated column usa `df['Columna']` y `np.*` (el script exportado importa
  `numpy`). Las 25 operaciones reproducen el resultado de la app.

### Pruebas

- Nuevas pruebas de regresión en `tests/test_review_fixes.py`,
  `tests/test_modals_ui.py` y `tests/test_sampling.py`.
- Nuevo `tests/test_recipe_parity.py` con 63 casos que cubren las 25
  operaciones, sus casos raros y una ejecución completa del `.py` exportado.
- Nuevas pruebas de arranque sin red, fuentes locales y botón manual de
  actualizaciones en `tests/test_privacidad_arranque.py`; el smoke de paquetes
  verifica que los `.woff2` locales viajan dentro del paquete.
- Nuevas pruebas de la guía de inicio en `tests/test_onboarding_guias.py`:
  botón visible, tres recetas y ejecución real de cada una sobre el dataset
  demo de empleados.
- Suite completa: 1266 pruebas pasan y 11 se saltan (conectores en vivo).

### Documentación

- **Material de lanzamiento:** checklist actualizado con el estado de dev.to,
  AlternativeTo y Product Hunt; borradores y respuesta de maker al día;
  medios de AlternativeTo (icono 512×512 y 6 capturas) y Product Hunt
  (icono 240×240 y 4 capturas) versionados en `docs/launch/`. `.gitignore`
  ignora capturas sueltas `screenshot-*.png` de la raíz.

## [1.6.3] — 2026-12-29

### Documentación

- **Material de lanzamiento:** nuevo `docs/launch/checklist.md` con bloqueos
  conocidos, orden de canales por fases y checklist de publicación, y
  `docs/launch/objections.md` con respuestas en inglés a objeciones probables
  (privacidad y conexiones de red, comparación con Power Query y OpenRefine,
  licencia y confianza en los paquetes). Los borradores de Show HN, Reddit,
  Product Hunt y dev.to enlazan un resumen de esas respuestas.
- **Portada con privacidad precisa y descargas destacadas:** `README.md` y
  `README.es.md` llevan arriba los botones de Ko-fi/Sponsors y la tabla de
  descargas de `v1.6.3`; las características bajan a 6 de una línea; la frase
  «100% local» se sustituye por una descripción exacta (los datos se procesan
  en el equipo y solo salen al exportar o enviar a un destino externo que se
  configure) y una sección corta lista las conexiones de red. El detalle se
  mueve a `docs/REFERENCIA_TECNICA.md`, que añade la sección «Privacidad y
  conexiones de red» (fuentes de Google, consulta de versión a la API de
  GitHub, actualización, conectores y demo sin red) y deja una sola sección
  de apoyo. `docs/launch/` cambia «100% local»/«no cloud» por la misma frase.
- **Presentación pública en inglés y español:** el `README.md` pasa a inglés
  con la frase principal, GIF de demostración (`docs/img/demo.gif`, 13 s),
  enlaces de descarga a la release `v1.6.3` (AppImage, Flatpak y `.exe`),
  características comprobadas en el código e instalación rápida. Nuevo
  `README.es.md` con la misma estructura y enlaces cruzados. El detalle
  técnico completo se mueve a `docs/REFERENCIA_TECNICA.md` sin perder
  información, se añade la imagen social `docs/img/social-preview.png`
  (1280×640) y borradores de lanzamiento en `docs/launch/` (AlternativeTo,
  Reddit, Show HN, Product Hunt, dev.to y listas «awesome»).
- **Ficha de AlternativeTo en inglés:** `docs/launch/alternativeto.md` con
  textos finales (sin enlaces ni correos en la descripción), categorías,
  etiquetas y avisos previos al envío, más el icono 512×512 transparente y
  6 capturas 1440×900 en inglés con datos ficticios en
  `docs/launch/alternativeto-media/` (medios locales, no versionados).

### Añadido

- **Interfaz y mensajes en inglés y español:** capa i18n sin dependencias
  (`i18n.py`, `static/js/i18n.js` y catálogo `static/i18n/en.json` con 1085
  claves). El idioma se resuelve por petición (`?lang=`, cookie
  `catflip_lang`, `Accept-Language`; defecto español), la plantilla y el JS
  se traducen al vuelo, y un `after_request` traduce `error`, `message` y
  `update_hint` de las respuestas JSON (coincidencia exacta y plantillas).
  Selector de idioma en la cabecera; `tests/test_i18n.py` con 45 pruebas,
  incluida la cobertura AST de los mensajes estáticos del backend. Los
  nombres internos de plantillas y el código generado no se traducen.
- **Prototipo de pestaña Dashboard con Perspective local:** nueva pestaña
  *Dashboard* que carga `<perspective-viewer>` de forma perezosa desde
  assets vendorizados en `static/vendor/@perspective-dev/` (cliente WASM,
  viewer, datagrid y charts; sin CDN ni red) y consume `GET /dashboard/data`
  en Arrow IPC. Vista inicial automática (barras por la primera columna
  categórica y suma de la primera numérica; tabla si no aplica), refresco
  tras operaciones/deshacer/rehacer/recetas con `table.replace()` para
  conservar la configuración, y botones *Restablecer vista* / *Recargar*.
  Tests de endpoint (Arrow, nulos, mezcla de tipos a texto, pipeline
  intacto, sin compuerta de calidad) y de assets locales; `node --check`
  añade `static/js/dashboard.js`; el gate de axe suma la pestaña Dashboard
  con datos cargados en tema claro y oscuro (26 corridas) y se corrige
  desde `dashboard.js` el contraste del contador y el nombre accesible del
  botón de ajustes de la pestaña de Perspective. Un job de CI
  (**dashboard-smoke**) corre `scripts/dashboard_smoke.mjs` (`npm run
  test:dashboard`): carga un CSV, abre la pestaña, comprueba que Perspective
  pinta la vista, aplica «Elim. dupl.» y verifica que se refresca de 4 a 3
  filas sin errores de consola ni respuestas 404.
- **Compuerta de calidad en exportación y destinos:** las reglas de esquema
  activas bloquean `POST /export` y los envíos reales a destino
  (`/connectors/{postgres,s3,bigquery}/export`) mientras haya celdas
  incumplidas, devolviendo 409 con `code: "quality_gate"` y el reporte
  (`total`, `counts`, `violations`, `rules`). El frontend muestra un modal
  con el conteo por columna/regla y una muestra de celdas, y permite
  **continuar de todos modos** con `{"force": true}` (solo booleano JSON;
  la descarga forzada lleva cabecera `X-Catflip-Quality-Override` y el
  conector responde `quality_override: true`). La simulación de destinos
  demo (Snowflake/Webhook) usa la misma compuerta. Tests de API, variantes
  de `force`, ausencia de escritura al destino bloqueado y sin reglas o sin
  violaciones.
- **Editar recetas guardadas en la biblioteca local:** nuevo
  `PUT /recipes/<id>` (`recipes.update_recipe`) y botón *Editar* en cada
  receta guardada para cambiar nombre, descripción y/o pasos (`recipe`
  explícita o `use_pipeline: true` para copiar el pipeline actual). Se
  conserva `id`, `created_at`, `last_used_at` y el orden de **recientes**
  (editar no promociona la receta); tests de API, validaciones, orden de
  recientes y persistencia.
- **Biblioteca local de recetas guardadas con nombre y descripción:**
  nuevo botón *Biblioteca de recetas* en el panel derecho y modal con
  **recientes**, guardadas y plantillas. Endpoints `GET/POST /recipes`,
  `POST /recipes/use` y `DELETE /recipes/<id>`; la biblioteca se guarda en
  un JSON local atómico (`~/.catflip/recipes.json` o
  `CATFLIP_RECIPES_PATH`, permisos 0600) con nombre (1–80 caracteres),
  descripción opcional (hasta 300), fechas y tope de 200 recetas. Las
  **plantillas integradas de limpieza** (*Limpieza básica*, *Texto
  limpio*, *Sin duplicados ni vacíos* y *Quitar duplicados*) usan solo
  operaciones genéricas y se abren en el ExecutePipelineModal con dry-run
  y barra de progreso; recientes mezcla guardadas y plantillas usadas sin
  duplicados (tope 10) y se tolera un archivo corrupto sin romper la app.
  Tests unitarios, de API, de seguridad y de aplicación real de plantillas;
  `recipes.py` se añadió a los bundles de AppImage/Flatpak y Windows, y axe
  mide el nuevo modal (24 corridas).
- **Conectores de entrada (solo lectura) para Postgres, S3 y BigQuery:**
  nueva sección *Origen real* en el panel izquierdo con
  `POST /connectors/{postgres,s3,bigquery}/import`. Postgres ejecuta un
  `SELECT` limitado con identificadores comillados y abre la sesión con
  `read_only=True`; S3 descarga con `GetObject` (nunca escribe) e
  interpreta CSV/TSV/JSON/Parquet; BigQuery ejecuta un `SELECT` limitado
  con identificadores validados y nunca carga tablas. Los tres aceptan un
  **límite de filas** (1–100000, por defecto 1000; se pide `limit + 1` para
  informar de `truncated`) y devuelven el dataset con la misma forma que
  `/upload` (reset de pipeline/reglas, sugerencias de tipo y PII, código).
  Los secretos se enmascaran en los errores y la UI avisa de usar
  credenciales de solo lectura (usuario sin escritura, IAM `s3:GetObject`,
  rol BigQuery Data Viewer). Tests unitarios con dobles de los SDK y smokes
  reales de Postgres y S3 ampliados con la importación.
- **Nodos clicables en el Linaje:** cada nodo de operación del grafo salta
  a su tarjeta correspondiente en el panel de receta: expande el panel si
  está colapsado, hace scroll, enfoca la tarjeta y la resalta un momento.
  Los nodos son botones accesibles (`role="button"`, `tabindex="0"`, Enter
  y Espacio) con nombre «Ir al paso N: …»; el nodo fuente no es
  interactivo. `scripts/axe_check.mjs` comprueba el salto por clic y por
  teclado y mide también la pestaña Linaje (20 corridas axe).
- **Auto-update integrado (`updater.py`):** el aviso de versión nueva
  (`GET /version/check`) informa del formato de instalación
  (`install_kind`), si puede actualizarse solo (`can_self_update`) y la
  ayuda para los formatos que no (`update_hint`). Nuevo
  `POST /update/install` (con token, una sola actualización a la vez) que
  descarga el asset de la release, **exige SHA-256 publicado** (campo
  `digest` de la API o `SHA256SUMS.<formato>`) y verifica antes de
  instalar: AppImage reemplaza el fichero en uso con `os.replace`
  atómico; Windows descarga a `%LOCALAPPDATA%\CatFlip\updates` y deja un
  `.cmd` que espera al proceso, reemplaza y relanza; **Flatpak nunca se
  auto-reemplaza** (responde 409 con `flatpak update
  io.github.lpardo303.CatFlip`, sin permisos nuevos en el manifiesto) y
  `dev` avisa de `git pull`. El aviso del front gana el botón
  **Actualizar** (o la ayuda/comando en Flatpak). `updater.py` viaja en
  ambos specs de PyInstaller y el smoke de los tres bundles exige
  `install_kind` real y `can_self_update=false` en Flatpak.
- **Prueba de contraste WCAG AA de todas las paletas:**
  `tests/test_theme_contrast.py` lee los tokens del núcleo claro
  (`:root`) y oscuro (`[data-theme="dark"]` en `static/css/tokens.css`)
  y de Aurora/Solar (claras y oscuras) con los heredados de `:root`,
  resuelve `var()`, `color-mix()` y el alfa de `rgba()`, y exige ≥4.5:1
  en texto (`--text-primary`, `--text-secondary`, `--text-muted`,
  `--accent-text`) y semánticos (`--teal-500`, `--orange`, `--green`,
  `--red`, `--yellow`) sobre todas las superficies, los semánticos sobre
  su tinte y el acento (`--accent-contrast` sobre `--accent`,
  `--accent-text` sobre `--accent-subtle`), sin depender del navegador.
  Detectó y se corrigieron tonos que no llegaban a AA: naranja/verde/rojo/ámbar
  sobre `--bg-panel` en Aurora/Solar claros, rojo sobre su tinte en las
  paletas oscuras, `--accent-text` por defecto en las oscuras y, en el
  tema oscuro del núcleo, `--red`/`--red-bg` (`#ff5c5c` y
  `rgba(255,92,92,0.10)`) y `--accent-text` (`#ff7040`).
- **Variantes oscuras de Aurora y Solar:** el selector de temas suma
  «Aurora oscuro» (`aurora-dark`) y «Solar oscuro» (`solar-dark`) en el
  grupo Oscuro, con sus hojas `themes/themes/aurora-dark.css` y
  `themes/themes/solar-dark.css` (set completo de tokens, `color-scheme:
  dark`, violeta/ámbar luminosos y orbes oscuros). El CSS y el JS que
  detectaban solo `data-theme="dark"` (logo, icono sol/luna, botones
  glass, canvas de la malla) cubren ahora también esas dos variantes. El
  gate axe recorre las cuatro paletas extra y comprueba su `--base` real y
  el grupo donde aparece cada una; `tests/test_themes.py` valida tokens y
  color-scheme de las variantes oscuras.
- **Servidor MCP local (`mcp_server.py`):** expone Cat_flip por Model
  Context Protocol con transporte **stdio**, sin puerto ni red, usando el
  SDK oficial `mcp` v2 (`MCPServer`). Ocho herramientas: `list_operations`,
  `load_dataset`, `load_right_dataset`, `apply_operation` (incluida
  `merge`), `export_dataset`, `describe_dataset`, `preview_code` y
  `save_recipe`, sobre el mismo motor que la web y el CLI (`read_table`,
  `OPS`, `validate_recipe`, exportadores). `list_operations` devuelve el
  catálogo `OPS` con descripción y marca cuál necesita frame derecho;
  `load_right_dataset` carga el segundo dataset de `merge` sin tocar el
  pipeline activo, y la receta guarda solo su nombre (mismo contrato que la
  web). Raíz de archivos confinada con `CATFLIP_MCP_ROOT` (por defecto el
  directorio de trabajo), límite de tamaño igual que la subida web
  (`CATFLIP_MAX_UPLOAD_MB`), lista blanca de operaciones, escritura atómica
  y estado propio sin tocar los globals de la app. Requiere
  `pip install mcp==2.4.1` (añadido a `requirements-dev.txt`); tests sin red
  en `tests/test_mcp_server.py`.

### Solucionado

- **Estado del Dashboard en «0 filas» tras una operación (y timeout del
  smoke):** `perspective.Table.size()` puede devolver 0 justo después de
  `replace()` mientras el worker de Perspective aplica el buffer nuevo; el
  estado se fijaba con ese 0 y ya no se actualizaba, así que `dashboard-smoke`
  esperaba «3 filas» hasta agotar los 30 s y fallaba una de cada ~15
  ejecuciones. Ahora `waitDashboardSize()` en `static/js/dashboard.js`
  reintenta hasta que el tamaño coincide con el total conocido (sin inventar
  filas si nunca coincide). Tests del reintento con el JS real en
  `tests/test_dashboard_ui.py`; el smoke muestra el estado interno si vuelve a
  vencer la espera.
- **Los temas Aurora y Solar no cargaban (se quedaban en claro):** el CSS
  del tema se pide con un `<link rel="stylesheet">`, que no puede enviar la
  cabecera `X-Catflip-Token`; la guardia de sesión respondía 403 y el
  navegador dejaba la hoja sin reglas. Ahora `/themes/<id>.css` está en las
  rutas sin token (siguen las guardias de Host y Origin y el id se valida
  contra el manifiesto). El gate axe comprueba además que la paleta real se
  aplica (`--base` esperado y reglas CSS cargadas), no solo que exista el
  `<link>`; test de regresión sin token en `tests/test_seguridad.py`.
- **El código generado de `concatenar_columnas` no reproducía los nulos:**
  su script escribía los patrones con `r` + `repr()` (escape duplicado), así
  que el script exportado no convertía en nulo las celdas vacías o de solo
  espacios y dejaba delimitadores huérfanos. Ahora usa `repr()` sin `r`, con
  el mismo patrón que la operación; un test ejecuta el código generado y lo
  compara con el resultado de la op.
- **Arranque del servidor MCP en un host real:** con un intérprete sin
  `mcp` (el `python`/`python3` del sistema, que es lo que suele usar un host
  MCP si no se le da ruta) el proceso moría con `ModuleNotFoundError: No
  module named 'mcp'` y el host solo decía «exited before completing the
  MCP initialize handshake». Ahora `mcp_server.py` imprime en stderr qué
  paquete falta, con qué intérprete instalarlo y que el host debe usar la
  ruta absoluta del venv. La configuración de ejemplo del módulo y la nueva
  sección del README usan `/ruta/al/repo/.venv/bin/python` en vez de
  `python`; probado con un host MCP real (Copilot CLI): las seis
  herramientas cargan, recortan, describen, exportan JSON, guardan la
  receta y devuelven el código.

### Cambiado

- **Rendimiento de «Concatenar columnas» (`concatenar_columnas`, op #22):**
  la unión se hace vectorizada por columnas en pandas puro (`str.cat` +
  `where`), sin `agg(lambda …, axis=1)` fila a fila. Mismos nulos omitidos
  sin delimitadores huérfanos, fila toda nula → nulo real, mismo dtype y
  mismo código generado. Medido con 100k filas: 2 columnas **10,6 s →
  0,30 s** (35,1x) y 3 columnas **11,5 s → 0,49 s** (23,4x); un pipeline de
  9 pasos con la op pasa de 9,45 s a 0,75 s (12,7x).
- **Rendimiento (Fase 0 del plan Rust):** tres puntos lentos medidos en la
  Fase 0 se optimizan en Python puro, sin cambiar el comportamiento:
  - **Carga JSON plana:** deja de pasar por `pd.json_normalize` (camino
    lento); los registros sin objetos anidados se montan con `pd.DataFrame`.
    Los JSON anidados conservan el aplanado clásico (`Contacto.Ciudad`).
  - **Exportación XLSX:** el `.xlsx` se escribe como OOXML directo
    (inlineStr, números y fechas como serial con formato) en vez de
    `openpyxl` celda a celda; mismo contenido y legible por calamine,
    openpyxl y Excel. También lo usa el CLI (`--output .xlsx`).
  - **Exportación SQL:** los literales se generan por columna según su
    dtype en vez de celda a celda; el script DDL + INSERT es idéntico.

## [1.6.2] — 2026-12-25

### Añadido

- **Blindaje del servidor local:** las rutas exigen `Host` local
  (`localhost` / `127.0.0.1` / `::1`), `Origin` del mismo servidor cuando
  viene y un token por arranque en `X-Catflip-Token` que el índice inyecta en
  la página y el front añade a todos sus `fetch`. La raíz y los estáticos no
  piden token. Se puede fijar con `CATFLIP_TOKEN` (tests y smoke).
- **Límite de subida:** 200 MB por defecto (`CATFLIP_MAX_UPLOAD_MB`); al
  superarlo responde 413 con un mensaje claro en vez de una página HTML.
- **Validación de entradas:** el cuerpo JSON debe ser un objeto en las rutas
  que lo leen, `operation`/`params` se validan y los nombres de descarga se
  sanean en `/export`, `/export_script`, `/export_recipe` y `/recipe_export`.

### Eliminado

- **Licencia premium (Open Core):** Cat_flip es libre para todo el mundo. Los
  temas **Aurora** y **Solar** (`themes/`, antes `premium/`) y los conectores
  reales de **Postgres, S3 y BigQuery** ya no tienen gating: `/themes` los
  anuncia siempre y `/connectors/*` responde aunque no haya clave. Se eliminan
  `CATFLIP_PREMIUM_KEY`, `premium.key`, `LICENSE-PREMIUM.txt` y el badge
  `PREMIUM`. Los ingresos, si los hay, son por donaciones
  ([Ko-fi](https://ko-fi.com/lpardo303) / [GitHub Sponsors](https://github.com/sponsors/lpardo303)).

### Solucionado

- **La columna «Archivo de origen» ya no se trata como dato.** Un archivo
  llamado `juan@x.com.csv` hacía que la consolidación ofreciera enmascarar esa
  columna como email, `612345678.csv` como teléfono y `SN-001.csv` como
  identificador: el nombre del archivo no es PII del dataset. Ahora las
  sugerencias de PII y de tipo se calculan sobre el consolidado sin esa
  columna; las columnas reales se siguen escaneando igual. Las reglas de
  esquema no aplicaban (la consolidación las deja vacías), así que ahí no
  había nada que excluir.
- **«3 columnas comúnes» en el resumen de «Fusionar varios archivos».** El
  plural de «común» pierde la tilde: ahora dice «comunes» (y «1 columna
  común» en singular). `scripts/axe_check.mjs` falla si el resumen deja de
  concordar, así que el texto ya no depende de que alguien lo lea.
- **El aviso podía duplicar el issue.** `GET /search/issues` va con retraso: dos
  corridas seguidas creaban dos issues con el mismo título (pasó en la propia
  prueba: #113 y #114). Ahora, si la búsqueda no encuentra nada, se mira el
  listado REST, que es inmediato. Además el texto del aviso de la
  reverificación ya no habla del cron, y esa corrida cierra su issue cuando
  vuelve a salir bien (`--ok`), que antes se quedaba abierto para siempre.
- **La reverificación mensual se habría puesto roja sola.** Verificaba con el
  `package.json` de `main`; en cuanto `main` va por delante de la última release
  (versión subida antes del tag) la comprobación «tag == package.json» falla sin
  nada roto. Ahora los scripts salen de `main` y la versión, del tag.

### Cambiado

- **El job del Flatpak tiene 40 min de tope en vez de 25.** El smoke medido en
  el tag de v1.6.1 tardó 17,0 min (job: 21,6) y en un dispatch el mismo paso
  19 s: la variación es de la red del runner, no del bundle. Con 25 min una
  corrida lenta habría matado un tag bueno.

### Añadido

- **«Filtrar por este valor» en el menú de columna del grid.** Un clic en una
  celda la marca; el menú de esa columna ofrece filtrar por su contenido, así
  que una fila del consolidado lleva a las de su archivo original sin escribir
  en el buscador. En otra columna, o con una celda nula marcada, la acción sale
  deshabilitada en vez de filtrar por algo que el usuario no eligió. La
  selección sobrevive al re-render y se descarta cuando cambia el dataset.
  `scripts/axe_check.mjs` lo comprueba: marca una celda, abre el menú, filtra y
  exige 2 filas y el valor en el buscador.
- **«Fusionar varios archivos» marca de qué archivo viene cada fila.** La
  consolidación antepone la columna `Archivo de origen` (marcada por defecto en
  el modal, desmarcable) en los dos modos, también con plantilla, porque es
  metadato de procedencia y no una columna del maestro. Sirve para ver una
  anomalía en el consolidado y buscarla en el original: el grid la muestra y el
  buscador filtra por ella. Si algún archivo ya trae una columna con ese nombre
  la consolidación se detiene con un error que pide renombrarla, en vez de
  pisarla. El script exportado la reproduce (`df_N['Archivo de origen'] = …`
  antes del `concat`), así que la paridad con el código generado se mantiene.
- **La release lleva un manifiesto firmado** (`manifest.json` + `.asc`, 17
  assets en total). Una sola lista con tag, versión, commit, huella de la clave
  y el `sha256` y tamaño de cada asset, firmada con la misma clave que los
  paquetes. La release incluye además `verificar_release.sh`,
  `comprobar_manifest.py` y `catflip-release.asc`, así que se puede repetir la
  verificación sin clonar el repo. `scripts/verificar_release.sh` verifica el
  manifiesto y acepta las releases anteriores con sus 12 assets y un aviso:
  las publicadas no se reescriben.
- **El cron vigila dos cosas más.** `pip-audit` sobre `requirements.txt` (lo que
  se empaqueta) y `scripts/revisar_caducidad_clave.py`, que avisa 30 días antes
  de que caduque la clave de firma. Antes, una dependencia con CVE o una clave
  a punto de expirar se descubrían el día del tag. (La clave actual no caduca:
  la vigilancia empieza a morder cuando se rote a una con fecha.)
- **Reverificación mensual de la última release**
  (`.github/workflows/reverificar-release.yml`): baja la `latest`, verifica
  firmas, checksums y assets, y arranca el AppImage. Una release publicada es lo
  que descarga la gente meses después, y hasta ahora solo se verificaba en el
  momento de publicar. Si falla, abre su propio issue.
- **Permisos mínimos y `concurrency`.** El workflow solo declara
  `contents: read`; escriben `release`, `publicar` y `limpiar-borradores`
  (`contents: write`) y los avisos (`issues: write`). Dos tags a la vez ya no se
  pelean por el mismo borrador.
- **Procedimiento de retirada de una release mala** en `packaging/README.md`:
  `gh release edit --draft=true` + devolver `--latest` a la anterior y cortar
  una versión corregida; no se borra la release ni se reescriben sus assets.
- **El paquete se mide contra la release anterior, no solo contra el tope.**
  `verificar-release` ejecuta `scripts/comparar_tamanos.py`: compara cada
  paquete con el de la release publicada previa y falla si crece más de un 15 %
  (`CRECIMIENTO_PCT`), y deja la tabla en el resumen del run. El tope absoluto
  deja engordar mientras quepa; esto dice cuánto ha engordado.
- **El auditor mira más cosas y se lee en el PR.** `scripts/auditar_bundle.py`
  falla también si un fichero suelto pasa de 60 MiB, o si aparece `.so.debug`,
  `.map`, `.pdb` o `node_modules`, e imprime los cinco ficheros más grandes. El
  smoke vuelca su tabla de pesos a `$GITHUB_STEP_SUMMARY`, así que el número se
  ve en el PR sin abrir logs.
- **El tag tiene que salir de `main`.** `release` comprueba con la API de
  `compare` que el commit del tag es ancestro de `main` (`behind`/`identical`)
  antes de subir nada: publicar desde una rama sería publicar código que el
  repo no dice de dónde salió.
- **Un rerun sobre una release publicada ya no falla en seco.** Si los assets
  del build coinciden byte a byte con los publicados, el job sale verde sin
  tocar nada (el caso del reintento tras un fallo de red); si difieren, falla
  diciendo qué fichero cambia. Sigue sin reescribirse una release publicada.
- **Se ejecuta lo que se descarga, no solo lo que se construye.** El `.exe`
  publicado solo pasaba firmas y checksums, y la firma ostree del Flatpak se
  comprobaba en el build. Ahora `verificar-release-windows` baja el `.exe` de la
  release y corre el smoke en `windows-latest`, y la verificación de Linux
  importa el bundle publicado a un repo temporal con una jaula que solo tiene la
  clave versionada para exigir `Good signature` (`smoke_package.sh flatpak
  --solo-firma-ostree`). `publicar` espera a las dos verificaciones.
- **Atestación de build en los tres paquetes.** La firma GPG prueba quién
  firmó; no prueba de dónde salió el binario. Cada job de build atestigua ahora
  el fichero final (`actions/attest-build-provenance`, con `id-token` y
  `attestations`, sin clave que guardar) y la verificación de la release lo
  comprueba con `gh attestation verify --signer-workflow packaging.yml`. Así un
  asset sustituido por alguien con la clave deja de ser indistinguible de uno
  legítimo. Las releases anteriores no tienen atestaciones: `workflow_dispatch`
  acepta `exigir_atestacion: false` para reverificarlas.
- **Un tag en rojo ya no falla en silencio.** El aviso por issue existía solo
  para el cron semanal: si un tag no publicaba (build roto, verificación en
  rojo), quedaba el tag creado, la release sin publicar y ningún aviso. Ahora
  `avisar-fallo-tag` abre o comenta un issue con el tag en el título
  (`Fallo al publicar el tag vX.Y.Z`) y `cerrar-aviso-tag` lo cierra cuando ese
  tag vuelve a salir bien de punta a punta. Ambos usan el mismo
  `scripts/avisar_cron.py`, ahora con `--tag`.
- **Los borradores abandonados se limpian solos.** Con el flujo en borrador, un
  tag que no pasa la verificación deja una release en borrador invisible que
  nadie borra a mano. El job `limpiar-borradores` (solo cron) borra los que
  llevan 7 días o más: un borrador no tiene descargas y sus assets se
  reconstruyen desde el tag.

## [1.6.1] — 2026-11-16

### Añadido

- **Se publica solo lo que ya se verificó.** El job `release` creaba la
  release publicada y subía los assets; la verificación corría después, así que
  entre una cosa y otra los ficheros estaban descargables sin comprobar. Ahora
  la release nace en **borrador**, `verificar-release` la descarga y verifica
  (12 assets, firmas, checksums y smoke del AppImage), y un job nuevo
  `publicar` quita el borrador con `gh release edit --draft=false --latest`
  solo si todo pasó. Si algo falla, la release se queda en borrador. Además,
  un rerun sobre una release **ya publicada** ahora falla en vez de reescribir
  sus assets con `--clobber`.
- **Verificar una release ya publicada, sin cortar versión.** `workflow_dispatch`
  gana el input `tag` (`v1.6.0`): `verificar-release` hace checkout de ese tag y
  repite el chequeo del usuario sobre sus assets, con `GITHUB_REF`/`GITHUB_REF_NAME`
  del tag para que la comprobación con `package.json` siga aplicando. Es la
  primera forma de ejercitar ese job sin publicar, y sirve para reverificar una
  release antigua.
- **Las actions están fijadas por SHA de commit.** Los 31 `uses:` de `ci.yml`,
  `packaging.yml` y `tool-versions.yml` llevaban la etiqueta mayor
  (`actions/checkout@v7`), que es un puntero que se puede mover: si alguien
  force-pushea ese tag, el siguiente run ejecuta otro código sin que cambie
  nada en el repo. Ahora llevan el SHA del commit con la versión en un
  comentario (`@3d3c42e5… # v7`), y Dependabot —que ya estaba configurado para
  `github-actions` y agrupaba las subidas en un solo PR semanal— mantiene el
  SHA y el comentario al día. Los binarios fijados por `sha256sum`
  (actionlint, shellcheck) siguen con su workflow de avisos, que no son
  actions.
- **Un fallo del cron de packaging deja de ser invisible.** La corrida semanal
  existía para no descubrir en el tag una clave caducada, un secreto mal
  rotado o un runtime desaparecido, pero si fallaba lo único que quedaba era
  un job en rojo que nadie mira. Ahora el job `avisar-fallo` (solo en
  `schedule`, con `issues: write`) ejecuta `scripts/avisar_cron.py`: abre un
  issue con la corrida, el commit y qué jobs fallaron; si ya hay uno abierto
  **comenta** la corrida nueva, y si está cerrado lo reabre. Cuando la corrida
  programada vuelve a salir bien, `cerrar-aviso` comenta cuál lo arregló y
  **cierra** el issue, para que un aviso viejo no parezca un fallo vivo. Nunca
  duplica: el issue se busca con `GET /search/issues` (`in:title`,
  `type:issue`), no listando los últimos 100, que con el repo crecido habría
  dejado de encontrarlo y habría abierto uno nuevo cada lunes.
- **El smoke mide el peso y revisa lo que viaja dentro de los bundles.**
  Nadie miraba ni el tamaño ni el contenido: el paquete crecía y el smoke
  seguía verde. Nuevo `scripts/auditar_bundle.py`, que el smoke ejecuta para
  los tres formatos antes de arrancarlos: compara el fichero distribuido con
  un presupuesto por formato (AppImage 145 MiB, flatpak 110, `.exe` 72; medido
  sobre la release v1.6.0 y los builds locales, con ~10 % de margen) e
  imprime el reparto del peso por grupos —`_internal/pyarrow` 157 MiB, los
  `.so` de arrow, `numpy.libs`— para que el número esté justificado y no solo
  medido. También falla si dentro viaja `tests/`, `.git`, logs, `.env`,
  `__pycache__` o un venv.
- **Lo que el auditor encontró, ya arreglado en el origen:** el AppImage y el
  `.exe` llevaban la carpeta `pyarrow/tests/` (17 ficheros con fixtures
  `.parquet`/`.orc`) y la `__pycache__` de `premium`; los specs ahora filtran
  `tests`, `__pycache__`, `*.pyc` y `premium.key` de los `datas`, así que una
  licencia local tampoco puede colarse en el binario que se distribuye.
- **El smoke toca por fin los temas premium.** El bundle se smokeaba sin
  licencia: `/premium/status` devolvía listas vacías y los ficheros de
  `premium/themes/*.css` no los abría nadie, así que un `datas` olvidado en el
  `.spec` pasaba PRs y tag y solo rompía a quien paga. `scripts/smoke_package.sh`
  arranca el paquete con una licencia de prueba (`CATFLIP_PREMIUM_KEY=smoke`,
  la misma idea que el job `axe` con `ci`) y pasa `--exigir-premium` a
  `scripts/smoke_lecturas.py`: exige `licensed: true`, que el manifiesto liste
  los temas de `premium.THEMES` y que cada `/premium/themes/<id>.css` responda
  `text/css` con CSS real. Un tema ausente da 404 con el mensaje que apunta al
  `datas` del spec.
- **La release publicada se verifica descargándola.** El camino firmado
  terminaba en `gh release upload` y ahí no se comprobaba nada: un asset subido
  truncado, un renombrado por formato que se rompe o un fichero que no llegó
  dejaban una release mal publicada con la CI en verde, porque todo lo demás
  verifica sobre `dist/`. Ahora `scripts/verificar_release.sh` trabaja sobre lo
  descargado: exige el juego exacto de 12 assets, verifica las 3 firmas y los 3
  `SHA256SUMS.*.asc` en una jaula vacía que solo importa la clave publicada
  (exigiendo la huella de `FINGERPRINT`) y pasa `sha256sum -c` a cada
  `SHA256SUMS.*`. En el tag, el job `verificar-release` baja los assets de la
  release, ejecuta ese script y arranca el **AppImage descargado** con el smoke
  completo.
- **El `.flatpak` tiene que llevar su firma ostree interna.** Nadie lo
  comprobaba: un bundle **sin** firma se instala igual y el smoke pasaba, así
  que perder `--gpg-sign` no se notaba en ninguna parte. El smoke del job
  `flatpak` usa ahora `--exigir-firma-ostree`: importa el bundle a un repo
  temporal con una jaula que solo tiene la clave publicada y exige
  `Good signature`. Se probó primero `flatpak install --gpg-file=<otra clave>`
  y **no sirve de guardia**: `--gpg-file` añade claves a las confiables, no las
  restringe, así que instalaba igual; de ahí el rodeo por ostree.
- **La firma comprueba que la clave usada sea la que se distribuye.** Nadie
  verificaba que `packaging/gpg/catflip-release.asc` (la clave publicada) fuera
  la de `packaging/gpg/FINGERPRINT` (la que firma): una rotación hecha a medias
  publicaba `.asc` que **no verifican** con la clave que recibe el usuario, y se
  descubría al comprobar una descarga. Ahora `packaging/sign.sh` lo hace en dos
  pasos: antes de firmar exige que el `.asc` versionado contenga la huella de
  `FINGERPRINT` (falla sin tocar el artefacto); y después verifica las dos
  firmas en una jaula de claves vacía que solo importa esa clave pública, que es
  lo mismo que hace quien descarga el paquete. Al ser parte del camino de firma,
  lo cubren el tag y la corrida semanal.
- **El camino firmado se ejercita cada semana, no solo al publicar.** Una
  rotura de la clave GPG, del secreto o del runtime de flathub solo se veía en
  el tag (o en un `workflow_dispatch` manual), es decir, en el peor momento. El
  workflow `packaging` pasa a tener un `schedule` los lunes a las 04:15 UTC que
  hace lo mismo que un tag **menos publicar**: importa la clave, construye con
  `flatpak-builder`, pasa los tres smokes, firma y verifica. El job `release`
  sigue atado a `refs/tags/` y los artifacts no se suben en esa corrida, así
  que no distribuye nada; además se añadió `timeout-minutes` a los tres jobs
  para que un cuelgue (el check de versión tiene backoff) no consuma cuota.
- **El smoke de PR ya valida `/version/check`.** Era el último hueco: los jobs
  de PR se saltaban ese check porque su backoff llega a 305 s por intento, así
  que un bundle sin almacén de CAs —el único HTTPS del paquete— pasaba los PRs
  y se descubría al publicar. Ahora hay un modo
  `--version-check-una-llamada`: **una** petición, sin reintentos, que exige
  `checked:true` y que `current` sea la del `package.json` empaquetado (fallo
  duro sin reintentar). Como el endpoint solo dice `checked: true/false`, ante
  un `false` el script consulta `https://api.github.com/rate_limit` (no
  consume cuota) para distinguir un límite ajeno al bundle (aviso y se omite)
  de la regresión real (fallo duro con el diagnóstico: «con cuota disponible,
  este bundle no llega a api.github.com»). El tag conserva el backoff.
- **El job de bundles se salta en PRs que no tocan el paquete.** `linux-bundles`
  cuesta ~5 min, así que un PR de solo documentación no lo paga: el job
  `cambios` ejecuta `scripts/toca_bundle.sh`, que compara el diff con git y
  responde «no construir» únicamente si **todo** lo cambiado es documentación,
  `tests/` (salvo `tests/fixtures/`, que son la entrada del smoke) o
  metadatos. Ante cualquier duda —base desconocida, diff vacío, git que
  falla— responde «construir»: el filtro puede gastar de más, nunca de menos.
- **`windows-exe` usa el smoke compartido.** Su copia del arranque, la espera,
  el `taskkill` y la subida del log dejan paso a
  `scripts/smoke_package.sh windows --version-check-una-llamada`, el mismo script que
  usan los bundles de Linux y el release; ahora los tres se prueban con una
  sola implementación.
- **El AppImage y el Flatpak se construyen y se prueban en cada PR.** Hasta
  ahora los bundles de Linux solo se ejecutaban en el tag: una regresión de
  empaquetado (`formats.py` sin `hiddenimport`, `python_calamine` fuera,
  plantillas viejas) pasaba `main` y aparecía al publicar. El job
  `linux-bundles` los construye sin firmar en un solo runner —el binario
  congelado se hace una vez y el Flatpak lo reutiliza con `SKIP_FROZEN=1`— y
  les pasa el mismo `scripts/smoke_package.sh` del release, con
  el smoke del release (hoy ya con el modo de una sola llamada; ver arriba). El smoke
  compartido ahora también **rechaza arrancar si el puerto 5050 ya está
  ocupado**, porque dos smokes en el mismo job probarían el proceso
  equivocado y darían un falso verde.
- **El release prueba los tres paquetes antes de firmarlos, con el mismo
  smoke.** Cada job de `packaging.yml` firmaba y verificaba el artefacto antes
  de ejecutarlo, y solo el `.exe` comprobaba que el paquete **leyera** un
  archivo: un AppImage o un Flatpak sin `python_calamine` arrancaban, servían
  `/` y fallaban al subir un `.xls`. Ahora los tres siguen el mismo orden
  —construir → `scripts/smoke_package.sh` → `packaging/sign.sh` → verificar—
  con una sola implementación del smoke (3 copias de ~50 líneas menos) y una
  sola de la firma (estaba copiada en los tres `build.sh`). `packaging/sign.sh
  --verificar` comprueba la firma y los checksums del artefacto exacto, que
  evita el falso «Firma INCORRECTA» que daba `gpg --verify *.asc *.bin` con
  residuos de otra versión en `dist/`. El script compartido se llama ahora
  `scripts/smoke_lecturas.py` (antes `smoke_exe.py`) y añade `/premium/status`
  para los tres formatos.
- **CI: el `.exe` de Windows se construye y se prueba en cada PR.** Era el
  único artefacto sin verificar: el job `windows` de `packaging.yml` solo
  corre en tags, así que una regresión de empaquetado (`formats.py`,
  `python_calamine`, plantillas) llegaba a `main` y estallaba al publicar.
  El nuevo job `windows-exe` construye el `.exe` con el spec real —sin
  firmar: la clave GPG es de publicación, vía `SKIP_SIGN=1`—, lo arranca sin
  navegador y le sube los fixtures reales con `scripts/smoke_lecturas.py`: los
  ocho formatos de entrada y el selector de hoja. El mismo script se ejecuta
  ahora en el job de release, que antes solo comprobaba `/` y
  `premium/status` — es decir, que el `.exe` arrancara, no que leyera un
  archivo.
- **Entrada `.ods` y `.parquet`**: la app lee ahora hojas de cálculo
  OpenDocument y columnas Parquet, además de CSV, TSV, XLSX y XLS. `.ods`
  usa `python-calamine` (ya empaquetado para `.xls`): pandas 3 lo leería
  con `odf`/`odfpy`, una dependencia que no viaja en los bundles, así que
  el motor va fijo por extensión — y el script exportado lo incluye
  (`pd.read_excel('x.ods', sheet_name=0, engine='calamine')`) para que se
  reproduzca sin instalar nada más. `.parquet` se lee con `pyarrow` (que
  ya estaba, por la exportación) conservando los tipos, sin selector de
  hoja: `/get_sheets` responde `[]`. Funciona también en el batch merge,
  en el cruce y en el CLI. Tests con fixtures reales —un `.ods` generado
  por LibreOffice desde un `.xlsx` (para que los números sigan siendo
  números) y un `.parquet` de pyarrow—, incluida la reproducción del
  código generado para cada formato.

- **Entrada `.json`**: lee JSON plano y anidado. La orientación se detecta
  —array de registros, `{"col": [valores]}`, `{"fila": {...}}`, array de
  filas y NDJSON de un objeto por línea— porque pandas no siempre respeta el
  `orient` que se le pasa: un objeto indexado se leía transpuesto. La
  orientación detectada va explícita en el código exportado, así que el
  script reproduce la carga. Los objetos anidados se aplanan a columnas con
  punto (`Contacto.Ciudad`) sin multiplicar filas, y las listas se conservan
  como celda. Los errores explican qué pasa: JSON inválido con línea y
  columna, raíz escalar, un registro suelto sin array, JSON vacío y
  codificación que no sea UTF-8. Fixtures de esquema plano y anidado.
- **Entrada `.xlsb` (Excel binario)**: se lee con `calamine`, el mismo
  motor que ya viaja para `.xls`/`.ods` (pandas usaría `pyxlsb`, que no
  se empaqueta), y el script exportado fija `engine='calamine'` por la
  misma razón. Antes de anunciarlo se comprobó contra un fichero real:
  lista las hojas incluida la oculta, conserva números y texto. El fixture
  es un `.xlsb` auténtico del corpus de tests de calamine (proyecto MIT),
  porque ningún conversor local escribe el formato —LibreOffice no lo
  exporta y `pyxlsb` solo lee— así que no se puede generar como el `.ods`.

### Cambiado

- **La lectura de `.xlsx` pasa a `calamine`** (antes `openpyxl`), después de
  medirlo. Los mismos cuadernos leídos por ambos motores dan las mismas
  columnas, dtypes y valores en todo lo probado —fechas con y sin hora,
  booleanos, enteros por encima de 2^53, errores de fórmula, celdas
  combinadas, encabezados vacíos/duplicados/numéricos, acentos, emoji,
  espacios en los extremos, tabuladores y saltos de línea—; la única
  diferencia bruta era una celda con un solo espacio, que la normalización
  de nulos ya convertía en `null`. A cambio: **7× más rápido** (0,8 s frente
  a 6,0 s en 50.000×8, medido también en la app instalada) y lee los
  cuadernos con hoja de gráfico, que hacían fallar a openpyxl 3.1.5 con
  `AttributeError`. Coste asumido: ~25 % más de pico de memoria al leer.
  `excel_engine()` queda como único interruptor y el código exportado fija
  `engine='calamine'`, de modo que el script sigue reproduciendo la carga
  aunque cambie el motor por defecto de pandas. `openpyxl` sigue en las
  dependencias: es quien **escribe** el `.xlsx` (exportación y CLI), y hay un
  test de ida y vuelta entre ambos.
- **La lista de formatos vive en un solo sitio (`formats.py`)**: estaba
  escrita a mano en nueve lugares (tres `accept=` del HTML, dos
  validaciones del front y las tuplas del backend y del CLI), que es lo
  que ya había dejado TSV fuera del estado vacío y `.xls` anunciado sin
  poder leerse. Ahora backend, CLI, plantilla y JS derivan de ese módulo:
  los `accept=` y los textos se renderizan desde Jinja y el front recibe
  `window.CATFLIP_FORMATS` en vez de repetir extensiones. Los tests
  anti-deriva pasan a comprobar el **HTML renderizado** (y que los módulos
  JS no vuelvan a escribir la lista), así que añadir un formato es tocar
  un fichero y no siete.

### Solucionado

- **El AppImage ya no lleva fixtures de test dentro.** La 1.6.0 se construyó
  antes de que los specs filtraran `tests`, `__pycache__`, `*.pyc` y
  `premium.key` de los `datas` (PR #92), así que su AppImage distribuía 17
  ficheros de `pyarrow/tests/`; lo destapó la verificación manual de ese tag
  (`workflow_dispatch` con `tag: v1.6.0`). Esta versión sale con el filtro
  puesto y el smoke del AppImage descargado lo comprueba antes de publicarse.
  Los assets de v1.6.0 **no** se reescribieron (quien ya descargó y verificó
  tendría otros bytes con la misma firma): el aviso vive en las notas de esa
  release.
- **`.xls` (Excel 97-2003) no se podía leer**: la extensión se anunciaba
  en el selector, el dropzone, el CLI y los mensajes de error, pero
  pandas 3 ya no incluye motor para BIFF y, sin él, subir un `.xls` real
  devolvía 500 con `Import python-calamine failed` — también en
  `/get_sheets`. Ahora `python-calamine` viaja en `requirements.txt` y
  como `hiddenimport` en los dos specs de PyInstaller (pandas lo importa
  en diferido, así que el análisis estático no lo ve y el Flatpak, el
  AppImage y el `.exe` habrían seguido fallando). Además el motor se fija
  explícitamente —`openpyxl` para `.xlsx`, `calamine` para `.xls`— en
  `read_table` y `/get_sheets`, para no depender del motor por defecto de
  pandas, que ya avisa de que va a cambiar. Tests nuevos con un `.xls`
  BIFF real (fixture generado con LibreOffice): `/upload`, `/get_sheets`
  y CLI.
- **Faltaba TSV en el estado vacío**: la bienvenida decía «Carga un
  archivo CSV, XLSX o XLS» mientras el resto de la interfaz, el CLI y los
  mensajes 400 sí admiten `.tsv` (detectando tabulador). Corregido, y con
  tests anti-deriva que leen `templates/index.html` y exigen que el estado
  vacío, el hint del dropzone y el `accept=` nombren exactamente las
  extensiones que acepta el backend.
- **El paquete abre el navegador al arrancar (Flatpak, AppImage y
  `.exe`)**: el binario congelado solo levantaba Flask, así que abrir
  Cat_flip desde el menú daba la sensación de que «no pasaba nada» — la
  URL `127.0.0.1:5050` había que escribirla a mano, porque los
  `launch.sh`/`launch.fish`/`launch.bat` del repo son lanzadores de
  desarrollo y no viajan dentro del paquete. Ahora un hilo espera a que
  el puerto responda (hasta 30 s: Flask importa pandas antes de escuchar)
  y abre la URL con el navegador por defecto: `xdg-open` en Linux —dentro
  del sandbox del Flatpak resuelve por el portal OpenURI, sin permisos
  extra—, `gio open` como alternativa y `flatpak-spawn --host` como
  último recurso. Es un hilo *daemon* que nunca levanta excepciones: si
  no hay navegador, o falla, el servidor arranca igual. Se desactiva con
  `CATFLIP_NO_BROWSER=1` y no se intenta en CI ni sin sesión gráfica, así
  que los smokes del packaging siguen ejecutando el binario a ciegas sin
  cambios en el workflow.

## [1.6.0] — 2026-11-04

### Añadido

- **Multi-File Batch Merge — consolidación de N archivos**: el selector de
  *Fuente de datos* acepta arrastrar **varios** archivos a la vez y añade
  el botón «Fusionar varios archivos…», que abre un modal con la **matriz
  de encabezados por archivo** (coincidencias, faltantes y totales) antes
  de consolidar. Modo *Dinámico*: unión outer de todos los encabezados —
  lo que falte en un archivo queda vacío y **nada se pierde** — con bloque
  estructural fijo opcional y resto por aparición (default) o alfabético;
  modo *Plantilla*: esquema maestro exacto (orden + conjunto), descartando
  lo que sobre y rellenando vacío lo que falte, con el resumen de
  diferencias en el propio modal. Nuevos endpoints `/batch_preview` (solo
  lectura, la matriz) y `/batch_merge` (reset de estado idéntico a
  `/upload`); el código generado (N lecturas + `concat` outer + `reindex`)
  reproduce la consolidación completa en el script exportado. Modal
  añadido a las superficies del gate de axe (17 corridas, 0 violaciones).
- **`change_type` masivo con catálogo extendido (op 15)**: el modal de
  *Tipo dato* acepta selección múltiple de columnas (checkboxes con
  *Seleccionar todas*) y amplía los tipos de destino a las grafías
  pandas — Texto (`str`/`string`), Entero nullable (`int`/`Int64`),
  Decimal (`float`, ahora siempre `float64`), Fecha y hora
  (`datetime`/`datetime64`), Booleano nullable (`bool`/`boolean`) y
  Categoría (`category`) — aplicando el mismo tipo a todas las columnas
  marcadas en **un solo paso** de receta. Los booleanos aceptan
  `true`/`t`/`yes`/`y`/`1` y `false`/`f`/`no`/`n`/`0` sin distinción de
  mayúsculas y lo no reconocido queda nulo (`<NA>`); `category` no
  convierte en categoría los marcadores de nulo previos de las columnas
  de texto (regla Bug 4). El backend valida el catálogo (dtype
  desconocido → 500 con las 10 grafías en el mensaje; antes caía al
  fallback `str` sin avisar) y acepta `column` (forma legada, intacta)
  o `columns` (lista), exactamente uno.
- **Operación Reordenar Columnas (`reorder_columns`, op #25)**: nuevo modal
  con dos modos — *Bloque inicial + resto alfabético* (fija las columnas
  marcadas al principio conservando su orden actual y ordena el resto A→Z
  ignorando mayúsculas, empates estables; sin marcadas = todo el dataset
  alfabético) y *Mover una columna* (al inicio, al final, antes o después
  de otra columna, con exactamente un destino). Botón «Reordenar» en la
  sección *Estructura* del panel e ítem en el menú contextual de columna
  (abre el modo *Mover* con esa columna preseleccionada). El código
  generado lista el orden final explícito, así que receta y script
  exportado reproducen el mismo orden. Registro `OPS` a 25 operaciones.

### Cambiado

- **Data Grid optimizado para datasets anchos**: el grid ventanea también
  en **anchura** — solo pinta las columnas visibles + 3 de búfer por lado
  (colgroup con todos los anchos y `table-layout: fixed`), de modo que un
  archivo de **78 columnas × 515 filas** navega sin tirones: el scroll
  baja de ~185 ms por frame (≈5 fps) a **~33 ms vertical / ~51 ms
  horizontal**, el render en caliente de 283 ms a **33 ms** y el DOM de
  ~40 000 celdas a **~300**. La cabecera y el colgroup solo se repintan
  cuando cambia la ventana (firmas de render), el buscador aplica
  **debounce de 120 ms** y un **`ResizeObserver`** sobre el viewport
  recalcula la ventana al colapsar/expandir paneles o cambiar de pestaña
  (antes `window.resize`, que no se disparaba en esos casos). El coste
  único de calibrar los anchos solo se paga en la primera carga de cada
  esquema; medido en navegador con el fichero real
  («Query Mayo 2026 - I.xlsx», hoja MAYO 2026-I).
- **Carga y scroll sin tirones: calibración muestreada + histeresis de
  columnas**: la calibración ya no renderiza el dataset completo en auto
  layout — muestrea ~128 filas con stride repartidas por todo el dataset
  — lo que baja el primer pintado de **~2089 ms a ~476 ms** y la
  recalibración de web fonts de **~1925 ms a ~530 ms** (cero bloqueos de
  >0.5 s; subida → grid listo: **2695 → 832 ms**). Los anchos difieren
  como máximo en **1 columna / ≤19 px** de los 78 del fichero real (el
  recorte con ellipsis + tooltip ya documentado cubre ese caso).
  Además `updateVirtualCols` aplica **histeresis**: mientras la franja
  visible siga DENTRO de la ventana ya pintada no re-ventanea, así que el
  scroll horizontal reconstruye el tbody **~1 de cada 3 cruces** en vez de
  en cada una: **39 → 7 reconstrucciones / 3 s**, frame medio
  **31 → 19.8 ms** y p95 **51.9 → 35 ms** (medido en navegador con el
  fichero real).
- **La malla matemática animada se muda a la franja de la cabecera**: el
  `#math-grid-bg` vive ahora dentro de `<header>` (`position: absolute;
  z-index: -1`), se redimensiona al rect del ribbon, el ratón se mapea a
  sus coordenadas y la malla queda recortada a la franja (52 px de fila 1
  transparente sobre el glass; la fila 2 sigue opaca); las alfas suben
  (0.22 → 0.34 en oscuro, 0.16 → 0.26 en claro) para que la franja se
  lea como el antiguo fondo a viewport. Se conservan el tinte `--accent`,
  `aria-hidden`, el pintado estático con `prefers-reduced-motion` y el
  repintado por tema/énfasis — verificado en los 4 temas y en
  reduced-motion.

### Arreglado

- **Las celdas «null» ya no asoman por encima de la cabecera sticky del
  grid**: `thead th` era `position: sticky` con `z-index: auto` y un
  `backdrop-filter` que no se veía (el `--base2` es opaco en los 4
  temas); en Chromium el contenido de las filas (el «null» de
  `.cell-null`, con `opacity` que crea capa de composición) pasaba por
  encima de la cabecera al hacer scroll. La cabecera lleva ahora
  `z-index: 10` y se retira el `backdrop-filter` inservicial; reproducido
  y verificado con `elementFromPoint` sobre la franja de la cabecera con
  el fichero real (antes devolvía `SPAN.cell-null`, después el `th`).

## [1.5.1] — 2026-10-31

### Añadido

- **Smoke E2E del AppImage en la CI**: el job de AppImage ejecuta el
  bundle recién construido y falla si `/` no responde, si
  `/version/check` no da `checked:true` (regresión de CAs) o si
  `current` no coincide con `package.json` — antes se construía y
  firmaba sin ejecutarlo nunca. En un tag además se comprueba que el
  tag y `package.json` llevan la misma versión.
- **Smoke E2E del Flatpak en la CI**: el job de Flatpak instala el bundle
  recién construido (después de verificar su firma), lo arranca con
  `flatpak run` y falla si `/` no responde, si `/version/check` no da
  `checked:true` dentro del sandbox (CAs o red del sandbox) o si el
  `current` empaquetado no coincide con la versión del tag — antes se
  construía y firmaba sin instalarlo nunca. Usa el mismo backoff contra
  el rate limit que el `.exe` (305 s por la caché de 300 s, estirada al
  reset) y desinstala el bundle siempre al terminar, también si falla.
- **Validación de workflows en la CI**: job nuevo de `actionlint` (con
  shellcheck en PATH, que amplía la revisión de los `run:` a bash) en
  `ci.yml`, que revisa los tres workflows en cada PR y empuje — hasta
  ahora `actionlint`/`shellcheck` solo corrían a mano en local, así que
  una regresión en el YAML pasaba inadvertida hasta el siguiente dispatch
  de packaging.
- **Shellcheck de `scripts/` en la CI**: el job `actionlint` pasa ahora
  `shellcheck` por los scripts del repo (`scripts/*.sh`: `smoke.sh` y
  `smoke_version_check.sh`) además de por los `run:` de los workflows —
  antes solo se ejecutaban a mano en local. El paso nuevo destapó 2 avisos
  `SC2329` («función nunca invocada») que el shellcheck 0.11.0 del runner
  lanza sobre `cleanup` y `s3_ready`: falsos positivos de invocación
  indirecta (vía `trap` y como comando pasado a `wait_for`), ya cubiertos
  por las directivas `disable=SC2317` existentes — se amplían a
  `SC2317,SC2329`, válidas en 0.10.0 local y en 0.11.0. Para que el
  resultado no dependa de la versión que traiga la imagen del runner, el
  job **fija shellcheck 0.11.0 con checksum** (`sha256sum -c`), igual que
  ya hacía con actionlint, e imprime la versión en el log como constancia.
- **Aviso de versiones fijadas desactualizadas**: workflow programado
  (`tool-versions.yml`, semanal + manual) que lee los pins de actionlint
  y shellcheck **directamente de `ci.yml`** (un solo sitio que actualizar)
  y los compara con la última release de cada proyecto en GitHub; si hay
  una nueva, abre un issue con la versión y el recordatorio de recalcular
  el `sha256sum`, sin duplicar si ya hay uno abierto. Si un pin
  desapareciera, el job falla con `::error::` en lugar de mirar al lado.
- **Dependabot para actions y pip**: `.github/dependabot.yml` habilita
  version updates semanales (lunes 06:00 UTC) para el ecosistema
  `github-actions` (los `use:` de los tres workflows) y `pip`
  (`requirements*.txt` de la raíz), **agrupados**: un PR por ecosistema
  como máximo a la semana en vez de uno por dependencia. Los binarios
  fijados con checksum (actionlint/shellcheck) no son actions y siguen
  siendo cosa del workflow de avisos.
- **Documentación del bloqueo de autoaprobación** (`CONTRIBUTING.md`):
  sección 🔒 nueva con las reglas reales de protección de `main`, por qué
  un PR escrito por el propio mantenedor no puede reunir la review que
  la regla exige (GitHub prohíbe autoaprobar, y el repo tiene una sola
  persona con escritura, mientras los PR de Dependabot sí fluyen) y el
  ritual ya verificado de relajar → mergear → restaurar, con el payload
  canónico de restauración y su verificación campo a campo contra un
  snapshot previo.
- **Ignoras en Dependabot para dependencias rotas** (`.github/dependabot.yml`):
  bloquea `python-dateutil >=3.0.0` (google-cloud-bigquery 3.46.2 exige
  dateutil <3 → ResolutionImpossible en los jobs de smokes) y
  `charset-normalizer >=3.4.5` — desde la pin 3.4.4 verificada — porque
  la regresión de detección no es solo de la 3.5.x: 3.5.2 **y 3.4.9** dan
  «mac_latin2» para el CSV cp1252 de la suite y rompen los 3 tests de
  `tests/test_encoding.py` (verificado en la CI del PR de Dependabot).
  Sin estas reglas, la ronda semanal reabría cada lunes el mismo PR roto.

### Cambiado

- **El backoff de `/version/check` sale del workflow a
  `scripts/smoke_version_check.sh`**: el mismo bloque de ~40 líneas estaba
  triplicado en los tres smokes (AppImage, `.exe` y Flatpak). El script
  recibe la versión esperada como argumento opcional y **los tres la pasan
  ya**: el smoke del `.exe` pasa a exigir que el `current` empaquetado sea
  el del tag (antes solo `checked:true`) y gana su línea `✓` final como los
  otros dos. Idéntico backoff para los tres (base de 305 s, estirada al
  reset, tope de 10 min) y volcado del log del binario al fallar. El paso de
  Windows gana de paso un `trap` que mata el `.exe` en todos los caminos de
  salida, también si el check falla.

- **Los tres smokes exigen exactamente un bundle en `dist/`**: la
  selección era `ls … | head -1`, que con un glob sin match se quedaba
  vacío (fallas después con un error confuso) y con varios matches se
  tragaba en silencio el primero — en local llegó a coger el AppImage
  1.0.0 antiguo en vez del 1.5.0. Ahora cada paso lista el glob con
  `nullglob` y falla de inmediato con `::error::` diciendo cuántos
  bundles hay y cuáles, si no hay exactamente uno.

### Arreglados

- **El smoke del `.exe` ya no lo tumba el rate limit de api.github.com**:
  el reintento de `/version/check` dormía 3 s, pero el servidor cachea  el fallo 300 s (`_RELEASE_TTL_ERR`), así que los tres intentos releían la
  misma caché y jamás volvían a consultar a GitHub — tres `checked:false`
  falsos hundían el job. El backoff arranca ahora en 305 s y crece por
  intento, y si `/rate_limit` reporta la ventana agotada se estira hasta su
  reset (+15 s, máx. 10 min por intento) antes de fallar, distinguiendo
  en el mensaje un rate limit sostenido de un problema real de CAs.
- **El smoke E2E del AppImage también tolera el rate limit**: el reintento
  de `/version/check` dormía 3 s sin volver a consultar a GitHub (la
  caché de 300 s devolvía el mismo fallo). Ahora usa el mismo backoff que
  el `.exe` — espera base de 305 s, estirada al reset del rate limit con
  tope de 10 min — y separa los fallos: `checked:true` con un `current`
  distinto al del tag es error inmediato sin reintentar (el problema está
  en el bundle, no en GitHub), mientras que `checked:false` sí se
  reintenta. El proceso arrancado se mata siempre al salir del paso.

## [1.5.0] — 2026-10-29

### Añadido

- **Documentación de los smokes reales de conectores**
  (`CONTRIBUTING.md`): cómo levantar el `postgres:16` y el LocalStack S3
  en podman y qué variables de entorno activan `pg-smoke` y `s3-smoke`
  en local, con el detalle de credenciales por defecto y de lo que
  comprueba cada smoke.
- **`scripts/smoke.sh`**: los dos smokes en un solo comando — levanta
  los contenededores, espera a que estén sanos, ejecuta los tests
  reales y los **limpia siempre** (también si algo falla o hay Ctrl+C),
  con `--pg` / `--s3` para correr uno solo. Detecta podman o docker y
  usa el `.venv` si existe.

### Arreglados

- **Las columnas booleanas con nulos ya no se exportan como texto a
  Postgres**: una columna con `True`/`False` y huecos llega a pandas como
  `object` (no como `bool`), así que el DDL del modo *replace* creaba la
  columna `text` y los valores se guardaban como `"true"`/`"false"` de
  texto — al releerlos ya no eran booleanos. `pg_type_for` consulta ahora
  el contenido de la serie: genera `boolean` solo si **todo** lo no-nulo
  es bool, y los mixtos con cadenas o las columnas vacías siguen siendo
  `text`. Detectado con el smoke real contra un `postgres:16` de verdad y
  cubierto desde entonces por el job `pg-smoke` de la CI.
- **El build del Flatpak ya no depende del orden de `readdir`**: el
  script elegía la rama del bundle con el primer fichero que encontrara
  bajo `refs/`, y ahí conviven las refs `appstream`/`appstream2`, que se
  llaman como la arquitectura (`x86_64`). Cuando salía esa, `flatpak
  build-bundle` pedía `app/<id>/x86_64/x86_64` y el job fallaba con
  «Refspec not found». Ahora se lee solo la ref de la propia app y de
  forma ordenada.

## [1.4.1] — 2026-10-29

### Arreglados

- **El aviso de versión nueva ya funciona en los bundles congelados**:
  PyInstaller empaquetaba `libssl` pero **ningún almacén de CAs**, así que
  toda llamada HTTPS a `api.github.com` fallaba en silencio
  (`checked:false`) y ni el AppImage ni el `.exe` llegaban a mostrar el
  aviso (en desarrollo, con las CAs del sistema, sí funcionaba). Ambos
  specs empaquetan ahora `certifi` (`cacert.pem`) como dato y `entry.py`
  fija `SSL_CERT_FILE` a esa ruta al arrancar, respetando la variable si
  el usuario ya la ha puesto. El smoke del `.exe` en la CI del packaging
  pasa a comprobar `GET /version/check` con `checked:true` (con reintentos
  por el rate limit anónimo), de modo que una regresión de CAs rompe el
  build en la CI en vez de llegar al usuario.

## [1.4.0] — 2026-10-28

### Añadido

- **Aviso de versión nueva**: la app consulta la última release publicada
  en GitHub contra `package.json` (`GET /version/check`) y, solo si hay
  algo más nuevo, muestra un toast no intrusivo con enlace a la release
  (8 s, desaparece solo). Best-effort: sin red, con rate limit o con un
  tag ilegible responde 200 sin aviso — nunca bloquea la carga ni rompe
  la app. La respuesta queda cacheada 1 h si fue OK y 5 min si falló (no
  agota el rate limit anónimo de api.github.com), la comparación es
  numérica por componente (1.10 > 1.9) y el enlace del toast hereda el
  color del texto (subrayado, contraste AA). El `package.json` viaja ya
  como dato en los specs de AppImage/Flatpak y Windows, así que los
  bundles congelados también saben su versión. 19 tests nuevos.
- **El aviso de versión no vuelve a aparecer tras cerrarlo**: el toast
  gana un botón **×** (con nombre accesible) que recuerda la versión
  descartada en `localStorage` (`catflip-version-dismissed`) y la manda
  como `?dismissed=` a `/version/check`, que suprime el aviso mientras
  la release no supere TAMBIÉN a la descartada — con una release más
  nueva que la descartada se vuelve a avisar, y un valor corrupto en
  `localStorage` no puede callar los avisos para siempre. El
  auto-cierre a los 8 s no descarta nada: solo el × decide. Cálculo por
  petición, no contamina la caché de GitHub. +5 tests (24 en total).

## [1.3.0] — 2026-10-28

### Añadido

- **Packaging firmado de Windows (`.exe`, Open Core)**: carpeta
  `packaging/windows/` con el spec PyInstaller **onefile**
  (`catflip.spec`, reutiliza `entry.py` del AppImage) y
  `build.sh` — en **Git Bash** — que produce
  `dist/windows/CatFlip-<ver>-x64.exe`, firma con GPG la clave de
  `packaging/gpg/` y genera `SHA256SUMS(.asc)` con el mismo patrón que
  AppImage y Flatpak. El workflow `packaging.yml` gana el job **windows**
  (`windows-latest`, `defaults.run.shell: bash` porque `gpg` y `sha256sum`
  existen en Git for Windows y **no** en el PATH de PowerShell): abre con
  la comprobación de ambos binarios, importa `GPG_SIGNING_KEY`, construye,
  hace **smoke real** (el `.exe` arranca en el runner y sirve `/` y
  `/premium/status`) y verifica firmas + checksums. El tramo `release` pasa
  a adjuntar también `CatFlip-<ver>-x64.exe` y `SHA256SUMS.windows(.asc)`.
  Verificado en local: `bash -n`, actionlint 1.7.7 sobre los dos
  workflows y el spec ejecutado con PyInstaller 6.22.3.

- **Conector real de Google BigQuery (Open Core — tercer conector real)**:
  la sección *Destino real* gana la tarjeta **BigQuery**, que carga el
  dataset completo en `dataset.tabla` de Google BigQuery como job de carga
  (`load_table_from_dataframe` + `job.result()`): **Probar conexión**
  (`SELECT 1`) y exportación en modos *Reemplazar tabla* (`WRITE_TRUNCATE`
  con `autodetect` y `CREATE_IF_NEEDED`, así la tabla se crea si no existe)
  o *Añadir filas* (`WRITE_APPEND`, con `get_table` previo para avisar si la
  tabla no existe). Backend en `connectors.py`
  (`clean_bq_params` con identificador de dataset/tabla validado
  `^[A-Za-z_][A-Za-z0-9_]{0,1023}$`, clave de cuenta de servicio opcional
  con sus campos mínimos y `_bq_mask` para la clave privada) + rutas
  `POST /connectors/bigquery/{test,export}` con el mismo gating server-side
  (404 sin licencia; `/premium/status` ahora anuncia
  `connectors: ["postgres", "s3", "bigquery"]`). Sin clave, manda la
  cadena por defecto del SDK (Application Default Credentials). El destino
  viaja como identificador del job, nunca concatenado en SQL. Front: la
  tarjeta BigQuery deja la sección *Destinos (demo)* — que queda con
  Snowflake y Webhook — y pasa a *Destino real* con `real: true`, campos
  proyecto/dataset/tabla/clave JSON/ubicación/modo y envío por
  `bqPayload`/`sendBigQuery`. Drivers **opcionales**:
  `google-cloud-bigquery`, `db-dtypes` y `pyarrow` en
  `requirements-connectors.txt`; sin ellos la app funciona igual y la ruta
  explica cómo instalarlos. 30 tests nuevos con el SDK falso inyectado en
  `sys.modules` (sin red ni credenciales reales) — `connectors.py` al 100 %.

## [1.2.0] — 2026-10-27

### Añadido

- **Conector real de PostgreSQL (Open Core — primer conector real)**: nueva
  sección *Destino real* en el panel derecho (solo con licencia) con modal
  de conexión — **Probar conexión** (`SELECT version()`) y **Exportar a
  tabla** en modos *Reemplazar tabla* (DROP + CREATE con tipos derivados de
  los dtypes de pandas) o *Añadir filas*, en una única transacción. Backend
  en `connectors.py` + rutas `POST /connectors/postgres/{test,export}` con
  gating server-side (404 sin licencia; `/premium/status` pasa a anunciar
  `connectors: ["postgres"]` para que el front ni siquiera pinte la
  sección). Identificadores comillados con `quote_ident`, valores siempre
  parametrizados y contraseña nunca reflejada en respuestas ni errores.
  Driver **opcional**: `pip install -r requirements-connectors.txt`
  (`psycopg` v3); sin él la app funciona igual y la ruta explica cómo
  instalarlo. 40 tests nuevos (`connectors.py` al 100 % de cobertura) y
  `--cov=connectors` añadido al gate de la CI.

- **Conector real de Amazon S3 (Open Core — segundo conector real)**: la
  sección *Destino real* gana la tarjeta **S3**, que sube el dataset
  completo como **CSV** (UTF-8, sin índice) a `s3://bucket/<prefijo>/<ruta>`:
  **Probar conexión** (`head_bucket`) y exportación en modos *Sobrescribir
  objeto* o *Fallar si existe*. Backend en `connectors.py`
  (`clean_s3_params` con bucket validado como DNS, `s3_object_key` sin path
  traversal y `_s3_mask` para credenciales) + rutas
  `POST /connectors/s3/{test,export}` con el mismo gating server-side
  (404 sin licencia; `/premium/status` ahora anuncia
  `connectors: ["postgres", "s3"]`). `endpoint_url` opcional compatible
  MinIO/R2 y credenciales opcionales — vacías no viajan y manda la cadena
  por defecto de AWS (env, perfil o instancia). Driver **opcional**:
  `boto3` en `requirements-connectors.txt`; sin él la app funciona igual y
  la ruta explica cómo instalarlo. 27 tests nuevos con el SDK falso
  inyectado en `sys.modules` (sin red ni credenciales reales).

### Arreglados

- **Nulos de solo espacios normalizados al cargar** (Bug 4 al cargar): una
  celda `"   "` sobrevivía al `/upload` y contaba como dato válido, así que
  `/stats` subreportaba nulos y la barra de calidad salía ~1 punto inflada.
  `read_table()` aplica ahora `normalize_read_nulls()` en los tres caminos
  de carga (upload, frame derecho y CLI) y la expresión de carga encadena
  `.replace(r'(?i)^\s*(?:nan|none|null)?\s*$', float('nan'), regex=True)`,
  de modo que el código del panel Python y el script exportado reproducen
  exactamente el df en memoria.

- **Tintes de la pastilla % Calidad derivados de los tokens**: las variantes
  `.q-green/.q-amber/.q-red` de `.metric-quality` llevaban `rgba()`
  hardcodeados de la paleta anterior, así que su relleno y borde no seguían
  al tema (claro/oscuro/Aurora/Solar) ni al re-tuneo de
  `--green/--yellow/--red`. Ahora se derivan con
  `color-mix(in srgb, var(--token) …, transparent)` con los mismos
  porcentajes de antes. Gate de axe en verde: 15 corridas, 0 violaciones.

## [1.1.0] — 2026-10-25

### Añadido

- **Packaging firmado (AppImage + Flatpak)**: carpeta `packaging/` con builds
  locales reproducibles del core MIT. `packaging/appimage/build.sh` produce
  `dist/appimage/CatFlip-<ver>-x86_64.AppImage` y
  `packaging/flatpak/build.sh` un repo ostree + bundle
  `dist/flatpak/CatFlip-<ver>.flatpak`, ambos con firma GPG detached y
  `SHA256SUMS` firmados. Comparten el mismo binario onedir de PyInstaller
  (`packaging/appimage/catflip.spec` + `entry.py`), el Flatpak usa el app id
  `io.github.lpardo303.CatFlip` sobre FDO 26.08 y una clave de firma dedicada
  (pública versionada en `packaging/gpg/`, privada solo en `~/.gnupg`).
  Verificado: AppImage y flatpak arrancan y sirven `/` 200, la instalación
  desde un remote con `gpg-verify=1` funciona y un `summary.idx` alterado se
  rechaza con `BAD signature`. Guía completa en `packaging/README.md`.
- **CI de packaging**: `.github/workflows/packaging.yml` construye y firma el
  AppImage y el Flatpak en tags `v*` (y `workflow_dispatch`), verifica las
  firmas con `gpg --verify` + `sha256sum -c`, sube artifacts y adjunta los
  artefactos a la release con `gh`. Requiere el secreto `GPG_SIGNING_KEY`
  (clave privada armored; sin él los jobs fallan de forma explícita). Los
  scripts ganan `FLATPAK_BUILDER_CMD` (flatpak-builder del host en CI) y
  detección de Python cuando no hay `.venv`.

- **Nuevo front «Tech Labs»**: rediseño completo de la interfaz (tokens,
  componentes, grid y cabecera) con la triada **Plus Jakarta Sans /
  Space Mono**, grid técnico de fondo con cruces de registro, logo de
  Cat_flip en caja de acento, botones y badges con sombra sólida y un
  **canvas isométrico animado** teñido con el acento vigente (se dibuja
  estático bajo `prefers-reduced-motion`). La lógica ETL, los modales y
  el comportamiento de los temas no cambian.
- **Catálogo de color de énfasis**: 6 presets + color personalizado
  dentro del panel de tema, como **capa ortogonal** a Claro/Oscuro/
  Sistema y a los premium (Aurora/Solar). `setAccent()` recalcula
  `--accent`, `--accent-hover`, `--accent-contrast`, `--accent-text`
  (derivado con ≥5.2:1 sobre las superficies del tema), `--accent-subtle`
  y `--accent-glow`, y repinta el canvas; persiste entre sesiones
  (`catflip-accent`). El gate de axe verifica el panel con los 6
  swatches y el marcado.

### Cambiado

- **Teal estructural retirado**: cabeceras del data grid, títulos del
  diagnóstico, schema, linaje, badges del ribbon, chips de tipo y toasts
  `info` pasan a los neutros del prototipo (con `--border-strong` donde
  hacía falta jerarquía) y a tokens de acento en los puntos de énfasis.
  El teal queda **solo como color de datos**: heatmap de correlaciones
  positivas, barras de distribución y peso del benchmark. Los badges
  `INT`/`FLOAT` ahora son neutros con borde fuerte (riesgo de colisión
  con `DATE` si se pintaran con el acento naranja).
- **Vistas limpias al iniciar**: `loadStats`, `loadCorrelations`,
  `loadSchema` y `loadLineage` no consultan al servidor cuando la sesión
  del cliente no tiene dataset, así una carga fresca no pinta datos de
  sesiones anteriores (antes la pestaña Datos estaba vacía pero
  Diagnóstico/Schema/Linaje mostraban el último dataset del backend).
- **Footer en inglés**: «Invítame un café» → «Buy me a coffee».
- **El gate de axe cambia de tema como el usuario**: en vez de un
  `setAttribute('data-theme')` directo (que pintaba el CSS nuevo pero
  dejaba `--accent-text`, un token derivado por JS, calculado contra la
  superficie del tema anterior) ahora hace `themeMode + applyTheme()`,
  igual que `setThemeMode()`. Así se mide el estado real de la app y no
  uno que solo existe en el test.
- **Toasts con fondo opaco** (`--bg-input` + borde de color): antes su
  fondo translúcido se mezclaba con el scrim del modal y hundía el
  contraste del texto por debajo de AA.
- **El gate de axe mide en reposo**: espera a que terminen las
  transiciones/animaciones finitas de cada superficie antes de evaluar,
  así el contraste se comprueba sobre los colores finales y no sobre
  fotogramas interpolados del cambio de tema.
- **`<input type="color">` fuera del `role="menu"`**: el selector
  personalizado vive en `<body>` y lo abre desde el panel un
  `menuitemradio` (un `menu` solo admite `menuitem*`), lo que deja
  `aria-required-children` limpio en axe.

- **Open Core — paquete `premium/`** con gating server-side (env var
  `CATFLIP_PREMIUM_KEY` o fichero `premium.key`): endpoints
  `/premium/status` y `/premium/themes/<id>.css` (lista vacía y 404 sin
  licencia, id validado contra el manifiesto) y los primeros features
  premium — **temas Aurora y Solar**: el botón de tema amplía su ciclo a
  Claro → Oscuro → Automático → Aurora → Solar, con CSS servido solo
  desde el servidor.
- **Licencia dual**: `LICENSE-PREMIUM.txt` (borrador de licencia
  comercial para uso empresarial embebido) y nota al pie de `LICENSE`;
  el texto MIT queda intacto.
- Gate de axe ampliado a **15 corridas** (paletas Aurora y Solar con el
  servidor licenciado — la CI levanta con `CATFLIP_PREMIUM_KEY` — y el
  panel del selector de tema abierto en claro y oscuro; antes 13).
- **Selector de tema con vista previa**: el botón de tema deja de ciclar y
  abre un panel con una opción por tema — cada una con una mini-vista
  previa real de su paleta (fondo, superficie, texto y acento) — agrupado
  en **Claro / Oscuro / Sistema**. El grupo de cada tema premium lo decide
  el servidor con el nuevo campo `mode` de `/premium/status`. Accesibilidad:
  `aria-haspopup`/`aria-expanded` en el botón, `menuitemradio` con
  `aria-checked` en el activo, flechas/Home/End para recorrer, Escape para
  cerrar y devolver el foco, clic-fuera para descartar. La etiqueta del
  botón pasa a mostrar el tema vigente en lugar del siguiente.

## [1.0.0] - 2026-10-23

Primera versión completa: ETL local con recetas reproducibles, CLI,
diagnóstico y CI de accesibilidad.

### Añadido

- **24 operaciones ETL**: estructural (pivot/unpivot, merge, group by,
  filtrado, orden), texto (trim, change case, concat, regex mask), tipos
  (cambio de tipo, detección inteligente de fechas, auto-mapeo ≥90%),
  limpieza (nulos, duplicados, outliers Z-Score/IQR, sampling con
  semilla), columna calculada con sandbox `eval`, PII (escaneo +
  enmascaramiento) y validación de esquema (no-nulo, único, regex, rango).
- **Recetas reproducibles**: guardar/cargar `.catrecipe`, receta como
  script `.py` portable con argumentos, pipeline completo `.py`, receta
  JSON, propuesta automática *Receta desde CSV* y **ExecutePipelineModal**
  con dry-run, barra de progreso y aplicación atómica al 100%.
- **Recorrido del pipeline**: deshacer/rehacer paso a paso
  (`Ctrl+Z`/`Ctrl+Shift+Z`), **diff por paso** con muestra de celdas
  cambiadas, **benchmark por paso** (tiempo en servidor con el cuello de
  botella resaltado) y grafo de linaje.
- **Diagnóstico**: perfilado por columna, heatmap de correlaciones de
  Pearson con `color-mix()` sobre tokens, barra de calidad de datos y
  avisos al cargar (fechas, PII, encoding y separador autodetectados).
- **Exportación**: CSV, Excel XLSX, Parquet, JSON Records y SQL
  DDL + INSERT portables; destinos *demo* (BigQuery, Snowflake, Webhook)
  simulados sin ninguna petición de red.
- **Modo CLI**: `python cli.py run receta.json --input datos.csv
  --output limpio.csv` con autodetección de archivo y exit codes para CI.
- **UI**: diseño *Kinetic Query Minimal* con paneles colapsables, data
  grid virtualizado (5.000 filas), modo claro/oscuro persistente y **modo
  Automático por `prefers-color-scheme`** con reacción en vivo, y footer
  de apoyo (Ko-fi / GitHub Sponsors).
- **Calidad**: CI con gate de cobertura (93%), `node --check` de los
  módulos JS y **gate de axe** (WCAG 2.0 A/AA, 11 corridas) que falla el
  job ante cualquier violación o fallo de sus asserts.
- **Docs**: manual de usuario, README, esta guía de contribuciones
  (`CONTRIBUTING.md`) y changelog.

### Cambios

- El tema por defecto ahora es **Automático** (sigue el sistema); la
  elección manual de claro/oscuro sigue persistiéndose entre sesiones y
  los valores guardados por versiones anteriores se respetan.

### Arreglados

- `applyRecipeResult` reemplazaba la lista de pasos en vez de
  concatenarla: con una receta aplicada sobre un pipeline no vacío, las
  tarjetas y los índices del diff quedaban desfasados del linaje.
- `askFilename()` usaba `prompt()`, inexistente en las webviews del
  escritorio — sustituido por el diálogo nativo de archivo.
- Auto-mapeo de fechas: `dayfirst` mal inferido para días ISO > 12.

[1.6.4]: https://github.com/lpardo303/Cat_flip/compare/v1.6.3...v1.6.4
[1.6.3]: https://github.com/lpardo303/Cat_flip/compare/v1.6.2...v1.6.3
[1.6.2]: https://github.com/lpardo303/Cat_flip/compare/v1.6.1...v1.6.2
[1.6.1]: https://github.com/lpardo303/Cat_flip/compare/v1.6.0...v1.6.1
[1.6.0]: https://github.com/lpardo303/Cat_flip/compare/v1.5.1...v1.6.0
[1.5.1]: https://github.com/lpardo303/Cat_flip/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/lpardo303/Cat_flip/compare/v1.4.1...v1.5.0
[1.4.1]: https://github.com/lpardo303/Cat_flip/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/lpardo303/Cat_flip/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/lpardo303/Cat_flip/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/lpardo303/Cat_flip/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/lpardo303/Cat_flip/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/lpardo303/Cat_flip/releases/tag/v1.0.0
