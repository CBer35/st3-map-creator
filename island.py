#!/usr/bin/env python3
"""Generador del mapa 'Isla de Epstein' (Little St. James, USVI).

Recreación libre y estilizada de la isla privada de Jeffrey Epstein, tomando
como referencia la imagen del templo de rayas azules y blancas:

  - Isla alargada con playas de arena, agua turquesa y arrecifes.
  - Templo del suroeste: edificio cuadrado de franjas azul/blanco, puerta
    arqueada de madera, ventanas arqueadas oscuras, azotea plana tostada y
    terraza de mármol con el laberinto rojo y blanco.
  - Residencia principal al norte: piedra clara, tejado azul, columnas
    blancas, piscina y cuatro cabañas.
  - Muelle de madera con caseta, yate y velero.
  - Helipuerto con dos casetas de tejado azul, pista de tenis, reloj de sol.
  - Caminos de arena blanca bordeados de setos y palmeras.
  - Isla vecina (Great St. James) al fondo y barcos en el horizonte.

Solo se usan primitivas (block/cylinder/sphere) más text/luz/spawns/custards,
igual que Grove Street, para no depender de props inciertos del catálogo.
"""

from __future__ import annotations

import math

import st3map as S

# ---------------------------------------------------------------------------
# Paleta caribeña
# ---------------------------------------------------------------------------

OCEAN_DEEP = "145C8C"
OCEAN_MID = "1C78A6"
OCEAN_SHALLOW = "3FB0C2"
OCEAN_LAGOON = "62C9C9"
WAVE = "9FE0E4"
FOAM = "E8F5F1"

SAND = "E3D3AC"
SAND_LIGHT = "EFE2C2"
SAND_WET = "CDBD95"
SAND_PINK = "E7C9B4"
GRASS = "6E884B"
GRASS_DRY = "89945A"
GRASS_DARK = "57703D"
OLD_GRASS = "657534"
DIRT = "9E8B6F"
DIRT_DARK = "6D5D49"
ROCK_GROUND = "7A7364"
GRASS_TUFT = "667E11"
FERN_TUFT = "55613E"
HEDGE = "2E4A2A"
HEDGE_LIGHT = "3A5C34"

TEMPLE_BLUE = "2F5FA6"
TEMPLE_BLUE_DARK = "244A82"
TEMPLE_WHITE = "F2F1E8"
TEMPLE_ROOF = "C7B58E"
TEMPLE_ROOF_DARK = "AC9A76"
ARCH_DARK = "1D2B33"
ARCH_WOOD = "4A3320"
GOLD = "C9A227"

STONE = "C6B896"
STONE_DARK = "A8967A"
STONE_GRAY = "B9B3A4"
ROOF_BLUE = "2C5C93"
ROOF_BLUE_DARK = "214672"
WHITE = "F1EDE1"
CREAM = "E8E0CE"
TRIM = "F6F2E7"
GLASS = "2A3E4A"
WOOD = "8A6B48"
WOOD_DARK = "5F4630"
WOOD_LIGHT = "B08C60"
BRICK_WALL = "A0523C"
STONE_WALL = "9A9487"
LOG_WALL = "7A5C3E"

PATH = "E9E0C9"
PATH_EDGE = "D6C9AA"
COURT_GREEN = "3E7D4A"
COURT_BLUE = "356F93"
ASPHALT = "4B4D4E"
CONCRETE = "CFC9B8"
RED_MOSAIC = "B13A2C"
METAL_GRAY = "8A8F92"

PALM_TRUNK = "8B6B4A"
PALM_LEAF = "3D7A34"
PALM_LEAF2 = "4F9142"
TREE = "3F7134"
BUSH = "4F7A3A"

# Pintura blanca/azul para vehículos: no se sustituye por textura de muro.
PAINT_WHITE = "F1EDE1"
PAINT_BLUE = "2C5C93"

# Materiales verificados del juego. Cada constante de color de superficie se
# traduce a una textura real; los colores planos quedan solo para el templo,
# el agua, la pintura de los vehículos y pequeños adornos.
MATERIAL_TEXTURES = {
    SAND: "Sand_01",
    SAND_LIGHT: "Sand_02",
    SAND_WET: "Sand_01",
    SAND_PINK: "Sand_02",
    GRASS: "Grass",
    GRASS_DRY: "DryGrass_02",
    GRASS_DARK: "Grass2",
    OLD_GRASS: "Old_Grass",
    DIRT: "Dirt_1A",
    DIRT_DARK: "dirt",
    ROCK_GROUND: "Rock_Ground_1A1",
    GRASS_TUFT: "SGrass_01",
    FERN_TUFT: "DetailGrass_01",
    HEDGE: "BushB_A",
    HEDGE_LIGHT: "BushA_A",
    TREE: "BushC_A",
    BUSH: "FernA_A",
    PALM_TRUNK: "Log_A",
    PALM_LEAF: "BushC_A",
    PALM_LEAF2: "BushA_A",
    STONE: "RockMedium_A_A",
    STONE_DARK: "Rock3",
    STONE_GRAY: "Rock1",
    CONCRETE: "Concrete_Ground_1A",
    PATH: "Sand_02",
    PATH_EDGE: "Sand_01",
    ASPHALT: "Pavement",
    WOOD: "Wood1",
    WOOD_DARK: "Wood2",
    BRICK_WALL: "Bricks2",
    STONE_WALL: "TI_StoneWall_Dif",
    LOG_WALL: "LogWall_A",
    WOOD_LIGHT: "WoodFloor_A",
    ARCH_WOOD: "Wood1",
    ARCH_DARK: "Wood2",
    WHITE: "T_Concrete_Plates_D",
    CREAM: "Concrete_Ground_1A",
    TRIM: "T_Concrete_Plates_D",
    ROOF_BLUE: "bluemetal",
    ROOF_BLUE_DARK: "Metal roof",
    TEMPLE_ROOF: "Roof_A",
    TEMPLE_ROOF_DARK: "TI_Wood_Roof",
    METAL_GRAY: "Metal3",
    GLASS: "Glass_A",
}

BASE = 0.17  # cota superior del césped de la isla
TEMPLE_CX = -92.0
TEMPLE_CZ = 60.0
TEMPLE_LIFT = 3.0  # el templo se alza sobre un podio con cripta secreta


# ---------------------------------------------------------------------------
# Helpers de primitivas
# ---------------------------------------------------------------------------


def _material(color, size=1.0, tex=None, tile=None):
    """Devuelve (col, tex, tile) sustituyendo materiales por texturas."""
    if tex is None and color in MATERIAL_TEXTURES:
        tex = MATERIAL_TEXTURES[color]
        color = None
    if tex is not None and tile is None:
        tile = max(1.0, round(max(size, 1.0) / 6.0, 2))
    return color, tex, tile


def _box(out, x, y, z, sx, sy, sz, color, yaw=0.0, *, tex=None, tile=None):
    col, tex, tile = _material(color, max(sx, sy, sz), tex, tile)
    out.append(S.make_box(x, y, z, sx, sy, sz, col,
                          rot=(0, yaw, 0), tex=tex, tile=tile))


def _box_rot(out, x, y, z, sx, sy, sz, color, rot=(0, 0, 0), *,
             tex=None, tile=None):
    col, tex, tile = _material(color, max(sx, sy, sz), tex, tile)
    out.append(S.make_box(x, y, z, sx, sy, sz, col, rot=rot,
                          tex=tex, tile=tile))


def _disc(out, x, z, radius, height, bottom, color, *, tex=None, tile=None):
    col, tex, tile = _material(color, max(radius * 2.0, height), tex, tile)
    out.append(S.make_cylinder(x, z, radius, height, col, bottom=bottom,
                               tex=tex, tile=tile))


def _cyl(out, x, z, radius, height, color, bottom=BASE, *, tex=None,
         tile=None):
    col, tex, tile = _material(color, max(radius * 2.0, height), tex, tile)
    out.append(S.make_cylinder(x, z, radius, height, col, bottom=bottom,
                               tex=tex, tile=tile))


def _sphere(out, x, y, z, radius, color, *, tex=None, tile=None):
    col, tex, tile = _material(color, radius * 2.0, tex, tile)
    out.append(S.make_sphere(x, y, z, radius, col, tex=tex, tile=tile))


def _ellipsoid(out, x, y, z, sx, sy, sz, color, rot=(0, 0, 0), *,
               tex=None, tile=None):
    """Esfera escala­da y rotada: hojas, copas y rocas redondeadas."""
    col, tex, tile = _material(color, max(sx, sy, sz), tex, tile)
    obj = S.make_sphere(x, y, z, 1.0, col, tex=tex, tile=tile)
    obj.scale = [sx, sy, sz]
    obj.rot = list(rot)
    out.append(obj)


def _dome(out, x, z, radius, height, color=GRASS, *, tex=None, tile=None,
          base=BASE):
    """Colina suave: media esfera achatada y texturada."""
    col, tex, tile = _material(color, max(radius * 2.0, height * 2.0),
                               tex, tile)
    obj = S.make_sphere(x, base, z, 1.0, col, tex=tex, tile=tile)
    obj.scale = [radius * 2.0, height * 2.0, radius * 2.0]
    out.append(obj)


def _text(out, x, y, z, value, color=WHITE, *, yaw=0.0, scale=(2.2, 2.2, 2.2)):
    out.append(S.make_text(x, y, z, value, color, yaw=yaw, scale=scale))


def _light(out, x, y, z, color="FFE7AE", rng=16.0, intensity=1.1):
    out.append(S.make_light(x, y, z, color, rng=rng, intensity=intensity))


def _person(out, x, z, y=BASE, skin="D8A87C", shirt=WHITE,
            pants="37435C", yaw=0.0, scale=1.0, hair="2B2118",
            shoes="242424", face=True) -> None:
    """Figura humana estilizada (~1,7 m con scale=1) hecha de primitivas."""
    s = scale
    rad = math.radians(yaw)
    fx, fz = math.sin(rad), math.cos(rad)

    # Zapatos y piernas.
    for side in (-1, 1):
        ox = side * 0.15 * s
        _box(out, x + ox, y + 0.055 * s, z + fz * 0.06 * s,
             0.24 * s, 0.11 * s, 0.36 * s, shoes, yaw=yaw)
        _box(out, x + ox, y + 0.42 * s, z,
             0.21 * s, 0.68 * s, 0.24 * s, pants, yaw=yaw)
    # Torso y brazos.
    _box(out, x, y + 1.02 * s, z, 0.58 * s, 0.60 * s, 0.34 * s,
         shirt, yaw=yaw)
    for side in (-1, 1):
        ox = side * 0.39 * s
        _box(out, x + ox, y + 1.02 * s, z, 0.15 * s, 0.58 * s,
             0.20 * s, shirt, yaw=yaw)
        _sphere(out, x + ox, y + 0.70 * s, z, 0.10 * s, skin)
    # Cuello, cabeza y pelo.
    _cyl(out, x, z, 0.10 * s, 0.12 * s, skin, bottom=y + 1.30 * s)
    _sphere(out, x, y + 1.50 * s, z, 0.19 * s, skin)
    _sphere(out, x, y + 1.57 * s, z - 0.02 * s, 0.175 * s, hair)
    if face:
        for side in (-1, 1):
            ex = x + fx * 0.17 * s - fz * side * 0.07 * s
            ez = z + fz * 0.17 * s + fx * side * 0.07 * s
            _box(out, ex, y + 1.53 * s, ez, 0.045 * s, 0.05 * s,
                 0.035 * s, "161616", yaw=yaw)


def _child(out, x, z, y=BASE, shirt="F2B233", pants="3F6FB5",
           yaw=0.0, hair="3B2A1A", skin="E2B48C") -> None:
    _person(out, x, z, y, skin=skin, shirt=shirt, pants=pants,
            yaw=yaw, scale=0.62, hair=hair)


# ---------------------------------------------------------------------------
# Terreno: mar, arrecife, playa y césped
# ---------------------------------------------------------------------------

# La isla se compone de discos solapados. Es la forma más barata (una primitiva
# por disco) de conseguir una silueta irregular sin mallas personalizadas.
ISLAND_DISCS = [
    (0.0, 0.0, 100.0),
    (-50.0, -15.0, 58.0),
    (55.0, -20.0, 50.0),
    (82.0, 12.0, 36.0),
    (-58.0, 42.0, 52.0),
    (-100.0, 58.0, 34.0),
    (-112.0, 28.0, 30.0),
    (8.0, 62.0, 36.0),
    (38.0, 78.0, 26.0),
    (-15.0, -70.0, 32.0),
    (45.0, -55.0, 30.0),
    (75.0, 55.0, 18.0),
    (-80.0, 80.0, 20.0),
    (-30.0, 90.0, 22.0),
]


def _soft_patch(out, x, z, radius, bottom, color) -> None:
    """Mancha irregular hecha de varios discos solapados."""
    for k, (ox, oz, rf) in enumerate((
        (0.00, 0.00, 0.72), (0.52, 0.30, 0.44),
        (-0.42, 0.36, 0.40), (0.16, -0.48, 0.36),
    )):
        _disc(out, x + ox * radius, z + oz * radius, radius * rf,
              0.010, bottom + k * 0.0004, color)


