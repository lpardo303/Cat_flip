<!-- Notas de la release v1.6.3. Preparadas para pegar en el cuerpo de la
     release de GitHub (en inglés). No publicadas. -->

# Cat_flip v1.6.3 — 2026-12-29

This release adds an English interface, a local Dashboard tab, a quality gate
for exports and destinations, a local recipe library, read-only input
connectors, automatic updates, a local MCP server, and a public README in
English and Spanish.

## Highlights

* **English and Spanish interface:** the language selector in the header
  switches the whole UI, dialogs, and backend JSON messages between Spanish
  and English (`?lang=en` or `?lang=es`; browser language otherwise; Spanish
  is the fallback). The catalog has 1,085 keys. Generated code comments,
  internal template names, and operation identifiers stay unchanged.
* **Dashboard tab (prototype):** pivot, filter, and chart the current dataset
  with bundled Perspective (local WASM, no CDN). It refreshes after each
  operation, undo/redo, and recipe, keeps the view configuration when the
  schema does not change, and includes *Reset view* and *Reload*.
* **Quality gate:** active schema rules block `POST /export` and real
  destination sends while cells break a rule (HTTP 409 with a report). The UI
  shows the count per column/rule and a sample of cells, and lets you continue
  with `{"force": true}` (recorded in the `X-Catflip-Quality-Override` header
  and as `quality_override: true` in the connector response).
* **Recipe library:** save pipelines with a name and description in a local
  JSON file (`~/.catflip/recipes.json` or `CATFLIP_RECIPES_PATH`, mode 0600),
  with built-in cleaning templates and *Recent*. Saved recipes can be edited
  (name, description, and optionally replace the steps with the current
  pipeline) without changing their place in *Recent*.
* **Input connectors (read-only):** import from PostgreSQL, Amazon S3, and
  Google BigQuery into the active dataset. Each connector has a row limit
  (1–100000, default 1000), validates identifiers, masks secrets in errors,
  and needs the optional drivers in `requirements-connectors.txt`.
* **Built-in auto-update:** the new-version notice now offers **Update** for
  AppImage and the Windows `.exe`. It downloads the release asset, requires
  and checks the published SHA-256, then installs. Flatpak is never replaced
  from inside the sandbox; it shows `flatpak update io.github.lpardo303.CatFlip`.
* **Local MCP server (`mcp_server.py`):** exposes the same engine over stdio
  (no port, no network) with eight tools: `list_operations`, `load_dataset`,
  `load_right_dataset`, `apply_operation` (including `merge`),
  `export_dataset`, `describe_dataset`, `preview_code`, and `save_recipe`.
  File access is confined to `CATFLIP_MCP_ROOT`.
* **Themes:** new **Aurora oscuro** and **Solar oscuro** palettes, plus a WCAG
  AA contrast test for all light and dark palettes.
* **Faster data handling:** vectorised *Concatenate columns* (100k rows, 2
  columns: 10.6 s → 0.30 s), faster flat JSON load and faster XLSX/SQL export
  with identical output.
* **Clickable lineage nodes:** every operation node in the lineage graph jumps
  to its pipeline card (mouse and keyboard).
* **Public presentation and launch material:** new English `README.md` and
  Spanish `README.es.md`, technical reference in
  [docs/REFERENCIA_TECNICA.md](https://github.com/lpardo303/Cat_flip/blob/main/docs/REFERENCIA_TECNICA.md),
  demo GIF, social preview image, and drafts in `docs/launch/`.

## Fixed

* Dashboard status no longer gets stuck at «0 filas» after an operation
  (`Table.size()` can return 0 right after `replace()`; the UI now waits for
  the size to match the known row count). This caused the `dashboard-smoke`
  timeout.
* Aurora and Solar theme stylesheets now load (they no longer fail the session
  token check).
* Generated code for *Concatenate columns* now reproduces nulls correctly.
* The MCP server now prints a clear message when its interpreter is missing
  `mcp`, with the command to install it and the hint to use the venv path.

## Privacy

Data is processed on your machine and leaves it only when you export it or
send it to an external destination you configure (PostgreSQL, S3, BigQuery).
The app has no account and no telemetry. On start it loads fonts from Google
Fonts and asks the GitHub API for the latest release; neither request sends
user data. The full list of network connections is in
[docs/REFERENCIA_TECNICA.md](https://github.com/lpardo303/Cat_flip/blob/main/docs/REFERENCIA_TECNICA.md#-privacidad-y-conexiones-de-red).

## Packages

| System | Package | File |
| --- | --- | --- |
| Linux | AppImage | `CatFlip-1.6.3-x86_64.AppImage` |
| Linux | Flatpak bundle | `CatFlip-1.6.3.flatpak` |
| Windows | Portable `.exe` | `CatFlip-1.6.3-x64.exe` |

Each package has a `.asc` signature, a per-format `SHA256SUMS.*` file, and a
build attestation. Verify before installing:

```bash
gpg --verify CatFlip-1.6.3-x86_64.AppImage.asc CatFlip-1.6.3-x86_64.AppImage
(cd <folder> && gpg --verify SHA256SUMS.appimage.asc SHA256SUMS.appimage \
  && sha256sum -c SHA256SUMS.appimage)
gh attestation verify CatFlip-1.6.3-x86_64.AppImage \
  --repo lpardo303/Cat_flip \
  --signer-workflow lpardo303/Cat_flip/.github/workflows/packaging.yml
```

Download: https://github.com/lpardo303/Cat_flip/releases/tag/v1.6.3

Full changelog (Spanish):
https://github.com/lpardo303/Cat_flip/blob/main/CHANGELOG.md

**Full Changelog**: https://github.com/lpardo303/Cat_flip/compare/v1.6.2...v1.6.3
