<!-- Borrador para dev.to (en inglés). -->

**Title:** Turn messy spreadsheets into pandas code with Cat_flip

**Cover image:** `docs/img/social-preview.png` (1280×640)

**Tags:** python, pandas, opensource, data

**Published:** https://dev.to/lpardo303/turn-messy-spreadsheets-into-pandas-code-with-catflip-mkm

**Body:**

Most of us have done this: open a CSV full of empty cells, wrong types, and
duplicates, then write a pandas script to clean it. It works, but it takes a
while, and the small steps are easy to forget.

[**Cat_flip**](https://github.com/lpardo303/Cat_flip) is a free, open-source
(MIT) desktop app for Linux and Windows that makes that loop visual and keeps
the code. This post shows a short cleaning workflow and the pandas code it
produces.

## The workflow

1. Start Cat_flip and pick a sample dataset (or load your own file).
2. Apply operations from the left panel.
3. Open the **Python** tab to see the code for your pipeline.

Let me walk through a small example with the built-in *Employees* sample:
some cells are empty and there are spaces around text.

**Step 1 — Trim spaces.** Pick *Trim spaces*, select the columns, and
apply. The data updates and the Python tab gains a `str.strip()` step for each
selected column.

**Step 2 — Drop rows with nulls.** Pick *Drop nulls*, choose the columns,
and apply. The table shrinks to the complete rows, and the Python tab adds a
`dropna(...)` step.

**Step 3 — Read the code.** Switch to the **Python** tab. You see a short
pandas script: read the file, apply the same steps in order, and keep the
result in a DataFrame. Use the copy button or export it as a `.py` file.

## Why keep the code?

- **You can run it anywhere.** Drop the exported script into a notebook, a
  cron job, or a CI step.
- **You can review it.** Every visual step maps to one pandas call.
- **You can reuse it.** Save the pipeline as a `.catrecipe` file and apply it
  to the next month's file in one click.

## More in the box

- 25 operations, including pivot/unpivot, merge, regex masking, grouping,
  outlier detection, and sampling.
- A local **Dashboard** tab (Perspective) to pivot and chart the current data.
- Export to CSV, Excel XLSX, Parquet, JSON Records, and a SQL script.
- Optional PostgreSQL, Amazon S3, and Google BigQuery connectors.
- A CLI and a local MCP server that use the same engine.

## Try it

Download **v1.6.3** from the [releases page](https://github.com/lpardo303/Cat_flip/releases/tag/v1.6.3), or use a direct link:

- Linux AppImage: [CatFlip-1.6.3-x86_64.AppImage](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.3/CatFlip-1.6.3-x86_64.AppImage)
- Linux Flatpak: [CatFlip-1.6.3.flatpak](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.3/CatFlip-1.6.3.flatpak)
- Windows `.exe`: [CatFlip-1.6.3-x64.exe](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.3/CatFlip-1.6.3-x64.exe)

Or run it from source:

```bash
git clone https://github.com/lpardo303/Cat_flip.git
cd Cat_flip
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:5050`.

The project is MIT-licensed. If you try it, tell me which operations or export
formats you would add next.

## FAQ

**Is my data sent anywhere?** No. Data is processed on your machine and only
leaves when you export it or send it to an external destination you configure.
The app makes no network connections on start: fonts are bundled and the
GitHub version check only runs when you press **Check for updates** in the
footer. There is no telemetry and no account.

**How is this different from Power Query?** Power Query is Microsoft's engine
inside Excel and Power BI, and it writes M. Cat_flip is an independent desktop
app for Linux and Windows that writes Python with pandas. It does not integrate
with Excel or Power BI.

**How is this different from OpenRefine?** OpenRefine is strong at facets,
clustering, and reconciliation. Cat_flip focuses on a visual pipeline that
produces a pandas script and a reusable `.catrecipe`.

**Is it really free?** Yes. MIT license, no paid tier, no account. Donations
are optional and unlock nothing.
