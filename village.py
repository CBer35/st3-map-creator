#!/usr/bin/env python3
"""Generador de demostración: Caleta del Faro.

Mapa pequeño de pueblo costero construido **solo con texturas naturales**
verificadas (madera, piedra, ladrillo, teja, metal, arena, tierra, agua y
vegetación). Sirve como ejemplo de referencia para el estilo que debe seguir
el agente: nada de bloques de colores planos en superficies grandes.

Uso:
    python3 cli.py village --overwrite --preview
    python3 cli.py village --overwrite --render --view iso \
        --png /tmp/opencode/st3_renders/caleta.png
"""

from __future__ import annotations

import math

import st3map as S

BASE = 0.14

# Materiales verificados en textures.json.
GRASS = "Terrain_Grass_A"
GRASS2 = "Grass6"
SAND = "Sand_01"
SAND2 = "Sand_02"
DIRT = "Dirt_1A"
COBBLE = "Ground11B"
PAVE = "Pavement"
STONE = "TI_StoneWall_Dif"
STONE2 = "Stone2"
STONE3 = "Stone3"
ROCK = "Rock1"
ROCK2 = "Rock3"
ROCK3 = "Sandstone"
BRICK = "Bricks2"
BRICK2 = "Bricks3"
WOOD = "Wood1"
WOOD2 = "Wood2"
WOOD3 = "WoodFloor_A"
LOG = "LogWall_A"
TRIM = "WoodEnds_A"
ROOF = "Roof_A"
ROOF2 = "TI_Wood_Roof"
METAL = "Metal roof"
METAL2 = "Metal3"
METAL3 = "Metal4"
GLASS = "Glass_A"
FABRIC = "fabric 1"
FABRIC2 = "fabric 11"
CARPET = "carpet"
LEATHER = "Leather0042_2_S"
WATER = "Water_Deep"
TREE_BARK = "tree_d"
TREE_LEAF = "Tree_Tex"
BUSH = "BushA_A"
FERN = "FernA_A"
TUFT = "SGrass_01"
SNOW = "snow01"


def _local(cx: float, cz: float, yaw: float, lx: float, lz: float) -> tuple[float, float]:
    a = math.radians(yaw)
    return (cx + lx * math.cos(a) - lz * math.sin(a),
            cz + lx * math.sin(a) + lz * math.cos(a))


def _b(out, cx, cz, yaw, lx, ly, lz, sx, sy, sz, tex, tile=1.0,
       col=None) -> None:
    x, z = _local(cx, cz, yaw, lx, lz)
    out.append(S.make_box(x, BASE + ly, z, sx, sy, sz, col,
                          rot=(0, yaw, 0), tex=tex, tile=tile))


def _c(out, cx, cz, yaw, lx, ly, lz, radius, height, tex, tile=1.0,
       col=None) -> None:
    x, z = _local(cx, cz, yaw, lx, lz)
    out.append(S.make_cylinder(x, z, radius, height, col,
                               bottom=BASE + ly, rot=(0, yaw, 0),
                               tex=tex, tile=tile))


def _s(out, cx, cz, yaw, lx, ly, lz, radius, tex, tile=1.0,
       col=None) -> None:
    x, z = _local(cx, cz, yaw, lx, lz)
    out.append(S.make_sphere(x, BASE + ly, z, radius, col,
                             tex=tex, tile=tile))


def _text(out, x, y, z, value, color="F6F2E7", *, yaw=0.0,
          scale=(1.4, 1.4, 1.4)) -> None:
    out.append(S.make_text(x, y, z, value, color, yaw=yaw, scale=scale))


def _light(out, x, y, z, color="FFE3B0", rng=12.0, intensity=1.0) -> None:
    out.append(S.make_light(x, y, z, color, rng=rng, intensity=intensity))


def _path(out, points, width, tex, tile=1.5) -> None:
    for (x1, z1), (x2, z2) in zip(points, points[1:]):
        dx, dz = x2 - x1, z2 - z1
        length = math.hypot(dx, dz)
        if length < 0.01:
            continue
        yaw = math.degrees(math.atan2(dx, dz))
        cx, cz = (x1 + x2) / 2.0, (z1 + z2) / 2.0
        _b(out, cx, cz, yaw, 0, 0.015, 0, width, 0.05, length + 0.3,
           tex, tile=tile)


