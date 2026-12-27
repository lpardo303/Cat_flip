"""Tests de la biblioteca local de recetas y plantillas de limpieza.

Cubre la persistencia local (nombre, descripción, pasos, fechas), la lista
de recientes que mezcla recetas guardadas y plantillas, el uso de una
receta (aplicar de verdad sobre un dataset), el borrado, los límites y
validaciones, la tolerancia a un archivo corrupto y las plantillas
integradas de limpieza ejecutadas con el motor real.
"""
import io
import json
import os
import stat

import pytest

import app as app_module
import recipes

BASE_CSV = (
    "Nombre,Edad,Ciudad\n"
    "  Ana ,30,Madrid\n"
    "Luis,25,Barcelona\n"
    "Ana,30,Madrid\n"
    "Carla,35,\n"
)

RECIPE_TRIM = {
    "version": 1,
    "steps": [{"op": "trim", "params": {"columns": ["Nombre"]}}],
}


@pytest.fixture(autouse=True)
def biblioteca_tmp(tmp_path, monkeypatch):
    """Cada test usa su propio JSON local: nunca toca ~/.catflip."""
    ruta = tmp_path / "catflip" / "recipes.json"
    monkeypatch.setenv("CATFLIP_RECIPES_PATH", str(ruta))
    return ruta


