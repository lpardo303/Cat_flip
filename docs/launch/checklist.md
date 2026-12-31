# Checklist y orden de lanzamiento de Cat_flip

Documento de trabajo interno. La release `v1.6.3` y el artículo de dev.to ya
están publicados. La ficha de AlternativeTo está enviada y en la cola normal,
sin revisar (comprobado el 2026-12-31); las demás publicaciones (Reddit, etc.)
siguen pendientes.
Los borradores están en inglés en esta misma carpeta (`docs/launch/`).
Respuestas a objeciones: [objections.md](objections.md).

## Antes que nada: bloqueos conocidos

- [x] **Versión de lanzamiento:** `v1.6.3` publicada. El tag `v1.6.3` existe,
      el workflow de paquetes pasó en verde y la release pública está en
      `https://github.com/lpardo303/Cat_flip/releases/tag/v1.6.3` con 17
      archivos y notas. Los enlaces de `README.md`/`README.es.md` responden
      con HTTP 200.
- [x] **Probar Flatpak** en un perfil limpio (2026-12-30): bundle
      `CatFlip-1.6.3.flatpak` descargado de la release, SHA-256 verificado e
      instalado con `flatpak install --user` en un `HOME` y un
      `FLATPAK_USER_DIR` temporales, sin la app instalada antes. La app abrió
      `http://127.0.0.1:5050/`, `/version/check` devolvió `current: 1.6.3` e
      `install_kind: flatpak`, y una operación `trim` sobre un CSV subido
      dejó `Alice` sin espacios. Sin errores en consola. El runtime fue el del
      sistema (`org.freedesktop.Platform 26.08`), no una máquina aparte.
- [x] **Probar el `.exe` de Windows** (2026-12-30, Wine 11.23 sobre Linux):
      `CatFlip-1.6.3-x64.exe` descargado de la release, SHA-256 verificado y
      lanzado con `wine start /unix` (equivalente a doble clic) sobre un
      `WINEPREFIX` nuevo y vacío. La app abrió `http://127.0.0.1:5050/` en
      Chromium sin errores de consola, `/version/check` devolvió
      `current: 1.6.3` e `install_kind: windows`, y una operación `trim`
      sobre un CSV subido dejó `Alice` sin espacios. No se probó en Windows
      nativo ni con el escritorio: fue Wine, sin pantalla (navegador headless
      y `CATFLIP_NO_BROWSER=1`). Se relanzó sin `APPIMAGE` porque el entorno
      de prueba la heredaba.
- [ ] **Publicar la ficha en AlternativeTo (enviada; en cola normal, sin
      revisar):** ficha enviada el 2026-12-31 con el icono
      `catflip-icon-512.png`, las 6 capturas de
      `docs/launch/alternativeto-media/` en orden, 10 etiquetas, Linux y
      Windows, licencia MIT y autor `lpardo303`. Estado comprobado el
      2026-12-31 en «My submissions»: «Submitted Dec 31, 2026 · Normal
      queue», sin revisar y sin datos obligatorios pendientes. La ficha
      muestra «Your submission is waiting to be reviewed» y «Only you can see
      this app right now», así que no es pública: no compartir el enlace
      todavía. AlternativeTo advierte de que la cola normal es muy larga y
      ofrece una revisión prioritaria de pago ($25, normalmente en 1–2 días
      laborables); no se ha contratado. Enlace (solo visible desde la cuenta):
      https://alternativeto.net/software/cat_flip/about/
      No existe una ficha de Power Query en AlternativeTo (404); se seleccionó
      la etiqueta `power-query`. Se añadieron       dos alternativas relacionadas el 2026-12-31: PrivaSheet y Pivot Desktop
      (la ficha muestra «2 alternatives»).
- [x] **Material para Product Hunt:** icono 240×240 y 4 capturas de galería
      actuales (1270×760) listos en `docs/launch/product-hunt-media/`; la
      primera respuesta del maker está en `product-hunt.md`.
- [x] **Revisar fechas y enlaces** de todos los borradores antes de copiar:
      hecho el 2026-12-31 (ver Fase 0).

## Orden y calendario sugerido

| Fase | Canal | Cuándo | Por qué en este orden |
| --- | --- | --- | --- |
| 1 | **dev.to** (`devto.md`) | Día 1, por la mañana | Contenido duradero, sin reglas de comunidad estrictas; sirve de enlace para el resto. |
| 2 | **AlternativeTo** (`alternativeto.md`) | Día 1 | Ficha de directorio; atrae tráfico de búsqueda durante meses. |
| 3 | **Reddit** (`reddit.md`) | Día 2 o 3, según reglas de cada subreddit | Comunidad exigente; mejor con la ficha y el artículo ya publicados. |
| 4 | **Show HN** (`show-hn.md`) | Día 4 o 5, mañana en horario de EE. UU. | Requiere presencia para responder comentarios; no coincide con Reddit. |
| 5 | **Product Hunt** (`product-hunt.md`) | Semana siguiente, martes a jueves | Necesita material propio y presencia todo el día. |
| 6 | **Listas «awesome»** (`awesome-lists.md`) | A partir de la semana 2 | Muchas listas piden antigüedad o uso; abrir un PR por lista. |