def _terrain(out) -> None:
    # Mar profundo (plano que encuadra la isla y su vecina).
    _box(out, 0.0, -0.12, 0.0, 560.0, 0.10, 560.0, OCEAN_DEEP)

    # Aguas poco profundas alrededor de cada lóbulo, con ligeros escalones
    # para evitar z-fighting entre discos solapados.
    for i, (x, z, r) in enumerate(ISLAND_DISCS):
        d = i * 0.0015
        _disc(out, x, z, r + 26.0, 0.05, 0.00 + d, OCEAN_SHALLOW)
        _disc(out, x, z, r + 12.0, 0.04, 0.045 + d, OCEAN_LAGOON)
        _disc(out, x, z, r + 4.5, 0.035, 0.075 + d, FOAM)
        _disc(out, x, z, r, 0.075, 0.09 + d, SAND)
        _disc(out, x * 0.96, z * 0.96, r - 8.0, 0.055, 0.13 + d, GRASS)

    # Manchas de arena seca/clara sobre la playa para romper el color plano.
    for x, z, r in (
        (-8, 94, 16), (22, 96, 12), (-62, 86, 10), (-128, 44, 8),
        (-134, 20, 7), (96, 40, 9), (108, -6, 8), (46, -88, 9),
        (14, -96, 8), (-104, 74, 9),
    ):
        _disc(out, x, z, r, 0.02, 0.145, SAND_LIGHT)

    # Playas rosadas (la cala sur de la isla).
    for x, z, r in ((30, 84, 13), (18, 88, 9), (42, 86, 8)):
        _disc(out, x, z, r, 0.018, 0.155, SAND_PINK)

    # Calvas de hierba seca en el interior.
    for x, z, r in (
        (-12, 8, 22), (44, 12, 16), (-52, -38, 14), (18, -30, 15),
        (-84, 34, 12), (58, 40, 10), (8, 48, 12),
    ):
        _soft_patch(out, x, z, r, 0.185, GRASS_DRY)

    # Manchas de tierra, roca y hierba vieja: el suelo deja de ser verde plano.
    for x, z, r, color in (
        (-58, 16, 10, DIRT), (62, -16, 9, DIRT_DARK),
        (-34, 48, 8, OLD_GRASS), (86, 42, 7, ROCK_GROUND),
        (-96, 6, 6, DIRT), (16, -26, 7, OLD_GRASS),
        (-18, 62, 6, DIRT_DARK), (44, -58, 8, ROCK_GROUND),
        (-116, 30, 5, GRASS_DRY), (30, 18, 6, DIRT),
    ):
        _soft_patch(out, x, z, r, 0.188, color)

    # Rocas en la orilla.
    for i, (x, z, r) in enumerate(ISLAND_DISCS):
        for k in range(3):
            ang = math.radians(20 + k * 115 + i * 31)
            rx = x + math.cos(ang) * (r - 1.0)
            rz = z + math.sin(ang) * (r - 1.0)
            size = 1.3 + ((i * 7 + k * 5) % 5) * 0.45
            _box_rot(out, rx, 0.28, rz, size * 1.6, size * 0.9, size,
                     STONE_GRAY, rot=(0, ang * 57.3, 8))

    # Ondas y espuma suelta en el mar.
    wave_spots = [
        (-190, 40), (-230, -30), (-175, 150), (-100, 200), (0, 220),
        (120, 200), (210, 130), (250, 10), (210, -100), (140, -190),
        (20, -225), (-90, -210), (-220, -150), (-260, 60), (-150, -80),
        (260, -40), (270, 70), (-260, 130), (70, 235), (-40, -250),
    ]
    for i, (x, z) in enumerate(wave_spots):
        yaw = (i * 37) % 180
        _box(out, x, 0.005, z, 7.0 + (i % 4) * 2.5, 0.02, 0.7, WAVE, yaw=yaw)


def _hills(out) -> None:
    """Colinas suaves y texturadas, sin tapar caminos ni edificios."""
    hills = [
        (-68.0, 6.0, 18.0, 1.15, GRASS),
        (58.0, -22.0, 16.0, 0.95, GRASS_DARK),
        (-38.0, 54.0, 15.0, 0.90, GRASS),
        (84.0, 46.0, 13.0, 0.80, GRASS_DRY),
        (-99.0, 8.0, 12.0, 0.70, GRASS),
    ]
    for i, (x, z, radius, height, tex_color) in enumerate(hills):
        _dome(out, x, z, radius, height, tex_color)
        # Lóbulos secundarios: la colina no es un círculo perfecto.
        for k, (ox, oz, rf, hf) in enumerate((
            (0.55, -0.32, 0.58, 0.62), (-0.48, 0.38, 0.50, 0.55),
        )):
            _dome(out, x + ox * radius, z + oz * radius,
                  radius * rf, height * hf,
                  GRASS_DARK if k % 2 else tex_color)
        # Roquedos y matas en la ladera para que la colina no quede lisa.
        for k in range(3):
            ang = math.radians(35.0 + i * 41.0 + k * 118.0)
            rr = radius * (0.45 + 0.16 * k)
            rx = x + math.cos(ang) * rr
            rz = z + math.sin(ang) * rr
            s = 1.1 + 0.35 * ((i + k) % 3)
            _ellipsoid(out, rx, BASE + height * 0.42, rz,
                       s * 1.7, s * 0.75, s * 1.25, ROCK_GROUND,
                       rot=(0, ang * 57.3, 6))
        _bush(out, x + radius * 0.18, z - radius * 0.12, 0.9,
              BUSH, base=BASE + height * 0.72)


# ---------------------------------------------------------------------------
# Caminos
# ---------------------------------------------------------------------------


def _path(out, points, width=5.0, color=PATH) -> None:
    """Dibuja un camino poligonal con losas rectangulares solapadas."""
    for (x1, z1), (x2, z2) in zip(points, points[1:]):
        dx, dz = x2 - x1, z2 - z1
        length = math.hypot(dx, dz)
        if length < 0.01:
            continue
        yaw = math.degrees(math.atan2(dx, dz))
        cx, cz = (x1 + x2) / 2.0, (z1 + z2) / 2.0
        # Borde más ancho debajo, losa principal encima.
        _box(out, cx, 0.175, cz, width + 0.9, 0.025, length + 0.5,
             PATH_EDGE, yaw=yaw)
        _box(out, cx, 0.19, cz, width, 0.03, length + 0.2, color, yaw=yaw)
        # Junta intermedia para que se lea como losas.
        _box(out, cx, 0.195, cz, 0.18, 0.032, min(length, width),
             PATH_EDGE, yaw=yaw)


def _paths(out) -> None:
    # Muelle -> templo.
    _path(out, [(-136, 15), (-124, 22), (-116, 31), (-105, 38), (-97, 44)],
          9.0, SAND_LIGHT)
    # Templo -> centro -> residencia principal.
    _path(out, [(-90, 39), (-78, 33), (-62, 29), (-44, 25), (-27, 16),
                (-15, 0), (-14, -18), (-15, -40), (-15, -47)], 7.5)
    # Bifurcación a la pista de tenis.
    _path(out, [(-27, 16), (-8, 20), (14, 23), (30, 27), (43, 30)], 6.0)
    # Tenis -> helipuerto.
    _path(out, [(43, 30), (56, 24), (66, 13), (72, 6)], 5.5)
    # Centro -> playa sur.
    _path(out, [(-27, 16), (-20, 38), (-8, 55), (10, 68), (24, 78)], 6.0)
    # Muelle -> residencia por el oeste.
    _path(out, [(-136, 15), (-126, 2), (-108, -14), (-84, -30),
                (-58, -40), (-34, -46)], 5.5)
    # Helipuerto -> playa este.
    _path(out, [(72, 6), (88, 20), (98, 34), (100, 46)], 4.5, SAND_LIGHT)
    # Centro -> residencia -> piscina -> villas (circuito amplio).
    _path(out, [(-15, -47), (-6, -52), (6, -52), (14, -49)], 5.0, CONCRETE)
    _path(out, [(14, -49), (18, -62), (20, -70), (24, -77)], 4.5, CONCRETE)
    _path(out, [(-15, -47), (-30, -58), (-40, -66), (-49, -70)], 4.0,
          SAND_LIGHT)
    # Helipuerto -> tenis -> playa sur (ruta de servicio).
    _path(out, [(72, 6), (58, 20), (50, 34), (44, 48), (34, 62)], 4.0)


def _hedge_arc(out, cx, cz, radius, a0, a1, segments=26, height=1.25,
               thickness=1.0) -> None:
    for i in range(segments):
        ang = math.radians(a0 + (a1 - a0) * (i + 0.5) / segments)
        x = cx + math.cos(ang) * radius
        z = cz + math.sin(ang) * radius
        yaw = -math.degrees(ang)
        _box(out, x, BASE + height / 2.0, z,
             thickness, height, radius * 2 * math.pi / segments + 0.35,
             HEDGE if i % 2 == 0 else HEDGE_LIGHT, yaw=yaw)


def _hedge_line(out, x1, z1, x2, z2, height=1.1, thickness=0.9,
                step=1.6) -> None:
    dx, dz = x2 - x1, z2 - z1
    length = math.hypot(dx, dz)
    n = max(1, int(length / step))
    yaw = math.degrees(math.atan2(dx, dz))
    for i in range(n):
        t = (i + 0.5) / n
        _box(out, x1 + dx * t, BASE + height / 2.0, z1 + dz * t,
             thickness, height, length / n + 0.3,
             HEDGE if i % 2 == 0 else HEDGE_LIGHT, yaw=yaw)


def _hedges(out) -> None:
    # Seto curvo que abraza el templo dejando libre la puerta norte.
    _hedge_arc(out, -92.0, 60.0, 24.0, 192.0, 248.0, 12)
    _hedge_arc(out, -92.0, 60.0, 24.0, 292.0, 348.0, 12)
    _hedge_arc(out, -92.0, 60.0, 24.0, 18.0, 162.0, 20, height=0.9)
    _hedge_arc(out, -92.0, 60.0, 38.0, 28.0, 152.0, 22, height=0.8)
    # Setos laterales del camino de entrada al templo.
    _hedge_line(out, -100, 36, -100, 45, height=0.85)
    _hedge_line(out, -84, 36, -84, 45, height=0.85)
    # Jardín de la residencia.
    _hedge_line(out, -31, -47, -31, -51, height=0.8)
    _hedge_line(out, 1, -47, 1, -51, height=0.8)
    _hedge_line(out, 34, -48, 34, -52, height=0.8)


# ---------------------------------------------------------------------------
# Templo de rayas azules y blancas
# ---------------------------------------------------------------------------


def _arch_panel(out, x, z, base_y, width, height, color, face="north",
                depth=0.22) -> None:
    """Rectángulo + semicírculo para simular un arco en una fachada."""
    rect_h = max(0.2, height - width / 2.0)
    if face in ("north", "south"):
        _box(out, x, base_y + rect_h / 2.0, z, width, rect_h, depth, color)
        cyl = S.make_cylinder(x, z, width / 2.0, depth, color, rot=(90, 0, 0))
        cyl.pos[1] = base_y + rect_h
        out.append(cyl)
    else:
        _box(out, x, base_y + rect_h / 2.0, z, depth, rect_h, width, color)
        cyl = S.make_cylinder(x, z, width / 2.0, depth, color, rot=(0, 0, 90))
        cyl.pos[1] = base_y + rect_h
        out.append(cyl)


def _arch_ring(out, x, z, base_y, width, face, color, depth=0.32) -> None:
    """Arco decorativo hecho con pequeños bloques (sin cerrar el vano)."""
    n = 11
    for i in range(n):
        ang = math.pi * i / (n - 1)
        px = math.cos(ang) * (width / 2.0)
        py = base_y + math.sin(ang) * (width / 2.0)
        if face in ("north", "south"):
            _box(out, x + px, py, z, 0.38, 0.38, depth, color)
        else:
            _box(out, x, py, z + px, depth, 0.38, 0.38, color)