def _terrain(out) -> None:
    # Mar profundo y anillos de agua/arena alrededor de la isla.
    _b(out, 0, 0, 0, 0, -0.20, 0, 330, 0.10, 330, WATER, tile=40)
    _c(out, 0, 0, 0, 0, -0.18, 0, 112, 0.04, WATER, tile=18,
       col="6FC9CE")
    _c(out, 0, 0, 0, 0, -0.12, 0, 100, 0.06, SAND, tile=14)
    _c(out, 0, 0, 0, 0, -0.20, 0, 94, 0.28, GRASS, tile=10)
    # Manchas de césped y arena para romper el círculo perfecto.
    for x, z, r, tex, y in (
        (-38, 28, 30, GRASS2, 0.085), (44, 26, 26, GRASS2, 0.086),
        (-48, -22, 28, GRASS, 0.087), (38, -34, 22, GRASS, 0.088),
        (66, 14, 20, SAND2, 0.02), (72, 2, 14, SAND2, 0.021),
        (-64, 8, 16, SAND, 0.019),
    ):
        _c(out, x, z, 0, 0, y, 0, r, 0.03, tex, tile=6)
    # Explanada de piedra en la plaza.
    _c(out, 0, -4, 0, 0, 0.075, 0, 14, 0.06, PAVE, tile=4)
    _c(out, 0, -4, 0, 0, 0.105, 0, 12.5, 0.02, COBBLE, tile=3)
    # Caminos.
    _path(out, [(-4, 1), (-10, 8), (-18, 13), (-28, 15), (-36, 14)],
          3.4, DIRT, tile=2)
    _path(out, [(4, 1), (10, 7), (17, 11), (24, 12)], 3.2, DIRT, tile=2)
    _path(out, [(-2, 2), (-4, -8), (-8, -16), (-14, -22)], 3.0, DIRT, tile=2)
    _path(out, [(4, 2), (9, -8), (14, -14), (18, -18)], 3.0, DIRT, tile=2)
    _path(out, [(10, 0), (25, 4), (40, 10), (52, 18), (60, 21)],
          3.8, COBBLE, tile=2)
    _path(out, [(54, 21), (66, 23), (78, 23)], 3.0, WOOD, tile=2)


def _window(out, cx, cz, yaw, lx, ly, lz, w, h, face="south") -> None:
    """Ventana con marco y cristal, en coordenadas locales de la casa."""
    if face in ("south", "north"):
        zz = lz + (0.03 if face == "south" else -0.03)
        _b(out, cx, cz, yaw, lx, ly, zz, w + 0.28, h + 0.28, 0.10, TRIM, tile=1)
        _b(out, cx, cz, yaw, lx, ly, zz + (0.04 if face == "south" else -0.04),
           w, h, 0.06, GLASS, tile=1)
        _b(out, cx, cz, yaw, lx, ly, zz + 0.06, 0.08, h, 0.04, TRIM, tile=1)
    else:
        xx = lx + (0.03 if face == "east" else -0.03)
        _b(out, cx, cz, yaw, xx, ly, lz, 0.10, h + 0.28, w + 0.28, TRIM, tile=1)
        _b(out, cx, cz, yaw, xx + (0.04 if face == "east" else -0.04),
           ly, lz, 0.06, h, w, GLASS, tile=1)


