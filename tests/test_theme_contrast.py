"""Contraste WCAG AA de los tokens de todas las paletas (núcleo y extra).

El gate axe comprueba el contraste de lo que se pinta en sus 19 superficies,
pero no de combinaciones que hoy no aparecen en pantalla. Esta prueba lee
los tokens del núcleo (`:root` y `[data-theme="dark"]` en
`static/css/tokens.css`) y de las cuatro paletas extra
(`themes/themes/<id>.css`, con los heredados de `:root`), resuelve `var()`,
`color-mix(in srgb, …)` y el alfa de `rgba()` compuesto sobre cada
superficie, y exige **AA de texto normal (≥4.5:1)** en:

- texto (`--text-primary`, `--text-secondary`, `--text-muted`,
  `--accent-text`) sobre todas las superficies;
- semánticos (`--teal-500`, `--orange`, `--green`, `--red`, `--yellow`)
  sobre todas las superficies y sobre su propio tinte (`--teal-bg`,
  `--orange-bg`, `--red-bg`);
- `--accent-contrast` sobre `--accent` y `--accent-text` sobre
  `--accent-subtle` compuesto sobre cada superficie.

Así un cambio de color futuro que rompa el AA falla aquí aunque no pase por
el navegador. Si se añade otra paleta extra al manifiesto, la prueba de
cobertura obliga a incluirla.
"""
import re
from pathlib import Path

import pytest

import themes

ROOT = Path(__file__).resolve().parent.parent
TOKENS_CSS = ROOT / "static" / "css" / "tokens.css"
THEME_DIR = ROOT / "themes" / "themes"

# Paletas del núcleo (clara y oscura) definidas en tokens.css.
CORE_THEME_IDS = ("light", "dark")

# Las cuatro paletas extra del selector (claras y oscuras).
EXTRA_THEME_IDS = ("aurora", "solar", "aurora-dark", "solar-dark")

# Todas las paletas que la prueba revisa.
THEME_IDS = CORE_THEME_IDS + EXTRA_THEME_IDS

# Superficies opacas de fondo de texto (se resuelven por paleta).
SURFACES = (
    "--base",
    "--base2",
    "--surface",
    "--surface-elevated",
    "--surface2",
    "--bg-input",
    "--bg-panel",
)

# Texto general que debe leerse sobre cualquier superficie.
TEXT_TOKENS = (
    "--text-primary",
    "--text-secondary",
    "--text-muted",
    "--accent-text",
)

# Colores semánticos usados como texto (badges, avisos, celdas).
SEMANTIC_TOKENS = (
    "--teal-500",
    "--orange",
    "--green",
    "--red",
    "--yellow",
)

# Semántico sobre el tinte de su propio aviso/celda.
SEMANTIC_ON_TINT = (
    ("--teal-500", "--teal-bg"),
    ("--orange", "--orange-bg"),
    ("--red", "--red-bg"),
)

AA_TEXT = 4.5  # WCAG 2.1 AA, texto normal


# ── Lectura de CSS ─────────────────────────────────────────────────────
def _block(css, selector):
    """Contenido del bloque `selector { … }` (tolera indentación)."""
    match = re.search(re.escape(selector) + r"\s*\{(.*?)\n\s*\}", css, re.S)
    assert match, f"no se encontró el bloque {selector}"
    return match.group(1)


def _tokens(css, selector):
    """Custom properties `--x: valor;` del bloque."""
    return {
        name: value.strip()
        for name, value in re.findall(
            r"(--[a-z0-9-]+)\s*:\s*([^;]+);", _block(css, selector)
        )
    }


def _env(theme_id):
    """Tokens vigentes: :root + bloque del tema encima.

    El núcleo claro es `:root`; el núcleo oscuro es `:root` con el bloque
    `[data-theme="dark"]` de tokens.css encima; cada paleta extra es `:root`
    con su bloque en themes/themes/<id>.css encima.
    """
    tokens_css = TOKENS_CSS.read_text(encoding="utf-8")
    env = _tokens(tokens_css, ':root, [data-theme="light"]')
    if theme_id == "light":
        return env
    if theme_id == "dark":
        env.update(_tokens(tokens_css, '[data-theme="dark"]'))
        return env
    css = (THEME_DIR / f"{theme_id}.css").read_text(encoding="utf-8")
    env.update(_tokens(css, f'[data-theme="{theme_id}"]'))
    return env


# ── Resolución de colores ──────────────────────────────────────────────
def _expand(value, env):
    """Sustituye `var(--x)` (con o sin fallback) hasta quedarse en un color."""
    value = value.strip()
    for _ in range(12):
        if "var(" not in value:
            return value
        nuevo = re.sub(
            r"var\((--[a-z0-9-]+)(?:,\s*([^)]+))?\)",
            lambda m: env[m.group(1)] if m.group(1) in env else (m.group(2) or ""),
            value,
        )
        assert nuevo != value, f"var() sin resolver: {value}"
        value = nuevo.strip()
    raise AssertionError(f"demasiadas indirecciones var(): {value}")


def _color(value, env):
    """Valor CSS → (r, g, b) en 0-255 (ignora el alfa, ver `_alpha`)."""
    value = _expand(value, env)
    mix = re.match(
        r"color-mix\(in srgb,\s*(.+?)\s+([\d.]+)%,\s*(.+)\)$", value
    )
    if mix:
        a = _color(mix.group(1), env)
        b = _color(mix.group(3), env)
        p = float(mix.group(2)) / 100
        return tuple(a[i] * p + b[i] * (1 - p) for i in range(3))
    hex6 = re.match(r"#([0-9a-fA-F]{6})$", value)
    if hex6:
        n = int(hex6.group(1), 16)
        return ((n >> 16) & 255, (n >> 8) & 255, n & 255)
    hex3 = re.match(r"#([0-9a-fA-F]{3})$", value)
    if hex3:
        return tuple(int(c * 2, 16) for c in hex3.group(1))
    rgb = re.match(r"rgba?\(([^)]+)\)", value)
    if rgb:
        parts = [p.strip() for p in rgb.group(1).split(",")]
        return tuple(float(p) for p in parts[:3])
    raise AssertionError(f"color no soportado por la prueba: {value!r}")


