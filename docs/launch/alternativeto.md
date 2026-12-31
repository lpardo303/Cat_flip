<!-- AlternativeTo listing in English. Draft, not published. -->
<!-- Screenshots use only fictional data (Bluebird Outfitters orders). -->
<!-- The description block has no links or email addresses, as AlternativeTo requires. -->

# AlternativeTo submission — Cat_flip

## Form fields

**Name:** Cat_flip

**Tagline:** Local Power Query alternative for Linux and Windows with live Python code.

**Description (plain text, no links or emails):**

Cat_flip is a free, open-source (MIT) desktop app for cleaning and transforming tabular data on Linux and Windows. You pick operations in a visual interface, and Cat_flip writes the pandas code as you work. It is a local alternative to Power Query that shows you the Python it generates.

Highlights:

- 25 visual ETL operations: trim, drop nulls, remove duplicates, change type, filter, sort, group, pivot, unpivot, merge, regex mask, concatenate columns, detect outliers, sample, and more.
- Schema validation rules that check nulls, unique values, regex patterns, and numeric ranges. A quality gate blocks data exports and destination sends until you fix the data or confirm the override.
- Live pandas code in the Python tab. Copy it or export a .py script.
- Reproducible .catrecipe recipes and a local recipe library with built-in cleaning templates.
- Local Dashboard with bundled Perspective to pivot, filter, and chart the current data. It refreshes after each operation.
- Five export formats: CSV, Excel XLSX, Parquet, JSON Records, and a SQL script.
- Optional PostgreSQL, Amazon S3, and Google BigQuery connectors for import and export. Optional local CLI and MCP server.
- Multi-file merge that combines several CSV, TSV, Excel, Parquet, or JSON files into one dataset with dynamic or template mode.

Cat_flip has no account and no telemetry. On start, the app makes no network connections: fonts are bundled and the version check is manual from the footer. Your data stays on your computer and leaves it only when you export it or send it to a destination you configure.

**Categories:** Data Management, ETL, Data Analysis, Developer Tools

**Tags:** etl, pandas, python, power-query, data-cleaning, data-transformation, csv, parquet, local-first, open-source

**License:** MIT (free and open source, no paid tier)

**Pricing:** Free (no paid tier)

**Platforms:** Linux (AppImage, Flatpak), Windows (portable .exe)

**Alternative to:** Power Query. Select the Power Query listing in AlternativeTo. Cat_flip is independent and not affiliated with Microsoft.

**Official website:** https://github.com/lpardo303/Cat_flip

**Download:** https://github.com/lpardo303/Cat_flip/releases/latest

**Requires Python?** No for the packaged app. Python 3.10+ is needed to run from source.

## Media files

All files are in `docs/launch/alternativeto-media/`.

**Icon:** `catflip-icon-512.png` — 512×512 PNG with a transparent background (meets the 280×280 minimum).

**Screenshots (1440×900 PNG, English UI, fictional data):**

1. `01-workspace.png` — Visual pipeline: clean, deduplicate, calculate a profit column, filter, and sort. The grid shows the result and the pipeline lists each step.
2. `02-diagnostics.png` — Diagnostics: null integrity, duplicates, top values, and summary statistics for each column.
3. `03-schema.png` — Schema view: column types, nulls, unique values, cardinality, and basic statistics.
4. `04-dashboard.png` — Local Dashboard with bundled Perspective: chart the current dataset by region. It refreshes after each operation.
5. `05-batch-merge.png` — Combine several files into one dataset with a column matrix, dynamic or template mode, and a source-file column.
6. `06-postgres-connector.png` — Optional PostgreSQL export connector. S3 and BigQuery connectors and read-only imports are also available.

## Before submitting

- The v1.6.3 cut is prepared: `package.json`, `CHANGELOG.md`, release notes, and the README download links all point to v1.6.3. Before submitting, create and publish the v1.6.3 tag and GitHub release (build, sign, and verify the packages), then check that the three download links work. The screenshots show the v1.6.3 build with the Dashboard and English UI, so upload them only after that release is public.
- Upload `catflip-icon-512.png` as the icon and the six screenshots in the order above.
- Paste the description exactly as written. Keep links in the website and download fields, not in the description.
- Do not create a separate listing for a pro version: Cat_flip has one MIT edition with no paid tier.
- Use the website and download links without UTM or other tracking parameters.
