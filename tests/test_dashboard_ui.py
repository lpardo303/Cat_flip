"""Tests de la espera del tamaño en el Dashboard (sin navegador).

`table.size()` de Perspective puede devolver 0 justo después de `replace()`
mientras el worker aplica el buffer nuevo; el estado del Dashboard no debe
quedarse con «0 filas». `waitDashboardSize` reintenta hasta que el tamaño
coincide con el total conocido. Se ejecuta el JS real con `node` y una tabla
falsa, sin red ni WASM.
"""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DASHBOARD_JS = ROOT / "static" / "js" / "dashboard.js"


def run_wait(expected, sizes):
    """Ejecuta `waitDashboardSize` del dashboard.js real con una tabla falsa."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node no está instalado")
    harness = r"""
const fs = require('fs');
const vm = require('vm');
const [jsPath, expectedJson, sizesJson] = process.argv.slice(1);
const src = fs.readFileSync(jsPath, 'utf8');
const ctx = { console, setTimeout, clearTimeout, document: { getElementById: () => null } };
vm.createContext(ctx);
vm.runInContext(src + '\nglobalThis.__waitDashboardSize = waitDashboardSize;', ctx);
const sizes = JSON.parse(sizesJson);
let calls = 0;
const table = { size: async () => sizes[Math.min(calls++, sizes.length - 1)] };
const expected = JSON.parse(expectedJson);
ctx.__waitDashboardSize(table, expected, 5, 1)
  .then((rows) => console.log(JSON.stringify({ rows, calls })));
"""
    out = subprocess.run(
        [node, "-e", harness, str(DASHBOARD_JS), str(expected).replace("None", "null"),
         str(sizes).replace("None", "null")],
        capture_output=True, text=True, check=True,
    )
    import json
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_espera_reintenta_hasta_que_el_tamano_coincide():
    res = run_wait(3, [0, 0, 3])
    assert res == {"rows": 3, "calls": 3}


def test_espera_no_se_queda_esperando_si_el_tamano_ya_coincide():
    res = run_wait(3, [3])
    assert res == {"rows": 3, "calls": 1}


def test_espera_devuelve_el_ultimo_valor_si_nunca_coincide():
    res = run_wait(3, [0])
    assert res == {"rows": 0, "calls": 5}


def test_espera_acepta_dataset_vacio():
    res = run_wait(0, [0])
    assert res == {"rows": 0, "calls": 1}


def test_espera_sin_total_conocido_devuelve_el_primer_valor():
    res = run_wait(None, [4])
    assert res == {"rows": 4, "calls": 1}


def test_espera_tabla_que_falla_devuelve_none():
    script = r"""
const fs = require('fs');
const vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const ctx = { console, setTimeout, clearTimeout, document: { getElementById: () => null } };
vm.createContext(ctx);
vm.runInContext(src + '\nglobalThis.__waitDashboardSize = waitDashboardSize;', ctx);
const table = { size: async () => { throw new Error('boom'); } };
ctx.__waitDashboardSize(table, 3, 2, 1).then((rows) => console.log(JSON.stringify(rows)));
"""
    node = shutil.which("node")
    if not node:
        pytest.skip("node no está instalado")
    out = subprocess.run(
        [node, "-e", script, str(DASHBOARD_JS)],
        capture_output=True, text=True, check=True,
    )
    assert out.stdout.strip().splitlines()[-1] == "null"
