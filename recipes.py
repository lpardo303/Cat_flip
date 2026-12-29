"""Biblioteca local de recetas guardadas y plantillas integradas de limpieza.

La biblioteca vive en un JSON local del usuario (por defecto
`~/.catflip/recipes.json`, configurable con `CATFLIP_RECIPES_PATH`) y nunca
sale del equipo. Guarda nombre, descripción, pasos estructurados
(`[{op, params}]`, misma forma que `.catflip.json`), fechas y una lista de
recientes que mezcla recetas guardadas y plantillas integradas. Una receta
guardada se puede renombrar, cambiar de descripción y actualizar sus pasos
sin cambiar su sitio en la lista de recientes.

Las escrituras son atómicas (temporal en el mismo directorio + os.replace)
y se serializan con un lock para que dos peticiones locales no pisen el
archivo. La lectura tolera un archivo ausente, corrupto o con entradas
inválidas: devuelve lo que se pueda usar en vez de romper la app.
"""
import datetime
import json
import os
import secrets
import tempfile
import threading
from pathlib import Path

import i18n

MAX_RECIPES = 200
MAX_NAME = 80
MAX_DESCRIPTION = 300
MAX_RECENT = 10

# Plantillas integradas: solo operaciones genéricas que funcionan sobre
# cualquier dataset (no fijan columnas por nombre). Los parámetros vacíos
# usan el comportamiento por defecto de cada handler (todas las columnas de
# texto en trim/clean_newlines; todas las columnas en duplicados/nulos).
BUILTIN_TEMPLATES = (
    {
        "id": "limpieza_basica",
        "name": "Limpieza básica",
        "description": (
            "Recorta espacios, unifica saltos de línea, elimina filas con "
            "nulos y quita duplicados."
        ),
        "steps": [
            {"op": "trim", "params": {}},
            {"op": "clean_newlines", "params": {}},
            {"op": "drop_nulls", "params": {}},
            {"op": "drop_duplicates", "params": {}},
        ],
    },
    {
        "id": "texto_limpio",
        "name": "Texto limpio",
        "description": (
            "Recorta espacios sobrantes y unifica saltos de línea en las "
            "columnas de texto."
        ),
        "steps": [
            {"op": "trim", "params": {}},
            {"op": "clean_newlines", "params": {}},
        ],
    },
    {
        "id": "sin_duplicados",
        "name": "Sin duplicados ni vacíos",
        "description": "Elimina filas con nulos y filas duplicadas.",
        "steps": [
            {"op": "drop_nulls", "params": {}},
            {"op": "drop_duplicates", "params": {}},
        ],
    },
    {
        "id": "solo_duplicados",
        "name": "Quitar duplicados",
        "description": "Deja una única copia de cada fila exactamente repetida.",
        "steps": [
            {"op": "drop_duplicates", "params": {}},
        ],
    },
)

_LOCK = threading.Lock()
_UNSET = object()


class RecipeError(ValueError):
    """Error de validación de la biblioteca (→ 400 en la API)."""


class RecipeNotFound(RecipeError):
    """Receta o plantilla inexistente (→ 404 en la API)."""


def store_path():
    """Ruta del JSON local de recetas (sobreescribible en tests)."""
    raw = os.environ.get("CATFLIP_RECIPES_PATH", "").strip()
    if raw:
        return Path(raw).expanduser()
    return Path.home() / ".catflip" / "recipes.json"