def _house(out, cx, cz, w, d, h, yaw=0.0, wall=STONE, roof=ROOF,
           floor=WOOD3, base=STONE2, door=WOOD, trim=TRIM,
           shutters=FABRIC2) -> None:
    """Casa hueca con puerta real, ventanas, tejado e interior amueblado."""
    t = 0.36
    door_w = 2.5
    door_h = 2.35
    # Plataforma y suelo interior.
    _b(out, cx, cz, yaw, 0, 0.04, 0, w + 1.2, 0.08, d + 1.2, base, tile=2)
    _b(out, cx, cz, yaw, 0, 0.10, 0, w - 0.5, 0.08, d - 0.5, floor, tile=2)
    # Paredes con hueco de puerta al sur (local +z).
    seg = (w - door_w) / 2.0
    for side in (-1, 1):
        _b(out, cx, cz, yaw, side * (door_w / 2.0 + seg / 2.0), h / 2.0,
           d / 2.0 - t / 2.0, seg, h, t, wall, tile=1.6)
    lintel = h - door_h
    if lintel > 0.01:
        _b(out, cx, cz, yaw, 0, door_h + lintel / 2.0, d / 2.0 - t / 2.0,
           door_w, lintel, t, wall, tile=1.6)
    _b(out, cx, cz, yaw, 0, h / 2.0, -d / 2.0 + t / 2.0, w, h, t,
       wall, tile=1.6)
    _b(out, cx, cz, yaw, w / 2.0 - t / 2.0, h / 2.0, 0, t, h, d,
       wall, tile=1.6)
    _b(out, cx, cz, yaw, -w / 2.0 + t / 2.0, h / 2.0, 0, t, h, d,
       wall, tile=1.6)
    # Zócalo de piedra.
    _b(out, cx, cz, yaw, 0, 0.22, 0, w + 0.16, 0.44, d + 0.16,
       base, tile=2)
    # Tejado a cuatro aguas por capas.
    for i in range(4):
        k = i / 3.0
        sw = (w + 2.0) * (1.0 - 0.42 * k)
        sd = (d + 2.0) * (1.0 - 0.42 * k)
        _b(out, cx, cz, yaw, 0, h + 0.20 + i * 0.52, 0, sw, 0.52, sd,
           roof, tile=2)
    _b(out, cx, cz, yaw, 0, h + 2.35, 0, 1.2, 0.5, 1.2, METAL, tile=1)
    # Chimenea de ladrillo.
    _b(out, cx, cz, yaw, w * 0.30, h + 2.2, -d * 0.22, 1.2, 3.0, 1.2,
       BRICK, tile=1)
    _b(out, cx, cz, yaw, w * 0.30, h + 3.75, -d * 0.22, 1.5, 0.25, 1.5,
       STONE3, tile=1)
    # Marco, hojas y umbral de la puerta.
    _b(out, cx, cz, yaw, 0, 0.08, d / 2.0 + 0.12, door_w + 0.5, 0.16, 0.6,
       TRIM, tile=1)
    for side in (-1, 1):
        _b(out, cx, cz, yaw, side * (door_w / 2.0 + 0.10), door_h / 2.0,
           d / 2.0 + 0.02, 0.24, door_h, 0.14, TRIM, tile=1)
        _b(out, cx, cz, yaw, side * (door_w / 2.0 - 0.62),
           door_h / 2.0, d / 2.0 - 0.72, 1.15, door_h - 0.12, 0.12,
           door, tile=1)
        _s(out, cx, cz, yaw, side * 1.25, 1.15, d / 2.0 + 0.18, 0.07,
           METAL2, tile=1)
    # Ventanas frontales y laterales.
    for lx in (-w / 2.0 + 1.8, w / 2.0 - 1.8):
        _window(out, cx, cz, yaw, lx, h * 0.58, d / 2.0, 1.7, 1.5, "south")
    for lz in (-d / 4.0, d / 4.0):
        _window(out, cx, cz, yaw, -w / 2.0, h * 0.58, lz, 1.5, 1.4, "west")
        _window(out, cx, cz, yaw, w / 2.0, h * 0.58, lz, 1.5, 1.4, "east")
    # Contraventanas de madera.
    for side in (-1, 1):
        _b(out, cx, cz, yaw, side * (w / 2.0 + 0.06), h * 0.58,
           d / 4.0, 0.10, 1.6, 1.4, shutters, tile=1)
    # Interior: alfombra, cama, mesa, sillas, estantería y lámpara.
    _b(out, cx, cz, yaw, 0, 0.16, 0, w * 0.45, 0.03, d * 0.30,
       CARPET, tile=2)
    _b(out, cx, cz, yaw, w / 2.0 - 2.2, 0.56, -d / 2.0 + 2.0,
       w - 4.0, 0.55, 2.4, WOOD2, tile=1)
    _b(out, cx, cz, yaw, w / 2.0 - 2.2, 0.92, -d / 2.0 + 2.0,
       w - 4.2, 0.28, 1.5, FABRIC, tile=1)
    _b(out, cx, cz, yaw, w / 2.0 - 2.2, 0.98, -d / 2.0 + 1.5,
       w - 4.4, 0.18, 0.55, FABRIC2, tile=1)
    _b(out, cx, cz, yaw, -w / 2.0 + 1.4, 0.55, -d / 2.0 + 1.5,
       0.7, 0.7, 0.7, WOOD, tile=1)
    _s(out, cx, cz, yaw, -w / 2.0 + 1.4, 1.02, -d / 2.0 + 1.5, 0.20,
       GLASS, tile=1)
    _b(out, cx, cz, yaw, 0, 0.78, 0.5, 2.8, 0.16, 1.6, WOOD, tile=1)
    for ox in (-1.0, 1.0):
        for oz in (-0.5, 0.5):
            _c(out, cx, cz, yaw, ox, 0.05, 0.5 + oz, 0.07, 0.74,
               WOOD2, tile=1)
    for ox in (-1.0, 1.0):
        _b(out, cx, cz, yaw, ox, 0.45, 1.7, 0.5, 0.08, 0.5, WOOD,
           tile=1)
        _b(out, cx, cz, yaw, ox, 0.75, 1.9, 0.5, 0.65, 0.10, WOOD,
           tile=1)
    _b(out, cx, cz, yaw, -w / 2.0 + 0.9, 1.8, 0.0, 0.35, 2.2, d - 2.0,
       WOOD2, tile=1)
    for i in range(3):
        _b(out, cx, cz, yaw, -w / 2.0 + 0.65, 0.9 + i * 0.62, 0.0,
           0.08, 0.08, d - 2.4, WOOD, tile=1)
    _light(out, *_local(cx, cz, yaw, 0, 0), BASE + 2.6, "FFE3B0",
           rng=8, intensity=0.9)
    # Foco de la puerta.
    _light(out, *_local(cx, cz, yaw, 0, d / 2.0 + 1.2), BASE + 2.3,
           "FFD9A0", rng=7, intensity=0.8)


