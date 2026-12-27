"""Temas visuales de Cat_flip: Aurora/Solar y sus variantes oscuras.

Ya no hay licencia ni gating: `/themes` anuncia el manifiesto y
`/themes/<id>.css` sirve cada paleta siempre. `theme_css` valida el id
contra el manifiesto antes de leer, así que la ruta del fichero sale del
manifiesto y nunca del usuario (sin traversal).
"""
from pathlib import Path

_DIR = Path(__file__).resolve().parent

# `id` es el valor de `data-theme` que el front aplica al elegir el tema;
# `file` es relativo a este paquete; `mode` declara la familia (light/dark)
# para que el selector de tema agrupe en el servidor.
THEMES = [
    {"id": "aurora", "name": "Aurora", "mode": "light", "file": "themes/aurora.css"},
    {"id": "solar", "name": "Solar", "mode": "light", "file": "themes/solar.css"},
    {"id": "aurora-dark", "name": "Aurora oscuro", "mode": "dark", "file": "themes/aurora-dark.css"},
    {"id": "solar-dark", "name": "Solar oscuro", "mode": "dark", "file": "themes/solar-dark.css"},
]


def theme_manifest():
    """Lista pública de temas: nunca expone la ruta interna del fichero."""
    return [
        {"id": t["id"], "name": t["name"], "mode": t["mode"]}
        for t in THEMES
    ]


def theme_css(theme_id):
    """CSS del tema o None si el id no está en el manifiesto."""
    if not isinstance(theme_id, str):
        return None
    for t in THEMES:
        if t["id"] == theme_id:
            try:
                return (_DIR / t["file"]).read_text(encoding="utf-8")
            except OSError:
                return None
    return None
