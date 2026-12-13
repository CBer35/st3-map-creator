#!/usr/bin/env python3
"""Núcleo para crear, parsear, validar y previsualizar mapas de ST3 v0.3.6a.

El formato se reconstruyó desde el cliente descompilado (ST3Net.lc.xyi/xyk/xym).
Este módulo no tiene dependencias externas: solo Python 3 estándar.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

try:  # Permite ejecutar como script y como módulo.
    from . import catalog_data as C
except ImportError:  # pragma: no cover
    import catalog_data as C  # type: ignore

# ---------------------------------------------------------------------------
# Constantes y utilidades
# ---------------------------------------------------------------------------

MAGIC = "ST3MAP"
HEADER_COMMENT = "# Slendytubbies 3 custom map"
OBJECTS_COMMENT = "# objects: type | position | rotation | scale | settings"
MAX_OBJECTS = 6000
MAX_NAME = 40
MAX_AUTHOR = 40
MAX_PROP = 120
MAX_TEXT = 200
MAX_FONT = 40

_WINDOWS_INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_CONTROL_OR_PIPE = re.compile(r"[\x00-\x1f|]")
_HEX_RE = re.compile(r"^#?([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")


class MapError(Exception):
    """Error de mapa con información de línea cuando aplica."""

    def __init__(self, message: str, line: int | None = None):
        self.line = line
        self.message = message
        super().__init__(f"línea {line}: {message}" if line else message)


def fmt_float(value: float, digits: int = 3) -> str:
    """Imita Single.ToString("0.###", InvariantCulture)."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise MapError(f"valor no numérico: {value!r}")
    if not math.isfinite(v):
        raise MapError(f"valor no finito: {value!r}")
    if abs(v) < 0.0005:
        return "0"
    text = f"{v:.{digits}f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def fmt_vec(vec: Iterable[float]) -> str:
    vals = list(vec)
    if len(vals) != 3:
        raise MapError(f"se esperaban 3 componentes, llegaron {len(vals)}")
    return ",".join(fmt_float(v) for v in vals)


def parse_floats(text: str, count: int, line: int | None = None) -> list[float]:
    parts = str(text).split(",")
    if len(parts) != count:
        raise MapError(f"se esperaban {count} valores separados por coma", line)
    out: list[float] = []
    for part in parts:
        part = part.strip()
        if part == "":
            raise MapError("valor vacío en lista numérica", line)
        try:
            value = float(part)
        except ValueError:
            raise MapError(f"número inválido: {part!r}", line)
        if not math.isfinite(value):
            raise MapError(f"número no finito: {part!r}", line)
        out.append(value)
    return out


def sanitize_text(value: Any, limit: int, line: int | None = None) -> str:
    """Quita caracteres de control y '|', recorta y trunca (lc.xyr)."""
    text = "" if value is None else str(value)
    text = _CONTROL_OR_PIPE.sub("", text).strip()
    return text[:limit]


def sanitize_filename(value: Any) -> str:
    """Sanitiza el nombre de archivo de forma compatible con lc.xyu."""
    text = "" if value is None else str(value)
    text = _WINDOWS_INVALID.sub("_", text)
    text = _CONTROL_OR_PIPE.sub("_", text)
    text = re.sub(r"\s+", " ", text).strip().strip(".")
    if not text:
        text = "mapa_sin_nombre"
    return text[:MAX_NAME].rstrip(" .") or "mapa_sin_nombre"