def _lighthouse(out, cx=58.0, cz=-38.0) -> None:
    # Roca base.
    _c(out, cx, cz, 0, 0, -0.10, 0, 15, 0.40, ROCK, tile=4)
    _c(out, cx, cz, 0, 0, 0.20, 0, 10, 0.30, ROCK2, tile=3)
    for ang in range(0, 360, 40):
        a = math.radians(ang)
        _s(out, cx, cz, 0, math.cos(a) * 11, 0.35, math.sin(a) * 11,
           1.4 + (ang % 3) * 0.3, ROCK, tile=2)
    # Torre troncocónica por tramos.
    _c(out, cx, cz, 0, 0, 0.0, 0, 3.2, 2.0, STONE, tile=3)
    _c(out, cx, cz, 0, 0, 2.0, 0, 2.9, 3.2, STONE2, tile=3)
    _c(out, cx, cz, 0, 0, 5.2, 0, 2.6, 3.2, STONE, tile=3)
    _c(out, cx, cz, 0, 0, 8.4, 0, 2.3, 2.0, BRICK, tile=2)
    _c(out, cx, cz, 0, 0, 10.4, 0, 2.1, 2.0, STONE2, tile=2)
    # Galería y linterna.
    _c(out, cx, cz, 0, 0, 12.4, 0, 2.8, 0.35, METAL3, tile=2)
    _c(out, cx, cz, 0, 0, 12.75, 0, 2.2, 0.20, WOOD, tile=1)
    _c(out, cx, cz, 0, 0, 12.95, 0, 1.6, 1.7, GLASS, tile=2)
    _c(out, cx, cz, 0, 0, 14.65, 0, 2.0, 0.35, METAL, tile=2)
    _c(out, cx, cz, 0, 0, 15.0, 0, 1.4, 0.8, METAL, tile=2)
    _s(out, cx, cz, 0, 0, 16.0, 0, 0.35, METAL2, tile=1)
    _light(out, cx, BASE + 13.8, cz, "FFF2C4", rng=34, intensity=1.8)
    # Barandilla.
    for i in range(12):
        a = math.radians(i * 30)
        _b(out, cx + math.cos(a) * 2.5, cz + math.sin(a) * 2.5, 0,
           0, 12.6, 0, 0.10, 0.8, 0.10, METAL3, tile=1)
    # Puerta de la torre.
    _b(out, cx, cz, 0, 0, 1.05, 3.15, 1.1, 2.1, 0.14, WOOD, tile=1)
    _s(out, cx, cz, 0, 0.35, 1.05, 3.25, 0.08, METAL2, tile=1)


