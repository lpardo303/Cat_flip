"""Validación del modal trim (sin navegador).

Sin columnas marcadas el modal no debe enviar `columns: []` (sería un paso
no-op): avisa y no aplica. Se ejecuta el JS real con Node y un DOM mínimo.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MODALS_JS = ROOT / "static" / "js" / "modals.js"


def _run_node(script):
    node = shutil.which("node")
    if not node:
        pytest.skip("node no está instalado")
    return subprocess.run(
        [node, "-e", script, str(MODALS_JS)],
        capture_output=True, text=True, check=True,
    ).stdout.strip().splitlines()[-1]


def test_modal_trim_valida_que_haya_columnas():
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
vm.runInContext(src + '\nglobalThis.__trim = modalDefs.trim;', ctx);
const def = ctx.__trim;
console.log(JSON.stringify({
  vacio: def.validate({ columns: [] }),
  lleno: def.validate({ columns: ['Nombre'] }),
}));
"""
    res = json.loads(_run_node(script))
    assert res["vacio"] == "Marca al menos una columna."
    assert res["lleno"] is None
