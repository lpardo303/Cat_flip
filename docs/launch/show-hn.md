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

**Likely questions (short replies):**

- *Is it really local?* Data is processed on your machine and stays there
  unless you export it or send it to a destination you configure. The app
  loads fonts from Google Fonts and asks the GitHub API for the latest release
  on start; neither request sends user data. No telemetry, no account.
- *How is it different from Power Query?* Power Query lives inside Excel and
  Power BI and writes M; Cat_flip is an independent Linux/Windows app that
  writes pandas code. Not an Excel add-in and not affiliated with Microsoft.
- *Why not OpenRefine?* OpenRefine is strong at facets and reconciliation.
  Cat_flip's goal is a visual pipeline that ends in a pandas script and a
  `.catrecipe` you can reuse.
- *Is it free?* MIT license, no paid tier, no account. Donations are optional
  and unlock nothing.

More prepared replies: `docs/launch/objections.md`.