def _dock(out, x0=50.0, x1=82.0, z=22.0) -> None:
    # Pilotes.
    for i in range(9):
        px = x0 + (x1 - x0) * i / 8.0
        for pz in (z - 2.0, z + 2.0):
            _c(out, px, pz, 0, 0, -0.25, 0, 0.22, 2.4, WOOD2, tile=1)
    # Tablones.
    n = 20
    for i in range(n):
        px = x0 + (x1 - x0) * (i + 0.5) / n
        _b(out, px, z, 0, 0, 0.35, 0, (x1 - x0) / n - 0.10, 0.18, 4.2,
           WOOD, tile=2)
    # Barandillas.
    for pz in (z - 2.1, z + 2.1):
        _b(out, (x0 + x1) / 2.0, pz, 0, 0, 1.05, 0, x1 - x0, 0.10, 0.10,
           WOOD2, tile=2)
        for i in range(9):
            px = x0 + (x1 - x0) * i / 8.0
            _c(out, px, pz, 0, 0, 0.55, 0, 0.07, 1.0, WOOD2, tile=1)
    # Norays y cabos.
    for px in (x0 + 3.0, x1 - 3.0):
        _c(out, px, z, 0, 0, 0.42, 0, 0.22, 0.5, METAL3, tile=1)
        _s(out, px, z, 0, 0, 0.75, 0, 0.25, METAL2, tile=1)
    # Barca amarrada.
    bx, bz = 72.0, 30.0
    _b(out, bx, bz, 0, 0, 0.18, 0, 7.5, 0.55, 2.6, WOOD, tile=1)
    _b(out, bx, bz, 0, 0, 0.48, 0, 6.4, 0.28, 1.9, WOOD2, tile=1)
    _b(out, bx, bz, 0, 1.2, 0.95, 0, 2.0, 0.8, 1.7, WOOD2, tile=1)
    _b(out, bx, bz, 0, 1.2, 1.38, 0, 2.4, 0.20, 2.0, METAL, tile=1)
    _b(out, bx, bz, 0, 1.2, 1.10, 1.02, 1.2, 0.5, 0.06, GLASS, tile=1)
    _c(out, bx, bz, 0, -0.6, 0.55, 0, 0.07, 4.2, METAL3, tile=1)
    _b(out, bx, bz, 0, -0.6, 4.7, 0, 0.08, 0.08, 2.8, METAL3, tile=1)
    _s(out, bx, bz, 0, -0.6, 4.75, 0, 0.12, METAL2, tile=1)
    # Cartel del muelle.
    _c(out, x0 + 1.0, z + 3.8, 0, 0, 0.0, 0, 0.10, 3.0, WOOD2, tile=1)
    _c(out, x0 + 4.2, z + 3.8, 0, 0, 0.0, 0, 0.10, 3.0, WOOD2, tile=1)
    _b(out, x0 + 2.6, z + 3.8, 0, 0, 2.7, 0, 4.4, 1.4, 0.18, WOOD,
       tile=1)
    _text(out, x0 + 2.6, BASE + 2.62, z + 3.9, "CALETA DEL FARO",
          "F6F2E7", yaw=180, scale=(1.2, 1.2, 1.2))


