#!/usr/bin/env python3
"""CLI directa para crear/validar mapas de Slendytubbies 3 v0.3.6a.

Ejemplos:
    python3 cli.py format
    python3 cli.py catalog --category palettes
    python3 cli.py castle --name "Castillo Colorido" --palette rainbow
    python3 cli.py create spec.json
    python3 cli.py validate "Castillo Colorido.txt"
    python3 cli.py preview "Castillo Colorido.txt"
    python3 cli.py pack
    python3 cli.py list
    python3 cli.py self-test
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    import st3map as S
    import catalog_data as C
    import server as SRV
    import texture_catalog as T
except ImportError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import st3map as S  # type: ignore
    import catalog_data as C  # type: ignore
    import server as SRV  # type: ignore
    import texture_catalog as T  # type: ignore


def print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def cmd_format(_args: argparse.Namespace) -> int:
    result = SRV.tool_get_map_format({})
    print_json(json.loads(result["content"][0]["text"]))
    return 0 if not result["isError"] else 1


def cmd_catalog(args: argparse.Namespace) -> int:
    result = SRV.tool_list_catalog({"category": args.category})
    data = json.loads(result["content"][0]["text"])
    print_json(data)
    return 0 if not result["isError"] else 1


def cmd_textures(args: argparse.Namespace) -> int:
    if args.recommended:
        data = {
            "version": T.version(),
            "recommended": T.recommended(),
            "categories": T.categories(),
        }
    else:
        items = T.search(args.query, args.category, args.limit)
        data = {
            "version": T.version(),
            "category": args.category or None,
            "query": args.query or None,
            "count": len(items),
            "textures": items,
        }
    print_json(data)
    return 0


def cmd_castle(args: argparse.Namespace) -> int:
    spec: dict[str, Any] = {
        "name": args.name,
        "author": args.author,
        "sky": args.sky,
        "ground": {"texture": args.ground, "size": args.ground_size, "tile": args.tile},
        "structures": [
            {
                "type": "castle",
                "palette": args.palette,
                "size": args.size,
                "center": [args.center_x, args.center_z],
                "sign_text": args.sign_text or args.name.upper()[:24],
                "merlons": not args.no_merlons,
                "flags": not args.no_flags,
                "sign": not args.no_sign,
                "decor": not args.no_decor,
            }
        ],
    }
    if args.monsters:
        spec["monsters"] = [m.strip() for m in args.monsters.split(",") if m.strip()]
    if args.boss:
        spec["boss"] = args.boss
    if args.filename:
        spec["filename"] = args.filename
    if args.out_dir:
        spec["out_dir"] = args.out_dir
    spec["overwrite"] = args.overwrite

    try:
        result = S.create_map(spec, write=True)
    except S.MapError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Mapa:      {result.get('path')}")
    print(f"Objetos:   {result['stats']['object_count']}")
    print(f"Validación: {'OK' if result['ok'] else 'CON ERRORES'}")
    for warning in result["warnings"]:
        print(f"  aviso: {warning}")
    for error in result["errors"]:
        print(f"  error: {error}")
    if args.preview:
        print()
        print(S.preview_map(result["map"]))
    return 0 if result["ok"] else 1


def _load_spec(path: str) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise S.MapError("la especificación debe ser un objeto JSON")
    return data


def cmd_create(args: argparse.Namespace) -> int:
    try:
        spec = _load_spec(args.spec_file)
    except (OSError, json.JSONDecodeError, S.MapError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.out_dir:
        spec["out_dir"] = args.out_dir
    if args.filename:
        spec["filename"] = args.filename
    if args.overwrite:
        spec["overwrite"] = True
    try:
        result = S.create_map(spec, write=True)
    except S.MapError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print_json({
        "ok": result["ok"],
        "path": result.get("path"),
        "object_count": result["stats"]["object_count"],
        "errors": result["errors"],
        "warnings": result["warnings"],
    })
    if args.preview:
        print(S.preview_map(result["map"]))
    return 0 if result["ok"] else 1


def cmd_validate(args: argparse.Namespace) -> int:
    path = SRV.resolve_map_path(args.file, args.directory)
    if not path.exists():
        print(f"ERROR: no existe {path}", file=sys.stderr)
        return 1
    try:
        mapa = S.read_map(path)
        report = S.validate_map(mapa, strict=args.strict)
    except S.MapError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    report["path"] = str(path)
    report["summary"] = SRV.map_summary(mapa)
    print_json(report)
    return 0 if report["ok"] else 1


def cmd_read(args: argparse.Namespace) -> int:
    path = SRV.resolve_map_path(args.file, args.directory)
    if not path.exists():
        print(f"ERROR: no existe {path}", file=sys.stderr)
        return 1
    mapa = S.read_map(path)
    data = SRV.map_to_json(mapa, include_objects=args.objects)
    data["path"] = str(path)
    print_json(data)
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    maps = S.list_maps(args.directory)
    print(f"Carpeta: {args.directory or S.default_maps_dir()}")
    if not maps:
        print("(sin mapas)")
        return 0
    for item in maps:
        if "error" in item:
            print(f"  ! {item['file']}: {item['error']}")
        else:
            print(f"  {item['file']}: {item['name']!r} por {item['author']!r}, "
                  f"{item['objects']} objetos, cielo {item['sky']}")
    return 0


def cmd_preview(args: argparse.Namespace) -> int:
    path = SRV.resolve_map_path(args.file, args.directory)
    if not path.exists():
        print(f"ERROR: no existe {path}", file=sys.stderr)
        return 1
    mapa = S.read_map(path)
    print(S.preview_map(mapa, width=args.width, height=args.height))
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    path = SRV.resolve_map_path(args.file, args.directory)
    if not path.exists():
        print(f"ERROR: no existe {path}", file=sys.stderr)
        return 1
    if not args.yes:
        answer = input(f"¿Borrar {path}? [s/N] ").strip().lower()
        if answer not in ("s", "si", "sí", "y", "yes"):
            print("Cancelado.")
            return 1
    path.unlink()
    print(f"Borrado: {path}")
    return 0


def cmd_append(args: argparse.Namespace) -> int:
    path = SRV.resolve_map_path(args.file, args.directory)
    if not path.exists():
        print(f"ERROR: no existe {path}", file=sys.stderr)
        return 1
    mapa = S.read_map(path)
    try:
        if args.spec_file:
            spec = _load_spec(args.spec_file)
            for structure in spec.get("structures", []) or []:
                mapa.objects.extend(S.build_structure(structure))
            for obj_spec in spec.get("objects", []) or []:
                mapa.objects.append(S.object_from_spec(obj_spec))
        else:
            print("ERROR: indica --spec-file", file=sys.stderr)
            return 1
    except (S.MapError, OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    report = S.validate_map(mapa)
    S.save_map(mapa, path, overwrite=True)
    print_json({
        "ok": report["ok"],
        "path": str(path),
        "object_count": len(mapa.objects),
        "errors": report["errors"],
        "warnings": report["warnings"],
    })
    return 0 if report["ok"] else 1


def cmd_grove(args: argparse.Namespace) -> int:
    spec: dict[str, Any] = {
        "name": args.name,
        "author": args.author,
        "sky": args.sky,
        "fog": [0.72, 0.78, 0.66, 0.012],
        "ground": {"texture": args.ground, "size": args.ground_size, "tile": args.tile},
        "monsters": [m.strip() for m in (args.monsters or "tinkywinky").split(",") if m.strip()],
        "boss": args.boss or "none",
        "ambience": "none",
        "vehicles": False,
        "structures": [{
            "type": "grove",
            "center": [args.center_x, args.center_z],
        }],
        "filename": args.filename or "Grove Street.txt",
        "overwrite": args.overwrite,
    }
    if args.out_dir:
        spec["out_dir"] = args.out_dir
    try:
        result = S.create_map(spec, write=True)
    except S.MapError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Mapa:       {result.get('path')}")
    print(f"Objetos:    {result['stats']['object_count']}")
    print(f"Validación: {'OK' if result['ok'] else 'CON ERRORES'}")
    for warning in result["warnings"]:
        print(f"  aviso: {warning}")
    for error in result["errors"]:
        print(f"  error: {error}")
    if args.preview:
        print()
        print(S.preview_map(result["map"]))

    if args.render:
        import viewer as V  # import perezoso: solo hace falta para renderizar
        png = args.png or str(
            Path("/tmp/opencode/st3_renders")
            / (S.sanitize_filename(args.name) + "_" + args.view + ".png")
        )
        info = V.render_to_file(
            result["map"], png, view=args.view, width=args.width,
            height=args.height, labels=not args.no_labels, grid=args.grid,
        )
        print(f"Render:     {info['png']} ({info['bytes']} bytes, {info['view']})")
        if args.ansi:
            from viewer import to_ansi
            print(to_ansi(V.render_map(
                result["map"], view=args.view, width=max(500, args.cols * 6),
                height=max(300, args.rows * 6), labels=True, grid=args.grid,
            ), cols=args.cols, rows=args.rows))
    return 0 if result["ok"] else 1


def cmd_island(args: argparse.Namespace) -> int:
    spec: dict[str, Any] = {
        "name": args.name,
        "author": args.author,
        "sky": args.sky,
        "fog": [0.70, 0.82, 0.88, 0.010],
        "ground": {"texture": args.ground, "size": args.ground_size,
                   "tile": args.tile},
        "monsters": [m.strip() for m in (args.monsters or "tinkywinky").split(",") if m.strip()],
        "boss": args.boss or "none",
        "ambience": "none",
        "vehicles": args.vehicles,
        "structures": [{
            "type": "island",
            "center": [args.center_x, args.center_z],
        }],
        "filename": args.filename or "Isla de Epstein.txt",
        "overwrite": args.overwrite,
    }
    if args.out_dir:
        spec["out_dir"] = args.out_dir
    try:
        result = S.create_map(spec, write=True)
    except S.MapError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Mapa:       {result.get('path')}")
    print(f"Objetos:    {result['stats']['object_count']}")
    print(f"Validación: {'OK' if result['ok'] else 'CON ERRORES'}")
    for warning in result["warnings"]:
        print(f"  aviso: {warning}")
    for error in result["errors"]:
        print(f"  error: {error}")
    if args.preview:
        print()
        print(S.preview_map(result["map"]))

    if args.render:
        import viewer as V  # import perezoso: solo hace falta para renderizar
        png = args.png or str(
            Path("/tmp/opencode/st3_renders")
            / (S.sanitize_filename(args.name) + "_" + args.view + ".png")
        )
        info = V.render_to_file(
            result["map"], png, view=args.view, width=args.width,
            height=args.height, labels=not args.no_labels, grid=args.grid,
        )
        print(f"Render:     {info['png']} ({info['bytes']} bytes, {info['view']})")
        if args.ansi:
            from viewer import to_ansi
            print(to_ansi(V.render_map(
                result["map"], view=args.view, width=max(500, args.cols * 6),
                height=max(300, args.rows * 6), labels=True, grid=args.grid,
            ), cols=args.cols, rows=args.rows))
    return 0 if result["ok"] else 1


def cmd_village(args: argparse.Namespace) -> int:
    spec: dict[str, Any] = {
        "name": args.name,
        "author": args.author,
        "sky": args.sky,
        "fog": [0.68, 0.76, 0.80, 0.012],
        "ground": {"texture": args.ground, "size": args.ground_size,
                   "tile": args.tile},
        "monsters": [m.strip() for m in (args.monsters or "tinkywinky").split(",") if m.strip()],
        "boss": args.boss or "none",
        "ambience": "none",
        "vehicles": args.vehicles,
        "structures": [{
            "type": "village",
            "center": [args.center_x, args.center_z],
        }],
        "filename": args.filename or "Caleta del Faro.txt",
        "overwrite": args.overwrite,
    }
    if args.out_dir:
        spec["out_dir"] = args.out_dir
    try:
        result = S.create_map(spec, write=True)
    except S.MapError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Mapa:       {result.get('path')}")
    print(f"Objetos:    {result['stats']['object_count']}")
    print(f"Validación: {'OK' if result['ok'] else 'CON ERRORES'}")
    for warning in result["warnings"]:
        print(f"  aviso: {warning}")
    for error in result["errors"]:
        print(f"  error: {error}")
    if args.preview:
        print()
        print(S.preview_map(result["map"]))

    if args.render:
        import viewer as V  # import perezoso: solo hace falta para renderizar
        png = args.png or str(
            Path("/tmp/opencode/st3_renders")
            / (S.sanitize_filename(args.name) + "_" + args.view + ".png")
        )
        info = V.render_to_file(
            result["map"], png, view=args.view, width=args.width,
            height=args.height, labels=not args.no_labels, grid=args.grid,
        )
        print(f"Render:     {info['png']} ({info['bytes']} bytes, {info['view']})")
        if args.ansi:
            from viewer import to_ansi
            print(to_ansi(V.render_map(
                result["map"], view=args.view, width=max(500, args.cols * 6),
                height=max(300, args.rows * 6), labels=True, grid=args.grid,
            ), cols=args.cols, rows=args.rows))
    return 0 if result["ok"] else 1


def cmd_render(args: argparse.Namespace) -> int:
    import viewer as V  # import perezoso
    argv: list[str] = []
    if args.file:
        argv.append(args.file)
    if args.spec:
        argv += ["--spec", args.spec]
    if not args.file and not args.spec:
        print("ERROR: indica un mapa .txt o --spec spec.json", file=sys.stderr)
        return 1
    argv += ["--view", args.view]
    if args.png:
        argv += ["--png", args.png]
    if args.ansi:
        argv += ["--ansi", "--cols", str(args.cols), "--rows", str(args.rows)]
    if args.width:
        argv += ["--width", str(args.width)]
    if args.height:
        argv += ["--height", str(args.height)]
    if args.zoom != 1.0:
        argv += ["--zoom", str(args.zoom)]
    if args.center:
        argv += ["--center", args.center]
    if args.grid:
        argv.append("--grid")
    if args.no_labels:
        argv.append("--no-labels")
    if args.no_title:
        argv.append("--no-title")
    if args.json:
        argv.append("--json")
    for label in args.label or []:
        argv += ["--label", label]
    return V.main(argv)


def cmd_pack(args: argparse.Namespace) -> int:
    import pack_maps as PK  # import perezoso
    argv: list[str] = list(args.keys or [])
    if args.list:
        argv.append("--list")
    if args.images_only:
        argv.append("--images-only")
    if args.json:
        argv.append("--json")
    return PK.main(argv)


def cmd_self_test(args: argparse.Namespace) -> int:
    report = S.self_test(args.directory)
    print_json(report)
    return 0 if report["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="st3map",
        description="Creador de mapas personalizados para Slendytubbies 3 v0.3.6a",
    )
    subs = parser.add_subparsers(dest="command", required=True)

    p = subs.add_parser("format", help="Muestra el esquema del formato")
    p.set_defaults(func=cmd_format)

    p = subs.add_parser("catalog", help="Muestra valores verificados")
    p.add_argument("--category", default="all")
    p.set_defaults(func=cmd_catalog)

    p = subs.add_parser("textures", help="Busca texturas naturales verificadas")
    p.add_argument("--query", default="", help="texto a buscar en el nombre")
    p.add_argument("--category", default="", help="suelo, piedra, madera, muro, metal...")
    p.add_argument("--limit", type=int, default=80)
    p.add_argument("--recommended", action="store_true",
                   help="Muestra atajos de materiales por uso")
    p.set_defaults(func=cmd_textures)

    p = subs.add_parser("castle", help="Crea un castillo exterior colorido en un comando")
    p.add_argument("--name", default="Castillo Colorido")
    p.add_argument("--author", default="MCP Map Creator")
    p.add_argument("--palette", default="rainbow",
                   help="rainbow, candy, royal, forest, pastel o lista hex separada por comas")
    p.add_argument("--size", type=float, default=36.0)
    p.add_argument("--center-x", type=float, default=0.0)
    p.add_argument("--center-z", type=float, default=0.0)
    p.add_argument("--sky", default="day", choices=C.SKIES)
    p.add_argument("--ground", default="grass2", choices=C.GROUNDS)
    p.add_argument("--ground-size", type=float, default=600.0)
    p.add_argument("--tile", type=float, default=4.0)
    p.add_argument("--monsters", default=None, help="lista separada por comas")
    p.add_argument("--boss", default=None)
    p.add_argument("--sign-text", default=None)
    p.add_argument("--filename", default=None)
    p.add_argument("--out-dir", default=None)
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--no-merlons", action="store_true")
    p.add_argument("--no-flags", action="store_true")
    p.add_argument("--no-sign", action="store_true")
    p.add_argument("--no-decor", action="store_true")
    p.add_argument("--preview", action="store_true")
    p.set_defaults(func=cmd_castle)

    p = subs.add_parser("grove", help="Crea Grove Street (GTA San Andreas) en un comando")
    p.add_argument("--name", default="Grove Street")
    p.add_argument("--author", default="MCP Map Creator")
    p.add_argument("--sky", default="day", choices=C.SKIES)
    p.add_argument("--ground", default="grass2", choices=C.GROUNDS)
    p.add_argument("--ground-size", type=float, default=700.0)
    p.add_argument("--tile", type=float, default=4.0)
    p.add_argument("--center-x", type=float, default=0.0)
    p.add_argument("--center-z", type=float, default=0.0)
    p.add_argument("--monsters", default="tinkywinky")
    p.add_argument("--boss", default="none")
    p.add_argument("--filename", default="Grove Street.txt")
    p.add_argument("--out-dir", default=None)
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--preview", action="store_true", help="Vista ASCII cenital del mapa")
    p.add_argument("--render", action="store_true", help="Exportar PNG de verificación")
    p.add_argument("--ansi", action="store_true", help="Dibujar también en la terminal")
    p.add_argument("--view", choices=["iso", "top"], default="iso")
    p.add_argument("--width", type=int, default=1500)
    p.add_argument("--height", type=int, default=1000)
    p.add_argument("--cols", type=int, default=100)
    p.add_argument("--rows", type=int, default=44)
    p.add_argument("--png", default=None)
    p.add_argument("--grid", action="store_true")
    p.add_argument("--no-labels", action="store_true")
    p.set_defaults(func=cmd_grove)

    p = subs.add_parser("island", help="Crea la Isla de Epstein (Little St. James) en un comando")
    p.add_argument("--name", default="Isla de Epstein")
    p.add_argument("--author", default="MCP Map Creator")
    p.add_argument("--sky", default="day", choices=C.SKIES)
    p.add_argument("--ground", default="none", choices=C.GROUNDS)
    p.add_argument("--ground-size", type=float, default=560.0)
    p.add_argument("--tile", type=float, default=4.0)
    p.add_argument("--center-x", type=float, default=0.0)
    p.add_argument("--center-z", type=float, default=0.0)
    p.add_argument("--monsters", default="tinkywinky")
    p.add_argument("--boss", default="none")
    p.add_argument("--vehicles", dest="vehicles", action="store_true",
                   default=True, help="Vehículos activados (por defecto)")
    p.add_argument("--no-vehicles", dest="vehicles", action="store_false",
                   help="Desactiva los vehículos")
    p.add_argument("--filename", default="Isla de Epstein.txt")
    p.add_argument("--out-dir", default=None)
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--preview", action="store_true", help="Vista ASCII cenital del mapa")
    p.add_argument("--render", action="store_true", help="Exportar PNG de verificación")
    p.add_argument("--ansi", action="store_true", help="Dibujar también en la terminal")
    p.add_argument("--view", choices=["iso", "top"], default="iso")
    p.add_argument("--width", type=int, default=1500)
    p.add_argument("--height", type=int, default=1000)
    p.add_argument("--cols", type=int, default=100)
    p.add_argument("--rows", type=int, default=44)
    p.add_argument("--png", default=None)
    p.add_argument("--grid", action="store_true")
    p.add_argument("--no-labels", action="store_true")
    p.set_defaults(func=cmd_island)

    p = subs.add_parser("village", help="Crea Caleta del Faro (pueblo con texturas naturales)")
    p.add_argument("--name", default="Caleta del Faro")
    p.add_argument("--author", default="MCP Map Creator")
    p.add_argument("--sky", default="day", choices=C.SKIES)
    p.add_argument("--ground", default="none", choices=C.GROUNDS)
    p.add_argument("--ground-size", type=float, default=330.0)
    p.add_argument("--tile", type=float, default=4.0)
    p.add_argument("--center-x", type=float, default=0.0)
    p.add_argument("--center-z", type=float, default=0.0)
    p.add_argument("--monsters", default="tinkywinky")
    p.add_argument("--boss", default="none")
    p.add_argument("--vehicles", dest="vehicles", action="store_true",
                   default=False, help="Activa los vehículos")
    p.add_argument("--no-vehicles", dest="vehicles", action="store_false",
                   help="Desactiva los vehículos (por defecto)")
    p.add_argument("--filename", default="Caleta del Faro.txt")
    p.add_argument("--out-dir", default=None)
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--preview", action="store_true", help="Vista ASCII cenital del mapa")
    p.add_argument("--render", action="store_true", help="Exportar PNG de verificación")
    p.add_argument("--ansi", action="store_true", help="Dibujar también en la terminal")
    p.add_argument("--view", choices=["iso", "top"], default="iso")
    p.add_argument("--width", type=int, default=1500)
    p.add_argument("--height", type=int, default=1000)
    p.add_argument("--cols", type=int, default=100)
    p.add_argument("--rows", type=int, default=44)
    p.add_argument("--png", default=None)
    p.add_argument("--grid", action="store_true")
    p.add_argument("--no-labels", action="store_true")
    p.set_defaults(func=cmd_village)

    p = subs.add_parser("render", help="Renderiza un mapa a PNG/ANSI (visor local)")
    p.add_argument("file", nargs="?", default=None)
    p.add_argument("--spec", default=None, help="Especificación JSON en lugar de un mapa")
    p.add_argument("--view", choices=["iso", "top"], default="iso")
    p.add_argument("--png", default=None)
    p.add_argument("--ansi", action="store_true")
    p.add_argument("--cols", type=int, default=100)
    p.add_argument("--rows", type=int, default=44)
    p.add_argument("--width", type=int, default=1200)
    p.add_argument("--height", type=int, default=800)
    p.add_argument("--zoom", type=float, default=1.0)
    p.add_argument("--center", default=None, help="Centro de cámara 'x,z'")
    p.add_argument("--label", action="append", default=[], help="Etiqueta 'x,z,texto'")
    p.add_argument("--grid", action="store_true")
    p.add_argument("--no-labels", action="store_true")
    p.add_argument("--no-title", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_render)

    p = subs.add_parser("create", help="Crea un mapa desde un JSON de especificación")
    p.add_argument("spec_file")
    p.add_argument("--filename", default=None)
    p.add_argument("--out-dir", default=None)
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--preview", action="store_true")
    p.set_defaults(func=cmd_create)

    p = subs.add_parser("validate", help="Valida un mapa")
    p.add_argument("file")
    p.add_argument("--directory", default=None)
    p.add_argument("--strict", action="store_true")
    p.set_defaults(func=cmd_validate)

    p = subs.add_parser("read", help="Lee un mapa y muestra su estructura")
    p.add_argument("file")
    p.add_argument("--directory", default=None)
    p.add_argument("--objects", action="store_true", help="Incluir todos los objetos")
    p.set_defaults(func=cmd_read)

    p = subs.add_parser("list", help="Lista mapas instalados")
    p.add_argument("--directory", default=None)
    p.set_defaults(func=cmd_list)

    p = subs.add_parser("preview", help="Vista ASCII cenital")
    p.add_argument("file")
    p.add_argument("--directory", default=None)
    p.add_argument("--width", type=int, default=72)
    p.add_argument("--height", type=int, default=34)
    p.set_defaults(func=cmd_preview)

    p = subs.add_parser("delete", help="Borra un mapa")
    p.add_argument("file")
    p.add_argument("--directory", default=None)
    p.add_argument("--yes", action="store_true")
    p.set_defaults(func=cmd_delete)

    p = subs.add_parser("append", help="Añade objetos/estructuras a un mapa")
    p.add_argument("file")
    p.add_argument("--spec-file", required=True)
    p.add_argument("--directory", default=None)
    p.set_defaults(func=cmd_append)

    p = subs.add_parser("pack", help="Genera portada, vista superior y perspectiva de cada mapa")
    p.add_argument("keys", nargs="*", default=[], help="Claves: grove, castle (por defecto todas)")
    p.add_argument("--list", action="store_true", help="Lista los mapas configurados")
    p.add_argument("--images-only", action="store_true", help="No copia el .txt ni el LEEME")
    p.add_argument("--json", action="store_true", help="Salida JSON")
    p.set_defaults(func=cmd_pack)

    p = subs.add_parser("self-test", help="Autotest de parseo, creación y round-trip")
    p.add_argument("--directory", default=None)
    p.set_defaults(func=cmd_self_test)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
