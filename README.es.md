# 🐈 Cat_flip

[English](README.md) | **Español**

[![Ko-fi](https://img.shields.io/badge/Ko-fi-%23FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/lpardo303)
[![GitHub Sponsors](https://img.shields.io/badge/GitHub-Sponsors-f0f2f4?logo=githubsponsors&logoColor=black)](https://github.com/sponsors/lpardo303)

> **Alternativa local a Power Query para Linux y Windows que te da el código Python.**

Cat_flip es una herramienta de escritorio gratuita y de código abierto (MIT)
para limpiar y transformar datos tabulares. Eliges las operaciones en una
interfaz visual y Cat_flip escribe por ti el código pandas mientras trabajas.
Los datos se procesan en tu equipo. Solo salen si los exportas o los envías a
un destino externo que configures.

## ⬇️ Descarga

Versión actual: **v1.6.4** ([todas las releases](https://github.com/lpardo303/Cat_flip/releases/latest)).

| Sistema | Paquete | Archivo |
| --- | --- | --- |
| Linux | AppImage | [CatFlip-1.6.4-x86_64.AppImage](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.4/CatFlip-1.6.4-x86_64.AppImage) |
| Linux | Flatpak bundle | [CatFlip-1.6.4.flatpak](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.4/CatFlip-1.6.4.flatpak) |
| Windows | `.exe` portable | [CatFlip-1.6.4-x64.exe](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.4/CatFlip-1.6.4-x64.exe) |

Cada paquete tiene su archivo de firma `.asc` y un `SHA256SUMS` en la misma
release. También puedes ejecutar Cat_flip desde el código fuente (ver abajo).

<p align="center">
  <img src="docs/img/demo.gif" alt="Demostración de Cat_flip: cargar datos demo, limpiarlos y ver el código pandas generado" width="100%">
</p>

## ✨ Características

* 🚀 **25 operaciones ETL visuales:** quitar espacios, quitar nulos, duplicados, cambiar tipo, filtrar, ordenar, agrupar, pivotar, fusionar, regex mask y más.
* 🐍 **Código pandas en vivo:** la pestaña Python muestra el código pandas de tu pipeline. Cópialo o expórtalo como script `.py`.
* 💾 **Recetas reproducibles:** guarda el pipeline como `.catrecipe` y reutilízalo desde una biblioteca local de recetas.
* 📊 **Dashboard local:** pivota, filtra y grafica los datos actuales con Perspective incluido. Se refresca tras cada operación.
* 📤 **5 formatos de exportación:** CSV, Excel XLSX, Parquet, JSON Records y script SQL.
* 💻 **CLI y servidor MCP opcionales:** ejecuta recetas sin navegador o usa el mismo motor desde un host MCP.

## ⚡ Instalación rápida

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

**Windows:** doble clic en `CatFlip-1.6.4-x64.exe`.

La aplicación arranca un servidor local y abre `http://127.0.0.1:5050` en tu
navegador por defecto.

### Desde el código fuente

Necesitas Python 3.10+ y Git.

```bash
git clone https://github.com/lpardo303/Cat_flip.git
cd Cat_flip
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                    # luego abre http://127.0.0.1:5050
```

En Windows también puedes usar `launch.bat` o `.\launch.ps1`. En Linux puedes
usar `./launch.sh` (Bash/Zsh) o `./launch.fish`.

## 🔒 Privacidad y conexiones de red

* Cat_flip no tiene cuenta ni telemetría.
* El servidor local solo escucha en `127.0.0.1:5050`.
* Al arrancar, la app no hace ninguna conexión de red. Las fuentes van
  incluidas en el paquete y la comprobación de versión solo se lanza al pulsar
  **Buscar actualizaciones** en el pie.
* Las conexiones de red ocurren solo si tú las eliges: buscar o descargar una
  actualización, leer o enviar a PostgreSQL, S3 o BigQuery, o abrir un enlace
  externo.
* Los conectores demo (Snowflake, Webhook) son una simulación y no hacen
  peticiones de red.

Lista completa de conexiones: [Privacidad y conexiones de red](docs/REFERENCIA_TECNICA.md#-privacidad-y-conexiones-de-red).

## 📚 Más información

* [Referencia técnica](docs/REFERENCIA_TECNICA.md) — catálogo completo de
  operaciones, conectores opcionales de PostgreSQL/S3/BigQuery, servidor MCP,
  tests, CI, arquitectura y la lista completa de conexiones de red.
* [Guía de empaquetado](packaging/README.md) — cómo se construyen y verifican
  los paquetes.
* [Manual de usuario](manual_de_usuario.md) — uso paso a paso.
* [Changelog](CHANGELOG.md) — cambios por versión.
* [Contribuir](CONTRIBUTING.md) — cómo ayudar.

## ☕ Apoya el proyecto

Cat_flip es **gratuito y MIT**, sin nivel de pago. Si te ahorra tiempo, puedes
apoyar el desarrollo en [Ko-fi](https://ko-fi.com/lpardo303) o
[GitHub Sponsors](https://github.com/sponsors/lpardo303).

## 📄 Licencia

[MIT](LICENSE).