def _alpha(value, env):
    """Alfa de un `rgba()` (1.0 si el color es opaco)."""
    value = _expand(value, env)
    match = re.match(
        r"rgba\(\s*[\d.]+\s*,\s*[\d.]+\s*,\s*[\d.]+\s*,\s*([\d.]+)\)", value
    )
    return float(match.group(1)) if match else 1.0


def _over(fg, bg, alpha):
    """Compone `fg` con alfa `alpha` sobre la superficie opaca `bg`."""
    return tuple(fg[i] * alpha + bg[i] * (1 - alpha) for i in range(3))


def _luminance(rgb):
    """Luminancia relativa WCAG 2.1."""
    def canal(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * canal(rgb[0]) + 0.7152 * canal(rgb[1]) + 0.0722 * canal(rgb[2])


def _contrast(a, b):
    """Ratio de contraste WCAG 2.1 (1:1 a 21:1)."""
    la, lb = _luminance(a), _luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _surfaces(env):
    """Superficies opacas + el vidrio (`--surface-glass`) compuesto."""
    salida = {s: _color(env[s], env) for s in SURFACES}
    base = salida["--base"]
    base2 = salida["--base2"]
    glass = env["--surface-glass"]
    fg, a = _color(glass, env), _alpha(glass, env)
    salida["--surface-glass/base"] = _over(fg, base, a)
    salida["--surface-glass/base2"] = _over(fg, base2, a)
    return salida


# ── La prueba de contraste ─────────────────────────────────────────────
def _fallos(pares):
    """Lista legible de pares que no llegan a AA (con su ratio)."""
    return [
        f"{fg} sobre {bg}: {ratio:.2f}:1 (< {AA_TEXT}:1)"
        for fg, bg, ratio in pares
        if ratio < AA_TEXT
    ]


def _revisar(theme_id, pares):
    fallos = _fallos(pares)
    assert not fallos, (
        f"{theme_id} rompe WCAG AA (texto normal):\n  " + "\n  ".join(fallos)
    )


@pytest.fixture(scope="module")
def entornos():
    return {t: _env(t) for t in THEME_IDS}


def test_cubre_todas_las_paletas_extra_del_manifiesto():
    """Si se añade una paleta extra, debe entrar en EXTRA_THEME_IDS."""
    assert [t["id"] for t in themes.THEMES] == list(EXTRA_THEME_IDS)
    assert THEME_IDS == CORE_THEME_IDS + EXTRA_THEME_IDS


def test_contraste_wcag_del_ayudante():
    """Sanidad del cálculo: blanco/negro 21:1 y el gris AA de referencia."""
    assert round(_contrast((255, 255, 255), (0, 0, 0)), 1) == 21.0
    assert _contrast((255, 255, 255), (255, 255, 255)) == pytest.approx(1.0)
    # #767676 sobre blanco es el gris mínimo AA (≈4.54:1).
    assert _contrast((118, 118, 118), (255, 255, 255)) == pytest.approx(4.54, abs=0.02)


@pytest.mark.parametrize("theme_id", THEME_IDS)
def test_texto_legible_sobre_todas_las_superficies(theme_id, entornos):
    env = entornos[theme_id]
    sup = _surfaces(env)
    pares = [
        (fn, sname, _contrast(_color(env[fn], env), bg))
        for fn in TEXT_TOKENS
        for sname, bg in sup.items()
    ]
    _revisar(theme_id, pares)


@pytest.mark.parametrize("theme_id", THEME_IDS)
def test_semanticos_legibles_sobre_todas_las_superficies(theme_id, entornos):
    env = entornos[theme_id]
    sup = _surfaces(env)
    pares = [
        (fn, sname, _contrast(_color(env[fn], env), bg))
        for fn in SEMANTIC_TOKENS
        for sname, bg in sup.items()
    ]
    _revisar(theme_id, pares)


@pytest.mark.parametrize("theme_id", THEME_IDS)
def test_semanticos_legibles_sobre_su_propio_tinte(theme_id, entornos):
    env = entornos[theme_id]
    sup = _surfaces(env)
    pares = []
    for fn, tint in SEMANTIC_ON_TINT:
        fg = _color(env[fn], env)
        tinte = _color(env[tint], env)
        a = _alpha(env[tint], env)
        for sname, bg in sup.items():
            compuesto = _over(tinte, bg, a)
            pares.append((fn, f"{tint} sobre {sname}", _contrast(fg, compuesto)))
    _revisar(theme_id, pares)


@pytest.mark.parametrize("theme_id", THEME_IDS)
def test_acento_con_contraste_aa(theme_id, entornos):
    env = entornos[theme_id]
    sup = _surfaces(env)
    pares = [
        (
            "--accent-contrast",
            "--accent",
            _contrast(_color(env["--accent-contrast"], env), _color(env["--accent"], env)),
        )
    ]
    fg = _color(env["--accent-text"], env)
    sutil = _color(env["--accent-subtle"], env)
    a = _alpha(env["--accent-subtle"], env)
    for sname, bg in sup.items():
        pares.append(
            (
                "--accent-text",
                f"--accent-subtle sobre {sname}",
                _contrast(fg, _over(sutil, bg, a)),
            )
        )
    _revisar(theme_id, pares)