def upload(client, csv_text=BASE_CSV, filename="data.csv"):
    resp = client.post(
        "/upload",
        data={"file": (io.BytesIO(csv_text.encode("utf-8")), filename)},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200, resp.get_json()
    return resp


def op(client, operation, params=None):
    resp = client.post(
        "/operation", json={"operation": operation, "params": params or {}}
    )
    assert resp.status_code == 200, resp.get_json()
    return resp


def get_library(client):
    resp = client.get("/recipes")
    assert resp.status_code == 200, resp.get_json()
    return resp.get_json()


def save_explicit(client, name="Receta", description="", steps=None):
    return client.post(
        "/recipes",
        json={
            "name": name,
            "description": description,
            "recipe": {
                "version": 1,
                "steps": steps or [{"op": "trim", "params": {}}],
            },
        },
    )


# ── Biblioteca inicial y plantillas ─────────────────────────────────────

def test_biblioteca_inicial_vacia_con_plantillas(client):
    data = get_library(client)
    assert data["success"] is True
    assert data["recipes"] == []
    assert data["recent"] == []
    assert len(data["templates"]) >= 3
    ids = {t["id"] for t in data["templates"]}
    assert {"limpieza_basica", "texto_limpio", "sin_duplicados"} <= ids
    for t in data["templates"]:
        assert t["kind"] == "template"
        assert t["name"] and t["description"]
        steps = app_module.validate_recipe({"version": 1, "steps": t["steps"]})
        assert steps == t["steps"]
    ops = {s["op"] for t in data["templates"] for s in t["steps"]}
    assert {"trim", "clean_newlines", "drop_nulls", "drop_duplicates"} <= ops


def test_todas_las_plantillas_ejecutan_en_preview(client):
    upload(client)
    for t in get_library(client)["templates"]:
        resp = client.post(
            "/recipe_preview",
            json={"version": 1, "steps": t["steps"]},
        )
        assert resp.status_code == 200, (t["id"], resp.get_json())
        body = resp.get_json()
        assert body["steps"] == len(t["steps"])
        assert body["output_shape"][0] <= 4


def test_plantilla_limpieza_basica_limpia_de_verdad(client):
    upload(client)
    use = client.post(
        "/recipes/use", json={"kind": "template", "id": "limpieza_basica"}
    )
    assert use.status_code == 200, use.get_json()
    recipe = use.get_json()["recipe"]
    assert recipe["version"] == 1 and recipe["app"] == "catflip"

    resp = client.post("/apply_recipe", json=recipe)
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()["data"]
    # trim espacios, quita fila con nulo (Carla) y duplicado exacto (Ana)
    assert data["shape"] == [2, 3]
    assert [row[0] for row in data["data"]] == ["Ana", "Luis"]


# ── Guardar receta actual ───────────────────────────────────────────────

def test_guardar_sin_datos_es_error(client):
    resp = client.post("/recipes", json={"name": "Vacía"})
    assert resp.status_code == 400
    assert "No hay datos cargados" in resp.get_json()["error"]


def test_guardar_sin_pasos_es_error(client):
    upload(client)
    resp = client.post("/recipes", json={"name": "Vacía"})
    assert resp.status_code == 400
    assert "No hay pasos" in resp.get_json()["error"]


def test_guardar_receta_actual_con_nombre_y_descripcion(client, biblioteca_tmp):
    upload(client)
    op(client, "trim", {"columns": ["Nombre"]})
    op(client, "change_case", {"column": "Nombre", "case": "upper"})

    resp = client.post(
        "/recipes",
        json={"name": "Mi limpieza", "description": "Recorta y pone mayúsculas"},
    )
    assert resp.status_code == 201, resp.get_json()
    saved = resp.get_json()["recipe"]
    assert saved["name"] == "Mi limpieza"
    assert saved["description"] == "Recorta y pone mayúsculas"
    assert saved["kind"] == "saved"
    assert [s["op"] for s in saved["steps"]] == ["trim", "change_case"]
    assert saved["steps"][0]["params"] == {"columns": ["Nombre"]}
    assert saved["created_at"] and saved["updated_at"]
    assert saved["last_used_at"] is None

    data = get_library(client)
    assert len(data["recipes"]) == 1
    assert data["recipes"][0]["id"] == saved["id"]
    assert data["recent"][0]["id"] == saved["id"]
    assert data["recent"][0]["kind"] == "saved"

    # Archivo local real: JSON válido, sin temporales y con permisos privados
    assert biblioteca_tmp.is_file()
    raw = json.loads(biblioteca_tmp.read_text(encoding="utf-8"))
    assert raw["version"] == 1
    assert raw["recipes"][0]["name"] == "Mi limpieza"
    assert [p.name for p in biblioteca_tmp.parent.iterdir()] == ["recipes.json"]
    if os.name == "posix":
        assert stat.S_IMODE(biblioteca_tmp.stat().st_mode) == 0o600


def test_guardar_receta_explicita_sin_datos(client):
    resp = save_explicit(client, name="Solo texto", description="Trim", steps=[
        {"op": "change_case", "params": {"column": "Nombre", "case": "lower"}},
    ])
    assert resp.status_code == 201, resp.get_json()
    saved = resp.get_json()["recipe"]
    assert saved["steps"] == [
        {"op": "change_case", "params": {"column": "Nombre", "case": "lower"}}
    ]


@pytest.mark.parametrize("payload,fragmento", [
    ({"name": None}, "nombre"),
    ({"name": "   "}, "nombre"),
    ({"name": 123}, "nombre"),
    ({"name": "x" * 81}, "80"),
    ({"name": "ok", "description": ["no"]}, "descripción"),
    ({"name": "ok", "description": "x" * 301}, "300"),
    ({"name": "a\x00b"}, "control"),
    ({"name": "ok", "recipe": {"version": 2, "steps": [{"op": "trim", "params": {}}]}}, "Versión"),
    ({"name": "ok", "recipe": {"version": 1, "steps": []}}, "pasos"),
    ({"name": "ok", "recipe": {"version": 1, "steps": [{"op": "fantasma", "params": {}}]}}, "desconocida"),
    ({"name": "ok", "recipe": {"version": 1, "steps": [{"op": "trim", "params": ["x"]}]}}, "params"),
])
def test_guardar_valida_nombre_descripcion_y_receta(client, payload, fragmento):
    upload(client)
    op(client, "trim", {"columns": ["Nombre"]})
    body = {
        "name": "Válida",
        "description": "",
        "recipe": {"version": 1, "steps": [{"op": "trim", "params": {}}]},
    }
    body.update(payload)
    resp = client.post("/recipes", json=body)
    assert resp.status_code == 400, resp.get_json()
    assert fragmento in resp.get_json()["error"]
    assert get_library(client)["recipes"] == []


def test_guardar_valida_tipos_de_metadatos_sin_receta(client):
    upload(client)
    op(client, "trim", {"columns": ["Nombre"]})
    for payload, frag in [
        ({"name": "   "}, "nombre"),
        ({"name": "ok", "description": 5}, "descripción"),
        ({"name": 4}, "nombre"),
    ]:
        resp = client.post("/recipes", json=payload)
        assert resp.status_code == 400, resp.get_json()
        assert frag in resp.get_json()["error"]


# ── Recientes, usar y borrar ────────────────────────────────────────────

def test_usar_guardada_devuelve_receta_y_actualiza_reciente(client):
    saved = save_explicit(
        client,
        name="Mayúsculas",
        description="Trim y mayúsculas",
        steps=[
            {"op": "trim", "params": {"columns": ["Nombre"]}},
            {"op": "change_case", "params": {"column": "Nombre", "case": "upper"}},
        ],
    ).get_json()["recipe"]

    resp = client.post("/recipes/use", json={"kind": "saved", "id": saved["id"]})
    assert resp.status_code == 200, resp.get_json()
    body = resp.get_json()
    assert body["success"] is True
    assert body["kind"] == "saved"
    assert body["name"] == "Mayúsculas"
    assert body["description"] == "Trim y mayúsculas"
    assert body["recipe"]["version"] == 1
    assert body["recipe"]["app"] == "catflip"
    assert body["recipe"]["steps"] == saved["steps"]

    # last_used_at quedó guardado y recent apunta a la guardada
    data = get_library(client)
    assert data["recipes"][0]["last_used_at"] is not None
    assert data["recent"][0] == {
        **data["recent"][0], "kind": "saved", "id": saved["id"]
    }

    # El recipe devuelto se aplica de verdad sobre el dataset
    upload(client)
    applied = client.post("/apply_recipe", json=body["recipe"])
    assert applied.status_code == 200, applied.get_json()
    rows = applied.get_json()["data"]["data"]
    assert rows[0][0] == "ANA"
    assert rows[1][0] == "LUIS"


def test_recientes_mezclan_guardadas_y_plantillas_sin_duplicados(client):
    a = save_explicit(client, name="A", steps=[{"op": "trim", "params": {}}]).get_json()["recipe"]
    b = save_explicit(client, name="B", steps=[{"op": "drop_duplicates", "params": {}}]).get_json()["recipe"]
    assert [r["name"] for r in get_library(client)["recent"]] == ["B", "A"]

    resp = client.post(
        "/recipes/use", json={"kind": "template", "id": "texto_limpio"}
    )
    assert resp.status_code == 200
    recent = get_library(client)["recent"]
    assert [r["kind"] for r in recent] == ["template", "saved", "saved"]
    assert recent[0]["id"] == "texto_limpio"

    # Volver a usar A la sube al frente sin duplicarla
    assert client.post("/recipes/use", json={"kind": "saved", "id": a["id"]}).status_code == 200
    recent = get_library(client)["recent"]
    assert [r["id"] for r in recent] == [a["id"], "texto_limpio", b["id"]]
    assert len({(r["kind"], r["id"]) for r in recent}) == len(recent)


def test_recientes_respetan_tope(client, monkeypatch):
    monkeypatch.setattr(recipes, "MAX_RECENT", 2)
    ids = []
    for i in range(4):
        ids.append(save_explicit(client, name=f"R{i}").get_json()["recipe"]["id"])
    recent = get_library(client)["recent"]
    assert [r["id"] for r in recent] == [ids[3], ids[2]]


def test_eliminar_guardada_actualiza_lista_y_recientes(client):
    a = save_explicit(client, name="Eliminar").get_json()["recipe"]
    b = save_explicit(client, name="Queda").get_json()["recipe"]
    resp = client.delete(f"/recipes/{a['id']}")
    assert resp.status_code == 200, resp.get_json()
    body = resp.get_json()
    assert body["deleted"] == a["id"]
    assert [r["id"] for r in body["recipes"]] == [b["id"]]
    assert all(r["id"] != a["id"] for r in body["recent"])

    again = client.delete(f"/recipes/{a['id']}")
    assert again.status_code == 404
    assert "no encontrada" in again.get_json()["error"]

    missing = client.delete("/recipes/no-existe")
    assert missing.status_code == 404


def test_usar_receta_inexistente_o_tipo_invalido(client):
    resp = client.post("/recipes/use", json={"kind": "saved", "id": "no-existe"})
    assert resp.status_code == 404
    assert "guardada no encontrada" in resp.get_json()["error"]

    resp = client.post("/recipes/use", json={"kind": "template", "id": "no-existe"})
    assert resp.status_code == 404
    assert "Plantilla no encontrada" in resp.get_json()["error"]

    resp = client.post("/recipes/use", json={"kind": "otra", "id": "x"})
    assert resp.status_code == 400
    assert "Tipo de receta desconocido" in resp.get_json()["error"]

    resp = client.post("/recipes/use", json={"kind": "template", "id": ""})
    assert resp.status_code == 404
    assert "no encontrada" in resp.get_json()["error"]


# ── Editar guardada: nombre, descripción y pasos con el pipeline actual ─

def test_editar_nombre_y_descripcion_conserva_resto_y_orden_recientes(client, biblioteca_tmp):
    a = save_explicit(
        client, name="Original", description="Vieja",
        steps=[{"op": "trim", "params": {"columns": ["Nombre"]}}],
    ).get_json()["recipe"]
    b = save_explicit(
        client, name="Otra", description="",
        steps=[{"op": "drop_duplicates", "params": {}}],
    ).get_json()["recipe"]
    assert client.post(
        "/recipes/use", json={"kind": "template", "id": "texto_limpio"}
    ).status_code == 200
    before = get_library(client)
    assert [r["id"] for r in before["recent"]] == ["texto_limpio", b["id"], a["id"]]

    resp = client.put(
        f"/recipes/{a['id']}",
        json={"name": "  Nueva  ", "description": "Nueva desc"},
    )
    assert resp.status_code == 200, resp.get_json()
    body = resp.get_json()
    edited = body["recipe"]
    assert body["success"] is True
    assert edited["id"] == a["id"]
    assert edited["kind"] == "saved"
    assert edited["name"] == "Nueva"
    assert edited["description"] == "Nueva desc"
    assert edited["steps"] == a["steps"]
    assert edited["created_at"] == a["created_at"]
    assert edited["updated_at"] >= a["updated_at"]
    assert edited["last_used_at"] is None
    # Editar no reordena ni duplica recientes
    assert [r["id"] for r in body["recent"]] == ["texto_limpio", b["id"], a["id"]]
    assert [r["name"] for r in body["recent"]] == ["Texto limpio", "Otra", "Nueva"]
    assert len(body["recipes"]) == 2

    # Persistido en el JSON local
    data = get_library(client)
    assert [r["id"] for r in data["recent"]] == ["texto_limpio", b["id"], a["id"]]
    assert {r["id"]: r["name"] for r in data["recipes"]} == {
        a["id"]: "Nueva", b["id"]: "Otra",
    }
    raw = json.loads(biblioteca_tmp.read_text(encoding="utf-8"))
    assert {r["id"]: r["description"] for r in raw["recipes"]}[a["id"]] == "Nueva desc"
    assert raw["recent"] == [
        {"kind": "template", "id": "texto_limpio"},
        {"kind": "saved", "id": b["id"]},
        {"kind": "saved", "id": a["id"]},
    ]
    assert [p.name for p in biblioteca_tmp.parent.iterdir()] == ["recipes.json"]


def test_editar_solo_un_campo_conserva_los_demas(client):
    saved = save_explicit(
        client, name="Base", description="Desc original",
        steps=[{"op": "trim", "params": {}}],
    ).get_json()["recipe"]
    resp = client.put(f"/recipes/{saved['id']}", json={"description": ""})
    assert resp.status_code == 200, resp.get_json()
    edited = resp.get_json()["recipe"]
    assert edited["name"] == "Base"
    assert edited["description"] == ""
    assert edited["steps"] == saved["steps"]

    resp = client.put(f"/recipes/{saved['id']}", json={"name": "Renombrada"})
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()["recipe"]["description"] == ""


def test_editar_pasos_con_pipeline_actual(client):
    a = save_explicit(
        client, name="A", steps=[{"op": "trim", "params": {}}]
    ).get_json()["recipe"]
    b = save_explicit(
        client, name="B", steps=[{"op": "drop_nulls", "params": {}}]
    ).get_json()["recipe"]
    assert [r["id"] for r in get_library(client)["recent"]] == [b["id"], a["id"]]

    # Sin datos cargados no se puede copiar el pipeline
    resp = client.put(f"/recipes/{a['id']}", json={"use_pipeline": True})
    assert resp.status_code == 400
    assert "No hay datos cargados" in resp.get_json()["error"]

    upload(client)
    # Con datos pero sin pasos aplicados tampoco
    resp = client.put(f"/recipes/{a['id']}", json={"use_pipeline": True})
    assert resp.status_code == 400
    assert "No hay pasos" in resp.get_json()["error"]

    op(client, "trim", {"columns": ["Nombre"]})
    op(client, "change_case", {"column": "Nombre", "case": "upper"})
    resp = client.put(
        f"/recipes/{a['id']}",
        json={"name": "A editada", "description": "Con mayúsculas", "use_pipeline": True},
    )
    assert resp.status_code == 200, resp.get_json()
    body = resp.get_json()
    edited = body["recipe"]
    assert edited["name"] == "A editada"
    assert edited["description"] == "Con mayúsculas"
    assert [s["op"] for s in edited["steps"]] == ["trim", "change_case"]
    assert edited["steps"][0]["params"] == {"columns": ["Nombre"]}
    assert edited["steps"] == [
        {"op": "trim", "params": {"columns": ["Nombre"]}},
        {"op": "change_case", "params": {"column": "Nombre", "case": "upper"}},
    ]
    assert edited["created_at"] == a["created_at"]
    assert edited["updated_at"] >= a["updated_at"]
    # El orden de recientes se mantiene: la editada sigue detrás de B
    assert [r["id"] for r in body["recent"]] == [b["id"], a["id"]]
    assert [r["id"] for r in body["recent"]] == [r["id"] for r in get_library(client)["recent"]]

    # Se puede aplicar de verdad con los pasos nuevos
    applied = client.post("/apply_recipe", json={
        "version": 1, "app": "catflip", "steps": edited["steps"],
    })
    assert applied.status_code == 200, applied.get_json()
    assert applied.get_json()["data"]["data"][0][0] == "ANA"


def test_editar_pasos_con_recipe_explicita(client):
    saved = save_explicit(
        client, name="Trim", steps=[{"op": "trim", "params": {}}]
    ).get_json()["recipe"]
    resp = client.put(f"/recipes/{saved['id']}", json={
        "recipe": {"version": 1, "steps": [
            {"op": "drop_duplicates", "params": {}},
        ]},
    })
    assert resp.status_code == 200, resp.get_json()
    edited = resp.get_json()["recipe"]
    assert edited["steps"] == [{"op": "drop_duplicates", "params": {}}]
    assert edited["name"] == "Trim"


def test_editar_valida_campos_payload_y_errores(client):
    upload(client)
    op(client, "trim", {"columns": ["Nombre"]})
    saved = save_explicit(client, name="Válida", description="ok").get_json()["recipe"]
    url = f"/recipes/{saved['id']}"

    casos = [
        ({}, "Nada que actualizar"),
        ({"name": "   "}, "nombre"),
        ({"name": 7}, "nombre"),
        ({"name": "x" * 81}, "80"),
        ({"description": ["no"]}, "descripción"),
        ({"description": "x" * 301}, "300"),
        ({"recipe": {"version": 2, "steps": [{"op": "trim", "params": {}}]}}, "Versión"),
        ({"recipe": {"version": 1, "steps": []}}, "pasos"),
        ({"recipe": {"version": 1, "steps": [{"op": "fantasma", "params": {}}]}}, "desconocida"),
        ({"use_pipeline": "sí"}, "use_pipeline"),
        ({
            "use_pipeline": True,
            "recipe": {"version": 1, "steps": [{"op": "trim", "params": {}}]},
        }, "no ambos"),
    ]
    for payload, fragmento in casos:
        resp = client.put(url, json=payload)
        assert resp.status_code == 400, (payload, resp.get_json())
        assert fragmento in resp.get_json()["error"], (payload, resp.get_json())

    # Nada de eso cambió la receta
    data = get_library(client)
    assert data["recipes"][0]["name"] == "Válida"
    assert data["recipes"][0]["description"] == "ok"

    missing = client.put("/recipes/no-existe", json={"name": "X"})
    assert missing.status_code == 404
    assert "no encontrada" in missing.get_json()["error"]

    bad_json = client.put(url, data="[]", content_type="application/json")
    assert bad_json.status_code == 400


def test_editar_unidades_de_validacion(monkeypatch):
    with pytest.raises(recipes.RecipeNotFound, match="no encontrada"):
        recipes.update_recipe("", name="X")
    with pytest.raises(recipes.RecipeError, match="Nada que actualizar"):
        recipes.update_recipe("id-x")
    with pytest.raises(recipes.RecipeError, match="serializables"):
        recipes.update_recipe(
            "id-x", steps=[{"op": "trim", "params": {"objeto": object()}}]
        )


# ── Robustez del almacén local ──────────────────────────────────────────

def test_archivo_corrupto_no_rompe_y_se_repara(client, biblioteca_tmp):
    biblioteca_tmp.parent.mkdir(parents=True, exist_ok=True)
    biblioteca_tmp.write_text("{roto", encoding="utf-8")

    data = get_library(client)
    assert data["recipes"] == []
    assert data["recent"] == []
    assert data["templates"]

    resp = save_explicit(client, name="Nueva")
    assert resp.status_code == 201, resp.get_json()
    assert len(get_library(client)["recipes"]) == 1
    assert json.loads(biblioteca_tmp.read_text(encoding="utf-8"))["recipes"][0]["name"] == "Nueva"


def test_entradas_invalidas_del_json_se_ignoran(client, biblioteca_tmp):
    biblioteca_tmp.parent.mkdir(parents=True, exist_ok=True)
    biblioteca_tmp.write_text(json.dumps({
        "version": 1,
        "recipes": [
            "no-objeto",
            {"id": "", "name": "x", "steps": [{"op": "trim", "params": {}}]},
            {"id": "ok", "name": "  ", "steps": [{"op": "trim", "params": {}}]},
            {"id": "ok2", "name": "Sin pasos", "steps": []},
            {"id": "bien", "name": "Bien", "description": 7,
             "steps": [{"op": "trim", "params": {}}]},
            {"id": "bien", "name": "Duplicada", "steps": [{"op": "trim", "params": {}}]},
        ],
        "recent": [
            "x",
            {"kind": "saved", "id": "bien"},
            {"kind": "saved", "id": "bien"},
            {"kind": "template", "id": "limpieza_basica"},
            {"kind": "template", "id": "no-existe"},
            {"kind": "otra", "id": "bien"},
        ],
    }), encoding="utf-8")

    data = get_library(client)
    assert [r["id"] for r in data["recipes"]] == ["bien"]
    assert data["recipes"][0]["description"] == ""
    assert [(r["kind"], r["id"]) for r in data["recent"]] == [
        ("saved", "bien"),
        ("template", "limpieza_basica"),
    ]


def test_json_no_objeto_o_lista_tampoco_rompe(client, biblioteca_tmp):
    biblioteca_tmp.parent.mkdir(parents=True, exist_ok=True)
    biblioteca_tmp.write_text("[]", encoding="utf-8")
    assert get_library(client)["recipes"] == []


def test_limite_de_recetas_guardadas(client, monkeypatch):
    monkeypatch.setattr(recipes, "MAX_RECIPES", 2)
    assert save_explicit(client, name="Uno").status_code == 201
    assert save_explicit(client, name="Dos").status_code == 201
    resp = save_explicit(client, name="Tres")
    assert resp.status_code == 400
    assert "máximo 2" in resp.get_json()["error"]
    assert len(get_library(client)["recipes"]) == 2


def test_unidades_de_validacion_de_pasos_y_ruta_por_defecto(monkeypatch, tmp_path):
    with pytest.raises(recipes.RecipeError, match="pasos válidos"):
        recipes.save_recipe("x", "", [])
    with pytest.raises(recipes.RecipeError, match="serializables"):
        recipes.save_recipe(
            "x", "", [{"op": "trim", "params": {"objeto": object()}}]
        )
    monkeypatch.delenv("CATFLIP_RECIPES_PATH", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert recipes.store_path() == tmp_path / ".catflip" / "recipes.json"
