"""Cat_flip — i18n mínimo sin dependencias.

El español es el idioma fuente: el texto visible en español es la clave del
catálogo `static/i18n/en.json`. Si una clave falta en inglés, se devuelve el
texto español (nunca un hueco). El idioma de la petición se resuelve por
`?lang=`, cookie `catflip_lang`, cabecera `Accept-Language` y, si no hay
ninguno, español.

Las cadenas pueden llevar marcadores `{nombre}`; `tr()` los sustituye con
`str.format(**vars)`. Solo se formatea cuando se pasan variables, para no
romper textos con llaves literales (regex, código).
"""
from contextvars import ContextVar
import json
from pathlib import Path
import re

DEFAULT_LANG = "es"
SUPPORTED_LANGS = ("es", "en")
COOKIE_NAME = "catflip_lang"
COOKIE_MAX_AGE = 365 * 24 * 60 * 60  # 1 año

_CATALOG_PATH = Path(__file__).resolve().parent / "static" / "i18n" / "en.json"
_catalog_cache = None
_template_cache = None

# Idioma de la petición en curso. Fuera de una petición (tests directos,
# CLI) siempre es español.
_current_lang = ContextVar("catflip_lang", default=DEFAULT_LANG)

# Marcadores cuyo valor es un mensaje o etiqueta del backend, no un dato del
# usuario (nombres de columna, valores de celdas, rutas, etc.).
_TRANSLATABLE_CAPTURES = frozenset({"e", "msg", "label", "reason"})


def normalize_lang(value):
    """«es», «es-ES», «en-US»… → «es»/«en»; cualquier otra cosa → None."""
    if not isinstance(value, str):
        return None
    code = value.strip().lower().replace("_", "-").split("-", 1)[0]
    return code if code in SUPPORTED_LANGS else None


def parse_accept_language(header):
    """Primer idioma soportado de `Accept-Language`, respetando el orden por q."""
    if not header:
        return None
    candidates = []
    for index, part in enumerate(header.split(",")):
        bits = part.strip().split(";")
        tag = bits[0].strip()
        lang = normalize_lang(tag)
        if not lang:
            continue
        q = 1.0
        for param in bits[1:]:
            key, _, val = param.strip().partition("=")
            if key.strip().lower() == "q":
                try:
                    q = float(val.strip())
                except ValueError:
                    q = 0.0
        if q <= 0:
            continue
        candidates.append((-q, index, lang))
    if not candidates:
        return None
    candidates.sort()
    return candidates[0][2]


def resolve_lang(query=None, cookie=None, accept_language=None):
    """Prioridad: ?lang= válido → cookie válida → Accept-Language → español."""
    return (
        normalize_lang(query)
        or normalize_lang(cookie)
        or parse_accept_language(accept_language)
        or DEFAULT_LANG
    )


def lang_from_request(request):
    """Idioma de una petición Flask (mismo orden que `resolve_lang`)."""
    return resolve_lang(
        query=request.args.get("lang"),
        cookie=request.cookies.get(COOKIE_NAME),
        accept_language=request.headers.get("Accept-Language"),
    )


def load_catalog():
    """Catálogo inglés (dict español→inglés). Un fallo de lectura → catálogo vacío."""
    global _catalog_cache
    if _catalog_cache is not None:
        return _catalog_cache
    try:
        with open(_CATALOG_PATH, encoding="utf-8") as f:
            data = json.load(f)
        _catalog_cache = data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        _catalog_cache = {}
    return _catalog_cache


def reset_catalog_cache():
    """Invalida la caché (tests que cambian el catálogo en disco)."""
    global _catalog_cache, _template_cache
    _catalog_cache = None
    _template_cache = None


def _template_patterns():
    """Compila las claves del catálogo con marcadores `{nombre}` a regex.

    Las plantillas se ordenan de más literal a menos literal para que la
    coincidencia más específica gane. Cada `{nombre}` captura el valor.
    """
    global _template_cache
    if _template_cache is not None:
        return _template_cache
    compiled = []
    for key, value in load_catalog().items():
        names = re.findall(r"\{(\w+)\}", key)
        if not names:
            continue
        parts = re.split(r"\{\w+\}", key)
        regex = "(?s)^" + "(.+?)".join(re.escape(p) for p in parts) + "$"
        try:
            compiled.append((
                len(key.replace("{", "").replace("}", "")),
                re.compile(regex),
                names,
                value,
            ))
        except re.error:
            continue
    compiled.sort(key=lambda item: item[0], reverse=True)
    _template_cache = [(regex, names, value) for _, regex, names, value in compiled]
    return _template_cache


def translate_message(text, _depth=0):
    """Traduce un mensaje visible del backend con el catálogo.

    Primero busca la clave exacta; si no existe, prueba plantillas del
    catálogo con marcadores `{nombre}`. Solo se traducen los valores capturados
    que son mensajes o etiquetas del backend (`e`, `msg`, `label`, `reason`),
    hasta 2 niveles, para cubrir mensajes anidados como
    «El paso 2 (merge) falló: <error interno>». Los nombres de columna y los
    datos del usuario se dejan tal cual. Si nada casa, devuelve el texto
    original.
    """
    if not isinstance(text, str):
        return text
    lang = _current_lang.get()
    if lang != "en" or not text:
        return text
    catalog = load_catalog()
    if text in catalog:
        return catalog[text]
    for regex, names, value in _template_patterns():
        match = regex.match(text)
        if not match:
            continue
        values = {}
        for name, group in zip(names, match.groups()):
            if name not in values:
                if name in _TRANSLATABLE_CAPTURES and _depth < 2:
                    values[name] = translate_message(group, _depth + 1)
                else:
                    values[name] = group
        out = re.sub(
            r"\{(\w+)\}",
            lambda m: values.get(m.group(1), m.group(0)),
            value,
        )
        return out
    return text


def catalog_for(lang):
    """Catálogo que necesita el front para el idioma activo.

    En español no hace falta diccionario: el texto fuente ya está en español.
    """
    if normalize_lang(lang) == "en":
        return load_catalog()
    return {}


def current_lang():
    return _current_lang.get()


def set_lang(lang):
    return _current_lang.set(normalize_lang(lang) or DEFAULT_LANG)


def reset_lang():
    _current_lang.set(DEFAULT_LANG)


def tr(text, **vars):
    """Traduce `text` (clave en español) al idioma activo y aplica `{vars}`."""
    lang = _current_lang.get()
    template = load_catalog().get(text, text) if lang == "en" else text
    if vars:
        return template.format(**vars)
    return template