def _now_iso():
    return (
        datetime.datetime.now(datetime.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _clean_text(value, field, max_len, required=False):
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise RecipeError(f"El campo '{field}' debe ser texto.")
    value = value.strip()
    if required and not value:
        raise RecipeError(f"El campo '{field}' es obligatorio.")
    if len(value) > max_len:
        raise RecipeError(
            f"El campo '{field}' admite como máximo {max_len} caracteres."
        )
    if any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise RecipeError(f"El campo '{field}' contiene caracteres de control.")
    return value


def _clean_steps(steps):
    if not isinstance(steps, list) or not steps:
        raise RecipeError("La receta no contiene pasos válidos.")
    try:
        # Copia profunda y, a la vez, garantía de que todo es JSON puro.
        return json.loads(json.dumps(steps, ensure_ascii=False))
    except (TypeError, ValueError) as e:
        raise RecipeError(f"Los pasos de la receta no son serializables: {e}") from e


def _empty_store():
    return {"version": 1, "recipes": [], "recent": []}


def _load_store():
    """Lee el JSON local; ausente o corrupto ⇒ biblioteca vacía."""
    try:
        raw = store_path().read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return _empty_store()
    if not isinstance(data, dict):
        return _empty_store()

    recipes = []
    seen = set()
    raw_recipes = data.get("recipes")
    if isinstance(raw_recipes, list):
        for item in raw_recipes:
            if not isinstance(item, dict):
                continue
            rid = item.get("id")
            name = item.get("name")
            steps = item.get("steps")
            if (
                not isinstance(rid, str) or not rid
                or not isinstance(name, str) or not name.strip()
                or not isinstance(steps, list) or not steps
                or rid in seen
            ):
                continue
            seen.add(rid)
            recipes.append({
                "id": rid,
                "name": name,
                "description": item.get("description") if isinstance(item.get("description"), str) else "",
                "steps": steps,
                "created_at": item.get("created_at") if isinstance(item.get("created_at"), str) else "",
                "updated_at": item.get("updated_at") if isinstance(item.get("updated_at"), str) else "",
                "last_used_at": item.get("last_used_at") if isinstance(item.get("last_used_at"), str) else None,
            })

    recent = []
    raw_recent = data.get("recent")
    if isinstance(raw_recent, list):
        for entry in raw_recent:
            if not isinstance(entry, dict):
                continue
            kind = entry.get("kind")
            rid = entry.get("id")
            if kind not in ("saved", "template") or not isinstance(rid, str) or not rid:
                continue
            item = {"kind": kind, "id": rid}
            if item not in recent:
                recent.append(item)
    return {"version": 1, "recipes": recipes, "recent": recent[:MAX_RECENT]}


def _write_store(store):
    """Escritura atómica: temporal en el mismo directorio + os.replace."""
    path = store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(
        {
            "version": 1,
            "recipes": store.get("recipes", []),
            "recent": store.get("recent", []),
        },
        ensure_ascii=False,
        indent=2,
    )
    fd, tmp = tempfile.mkstemp(
        prefix=".recipes-", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _push_recent(store, kind, recipe_id):
    entry = {"kind": kind, "id": recipe_id}
    store["recent"] = [entry] + [
        e for e in store.get("recent", []) if e != entry
    ]
    del store["recent"][MAX_RECENT:]


def _template(template_id):
    for template in BUILTIN_TEMPLATES:
        if template["id"] == template_id:
            return template
    return None


def _public(item):
    """Copia pública con `kind` y sin exponer referencias internas."""

    out = dict(item)
    out["steps"] = json.loads(json.dumps(item["steps"], ensure_ascii=False))
    return out


def _public_template(template):
    """Plantilla integrada con nombre y descripción en el idioma activo."""
    out = _public({**template, "kind": "template"})
    out["name"] = i18n.tr(out["name"])
    out["description"] = i18n.tr(out["description"])
    return out


def library():
    """Devuelve guardadas, recientes (guardadas + plantillas) y plantillas."""
    with _LOCK:
        store = _load_store()
    saved = sorted(
        store["recipes"],
        key=lambda r: r.get("updated_at") or r.get("created_at") or "",
        reverse=True,
    )
    saved_by_id = {r["id"]: r for r in saved}
    templates = [_public_template(t) for t in BUILTIN_TEMPLATES]
    templates_by_id = {t["id"]: t for t in BUILTIN_TEMPLATES}

    recent = []
    for entry in store["recent"]:
        if entry["kind"] == "saved" and entry["id"] in saved_by_id:
            recent.append(_public({**saved_by_id[entry["id"]], "kind": "saved"}))
        elif entry["kind"] == "template" and entry["id"] in templates_by_id:
            recent.append(_public_template(templates_by_id[entry["id"]]))

    return {
        "recipes": [_public({**r, "kind": "saved"}) for r in saved],
        "recent": recent,
        "templates": templates,
    }


def save_recipe(name, description, steps):
    """Guarda una receta nueva con nombre, descripción y pasos validados."""
    clean_name = _clean_text(name, "nombre", MAX_NAME, required=True)
    clean_desc = _clean_text(description, "descripción", MAX_DESCRIPTION)
    clean_steps = _clean_steps(steps)

    with _LOCK:
        store = _load_store()
        if len(store["recipes"]) >= MAX_RECIPES:
            raise RecipeError(
                f"La biblioteca admite como máximo {MAX_RECIPES} recetas guardadas. "
                "Elimina alguna antes de guardar otra."
            )
        existing = {r["id"] for r in store["recipes"]}
        rid = secrets.token_hex(6)
        while rid in existing:
            rid = secrets.token_hex(6)
        now = _now_iso()
        item = {
            "id": rid,
            "name": clean_name,
            "description": clean_desc,
            "steps": clean_steps,
            "created_at": now,
            "updated_at": now,
            "last_used_at": None,
        }
        store["recipes"].append(item)
        _push_recent(store, "saved", rid)
        _write_store(store)
    return _public({**item, "kind": "saved"})


def update_recipe(recipe_id, name=_UNSET, description=_UNSET, steps=_UNSET):
    """Edita nombre, descripción y/o pasos de una receta guardada.

    Solo cambia los campos recibidos (los ausentes se conservan), actualiza
    `updated_at` y deja intactos `id`, `created_at`, `last_used_at` y el orden
    de `recent`: editar no promociona la receta como reciente.
    """
    if not isinstance(recipe_id, str) or not recipe_id:
        raise RecipeNotFound("Receta guardada no encontrada.")
    clean_name = (
        _UNSET if name is _UNSET
        else _clean_text(name, "nombre", MAX_NAME, required=True)
    )
    clean_desc = (
        _UNSET if description is _UNSET
        else _clean_text(description, "descripción", MAX_DESCRIPTION)
    )
    clean_steps = (
        _UNSET if steps is _UNSET else _clean_steps(steps)
    )
    if clean_name is _UNSET and clean_desc is _UNSET and clean_steps is _UNSET:
        raise RecipeError(
            "Nada que actualizar: envía nombre, descripción o pasos."
        )

    with _LOCK:
        store = _load_store()
        found = None
        for idx, item in enumerate(store["recipes"]):
            if item["id"] == recipe_id:
                updated = dict(item)
                if clean_name is not _UNSET:
                    updated["name"] = clean_name
                if clean_desc is not _UNSET:
                    updated["description"] = clean_desc
                if clean_steps is not _UNSET:
                    updated["steps"] = clean_steps
                updated["updated_at"] = _now_iso()
                store["recipes"][idx] = updated
                found = updated
                break
        if found is None:
            raise RecipeNotFound("Receta guardada no encontrada.")
        _write_store(store)
    return _public({**found, "kind": "saved"})


def delete_recipe(recipe_id):
    """Elimina una receta guardada por id (no afecta a plantillas)."""
    if not isinstance(recipe_id, str) or not recipe_id:
        raise RecipeNotFound("Receta guardada no encontrada.")
    with _LOCK:
        store = _load_store()
        before = len(store["recipes"])
        store["recipes"] = [r for r in store["recipes"] if r["id"] != recipe_id]
        if len(store["recipes"]) == before:
            raise RecipeNotFound("Receta guardada no encontrada.")
        store["recent"] = [
            e for e in store["recent"]
            if not (e["kind"] == "saved" and e["id"] == recipe_id)
        ]
        _write_store(store)
    return True


def use_recipe(kind, recipe_id):
    """Devuelve una receta lista para aplicar y la marca como reciente.

    `kind` es 'saved' (biblioteca local) o 'template' (plantilla integrada).
    """
    if kind not in ("saved", "template"):
        raise RecipeError("Tipo de receta desconocido (usa 'saved' o 'template').")
    if not isinstance(recipe_id, str) or not recipe_id:
        raise RecipeNotFound("Receta no encontrada.")

    with _LOCK:
        store = _load_store()
        if kind == "saved":
            found = None
            for idx, item in enumerate(store["recipes"]):
                if item["id"] == recipe_id:
                    found = {**item, "last_used_at": _now_iso()}
                    store["recipes"][idx] = found
                    break
            if found is None:
                raise RecipeNotFound("Receta guardada no encontrada.")
            _push_recent(store, "saved", recipe_id)
            _write_store(store)
            data = found
            name = data["name"]
            description = data.get("description", "")
        else:
            template = _template(recipe_id)
            if template is None:
                raise RecipeNotFound("Plantilla no encontrada.")
            _push_recent(store, "template", recipe_id)
            _write_store(store)
            data = template
            name = i18n.tr(template["name"])
            description = i18n.tr(template["description"])

    steps = json.loads(json.dumps(data["steps"], ensure_ascii=False))
    return {
        "kind": kind,
        "id": recipe_id,
        "name": name,
        "description": description,
        "steps": steps,
        "recipe": {"version": 1, "app": "catflip", "steps": steps},
    }
