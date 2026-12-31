# 🐈 Cat_flip

**English** | [Español](README.es.md)

[![Ko-fi](https://img.shields.io/badge/Ko-fi-%23FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/lpardo303)
[![GitHub Sponsors](https://img.shields.io/badge/GitHub-Sponsors-f0f2f4?logo=githubsponsors&logoColor=black)](https://github.com/sponsors/lpardo303)

> **Local Power Query alternative for Linux and Windows that gives you the Python code.**

Cat_flip is a free and open-source (MIT) desktop tool for cleaning and
transforming tabular data. You choose operations in a visual interface, and
Cat_flip writes the pandas code for you as you work. Your data is processed on
your machine. It leaves your computer only when you export or send it to an
external destination that you configure.

## ⬇️ Download

Current version: **v1.6.4** ([all releases](https://github.com/lpardo303/Cat_flip/releases/latest)).

| System | Package | File |
| --- | --- | --- |
| Linux | AppImage | [CatFlip-1.6.4-x86_64.AppImage](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.4/CatFlip-1.6.4-x86_64.AppImage) |
| Linux | Flatpak bundle | [CatFlip-1.6.4.flatpak](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.4/CatFlip-1.6.4.flatpak) |
| Windows | Portable `.exe` | [CatFlip-1.6.4-x64.exe](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.4/CatFlip-1.6.4-x64.exe) |

Each package has a `.asc` signature file and a `SHA256SUMS` file in the same
release. You can also run Cat_flip from source (see below).

<p align="center">
  <img src="docs/img/demo.gif" alt="Cat_flip demo: load sample data, clean it, and see the generated pandas code" width="100%">
</p>

## ✨ Features

* 🚀 **25 visual ETL operations:** trim, drop nulls, duplicates, change type, filter, sort, group, pivot, merge, regex mask, and more.
* 🐍 **Live pandas code:** the Python tab shows the pandas code for your pipeline. Copy it or export a `.py` script.
* 💾 **Reproducible recipes:** save a pipeline as a `.catrecipe` file and reuse it from a local recipe library.
* 📊 **Local Dashboard:** pivot, filter, and chart the current data with bundled Perspective. It refreshes after each operation.
* 📤 **5 export formats:** CSV, Excel XLSX, Parquet, JSON Records, and a SQL script.
* 💻 **Optional CLI and MCP server:** run recipes without the browser, or use the same engine from an MCP host.

## ⚡ Quick start

**Linux — AppImage:**

```bash
chmod +x CatFlip-1.6.4-x86_64.AppImage
./CatFlip-1.6.4-x86_64.AppImage
```

**Linux — Flatpak:**

```bash
flatpak install --user --bundle CatFlip-1.6.4.flatpak
flatpak run io.github.lpardo303.CatFlip
```

**Windows:** double-click `CatFlip-1.6.4-x64.exe`.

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

## 🔒 Privacy and network

* Cat_flip has no account and no telemetry.
* The local server listens only on `127.0.0.1:5050`.
* On start, the app makes no network connections. Fonts are bundled in the
  package, and the update check runs only when you click **Check for updates**
  in the footer.
* Network connections happen only when you choose them: check for updates or
  download an update, read from or send to PostgreSQL, S3, or BigQuery, or
  open an external link.
* Demo connectors (Snowflake, Webhook) are a simulation and make no network
  requests.

Full list of connections: [Privacy and network (Spanish)](docs/REFERENCIA_TECNICA.md#-privacidad-y-conexiones-de-red).

## 📚 More information

* [Technical reference (Spanish)](docs/REFERENCIA_TECNICA.md) — full operation
  catalogue, optional PostgreSQL/S3/BigQuery connectors, MCP server, tests,
  CI, architecture, and the full list of network connections.
* [Packaging guide (Spanish)](packaging/README.md) — how the packages are
  built and verified.
* [User manual (Spanish)](manual_de_usuario.md) — step-by-step usage.
* [Changelog](CHANGELOG.md) — changes per version.
* [Contributing](CONTRIBUTING.md) — how to help.

## ☕ Support

Cat_flip is **free and MIT**, with no paid tier. If it saves you time, you can
support development on [Ko-fi](https://ko-fi.com/lpardo303) or
[GitHub Sponsors](https://github.com/sponsors/lpardo303).

## 📄 License

[MIT](LICENSE).
