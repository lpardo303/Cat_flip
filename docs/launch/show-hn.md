<!-- Borrador para Show HN (en inglés). -->

**Title:** Show HN: Cat_flip – Local Power Query alternative that outputs pandas code

**URL:** https://github.com/lpardo303/Cat_flip

**Text (first comment):**

Hi HN,

I built Cat_flip, a free (MIT) desktop app for Linux and Windows that cleans
and transforms tabular data through a visual interface and writes the pandas
code as you go.

The idea: Power Query is great for exploring a messy file, but the result
stays inside the tool. Cat_flip keeps the code visible. You apply operations
(trim, drop nulls, duplicates, change type, filter, sort, group, pivot,
unpivot, merge, regex mask, concatenate, outliers, sampling), and the Python
tab shows the exact pandas code. You can copy it or export a `.py` script.
Pipelines can be saved as `.catrecipe` files and reused on other datasets.

What is inside:

- 25 operations, defined in one catalogue (`operations.py`).
- Local Dashboard tab with Perspective (bundled WASM, no CDN) to chart the
  current data; it refreshes after every step.
- Export to CSV, XLSX, Parquet, JSON Records, and a SQL script.
- Optional connectors for PostgreSQL, S3, and BigQuery.
- Optional CLI and local MCP server on the same engine.
- Flask + pandas back end, vanilla JS front end. No telemetry, no account.

Packages are built and tested in CI for AppImage, Flatpak, and a Windows
`.exe`. The v1.6.2 release includes signatures, checksums, a signed manifest,
and build attestations.

Download: https://github.com/lpardo303/Cat_flip/releases/latest

I am happy to answer questions about the generated code, the packaging, or
the browser-based UI. Feedback on what is missing is welcome.
