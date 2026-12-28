# 🐈 Cat_flip

[English](README.md) | **Español**

> **Alternativa local a Power Query para Linux y Windows que te da el código Python.**

Cat_flip es una herramienta de escritorio gratuita y de código abierto (MIT)
para limpiar y transformar datos tabulares. Eliges las operaciones en una
interfaz visual y Cat_flip escribe por ti el código pandas mientras trabajas.
Todo se ejecuta en tu propia máquina.

<p align="center">
  <img src="docs/img/demo.gif" alt="Demostración de Cat_flip: cargar datos demo, limpiarlos y ver el código pandas generado" width="100%">
</p>

## ⬇️ Descarga

La versión más reciente está en la
[página de releases](https://github.com/lpardo303/Cat_flip/releases/latest).
Versión actual: **v1.6.2**.

| Sistema | Paquete | Archivo |
| --- | --- | --- |
| Linux | AppImage | [CatFlip-1.6.2-x86_64.AppImage](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.2/CatFlip-1.6.2-x86_64.AppImage) |
| Linux | Flatpak bundle | [CatFlip-1.6.2.flatpak](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.2/CatFlip-1.6.2.flatpak) |
| Windows | `.exe` portable | [CatFlip-1.6.2-x64.exe](https://github.com/lpardo303/Cat_flip/releases/download/v1.6.2/CatFlip-1.6.2-x64.exe) |

Cada paquete tiene su archivo de firma `.asc` y un `SHA256SUMS` en la misma
release. También puedes ejecutar Cat_flip desde el código fuente (ver abajo).

## ✨ Características

* 🚀 **25 operaciones ETL visuales.** Quitar espacios, quitar nulos, eliminar
  duplicados, cambiar tipo, filtrar, ordenar, agrupar, pivotar, anular
  dinamización, fusionar, enmascarar con regex, concatenar columnas, detectar
  outliers, muestrear y más. Definidas en `operations.py`.
* 🐍 **Código pandas en vivo.** La pestaña Python muestra el código pandas de
  tu pipeline mientras lo construyes. Cópialo o expórtalo como script `.py`.
* 💾 **Recetas reproducibles.** Guarda tu pipeline como `.catrecipe` y
  aplícalo a cualquier dataset con un clic. Una biblioteca local de recetas
  guarda tus recetas en tu máquina.
* 📊 **Dashboard local.** La pestaña Dashboard usa Perspective (incluido, sin
  CDN) para pivotar, filtrar y graficar el dataset actual. Se actualiza tras
  cada operación.
* 💻 **100 % local y 5 formatos de exportación.** Los datos quedan en la
  memoria de tu equipo. Exporta a CSV, Excel XLSX, Parquet, JSON Records o un
  script SQL. Una CLI opcional ejecuta recetas sin navegador.

## ⚡ Instalación rápida

### Desde un paquete (recomendado)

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

**Windows:** doble clic en `CatFlip-1.6.2-x64.exe`.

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

## 📚 Más información

* [Referencia técnica](docs/REFERENCIA_TECNICA.md) — catálogo completo de
  operaciones, conectores opcionales de PostgreSQL/S3/BigQuery, servidor MCP,
  tests, CI y arquitectura.
* [Guía de empaquetado](packaging/README.md) — cómo se construyen y verifican
  los paquetes.
* [Manual de usuario](manual_de_usuario.md) — uso paso a paso.
* [Changelog](CHANGELOG.md) — cambios por versión.
* [Contribuir](CONTRIBUTING.md) — cómo ayudar.

## ☕ Apoya el proyecto

Cat_flip es **gratuito y MIT**, sin nivel de pago ni telemetría. Si te ahorra
tiempo, puedes apoyar el desarrollo en [Ko-fi](https://ko-fi.com/lpardo303) o
[GitHub Sponsors](https://github.com/sponsors/lpardo303).

## 📄 Licencia

[MIT](LICENSE).
