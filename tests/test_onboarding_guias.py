"""Botón de datos de ejemplo y recetas guiadas de inicio.

La guía vive en la interfaz (modals.js) y reutiliza el motor real de recetas.
El test ejecuta el JS con Node para leer las recetas y luego las aplica de
verdad contra el dataset demo de empleados mediante /recipe_preview y
/apply_recipe.
"""
import io
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "index.html"
MODALS_JS = ROOT / "static" / "js" / "modals.js"
APP_JS = ROOT / "static" / "js" / "api.js"


def _run_node(script):
    node = shutil.which("node")
    if not node:
        pytest.skip("node no está instalado")
    return subprocess.run(
        [node, "-e", script, str(MODALS_JS)],
        capture_output=True, text=True, check=True,
    ).stdout.strip().splitlines()[-1]


def _guided_data():
    script = r"""
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const ctx = {
  window: { CATFLIP_LANG: 'es' },
  t: (s) => s,
  icon: () => '',
  document: { getElementById: () => null },
};
vm.createContext(ctx);
vm.runInContext(
  src + '\nglobalThis.__out = {' +
  ' demo: DEMO_DATASETS[1],' +
  ' recipes: GUIDED_RECIPES,' +
  ' api: {' +
  '   start: typeof startGuidedDemo,' +
  '   run: typeof runGuidedRecipe,' +
  '   dismiss: typeof dismissGuide,' +
  '   update: typeof updateGuideForDataset' +
  ' }' +
  '};',
  ctx
);
console.log(JSON.stringify(ctx.__out));
"""
    return json.loads(_run_node(script))


def test_plantilla_muestra_boton_de_ejemplo_y_guia():
    html = TEMPLATE.read_text(encoding="utf-8")
    assert 'id="btn-guided-demo"' in html
    assert "startGuidedDemo()" in html
    assert 'id="guide-panel"' in html
    for i in range(3):
        assert f"runGuidedRecipe({i})" in html
    assert "Limpieza exprés" in html
    assert "Columna calculada" in html
    assert "Resumen por departamento" in html
    assert "api.js" in APP_JS.name or APP_JS.is_file()


def test_js_de_guia_expone_funciones_y_tres_recetas():
    data = _guided_data()
    assert data["api"] == {
        "start": "function",
        "run": "function",
        "dismiss": "function",
        "update": "function",
    }
    assert len(data["recipes"]) == 3
    assert [r["id"] for r in data["recipes"]] == ["limpieza", "columna", "grupo"]
    for r in data["recipes"]:
        assert r["recipe"]["version"] == 1
        assert r["recipe"]["steps"]


def test_las_tres_guias_se_ejecutan_sobre_el_demo_de_empleados(client):
    data = _guided_data()
    demo = data["demo"]
    assert demo["file"] == "empleados.csv"

    for g in data["recipes"]:
        resp = client.post(
            "/upload",
            data={"file": (io.BytesIO(demo["csv"].encode("utf-8")), demo["file"])},
            content_type="multipart/form-data",
        )
        assert resp.status_code == 200, resp.get_json()

        recipe = g["recipe"]
        preview = client.post("/recipe_preview", json=recipe)
        assert preview.status_code == 200, (g["id"], preview.get_json())
        body = preview.get_json()
        assert body["steps"] == len(recipe["steps"])

        applied = client.post("/apply_recipe", json=recipe)
        assert applied.status_code == 200, (g["id"], applied.get_json())
        out = applied.get_json()
        assert out["applied"] == len(recipe["steps"])
        result = out["data"]
        assert result["shape"][0] <= 25
        if g["id"] == "limpieza":
            assert result["shape"][0] < 25
        elif g["id"] == "columna":
            assert "Salario_anual" in result["columns"]
        elif g["id"] == "grupo":
            assert result["shape"][0] == 5
            assert result["columns"] == ["Departamento", "Salario"]


def test_handle_upload_actualiza_el_panel_de_guia():
    fuente = APP_JS.read_text(encoding="utf-8")
    assert "updateGuideForDataset(name)" in fuente
    assert "return true;" in fuente
