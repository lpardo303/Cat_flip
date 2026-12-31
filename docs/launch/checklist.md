# Checklist y orden de lanzamiento de Cat_flip

Documento de trabajo interno. La release `v1.6.3` ya está publicada; las
publicaciones en canales (dev.to, AlternativeTo, Reddit, etc.) siguen pendientes.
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
- [ ] **Publicar la ficha en AlternativeTo:** subir el icono
      `catflip-icon-512.png` y las 6 capturas de
      `docs/launch/alternativeto-media/`, y enviar `docs/launch/alternativeto.md`
      con las categorías y etiquetas sugeridas. Esta carpeta no se versiona.
- [ ] **Material para Product Hunt:** icono 240×240, 3–4 capturas de galería
      actuales y primera respuesta del maker.
- [ ] **Revisar fechas y enlaces** de todos los borradores antes de copiar:
      versión actual, `releases/latest` y `docs/img/demo.gif`.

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
- [ ] Icono y capturas subidos a AlternativeTo; ficha enviada.
- [ ] `README.md`, `README.es.md` y la imagen social revisados en GitHub
      (imagen social activa en Settings → Social preview).
- [ ] `git status` limpio y `main` sin PR urgente pendiente.
- [ ] Borradores revisados con la versión y los enlaces definitivos.
- [ ] Copias personales listas: cuenta de dev.to, cuenta de Reddit con algún
      historial, cuenta de HN, cuenta de Product Hunt.
- [ ] Imagen social y GIF descargados en local para subirlos donde haga falta.
- [ ] Bloque de tiempo reservado para responder comentarios: 2–3 h el día de
      cada publicación y las 48 h siguientes.

## Fase 1 — Contenido duradero (día 1)

- [ ] Publicar `devto.md` con la imagen social como portada y las etiquetas
      `python, pandas, opensource, data`.
- [ ] Enviar `alternativeto.md` en AlternativeTo con las categorías y etiquetas
      sugeridas y el material de `docs/launch/alternativeto-media/`.
- [ ] Guardar los enlaces públicos en una lista para reutilizarlos en los
      borradores de Reddit y Show HN.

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

- [ ] Subir icono 240×240 y 3–4 capturas actuales a la galería.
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

- No afirmar «100% local» ni «sin conexiones»: la app carga fuentes de Google
  Fonts y consulta la última release en GitHub. Usar la frase precisa
  (ver [objections.md](objections.md#privacy-and-network)).
- No decir que es una alternativa oficial de Power Query ni mencionar a
  Microsoft como socio. Es independiente.
- No prometer funciones que no estén en el código (por ejemplo, integración
  con Excel o Power BI).
