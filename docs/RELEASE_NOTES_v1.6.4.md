<!-- Notas de la release v1.6.4. Preparadas para pegar en el cuerpo de la
     release de GitHub (en inglés). No publicadas. -->

# Cat_flip v1.6.4 — 2026-12-31

This release fixes quality-review findings, improves parity between the app
and the exported Python script, adds regression tests for all operations, and
updates the launch material.

## Added

* **Getting-started guide:** a visible **Try with sample data** button on the
  empty screen loads the employees demo and shows three one-click guided
  recipes (quick cleanup, calculated column, and department summary). Each
  recipe starts from the same sample, runs through the dry-run modal, and
  switches to the Python tab after applying so you see the generated code.

## Changed

* **No network connections at start:** the three font families (Plus Jakarta
  Sans, Space Mono, JetBrains Mono) now ship in the package under
  `static/fonts/` with their OFL licenses. The UI loads no Google Fonts.
* **Manual update check:** the app no longer requests GitHub on start. The
  footer button **Check for updates** calls `/version/check` only when you
  press it; Update still works for AppImage and the Windows `.exe`.
* **Privacy docs and launch answers updated** to match the new behavior.

## Fixed

### Filters and generated code

* Text filters (`==`, `!=`, contains, does not contain) now exclude null rows
  instead of turning nulls into the text `"nan"`.
* The generated script for **Group By** now includes `as_index=False`, so it
  keeps the group columns like the app.
* Generated code now escapes apostrophes in column names and values for all
  operations. Names like `O'Brien` no longer produce invalid Python.
* **Drop rows** with `n=0` no longer removes every row from the bottom, and
  `n` larger than the dataset no longer leaves unexpected rows.
* **Split to rows** with `strip=false` no longer adds `.str.strip()` in the
  generated code.
* **Sampling** (`head`, `tail`, `random`) now resets the index in the
  generated code, matching the app.
* The **Trim whitespace** modal now asks for at least one column instead of
  sending an empty step.

### Export and script parity

* Recipe export (`/recipe_export`) now loads Parquet and JSON from `entrada`
  instead of a hardcoded file name, and accepts file names with apostrophes.
* **Pivot** generated code now converts column headers to text like the app.
* **Calculated column** generated code now uses `df['Column']` and `np.*`
  functions, so the exported script runs outside the app. Exported scripts
  import `numpy`.
* Exported script now reproduces the app for all 25 operations.

## Tests

* New regression tests for every quality-review finding:
  `tests/test_review_fixes.py`, `tests/test_modals_ui.py`, and the index test
  in `tests/test_sampling.py`.
* New `tests/test_recipe_parity.py` with 63 cases covering all 25 operations
  and edge cases: nulls, apostrophes, `n=0`, `n` larger than the dataset,
  `strip=false`, numeric pivot headers, mixed-type sort, different merge keys,
  empty stratified sampling, custom regex mask, invalid type conversions, and
  a full run of the exported `.py` script.
* New startup-privacy tests (`tests/test_privacidad_arranque.py`) verify that
  the template uses local fonts, the `.woff2` files are served, the version
  check is manual, and opening the home page makes no HTTP requests. The
  package smoke test now checks the local fonts and CSS too.
* New onboarding tests (`tests/test_onboarding_guias.py`) cover the sample
  button, the guided panel, and the real execution of all three guided recipes
  on the employees demo.
* Full suite: **1266 passed, 11 skipped** (live connector tests).

## Launch material

* Updated launch checklist with the status of dev.to (published),
  AlternativeTo (submitted, in the normal review queue), and Product Hunt
  (media ready).
* Updated the dev.to and Product Hunt drafts and maker response.
* Added AlternativeTo media (icon 512×512 and 6 screenshots) and Product Hunt
  media (icon 240×240 and 4 screenshots) under `docs/launch/`.
* `.gitignore` now ignores loose `screenshot-*.png` files in the repository
  root.

## Packages

Expected package names for this release (not built or published yet):

| System | Package | File |
| --- | --- | --- |
| Linux | AppImage | `CatFlip-1.6.4-x86_64.AppImage` |
| Linux | Flatpak bundle | `CatFlip-1.6.4.flatpak` |
| Windows | Portable `.exe` | `CatFlip-1.6.4-x64.exe` |

Download: https://github.com/lpardo303/Cat_flip/releases/tag/v1.6.4

Full changelog (Spanish):
https://github.com/lpardo303/Cat_flip/blob/main/CHANGELOG.md

**Full Changelog**: https://github.com/lpardo303/Cat_flip/compare/v1.6.3...v1.6.4
