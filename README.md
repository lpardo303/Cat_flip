# 🐈 Cat_flip

**English** | [Español](README.es.md)

> **Local Power Query alternative for Linux and Windows that gives you the Python code.**

Cat_flip is a free and open-source (MIT) desktop tool for cleaning and
transforming tabular data. You choose operations in a visual interface, and
Cat_flip writes the pandas code for you as you work. Everything runs on your
own machine.

<p align="center">
  <img src="docs/img/demo.gif" alt="Cat_flip demo: load sample data, clean it, and see the generated pandas code" width="100%">
</p>

## ⬇️ Download

Get the latest release from the
[Releases page](https://github.com/lpardo303/Cat_flip/releases/latest).
Current version: **v1.6.2**.

| System | Package | File |
| --- | --- | --- |
| Linux | AppImage | [CatFlip-1.6.2-x86_64.AppImage](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.2/CatFlip-1.6.2-x86_64.AppImage) |
| Linux | Flatpak bundle | [CatFlip-1.6.2.flatpak](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.2/CatFlip-1.6.2.flatpak) |
| Windows | Portable `.exe` | [CatFlip-1.6.2-x64.exe](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.2/CatFlip-1.6.2-x64.exe) |

Each package has a `.asc` signature file and a `SHA256SUMS` file in the same
release. You can also run Cat_flip from source (see below).

## ✨ Features

* 🚀 **25 visual ETL operations.** Trim, drop nulls, remove duplicates, change
  type, filter, sort, group, pivot, unpivot, merge, regex mask, concatenate
  columns, detect outliers, sample, and more. Defined in `operations.py`.
* 🐍 **Live pandas code.** The Python tab shows the pandas code for your
  pipeline as you build it. Copy the code or export it as a `.py` script.
* 💾 **Reproducible recipes.** Save your pipeline as a `.catrecipe` file and
  apply it to any dataset in one click. A local recipe library keeps your
  saved recipes on your machine.
* 📊 **Local dashboard.** The Dashboard tab uses Perspective (bundled, no CDN)
  to pivot, filter, and chart the current dataset. It updates after each
  operation.
* 💻 **100% local and 5 export formats.** Data stays in memory on your machine.
  Export to CSV, Excel XLSX, Parquet, JSON Records, or a SQL script.
  An optional CLI runs recipes without the browser.

## ⚡ Quick start

### From a package (recommended)

**Linux — AppImage:**

```bash
chmod +x CatFlip-1.6.2-x86_64.AppImage
./CatFlip-1.6.2-x86_64.AppImage
```

**Linux — Flatpak:**

```bash
flatpak install --user --bundle CatFlip-1.6.2.flatpak
flatpak run io.github.lpardo303.CatFlip
```

**Windows:** double-click `CatFlip-1.6.2-x64.exe`.

The app starts a local server and opens `http://127.0.0.1:5050` in your
default browser.

### From source

Needs Python 3.10+ and Git.

```bash
git clone https://github.com/lpardo303/Cat_flip.git
cd Cat_flip
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                    # then open http://127.0.0.1:5050
```

On Windows you can also use `launch.bat` or `.\launch.ps1`. On Linux you can
use `./launch.sh` (Bash/Zsh) or `./launch.fish`.

## 📚 More information

* [Technical reference (Spanish)](docs/REFERENCIA_TECNICA.md) — full operation
  catalogue, optional PostgreSQL/S3/BigQuery connectors, MCP server, tests,
  CI, and architecture.
* [Packaging guide (Spanish)](packaging/README.md) — how the packages are
  built and verified.
* [User manual (Spanish)](manual_de_usuario.md) — step-by-step usage.
* [Changelog](CHANGELOG.md) — changes per version.
* [Contributing](CONTRIBUTING.md) — how to help.

## ☕ Support

Cat_flip is **free and MIT**, with no paid tier and no telemetry. If it saves
you time, you can support development on [Ko-fi](https://ko-fi.com/lpardo303)
or [GitHub Sponsors](https://github.com/sponsors/lpardo303).

## 📄 License

[MIT](LICENSE).