def _temple_podium(out, cx=TEMPLE_CX, cz=TEMPLE_CZ) -> None:
    """Podio de piedra que eleva la terraza del templo y oculta una cripta."""
    half = 18.5
    floor_y = BASE + 0.10
    top_y = BASE + TEMPLE_LIFT - 0.15
    wall_h = top_y - floor_y
    t = 1.1
    yc = floor_y + wall_h / 2.0
    door_w = 4.2
    door_h = 2.30
    lintel_h = max(0.10, wall_h - door_h)

    # Solera y techo del podio.
    _box(out, cx, floor_y, cz, 37.0, 0.30, 37.0, STONE_GRAY)
    _box(out, cx, top_y, cz, 35.6, 0.30, 35.6, STONE_DARK)
    # Muros norte, este y oeste completos.
    _box(out, cx, yc, cz - half + t / 2.0, 37.0, wall_h, t, STONE)
    _box(out, cx - half + t / 2.0, yc, cz, t, wall_h, 37.0, STONE)
    _box(out, cx + half - t / 2.0, yc, cz, t, wall_h, 37.0, STONE)
    # Muro sur con acceso oculto a la cripta.
    seg = (37.0 - door_w) / 2.0
    _box(out, cx - door_w / 2.0 - seg / 2.0, yc, cz + half - t / 2.0,
         seg, wall_h, t, STONE)
    _box(out, cx + door_w / 2.0 + seg / 2.0, yc, cz + half - t / 2.0,
         seg, wall_h, t, STONE)
    _box(out, cx, floor_y + door_h + lintel_h / 2.0,
         cz + half - t / 2.0, door_w, lintel_h, t, STONE)

    # Escalera monumental en la fachada norte.
    steps = 12
    rise = TEMPLE_LIFT / steps
    for i in range(steps):
        h = (i + 1) * rise
        z = cz - half - 0.45 - i * 0.78
        _box(out, cx, BASE + 0.02 + h / 2.0, z, 9.6, h, 0.78, STONE_GRAY)
    for side in (-1, 1):
        _box(out, cx + side * 5.1, BASE + 1.55, cz - half - 4.4,
             0.5, 3.1, 9.6, STONE)

    # ---- Cripta interior ----
    _box(out, cx, floor_y + 0.20, cz, 34.0, 0.10, 34.0, STONE_DARK)
    # Pasillo y umbral de entrada.
    _box(out, cx, floor_y + 0.16, cz + half - 1.6, 3.4, 0.10, 3.2, "7A6E5C")
    _box(out, cx, floor_y + 2.44, cz + half - 0.55, door_w + 0.6, 0.24,
         0.55, WOOD_DARK)
    # Pilares de piedra en la sala.
    for px in (-9.0, 0.0, 9.0):
        for pz in (-9.0, 0.0, 9.0):
            _box(out, cx + px, floor_y + 1.25, cz + pz, 1.1, 2.1, 1.1,
                 STONE_DARK)
            _box(out, cx + px, top_y - 0.35, cz + pz, 1.5, 0.35, 1.5,
                 STONE_GRAY)

    # Cajas, estanterías y cajas fuertes.
    for bx, bz, bs in ((-13.0, -12.0, 1.5), (-11.2, -12.2, 1.1),
                       (13.0, -12.0, 1.6), (12.4, 9.5, 1.3),
                       (-13.5, 8.0, 1.2)):
        _box(out, cx + bx, floor_y + 0.20 + bs / 2.0, cz + bz,
             bs, bs, bs, WOOD_DARK)
        _box(out, cx + bx, floor_y + 0.20 + bs + 0.02, cz + bz,
             bs * 0.72, 0.06, bs * 0.72, WOOD)
    _box(out, cx - 0.5, floor_y + 1.15, cz - 14.5, 9.0, 1.9, 0.8,
         WOOD_DARK)
    for i in range(3):
        _box(out, cx - 0.5, floor_y + 0.62 + i * 0.6, cz - 14.05,
             8.2, 0.08, 0.12, WOOD)
    _box(out, cx + 8.5, floor_y + 0.62, cz + 13.0, 2.2, 1.2, 1.0,
         "4B4D4E")
    _box(out, cx + 8.5, floor_y + 0.75, cz + 12.45, 1.4, 0.5, 0.08,
         "2A2C2D")
    # Mesa de archivo con documentos y lámpara.
    _box(out, cx - 7.0, floor_y + 0.75, cz + 2.0, 4.0, 0.18, 1.8, WOOD)
    for dx in (-1.7, 1.7):
        for dz in (-0.7, 0.7):
            _box(out, cx - 7.0 + dx, floor_y + 0.42, cz + 2.0 + dz,
                 0.12, 0.80, 0.12, WOOD_DARK)
    _box(out, cx - 7.0, floor_y + 0.86, cz + 2.0, 1.6, 0.06, 1.0, "D9D2BE")
    _cyl(out, cx - 7.0, cz + 2.0, 0.06, 0.55, "C9A227",
         bottom=floor_y + 0.86)
    _sphere(out, cx - 7.0, floor_y + 1.5, cz + 2.0, 0.16, "E8D9A0")
    # Cámara acorazada en la pared oeste.
    _box(out, cx - 15.6, floor_y + 1.15, cz + 4.0, 0.5, 2.2, 3.4,
         "3A3C3D")
    _cyl(out, cx - 15.2, cz + 4.0, 0.55, 0.12, "6E7273",
         bottom=floor_y + 1.15)
    _sphere(out, cx - 15.0, floor_y + 1.15, cz + 4.0, 0.14, GOLD)
    # Nicho secreto al fondo de la cripta (detrás de la estantería).
    nx, nz = cx, cz - 16.0
    _box(out, nx - 2.6, floor_y + 1.15, nz, 0.32, 2.30, 2.4,
         STONE_DARK)
    _box(out, nx + 2.6, floor_y + 1.15, nz, 0.32, 2.30, 2.4,
         STONE_DARK)
    _box(out, nx, floor_y + 2.25, nz - 1.1, 5.5, 0.30, 2.4,
         STONE_DARK)
    _box(out, nx, floor_y + 0.05, nz, 5.2, 0.10, 2.3, "5E5648")
    for i in range(6):
        _box(out, nx - 1.4 + (i % 3) * 0.75,
             floor_y + 0.28 + (i // 3) * 0.20, nz - 0.55,
             0.62, 0.18, 0.34, GOLD)
    _box(out, nx + 1.2, floor_y + 0.50, nz + 0.35, 1.2, 0.9, 1.2,
         WOOD_DARK)
    _box(out, nx + 1.2, floor_y + 0.98, nz + 0.35, 0.85, 0.10, 0.60,
         "101010")
    _box(out, nx + 1.2, floor_y + 1.04, nz + 0.35, 0.72, 0.03, 0.50,
         GOLD)
    out.append(S.MapObject("custard",
                           [nx + 0.5, floor_y + 0.55, nz + 0.15],
                           [0, 0, 0], [1, 1, 1], {}))
    _light(out, nx, floor_y + 2.0, nz, "FFE3A0", rng=7, intensity=0.8)
    # Iluminación fría de búnker.
    for lx, lz in ((-9.0, -9.0), (9.0, 9.0), (0.0, 14.0)):
        _light(out, cx + lx, floor_y + 2.2, cz + lz, "CFE3F2",
               rng=13, intensity=0.9)


def _temple(out, cx=TEMPLE_CX, cz=TEMPLE_CZ) -> None:
    start = len(out)
    # Terraza de mármol blanco.
    _box(out, cx, BASE + 0.05, cz, 36.0, 0.10, 36.0, TEMPLE_WHITE)
    _box(out, cx, BASE + 0.11, cz, 35.0, 0.06, 35.0, CONCRETE)

    # Laberinto rojo y blanco frente a la puerta (norte).
    for i, size in enumerate((20.0, 16.5, 13.0, 9.5)):
        y = BASE + 0.15
        t = 0.55 if i % 2 == 0 else 0.42
        color = RED_MOSAIC
        # Cuatro lados de un cuadrado; se deja abierto el lado norte.
        lz = 45.5
        _box(out, cx - size / 2.0, y, lz, t, 0.02, size * 0.55, color)
        _box(out, cx + size / 2.0, y, lz, t, 0.02, size * 0.55, color)
        _box(out, cx, y, lz + size * 0.275, size, 0.02, t, color)
        if i < 2:
            _box(out, cx, y, lz - size * 0.10, size * 0.55, 0.02, t, color)

    # Plinto blanco del templo.
    _box(out, cx, BASE + 0.45, cz, 19.6, 0.9, 19.6, TEMPLE_WHITE)
    _box(out, cx, BASE + 0.95, cz, 20.4, 0.18, 20.4, TRIM)

    half = 9.0
    wall_h = 9.0
    band_h = 1.0
    z0 = BASE + 0.98
    north_z = cz - half + 0.36
    south_z = cz + half - 0.36
    west_x = cx - half + 0.36
    east_x = cx + half - 0.36
    door_w = 5.6
    door_h = 6.2

    for b in range(9):
        y = z0 + b * band_h + band_h / 2.0
        color = TEMPLE_WHITE if b % 2 == 0 else TEMPLE_BLUE
        # Muro norte con hueco de puerta en las franjas bajas.
        if z0 + (b + 1) * band_h <= z0 + door_h:
            seg = (18.0 - door_w) / 2.0
            _box(out, cx - door_w / 2.0 - seg / 2.0, y, north_z,
                 seg, band_h, 0.72, color)
            _box(out, cx + door_w / 2.0 + seg / 2.0, y, north_z,
                 seg, band_h, 0.72, color)
        else:
            _box(out, cx, y, north_z, 18.0, band_h, 0.72, color)
        # Muros sur, este y oeste completos.
        _box(out, cx, y, south_z, 18.0, band_h, 0.72, color)
        _box(out, west_x, y, cz, 0.72, band_h, 18.0, color)
        _box(out, east_x, y, cz, 0.72, band_h, 18.0, color)

    # Marco arqueado y dos hojas de madera abiertas hacia dentro.
    _arch_ring(out, cx, north_z - 0.02, BASE + 1.05 + door_h, door_w,
               "north", ARCH_WOOD)
    _box(out, cx - door_w / 2.0 - 0.20, BASE + 1.05 + door_h / 2.0,
         north_z - 0.16, 0.28, door_h, 0.20, TEMPLE_WHITE)
    _box(out, cx + door_w / 2.0 + 0.20, BASE + 1.05 + door_h / 2.0,
         north_z - 0.16, 0.28, door_h, 0.20, TEMPLE_WHITE)
    for side in (-1, 1):
        _box(out, cx + side * (door_w / 2.0 - 0.25), BASE + 1.05 + 1.75,
             north_z + 1.55, 0.20, 3.5, 2.9, ARCH_WOOD,
             yaw=side * 64.0)
        _sphere(out, cx + side * 1.55, BASE + 2.7, north_z + 0.32,
                0.15, GOLD)
    # Escalinata de entrada.
    for i in range(3):
        _box(out, cx, BASE + 0.08 + i * 0.12, north_z - 0.9 - i * 0.55,
             7.4 + i * 1.2, 0.12 + i * 0.12, 0.9, TEMPLE_WHITE)

    # Ventanas arqueadas grandes en las otras tres fachadas (oscuras).
    _arch_panel(out, cx, south_z + 0.02, BASE + 1.5, 5.2, 5.8,
                ARCH_DARK, face="south", depth=0.26)
    _arch_panel(out, west_x - 0.02, cz, BASE + 1.5, 5.2, 5.8,
                ARCH_DARK, face="west", depth=0.26)
    _arch_panel(out, east_x + 0.02, cz, BASE + 1.5, 5.2, 5.8,
                ARCH_DARK, face="east", depth=0.26)
    # Marcos blancos finos alrededor de las ventanas.
    _box(out, cx, BASE + 1.5 + 2.9, south_z + 0.18, 5.8, 0.28, 0.18, TRIM)
    _box(out, west_x - 0.18, BASE + 1.5 + 2.9, cz, 0.18, 0.28, 5.8, TRIM)
    _box(out, east_x + 0.18, BASE + 1.5 + 2.9, cz, 0.18, 0.28, 5.8, TRIM)

    # Interior: suelo, alfombra, piano, biblioteca y despacho.
    _box(out, cx, BASE + 1.03, cz, 17.0, 0.10, 17.0, WOOD_LIGHT)
    _box(out, cx, BASE + 1.09, cz + 1.0, 11.0, 0.03, 9.0, None, tex="carpet")
    _box(out, cx, BASE + 1.11, cz + 1.0, 9.0, 0.02, 7.0, None, tex="carpet")
    # Piano de cola.
    _box(out, cx - 4.5, BASE + 1.55, cz - 2.7, 4.0, 0.75, 2.4, "141414")
    _box(out, cx - 4.5, BASE + 1.98, cz - 2.7, 4.4, 0.14, 2.7, "1F1F1F",
         yaw=8)
    for dx, dz in ((-5.8, -3.5), (-3.2, -3.5), (-4.5, -1.6)):
        _cyl(out, cx + dx, cz + dz, 0.13, 0.9, "101010",
             bottom=BASE + 1.1)
    _box(out, cx - 4.5, BASE + 1.35, cz - 1.3, 2.2, 0.28, 0.7, "202020")
    # Biblioteca de la pared sur.
    _box(out, cx + 4.0, BASE + 3.1, south_z - 0.9, 7.0, 3.9, 0.7, WOOD)
    for i in range(4):
        _box(out, cx + 4.0, BASE + 1.55 + i * 0.95, south_z - 1.28,
             6.4, 0.10, 0.12, WOOD_DARK)
        for k in range(9):
            _box(out, cx + 1.1 + k * 0.68, BASE + 1.25 + i * 0.95,
                 south_z - 1.34, 0.42, 0.55, 0.22,
                 ("B2453A", "2F5FA6", "C9A227", "3F7134", "E8E2D2")[k % 5])
    # Mesa, silla y lámpara.
    _box(out, cx + 4.0, BASE + 1.85, cz + 3.0, 4.0, 0.25, 2.0, WOOD_DARK)
    for dx, dz in ((-1.6, -0.7), (1.6, -0.7), (-1.6, 0.7), (1.6, 0.7)):
        _cyl(out, cx + 4.0 + dx, cz + 3.0 + dz, 0.12, 0.85, WOOD_DARK,
             bottom=BASE + 1.1)
    _box(out, cx + 4.0, BASE + 1.45, cz + 4.4, 1.6, 0.6, 1.4, "252525")
    _sphere(out, cx + 3.1, BASE + 2.35, cz + 3.1, 0.30, "E8D9A0")
    _cyl(out, cx + 3.1, cz + 3.1, 0.06, 0.5, "C9A227", bottom=BASE + 2.0)
    # Estatua dorada interior sobre pedestal.
    _box(out, cx - 5.0, BASE + 1.5, cz + 4.5, 1.4, 0.8, 1.4, STONE)
    _person(out, cx - 5.0, cz + 4.5, BASE + 1.9, "C9A227", "C9A227",
            "C9A227", yaw=180)
    # Tapices y cuadros.
    for tx, tz, tw in ((cx - 7.0, cz - 6.5, 4.0), (cx + 7.0, cz - 6.5, 4.0),
                       (cx - 7.0, cz + 6.0, 3.0)):
        _box(out, tx, BASE + 3.0, tz, tw, 3.2, 0.12, "8E2E2E")
        _box(out, tx, BASE + 3.0, tz, tw - 0.5, 2.7, 0.14, "C9A227")
        _box(out, tx, BASE + 3.0, tz, tw - 0.9, 2.3, 0.16, "2F5FA6")
    # Iluminación interior abundante: el templo debe poder verse por dentro.
    for lx, lz in ((-5.5, -5.5), (5.5, -5.5), (-5.5, 5.5), (5.5, 5.5),
                   (0.0, -6.0), (0.0, 6.0)):
        _light(out, cx + lx, BASE + 6.4, cz + lz, "FFE7B0",
               rng=13, intensity=1.15)
    _light(out, cx, BASE + 6.5, cz, "FFF0CC", rng=19, intensity=1.4)
    _light(out, cx, BASE + 4.2, north_z + 2.4, "FFE3B0", rng=10,
           intensity=1.0)

    # Cornisa y azotea plana tostada.
    _box(out, cx, BASE + 9.92, cz, 20.2, 0.34, 20.2, TRIM)
    _box(out, cx, BASE + 10.45, cz, 19.6, 0.85, 19.6, TEMPLE_ROOF)
    _box(out, cx, BASE + 10.92, cz, 18.6, 0.36, 18.6, TEMPLE_ROOF_DARK)
    _box(out, cx, BASE + 11.14, cz, 8.0, 0.16, 8.0, "D6C7A6")
    # Pequeñas gárgolas/remates en las esquinas de la azotea.
    for gx in (-8.7, 8.7):
        for gz in (-8.7, 8.7):
            _sphere(out, cx + gx, BASE + 11.15, cz + gz, 0.55, TEMPLE_ROOF_DARK)
            _sphere(out, cx + gx, BASE + 11.55, cz + gz, 0.30, GOLD)

    # Faroles en la terraza.
    for lx, lz in ((cx - 15.5, cz - 15.5), (cx + 15.5, cz - 15.5),
                   (cx - 15.5, cz + 15.5), (cx + 15.5, cz + 15.5)):
        _cyl(out, lx, lz, 0.16, 3.6, "2F2F2F")
        _box(out, lx, BASE + 3.75, lz, 0.7, 0.55, 0.7, "3A3A3A")
        _light(out, lx, BASE + 3.7, lz, "FFE0A0", rng=14, intensity=1.0)

    # Muro de piedra en el borde sur de la terraza.
    for i in range(18):
        ang = math.radians(200 + i * 7.2)
        x = cx + math.cos(ang) * 25.5
        z = cz + math.sin(ang) * 25.5
        _box_rot(out, x, BASE + 0.55, z, 2.6, 1.1, 1.3, STONE,
                 rot=(0, -ang * 57.3, 0))

    # Eleva todo el conjunto sobre el podio (cripta secreta debajo).
    for obj in out[start:]:
        obj.pos[1] += TEMPLE_LIFT

    # Podio, escalinata y cripta a nivel del suelo (no se elevan).
    _temple_podium(out, cx, cz)


# ---------------------------------------------------------------------------
# Residencia principal, piscina y cabañas
# ---------------------------------------------------------------------------


def _hip_roof(out, cx, cz, w, d, base_y, color, layers=4, overhang=1.6):
    for i in range(layers):
        t = i / max(1, layers - 1)
        sx = (w + overhang * 2) * (1 - 0.62 * t)
        sz = (d + overhang * 2) * (1 - 0.62 * t)
        _box(out, cx, base_y + i * 0.62, cz, sx, 0.62, sz,
             color if i % 2 == 0 else ROOF_BLUE_DARK)


def _window(out, x, y, z, w, h, color=GLASS, trim=TRIM, face="south"):
    if face in ("south", "north"):
        _box(out, x, y, z, w + 0.4, h + 0.4, 0.16, trim)
        _box(out, x, y, z + (0.10 if face == "south" else -0.10),
             w, h, 0.12, color)
        _box(out, x, y, z + (0.18 if face == "south" else -0.18),
             0.12, h, 0.06, trim)
    else:
        _box(out, x, y, z, 0.16, h + 0.4, w + 0.4, trim)
        _box(out, x + (0.10 if face == "east" else -0.10), y, z,
             0.12, h, w, color)
        _box(out, x + (0.18 if face == "east" else -0.18), y, z,
             0.06, h, 0.12, trim)


def _room(out, cx, cz, w, d, h, color, door_face="south", door_w=2.6,
          door_h=2.4, t=0.45, floor_color=None) -> None:
    """Suelo + cuatro paredes con un hueco de puerta (para poder entrar)."""
    if floor_color:
        _box(out, cx, BASE + 0.06, cz, w - 0.1, 0.12, d - 0.1, floor_color)

    def wall_z(zc, door):
        if not door:
            _box(out, cx, BASE + h / 2.0, zc, w, h, t, color)
            return
        seg = (w - door_w) / 2.0
        for side in (-1, 1):
            _box(out, cx + side * (door_w / 2.0 + seg / 2.0),
                 BASE + h / 2.0, zc, seg, h, t, color)
        lintel = h - door_h
        if lintel > 0.01:
            _box(out, cx, BASE + door_h + lintel / 2.0, zc,
                 door_w, lintel, t, color)

    def wall_x(xc, door):
        if not door:
            _box(out, xc, BASE + h / 2.0, cz, t, h, d, color)
            return
        seg = (d - door_w) / 2.0
        for side in (-1, 1):
            _box(out, xc, BASE + h / 2.0,
                 cz + side * (door_w / 2.0 + seg / 2.0), t, h, seg, color)
        lintel = h - door_h
        if lintel > 0.01:
            _box(out, xc, BASE + door_h + lintel / 2.0, cz,
                 t, lintel, door_w, color)

    wall_z(cz + d / 2.0 - t / 2.0, door_face == "south")
    wall_z(cz - d / 2.0 + t / 2.0, door_face == "north")
    wall_x(cx + w / 2.0 - t / 2.0, door_face == "east")
    wall_x(cx - w / 2.0 + t / 2.0, door_face == "west")


def _door_trim(out, cx, cz, w, d, face, door_w=2.6, door_h=2.4,
               color=TRIM) -> None:
    if face in ("south", "north"):
        sign = 1 if face == "south" else -1
        z = cz + sign * (d / 2.0 + 0.02)
        for side in (-1, 1):
            _box(out, cx + side * (door_w / 2.0 + 0.13),
                 BASE + door_h / 2.0, z, 0.26, door_h, 0.14, color)
        _box(out, cx, BASE + door_h + 0.13, z, door_w + 0.52, 0.26,
             0.14, color)
        _box(out, cx, BASE + 0.035, z + sign * 0.35,
             door_w + 0.4, 0.07, 0.8, "C9BFA8")
    else:
        sign = 1 if face == "east" else -1
        x = cx + sign * (w / 2.0 + 0.02)
        for side in (-1, 1):
            _box(out, x, BASE + door_h / 2.0,
                 cz + side * (door_w / 2.0 + 0.13), 0.14, door_h,
                 0.26, color)
        _box(out, x, BASE + door_h + 0.13, cz, 0.14, 0.26,
             door_w + 0.52, color)
        _box(out, x + sign * 0.35, BASE + 0.035, cz,
             0.8, 0.07, door_w + 0.4, "C9BFA8")


def _interior_residence(out, cx=-15.0, cz=-58.0, w=26.0, d=16.0,
                        h=5.4) -> None:
    """Salón, comedor, mezzanine y estudio de la residencia principal."""
    y0 = BASE + 0.12
    # Alfombra del salón.
    _box(out, cx - 5.0, y0 + 0.02, cz + 3.0, 10.0, 0.03, 6.4, None, tex="carpet")
    _box(out, cx - 5.0, y0 + 0.045, cz + 3.0, 8.6, 0.02, 5.2, "A64A44")
    # Dos sofás enfrentados y mesa de centro.
    for sz, back in ((cz + 0.4, 1), (cz + 5.8, -1)):
        _box(out, cx - 5.0, y0 + 0.45, sz, 6.2, 0.60, 1.7, "25324A")
        _box(out, cx - 5.0, y0 + 0.88, sz + back * 0.68, 6.2, 0.95, 0.45,
             "1C273B")
        for ox in (-2.8, 2.8):
            _box(out, cx - 5.0 + ox, y0 + 0.72, sz + back * 0.64,
                 0.45, 0.55, 1.3, "2E3E5C")
    _box(out, cx - 5.0, y0 + 0.38, cz + 3.1, 3.6, 0.22, 1.8, WOOD_DARK)
    _box(out, cx - 5.0, y0 + 0.14, cz + 3.1, 3.0, 0.22, 1.2, WOOD)
    _sphere(out, cx - 5.6, y0 + 0.62, cz + 3.1, 0.22, GOLD)
    _cyl(out, cx - 5.6, cz + 3.1, 0.06, 0.4, GOLD, bottom=y0 + 0.30)
    # Chimenea en la pared norte.
    fz = cz - d / 2.0 + 0.55
    _box(out, cx, y0 + 1.9, fz, 5.0, 3.8, 0.9, STONE_DARK)
    _box(out, cx, y0 + 1.2, fz + 0.46, 2.6, 2.4, 0.20, "1E1B18")
    _box(out, cx, y0 + 0.35, fz + 0.46, 3.4, 0.35, 0.5, STONE)
    _box(out, cx, y0 + 2.55, fz + 0.46, 5.6, 0.35, 0.7, STONE)
    _light(out, cx, y0 + 1.1, fz + 0.9, "FF8A3C", rng=8, intensity=1.4)
    # Retrato de Jeffrey Epstein sobre la chimenea.
    _box(out, cx, y0 + 3.4, fz + 0.48, 2.4, 2.8, 0.12, GOLD)
    _box(out, cx, y0 + 3.4, fz + 0.55, 2.0, 2.4, 0.10, "24344C")
    _person(out, cx, fz + 0.64, y0 + 2.55, skin="D8A87C",
            shirt="2B3550", pants="2B3550", yaw=0.0, scale=0.62,
            hair="C9C4BA", face=False)
    _box(out, cx, y0 + 2.15, fz + 0.62, 0.9, 0.16, 0.06, GOLD)
    # Comedor central.
    _box(out, cx - 6.0, y0 + 0.78, cz - 4.5, 6.4, 0.22, 2.2, WOOD_DARK)
    for ox in (-2.6, 2.6):
        for oz in (-0.8, 0.8):
            _cyl(out, cx - 6.0 + ox, cz - 4.5 + oz, 0.10, 0.76, WOOD_DARK,
                 bottom=y0 + 0.04)
    for i, ox in enumerate((-2.4, 0.0, 2.4)):
        for oz, yaw in ((-1.5, 0.0), (1.5, 180.0)):
            sx = cx - 6.0 + ox
            sz = cz - 4.5 + oz
            _box(out, sx, y0 + 0.44, sz, 0.55, 0.10, 0.55, WOOD_LIGHT)
            _box(out, sx, y0 + 0.72, sz, 0.55, 0.70, 0.12, WOOD_DARK)
            for dx in (-0.20, 0.20):
                for dz in (-0.20, 0.20):
                    _cyl(out, sx + dx, sz + dz, 0.035, 0.42, WOOD_DARK,
                         bottom=y0 + 0.02)
    _box(out, cx - 6.0, y0 + 1.00, cz - 4.5, 2.2, 0.06, 1.0, TRIM)
    for ox in (-0.5, 0.5):
        _sphere(out, cx - 6.0 + ox, y0 + 1.10, cz - 4.5, 0.12, "E8D9A0")
    _cyl(out, cx - 6.0, cz - 4.5, 0.07, 0.10, GOLD, bottom=y0 + 0.88)
    # Piano en el salón.
    _box(out, cx - 9.0, y0 + 0.55, cz - 1.6, 3.4, 0.65, 1.9, "141414")
    _box(out, cx - 9.0, y0 + 0.92, cz - 1.6, 3.8, 0.12, 2.1, "1F1F1F",
         yaw=6)
    _box(out, cx - 9.0, y0 + 0.74, cz - 0.4, 2.8, 0.08, 0.4, TRIM)
    # Mezzanine al este con escalera.
    mx = cx + 8.2
    mz = cz - 3.2
    _box(out, mx, y0 + 2.85, mz, 8.4, 0.18, 6.6, WOOD)
    _box(out, mx, y0 + 2.74, mz, 8.4, 0.10, 6.6, WOOD_DARK)
    for side in (-1, 1):
        _box(out, mx, y0 + 3.30, mz + side * 3.3, 8.4, 0.09, 0.09, WOOD)
    # Barandilla sur (con hueco para la escalera) y oeste.
    for ox in (-3.6, -2.0, 2.0, 3.6):
        _box(out, mx + ox, y0 + 3.05, mz + 3.3, 0.12, 0.55, 0.12, WOOD)
    _box(out, mx, y0 + 3.42, mz + 3.3, 8.4, 0.08, 0.08, WOOD)
    for oz in (-2.4, 0.0, 2.4):
        _box(out, mx - 4.2, y0 + 3.05, mz + oz, 0.12, 0.55, 0.12, WOOD)
    _box(out, mx - 4.2, y0 + 3.42, mz, 0.08, 0.08, 6.6, WOOD)
    # Escalera de 10 peldaños hasta el mezzanine.
    for i in range(10):
        top = 0.29 * (i + 1)
        _box(out, cx + 5.2, y0 + top / 2.0, cz + 4.6 - i * 0.62,
             2.2, top, 0.62, WOOD)
    # Estudio bajo el mezzanine: mesa, silla y libro negro.
    _box(out, cx + 7.8, y0 + 0.80, cz + 2.4, 3.0, 0.18, 1.5, WOOD_DARK)
    for ox in (-1.2, 1.2):
        for oz in (-0.5, 0.5):
            _cyl(out, cx + 7.8 + ox, cz + 2.4 + oz, 0.08, 0.78, WOOD_DARK,
                 bottom=y0 + 0.04)
    _box(out, cx + 7.8, y0 + 0.50, cz + 3.3, 1.1, 0.10, 1.1, "202020")
    _box(out, cx + 7.8, y0 + 0.82, cz + 3.3, 0.9, 0.60, 0.12, "202020")
    _box(out, cx + 7.0, y0 + 0.92, cz + 2.4, 0.9, 0.10, 0.6, "101010")
    _box(out, cx + 7.0, y0 + 1.02, cz + 2.4, 0.8, 0.08, 0.5, "C9A227")
    # Lámparas.
    _light(out, cx - 5.0, y0 + 3.7, cz + 3.0, "FFE3B0", rng=16,
           intensity=1.2)
    _light(out, mx, y0 + 4.0, mz, "FFE3B0", rng=14, intensity=1.0)
    _light(out, cx - 6.0, y0 + 2.7, cz - 4.5, "FFE3B0", rng=10,
           intensity=0.9)
    # Cuadros adicionales.
    for pz, pw in ((cz + 6.0, 2.4), (cz - 6.0, 2.2)):
        _box(out, cx - w / 2.0 + 0.66, y0 + 3.1, pz, 0.10, 2.4, pw, GOLD)
        _box(out, cx - w / 2.0 + 0.60, y0 + 3.1, pz, 0.10, 2.0, pw - 0.4,
             "355C8C")


def _main_residence(out, cx=-15.0, cz=-58.0) -> None:
    w, d, h = 26.0, 16.0, 5.4
    # Jardín y plataforma.
    _box(out, cx, BASE + 0.025, cz, w + 10, 0.05, d + 12, CONCRETE)
    # Cuerpo hueco de piedra, con puerta abierta al sur.
    _room(out, cx, cz, w, d, h, STONE, door_face="south",
          door_w=4.2, door_h=3.8, t=0.7, floor_color=WOOD_LIGHT)
    _box(out, cx, BASE + 0.30, cz, w + 0.5, 0.60, d + 0.5, STONE_DARK)
    _door_trim(out, cx, cz, w, d, "south", door_w=4.2, door_h=3.8)
    # Tejado azul a cuatro aguas.
    _hip_roof(out, cx, cz, w, d, BASE + h, ROOF_BLUE, layers=5)
    _box(out, cx, BASE + h - 0.10, cz, w - 1.4, 0.15, d - 1.4, "6B5A44")
    # Fachada sur: porche con columnas blancas y ventanales.
    front_z = cz + d / 2.0
    _box(out, cx, BASE + 0.18, front_z + 3.2, w - 2, 0.30, 6.4, WHITE)
    for i in range(7):
        px = cx - 10.5 + i * 3.5
        _cyl(out, px, front_z + 5.9, 0.34, 4.6, WHITE)
        _sphere(out, px, BASE + 4.75, front_z + 5.9, 0.46, TRIM)
    _box(out, cx, BASE + 4.95, front_z + 3.2, w, 0.45, 7.0, ROOF_BLUE)
    _box(out, cx, BASE + 5.22, front_z + 3.2, w, 0.16, 7.2, TRIM)
    # Escalera de entrada.
    for i in range(3):
        _box(out, cx, BASE + 0.10 + i * 0.12, front_z + 6.8 + i * 0.55,
             6.2, 0.12 + i * 0.12, 1.0, CONCRETE)
    # Hojas de la puerta abiertas hacia el interior.
    for side in (-1, 1):
        _box(out, cx + side * 2.0, BASE + 1.9, front_z - 1.0,
             0.18, 3.6, 2.0, ARCH_WOOD, yaw=side * 55)
        _sphere(out, cx + side * 1.3, BASE + 1.9, front_z + 0.18,
                0.09, GOLD)
    # Ventanales exteriores.
    for vx in (-10.5, -6.0, 6.0, 10.5):
        _window(out, cx + vx, BASE + 2.6, front_z + 0.03, 3.0, 3.0,
                face="south")
    for vz in (-4.0, 2.0):
        _window(out, cx - w / 2.0 - 0.03, BASE + 2.6, cz + vz, 2.6, 3.0,
                face="west")
        _window(out, cx + w / 2.0 + 0.03, BASE + 2.6, cz + vz, 2.6, 3.0,
                face="east")
    for vx in (-8.0, 0.0, 8.0):
        _window(out, cx + vx, BASE + 2.6, cz - d / 2.0 - 0.03, 3.0, 3.0,
                face="north")
    # Chimenea de piedra.
    _box(out, cx + 8.5, BASE + 6.2, cz - 3.5, 1.6, 3.2, 1.6, STONE_DARK)
    _box(out, cx + 8.5, BASE + 7.9, cz - 3.5, 2.0, 0.35, 2.0, STONE)
    # Banderola.
    _cyl(out, cx - 12.0, cz - 7.0, 0.09, 8.0, "E9E9E9")
    _box(out, cx - 10.6, BASE + 7.4, cz - 7.0, 2.8, 1.4, 0.10,
         TEMPLE_BLUE)
    _interior_residence(out, cx, cz, w, d, h)


def _pool_area(out, cx=20.0, cz=-55.0) -> None:
    # Deck blanco.
    _box(out, cx, BASE + 0.06, cz, 30.0, 0.12, 20.0, WHITE)
    _box(out, cx, BASE + 0.13, cz, 29.0, 0.04, 19.0, CREAM)
    # Piscina.
    _box(out, cx, BASE + 0.10, cz, 18.0, 0.14, 9.0, "2E86A8")
    _box(out, cx, BASE + 0.185, cz, 16.8, 0.03, 7.8, "58BCD8")
    _box(out, cx, BASE + 0.205, cz, 15.0, 0.02, 6.2, "6FD0E4")
    # Bordillo.
    for sx in (-9.2, 9.2):
        _box(out, cx + sx, BASE + 0.16, cz, 0.6, 0.14, 9.0, STONE)
    for sz in (-4.7, 4.7):
        _box(out, cx, BASE + 0.16, cz + sz, 18.6, 0.14, 0.6, STONE)
    # Escalera dentro del agua.
    for i in range(3):
        _box(out, cx - 6.5 + i * 0.9, BASE + 0.08, cz + 4.1, 0.8, 0.06,
             2.4, "E9F7F8")
    # Cuatro cabañas al norte de la piscina (entrables y con luz).
    for i, bx in enumerate((6.0, 14.0, 22.0, 30.0)):
        bz = cz - 13.5
        _room(out, bx, bz, 5.4, 4.6, 2.7, WHITE, door_face="south",
              door_w=2.2, door_h=2.2, t=0.25, floor_color=WOOD_LIGHT)
        _door_trim(out, bx, bz, 5.4, 4.6, "south", door_w=2.2, door_h=2.2)
        _box(out, bx, BASE + 2.75, bz, 5.9, 0.24, 5.1, TRIM)
        _hip_roof(out, bx, bz, 5.0, 4.2, BASE + 2.83, ROOF_BLUE, layers=2,
                  overhang=0.9)
        # Cama pequeña y mesilla.
        _box(out, bx + 1.2, BASE + 0.48, bz - 1.0, 2.0, 0.45, 2.0,
             WHITE)
        _box(out, bx + 1.2, BASE + 0.78, bz - 1.7, 1.8, 0.25, 0.6,
             "E8E2D2")
        _box(out, bx - 1.5, BASE + 0.42, bz - 1.5, 0.7, 0.7, 0.7,
             WOOD_DARK)
        _light(out, bx, BASE + 2.35, bz, "FFE3B0", rng=6, intensity=0.85)
        # Tumbona delante.
        _box(out, bx, BASE + 0.42, bz + 4.0, 1.1, 0.18, 2.6, WOOD_LIGHT)
        _box(out, bx, BASE + 0.55, bz + 4.8, 1.1, 0.55, 0.18, WOOD)
        _box(out, bx, BASE + 0.62, bz + 3.2, 0.9, 0.14, 1.0, "4FA3B8")
        for lx in (-0.42, 0.42):
            _cyl(out, bx + lx, bz + 3.0, 0.06, 0.42, WOOD)
    # Tumbonas al sur de la piscina y sombrillas.
    for i in range(6):
        lx = cx - 10.0 + i * 4.0
        lz = cz + 7.2
        _box(out, lx, BASE + 0.42, lz, 1.2, 0.18, 2.7, WOOD_LIGHT)
        _box(out, lx, BASE + 0.57, lz - 0.8, 1.2, 0.55, 0.18, WOOD)
        _box(out, lx, BASE + 0.62, lz + 0.2, 0.95, 0.14, 1.3, "E8E2D2")
    for ux in (cx - 8.0, cx, cx + 8.0):
        uz = cz + 10.2
        _cyl(out, ux, uz, 0.09, 3.0, "D8D2C2")
        _box(out, ux, BASE + 3.05, uz, 4.2, 0.12, 4.2, "F0E6CE")
        _box(out, ux, BASE + 3.14, uz, 3.4, 0.10, 3.4, "4FA3B8")


def _villa(out, cx, cz, w=13.0, d=9.0, h=3.6, roof=ROOF_BLUE,
           wall=WHITE) -> None:
    # Casa hueca con puerta abierta al sur: se puede entrar.
    _room(out, cx, cz, w, d, h, wall, door_face="south",
          door_w=2.6, door_h=2.5, t=0.4, floor_color=WOOD_LIGHT)
    _box(out, cx, BASE + 0.18, cz, w + 0.4, 0.36, d + 0.4, CREAM)
    _door_trim(out, cx, cz, w, d, "south", door_w=2.6, door_h=2.5)
    _hip_roof(out, cx, cz, w, d, BASE + h, roof, layers=3, overhang=1.2)
    front = cz + d / 2.0
    _box(out, cx, BASE + 0.12, front + 1.6, w - 1.5, 0.24, 3.2, WHITE)
    for px in (-w / 2.0 + 1.2, -w / 6.0, w / 6.0, w / 2.0 - 1.2):
        _cyl(out, cx + px, front + 2.9, 0.22, 2.8, TRIM)
    _box(out, cx, BASE + 3.0, front + 1.6, w - 0.4, 0.28, 3.4, roof)
    # Hojas de la puerta abiertas.
    for side in (-1, 1):
        _box(out, cx + side * 1.25, BASE + 1.25, front - 0.55,
             0.14, 2.4, 1.5, ARCH_WOOD, yaw=side * 58)
    for vx in (-w / 2.0 + 2.2, w / 2.0 - 2.2):
        _window(out, cx + vx, BASE + 1.8, front + 0.02, 2.0, 1.8,
                face="south")
    for vz in (-1.8, 1.8):
        _window(out, cx - w / 2.0 - 0.02, BASE + 1.8, cz + vz, 1.8, 1.8,
                face="west")
        _window(out, cx + w / 2.0 + 0.02, BASE + 1.8, cz + vz, 1.8, 1.8,
                face="east")
    # Interior: cama, mesilla, alfombra y mesa.
    _box(out, cx, BASE + 0.16, cz, w - 1.2, 0.04, d - 1.2, None, tex="carpet")
    _box(out, cx + w / 2.0 - 2.1, BASE + 0.55, cz - 1.8, 2.2, 0.55, 3.2,
         WHITE)
    _box(out, cx + w / 2.0 - 2.1, BASE + 0.95, cz - 2.8, 2.0, 0.30, 0.9,
         "E8E2D2")
    _box(out, cx + w / 2.0 - 2.1, BASE + 0.82, cz - 0.5, 2.2, 0.12, 1.4,
         TEMPLE_BLUE)
    _box(out, cx + w / 2.0 - 3.5, BASE + 0.42, cz - 2.8, 0.7, 0.7, 0.7,
         WOOD_DARK)
    _sphere(out, cx + w / 2.0 - 3.5, BASE + 0.92, cz - 2.8, 0.20,
            "E8D9A0")
    _box(out, cx - w / 2.0 + 2.2, BASE + 0.55, cz + 0.7, 2.4, 0.18, 1.2,
         WOOD_DARK)
    for ox in (-0.9, 0.9):
        _cyl(out, cx - w / 2.0 + 2.2 + ox, cz + 0.7, 0.07, 0.52,
             WOOD_DARK, bottom=BASE + 0.04)
    _light(out, cx, BASE + 2.7, cz, "FFE3B0", rng=8, intensity=0.9)


def _residences(out) -> None:
    _main_residence(out)
    _pool_area(out)
    _villa(out, 24.0, -82.0, 14.0, 9.0, 3.8, wall=BRICK_WALL)
    _villa(out, -49.0, -72.0, 12.0, 8.0, 3.4, wall=STONE_WALL)
    _villa(out, -58.0, -12.0, 11.0, 8.0, 3.2, ROOF_BLUE_DARK,
           wall=LOG_WALL)
    # Casetas de servicio (sheds) al suroeste de la residencia.
    for i, (sx, sz) in enumerate(((-33.0, -76.0), (-26.0, -78.0))):
        _box(out, sx, BASE + 1.3, sz, 5.0, 2.6, 4.0, WOOD_DARK)
        _box(out, sx, BASE + 2.7, sz, 5.4, 0.3, 4.4, METAL_GRAY)
        _box(out, sx, BASE + 0.95, sz + 2.02, 2.4, 2.1, 0.12, WOOD_LIGHT)
    # Kiosco/tienda junto al muelle (entrable).
    _room(out, -122.0, 4.0, 7.0, 5.0, 2.4, WHITE, door_face="south",
          door_w=2.6, door_h=2.1, t=0.32, floor_color=WOOD_LIGHT)
    _door_trim(out, -122.0, 4.0, 7.0, 5.0, "south", door_w=2.6, door_h=2.1)
    _hip_roof(out, -122.0, 4.0, 6.6, 4.6, BASE + 2.4, ROOF_BLUE,
              layers=2, overhang=1.0)
    # Mostrador y estanterías.
    _box(out, -122.0, BASE + 0.85, 2.6, 5.4, 0.20, 0.9, WOOD_DARK)
    _box(out, -122.0, BASE + 0.45, 2.6, 5.0, 0.80, 0.7, WOOD)
    for i in range(4):
        _box(out, -123.6 + i * 1.1, BASE + 1.35, 1.35, 0.9, 0.10, 0.5,
             WOOD_DARK)
        for k in range(2):
            _box(out, -123.6 + i * 1.1, BASE + 1.02 + k * 0.4, 1.35,
                 0.6, 0.3, 0.3, ("C9A227", "2F5FA6", "B2453A",
                                 "3F7134")[(i + k) % 4])
    _box(out, -122.0, BASE + 2.15, 6.52, 5.6, 0.18, 0.14, WOOD)
    _text(out, -122.0, BASE + 2.05, 6.62, "ISLA SHOP", "F6F2E7",
          yaw=180, scale=(1.1, 1.1, 1.1))


# ---------------------------------------------------------------------------
# Muelle, yate y velero
# ---------------------------------------------------------------------------


def _dock(out) -> None:
    x0, x1, z = -132.0, -168.0, 15.0
    # Pilotes.
    for i in range(13):
        px = x0 + (x1 - x0) * i / 12.0
        for pz in (z - 1.7, z + 1.7):
            _cyl(out, px, pz, 0.22, 2.2, WOOD_DARK, bottom=-0.6)
    # Tablones del muelle.
    n = 22
    for i in range(n):
        px = x0 + (x1 - x0) * (i + 0.5) / n
        _box(out, px, 0.42, z, abs(x1 - x0) / n - 0.12, 0.18, 3.8,
             WOOD_LIGHT if i % 2 == 0 else WOOD)
    # Barandillas.
    for pz in (z - 1.85, z + 1.85):
        _box(out, (x0 + x1) / 2.0, 1.12, pz, abs(x1 - x0), 0.10, 0.10, WOOD)
        for i in range(9):
            px = x0 + (x1 - x0) * i / 8.0
            _cyl(out, px, pz, 0.08, 1.0, WOOD, bottom=0.5)
    # Caseta del muelle (entrable).
    hx, hz = -170.0, 15.0
    _room(out, hx, hz, 7.5, 7.0, 3.0, WHITE, door_face="east",
          door_w=2.4, door_h=2.4, t=0.30, floor_color=WOOD_LIGHT)
    _door_trim(out, hx, hz, 7.5, 7.0, "east", door_w=2.4, door_h=2.4)
    _hip_roof(out, hx, hz, 7.0, 6.4, BASE + 3.0, ROOF_BLUE, layers=2,
              overhang=1.2)
    _box(out, hx - 1.2, BASE + 0.85, hz, 3.6, 0.20, 1.2, WOOD_DARK)
    _box(out, hx + 2.6, BASE + 1.1, hz - 2.2, 0.8, 1.6, 0.8, "4B4D4E")
    _light(out, hx, BASE + 2.6, hz, "FFE3B0", rng=7, intensity=0.9)
    _text(out, hx, BASE + 2.5, hz + 3.62, "DOCK", "F6F2E7",
          yaw=180, scale=(1.0, 1.0, 1.0))

    # Yate blanco con franja azul.
    yx, yz = -160.0, 31.0
    _box(out, yx, 0.55, yz, 21.0, 1.1, 5.4, PAINT_WHITE)
    _box(out, yx, 0.35, yz, 18.0, 0.5, 4.4, "E6E2D6")
    _box(out, yx, 1.12, yz, 20.2, 0.22, 5.5, PAINT_BLUE)
    _box(out, yx - 1.0, 1.9, yz, 9.0, 1.5, 4.2, PAINT_WHITE)
    _box(out, yx - 1.0, 2.68, yz, 9.6, 0.22, 4.5, PAINT_BLUE)
    for wx in (-4.0, -1.0, 2.0):
        _window(out, yx - 1.0 + wx, 2.0, yz + 2.12, 1.6, 0.8,
                color=GLASS, face="south")
    _cyl(out, yx - 1.0, yz, 0.10, 3.8, "D8D8D8", bottom=2.8)
    _box(out, yx - 1.0, 6.4, yz, 2.2, 0.10, 0.10, "D8D8D8")
    _sphere(out, yx - 1.0, 6.5, yz, 0.22, "E8E8E8")

    # Velero.
    sx, sz = -146.0, -48.0
    _box(out, sx, 0.48, sz, 9.0, 0.8, 2.6, PAINT_WHITE)
    _box(out, sx, 0.92, sz, 7.6, 0.26, 2.2, WOOD_LIGHT)
    _cyl(out, sx - 0.5, sz, 0.10, 9.5, "D8D8D8")
    _box_rot(out, sx - 0.6, 5.6, sz, 0.12, 7.2, 3.2, None,
             tex="fabric 1", rot=(0, 0, 6))
    _box(out, sx, 8.7, sz, 0.10, 0.10, 3.4, "D8D8D8")


# ---------------------------------------------------------------------------
# Helipuerto, tenis y reloj de sol
# ---------------------------------------------------------------------------


def _helicopter(out, cx: float, cz: float) -> None:
    """Helicóptero ligero hecho con primitivas, aparcado en el helipuerto."""
    y = BASE + 0.15
    # Patines.
    for sz in (-1.15, 1.15):
        _box(out, cx, y + 0.28, cz + sz, 5.2, 0.16, 0.18, "3A3C3D")
        for px in (-1.7, 1.7):
            _box(out, cx + px, y + 0.48, cz + sz, 0.12, 0.42, 0.12,
                 "4B4D4E")
    # Fuselaje, morro y cabina.
    _box(out, cx, y + 1.25, cz, 5.0, 1.6, 2.1, PAINT_WHITE)
    _box(out, cx - 0.6, y + 2.05, cz, 3.8, 0.28, 1.9, PAINT_BLUE)
    _box(out, cx + 2.45, y + 1.15, cz, 1.4, 1.15, 1.9, PAINT_WHITE)
    _box(out, cx + 2.55, y + 1.45, cz, 1.0, 0.85, 1.7, GLASS)
    _box(out, cx - 2.2, y + 1.15, cz, 0.8, 1.2, 1.9, PAINT_WHITE)
    # Cola.
    _box(out, cx - 4.4, y + 1.35, cz, 4.2, 0.42, 0.45, PAINT_WHITE)
    _box(out, cx - 6.55, y + 1.75, cz, 0.55, 1.5, 0.35, PAINT_BLUE)
    _box(out, cx - 6.5, y + 2.05, cz, 0.12, 1.3, 0.10, "D8D8D8")
    # Rotor principal.
    _cyl(out, cx, cz, 0.14, 0.7, "4B4D4E", bottom=y + 2.15)
    _box(out, cx, y + 2.75, cz, 8.4, 0.10, 0.28, "2F3234")
    _box(out, cx, y + 2.75, cz, 0.28, 0.10, 8.4, "2F3234")
    _sphere(out, cx, y + 2.85, cz, 0.22, "4B4D4E")
    # Detalles de color.
    _box(out, cx, y + 0.62, cz, 4.6, 0.18, 2.18, PAINT_BLUE)
    _box(out, cx + 2.0, y + 0.95, cz + 1.06, 1.2, 0.5, 0.06, "E8E8E2")


def _helipad(out, cx=72.0, cz=8.0) -> None:
    _disc(out, cx, cz, 10.0, 0.10, BASE + 0.005, CONCRETE)
    _disc(out, cx, cz, 9.0, 0.03, BASE + 0.105, ASPHALT)
    _disc(out, cx, cz, 8.3, 0.02, BASE + 0.13, CONCRETE)
    # Anillo blanco.
    for i in range(28):
        ang = math.radians(i * 360 / 28)
        _box(out, cx + math.cos(ang) * 8.9, BASE + 0.145,
             cz + math.sin(ang) * 8.9, 0.5, 0.02, 1.3, "E9E9E2",
             yaw=-math.degrees(ang) + 90)
    # H.
    _box(out, cx - 2.0, BASE + 0.15, cz, 1.0, 0.02, 6.2, "F2F2EC")
    _box(out, cx + 2.0, BASE + 0.15, cz, 1.0, 0.02, 6.2, "F2F2EC")
    _box(out, cx, BASE + 0.15, cz, 3.2, 0.02, 1.0, "F2F2EC")
    # Mangas de viento.
    _cyl(out, cx + 11.5, cz - 8.0, 0.10, 5.0, "D8D8D8")
    _box(out, cx + 12.6, BASE + 4.6, cz - 8.0, 2.0, 0.6, 0.6, "E86A3A")
    # Dos casetas de tejado azul junto al helipuerto (entrables).
    for bx, bz in ((84.0, -4.0), (84.0, 19.0)):
        _room(out, bx, bz, 5.0, 4.6, 2.8, WHITE, door_face="west",
              door_w=2.2, door_h=2.2, t=0.25, floor_color=CONCRETE)
        _door_trim(out, bx, bz, 5.0, 4.6, "west", door_w=2.2, door_h=2.2)
        _hip_roof(out, bx, bz, 4.6, 4.2, BASE + 2.8, ROOF_BLUE,
                  layers=2, overhang=0.9)
        _box(out, bx + 1.2, BASE + 0.45, bz - 1.2, 1.2, 0.8, 1.2,
             "4B4D4E")
        _light(out, bx, BASE + 2.45, bz, "E8F0F4", rng=6, intensity=0.9)

    # Helicóptero aparcado en la plataforma.
    _helicopter(out, cx, cz + 0.5)


def _tennis(out, cx=38.0, cz=32.0) -> None:
    _box(out, cx, BASE + 0.06, cz, 26.0, 0.12, 13.0, CONCRETE)
    _box(out, cx, BASE + 0.13, cz, 24.0, 0.04, 11.0, COURT_GREEN)
    _box(out, cx, BASE + 0.155, cz, 21.0, 0.02, 8.5, COURT_BLUE)
    # Líneas blancas.
    for lz in (-4.0, 4.0):
        _box(out, cx, BASE + 0.17, cz + lz, 21.0, 0.015, 0.12, "F0F0E8")
    for lx in (-10.5, 10.5):
        _box(out, cx + lx, BASE + 0.17, cz, 0.12, 0.015, 8.0, "F0F0E8")
    _box(out, cx, BASE + 0.17, cz, 21.0, 0.015, 0.10, "F0F0E8")
    _box(out, cx, BASE + 0.17, cz, 0.10, 0.015, 8.0, "F0F0E8")
    # Red.
    for nz in (-4.5, 4.5):
        _cyl(out, cx, cz + nz, 0.09, 2.7, "D8D8D8")
    _box(out, cx, BASE + 2.55, cz, 0.08, 0.55, 9.0, "EDEDED")
    # Postes de la valla.
    for i in range(9):
        px = cx - 12.0 + i * 3.0
        for pz in (cz - 6.6, cz + 6.6):
            _cyl(out, px, pz, 0.08, 2.2, "C8C8C0")


def _sundial(out, cx=0.0, cz=-12.0) -> None:
    _disc(out, cx, cz, 7.5, 0.10, BASE + 0.005, STONE_GRAY)
    _disc(out, cx, cz, 6.8, 0.05, BASE + 0.105, "D7D0BC")
    # Marcas horarias.
    for i in range(12):
        ang = math.radians(i * 30)
        _box(out, cx + math.cos(ang) * 5.4, BASE + 0.15,
             cz + math.sin(ang) * 5.4, 0.35, 0.02, 1.2, "8C8574",
             yaw=-math.degrees(ang) + 90)
    # Gnomon inclinado.
    _box_rot(out, cx, BASE + 1.9, cz, 0.45, 4.2, 0.45, GOLD,
             rot=(0, 0, 24))
    _sphere(out, cx + 0.78, BASE + 3.85, cz, 0.35, GOLD)
    # Bancos de piedra alrededor.
    for i in range(4):
        ang = math.radians(45 + i * 90)
        bx = cx + math.cos(ang) * 9.5
        bz = cz + math.sin(ang) * 9.5
        _box(out, bx, BASE + 0.42, bz, 3.2, 0.25, 0.8, STONE,
             yaw=-math.degrees(ang) + 90)
        for dx in (-1.2, 1.2):
            _cyl(out, bx + dx, bz, 0.16, 0.42, STONE_DARK)


# ---------------------------------------------------------------------------
# Playa sur y oeste
# ---------------------------------------------------------------------------


def _playground(out, cx=8.0, cz=54.0) -> None:
    """Zona infantil junto al camino de la playa: arenero, columpios, tobogán."""
    # Arenero con borde de madera.
    _box(out, cx - 2.0, BASE + 0.03, cz + 6.0, 8.0, 0.06, 5.0, SAND_LIGHT)
    for dx in (-6.0, 2.0):
        _box(out, cx + dx, BASE + 0.22, cz + 6.0, 0.35, 0.44, 5.4, WOOD)
    for dz in (-2.5, 2.5):
        _box(out, cx - 2.0, BASE + 0.22, cz + 6.0 + dz, 8.4, 0.44, 0.35,
             WOOD)
    # Castillo de arena y cubo.
    _box(out, cx - 2.5, BASE + 0.35, cz + 5.6, 1.6, 0.60, 1.6, SAND)
    _box(out, cx - 2.5, BASE + 0.72, cz + 5.6, 0.9, 0.30, 0.9, SAND_WET)
    _box(out, cx + 0.2, BASE + 0.26, cz + 6.5, 0.7, 0.36, 0.7, "E05A3A")
    # Columpios: dos postes y travesaño.
    sx, sz = cx + 4.5, cz - 2.0
    for px in (sx - 2.6, sx + 2.6):
        for pz in (sz - 1.4, sz + 1.4):
            _cyl(out, px, pz, 0.10, 3.1, METAL_GRAY,
                 bottom=BASE)
    _box(out, sx, BASE + 3.05, sz, 6.0, 0.16, 0.16, METAL_GRAY)
    for ox in (-1.3, 1.3):
        for cz2 in (sz - 0.55, sz + 0.55):
            _box(out, sx + ox + cz2 * 0.0, BASE + 2.25, cz2,
                 0.05, 1.55, 0.05, "8A8F92")
        _box(out, sx + ox, BASE + 1.45, sz, 0.75, 0.10, 0.55, "C0442E")
    # Tobogán: torre, escalera y rampa.
    tx, tz = cx - 4.0, cz - 3.0
    for px in (tx - 1.0, tx + 1.0):
        for pz in (tz - 1.0, tz + 1.0):
            _cyl(out, px, pz, 0.09, 2.5, WOOD_DARK, bottom=BASE)
    _box(out, tx, BASE + 2.35, tz, 2.5, 0.16, 2.5, WOOD)
    for i in range(5):
        _box(out, tx - 1.7, BASE + 0.30 + i * 0.42, tz + 0.9,
             0.75, 0.10, 0.5, WOOD_LIGHT)
    _box_rot(out, tx + 1.8, BASE + 1.25, tz + 0.2, 4.4, 0.14, 1.1,
             "E0A23A", rot=(0, 0, -30))
    _box(out, tx + 1.8, BASE + 0.55, tz + 0.2, 4.4, 0.08, 0.10,
         "C9862A", yaw=0)
    # Balancín.
    bx = cx + 0.5
    _cyl(out, bx, cz + 1.2, 0.16, 0.55, METAL_GRAY, bottom=BASE)
    _box_rot(out, bx, BASE + 0.72, cz + 1.2, 4.6, 0.16, 0.5,
             "3C7A4A", rot=(0, 0, 8))
    for ox in (-2.0, 2.0):
        _box(out, bx + ox, BASE + 0.56, cz + 1.2, 0.5, 0.08, 0.5,
             WOOD_DARK)
    # Banco para adultos.
    _box(out, cx + 5.5, BASE + 0.48, cz + 4.5, 3.0, 0.18, 0.8, WOOD)
    _box(out, cx + 5.5, BASE + 0.78, cz + 4.85, 3.0, 0.55, 0.12, WOOD)
    for dx in (-1.2, 1.2):
        _cyl(out, cx + 5.5 + dx, cz + 4.5, 0.09, 0.48, METAL_GRAY,
             bottom=BASE)
    _light(out, cx + 6.0, BASE + 3.2, cz + 2.0, "FFE3B0", rng=10,
           intensity=0.9)


def _figures(out) -> None:
    """Figuras humanas: Epstein en el templo y niños jugando."""
    # Epstein en la terraza del templo.
    _person(out, TEMPLE_CX + 6.0, TEMPLE_CZ + 2.5, BASE + TEMPLE_LIFT + 0.06,
            skin="D8A87C", shirt="2B3550", pants="2B3550",
            yaw=185.0, scale=1.02, hair="C9C4BA")
    # Epstein junto a la piscina.
    _person(out, 14.0, -47.0, BASE, skin="D8A87C", shirt="2B3550",
            pants="1E2738", yaw=210.0, scale=1.0, hair="C9C4BA")
    # Niños en el parque.
    for x, z, shirt, pants, yaw in (
        (6.0, 57.0, "F2B233", "3F6FB5", 210.0),
        (8.5, 58.0, "4FA36A", "C75B4A", 150.0),
        (13.0, 52.0, "E06A8A", "2F5FA6", 90.0),
        (4.5, 60.0, "6FA8DC", "E0B23A", 20.0),
    ):
        _child(out, x, z, BASE, shirt=shirt, pants=pants, yaw=yaw)
    # Niños en la playa, junto al castillo de arena.
    _child(out, 30.0, 76.0, BASE, shirt="F2B233", pants="3C7A4A",
           yaw=200.0)
    _child(out, 27.5, 78.0, BASE, shirt="E07A5F", pants="2F5FA6",
           yaw=120.0)


def _beach(out) -> None:
    # Cabañas azules de playa (entrables, con luz interior).
    for bx, bz in ((18.0, 80.0), (40.0, 82.0)):
        _room(out, bx, bz, 4.6, 4.0, 2.5, WHITE, door_face="north",
              door_w=2.0, door_h=2.1, t=0.24, floor_color=WOOD_LIGHT)
        _door_trim(out, bx, bz, 4.6, 4.0, "north", door_w=2.0, door_h=2.1)
        _hip_roof(out, bx, bz, 4.2, 3.6, BASE + 2.5, ROOF_BLUE,
                  layers=2, overhang=0.8)
        _box(out, bx, BASE + 0.45, bz + 1.0, 1.8, 0.42, 1.8, WHITE)
        _light(out, bx, BASE + 2.2, bz, "FFE3B0", rng=5, intensity=0.8)
        # Tumbonas.
        for dx in (-1.8, 0.0, 1.8):
            _box(out, bx + dx, BASE + 0.3, bz + 3.0, 0.9, 0.16, 2.2,
                 WOOD_LIGHT)
            _box(out, bx + dx, BASE + 0.44, bz + 3.8, 0.9, 0.5, 0.16, WOOD)
    # Sombrillas de paja.
    for ux, uz in ((8.0, 78.0), (28.0, 84.0), (48.0, 76.0), (-2.0, 86.0)):
        _cyl(out, ux, uz, 0.10, 3.4, WOOD)
        _box(out, ux, BASE + 3.3, uz, 5.0, 0.35, 5.0, "D9BE8A")
        _box(out, ux, BASE + 3.52, uz, 3.6, 0.22, 3.6, "C7A974")
    # Kayaks.
    for kx, kz, yaw in ((-4.0, 92.0, 20), (62.0, 70.0, -35)):
        _box(out, kx, BASE + 0.22, kz, 5.0, 0.28, 1.0, "E06A3C", yaw=yaw)
        _box(out, kx, BASE + 0.30, kz, 3.0, 0.18, 0.7, "C4552E", yaw=yaw)
    # Pasarela de madera hacia la arena.
    for i in range(8):
        _box(out, 26.0, BASE + 0.08, 68.0 + i * 1.4, 2.6, 0.10, 1.4,
             WOOD_LIGHT if i % 2 == 0 else WOOD)
    # Cartel de la playa.
    _cyl(out, 12.0, 70.0, 0.08, 3.2, WOOD_DARK)
    _text(out, 12.0, BASE + 2.9, 70.0, "PINK BEACH", "F2D8C8", yaw=180,
          scale=(1.8, 1.8, 1.8))


# ---------------------------------------------------------------------------
# Vegetación y mobiliario
# ---------------------------------------------------------------------------


def _palm(out, x, z, height=12.0, base=BASE, trunk=PALM_TRUNK) -> None:
    # Tronco ligeramente curvado con textura de corteza.
    _cyl(out, x, z, 0.34, height, None, bottom=base, tex="Log_A", tile=3.0)
    _cyl(out, x, z, 0.44, 0.9, None, bottom=base + height - 0.9,
         tex="Log_A", tile=2.0)
    top = base + height
    # Dos coronas de frondas redondeadas (elipsoides), no tablones.
    for ring, count, length, lift, droop in (
        (0, 9, 5.4, 0.30, -20.0), (1, 7, 4.1, 0.78, -32.0),
    ):
        for i in range(count):
            ang = i * (360.0 / count) + 9.0 + ring * 17.0
            rad = math.radians(ang)
            dist = 2.55 + ring * 0.55
            fx = x + math.cos(rad) * dist
            fz = z + math.sin(rad) * dist
            leaf = PALM_LEAF if (i + ring) % 2 == 0 else PALM_LEAF2
            _ellipsoid(out, fx, top + lift, fz, length, 0.52, 1.35, leaf,
                       rot=(0, -ang, droop))
    _sphere(out, x, top + 0.75, z, 0.80, PALM_LEAF)
    for i in range(3):
        ang = math.radians(i * 120.0)
        _sphere(out, x + math.cos(ang) * 0.75, top - 0.25,
                z + math.sin(ang) * 0.75, 0.22, "6B4A2E")


def _tree(out, x, z, height=7.0, radius=3.1, color=TREE,
          base=BASE) -> None:
    _cyl(out, x, z, 0.48, height * 0.58, None, bottom=base,
         tex="Log_A", tile=2.5)
    cy = base + height * 0.58
    # Copas de esferas solapadas con texturas de vegetación distintas.
    _sphere(out, x, cy + radius * 0.55, z, radius, color)
    _sphere(out, x + radius * 0.52, cy + radius * 1.05, z - radius * 0.22,
            radius * 0.78, HEDGE_LIGHT)
    _sphere(out, x - radius * 0.55, cy + radius * 0.92, z + radius * 0.28,
            radius * 0.74, BUSH)
    _sphere(out, x + radius * 0.08, cy + radius * 1.50, z + radius * 0.10,
            radius * 0.62, HEDGE)
    _sphere(out, x - radius * 0.20, cy + radius * 0.25, z - radius * 0.55,
            radius * 0.58, PALM_LEAF2)


def _bush(out, x, z, scale=1.0, color=BUSH, base=BASE) -> None:
    _ellipsoid(out, x, base + 0.40 * scale, z, 1.5 * scale, 0.85 * scale,
               1.25 * scale, color)
    _sphere(out, x + 0.5 * scale, base + 0.28 * scale, z + 0.2 * scale,
            0.5 * scale, HEDGE_LIGHT)
    _sphere(out, x - 0.45 * scale, base + 0.30 * scale, z - 0.2 * scale,
            0.45 * scale, BUSH)


def _shade(color: str, factor: float) -> str:
    color = color.lstrip("#")
    r = int(color[0:2], 16)
    g = int(color[2:4], 16)
    b = int(color[4:6], 16)
    r = max(0, min(255, int(r * factor)))
    g = max(0, min(255, int(g * factor)))
    b = max(0, min(255, int(b * factor)))
    return f"{r:02X}{g:02X}{b:02X}"


def _lamp(out, x, z, color="FFE0A0") -> None:
    _cyl(out, x, z, 0.12, 4.4, "2F2F2F")
    _box(out, x, BASE + 4.55, z, 0.7, 0.45, 0.7, "3A3A3A")
    _light(out, x, BASE + 4.5, z, color, rng=15.0, intensity=1.0)


def _vegetation(out) -> None:
    palms = [
        # Templo y su terraza.
        (-108, 42, 12.5), (-101, 40, 10.5), (-83, 40, 11.5), (-74, 44, 12.0),
        (-109, 54, 11.0), (-72, 54, 12.5), (-109, 71, 12.0), (-73, 70, 11.0),
        (-100, 82, 10.0), (-82, 83, 11.5), (-92, 87, 9.5), (-112, 66, 10.5),
        # Camino principal.
        (-70, 36, 11.0), (-58, 37, 9.5), (-46, 30, 12.0), (-34, 28, 10.0),
        (-22, 22, 11.5), (-8, 10, 9.0), (-22, -4, 12.0), (-8, -18, 10.5),
        (-24, -28, 9.5), (-4, -34, 11.0), (-26, -42, 10.0),
        # Residencia y piscina.
        (-34, -66, 12.0), (-31, -50, 8.5), (2, -70, 12.5), (36, -70, 11.0),
        (41, -58, 9.5), (39, -44, 10.5), (8, -43, 8.0), (-2, -46, 7.5),
        # Helipuerto, tenis y este.
        (60, 5, 10.0), (86, 12, 9.0), (92, 2, 11.0), (58, 36, 10.5),
        (52, 44, 12.0), (72, 46, 9.5), (96, 34, 10.0), (58, 58, 11.0),
        # Playa sur y oeste.
        (2, 74, 12.0), (10, 84, 10.5), (22, 91, 9.0), (34, 90, 11.5),
        (46, 84, 12.0), (54, 74, 9.5), (62, 66, 10.0), (-4, 64, 9.0),
        (-68, 84, 10.5), (-78, 78, 9.0), (-120, 52, 10.0), (-128, 38, 8.5),
        # Interior.
        (-62, 2, 12.0), (-74, 16, 10.0), (-48, 54, 11.0), (4, 32, 10.5),
        (22, 54, 9.5), (18, -6, 12.0), (44, -6, 11.0), (-44, -52, 9.0),
        (66, -38, 10.5), (30, -14, 8.0), (-66, -24, 9.5), (48, 8, 8.5),
    ]
    for x, z, h in palms:
        _palm(out, x, z, h)

    # Árboles frondosos del interior.
    trees = [
        (-46, 10, 7.5, 3.4), (-62, 22, 8.0, 3.8), (-52, 58, 7.0, 3.2),
        (-20, 46, 8.5, 4.0), (0, 50, 6.5, 3.0), (18, 44, 7.0, 3.2),
        (48, 20, 8.0, 3.6), (60, -22, 7.5, 3.4), (34, -44, 8.5, 4.0),
        (-38, -52, 7.0, 3.1), (-64, -42, 8.0, 3.6), (-82, -6, 7.5, 3.4),
        (-30, 4, 6.5, 3.0), (12, 6, 6.8, 3.1), (82, 32, 6.5, 3.0),
        (-120, 68, 6.0, 2.8), (-100, 90, 5.5, 2.6), (24, 96, 5.0, 2.4),
    ]
    for x, z, h, r in trees:
        _tree(out, x, z, h, r)

    # Arbustos y setos bajos.
    bushes = [
        (-30, -45), (-24, -49), (-18, -49), (-12, -49), (-6, -49),
        (2, -49), (8, -45), (14, -45), (-36, -42), (36, -42),
        (-60, 32), (-52, 36), (-40, 34), (-32, 31), (-14, 26),
        (0, 26), (12, 28), (24, 32), (48, 28), (56, 20),
        (-76, 42), (-68, 44), (-116, 44), (-118, 58), (-104, 78),
        (-84, 88), (-58, 76), (-46, 70), (4, 66), (22, 70),
        (44, 68), (60, 60), (70, 52), (86, 26), (92, 16),
        (-42, -62), (-38, -70), (0, -80), (40, -80), (46, -68),
        (-70, -58), (-60, -50), (-78, -20), (-70, 4), (-86, 12),
        (20, 10), (34, 14), (52, 40), (64, 30), (78, 20),
    ]
    for i, (x, z) in enumerate(bushes):
        _bush(out, x, z, 0.8 + (i % 3) * 0.18,
              BUSH if i % 2 == 0 else HEDGE_LIGHT)

    # Matas de hierba y helechos sueltos para que el césped no sea uniforme.
    tufts = [
        (-70, 12), (-64, 0), (-74, 20), (-60, 8), (-55, -2),
        (52, -28), (64, -18), (50, -14), (68, -26), (60, -32),
        (-44, 58), (-32, 50), (-46, 48), (-28, 60), (-40, 64),
        (80, 52), (90, 44), (82, 38), (76, 56), (92, 52),
        (-104, 12), (-94, 4), (-106, -2), (-96, 16), (-110, 8),
        (-20, 30), (-10, 26), (0, 32), (8, 28), (18, 34),
        (-58, 18), (-48, 38), (-42, 38), (-36, 10), (-26, 6),
        (30, -8), (40, -2), (46, 8), (36, 12), (24, 4),
        (-80, 46), (-72, 50), (-86, 54), (-78, 38), (-66, 44),
        (10, -38), (18, -34), (26, -30), (34, -26), (8, -50),
    ]
    for i, (x, z) in enumerate(tufts):
        sc = 0.85 + 0.25 * (i % 3)
        color = FERN_TUFT if i % 4 == 0 else GRASS_TUFT
        _ellipsoid(out, x, BASE + 0.30 * sc, z,
                   1.5 * sc, 0.65 * sc, 1.2 * sc, color,
                   rot=(0, (i * 47) % 180, 0))

    # Palmeras en la isla vecina (silueta).
    for x, z in ((181, -129), (195, -141), (211, -127), (169, -145),
                 (223, -149), (191, -157), (205, -113)):
        _palm(out, x, z, 7.0 + (x % 3), base=0.3)


# ---------------------------------------------------------------------------
# Isla vecina (Great St. James)
# ---------------------------------------------------------------------------


def _neighbour_island(out) -> None:
    cx, cz = 200.0, -140.0
    for dx, dz, r in ((0, 0, 62), (-34, 10, 34), (30, -12, 38),
                     (10, 26, 26), (-18, -26, 28)):
        _disc(out, cx + dx, cz + dz, r + 8, 0.05, 0.005, OCEAN_LAGOON)
        _disc(out, cx + dx, cz + dz, r + 1, 0.05, 0.06, SAND)
        _disc(out, cx + dx, cz + dz, r - 7, 0.05, 0.10, GRASS_DARK)
    # Colinas boscosas: base de terreno y copas de árboles redondeadas.
    for dx, dz, r, h in ((-20, 6, 18, 9), (14, -4, 22, 12), (38, 8, 14, 7),
                         (-2, 24, 12, 6), (-44, -2, 12, 5)):
        _dome(out, cx + dx, cz + dz, r, h, GRASS_DARK)
        for k in range(4):
            ang = math.radians(k * 91.0 + dx)
            tx = cx + dx + math.cos(ang) * r * 0.45
            tz = cz + dz + math.sin(ang) * r * 0.45
            _sphere(out, tx, 0.2 + h + 2.0, tz, r * 0.24,
                    TREE if k % 2 == 0 else HEDGE)
    # Casas diminutas y un muelle lejano.
    for dx, dz in ((-6, 34), (18, 34), (48, 18)):
        _box(out, cx + dx, 1.2, cz + dz, 5, 2.4, 4, "D9D2C2")
        _box(out, cx + dx, 2.6, cz + dz, 5.5, 0.4, 4.5, ROOF_BLUE_DARK)


# ---------------------------------------------------------------------------
# Detalles: tumbonas, luces, carteles, objetos de juego
# ---------------------------------------------------------------------------


def _details(out) -> None:
    # Farolas del camino principal y del muelle.
    for x, z in ((-112, 34), (-101, 32), (-70, 30), (-50, 27), (-30, 20),
                 (-18, 6), (-16, -12), (-17, -30), (2, 18), (20, 21),
                 (52, 20), (68, 10), (-110, -10), (-82, -28), (-54, -40),
                 (12, 56), (26, 72), (-120, 44)):
        _lamp(out, x, z)
    for x, z in ((10, 76), (44, 78), (34, 88)):
        _lamp(out, x, z, "FFD9A0")

    # Cartel de bienvenida en el muelle.
    for px in (-139.0, -133.0):
        _cyl(out, px, 8.5, 0.12, 4.4, WOOD_DARK)
    _box(out, -136.0, BASE + 4.0, 8.5, 7.4, 1.8, 0.20, WOOD)
    _text(out, -136.0, BASE + 3.9, 8.62, "LITTLE ST. JAMES", "F6F2E7",
          yaw=180, scale=(1.5, 1.5, 1.5))

    # Cartel del templo.
    _cyl(out, -113.0, 45.0, 0.10, 3.0, WOOD_DARK)
    _text(out, -113.0, BASE + 2.8, 45.0, "TEMPLE", "F6F2E7", yaw=180,
          scale=(1.5, 1.5, 1.5))

    # Custards repartidos (coleccionables).
    for x, z in ((-130, 20), (-90, 42), (-46, 26), (-14, -2), (-15, -44),
                 (20, -52), (44, 32), (72, 8), (28, 80), (-60, 76)):
        out.append(S.MapObject("custard", [x, BASE + 0.4, z],
                               [0, 0, 0], [1, 1, 1], {}))

    # Tienda del muelle.
    out.append(S.MapObject("shop", [-121.0, BASE + 0.2, 9.0],
                           [0, 180, 0], [1, 1, 1], {}))

    # Spawns: llegada en el muelle y terraza del templo.
    out.append(S.make_spawn("spawn_a", -129.0, 21.0, y=BASE, yaw=75))
    out.append(S.make_spawn("spawn_b", -90.0, 40.0, y=BASE, yaw=180))

    # Boyas de amarre junto al muelle.
    for bx, bz in ((-150.0, 8.0), (-156.0, 22.0), (-144.0, 40.0)):
        _sphere(out, bx, 0.18, bz, 0.42, "E8552E")
        _cyl(out, bx, bz, 0.32, 0.22, "D8D8D8", bottom=-0.05)


# ---------------------------------------------------------------------------
# Constructor principal
# ---------------------------------------------------------------------------


def _easter_eggs(out) -> None:
    """Detalles ocultos y guiños repartidos por la isla."""
    # Botella con mensaje en la arena.
    bx, bz = 54.0, 63.0
    _box(out, bx, BASE + 0.22, bz, 1.30, 0.34, 0.34, "4E7F5A",
         yaw=24)
    _box(out, bx + 0.80, BASE + 0.22, bz + 0.36, 0.35, 0.22, 0.22,
         "6FA36A", yaw=24)
    _box(out, bx - 0.25, BASE + 0.40, bz - 0.12, 0.80, 0.05, 0.16,
         "F2E8CE", yaw=24)
    # Sandalia perdida.
    _box(out, bx + 4.0, BASE + 0.12, bz + 2.0, 0.70, 0.10, 0.26,
         "E05A3A", yaw=-20)
    _box(out, bx + 4.1, BASE + 0.20, bz + 2.0, 0.55, 0.08, 0.18,
         "C44A2E", yaw=-20)
    # Pato de goma en la piscina.
    dx, dz = 26.0, -52.0
    _sphere(out, dx, BASE + 0.30, dz, 0.30, "F2C230")
    _sphere(out, dx + 0.20, BASE + 0.52, dz, 0.20, "F2C230")
    _box(out, dx + 0.40, BASE + 0.50, dz, 0.22, 0.09, 0.14, "E07A2E")
    _sphere(out, dx + 0.22, BASE + 0.56, dz + 0.10, 0.035, "101010")
    # Custard escondido tras el seto del templo.
    out.append(S.MapObject("custard", [-118.0, BASE + 0.45, 72.0],
                           [0, 0, 0], [1, 1, 1], {}))
    # Mensaje grabado en una roca de la playa oeste.
    _box(out, -46.0, BASE + 0.20, 90.0, 1.6, 0.35, 1.1, STONE,
         yaw=15)
    _text(out, -46.0, BASE + 0.55, 90.4, "SS", "B13A2C", yaw=180,
          scale=(0.7, 0.7, 0.7))


def build_epstein_island(spec: dict | None = None) -> list:
    """Construye la isla completa y devuelve la lista de MapObject."""
    spec = spec or {}
    center = spec.get("center", (0.0, 0.0))
    try:
        ox = float(center[0])
        oz = float(center[1])
    except (TypeError, ValueError, IndexError):
        ox = oz = 0.0

    out: list = []
    _terrain(out)
    _hills(out)
    _paths(out)
    _hedges(out)
    _temple(out)
    _residences(out)
    _playground(out)
    _figures(out)
    _dock(out)
    _helipad(out)
    _tennis(out)
    _beach(out)
    _vegetation(out)
    _neighbour_island(out)
    _details(out)
    _easter_eggs(out)

    if ox or oz:
        for obj in out:
            obj.pos[0] += ox
            obj.pos[2] += oz
    return out