def _plaza(out) -> None:
    # Fuente central.
    _c(out, 0, -4, 0, 0, 0.10, 0, 3.2, 0.55, STONE2, tile=2)
    _c(out, 0, -4, 0, 0, 0.65, 0, 2.6, 0.25, STONE3, tile=2)
    _c(out, 0, -4, 0, 0, 0.70, 0, 2.2, 0.10, WATER, tile=3)
    _c(out, 0, -4, 0, 0, 0.80, 0, 0.5, 1.8, STONE, tile=1)
    _c(out, 0, -4, 0, 0, 2.55, 0, 1.2, 0.30, STONE2, tile=1)
    _s(out, 0, -4, 0, 0, 2.85, 0, 0.35, METAL2, tile=1)
    _light(out, 0, BASE + 2.8, -4, "FFE3B0", rng=11, intensity=1.0)
    # Bancos.
    for ang in (30, 150, 210, 330):
        a = math.radians(ang)
        bx, bz = math.cos(a) * 8.5, -4 + math.sin(a) * 8.5
        yaw = -ang + 90
        _b(out, bx, bz, yaw, 0, 0.42, 0, 3.0, 0.18, 0.8, WOOD, tile=1)
        _b(out, bx, bz, yaw, 0, 0.70, 0.35, 3.0, 0.55, 0.12, WOOD2,
           tile=1)
        for dx in (-1.1, 1.1):
            _c(out, bx + dx * math.cos(math.radians(yaw)),
               bz - dx * math.sin(math.radians(yaw)), yaw, 0, 0.05, 0,
               0.10, 0.42, METAL3, tile=1)
    # Puesto de mercado con toldo de tela.
    for sx, sz, yaw in ((-9.0, 1.0, 8), (9.0, 0.0, -7)):
        _b(out, sx, sz, yaw, 0, 0.85, 0, 4.2, 0.18, 2.4, WOOD, tile=1)
        for ox in (-1.8, 1.8):
            for oz in (-0.9, 0.9):
                _c(out, sx, sz, yaw, ox, 0.0, oz, 0.08, 2.4, WOOD2, tile=1)
        _b(out, sx, sz, yaw, 0, 2.45, 0, 5.0, 0.15, 3.2, FABRIC, tile=2)
        _b(out, sx, sz, yaw, 0, 2.30, 0, 4.4, 0.12, 2.8, FABRIC2, tile=2)
        for ox in (-1.2, 0.0, 1.2):
            _b(out, sx, sz, yaw, ox, 1.05, 0, 0.8, 0.35, 0.8, WOOD2,
               tile=1)
            _s(out, sx, sz, yaw, ox, 1.30, 0, 0.22, BUSH, tile=1)


def _vegetation(out) -> None:
    # Árboles: tronco con corteza y copa con textura de hojas.
    trees = [
        (-60, 34, 7.5), (-48, 40, 9.0), (-24, 34, 8.0), (-6, 40, 7.0),
        (18, 36, 8.5), (40, 38, 7.5), (58, 34, 6.5), (-66, -10, 7.0),
        (-54, -34, 8.0), (-30, -38, 7.5), (4, -38, 8.5), (34, -44, 7.0),
        (52, -22, 6.0), (62, 4, 7.0), (-70, 20, 6.0), (24, 26, 6.5),
    ]
    for x, z, h in trees:
        _c(out, x, z, 0, 0, 0.0, 0, 0.34, h, TREE_BARK, tile=2)
        _c(out, x, z, 0, 0, 0.15, 0, 0.55, 0.7, TREE_BARK, tile=2)
        _s(out, x, z, 0, 0, h * 0.72, 0, 2.6, TREE_LEAF, tile=2)
        _s(out, x, z, 0, -1.2, h * 0.62, 0.7, 1.8, BUSH, tile=2)
        _s(out, x, z, 0, 1.3, h * 0.66, -0.5, 1.9, BUSH, tile=2)
        _s(out, x, z, 0, 0.2, h * 0.88, 0.1, 1.5, TREE_LEAF, tile=2)
    # Arbustos y helechos.
    for x, z, r in (
        (-38, 4, 1.5), (-12, 22, 1.2), (30, 20, 1.4), (48, 12, 1.1),
        (-44, -18, 1.3), (22, -28, 1.2), (-8, -30, 1.0), (36, -10, 1.2),
        (66, 18, 1.4), (-62, 26, 1.1),
    ):
        _s(out, x, z, 0, 0, r * 0.7, 0, r, BUSH, tile=1)
        _s(out, x, z, 0, r * 0.6, r * 0.55, r * 0.3, r * 0.7, FERN, tile=1)
    # Matas de hierba.
    for i in range(34):
        ang = math.radians(i * 47)
        rr = 18 + (i * 13) % 62
        x = math.cos(ang) * rr
        z = math.sin(ang) * rr
        _s(out, x, z, 0, 0, 0.25, 0, 0.45 + (i % 3) * 0.15, TUFT, tile=1)


def _rocks(out) -> None:
    for x, z, r in (
        (-78, 42, 2.0), (-66, 48, 1.5), (52, 42, 1.8), (72, 30, 1.4),
        (82, -6, 2.2), (66, -52, 2.0), (40, -56, 1.5), (-50, -48, 1.7),
        (-74, -26, 1.4), (16, 48, 1.6), (-30, 48, 1.3), (88, 16, 1.8),
    ):
        _s(out, x, z, 0, 0, r * 0.36, 0, r, ROCK, tile=2)
        _s(out, x + r * 0.5, z - r * 0.2, 0, 0, r * 0.25, 0, r * 0.65,
           ROCK2, tile=2)
    # Escollera del faro.
    for i in range(9):
        a = math.radians(200 + i * 16)
        x = 58 + math.cos(a) * 13
        z = -38 + math.sin(a) * 13
        _s(out, x, z, 0, 0, 0.28, 0, 1.2 + (i % 3) * 0.3, ROCK2, tile=2)


