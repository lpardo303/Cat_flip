"""Tests de los temas (Aurora y Solar) y sus rutas, libres para todos.

Dos propiedades que hay que defender:

1. **Sin gating**: `/themes` anuncia los temas y conectores siempre, y cada
   `/themes/<id>.css` responde para cualquier instalación (no hay licencia).
2. **El id nunca toca el filesystem**: `theme_css` valida contra el
   manifiesto antes de leer, así que una ruta hostil (`../LICENSE`) no
   encuentra fichero.
"""
import themes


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
    assert ids == ["aurora", "solar"]
    # El manifiesto público NUNCA filtra la ruta interna del fichero
    for t in data["themes"]:
        assert set(t) == {"id", "name", "mode"}


def test_themes_manifiesto_expone_mode_para_agrupar(client):
    """`mode` es lo que agrupa el selector de tema en el front."""
    data = client.get("/themes").get_json()
    assert [(t["id"], t["mode"]) for t in data["themes"]] == [
        ("aurora", "light"),
        ("solar", "light"),
    ]
    for t in data["themes"]:
        assert t["mode"] in {"light", "dark"}


def test_no_quedan_rutas_premium(client):
    assert client.get("/premium/status").status_code == 404
    assert client.get("/premium/themes/aurora.css").status_code == 404


# ── /themes/<id>.css ────────────────────────────────────────────────────
def test_css_sirve_el_tema_siempre(client):
    for theme_id in ("aurora", "solar"):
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
