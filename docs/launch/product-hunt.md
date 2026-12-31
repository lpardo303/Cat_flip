<!-- Borrador para Product Hunt (en inglés). -->

**Name:** Cat_flip

**Tagline:** A local Power Query alternative that gives you the Python code.

**Description:**

Cat_flip is a free, open-source desktop app for Linux and Windows that cleans
and transforms tabular data visually and writes the pandas code for you.
Load a CSV, Excel, Parquet, or JSON file, apply operations, and watch the
Python tab update with the code. Save the pipeline as a `.catrecipe` and
reuse it on any dataset.

- 25 visual ETL operations
- Live pandas code you can copy or export as `.py`
- Local Dashboard with Perspective charts
- Export to CSV, XLSX, Parquet, JSON, and SQL
- Optional PostgreSQL, S3, and BigQuery connectors
- Data is processed on your machine and leaves only when you export or send it to a destination you configure
- No account, no telemetry
- MIT license, free for everyone

**First comment:**

Hi Product Hunt! I am the maker of Cat_flip.

I built it because I wanted the speed of a visual data-cleaning tool without
losing the code. Cat_flip runs on your machine and keeps your data there. The
output is plain pandas code, so you can take it into a notebook, a script, or
a pipeline.

It runs on Linux (AppImage and Flatpak) and Windows (portable `.exe`), and
you can also run it from source with Python. The current release is v1.6.3.

I would love to hear which workflows you would like to see next. Thanks for
taking a look!

**Likely questions (short replies):**

- *Is my data sent to a cloud?* No. Data is processed on your machine and only
  leaves when you export or send it to a destination you configure. There is
  no account and no telemetry. The app makes no network connections on start:
  fonts are bundled and the version check is manual from the footer.
- *Is it a Power Query add-in?* No. Power Query runs inside Excel and Power BI
  and writes M. Cat_flip is an independent Linux/Windows app that writes
  pandas code. It is not affiliated with Microsoft.
- *Why Cat_flip and not OpenRefine?* OpenRefine is great for facets and
  reconciliation; Cat_flip's focus is a visual ETL pipeline that ends in a
  pandas script you can keep and run.
- *What is the license?* MIT. Free, no paid tier; donations are optional.

More prepared replies: `docs/launch/objections.md`.

**Links:**
- Website / repo: https://github.com/lpardo303/Cat_flip
- Download: https://github.com/lpardo303/Cat_flip/releases/latest
- Demo GIF: https://github.com/lpardo303/Cat_flip/blob/main/docs/img/demo.gif

**Topics:** Data & Analytics, Developer Tools, Open Source, Productivity

## Media (ready to upload)

All files are in `docs/launch/product-hunt-media/`. They come from the v1.6.3
build, with the English UI and fictional data (Bluebird Outfitters orders).

**Thumbnail:** `icon-240.png` — 240×240 PNG, transparent background.

**Gallery (1270×760 PNG, Product Hunt's recommended size):**

1. `01-workspace.png` — Visual pipeline: clean, deduplicate, calculate a profit column, filter, and sort. The grid shows the result and the pipeline lists each step.
2. `02-diagnostics.png` — Diagnostics: null integrity, duplicates, top values, and summary statistics for each column.
3. `04-dashboard.png` — Local Dashboard with bundled Perspective: chart the current dataset by region. It refreshes after each operation.
4. `05-batch-merge.png` — Combine several files into one dataset with a column matrix, dynamic or template mode, and a source-file column.
