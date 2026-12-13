#!/usr/bin/env python3
"""Empaqueta cada mapa creado con sus imágenes y su .txt.

Para cada mapa genera una carpeta dentro de ``maps/`` con:

  * ``portada.png``            portada tipo carátula de juego (vertical).
  * ``mapa_superior.png``      vista cenital de todo el mapa.
  * ``perspectiva_jugador.png`` vista en primera persona desde el spawn.
  * ``<Nombre>.txt``           el mapa listo para ``User_Data/Custom Maps``.
  * ``LEEME.txt``              ficha del mapa y cómo instalarlo.

Uso:
    python3 pack_maps.py                 # empaqueta todos los mapas configurados
    python3 pack_maps.py grove castle    # solo los indicados
    python3 pack_maps.py grove --list    # ver qué mapas hay configurados
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

try:
    import st3map as S
    import viewer as V
except ImportError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import st3map as S  # type: ignore
    import viewer as V  # type: ignore

ROOT = Path(__file__).resolve().parent
OUT_ROOT = ROOT / "maps"

# Cada entrada configura una carpeta y las tres imágenes.
MAPS: dict[str, dict[str, Any]] = {
    "grove": {
        "name": "Grove Street",
        "file": "Grove Street.txt",
        "folder": "Grove Street",
        "kicker": "SLENDYTUBBIES 3",
        "title": ["GROVE", "STREET"],
        "subtitle": "GANTON  ·  LOS SANTOS",
        "tagline": "EL BARRIO DE LA FAMILIA JOHNSON",
        "accent": (150, 214, 92),
        "cover": {"center": (-34.0, -16.0), "zoom": 2.35},
        "top": {"width": 1800, "height": 820, "labels": True},
        "first": {"eye": (60.0, 3.2, 4.0), "yaw": 265.0, "pitch": 4.0, "fov": 62.0},
        "facts": [
            "Recreación libre de Grove Street (GTA San Andreas).",
            "Cul-de-sac al este y overpass ferroviario al oeste.",
            "Casas de CJ, Ryder, Sweet y OG Loc, cancha y tienda 24/7.",
        ],
    },
    "island": {
        "name": "Isla de Epstein",
        "file": "Isla de Epstein.txt",
        "folder": "Isla de Epstein",
        "kicker": "SLENDYTUBBIES 3",
        "title": ["ISLA DE", "EPSTEIN"],
        "subtitle": "LITTLE ST. JAMES  ·  CARIBE",
        "tagline": "TEMPLO  ·  PLAYA ROSADA  ·  MUELLE",
        "accent": (74, 190, 208),
        "cover": {"center": (-64.0, 28.0), "zoom": 2.15},
        "top": {"width": 1500, "height": 1050, "labels": True,
                "center": (-16.0, -6.0), "zoom": 1.18},
        "first": {"eye": (-15.0, 2.4, -20.0), "yaw": 180.0, "pitch": -1.0,
                  "fov": 70.0},
        "facts": [
            "Recreación libre de Little St. James (islas Vírgenes, Caribe).",
            "Terreno, caminos, casas y vegetación con texturas naturales; colinas suaves.",
            "Templo accesible e iluminado sobre podio de piedra, con cripta y cámara secreta.",
            "Residencia, piscina, cabañas y casetas entrables; helipuerto con helicóptero.",
            "Parque infantil, playa rosada, pista de tenis, huevos de pascua y vehículos.",
        ],
    },
    "village": {
        "name": "Caleta del Faro",
        "file": "Caleta del Faro.txt",
        "folder": "Caleta del Faro",
        "kicker": "SLENDYTUBBIES 3",
        "title": ["CALETA", "DEL FARO"],
        "subtitle": "PUEBLO COSTERO  ·  TEXTURAS NATURALES",
        "tagline": "MUELLE  ·  PLAZA  ·  FARO",
        "accent": (214, 178, 116),
        "cover": {"center": (18.0, 8.0), "zoom": 2.45},
        "top": {"width": 1500, "height": 1050, "labels": True,
                "center": (12.0, 0.0), "zoom": 1.7},
        "first": {"eye": (58.0, 2.4, 34.0), "yaw": 250.0, "pitch": 1.0,
                  "fov": 64.0},
        "facts": [
            "Pueblo costero de demostración construido solo con texturas.",
            "Casas de piedra, ladrillo y madera con puerta e interior.",
            "Plaza con fuente, muelle de madera y faro sobre roca.",
        ],
    },
    "castle": {
        "name": "Castillo Colorido",
        "file": "Castillo Colorido.txt",
        "folder": "Castillo Colorido",
        "kicker": "SLENDYTUBBIES 3",
        "title": ["CASTILLO", "COLORIDO"],
        "subtitle": "UN REINO ARCOIRIS",
        "tagline": "PEQUEÑO  ·  EXTERIOR  ·  COLORIDO",
        "accent": (255, 190, 70),
        "cover": {"center": (0.0, 0.0), "zoom": 1.28, "ground": True},
        "top": {"width": 1400, "height": 1000, "labels": True},
        "first": {"eye": (0.0, 3.0, 46.0), "yaw": 180.0, "pitch": 2.0, "fov": 60.0},
        "facts": [
            "Castillo exterior con cuatro torres esquineras.",
            "Puerta sur con reja elevada, keep central y estandartes.",
            "Paleta arcoíris y decoración exterior.",
        ],
    },
}


def maps_dir() -> Path:
    return S.default_maps_dir()


def _center_text(text: str, scale: int, width: int) -> float:
    tw = max(0, len(text) * 6 * scale - scale)
    return (width - tw) / 2.0


def _fade_band(canvas: Any, y0: float, y1: float, rgb: tuple[int, int, int],
               alpha_top: int, alpha_bottom: int, steps: int = 240) -> None:
    """Degradado vertical de opacidad (sin bandas visibles)."""
    del steps
    canvas.overlay_vgradient(y0, y1, rgb, float(alpha_top), float(alpha_bottom))


def _cover(mapa: Any, cfg: dict[str, Any], out: Path) -> dict[str, Any]:
    width, height = 1000, 1400
    cover_cfg = cfg.get("cover", {})
    center = tuple(cover_cfg.get("center", (0.0, 0.0)))
    zoom = float(cover_cfg.get("zoom", 1.0))
    canvas = V.render_map(
        mapa,
        view="iso",
        width=width,
        height=height,
        center=center,  # type: ignore[arg-type]
        zoom=zoom,
        labels=False,
        title=False,
        lights=False,
        ground_plane=bool(cover_cfg.get("ground", False)),
    )

    # Viñeta superior e inferior para que el texto se lea bien.
    _fade_band(canvas, 0, 540, (8, 10, 14), 232, 0)
    _fade_band(canvas, 1110, height, (8, 10, 14), 0, 240)
    canvas.fill_rect(0, 0, width, 10, cfg["accent"])
    canvas.fill_rect(0, height - 8, width, height, cfg["accent"])

    kicker = " ".join(cfg["kicker"])
    V.draw_text(canvas, kicker, _center_text(kicker, 3, width), 96, 3,
                cfg["accent"], outline=(8, 10, 14))

    title = cfg["title"]
    title_scale = 12 if max(len(t) for t in title) <= 6 else 10
    y = 150
    for line in title:
        V.draw_text(canvas, line, _center_text(line, title_scale, width), y,
                    title_scale, (250, 250, 245), outline=(6, 8, 12))
        y += 7 * title_scale + 18

    # Línea de acento y subtítulo.
    line_w = 420
    canvas.fill_rect((width - line_w) / 2, y + 6, (width + line_w) / 2, y + 11,
                     cfg["accent"])
    sub = cfg["subtitle"]
    V.draw_text(canvas, sub, _center_text(sub, 3, width), y + 30, 3,
                (238, 242, 246))

    tag = cfg["tagline"]
    V.draw_text(canvas, tag, _center_text(tag, 2, width), y + 68, 2,
                (188, 198, 208))

    # Pie de portada.
    foot_y = 1218
    V.draw_text(canvas, "MAPA PERSONALIZADO", _center_text("MAPA PERSONALIZADO", 3, width),
                foot_y, 3, (250, 250, 245))
    info = f"{len(mapa.objects)} OBJETOS  ·  {mapa.modes and 'TODOS LOS MODOS' or 'MODO LIBRE'}"
    V.draw_text(canvas, info, _center_text(info, 2, width), foot_y + 34, 2,
                cfg["accent"])
    author = f"AUTOR: {mapa.author}".upper()
    V.draw_text(canvas, author, _center_text(author, 2, width), foot_y + 66, 2,
                (208, 216, 224))

    png = V.save_png(canvas, out / "portada.png")
    return {"path": str(png), "width": canvas.w, "height": canvas.h,
            "bytes": png.stat().st_size}


def _top(mapa: Any, cfg: dict[str, Any], out: Path) -> dict[str, Any]:
    opts = cfg.get("top", {})
    top_center = opts.get("center")
    canvas = V.render_map(
        mapa,
        view="top",
        width=int(opts.get("width", 1600)),
        height=int(opts.get("height", 1000)),
        labels=bool(opts.get("labels", True)),
        title=True,
        center=tuple(top_center) if top_center is not None else None,
        zoom=float(opts.get("zoom", 1.0)),
    )
    png = V.save_png(canvas, out / "mapa_superior.png")
    return {"path": str(png), "width": canvas.w, "height": canvas.h,
            "bytes": png.stat().st_size}


def _first(mapa: Any, cfg: dict[str, Any], out: Path) -> dict[str, Any]:
    opts = cfg.get("first", {})
    canvas = V.render_map(
        mapa,
        view="first",
        width=1600,
        height=900,
        eye=tuple(opts.get("eye", (0.0, 1.7, 0.0))),  # type: ignore[arg-type]
        yaw=float(opts.get("yaw", 0.0)),
        pitch=float(opts.get("pitch", 0.0)),
        fov=float(opts.get("fov", 74.0)),
        labels=False,
        title=False,
        lights=False,
        ground_plane=True,
    )
    png = V.save_png(canvas, out / "perspectiva_jugador.png")
    return {"path": str(png), "width": canvas.w, "height": canvas.h,
            "bytes": png.stat().st_size}


def _readme(mapa: Any, cfg: dict[str, Any], source: Path) -> str:
    lines = [
        cfg["name"],
        "=" * len(cfg["name"]),
        "",
        f"Autor: {mapa.author}",
        f"Objetos: {len(mapa.objects)}",
        f"Modos: {', '.join(mapa.modes) if mapa.modes else 'todos'}",
        f"Cielo: {mapa.sky}",
        "",
        "Contenido de esta carpeta",
        "-------------------------",
        "portada.png              Carátula del mapa.",
        "mapa_superior.png        Vista cenital completa.",
        "perspectiva_jugador.png  Vista en primera persona desde el spawn.",
        f"{source.name:<24} Mapa listo para el juego.",
        "",
        "Descripción",
        "-----------",
        *[f"- {fact}" for fact in cfg.get("facts", [])],
        "",
        "Cómo instalarlo",
        "---------------",
        "1. Copia el archivo .txt en:",
        "   Slendytubbies3/User_Data/Custom Maps/",
        "2. Abre el juego.",
        "3. MULTIPLAYER -> HOST GAME -> Map Name -> Custom Maps.",
        f"4. Elige 'Custom: {source.stem}' y pulsa START GAME.",
        "",
        "Si el juego estaba abierto al copiar el mapa, cierra y vuelve a abrir",
        "el menú para que aparezca en la lista.",
        "",
    ]
    return "\n".join(lines)


def pack(key: str, cfg: dict[str, Any], *, only_images: bool = False) -> dict[str, Any]:
    source = maps_dir() / cfg["file"]
    if not source.exists():
        raise FileNotFoundError(f"No existe el mapa: {source}")
    mapa = S.read_map(source)
    validation = S.validate_map(mapa)
    out = OUT_ROOT / cfg["folder"]
    out.mkdir(parents=True, exist_ok=True)

    images = {
        "portada": _cover(mapa, cfg, out),
        "mapa_superior": _top(mapa, cfg, out),
        "perspectiva": _first(mapa, cfg, out),
    }
    copied = None
    if not only_images:
        dest = out / source.name
        shutil.copy2(source, dest)
        copied = str(dest)
        (out / "LEEME.txt").write_text(_readme(mapa, cfg, source), encoding="utf-8")

    return {
        "key": key,
        "name": mapa.name,
        "folder": str(out),
        "objects": len(mapa.objects),
        "ok": validation["ok"],
        "errors": validation["errors"],
        "images": images,
        "map": copied,
    }


def write_index(_results: list[dict[str, Any]] | None = None) -> Path:
    """Reescribe el índice con todas las carpetas ya empaquetadas."""
    lines = [
        "# Mapas creados",
        "",
        "Cada carpeta contiene la portada, la vista superior, la perspectiva del",
        "jugador y el archivo `.txt` listo para instalar.",
        "",
        "| Mapa | Objetos | Carpeta |",
        "|---|---|---|",
    ]
    for cfg in MAPS.values():
        folder = OUT_ROOT / cfg["folder"]
        txt = folder / cfg["file"]
        if not (folder / "portada.png").exists() or not txt.exists():
            continue
        try:
            count = len(S.read_map(txt).objects)
        except Exception:  # noqa: BLE001
            count = "?"
        url = cfg["folder"].replace(" ", "%20")
        lines.append(f"| {cfg['name']} | {count} | [{cfg['folder']}]({url}/) |")
    lines.append("")
    path = OUT_ROOT / "INDICE.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Empaqueta mapas con imágenes y .txt")
    parser.add_argument("keys", nargs="*", default=[],
                        help="Mapas a empaquetar (por defecto todos)")
    parser.add_argument("--list", action="store_true", help="Lista los mapas configurados")
    parser.add_argument("--images-only", action="store_true", help="No copia el .txt ni el LEEME")
    parser.add_argument("--json", action="store_true", help="Salida JSON")
    args = parser.parse_args(argv)

    if args.list:
        for key, cfg in MAPS.items():
            print(f"{key:<8} {cfg['name']}  ->  maps/{cfg['folder']}")
        return 0

    keys = args.keys or list(MAPS.keys())
    results: list[dict[str, Any]] = []
    for key in keys:
        try:
            result = pack(key, MAPS[key], only_images=args.images_only)
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR {key}: {exc}", file=sys.stderr)
            return 1
        results.append(result)
        if not args.json:
            print(f"[{key}] {result['name']}: {result['objects']} objetos -> {result['folder']}")
            for label, info in result["images"].items():
                print(f"   {label:<14} {info['path']} ({info['bytes']} bytes)")

    index = write_index(results)
    if args.json:
        print(json.dumps({"ok": True, "results": results, "index": str(index)},
                         indent=2, ensure_ascii=False))
    else:
        print(f"Índice: {index}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
