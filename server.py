#!/usr/bin/env python3
"""Servidor MCP (stdio, JSON-RPC 2.0) para crear mapas de Slendytubbies 3 v0.3.6a.

Uso:
    python3 server.py

No usa dependencias externas. Habla el protocolo MCP por stdin/stdout y no
imprime nada más en stdout (los diagnósticos van a stderr), para no romper el
transporte.
"""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path
from typing import Any

try:
    import st3map as S
    import catalog_data as C
    import texture_catalog as T
except ImportError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import st3map as S  # type: ignore
    import catalog_data as C  # type: ignore
    import texture_catalog as T  # type: ignore

SERVER_NAME = "st3-map-creator"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"

# ---------------------------------------------------------------------------
# Definición de herramientas
# ---------------------------------------------------------------------------


def _schema(properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": required or [],
        "additionalProperties": True,
    }


TOOLS: list[dict[str, Any]] = [
    {
        "name": "get_map_format",
        "description": (
            "Devuelve el esquema completo del formato de mapas personalizados de "
            "Slendytubbies 3 v0.3.6a: cabecera, tipos de objeto, settings, límites "
            "y valores válidos. Úsalo antes de crear un mapa."
        ),
        "inputSchema": _schema({}),
    },
    {
        "name": "list_catalog",
        "description": (
            "Lista los valores verificados: cielos, suelos, primitivas, tipos "
            "especiales, monstruos, jefes, paletas y props conocidos."
        ),
        "inputSchema": _schema({
            "category": {
                "type": "string",
                "description": "Opcional: skies, grounds, shapes, monsters, bosses, palettes, props o all.",
            }
        }),
    },
    {
        "name": "list_textures",
        "description": (
            "Lista texturas naturales verificadas del cliente 0.3.6a para usar "
            "en tex=<nombre>. Antes de construir, consulta esta herramienta y "
            "prefiere texturas de madera, piedra, ladrillo, teja, metal, tela, "
            "arena, tierra, agua y vegetación en lugar de colores planos. "
            "Devuelve nombre, categoría, tamaño y color medio."
        ),
        "inputSchema": _schema({
            "query": {
                "type": "string",
                "description": "Texto a buscar en el nombre o la nota (ej. wood, stone, roof).",
            },
            "category": {
                "type": "string",
                "description": "Opcional: suelo, piedra, ladrillo, madera, tejado, metal, tela, cristal, agua, nieve, vegetacion, muro, hormigon.",
            },
            "limit": {
                "type": "integer",
                "description": "Máximo de resultados (1-500, por defecto 80).",
            },
            "recommended": {
                "type": "boolean",
                "description": "Si es true, devuelve atajos de materiales por uso (muro_piedra, suelo_madera, tejado...).",
            },
        }),
    },
    {
        "name": "create_map",
        "description": (
            "Crea un mapa completo a partir de una especificación JSON y lo guarda "
            "como .txt en User_Data/Custom Maps. Acepta structures (castle, wall, "
            "tower, flag, box, cylinder, sphere) y objects. Valida antes de guardar."
        ),
        "inputSchema": _schema({
            "spec": {
                "type": "object",
                "description": "Especificación del mapa (name, author, sky, ground, structures, objects, ...).",
            }
        }, ["spec"]),
    },
    {
        "name": "create_castle",
        "description": (
            "Atajo de un solo comando: crea un castillo exterior (sin interior), "
            "colorido, con muros, torres, puerta, keep central, spawns y decoración. "
            "Lo valida y lo instala en Custom Maps."
        ),
        "inputSchema": _schema({
            "name": {"type": "string", "description": "Nombre del mapa (máx. 40)."},
            "author": {"type": "string", "description": "Autor (máx. 40)."},
            "palette": {
                "type": "string",
                "description": "rainbow, candy, royal, forest, pastel o lista de colores hex.",
            },
            "size": {"type": "number", "description": "Lado del patio amurallado (por defecto 36)."},
            "center": {
                "type": "array",
                "items": {"type": "number"},
                "description": "[x, z] del centro del castillo.",
            },
            "sky": {"type": "string", "description": "day, dusk, night o dark."},
            "ground": {"type": "string", "description": "grass, grass2, sand o snow."},
            "monsters": {"type": "array", "items": {"type": "string"}},
            "boss": {"type": "string"},
            "filename": {"type": "string", "description": "Nombre de archivo .txt."},
            "out_dir": {"type": "string", "description": "Carpeta de destino (por defecto Custom Maps)."},
            "overwrite": {"type": "boolean", "description": "Sobrescribir si existe."},
            "sign_text": {"type": "string", "description": "Texto del cartel."},
        }),
    },
    {
        "name": "create_grove_street",
        "description": (
            "Atajo de un solo comando: crea una recreación libre de Grove Street "
            "(GTA San Andreas) con cul-de-sac, casas de CJ/Ryder/Sweet/OG Loc, "
            "cancha de baloncesto, overpass, tienda 24/7, coches y vegetación. "
            "La valida y la instala en Custom Maps. Opcionalmente renderiza un PNG."
        ),
        "inputSchema": _schema({
            "name": {"type": "string", "description": "Nombre del mapa (máx. 40)."},
            "author": {"type": "string", "description": "Autor (máx. 40)."},
            "sky": {"type": "string", "description": "day, dusk, night o dark."},
            "ground": {"type": "string", "description": "grass, grass2, sand o snow."},
            "center": {
                "type": "array", "items": {"type": "number"},
                "description": "[x, z] del centro del barrio.",
            },
            "monsters": {"type": "array", "items": {"type": "string"}},
            "boss": {"type": "string"},
            "filename": {"type": "string", "description": "Nombre de archivo .txt."},
            "out_dir": {"type": "string", "description": "Carpeta de destino (por defecto Custom Maps)."},
            "overwrite": {"type": "boolean", "description": "Sobrescribir si existe."},
            "render": {"type": "boolean", "description": "Generar también un PNG de verificación."},
            "view": {"type": "string", "description": "iso o top para el render."},
            "png": {"type": "string", "description": "Ruta del PNG de verificación."},
        }),
    },
    {
        "name": "create_epstein_island",
        "description": (
            "Atajo de un solo comando: crea una recreación libre de la isla "
            "de Epstein (Little St. James, Caribe) con el templo de rayas "
            "azules y blancas, su terraza con laberinto, la residencia "
            "principal, piscina, cabañas, muelle, yate, helipuerto, pista de "
            "tenis, playas y palmeras. La valida y la instala en Custom Maps. "
            "Opcionalmente renderiza un PNG."
        ),
        "inputSchema": _schema({
            "name": {"type": "string", "description": "Nombre del mapa (máx. 40)."},
            "author": {"type": "string", "description": "Autor (máx. 40)."},
            "sky": {"type": "string", "description": "day, dusk, night o dark."},
            "center": {
                "type": "array", "items": {"type": "number"},
                "description": "[x, z] del centro de la isla.",
            },
            "monsters": {"type": "array", "items": {"type": "string"}},
            "boss": {"type": "string"},
            "filename": {"type": "string", "description": "Nombre de archivo .txt."},
            "out_dir": {"type": "string", "description": "Carpeta de destino (por defecto Custom Maps)."},
            "overwrite": {"type": "boolean", "description": "Sobrescribir si existe."},
            "render": {"type": "boolean", "description": "Generar también un PNG de verificación."},
            "view": {"type": "string", "description": "iso o top para el render."},
            "png": {"type": "string", "description": "Ruta del PNG de verificación."},
        }),
    },
    {
        "name": "create_faro_village",
        "description": (
            "Atajo de un solo comando: crea 'Caleta del Faro', un pueblo "
            "costero de demostración construido con texturas naturales "
            "(piedra, ladrillo, madera, teja, metal, arena, tierra, agua y "
            "vegetación). Es el ejemplo de referencia del estilo: evita "
            "bloques de colores planos. La valida y la instala en Custom Maps."
        ),
        "inputSchema": _schema({
            "name": {"type": "string", "description": "Nombre del mapa (máx. 40)."},
            "author": {"type": "string", "description": "Autor (máx. 40)."},
            "sky": {"type": "string", "description": "day, dusk, night o dark."},
            "center": {
                "type": "array", "items": {"type": "number"},
                "description": "[x, z] del centro del pueblo.",
            },
            "monsters": {"type": "array", "items": {"type": "string"}},
            "boss": {"type": "string"},
            "filename": {"type": "string", "description": "Nombre de archivo .txt."},
            "out_dir": {"type": "string", "description": "Carpeta de destino (por defecto Custom Maps)."},
            "overwrite": {"type": "boolean", "description": "Sobrescribir si existe."},
            "render": {"type": "boolean", "description": "Generar también un PNG de verificación."},
            "view": {"type": "string", "description": "iso o top para el render."},
            "png": {"type": "string", "description": "Ruta del PNG de verificación."},
        }),
    },
    {
        "name": "render_map",
        "description": (
            "Renderiza un mapa instalado o una especificación a PNG (y opcionalmente "
            "ANSI) usando el visor local sin dependencias. Devuelve la ruta del PNG, "
            "el bbox, los textos y el número de objetos para inspección visual."
        ),
        "inputSchema": _schema({
            "file": {"type": "string", "description": "Nombre o ruta del mapa .txt."},
            "spec": {"type": "object", "description": "Especificación en lugar de un archivo."},
            "directory": {"type": "string", "description": "Carpeta alternativa de mapas."},
            "view": {"type": "string", "description": "iso (por defecto) o top."},
            "width": {"type": "integer"},
            "height": {"type": "integer"},
            "zoom": {"type": "number"},
            "center": {"type": "array", "items": {"type": "number"}, "description": "[x, z]"},
            "grid": {"type": "boolean"},
            "labels": {"type": "boolean"},
            "png": {"type": "string"},
            "ansi": {"type": "boolean", "description": "Incluir también una vista ANSI en el resultado."},
            "cols": {"type": "integer"},
            "rows": {"type": "integer"},
        }),
    },
    {
        "name": "validate_map",
        "description": (
            "Valida un mapa ya existente (por archivo) o una especificación. "
            "Devuelve errores, advertencias, estadísticas y un resumen."
        ),
        "inputSchema": _schema({
            "file": {"type": "string", "description": "Nombre o ruta del mapa .txt."},
            "spec": {"type": "object", "description": "Especificación a validar en lugar de un archivo."},
            "strict": {"type": "boolean", "description": "Tratar valores desconocidos como errores."},
        }),
    },
    {
        "name": "read_map",
        "description": "Lee y parsea un mapa .txt, y devuelve su contenido estructurado y un resumen.",
        "inputSchema": _schema({
            "file": {"type": "string", "description": "Nombre o ruta del mapa .txt."},
            "include_objects": {"type": "boolean", "description": "Incluir la lista completa de objetos."},
        }, ["file"]),
    },
    {
        "name": "list_maps",
        "description": "Lista los mapas personalizados instalados en la carpeta Custom Maps.",
        "inputSchema": _schema({
            "directory": {"type": "string", "description": "Carpeta alternativa (opcional)."}
        }),
    },
    {
        "name": "preview_map",
        "description": "Genera una vista ASCII cenital de un mapa (archivo o especificación).",
        "inputSchema": _schema({
            "file": {"type": "string"},
            "spec": {"type": "object"},
            "width": {"type": "integer"},
            "height": {"type": "integer"},
        }),
    },
    {
        "name": "append_objects",
        "description": (
            "Añade objetos o estructuras a un mapa existente y lo vuelve a guardar, "
            "validando el resultado."
        ),
        "inputSchema": _schema({
            "file": {"type": "string", "description": "Nombre o ruta del mapa .txt."},
            "objects": {"type": "array", "items": {"type": "object"}},
            "structures": {"type": "array", "items": {"type": "object"}},
            "overwrite": {"type": "boolean"},
        }, ["file"]),
    },
    {
        "name": "delete_map",
        "description": "Elimina un mapa personalizado de la carpeta Custom Maps.",
        "inputSchema": _schema({
            "file": {"type": "string", "description": "Nombre o ruta del mapa .txt."},
        }, ["file"]),
    },
]

# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------


def resolve_map_path(name_or_path: str, directory: str | None = None) -> Path:
    raw = str(name_or_path)
    p = Path(raw).expanduser()
    if p.exists():
        return p
    base = Path(directory) if directory else S.default_maps_dir()
    if not raw.lower().endswith(".txt"):
        raw += ".txt"
    return base / raw


def _text(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        return {"type": "text", "text": value}
    return {"type": "text", "text": json.dumps(value, indent=2, ensure_ascii=False)}


def _ok(value: Any) -> dict[str, Any]:
    return {"content": [_text(value)], "isError": False}


def _err(message: str) -> dict[str, Any]:
    return {"content": [_text({"ok": False, "error": message})], "isError": True}


def map_summary(mapa: S.ST3Map) -> dict[str, Any]:
    stats = mapa.stats()
    return {
        "name": mapa.name,
        "author": mapa.author,
        "modes": mapa.modes,
        "sky": mapa.sky,
        "fog": mapa.fog,
        "ground": mapa.ground,
        "monsters": mapa.monsters,
        "boss": mapa.boss,
        "ambience": mapa.ambience,
        "vehicles": mapa.vehicles,
        "object_count": len(mapa.objects),
        "stats": stats,
    }


def map_to_json(mapa: S.ST3Map, include_objects: bool = True) -> dict[str, Any]:
    data = map_summary(mapa)
    if include_objects:
        data["objects"] = [
            {
                "type": o.type,
                "pos": o.pos,
                "rot": o.rot,
                "scale": o.scale,
                "settings": o.settings,
            }
            for o in mapa.objects
        ]
    return data


# ---------------------------------------------------------------------------
# Implementación de herramientas
# ---------------------------------------------------------------------------


def tool_get_map_format(_args: dict[str, Any]) -> dict[str, Any]:
    fmt = {
        "version": C.VERSION,
        "file": "texto UTF-8, extensión .txt, en User_Data/Custom Maps",
        "limits": {
            "max_objects": S.MAX_OBJECTS,
            "max_name": S.MAX_NAME,
            "max_author": S.MAX_AUTHOR,
            "max_prop_path": S.MAX_PROP,
            "max_text": S.MAX_TEXT,
            "max_font": S.MAX_FONT,
        },
        "header": {
            "order": [
                "# Slendytubbies 3 custom map",
                "name=<texto>",
                "author=<texto>",
                "modes=<lista o all>",
                "sky=<day|dusk|night|dark>",
                "fog=<r>,<g>,<b>,<densidad>",
                "ground=<none|grass|grass2|sand|snow>,<tamaño>,<tile>",
                "monster=<id>",
                "monsters=<lista>",
                "boss=<id>",
                "ambience=<texto o none>",
                "vehicles=<yes|no>",
                "# objects: type | position | rotation | scale | settings",
            ],
            "notes": [
                "El parser también acepta 'ST3MAP 1' al inicio.",
                "position es el centro del objeto; y=0 es el suelo.",
                "rotation son ángulos Euler en grados.",
                "scale para block es el tamaño completo; para cylinder el diámetro X/Z y altura/2 en Y.",
                "Los floats se serializan con formato 0.### e InvariantCulture.",
            ],
        },
        "object_line": "obj|<tipo>|<x,y,z>|<rx,ry,rz>|<sx,sy,sz>|<settings>",
        "types": {
            "shapes": C.SHAPES,
            "specials": C.SPECIALS,
            "extras": C.EXTRAS,
            "props": "prop:<Categoría>/<Nombre>",
        },
        "settings": {
            "shapes": "tex=<url-escaped>;col=<RRGGBB>;tile=<float>",
            "text": "text=<url-escaped>;font=<url-escaped>;col=<RRGGBB>",
            "light": "col=<RRGGBB>;range=<float>;int=<float>",
            "others": "sin settings; la línea termina en |",
        },
        "style": {
            "rule": "Texturas naturales primero. Usa tex=<nombre> en paredes, suelos, tejados, rocas, madera, metal, arena y vegetación.",
            "avoid": "No uses col= como color plano para superficies grandes; produce el efecto 'plastilina'.",
            "allowed_col": "Tintes suaves sobre textura, luces, textos, adornos pequeños o materiales sin textura disponible.",
            "texture_tool": "list_textures (categorías: " + ", ".join(T.categories()) + ")",
            "recommended": "list_textures con recommended=true devuelve atajos por uso.",
        },
        "valid": {
            "skies": C.SKIES,
            "grounds": C.GROUNDS,
            "monsters": C.MONSTERS,
            "bosses": C.BOSSES,
            "modes": C.MODES,
            "palettes": list(C.PALETTES.keys()),
        },
        "example": (
            "# Slendytubbies 3 custom map\n"
            "name=Castillo Colorido\n"
            "author=MCP Map Creator\n"
            "modes=all\n"
            "sky=day\n"
            "fog=0.62,0.68,0.74,0.02\n"
            "ground=grass2,600,4\n"
            "monster=tinkywinky\n"
            "monsters=tinkywinky\n"
            "boss=bosscave\n"
            "ambience=none\n"
            "vehicles=yes\n"
            "# objects: type | position | rotation | scale | settings\n"
            "obj|block|0,0.5,0|0,0,0|4,1,4|col=E63946;\n"
            "obj|spawn_a|0,0,10|0,180,0|1,1,1|\n"
        ),
    }
    return _ok(fmt)


def tool_list_catalog(args: dict[str, Any]) -> dict[str, Any]:
    category = str(args.get("category", "all")).lower()
    full = {
        "version": C.VERSION,
        "skies": C.SKIES,
        "grounds": C.GROUNDS,
        "ground_labels": C.GROUND_LABELS,
        "shapes": C.SHAPES,
        "specials": C.SPECIALS,
        "extras": C.EXTRAS,
        "monsters": C.MONSTERS,
        "bosses": C.BOSSES,
        "modes": C.MODES,
        "palettes": C.PALETTES,
        "props": C.PROP_CATALOG,
        "prop_paths": C.PROP_PATHS,
        "texture_categories": T.categories(),
        "texture_count": len(T.all_textures()),
        "note": (
            "Los props listados están verificados en los mapas de ejemplo. "
            "Cualquier otro prop puede existir en el juego, pero no se puede "
            "garantizar sin extraer el catálogo de los assets. Para texturas "
            "naturales verificadas usa list_textures."
        ),
    }
    if category in ("all", "", "*"):
        return _ok(full)
    key = category
    if key in full:
        return _ok({key: full[key], "version": C.VERSION})
    return _err(f"categoría desconocida: {category!r}. Usa: {', '.join(full.keys())}")


def tool_list_textures(args: dict[str, Any]) -> dict[str, Any]:
    if args.get("recommended"):
        return _ok({
            "version": T.version(),
            "recommended": T.recommended(),
            "categories": T.categories(),
            "note": (
                "Usa tex=<nombre> en las primitivas. Evita col= para superficies "
                "grandes; resérvalo para tintes suaves, luces, textos y adornos."
            ),
        })
    items = T.search(
        str(args.get("query", "")),
        str(args.get("category", "")),
        int(args.get("limit", 80) or 80),
    )
    return _ok({
        "version": T.version(),
        "count": len(items),
        "textures": items,
        "note": (
            "Nombres exactos de Texture2D verificados. No inventes nombres. "
            "Añade ;tile=<float> para escalar la textura."
        ),
    })


def tool_create_map(args: dict[str, Any]) -> dict[str, Any]:
    spec = args.get("spec")
    if not isinstance(spec, dict):
        return _err("Falta 'spec' (objeto JSON con la especificación del mapa).")
    try:
        result = S.create_map(spec, write=True)
    except S.MapError as exc:
        return _err(str(exc))
    out = {
        "ok": result["ok"],
        "errors": result["errors"],
        "warnings": result["warnings"],
        "stats": result["stats"],
        "path": result.get("path"),
        "filename": result.get("filename"),
    }
    if not result["ok"]:
        out["message"] = "Se escribió el archivo, pero la validación reportó errores."
    return _ok(out)


def tool_create_castle(args: dict[str, Any]) -> dict[str, Any]:
    name = str(args.get("name") or "Castillo Colorido")
    author = str(args.get("author") or "MCP Map Creator")
    spec: dict[str, Any] = {
        "name": name,
        "author": author,
        "sky": args.get("sky", "day"),
        "ground": {"texture": args.get("ground", "grass2"), "size": 600, "tile": 4},
        "structures": [
            {
                "type": "castle",
                "palette": args.get("palette", "rainbow"),
                "size": args.get("size", 36),
                "center": args.get("center", [0, 0]),
                "sign_text": args.get("sign_text", name.upper()[:24]),
            }
        ],
    }
    if args.get("monsters"):
        spec["monsters"] = args["monsters"]
    if args.get("boss"):
        spec["boss"] = args["boss"]
    if args.get("filename"):
        spec["filename"] = args["filename"]
    if args.get("out_dir"):
        spec["out_dir"] = args["out_dir"]
    if args.get("overwrite") is not None:
        spec["overwrite"] = bool(args["overwrite"])

    try:
        result = S.create_map(spec, write=True)
    except S.MapError as exc:
        return _err(str(exc))

    out = {
        "ok": result["ok"],
        "errors": result["errors"],
        "warnings": result["warnings"],
        "stats": result["stats"],
        "path": result.get("path"),
        "filename": result.get("filename"),
        "preview": S.preview_map(result["map"]),
    }
    return _ok(out)


def tool_create_grove_street(args: dict[str, Any]) -> dict[str, Any]:
    name = str(args.get("name") or "Grove Street")
    author = str(args.get("author") or "MCP Map Creator")
    center = args.get("center", [0, 0])
    if not isinstance(center, (list, tuple)) or len(center) < 2:
        center = [0, 0]
    spec: dict[str, Any] = {
        "name": name,
        "author": author,
        "sky": args.get("sky", "day"),
        "fog": [0.72, 0.78, 0.66, 0.012],
        "ground": {"texture": args.get("ground", "grass2"), "size": 700, "tile": 4},
        "monsters": args.get("monsters") or ["tinkywinky"],
        "boss": args.get("boss", "none"),
        "ambience": "none",
        "vehicles": False,
        "structures": [{"type": "grove", "center": [float(center[0]), float(center[1])]}],
        "filename": args.get("filename") or "Grove Street.txt",
    }
    if args.get("out_dir"):
        spec["out_dir"] = args["out_dir"]
    if args.get("overwrite") is not None:
        spec["overwrite"] = bool(args["overwrite"])

    try:
        result = S.create_map(spec, write=True)
    except S.MapError as exc:
        return _err(str(exc))

    out: dict[str, Any] = {
        "ok": result["ok"],
        "errors": result["errors"],
        "warnings": result["warnings"],
        "stats": result["stats"],
        "path": result.get("path"),
        "filename": result.get("filename"),
        "preview": S.preview_map(result["map"]),
    }
    if args.get("render"):
        try:
            import viewer as V  # import perezoso
            png = args.get("png") or str(
                Path("/tmp/opencode/st3_renders")
                / (S.sanitize_filename(name) + "_" + str(args.get("view", "iso")) + ".png")
            )
            info = V.render_to_file(
                result["map"], png,
                view=str(args.get("view", "iso")),
                width=int(args.get("width", 1500) or 1500),
                height=int(args.get("height", 1000) or 1000),
                grid=bool(args.get("grid", True)),
            )
            out["render"] = info
        except Exception as exc:  # noqa: BLE001
            out["render_error"] = str(exc)
    return _ok(out)


def tool_create_island(args: dict[str, Any]) -> dict[str, Any]:
    name = str(args.get("name") or "Isla de Epstein")
    author = str(args.get("author") or "MCP Map Creator")
    center = args.get("center", [0, 0])
    if not isinstance(center, (list, tuple)) or len(center) < 2:
        center = [0, 0]
    spec: dict[str, Any] = {
        "name": name,
        "author": author,
        "sky": args.get("sky", "day"),
        "fog": [0.70, 0.82, 0.88, 0.010],
        "ground": {"texture": "none", "size": 560, "tile": 4},
        "monsters": args.get("monsters") or ["tinkywinky"],
        "boss": args.get("boss", "none"),
        "ambience": "none",
        "vehicles": True,
        "structures": [{"type": "island",
                        "center": [float(center[0]), float(center[1])]}],
        "filename": args.get("filename") or "Isla de Epstein.txt",
    }
    if args.get("out_dir"):
        spec["out_dir"] = args["out_dir"]
    if args.get("overwrite") is not None:
        spec["overwrite"] = bool(args["overwrite"])

    try:
        result = S.create_map(spec, write=True)
    except S.MapError as exc:
        return _err(str(exc))

    out: dict[str, Any] = {
        "ok": result["ok"],
        "errors": result["errors"],
        "warnings": result["warnings"],
        "stats": result["stats"],
        "path": result.get("path"),
        "filename": result.get("filename"),
        "preview": S.preview_map(result["map"]),
    }
    if args.get("render"):
        try:
            import viewer as V  # import perezoso
            png = args.get("png") or str(
                Path("/tmp/opencode/st3_renders")
                / (S.sanitize_filename(name) + "_" + str(args.get("view", "iso")) + ".png")
            )
            info = V.render_to_file(
                result["map"], png,
                view=str(args.get("view", "iso")),
                width=int(args.get("width", 1500) or 1500),
                height=int(args.get("height", 1000) or 1000),
                grid=bool(args.get("grid", True)),
            )
            out["render"] = info
        except Exception as exc:  # noqa: BLE001
            out["render_error"] = str(exc)
    return _ok(out)


def tool_create_village(args: dict[str, Any]) -> dict[str, Any]:
    name = str(args.get("name") or "Caleta del Faro")
    author = str(args.get("author") or "MCP Map Creator")
    center = args.get("center", [0, 0])
    if not isinstance(center, (list, tuple)) or len(center) < 2:
        center = [0, 0]
    spec: dict[str, Any] = {
        "name": name,
        "author": author,
        "sky": args.get("sky", "day"),
        "fog": [0.68, 0.76, 0.80, 0.012],
        "ground": {"texture": "none", "size": 330, "tile": 4},
        "monsters": args.get("monsters") or ["tinkywinky"],
        "boss": args.get("boss", "none"),
        "ambience": "none",
        "vehicles": False,
        "structures": [{"type": "village",
                        "center": [float(center[0]), float(center[1])]}],
        "filename": args.get("filename") or "Caleta del Faro.txt",
    }
    if args.get("out_dir"):
        spec["out_dir"] = args["out_dir"]
    if args.get("overwrite") is not None:
        spec["overwrite"] = bool(args["overwrite"])

    try:
        result = S.create_map(spec, write=True)
    except S.MapError as exc:
        return _err(str(exc))

    out: dict[str, Any] = {
        "ok": result["ok"],
        "errors": result["errors"],
        "warnings": result["warnings"],
        "stats": result["stats"],
        "path": result.get("path"),
        "filename": result.get("filename"),
        "preview": S.preview_map(result["map"]),
    }
    if args.get("render"):
        try:
            import viewer as V  # import perezoso
            png = args.get("png") or str(
                Path("/tmp/opencode/st3_renders")
                / (S.sanitize_filename(name) + "_" + str(args.get("view", "iso")) + ".png")
            )
            info = V.render_to_file(
                result["map"], png,
                view=str(args.get("view", "iso")),
                width=int(args.get("width", 1500) or 1500),
                height=int(args.get("height", 1000) or 1000),
                grid=bool(args.get("grid", True)),
            )
            out["render"] = info
        except Exception as exc:  # noqa: BLE001
            out["render_error"] = str(exc)
    return _ok(out)


def tool_render_map(args: dict[str, Any]) -> dict[str, Any]:
    try:
        if isinstance(args.get("spec"), dict):
            mapa = S.build_map_from_spec(args["spec"])
        else:
            file = args.get("file")
            if not file:
                return _err("Indica 'file' o 'spec'.")
            path = resolve_map_path(str(file), args.get("directory"))
            if not path.exists():
                return _err(f"No existe el mapa: {path}")
            mapa = S.read_map(path)
        import viewer as V  # import perezoso
        view = str(args.get("view", "iso")).lower()
        if view not in ("iso", "top"):
            return _err("view debe ser 'iso' o 'top'.")
        center = args.get("center")
        if isinstance(center, (list, tuple)) and len(center) >= 2:
            center = (float(center[0]), float(center[1]))
        else:
            center = None
        png = args.get("png")
        if not png:
            safe = S.sanitize_filename(mapa.name or "mapa")
            png = str(Path("/tmp/opencode/st3_renders") / f"{safe}_{view}.png")
        info = V.render_to_file(
            mapa, png, view=view,
            width=int(args.get("width", 1200) or 1200),
            height=int(args.get("height", 800) or 800),
            zoom=float(args.get("zoom", 1.0) or 1.0),
            center=center,
            labels=bool(args.get("labels", True)),
            grid=bool(args.get("grid", False)),
        )
        info["validation"] = S.validate_map(mapa)
        if args.get("ansi"):
            canvas = V.render_map(
                mapa, view=view,
                width=max(500, int(args.get("cols", 100)) * 6),
                height=max(300, int(args.get("rows", 44)) * 6),
                labels=True, grid=bool(args.get("grid", False)),
            )
            info["ansi"] = V.to_ansi(
                canvas,
                cols=int(args.get("cols", 100)),
                rows=int(args.get("rows", 44)),
            )
        return _ok(info)
    except (S.MapError, ValueError) as exc:
        return _err(str(exc))
    except OSError as exc:
        return _err(f"Error de archivo: {exc}")


def tool_validate_map(args: dict[str, Any]) -> dict[str, Any]:
    directory = args.get("directory")
    try:
        if isinstance(args.get("spec"), dict):
            mapa = S.build_map_from_spec(args["spec"])
            label = "spec"
        else:
            file = args.get("file")
            if not file:
                return _err("Indica 'file' o 'spec'.")
            path = resolve_map_path(str(file), directory)
            if not path.exists():
                return _err(f"No existe el mapa: {path}")
            mapa = S.read_map(path)
            label = str(path)
        report = S.validate_map(mapa, strict=bool(args.get("strict", False)))
        report["source"] = label
        report["summary"] = map_summary(mapa)
        return _ok(report)
    except S.MapError as exc:
        return _err(str(exc))
    except OSError as exc:
        return _err(f"Error de archivo: {exc}")


def tool_read_map(args: dict[str, Any]) -> dict[str, Any]:
    file = args.get("file")
    if not file:
        return _err("Falta 'file'.")
    try:
        path = resolve_map_path(str(file), args.get("directory"))
        if not path.exists():
            return _err(f"No existe el mapa: {path}")
        mapa = S.read_map(path)
        data = map_to_json(mapa, include_objects=bool(args.get("include_objects", False)))
        data["path"] = str(path)
        data["validation"] = S.validate_map(mapa)
        return _ok(data)
    except S.MapError as exc:
        return _err(str(exc))
    except OSError as exc:
        return _err(f"Error de archivo: {exc}")


def tool_list_maps(args: dict[str, Any]) -> dict[str, Any]:
    directory = args.get("directory")
    maps = S.list_maps(directory)
    return _ok({"directory": str(directory or S.default_maps_dir()), "count": len(maps), "maps": maps})


def tool_preview_map(args: dict[str, Any]) -> dict[str, Any]:
    try:
        if isinstance(args.get("spec"), dict):
            mapa = S.build_map_from_spec(args["spec"])
        else:
            file = args.get("file")
            if not file:
                return _err("Indica 'file' o 'spec'.")
            path = resolve_map_path(str(file), args.get("directory"))
            if not path.exists():
                return _err(f"No existe el mapa: {path}")
            mapa = S.read_map(path)
        width = int(args.get("width", 72) or 72)
        height = int(args.get("height", 34) or 34)
        width = max(20, min(160, width))
        height = max(10, min(80, height))
        return _ok(S.preview_map(mapa, width=width, height=height))
    except (S.MapError, ValueError) as exc:
        return _err(str(exc))


def tool_append_objects(args: dict[str, Any]) -> dict[str, Any]:
    file = args.get("file")
    if not file:
        return _err("Falta 'file'.")
    try:
        path = resolve_map_path(str(file), args.get("directory"))
        if not path.exists():
            return _err(f"No existe el mapa: {path}")
        mapa = S.read_map(path)
        added = 0
        for spec in args.get("structures") or []:
            if not isinstance(spec, dict):
                return _err("Cada estructura debe ser un objeto JSON.")
            mapa.objects.extend(S.build_structure(spec))
            added += 1
        for spec in args.get("objects") or []:
            if not isinstance(spec, dict):
                return _err("Cada objeto debe ser un objeto JSON.")
            mapa.objects.append(S.object_from_spec(spec))
            added += 1
        if added == 0:
            return _err("No se proporcionó ningún objeto ni estructura.")
        report = S.validate_map(mapa)
        if len(mapa.objects) > S.MAX_OBJECTS:
            return _err(f"El mapa superaría el límite de {S.MAX_OBJECTS} objetos.")
        S.save_map(mapa, path, overwrite=True)
        return _ok({
            "ok": report["ok"],
            "added": added,
            "path": str(path),
            "object_count": len(mapa.objects),
            "errors": report["errors"],
            "warnings": report["warnings"],
            "stats": report["stats"],
        })
    except S.MapError as exc:
        return _err(str(exc))
    except OSError as exc:
        return _err(f"Error de archivo: {exc}")


def tool_delete_map(args: dict[str, Any]) -> dict[str, Any]:
    file = args.get("file")
    if not file:
        return _err("Falta 'file'.")
    try:
        path = resolve_map_path(str(file), args.get("directory"))
        if not path.exists():
            return _err(f"No existe el mapa: {path}")
        path.unlink()
        return _ok({"deleted": True, "path": str(path)})
    except OSError as exc:
        return _err(f"No se pudo borrar: {exc}")


HANDLERS = {
    "get_map_format": tool_get_map_format,
    "list_catalog": tool_list_catalog,
    "list_textures": tool_list_textures,
    "create_map": tool_create_map,
    "create_castle": tool_create_castle,
    "create_grove_street": tool_create_grove_street,
    "create_epstein_island": tool_create_island,
    "create_faro_village": tool_create_village,
    "render_map": tool_render_map,
    "validate_map": tool_validate_map,
    "read_map": tool_read_map,
    "list_maps": tool_list_maps,
    "preview_map": tool_preview_map,
    "append_objects": tool_append_objects,
    "delete_map": tool_delete_map,
}

# ---------------------------------------------------------------------------
# Transporte JSON-RPC / MCP
# ---------------------------------------------------------------------------


def log(message: str) -> None:
    print(f"[{SERVER_NAME}] {message}", file=sys.stderr, flush=True)


def handle_request(method: str, params: dict[str, Any] | None) -> dict[str, Any] | None:
    params = params or {}

    if method == "initialize":
        return {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {
                "tools": {"listChanged": False},
            },
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            "instructions": (
                "Servidor para crear mapas personalizados de Slendytubbies 3 v0.3.6a. "
                "ANTES de construir, llama a list_textures y usa texturas naturales "
                "(tex=<nombre>) en paredes, suelos, tejados, rocas, madera, metal, "
                "arena y vegetación; evita col= como color plano en superficies "
                "grandes porque produce un aspecto de plastilina. Consulta "
                "SYSTEM_PROMPT.md para las reglas completas. Usa get_map_format "
                "para el esquema, create_castle para el castillo exterior, "
                "create_grove_street para Grove Street, create_epstein_island para "
                "la isla de Epstein, create_faro_village para el pueblo costero "
                "de demostración con texturas naturales, render_map para generar "
                "un PNG/ANSI de verificación, o create_map con 'spec' para mapas "
                "arbitrarios. Los archivos se guardan en User_Data/Custom Maps."
            ),
        }

    if method == "ping":
        return {}

    if method == "tools/list":
        return {"tools": TOOLS}

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        handler = HANDLERS.get(str(name))
        if handler is None:
            raise KeyError(f"herramienta desconocida: {name!r}")
        if not isinstance(arguments, dict):
            raise ValueError("'arguments' debe ser un objeto JSON")
        return handler(arguments)

    if method in ("resources/list", "prompts/list"):
        key = method.split("/")[0]
        return {key: []}

    raise KeyError(f"método no soportado: {method!r}")


def send(payload: dict[str, Any]) -> None:
    data = json.dumps(payload, ensure_ascii=False)
    sys.stdout.write(data + "\n")
    sys.stdout.flush()


def main() -> int:
    log(f"iniciado (v{SERVER_VERSION}); mapas en {S.default_maps_dir()}")
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            message = json.loads(raw)
        except json.JSONDecodeError as exc:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"JSON inválido: {exc}"}})
            continue

        if isinstance(message, list):  # batch
            responses = [process_one(item) for item in message]
            responses = [r for r in responses if r is not None]
            if responses:
                send(responses)
            continue

        response = process_one(message)
        if response is not None:
            send(response)
    return 0


def process_one(message: Any) -> dict[str, Any] | None:
    if not isinstance(message, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Solicitud inválida"}}

    msg_id = message.get("id")
    method = message.get("method")
    is_notification = "id" not in message

    if not method:
        return None if is_notification else {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32600, "message": "Falta 'method'"},
        }

    # Notificaciones: no responder.
    if method in ("notifications/initialized", "initialized", "notifications/cancelled"):
        return None

    try:
        result = handle_request(str(method), message.get("params"))
        if is_notification:
            return None
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}
    except KeyError as exc:
        if is_notification:
            return None
        message = exc.args[0] if exc.args else str(exc)
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32601, "message": str(message)},
        }
    except (S.MapError, ValueError) as exc:
        if is_notification:
            return None
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32602, "message": str(exc)}}
    except Exception as exc:  # noqa: BLE001
        log("error no controlado:\n" + traceback.format_exc())
        if is_notification:
            return None
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32603, "message": f"Error interno: {exc}"},
        }


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(0)