def normalize_color(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() in ("none", "null", "ninguno"):
        return None
    match = _HEX_RE.match(text)
    if not match:
        raise MapError(f"color inválido {value!r}; usa hex RRGGBB")
    hexpart = match.group(1)
    if len(hexpart) == 3:
        hexpart = "".join(ch * 2 for ch in hexpart)
    if len(hexpart) == 8:
        hexpart = hexpart[:6]
    return hexpart.upper()


def url_escape(value: Any) -> str:
    """Aproxima Uri.EscapeDataString de .NET."""
    return urllib.parse.quote(str(value), safe="-_.!~*'()")


def url_unescape(value: Any) -> str:
    try:
        return urllib.parse.unquote(str(value))
    except Exception:
        return str(value)


def _as_float(value: Any, default: float) -> float:
    if value is None or value == "":
        return default
    try:
        out = float(value)
    except (TypeError, ValueError):
        raise MapError(f"número inválido: {value!r}")
    if not math.isfinite(out):
        raise MapError(f"número no finito: {value!r}")
    return out


def _as_vec3(value: Any, default: tuple[float, float, float]) -> list[float]:
    if value is None:
        return list(default)
    if isinstance(value, dict):
        value = [value.get("x", default[0]), value.get("y", default[1]), value.get("z", default[2])]
    vals = list(value)
    if len(vals) != 3:
        raise MapError(f"se esperaba un vector de 3 componentes: {value!r}")
    return [_as_float(v, 0.0) for v in vals]


# ---------------------------------------------------------------------------
# Modelo
# ---------------------------------------------------------------------------


@dataclass
class MapObject:
    type: str
    pos: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    rot: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    scale: list[float] = field(default_factory=lambda: [1.0, 1.0, 1.0])
    settings: dict[str, Any] = field(default_factory=dict)

    def kind(self) -> str:
        if self.type in C.SHAPES:
            return "shape"
        if self.type == "text":
            return "text"
        if self.type == "light":
            return "light"
        return "none"

    def copy(self) -> "MapObject":
        return MapObject(self.type, list(self.pos), list(self.rot), list(self.scale), dict(self.settings))


@dataclass
class ST3Map:
    name: str = "Nuevo mapa"
    author: str = "MCP Map Creator"
    modes: list[str] = field(default_factory=lambda: ["all"])
    sky: str = C.DEFAULT_SKY
    fog: list[float] = field(default_factory=lambda: list(C.DEFAULT_FOG))
    ground: dict[str, Any] = field(default_factory=lambda: dict(C.DEFAULT_GROUND))
    monsters: list[str] = field(default_factory=lambda: list(C.DEFAULT_MONSTERS))
    boss: str = C.DEFAULT_BOSS
    ambience: str = C.DEFAULT_AMBIENCE
    vehicles: bool = False
    objects: list[MapObject] = field(default_factory=list)

    @property
    def monster(self) -> str:
        return self.monsters[0] if self.monsters else "none"

    def stats(self) -> dict[str, Any]:
        counts: dict[str, int] = {}
        for obj in self.objects:
            base = "prop" if obj.type.startswith("prop:") else obj.type
            counts[base] = counts.get(base, 0) + 1
        if self.objects:
            xs = [o.pos[0] for o in self.objects]
            ys = [o.pos[1] for o in self.objects]
            zs = [o.pos[2] for o in self.objects]
            bbox = {
                "min": [min(xs), min(ys), min(zs)],
                "max": [max(xs), max(ys), max(zs)],
            }
        else:
            bbox = {"min": [0, 0, 0], "max": [0, 0, 0]}
        return {
            "object_count": len(self.objects),
            "counts": dict(sorted(counts.items())),
            "bbox": bbox,
            "spawn_a": sum(1 for o in self.objects if o.type == "spawn_a"),
            "spawn_b": sum(1 for o in self.objects if o.type == "spawn_b"),
        }


# ---------------------------------------------------------------------------
# Serialización
# ---------------------------------------------------------------------------


def _settings_for(obj: MapObject, warnings: list[str] | None = None) -> str:
    warnings = warnings if warnings is not None else []
    kind = obj.kind()
    parts: list[str] = []
    s = obj.settings or {}

    if kind == "shape":
        tex = s.get("tex") or s.get("texture") or s.get("textura")
        if tex:
            parts.append("tex=" + url_escape(tex))
        col = normalize_color(s.get("col", s.get("color")))
        if col:
            parts.append("col=" + col)
        if s.get("tile") is not None:
            parts.append("tile=" + fmt_float(_as_float(s.get("tile"), 1.0)))
    elif kind == "text":
        text = s.get("text", s.get("texto"))
        if text is None:
            text = ""
        text = str(text)[:MAX_TEXT]
        parts.append("text=" + url_escape(text))
        font = s.get("font", s.get("fuente")) or "Arial"
        parts.append("font=" + url_escape(str(font)[:MAX_FONT]))
        col = normalize_color(s.get("col", s.get("color")))
        if col:
            parts.append("col=" + col)
    elif kind == "light":
        col = normalize_color(s.get("col", s.get("color"))) or "FFFFFF"
        parts.append("col=" + col)
        rng = s.get("range", s.get("rango", 10.0))
        parts.append("range=" + fmt_float(_as_float(rng, 10.0)))
        intensity = s.get("int", s.get("intensity", s.get("intensidad", 1.0)))
        parts.append("int=" + fmt_float(_as_float(intensity, 1.0)))
    else:
        extra = [k for k in s if k not in ("_note",)]
        if extra:
            warnings.append(f"{obj.type}: settings ignorados {extra}")

    return ";".join(parts)


def serialize_map(mapa: ST3Map) -> str:
    warnings: list[str] = []
    name = sanitize_text(mapa.name, MAX_NAME)
    author = sanitize_text(mapa.author, MAX_AUTHOR)
    modes = mapa.modes if isinstance(mapa.modes, list) else [str(mapa.modes)]
    modes_text = ",".join(str(m) for m in modes) if modes else "all"

    sky = mapa.sky if mapa.sky in C.SKIES else C.DEFAULT_SKY
    fog = list(mapa.fog)
    if len(fog) == 3:
        fog.append(0.02)
    if len(fog) < 4:
        fog += [0.62, 0.68, 0.74, 0.02][len(fog):]
    fog = fog[:4]

    ground = mapa.ground or {}
    if isinstance(ground, str):
        ground = {"texture": ground}
    gtex = ground.get("texture", ground.get("tex", "none"))
    if gtex not in C.GROUNDS:
        gtex = "grass"
    gsize = _as_float(ground.get("size", 600), 600)
    gtile = _as_float(ground.get("tile", 4), 4)

    monsters = [str(m) for m in mapa.monsters if m]
    monster = monsters[0] if monsters else "none"
    boss = mapa.boss or "none"
    ambience = mapa.ambience or "none"

    lines: list[str] = [
        HEADER_COMMENT,
        f"name={name}",
        f"author={author}",
        f"modes={modes_text}",
        f"sky={sky}",
        "fog=" + ",".join(fmt_float(v) for v in fog),
        f"ground={gtex},{fmt_float(gsize)},{fmt_float(gtile)}",
        f"monster={monster}",
        f"monsters={','.join(monsters)}",
        f"boss={boss}",
        f"ambience={ambience}",
        f"vehicles={'yes' if mapa.vehicles else 'no'}",
        OBJECTS_COMMENT,
    ]

    for obj in mapa.objects:
        if not obj.type:
            raise MapError("objeto sin tipo")
        line = "|".join([
            "obj",
            obj.type,
            fmt_vec(obj.pos),
            fmt_vec(obj.rot),
            fmt_vec(obj.scale),
            _settings_for(obj, warnings),
        ])
        lines.append(line)

    return "\n".join(lines) + "\n", warnings  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# Parseo
# ---------------------------------------------------------------------------


def parse_map(text: str, source: str | None = None) -> ST3Map:
    mapa = ST3Map(name="", author="", monsters=[], boss="none", ambience="none")
    mapa.ground = {"texture": "grass", "size": 600, "tile": 4}
    mapa.fog = [0.62, 0.68, 0.74, 0.02]
    started = False
    recognized = False

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.lstrip("\ufeff").strip()
        if not line:
            continue
        if line.startswith("#"):
            continue
        if line.startswith("ST3MAP"):
            started = True
            recognized = True
            continue
        if line.startswith("obj|"):
            parts = line.split("|")
            if len(parts) < 5:
                raise MapError("línea obj| incompleta (mínimo 5 campos)", lineno)
            otype = parts[1].strip()
            if not otype:
                raise MapError("objeto sin tipo", lineno)
            pos = parse_floats(parts[2], 3, lineno)
            rot = parse_floats(parts[3], 3, lineno)
            scale = parse_floats(parts[4], 3, lineno)
            settings: dict[str, Any] = {}
            if len(parts) >= 6 and parts[5].strip():
                for item in parts[5].split(";"):
                    item = item.strip()
                    if not item:
                        continue
                    if "=" not in item:
                        raise MapError(f"setting sin '=': {item!r}", lineno)
                    key, value = item.split("=", 1)
                    key = key.strip()
                    value = value.strip()
                    if key in ("text", "font", "tex"):
                        settings[key] = url_unescape(value)
                    elif key == "col":
                        settings[key] = normalize_color(value) or ""
                    elif key in ("tile", "range", "int"):
                        settings[key] = _as_float(value, 0.0)
                    else:
                        settings[key] = value
            mapa.objects.append(MapObject(otype, pos, rot, scale, settings))
            recognized = True
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().lower()
        value = value.strip()
        try:
            if key == "name":
                mapa.name = sanitize_text(value, MAX_NAME, lineno)
            elif key == "author":
                mapa.author = sanitize_text(value, MAX_AUTHOR, lineno)
            elif key == "modes":
                mapa.modes = [m.strip() for m in value.split(",") if m.strip()] or ["all"]
            elif key == "sky":
                mapa.sky = value
            elif key == "fog":
                vals = parse_floats(value, 4, lineno)
                mapa.fog = vals
            elif key == "ground":
                parts = [p.strip() for p in value.split(",")]
                gtex = parts[0] if parts else "grass"
                gsize = float(parts[1]) if len(parts) > 1 and parts[1] else 600.0
                gtile = float(parts[2]) if len(parts) > 2 and parts[2] else 4.0
                mapa.ground = {"texture": gtex, "size": gsize, "tile": gtile}
            elif key == "monster":
                if not mapa.monsters:
                    mapa.monsters = [value] if value and value != "none" else []
            elif key == "monsters":
                mapa.monsters = [m.strip() for m in value.split(",") if m.strip()]
            elif key == "boss":
                mapa.boss = value
            elif key == "ambience":
                mapa.ambience = value
            elif key == "vehicles":
                mapa.vehicles = value.lower() != "no"
            recognized = True
        except MapError as exc:
            raise MapError(exc.message, lineno) from exc
        except ValueError:
            raise MapError(f"valor inválido para {key}: {value!r}", lineno)

    if not (started or recognized):
        raise MapError("no es un archivo de mapa (falta ST3MAP o alguna clave)", 1)
    return mapa


def read_map(path: str | os.PathLike[str]) -> ST3Map:
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig", errors="replace")
    return parse_map(text, source=str(p))


# ---------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------


def validate_map(mapa: ST3Map, strict: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not mapa.name:
        warnings.append("el mapa no tiene nombre; el juego mostrará un nombre vacío")
    if len(mapa.name) > MAX_NAME:
        warnings.append(f"name supera {MAX_NAME} caracteres; se truncará")
    if len(mapa.author) > MAX_AUTHOR:
        warnings.append(f"author supera {MAX_AUTHOR} caracteres; se truncará")
    if mapa.sky not in C.SKIES:
        msg = f"sky desconocido {mapa.sky!r}; el juego usará el valor por defecto"
        (errors if strict else warnings).append(msg)
    if mapa.ground.get("texture") not in C.GROUNDS:
        msg = f"ground desconocido {mapa.ground.get('texture')!r}; el juego usará grass"
        (errors if strict else warnings).append(msg)
    if len(mapa.fog) != 4:
        errors.append("fog debe tener 4 valores: r,g,b,densidad")
    else:
        for i, v in enumerate(mapa.fog):
            if not math.isfinite(v):
                errors.append("fog contiene un valor no finito")
                break
            if i < 3 and not (0.0 <= v <= 1.0):
                warnings.append("componentes RGB de fog fuera de 0..1")
            if i == 3 and v < 0:
                warnings.append("densidad de fog negativa")
    for m in mapa.monsters:
        if m not in C.MONSTERS:
            warnings.append(f"monstruo desconocido {m!r}; el juego lo ignorará")
    if mapa.boss not in C.BOSSES and mapa.boss.lower() not in ("none", ""):
        warnings.append(f"jefe desconocido {mapa.boss!r}; el juego lo ignorará")
    if not mapa.monsters:
        warnings.append("no hay monstruos definidos")

    if len(mapa.objects) > MAX_OBJECTS:
        errors.append(f"demasiados objetos ({len(mapa.objects)} > {MAX_OBJECTS})")

    prop_unknown: list[str] = []
    for idx, obj in enumerate(mapa.objects, 1):
        prefix = f"objeto #{idx} ({obj.type})"
        if obj.type not in C.SHAPES and obj.type not in C.SPECIALS and obj.type not in C.EXTRAS and not obj.type.startswith("prop:"):
            errors.append(f"{prefix}: tipo no reconocido por el juego")
        if obj.type.startswith("prop:"):
            path = obj.type[5:]
            if "/" not in path:
                errors.append(f"{prefix}: prop sin 'Categoría/Nombre'")
            if len(path) >= MAX_PROP:
                errors.append(f"{prefix}: prop demasiado largo (>= {MAX_PROP})")
            if path not in C.PROP_PATHS:
                prop_unknown.append(path)
        for label, vec in (("posición", obj.pos), ("rotación", obj.rot), ("escala", obj.scale)):
            if len(vec) != 3 or not all(math.isfinite(v) for v in vec):
                errors.append(f"{prefix}: {label} inválida")
        if any(v <= 0 for v in obj.scale):
            warnings.append(f"{prefix}: escala no positiva {obj.scale}")
        if obj.kind() == "shape":
            if obj.settings.get("col") is not None:
                try:
                    normalize_color(obj.settings.get("col"))
                except MapError:
                    errors.append(f"{prefix}: color inválido")
            if obj.settings.get("tile") is not None:
                try:
                    _as_float(obj.settings.get("tile"), 1.0)
                except MapError:
                    errors.append(f"{prefix}: tile inválido")
        elif obj.kind() == "text":
            t = str(obj.settings.get("text", ""))
            if len(t) > MAX_TEXT:
                errors.append(f"{prefix}: texto supera {MAX_TEXT} caracteres")
            f = str(obj.settings.get("font", "Arial"))
            if len(f) > MAX_FONT:
                errors.append(f"{prefix}: fuente supera {MAX_FONT} caracteres")
        elif obj.kind() == "light":
            for key in ("range", "int"):
                if key in obj.settings:
                    try:
                        _as_float(obj.settings.get(key), 0.0)
                    except MapError:
                        errors.append(f"{prefix}: {key} inválido")

    if prop_unknown:
        shown = ", ".join(sorted(set(prop_unknown))[:5])
        warnings.append(f"props no verificados en el catálogo de ejemplos: {shown}...")
    if not any(o.type == "spawn_a" for o in mapa.objects):
        warnings.append("no hay spawn_a; el juego puede no saber dónde aparecer al jugador")
    if not any(o.type == "spawn_b" for o in mapa.objects):
        warnings.append("no hay spawn_b; algunos modos por equipos pueden fallar")

    stats = mapa.stats()
    gsize = _as_float(mapa.ground.get("size", 600), 600)
    if gsize > 0:
        limit = gsize / 2
        for obj in mapa.objects:
            if abs(obj.pos[0]) > limit + 1 or abs(obj.pos[2]) > limit + 1:
                warnings.append(
                    f"objeto {obj.type} en ({obj.pos[0]}, {obj.pos[2]}) fuera del suelo de {gsize}"
                )
                break

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "stats": stats,
    }


# ---------------------------------------------------------------------------
# Constructores de objetos
# ---------------------------------------------------------------------------


def make_box(
    cx: float, cy: float, cz: float,
    sx: float, sy: float, sz: float,
    color: str | None = None,
    *,
    rot: Iterable[float] = (0, 0, 0),
    tex: str | None = None,
    tile: float | None = None,
) -> MapObject:
    settings: dict[str, Any] = {}
    if color:
        settings["col"] = normalize_color(color)
    if tex:
        settings["tex"] = tex
    if tile is not None:
        settings["tile"] = tile
    return MapObject("block", [cx, cy, cz], list(rot), [sx, sy, sz], settings)


def make_cylinder(
    cx: float, cz: float, radius: float, height: float,
    color: str | None = None,
    *,
    bottom: float = 0.0,
    rot: Iterable[float] = (0, 0, 0),
    tex: str | None = None,
    tile: float | None = None,
) -> MapObject:
    settings: dict[str, Any] = {}
    if color:
        settings["col"] = normalize_color(color)
    if tex:
        settings["tex"] = tex
    if tile is not None:
        settings["tile"] = tile
    return MapObject(
        "cylinder",
        [cx, bottom + height / 2.0, cz],
        list(rot),
        [radius * 2.0, height / 2.0, radius * 2.0],
        settings,
    )


def make_sphere(
    cx: float, cy: float, cz: float, radius: float,
    color: str | None = None,
    *,
    tex: str | None = None,
    tile: float | None = None,
) -> MapObject:
    settings: dict[str, Any] = {}
    if color:
        settings["col"] = normalize_color(color)
    if tex:
        settings["tex"] = str(tex)
    if tile is not None:
        settings["tile"] = float(tile)
    return MapObject("sphere", [cx, cy, cz], [0, 0, 0], [radius * 2, radius * 2, radius * 2], settings)


def make_spawn(kind: str, x: float, z: float, y: float = 0.0, yaw: float = 0.0) -> MapObject:
    return MapObject(kind, [x, y, z], [0, yaw, 0], [1, 1, 1], {})


def make_prop(path: str, x: float, y: float, z: float, *, yaw: float = 0.0, scale: Iterable[float] = (1, 1, 1)) -> MapObject:
    if not path.startswith("prop:"):
        path = "prop:" + path
    return MapObject(path, [x, y, z], [0, yaw, 0], list(scale), {})


def make_text(
    x: float, y: float, z: float, text: str,
    color: str = "FFFFFF",
    *,
    font: str = "Arial",
    yaw: float = 0.0,
    scale: Iterable[float] = (1, 1, 1),
) -> MapObject:
    return MapObject(
        "text",
        [x, y, z],
        [0, yaw, 0],
        list(scale),
        {"text": str(text)[:MAX_TEXT], "font": str(font)[:MAX_FONT], "col": normalize_color(color)},
    )


def make_light(
    x: float, y: float, z: float, color: str = "FFFFFF",
    *, rng: float = 10.0, intensity: float = 1.0,
) -> MapObject:
    return MapObject(
        "light",
        [x, y, z],
        [0, 0, 0],
        [0.2, 0.2, 0.2],
        {"col": normalize_color(color), "range": float(rng), "int": float(intensity)},
    )


# ---------------------------------------------------------------------------
# Estructuras
# ---------------------------------------------------------------------------


def _palette_colors(palette: Any) -> list[str]:
    if palette is None:
        palette = C.DEFAULT_PALETTE
    if isinstance(palette, str):
        if palette in C.PALETTES:
            return [normalize_color(c) for c in C.PALETTES[palette]]  # type: ignore[list-item]
        # ¿Es un color único?
        try:
            return [normalize_color(palette)]  # type: ignore[list-item]
        except MapError:
            raise MapError(f"paleta desconocida: {palette!r}")
    colors = [normalize_color(c) for c in palette]
    if not colors:
        raise MapError("la paleta está vacía")
    return colors  # type: ignore[return-value]


def _pick(colors: list[str], index: int) -> str:
    return colors[index % len(colors)]


def _add_wall_segment(
    out: list[MapObject],
    x1: float, z1: float, x2: float, z2: float,
    height: float, thickness: float,
    color: str, trim: str | None = None,
    merlons: bool = True, merlon_color: str | None = None,
) -> None:
    dx, dz = x2 - x1, z2 - z1
    length = math.hypot(dx, dz)
    if length <= 1e-6:
        return
    angle = math.degrees(math.atan2(dz, dx))  # rotación alrededor de Y para un cubo alineado a X
    cx, cz = (x1 + x2) / 2.0, (z1 + z2) / 2.0
    # Unity: un cubo rotado en Y usa -ángulo para alinear su eje X con el vector.
    yaw = -angle
    out.append(make_box(cx, height / 2.0, cz, length, height, thickness, color, rot=(0, yaw, 0)))
    if trim:
        out.append(make_box(cx, 0.45, cz, length, 0.9, thickness * 1.12, trim, rot=(0, yaw, 0)))
        out.append(make_box(cx, height - 0.35, cz, length, 0.7, thickness * 1.12, trim, rot=(0, yaw, 0)))
    if merlons:
        mcolor = merlon_color or trim or color
        count = max(2, int(length / 2.4) + 1)
        for i in range(count):
            t = (i + 0.5) / count
            mx = x1 + dx * t
            mz = z1 + dz * t
            out.append(make_box(mx, height + 0.55, mz, 1.0, 1.1, 1.0, mcolor, rot=(0, yaw, 0)))


def _add_tower(
    out: list[MapObject],
    cx: float, cz: float,
    radius: float, height: float,
    body: str, band: str, roof_color: str,
    *,
    roof: bool = True,
    flag: bool = False,
    flag_color: str = "F1C40F",
) -> None:
    out.append(make_cylinder(cx, cz, radius, height, body))
    out.append(make_cylinder(cx, cz, radius * 1.16, 0.9, band))
    for frac in (0.35, 0.7):
        out.append(make_cylinder(cx, cz, radius * 1.045, 0.35, band, bottom=height * frac))
    out.append(make_cylinder(cx, cz, radius * 1.22, 0.55, band, bottom=height))
    top = height + 0.55
    if roof:
        tiers = [
            (radius * 1.12, 1.25),
            (radius * 0.84, 1.15),
            (radius * 0.56, 1.05),
            (radius * 0.30, 0.95),
        ]
        for i, (rr, th) in enumerate(tiers):
            out.append(make_cylinder(cx, cz, rr, th, roof_color if i % 2 == 0 else band, bottom=top))
            top += th
    if flag:
        out.append(make_cylinder(cx, cz, 0.09, 3.2, "F5F5F5", bottom=top))
        out.append(make_box(cx + 1.35, top + 2.25, cz, 2.5, 1.35, 0.12, flag_color))
        out.append(make_box(cx + 2.45, top + 2.9, cz, 0.12, 0.55, 0.55, flag_color))


def _add_keep(
    out: list[MapObject],
    cx: float, cz: float,
    size: float, height: float,
    body: str, trim: str, roof_color: str, flag_color: str,
) -> None:
    out.append(make_box(cx, height / 2.0, cz, size, height, size, body))
    out.append(make_box(cx, height + 0.35, cz, size * 1.06, 0.7, size * 1.06, trim))
    # Almenas del keep
    half = size / 2.0
    for side in (-1, 1):
        for i in range(4):
            t = -half + (i + 0.5) * (size / 4.0)
            out.append(make_box(cx + t, height + 1.2, cz + side * half, 1.1, 1.1, 1.1, trim))
            out.append(make_box(cx + side * half, height + 1.2, cz + t, 1.1, 1.1, 1.1, trim))
    # Torre central
    tower_r = size * 0.26
    tower_h = height + 5.0
    out.append(make_cylinder(cx, cz, tower_r, tower_h, roof_color))
    out.append(make_cylinder(cx, cz, tower_r * 1.15, 0.6, trim, bottom=height + 0.7))
    top = tower_h
    for i, rr in enumerate((tower_r * 1.1, tower_r * 0.8, tower_r * 0.5)):
        th = 1.2
        out.append(make_cylinder(cx, cz, rr, th, roof_color if i % 2 == 0 else trim, bottom=top))
        top += th
    out.append(make_cylinder(cx, cz, 0.09, 3.0, "F5F5F5", bottom=top))
    out.append(make_box(cx + 1.25, top + 2.1, cz, 2.3, 1.25, 0.12, flag_color))


def build_castle(spec: dict[str, Any]) -> list[MapObject]:
    center = spec.get("center", spec.get("centro", [0, 0]))
    if isinstance(center, dict):
        cx, cz = _as_float(center.get("x", 0), 0), _as_float(center.get("z", 0), 0)
    else:
        vals = list(center)
        cx = _as_float(vals[0] if vals else 0, 0)
        cz = _as_float(vals[1] if len(vals) > 1 else 0, 0)

    size = _as_float(spec.get("size", spec.get("tamano", 36)), 36)
    wall_h = _as_float(spec.get("wall_height", spec.get("altura_muro", 6)), 6)
    thick = _as_float(spec.get("wall_thickness", spec.get("grosor_muro", 1.6)), 1.6)
    tower_r = _as_float(spec.get("tower_radius", spec.get("radio_torre", 3.2)), 3.2)
    tower_h = _as_float(spec.get("tower_height", spec.get("altura_torre", 9)), 9)
    gate_w = _as_float(spec.get("gate_width", spec.get("ancho_puerta", 6)), 6)
    keep_size = _as_float(spec.get("keep_size", spec.get("tamano_keep", 10)), 10)
    keep_h = _as_float(spec.get("keep_height", spec.get("altura_keep", 8)), 8)
    merlons = bool(spec.get("merlons", spec.get("almenas", True)))
    flags = bool(spec.get("flags", spec.get("banderas", True)))
    sign = bool(spec.get("sign", spec.get("cartel", True)))
    decor = bool(spec.get("decor", spec.get("decoracion", True)))
    gate_side = str(spec.get("gate_side", spec.get("lado_puerta", "south"))).lower()

    colors = _palette_colors(spec.get("palette", spec.get("paleta")))
    wall = _pick(colors, 0)
    trim = _pick(colors, 1)
    merlon = _pick(colors, 2)
    tower = _pick(colors, 3)
    band = _pick(colors, 4)
    roof = _pick(colors, 5)
    keep_body = _pick(colors, 6)
    keep_trim = _pick(colors, 1)
    flag_colors = [colors[(i + 2) % len(colors)] for i in range(4)]

    half = size / 2.0
    out: list[MapObject] = []

    # Muros perimetrales. El lado sur (o el elegido) lleva la puerta.
    south_z = half
    north_z = -half
    gate_half = min(gate_w / 2.0, half - thick)
    seg_len = half - gate_half

    if gate_side in ("south", "sur", "+z", "z+"):
        gate_z, gate_angle, other_z = south_z, 0.0, north_z
    elif gate_side in ("north", "norte", "-z", "z-"):
        gate_z, gate_angle, other_z = north_z, 180.0, south_z
    elif gate_side in ("east", "este", "+x", "x+"):
        gate_z, gate_angle, other_z = half, 90.0, -half
    else:
        gate_z, gate_angle, other_z = -half, 270.0, half

    # Norte y sur (o los dos lados Z)
    for z, is_gate in ((north_z, gate_side in ("north", "norte", "-z", "z-")),
                      (south_z, gate_side in ("south", "sur", "+z", "z+"))):
        if is_gate:
            if seg_len > 0.01:
                _add_wall_segment(out, -half, z, -gate_half, z, wall_h, thick, wall, trim, merlons, merlon)
                _add_wall_segment(out, gate_half, z, half, z, wall_h, thick, wall, trim, merlons, merlon)
        else:
            _add_wall_segment(out, -half, z, half, z, wall_h, thick, wall, trim, merlons, merlon)

    # Este y oeste
    _add_wall_segment(out, -half, -half, -half, half, wall_h, thick, wall, trim, merlons, merlon)
    _add_wall_segment(out, half, -half, half, half, wall_h, thick, wall, trim, merlons, merlon)

    # Torres esquineras
    for sx in (-1, 1):
        for sz in (-1, 1):
            _add_tower(
                out, cx + sx * half, cz + sz * half,
                tower_r, tower_h, tower, band, roof,
                roof=True, flag=flags,
                flag_color=flag_colors[(0 if sx < 0 else 1) + (0 if sz < 0 else 2)],
            )

    # Puerta: torres, dintel y reja decorativa
    gate_x = 0.0
    gate_z_abs = gate_z
    if gate_side in ("south", "sur", "+z", "z+"):
        gx1, gz1 = cx + gate_half + thick * 1.2, cz + gate_z_abs
        gx2, gz2 = cx - gate_half - thick * 1.2, cz + gate_z_abs
        gate_center = (cx, cz + gate_z_abs)
        lintel_size = (gate_w + thick * 2.4, 1.4, thick * 1.5)
    else:
        # Para simplificar, la puerta solo se modela en lados Z.
        gx1, gz1 = cx + gate_half + thick * 1.2, cz + gate_z_abs
        gx2, gz2 = cx - gate_half - thick * 1.2, cz + gate_z_abs
        gate_center = (cx, cz + gate_z_abs)
        lintel_size = (gate_w + thick * 2.4, 1.4, thick * 1.5)

    _add_tower(out, gx1, gz1, tower_r * 0.62, tower_h * 0.92, tower, band, roof,
               roof=True, flag=flags, flag_color=flag_colors[0])
    _add_tower(out, gx2, gz2, tower_r * 0.62, tower_h * 0.92, tower, band, roof,
               roof=True, flag=flags, flag_color=flag_colors[1])

    out.append(make_box(
        gate_center[0], wall_h - 0.7, gate_center[1],
        lintel_size[0], lintel_size[1], lintel_size[2], trim,
    ))
    # Reja decorativa (por encima de la altura de paso)
    bars = 5
    for i in range(bars):
        bx = gate_center[0] - gate_half + (i + 0.5) * (gate_w / bars)
        out.append(make_box(bx, wall_h - 1.5, gate_center[1], 0.16, 2.0, 0.16, "2C3E50"))
    for y in (wall_h - 2.1, wall_h - 1.35):
        out.append(make_box(gate_center[0], y, gate_center[1], gate_w, 0.14, 0.14, "2C3E50"))

    # Cartel sobre la puerta, con soportes y texto legible por ambas caras
    if sign:
        sign_y = wall_h + 2.2
        sign_w = min(gate_w * 1.8, size * 0.6)
        sign_z = gate_center[1] + thick * 0.9
        out.append(make_box(gate_center[0], sign_y, sign_z, sign_w, 2.2, 0.45, "F4D03F"))
        for sx in (-1, 1):
            out.append(make_box(
                gate_center[0] + sx * (sign_w / 2.0 - 0.45),
                sign_y - 1.1 - 0.55, sign_z,
                0.32, 1.1, 0.32, "2C3E50",
            ))
        sign_text = str(spec.get("sign_text", spec.get("texto_cartel", spec.get("name", "CASTILLO"))))
        for side, yaw in ((1, 0.0), (-1, 180.0)):
            out.append(make_text(
                gate_center[0], sign_y + 0.1, sign_z + side * 0.26,
                sign_text, "2C3E50", yaw=yaw, scale=(2, 2, 2),
            ))

    # Keep central sólido (sin interior)
    _add_keep(out, cx, cz, keep_size, keep_h, keep_body, keep_trim, roof, flag_colors[2])

    # Spawns en el patio, uno frente al otro
    if spec.get("spawns", spec.get("spawns", True)):
        out.append(make_spawn("spawn_a", cx, cz + half - gate_half - 4.0, y=0.0, yaw=180.0))
        out.append(make_spawn("spawn_b", cx, cz - half + 4.0, y=0.0, yaw=0.0))

    # Decoración colorida
    if decor:
        for i, (dx, dz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            out.append(make_box(
                cx + dx * (half * 0.55), 0.18, cz + dz * (half * 0.55),
                2.6, 0.36, 2.6, colors[(i + 3) % len(colors)],
            ))
        # Banderines exteriores
        for i in range(8):
            ang = (i / 8.0) * math.tau
            bx = cx + math.cos(ang) * (half + 5.0)
            bz = cz + math.sin(ang) * (half + 5.0)
            out.append(make_box(bx, 1.6, bz, 0.25, 3.2, 0.25, "F5F5F5"))
            out.append(make_box(bx + 0.7, 2.8, bz, 1.4, 0.8, 0.1, colors[i % len(colors)]))
        # Faroles exteriores
        for i, (dx, dz) in enumerate(((-1, 1), (1, 1))):
            out.append(make_light(cx + dx * (gate_half + 3.0), 3.2, cz + half + 3.0,
                                  color=colors[(i + 4) % len(colors)], rng=12.0, intensity=1.4))

    return out


def build_wall(spec: dict[str, Any]) -> list[MapObject]:
    out: list[MapObject] = []
    start = spec.get("from", spec.get("desde", [0, 0]))
    end = spec.get("to", spec.get("hasta", [10, 0]))
    if isinstance(start, dict):
        start = [start.get("x", 0), start.get("z", 0)]
    if isinstance(end, dict):
        end = [end.get("x", 0), end.get("z", 0)]
    height = _as_float(spec.get("height", spec.get("altura", 4)), 4)
    thick = _as_float(spec.get("thickness", spec.get("grosor", 1)), 1)
    color = normalize_color(spec.get("color", spec.get("col", "E8C46A")))
    trim = spec.get("trim_color", spec.get("color_trim"))
    trim = normalize_color(trim) if trim else None
    merlons = bool(spec.get("merlons", spec.get("almenas", True)))
    _add_wall_segment(out, float(start[0]), float(start[1]), float(end[0]), float(end[1]),
                      height, thick, color, trim, merlons, color)
    return out


def build_tower(spec: dict[str, Any]) -> list[MapObject]:
    center = spec.get("center", spec.get("centro", [0, 0]))
    if isinstance(center, dict):
        cx, cz = _as_float(center.get("x", 0), 0), _as_float(center.get("z", 0), 0)
    else:
        cx, cz = _as_float(center[0], 0), _as_float(center[1], 0)
    radius = _as_float(spec.get("radius", spec.get("radio", 3)), 3)
    height = _as_float(spec.get("height", spec.get("altura", 8)), 8)
    colors = _palette_colors(spec.get("palette", spec.get("paleta", C.DEFAULT_PALETTE)))
    body = normalize_color(spec.get("color", colors[3]))
    band = normalize_color(spec.get("band_color", colors[4]))
    roof = normalize_color(spec.get("roof_color", colors[5]))
    out: list[MapObject] = []
    _add_tower(out, cx, cz, radius, height, body, band, roof,
               roof=bool(spec.get("roof", True)), flag=bool(spec.get("flag", True)),
               flag_color=normalize_color(spec.get("flag_color", colors[0])))
    return out


def build_flag(spec: dict[str, Any]) -> list[MapObject]:
    pos = spec.get("position", spec.get("posicion", [0, 0]))
    if isinstance(pos, dict):
        x, z = _as_float(pos.get("x", 0), 0), _as_float(pos.get("z", 0), 0)
    else:
        x, z = _as_float(pos[0], 0), _as_float(pos[1], 0)
    height = _as_float(spec.get("height", spec.get("altura", 5)), 5)
    color = normalize_color(spec.get("color", "F1C40F"))
    out = [make_cylinder(x, z, 0.09, height, "F5F5F5")]
    out.append(make_box(x + 1.3, height - 0.8, z, 2.4, 1.3, 0.12, color))
    return out


def build_structure(spec: dict[str, Any]) -> list[MapObject]:
    stype = str(spec.get("type", spec.get("tipo", ""))).lower()
    if stype in ("castle", "castillo"):
        return build_castle(spec)
    if stype in ("grove", "grovestreet", "grove_street", "ganton"):
        import grove  # import perezoso para evitar ciclos
        return grove.build_grove_street(spec)
    if stype in ("island", "isla", "epstein", "little_st_james",
                 "little-st-james", "lsj"):
        import island  # import perezoso para evitar ciclos
        return island.build_epstein_island(spec)
    if stype in ("village", "pueblo", "faro", "caleta", "coastal_village"):
        import village  # import perezoso para evitar ciclos
        return village.build_faro_village(spec)
    if stype in ("wall", "muro", "muralla"):
        return build_wall(spec)
    if stype in ("tower", "torre"):
        return build_tower(spec)
    if stype in ("flag", "bandera", "banderin"):
        return build_flag(spec)
    if stype in ("box", "caja", "bloque", "block"):
        color = normalize_color(spec.get("color", spec.get("col", "FFFFFF")))
        pos = _as_vec3(spec.get("position", spec.get("pos", spec.get("posicion"))), (0, 0, 0))
        size = _as_vec3(spec.get("size", spec.get("scale", spec.get("escala"))), (1, 1, 1))
        rot = _as_vec3(spec.get("rotation", spec.get("rot", spec.get("rotacion"))), (0, 0, 0))
        return [make_box(pos[0], pos[1], pos[2], size[0], size[1], size[2], color, rot=rot)]
    if stype in ("cylinder", "cilindro"):
        r = _as_float(spec.get("radius", spec.get("radio", 1)), 1)
        h = _as_float(spec.get("height", spec.get("altura", 2)), 2)
        pos = _as_vec3(spec.get("position", spec.get("pos", spec.get("posicion"))), (0, 0, 0))
        return [make_cylinder(pos[0], pos[2], r, h, normalize_color(spec.get("color", "FFFFFF")), bottom=pos[1])]
    if stype in ("sphere", "esfera"):
        r = _as_float(spec.get("radius", spec.get("radio", 1)), 1)
        pos = _as_vec3(spec.get("position", spec.get("pos", spec.get("posicion"))), (0, 0, 0))
        return [make_sphere(pos[0], pos[1], pos[2], r, normalize_color(spec.get("color", "FFFFFF")))]
    raise MapError(f"estructura no soportada: {stype!r}")


# ---------------------------------------------------------------------------
# Especificaciones de objetos
# ---------------------------------------------------------------------------


def object_from_spec(spec: dict[str, Any]) -> MapObject:
    stype = str(spec.get("type", spec.get("tipo", ""))).strip()
    if not stype:
        raise MapError("objeto sin type")
    low = stype.lower()

    if low.startswith("prop:"):
        path = stype
        return MapObject(path, _as_vec3(spec.get("position", spec.get("pos", spec.get("posicion"))), (0, 0, 0)),
                         _as_vec3(spec.get("rotation", spec.get("rot", spec.get("rotacion"))), (0, 0, 0)),
                         _as_vec3(spec.get("scale", spec.get("escala", spec.get("size"))), (1, 1, 1)), {})

    if low in ("prop", "prefab", "objeto"):
        cat = spec.get("category", spec.get("categoria"))
        path = spec.get("path", spec.get("ruta", ""))
        if not path:
            name = spec.get("name", spec.get("nombre"))
            if not name:
                raise MapError("prop sin path/nombre")
            path = f"{cat}/{name}" if cat else str(name)
        obj = make_prop(
            path,
            *_as_vec3(spec.get("position", spec.get("pos", spec.get("posicion"))), (0, 0, 0)),
            yaw=_as_float(spec.get("yaw", 0), 0),
            scale=_as_vec3(spec.get("scale", spec.get("escala", spec.get("size"))), (1, 1, 1)),
        )
        return obj

    if low in ("spawn_a", "spawn_b", "custard", "shop"):
        pos = _as_vec3(spec.get("position", spec.get("pos", spec.get("posicion"))), (0, 0, 0))
        rot = _as_vec3(spec.get("rotation", spec.get("rot", spec.get("rotacion"))), (0, 0, 0))
        if "yaw" in spec:
            rot[1] = _as_float(spec.get("yaw"), rot[1])
        scale = _as_vec3(spec.get("scale", spec.get("escala")), (1, 1, 1))
        return MapObject(low, pos, rot, scale, {})

    if low in ("barrier", "killzone"):
        pos = _as_vec3(spec.get("position", spec.get("pos", spec.get("posicion"))), (0, 0, 0))
        rot = _as_vec3(spec.get("rotation", spec.get("rot", spec.get("rotacion"))), (0, 0, 0))
        scale = _as_vec3(spec.get("scale", spec.get("escala", spec.get("size"))), (10, 10, 1))
        return MapObject(low, pos, rot, scale, {})

    if low == "text":
        pos = _as_vec3(spec.get("position", spec.get("pos", spec.get("posicion"))), (0, 0, 0))
        rot = _as_vec3(spec.get("rotation", spec.get("rot", spec.get("rotacion"))), (0, 0, 0))
        scale = _as_vec3(spec.get("scale", spec.get("escala")), (1, 1, 1))
        text = str(spec.get("text", spec.get("texto", "")))[:MAX_TEXT]
        font = str(spec.get("font", spec.get("fuente", "Arial")))[:MAX_FONT]
        color = normalize_color(spec.get("color", spec.get("col", "FFFFFF"))) or "FFFFFF"
        return MapObject("text", pos, rot, scale, {"text": text, "font": font, "col": color})

    if low == "light":
        pos = _as_vec3(spec.get("position", spec.get("pos", spec.get("posicion"))), (0, 0, 0))
        color = normalize_color(spec.get("color", spec.get("col", "FFFFFF"))) or "FFFFFF"
        rng = _as_float(spec.get("range", spec.get("rango", 10)), 10)
        intensity = _as_float(spec.get("int", spec.get("intensity", spec.get("intensidad", 1))), 1)
        return make_light(pos[0], pos[1], pos[2], color, rng=rng, intensity=intensity)

    if low in ("block", "cylinder", "sphere", "prism", "wedge"):
        pos = _as_vec3(spec.get("position", spec.get("pos", spec.get("posicion"))), (0, 0, 0))
        rot = _as_vec3(spec.get("rotation", spec.get("rot", spec.get("rotacion"))), (0, 0, 0))
        settings = obj_settings_from_spec(spec)
        if "scale" in spec or "escala" in spec or "size" in spec or "tamano" in spec:
            scale = _as_vec3(spec.get("scale", spec.get("escala", spec.get("size", spec.get("tamano")))), (1, 1, 1))
        elif low == "cylinder":
            r = _as_float(spec.get("radius", spec.get("radio", 1)), 1)
            h = _as_float(spec.get("height", spec.get("altura", 2)), 2)
            scale = [r * 2, h / 2, r * 2]
        elif low == "sphere":
            r = _as_float(spec.get("radius", spec.get("radio", 1)), 1)
            scale = [r * 2, r * 2, r * 2]
        else:
            scale = _as_vec3(spec.get("scale", spec.get("escala")), (1, 1, 1))
        return MapObject(low, pos, rot, scale, settings)

    raise MapError(f"tipo de objeto no soportado: {stype!r}")


def obj_settings_from_spec(spec: dict[str, Any]) -> dict[str, Any]:
    settings: dict[str, Any] = {}
    if "col" in spec or "color" in spec:
        settings["col"] = normalize_color(spec.get("col", spec.get("color")))
    if "tex" in spec or "texture" in spec or "textura" in spec:
        tex = spec.get("tex", spec.get("texture", spec.get("textura")))
        if tex:
            settings["tex"] = str(tex)
    if "tile" in spec:
        settings["tile"] = _as_float(spec.get("tile"), 1)
    return settings


# ---------------------------------------------------------------------------
# Creación de mapas
# ---------------------------------------------------------------------------


def default_maps_dir() -> Path:
    here = Path(__file__).resolve().parent
    workspace = here.parent
    candidates = [
        workspace / "Slendytubbies3_REDACTED_Windows_v0.3.6a" / "User_Data" / "Custom Maps",
        workspace / "Slendytubbies3_REDACTED_Windows_v0.3.4a" / "User_Data" / "Custom Maps",
        Path.cwd() / "User_Data" / "Custom Maps",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def build_map_from_spec(spec: dict[str, Any]) -> ST3Map:
    name = spec.get("name", spec.get("nombre", "Mapa personalizado"))
    author = spec.get("author", spec.get("autor", "MCP Map Creator"))
    mapa = ST3Map(name=str(name), author=str(author))

    mapa.sky = str(spec.get("sky", spec.get("cielo", C.DEFAULT_SKY)))
    fog = spec.get("fog", spec.get("niebla", C.DEFAULT_FOG))
    if isinstance(fog, dict):
        color = fog.get("color", fog.get("rgb", [0.62, 0.68, 0.74]))
        density = fog.get("density", fog.get("densidad", 0.02))
        fog = list(color) + [density]
    if len(fog) == 3:
        fog = list(fog) + [0.02]
    mapa.fog = [float(v) for v in fog]

    ground = spec.get("ground", spec.get("suelo", C.DEFAULT_GROUND))
    if isinstance(ground, str):
        ground = {"texture": ground}
    mapa.ground = {
        "texture": str(ground.get("texture", ground.get("tex", "grass2"))),
        "size": _as_float(ground.get("size", ground.get("tamano", 600)), 600),
        "tile": _as_float(ground.get("tile", 4), 4),
    }

    monsters = spec.get("monsters", spec.get("monstruos"))
    if monsters is None:
        monster = spec.get("monster", spec.get("monstruo"))
        monsters = [monster] if monster else list(C.DEFAULT_MONSTERS)
    mapa.monsters = [str(m) for m in monsters if m]
    mapa.boss = str(spec.get("boss", spec.get("jefe", C.DEFAULT_BOSS)))
    mapa.ambience = str(spec.get("ambience", spec.get("ambiente", C.DEFAULT_AMBIENCE)))
    mapa.vehicles = bool(spec.get("vehicles", spec.get("vehiculos", False)))
    modes = spec.get("modes", spec.get("modos", ["all"]))
    mapa.modes = modes if isinstance(modes, list) else [str(modes)]

    objects: list[MapObject] = []
    # Spawns directos
    if "spawn" in spec or "spawn_a" in spec:
        spawn = spec.get("spawn", spec.get("spawn_a"))
        if isinstance(spawn, dict):
            pos = _as_vec3(spawn.get("position", spawn.get("pos", spawn.get("posicion"))), (0, 0, 0))
            yaw = _as_float(spawn.get("yaw", spawn.get("rotacion", 0)), 0)
            objects.append(make_spawn("spawn_a", pos[0], pos[2], y=pos[1], yaw=yaw))
        elif spawn is not None:
            pos = _as_vec3(spawn, (0, 0, 0))
            objects.append(make_spawn("spawn_a", pos[0], pos[2], y=pos[1]))
    if "spawn_b" in spec:
        spawn = spec.get("spawn_b")
        if isinstance(spawn, dict):
            pos = _as_vec3(spawn.get("position", spawn.get("pos", spawn.get("posicion"))), (0, 0, 0))
            yaw = _as_float(spawn.get("yaw", spawn.get("rotacion", 0)), 0)
            objects.append(make_spawn("spawn_b", pos[0], pos[2], y=pos[1], yaw=yaw))
        elif spawn is not None:
            pos = _as_vec3(spawn, (0, 0, 0))
            objects.append(make_spawn("spawn_b", pos[0], pos[2], y=pos[1]))

    # Estructuras de alto nivel
    for structure in spec.get("structures", spec.get("estructuras", [])) or []:
        objects.extend(build_structure(structure))

    # Objetos explícitos
    for obj_spec in spec.get("objects", spec.get("objetos", [])) or []:
        objects.append(object_from_spec(obj_spec))

    mapa.objects = objects
    return mapa


def save_map(mapa: ST3Map, path: str | os.PathLike[str], *, overwrite: bool = False) -> Path:
    p = Path(path)
    if p.exists() and not overwrite:
        raise MapError(f"el archivo ya existe: {p} (usa overwrite=true)")
    p.parent.mkdir(parents=True, exist_ok=True)
    text, warnings = serialize_map(mapa)  # type: ignore[misc]
    p.write_text(text, encoding="utf-8", newline="\n")
    return p


def create_map(spec: dict[str, Any], *, write: bool = True) -> dict[str, Any]:
    mapa = build_map_from_spec(spec)
    result = validate_map(mapa)
    result["map"] = mapa
    result["serialized"], ser_warnings = serialize_map(mapa)  # type: ignore[misc]
    result["warnings"].extend(ser_warnings)

    if write:
        out_dir = spec.get("out_dir", spec.get("directorio"))
        if out_dir:
            out_dir = Path(out_dir).expanduser()
        else:
            out_dir = default_maps_dir()
        filename = spec.get("filename", spec.get("archivo"))
        if not filename:
            filename = sanitize_filename(mapa.name) + ".txt"
        elif not str(filename).lower().endswith(".txt"):
            filename = sanitize_filename(filename) + ".txt"
        path = Path(out_dir) / str(filename)
        overwrite = bool(spec.get("overwrite", spec.get("sobrescribir", False)))
        saved = save_map(mapa, path, overwrite=overwrite)
        result["path"] = str(saved)
        result["filename"] = saved.name
    return result


# ---------------------------------------------------------------------------
# Previsualización ASCII
# ---------------------------------------------------------------------------


def preview_map(mapa: ST3Map, width: int = 72, height: int = 34) -> str:
    if not mapa.objects:
        return "(mapa sin objetos)"
    xs = [o.pos[0] for o in mapa.objects]
    zs = [o.pos[2] for o in mapa.objects]
    minx, maxx = min(xs), max(xs)
    minz, maxz = min(zs), max(zs)
    pad = max(2.0, max(maxx - minx, maxz - minz) * 0.06)
    minx -= pad; maxx += pad; minz -= pad; maxz += pad
    spanx = max(maxx - minx, 0.001)
    spanz = max(maxz - minz, 0.001)
    grid = [[" " for _ in range(width)] for _ in range(height)]

    def to_cell(x: float, z: float) -> tuple[int, int]:
        cx = int((x - minx) / spanx * (width - 1))
        cz = int((z - minz) / spanz * (height - 1))
        return max(0, min(width - 1, cx)), max(0, min(height - 1, cz))

    def char_for(obj: MapObject) -> str:
        if obj.type == "spawn_a":
            return "A"
        if obj.type == "spawn_b":
            return "B"
        if obj.type.startswith("prop:"):
            return "P"
        if obj.type == "text":
            return "T"
        if obj.type == "light":
            return "L"
        if obj.type in ("barrier", "killzone"):
            return "x"
        if obj.type == "cylinder":
            return "O"
        if obj.type == "sphere":
            return "o"
        if obj.type in ("prism", "wedge"):
            return "/"
        return "#"

    def world_half_extents(obj: MapObject) -> tuple[float, float]:
        sx = abs(float(obj.scale[0])) / 2.0
        sz = abs(float(obj.scale[2])) / 2.0
        yaw = math.radians(float(obj.rot[1]) if len(obj.rot) > 1 else 0.0)
        c, s = abs(math.cos(yaw)), abs(math.sin(yaw))
        return sx * c + sz * s, sx * s + sz * c

    # Dibujar primero estructuras grandes, luego detalles y spawns encima.
    order = sorted(mapa.objects, key=lambda o: (o.type in ("spawn_a", "spawn_b"), o.type == "light"))
    for obj in order:
        ch = char_for(obj)
        cx, cz = to_cell(obj.pos[0], obj.pos[2])
        # Para bloques grandes, pintar un área aproximada (con rotación Y).
        if obj.type == "block" and (obj.scale[0] >= 4 or obj.scale[2] >= 4):
            hx, hz = world_half_extents(obj)
            x0, z0 = to_cell(obj.pos[0] - hx, obj.pos[2] - hz)
            x1, z1 = to_cell(obj.pos[0] + hx, obj.pos[2] + hz)
            for gx in range(min(x0, x1), max(x0, x1) + 1):
                for gz in range(min(z0, z1), max(z0, z1) + 1):
                    if grid[gz][gx] == " ":
                        grid[gz][gx] = ch
        else:
            if grid[cz][cx] == " " or ch in "ABTL":
                grid[cz][cx] = ch

    lines = ["Vista superior (X horizontal, Z vertical):"]
    lines.append("    " + "".join(str((i // 10) % 10) for i in range(width)))
    for row in grid:
        lines.append("    " + "".join(row))
    lines.append("")
    lines.append("Leyenda: # bloque  O cilindro/torre  o esfera  / prisma  P prop  T texto  L luz  x barrier/killzone  A/B spawn")
    lines.append(f"Rango X: {minx:.1f}..{maxx:.1f}   Rango Z: {minz:.1f}..{maxz:.1f}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Listado e instalación
# ---------------------------------------------------------------------------


def list_maps(directory: str | os.PathLike[str] | None = None) -> list[dict[str, Any]]:
    directory = Path(directory) if directory else default_maps_dir()
    out: list[dict[str, Any]] = []
    if not directory.exists():
        return out
    for path in sorted(directory.glob("*.txt")):
        try:
            mapa = read_map(path)
            out.append({
                "file": path.name,
                "path": str(path),
                "name": mapa.name or path.stem,
                "author": mapa.author,
                "sky": mapa.sky,
                "objects": len(mapa.objects),
                "size_bytes": path.stat().st_size,
            })
        except Exception as exc:  # noqa: BLE001
            out.append({"file": path.name, "path": str(path), "error": str(exc)})
    return out


def delete_map(filename: str, directory: str | os.PathLike[str] | None = None) -> Path:
    directory = Path(directory) if directory else default_maps_dir()
    path = directory / filename
    if not path.exists():
        raise MapError(f"no existe: {path}")
    path.unlink()
    return path


# ---------------------------------------------------------------------------
# Autotest
# ---------------------------------------------------------------------------


def self_test(example_dir: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    here = Path(__file__).resolve().parent
    example_dir = Path(example_dir) if example_dir else here
    report: dict[str, Any] = {"examples": [], "castle": {}, "ok": True}

    for path in sorted(example_dir.glob("*.txt")):
        if path.name.lower().startswith("colorful_castle"):
            continue
        try:
            mapa = read_map(path)
            report["examples"].append({
                "file": path.name,
                "ok": True,
                "objects": len(mapa.objects),
                "name": mapa.name,
                "sky": mapa.sky,
                "monsters": mapa.monsters,
            })
        except Exception as exc:  # noqa: BLE001
            report["examples"].append({"file": path.name, "ok": False, "error": str(exc)})
            report["ok"] = False

    castle_spec = {
        "name": "Autotest Castle",
        "author": "MCP Map Creator",
        "structures": [{"type": "castle", "palette": "rainbow"}],
    }
    result = create_map(castle_spec, write=False)
    report["castle"] = {
        "ok": result["ok"],
        "errors": result["errors"],
        "warnings": result["warnings"][:10],
        "stats": result["stats"],
    }
    if not result["ok"]:
        report["ok"] = False

    # Round-trip: serializar -> parsear -> comparar.
    try:
        text = result["serialized"]
        parsed = parse_map(text)
        same_count = len(parsed.objects) == len(result["map"].objects)
        same_name = parsed.name == result["map"].name
        report["roundtrip"] = {"ok": same_count and same_name, "objects": len(parsed.objects)}
        if not (same_count and same_name):
            report["ok"] = False
    except Exception as exc:  # noqa: BLE001
        report["roundtrip"] = {"ok": False, "error": str(exc)}
        report["ok"] = False

    # Autotest específico de Grove Street (mapa grande, muchas primitivas).
    grove_spec = {
        "name": "Autotest Grove Street",
        "author": "MCP Map Creator",
        "structures": [{"type": "grove", "center": [0, 0]}],
    }
    try:
        grove = create_map(grove_spec, write=False)
        report["grove"] = {
            "ok": grove["ok"],
            "errors": grove["errors"],
            "warnings": grove["warnings"][:10],
            "stats": grove["stats"],
        }
        parsed_grove = parse_map(grove["serialized"])
        report["grove_roundtrip"] = {
            "ok": len(parsed_grove.objects) == len(grove["map"].objects),
            "objects": len(parsed_grove.objects),
        }
        if not grove["ok"] or not report["grove_roundtrip"]["ok"]:
            report["ok"] = False
    except Exception as exc:  # noqa: BLE001
        report["grove"] = {"ok": False, "error": str(exc)}
        report["ok"] = False

    # Autotest específico de la isla de Epstein.
    island_spec = {
        "name": "Autotest Isla de Epstein",
        "author": "MCP Map Creator",
        "ground": {"texture": "none", "size": 560},
        "structures": [{"type": "island", "center": [0, 0]}],
    }
    try:
        island = create_map(island_spec, write=False)
        report["island"] = {
            "ok": island["ok"],
            "errors": island["errors"],
            "warnings": island["warnings"][:10],
            "stats": island["stats"],
        }
        parsed_island = parse_map(island["serialized"])
        report["island_roundtrip"] = {
            "ok": len(parsed_island.objects) == len(island["map"].objects),
            "objects": len(parsed_island.objects),
        }
        if not island["ok"] or not report["island_roundtrip"]["ok"]:
            report["ok"] = False
    except Exception as exc:  # noqa: BLE001
        report["island"] = {"ok": False, "error": str(exc)}
        report["ok"] = False

    return report


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(self_test(), indent=2, ensure_ascii=False))