Regla general: un canal por día como máximo. Los mensajes no se publican solos
y cada comunidad tiene sus reglas de autopromoción; leerlas justo antes.

## Fase 0 — Preparación (antes de publicar nada)

- [x] Release `v1.6.3` publicada; enlaces de descarga de los borradores
      apuntan a ella.
- [x] Flatpak probado en un perfil limpio.
- [x] `.exe` probado en un perfil limpio con Wine (no en Windows nativo).
- [x] Icono y capturas subidos a AlternativeTo; ficha enviada (en revisión).
- [ ] `README.md`, `README.es.md` y la imagen social revisados en GitHub
      (imagen social activa en Settings → Social preview). Comprobado el
      2026-12-31: `README.md` y `README.es.md` en `main` coinciden con los
      locales y sus enlaces a v1.6.3 y a `docs/img/demo.gif` responden. Falta
      confirmar la imagen social en Settings (no se pudo ver sin sesión de
      GitHub).
- [ ] `git status` limpio y `main` sin PR urgente pendiente. El 2026-12-31,
      `main` está en `14b8766` (igual que `origin/main`) y hay 3 PRs abiertos:
      uno de README a v1.6.3 y dos de Dependabot; ninguno urgente. `git status`
      no está limpio: `docs/launch/checklist.md` y `docs/launch/devto.md`
      tienen cambios sin commit, y `docs/launch/alternativeto-media/` más
      capturas `screenshot-*.png` siguen sin versionar.
- [x] Borradores revisados con la versión y los enlaces definitivos
      (2026-12-31): las descargas apuntan a v1.6.3, `releases/latest` resuelve
      a v1.6.3 (17 archivos) y los enlaces de descarga y `demo.gif` responden.
- [ ] Copias personales listas: cuenta de dev.to (publicado), cuenta de Reddit
      con algún historial, cuenta de HN, cuenta de Product Hunt.
- [x] Imagen social y GIF descargados en local para subirlos donde haga falta:
      `docs/img/social-preview.png` (1280×640) y `docs/img/demo.gif`.
- [ ] Bloque de tiempo reservado para responder comentarios: 2–3 h el día de
      cada publicación y las 48 h siguientes.

## Fase 1 — Contenido duradero (día 1)

- [x] Publicar `devto.md` con la imagen social como portada y las etiquetas
      `python, pandas, opensource, data`. Publicado en
      https://dev.to/lpardo303/turn-messy-spreadsheets-into-pandas-code-with-catflip-mkm
- [x] Enviar `alternativeto.md` en AlternativeTo con las categorías y etiquetas
      sugeridas y el material de `docs/launch/alternativeto-media/`. Ficha
      enviada y pendiente de revisión. También se añadieron las alternativas
      relacionadas PrivaSheet y Pivot Desktop.
- [ ] Guardar los enlaces públicos en una lista para reutilizarlos en los
      borradores de Reddit y Show HN. De momento solo está el de dev.to; el de
      AlternativeTo se añade cuando se apruebe la ficha.

## Fase 2 — Comunidad (días 2–5)

- [ ] Leer las reglas de cada subreddit (r/Python, r/dataengineering,
      r/opensource) y elegir uno solo. Ajustar el título si las reglas lo piden.
- [ ] Publicar `reddit.md`. Responder todos los comentarios el primer día.
- [ ] Publicar `show-hn.md` en un día laborable por la mañana (hora de la costa
      este de EE. UU.). El texto es el primer comentario; el enlace es el repo.
- [ ] No usar enlaces cortos ni cuentas nuevas para votar; pedir feedback,
      no votos.
- [ ] Anotar las preguntas repetidas para añadirlas a `objections.md` y a la
      FAQ de la portada.

## Fase 3 — Product Hunt (semana 2)

- [ ] Subir `icon-240.png` y las 4 capturas de
      `docs/launch/product-hunt-media/` a la galería.
- [ ] Programar el lanzamiento de martes a jueves; copiar `product-hunt.md`.
- [ ] Publicar la primera respuesta del maker al abrir el día.
- [ ] Responder comentarios durante todo el día.

## Fase 4 — Seguimiento (continuo)

- [ ] Abrir PRs uno a uno en listas «awesome» (`awesome-lists.md`), solo tras
      leer la guía de contribución de cada lista.
- [ ] Vigilar issues y comentarios durante 48 h tras cada publicación.
- [ ] Responder con datos y sin discutir; enlazar la referencia técnica cuando
      haga falta.
- [ ] Recoger en un archivo local: canal, fecha, enlaces, comentarios y
      sugerencias de funciones.

## Mensajes que no se deben enviar

- No afirmar «100% local» sin matizar: la app no hace conexiones al arrancar
  (fuentes incluidas y comprobación de versión manual), pero puede consultar
  GitHub al pulsar «Buscar actualizaciones» y conectar a PostgreSQL, S3 o
  BigQuery si el usuario lo elige. Usar la frase precisa
  (ver [objections.md](objections.md#privacy-and-network)).
- No decir que es una alternativa oficial de Power Query ni mencionar a
  Microsoft como socio. Es independiente.
- No prometer funciones que no estén en el código (por ejemplo, integración
  con Excel o Power BI).