def _details(out) -> None:
    # Farolas de madera y metal.
    for x, z in ((-22, 8), (0, 5), (12, 6), (30, 12), (48, 18),
                 (-10, -12), (12, -10), (-30, -8), (58, 24)):
        _c(out, x, z, 0, 0, 0.0, 0, 0.10, 3.2, WOOD2, tile=1)
        _b(out, x, z, 0, 0, 3.5, 0, 0.55, 0.6, 0.55, METAL3, tile=1)
        _b(out, x, z, 0, 0, 3.55, 0, 0.40, 0.45, 0.40, GLASS, tile=1)
        _light(out, x, BASE + 3.5, z, "FFE0A0", rng=9, intensity=0.9)
    # Pozo / aljibe junto a la plaza.
    _c(out, -14, -8, 0, 0, 0.05, 0, 2.2, 0.7, STONE2, tile=2)
    _c(out, -14, -8, 0, 0, 0.75, 0, 1.8, 0.15, WATER, tile=2)
    _c(out, -14, -8, 0, 0, 0.90, 0, 0.12, 2.2, WOOD2, tile=1)
    for ox in (-1.4, 1.4):
        _c(out, -14, -8, 0, ox, 0.0, 0, 0.10, 2.4, WOOD2, tile=1)
    _b(out, -14, -8, 0, 0, 2.35, 0, 3.2, 0.16, 0.16, WOOD, tile=1)
    _c(out, -14, -8, 0, 0, 1.9, 0, 0.22, 0.3, WOOD, tile=1)
    # Custards.
    for x, z in ((-36, 14), (-8, 16), (18, 12), (0, -4), (24, -18),
                 (54, 22), (58, -34), (-18, -16)):
        out.append(S.MapObject("custard", [x, BASE + 0.4, z],
                               [0, 0, 0], [1, 1, 1], {}))
    # Tienda junto a la plaza.
    out.append(S.MapObject("shop", [4.5, BASE + 0.2, -2.0],
                           [0, 180, 0], [1, 1, 1], {}))
    # Spawns: muelle y plaza.
    out.append(S.make_spawn("spawn_a", 58.0, 22.0, y=BASE, yaw=270))
    out.append(S.make_spawn("spawn_b", 0.0, 8.0, y=BASE, yaw=180))


def build_faro_village(spec: dict | None = None) -> list:
    spec = spec or {}
    center = spec.get("center", (0.0, 0.0))
    try:
        ox = float(center[0])
        oz = float(center[1])
    except (TypeError, ValueError, IndexError):
        ox = oz = 0.0
    out: list = []
    _terrain(out)
    _plaza(out)
    _house(out, -36, 14, 9.5, 7.0, 3.2, yaw=8, wall=BRICK,
           roof=ROOF, floor=WOOD3, base=STONE, door=WOOD,
           shutters=FABRIC2)
    _house(out, -10, 16, 10.5, 8.0, 3.6, yaw=-6, wall=STONE,
           roof=ROOF2, floor=WOOD3, base=STONE2, door=WOOD2,
           shutters=FABRIC)
    _house(out, 18, 13, 8.5, 6.5, 3.0, yaw=12, wall=LOG,
           roof=ROOF, floor=WOOD3, base=STONE2, door=WOOD,
           shutters=FABRIC2)
    _house(out, -18, -18, 11.0, 8.0, 3.8, yaw=-10, wall=BRICK2,
           roof=ROOF, floor=WOOD3, base=STONE, door=WOOD2,
           shutters=FABRIC)
    _house(out, 17, -18, 9.0, 7.0, 3.4, yaw=6, wall=STONE3,
           roof=ROOF2, floor=WOOD3, base=STONE2, door=WOOD,
           shutters=FABRIC2)
    _lighthouse(out)
    _dock(out)
    _vegetation(out)
    _rocks(out)
    _details(out)
    if ox or oz:
        for obj in out:
            obj.pos[0] += ox
            obj.pos[2] += oz
    return out
