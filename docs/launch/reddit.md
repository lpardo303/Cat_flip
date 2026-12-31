<!-- Borrador para Reddit (r/Python, r/dataengineering, r/opensource).
     Publicar en inglés; ajustar el subreddit y las reglas antes de enviar. -->

**Title:** I built Cat_flip, a local Power Query alternative that shows the
pandas code as you build a pipeline

**Body:**

Hi everyone,

I often clean CSV and Excel files with pandas, and I wanted a visual tool like
Power Query that still leaves me with code I can keep, read, and run in a
script. So I built **Cat_flip**: a free, MIT-licensed desktop app for Linux and
Windows.

How it works:

1. Load a file (CSV, TSV, XLSX, XLS, XLSB, ODS, Parquet, JSON) or one of the
   built-in sample datasets.
2. Apply operations visually: trim, drop nulls, remove duplicates, change
   type, filter, sort, group, pivot/unpivot, merge, regex mask, concatenate
   columns, detect outliers, sample, and more (25 in total).
3. Open the Python tab to see the pandas code for your pipeline. Copy it or
   export it as a `.py` script.
4. Save the pipeline as a `.catrecipe` file and apply it to the next dataset
   in one click.
5. Export to CSV, XLSX, Parquet, JSON Records, or a SQL script.

Other things in the box:

- A local Dashboard tab (Perspective, bundled) to pivot and chart the current
  data and see it update after each step.
- Optional real connectors for PostgreSQL, Amazon S3, and Google BigQuery.
- Optional CLI and local MCP server that use the same engine.
- Data is processed on your machine. It leaves your computer only when you export or send it to an external destination you configure (PostgreSQL, S3, BigQuery). No account, no telemetry.

Demo GIF:
https://github.com/lpardo303/Cat_flip/blob/main/docs/img/demo.gif

Download (v1.6.3, AppImage / Flatpak / Windows .exe):
https://github.com/lpardo303/Cat_flip/releases/latest

Source and docs:
https://github.com/lpardo303/Cat_flip

I would love feedback: which operations are missing, which import or export
format matters most to you, and whether the generated pandas code is readable
enough to keep.

Thanks!

**Answers to likely comments:**

- *«Is it really 100% local?»* The data is processed on your machine and only
  leaves when you export or send it to a destination you configure. The app
  makes no network connections on start: fonts are bundled and it only checks
  GitHub if you press **Check for updates**. No telemetry, no account.
- *«How does it compare with Power Query?»* Power Query runs inside Excel and
  Power BI and produces M. Cat_flip is a separate Linux/Windows app that
  produces pandas code you can run anywhere. It is not an Excel add-in.
- *«Why not OpenRefine?»* OpenRefine is great for facets and reconciliation.
  Cat_flip focuses on a step-by-step pipeline that outputs a pandas script and
  a reusable `.catrecipe`.
- *«What is the license / catch?»* MIT, no paid tier, no account. Donations
  are optional and unlock nothing.

More prepared replies: `docs/launch/objections.md`.
