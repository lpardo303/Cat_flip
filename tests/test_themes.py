"""Tests de los temas (Aurora/Solar y sus variantes oscuras) y sus rutas.

Tres propiedades que hay que defender:

1. **Sin gating**: `/themes` anuncia los temas y conectores siempre, y cada
   `/themes/<id>.css` responde para cualquier instalación (no hay licencia).
2. **El id nunca toca el filesystem**: `theme_css` valida contra el
   manifiesto antes de leer, así que una ruta hostil (`../LICENSE`) no
   encuentra fichero.
3. **Las variantes oscuras son oscuras de verdad**: definen todos los
   tokens que define el bloque `[data-theme="dark"]` del núcleo (si
   faltase uno, heredarían superficies claras de `:root`) y declaran
   `color-scheme: dark`.
"""
import re
from pathlib import Path

import themes

CSS_DIR = Path(__file__).resolve().parent.parent / "themes" / "themes"
DARK_THEMES = ("aurora-dark", "solar-dark")


def _tokens_block(css, selector):
    """Nombres de custom properties definidos en el bloque `selector { … }`."""
    match = re.search(re.escape(selector) + r"\s*\{(.*?)\n\s*\}", css, re.S)
    assert match, f"no se encontró el bloque {selector}"
    return set(re.findall(r"(--[a-z0-9-]+)\s*:", match.group(1)))


def theme_css(client, theme_id):
    return client.get(f"/themes/{theme_id}.css")


# ── /themes ─────────────────────────────────────────────────────────────
def test_themes_expone_manifiesto_sin_licencia(client):
    resp = client.get("/themes")
    assert resp.status_code == 200
    data = resp.get_json()
    assert set(data) == {"themes", "connectors"}
    assert data["connectors"] == ["postgres", "s3", "bigquery"]
    ids = [t["id"] for t in data["themes"]]
    assert ids == ["aurora", "solar", "aurora-dark", "solar-dark"]
    # El manifiesto público NUNCA filtra la ruta interna del fichero
    for t in data["themes"]:
        assert set(t) == {"id", "name", "mode"}


def test_themes_manifiesto_expone_mode_para_agrupar(client):
    """`mode` es lo que agrupa el selector de tema en el front."""
    data = client.get("/themes").get_json()
    assert [(t["id"], t["mode"]) for t in data["themes"]] == [
        ("aurora", "light"),
        ("solar", "light"),
        ("aurora-dark", "dark"),
        ("solar-dark", "dark"),
    ]
    nombres = {t["id"]: t["name"] for t in data["themes"]}
    assert nombres["aurora-dark"] == "Aurora oscuro"
    assert nombres["solar-dark"] == "Solar oscuro"
    for t in data["themes"]:
        assert t["mode"] in {"light", "dark"}


def test_no_quedan_rutas_premium(client):
    assert client.get("/premium/status").status_code == 404
    assert client.get("/premium/themes/aurora.css").status_code == 404


# ── /themes/<id>.css ────────────────────────────────────────────────────
def test_css_sirve_el_tema_siempre(client):
    for theme_id in ("aurora", "solar", "aurora-dark", "solar-dark"):
        resp = theme_css(client, theme_id)
        assert resp.status_code == 200, theme_id
        assert resp.headers["Content-Type"].startswith("text/css")
        body = resp.get_data(as_text=True)
        assert f'[data-theme="{theme_id}"]' in body


def test_css_id_desconocido_responde_404(client):
    assert theme_css(client, "no-existe").status_code == 404


def test_css_id_con_traversal_no_encuentra_ficheros(client):
    """El id hostil no sale del manifiesto → 404, nunca Lee LICENSE."""
    resp = theme_css(client, "..%2F..%2FLICENSE")
    assert resp.status_code == 404


# ── Variantes oscuras: tokens completos y color-scheme ─────────────────
def test_variante_oscura_define_todos_los_tokens_del_modo_oscuro():
    core = (CSS_DIR.parent / ".." / "static" / "css" / "tokens.css").resolve()
    dark_core = _tokens_block(core.read_text(encoding="utf-8"), '[data-theme="dark"]')
    assert dark_core, "tokens.css no define el bloque oscuro del núcleo"
    for theme_id in DARK_THEMES:
        css = (CSS_DIR / f"{theme_id}.css").read_text(encoding="utf-8")
        faltan = dark_core - _tokens_block(css, f'[data-theme="{theme_id}"]')
        assert not faltan, f"{theme_id}.css no define: {sorted(faltan)}"


def test_variante_oscura_declara_color_scheme_dark():
    for theme_id in DARK_THEMES:
        css = (CSS_DIR / f"{theme_id}.css").read_text(encoding="utf-8")
        assert re.search(r"color-scheme:\s*dark", css), theme_id
        assert f'[data-theme="{theme_id}"] body' in css


def test_variantes_oscuras_tienen_superficies_propias():
    """La base oscura es una superficie oscura distinta de la clara."""
    def base_de(css, selector):
        match = re.search(re.escape(selector) + r"\s*\{(.*?)\n\s*\}", css, re.S)
        assert match, selector
        valor = re.search(r"--base:\s*(#[0-9a-fA-F]{6})", match.group(1))
        assert valor, selector
        return valor.group(1).lower()

    for claro, oscuro in (("aurora", "aurora-dark"), ("solar", "solar-dark")):
        c = (CSS_DIR / f"{claro}.css").read_text(encoding="utf-8")
        o = (CSS_DIR / f"{oscuro}.css").read_text(encoding="utf-8")
        assert base_de(c, f'[data-theme="{claro}"]') != base_de(o, f'[data-theme="{oscuro}"]')
        assert _tokens_block(c, f'[data-theme="{claro}"]') & _tokens_block(
            o, f'[data-theme="{oscuro}"]'
        ), f"{oscuro} no comparte tokens con {claro}"


# ── themes.theme_css / theme_manifest (unidad) ──────────────────────────
def test_theme_css_desconocido_devuelve_none():
    assert themes.theme_css("no-existe") is None
    assert themes.theme_css(None) is None
    assert themes.theme_css("../LICENSE") is None


def test_theme_manifest_no_expone_rutas():
    for entry in themes.theme_manifest():
        assert "file" not in entry


def test_theme_manifest_mode_valido():
    for entry in themes.theme_manifest():
        assert entry["mode"] in {"light", "dark"}
