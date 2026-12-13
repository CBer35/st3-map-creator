#!/usr/bin/env python3
"""Generador del mapa libre 'Grove Street' (homenaje a GTA San Andreas).

Distribución basada en GTA Wiki y en las capturas del juego:

  - Grove Street es un cul-de-sac de Ganton; el bulbo queda al este y la
    entrada/overpass de ferrocarril al oeste.
  - Lado norte, de oeste a este: Ryder -> Johnson (CJ) -> cancha -> Sweet.
  - OG Loc está al otro lado de la calle, enfrente de la casa de CJ.
  - Coches: Picador marrón de Ryder, Greenwood claro de Sweet, BMX de OG Loc.

Las casas se construyen a escala grande y con los rasgos característicos de
cada una: la casa de CJ es de dos plantas con porche y balcón de madera y
garaje lateral; la de Ryder es un bungalow crema con porche de dos arcos y
tejado de teja; la de Sweet es marrón, con garaje verde y porche de arcos.

Se usan solo primitivas (block/cylinder/sphere) para no depender de props
inciertos del catálogo.
"""

from __future__ import annotations

import math

import st3map as S

# ---------------------------------------------------------------------------
# Paleta
# ---------------------------------------------------------------------------

ASPHALT = "3A3B3D"
ASPHALT_LIGHT = "4A4B4E"
LINE_YELLOW = "D9B93C"
LINE_WHITE = "E4E2D8"
SIDEWALK = "B7B3A8"
CURB = "D6D2C6"
LAWN = "5A7F3C"
LAWN_LIGHT = "648C44"
LAWN_DRY = "7C8A4C"
DIRT = "8A6A48"
CONCRETE = "8E8B82"
CONCRETE_DARK = "6F6C64"
CONCRETE_LIGHT = "B7B2A6"
BRICK = "8A5542"
ROOF_DARK = "47403A"
ROOF_GRAY = "4E4E54"
ROOF_RED = "8A4638"
ROOF_TILE = "8A4A33"
WINDOW = "24313D"
WINDOW_LIT = "C9D9D2"
DOOR = "5E4128"
DOOR_WHITE = "DCD7C9"
FENCE_WOOD = "9C8767"
CHAIN = "9BA0A0"
PALM_TRUNK = "8B6B4A"
PALM_LEAF = "3D7A34"
PALM_LEAF2 = "4F9142"
CAR_GREEN = "2B5A33"
CAR_BROWN = "7A4A32"
CAR_RED = "8E2E2E"
CAR_BLUE = "36558C"
CAR_TIRE = "1E1E1E"
BALL = "D97A2B"
GREEN_SIGN = "1E5A34"
GREEN_TEXT = "C8F0A0"
GRAFFITI = "4FA83C"

# Rasgos concretos de cada casa real de Grove Street.
JOHNSON_WALL = "A8865E"
JOHNSON_LOWER = "6B5138"
JOHNSON_TRIM = "E8E2D2"
JOHNSON_WOOD = "6B5138"
WOOD_DECK = "7A5C3E"
JOHNSON_ROOF = "4A4038"
RYDER_WALL = "DCCFAE"
RYDER_TRIM = "F0E8D6"
RYDER_ROOF = "8A4A33"
SWEET_WALL = "6B5340"
SWEET_TRIM = "E4DCCB"
SWEET_ROOF = "453930"
OGLOC_WALL = "A9BCC6"
OGLOC_TRIM = "E9E6DC"
OGLOC_ROOF = "55555C"


def _shade(color: str, factor: float) -> str:
    color = color.lstrip("#")
    r = int(color[0:2], 16)
    g = int(color[2:4], 16)
    b = int(color[4:6], 16)
    r = max(0, min(255, int(r * factor)))
    g = max(0, min(255, int(g * factor)))
    b = max(0, min(255, int(b * factor)))
    return f"{r:02X}{g:02X}{b:02X}"


def _box(out, x, y, z, sx, sy, sz, color, rot=(0, 0, 0)) -> None:
    out.append(S.make_box(x, y, z, sx, sy, sz, color, rot=rot))


def _cyl(out, x, z, radius, height, color, *, bottom=0.0, rot=(0, 0, 0)) -> None:
    out.append(S.make_cylinder(x, z, radius, height, color, bottom=bottom, rot=rot))


def _sphere(out, x, y, z, radius, color) -> None:
    out.append(S.make_sphere(x, y, z, radius, color))


def _text(out, x, y, z, value, color, *, yaw=0.0, scale=(2, 2, 2)) -> None:
    out.append(S.make_text(x, y, z, value, color, yaw=yaw, scale=scale))


def _light(out, x, y, z, color, rng=16.0, intensity=1.2) -> None:
    out.append(S.make_light(x, y, z, color, rng=rng, intensity=intensity))


# ---------------------------------------------------------------------------
# Suelo, calles y aceras
# ---------------------------------------------------------------------------


def _add_ground_plate(out, cx, cz, sx, sz, color, y=0.03, h=0.06) -> None:
    _box(out, cx, y + h / 2, cz, sx, h, sz, color)


def _add_road_x(out, x1, x2, z, width, color=ASPHALT, y=0.04, h=0.08) -> None:
    _box(out, (x1 + x2) / 2, y + h / 2, z, abs(x2 - x1), h, width, color)


def _add_road_z(out, z1, z2, x, width, color=ASPHALT, y=0.04, h=0.08) -> None:
    _box(out, x, y + h / 2, (z1 + z2) / 2, width, h, abs(z2 - z1), color)


def _add_sidewalk_x(out, x1, x2, z, width=4.0, color=SIDEWALK) -> None:
    _box(out, (x1 + x2) / 2, 0.075, z, abs(x2 - x1), 0.15, width, color)


def _add_sidewalk_z(out, z1, z2, x, width=4.0, color=SIDEWALK) -> None:
    _box(out, x, 0.075, (z1 + z2) / 2, width, 0.15, abs(z2 - z1), color)


def _add_curb_x(out, x1, x2, z) -> None:
    _box(out, (x1 + x2) / 2, 0.10, z, abs(x2 - x1), 0.20, 0.30, CURB)


def _add_crosswalk(out, x, z, width=20, stripes=9) -> None:
    step = width / stripes
    for i in range(stripes):
        zz = z - width / 2 + (i + 0.5) * step
        _box(out, x, 0.15, zz, 4.0, 0.03, step * 0.55, LINE_WHITE)


def _add_center_dashes(out, x1, x2, z=0.0, spacing=10.0) -> None:
    x = x1
    while x <= x2:
        _box(out, x, 0.15, z, 3.2, 0.03, 0.36, LINE_YELLOW)
        x += spacing


def _add_center_dashes_z(out, z1, z2, x=0.0, spacing=10.0) -> None:
    z = z1
    while z <= z2:
        _box(out, x, 0.15, z, 0.36, 0.03, 3.2, LINE_YELLOW)
        z += spacing


def _add_cul_de_sac(out, cx, cz, radius=26.0, sidewalk=33.0) -> None:
    # Acera circular y asfalto del fondo de saco (en GTA el centro es asfalto).
    _cyl(out, cx, cz, sidewalk, 0.10, SIDEWALK, bottom=0.0)
    _cyl(out, cx, cz, radius, 0.15, ASPHALT, bottom=0.0)
    # Bordillo continuo (segmentos tangenciales solapados).
    segments = max(40, int(math.tau * radius / 2.2))
    seg_len = math.tau * (radius + 0.9) / segments * 1.30
    for i in range(segments):
        ang = (i / segments) * math.tau
        x = cx + math.cos(ang) * (radius + 0.9)
        z = cz + math.sin(ang) * (radius + 0.9)
        # El eje largo del bloque debe quedar tangente al circulo.
        _box(out, x, 0.12, z, seg_len, 0.24, 0.40, CURB,
             rot=(0, -math.degrees(ang) - 90.0, 0))
    # Alcantarilla central.
    _cyl(out, cx, cz, 1.1, 0.02, "2F3033", bottom=0.17)
    _cyl(out, cx, cz, 0.80, 0.02, "3C3D40", bottom=0.19)


# ---------------------------------------------------------------------------
# Detalles de construcción
# ---------------------------------------------------------------------------


def _window(out, x, y, z, w, h, frame="E8E2D2", glass=WINDOW,
            muntins=True, sill=True) -> None:
    """Ventana en una pared que mira a +Z (fachada local)."""
    _box(out, x, y, z + 0.03, w + 0.30, h + 0.30, 0.12, frame)
    _box(out, x, y, z + 0.10, w, h, 0.08, glass)
    if muntins:
        _box(out, x, y, z + 0.15, 0.055, h, 0.035, frame)
        _box(out, x, y, z + 0.15, w, 0.055, 0.035, frame)
    if sill:
        _box(out, x, y - h / 2 - 0.09, z + 0.10, w + 0.48, 0.13, 0.28, frame)


def _window_side(out, x, y, z, w, h, frame="E8E2D2", glass=WINDOW,
                 side=1, muntins=True) -> None:
    """Ventana en una pared lateral (plano YZ). side=+1 mira a +X."""
    xx = x + side * 0.03
    _box(out, xx, y, z, 0.12, h + 0.30, w + 0.30, frame)
    _box(out, xx + side * 0.07, y, z, 0.08, h, w, glass)
    if muntins:
        _box(out, xx + side * 0.12, y, z, 0.035, h, 0.055, frame)
        _box(out, xx + side * 0.12, y, z, 0.035, 0.055, w, frame)


def _door(out, x, z, base_y, w=1.5, h=2.55, color=DOOR,
          frame="E8E2D2", glass=True) -> None:
    _box(out, x, base_y + h / 2, z + 0.04, w + 0.32, h + 0.28, 0.13, frame)
    _box(out, x, base_y + h / 2, z + 0.12, w, h, 0.10, color)
    if glass:
        _box(out, x, base_y + h * 0.70, z + 0.18, w * 0.62, h * 0.26, 0.05, WINDOW)
    _box(out, x + w * 0.33, base_y + h * 0.48, z + 0.20, 0.10, 0.10, 0.09, "D8C05A")


def _steps(out, x, z_edge, width, steps=4, rise=0.15, run=0.48,
           color=SIDEWALK) -> None:
    """Escalera que baja desde el porche hacia +Z."""
    for i in range(steps):
        height = (steps - i) * rise
        _box(out, x, height / 2.0, z_edge + (i + 0.5) * run,
             width, height, run + 0.06, color)
        _box(out, x, height - 0.03, z_edge + (i + 0.5) * run + 0.02,
             width + 0.10, 0.06, run + 0.02, _shade(color, 0.86))


def _railing(out, x1, z1, x2, z2, y, height=1.05,
             color=JOHNSON_TRIM, spacing=1.05) -> None:
    dx, dz = x2 - x1, z2 - z1
    length = math.hypot(dx, dz)
    if length <= 0.01:
        return
    yaw = -math.degrees(math.atan2(dz, dx))
    mx, mz = (x1 + x2) / 2.0, (z1 + z2) / 2.0
    _box(out, mx, y + height, mz, length + 0.15, 0.11, 0.13, color, rot=(0, yaw, 0))
    _box(out, mx, y + 0.12, mz, length, 0.08, 0.10, color, rot=(0, yaw, 0))
    n = max(2, int(length / spacing) + 1)
    for i in range(n):
        t = i / (n - 1)
        _box(out, x1 + dx * t, y + height / 2.0, z1 + dz * t,
             0.075, height, 0.075, color, rot=(0, yaw, 0))


def _arcade_front(out, cx, z, base_y, spring_y, total_w, n_arches,
                  color, thickness=0.48) -> float:
    """Porche con arcos de medio punto (Ryder y Sweet)."""
    pier_w = 0.58
    span = (total_w - (n_arches + 1) * pier_w) / n_arches
    for i in range(n_arches + 1):
        px = cx - total_w / 2.0 + pier_w / 2.0 + i * (span + pier_w)
        _box(out, px, (base_y + spring_y) / 2.0, z, pier_w,
             spring_y - base_y, thickness, color)
    arch_top = spring_y + span * 0.22
    for a in range(n_arches):
        acx = cx - total_w / 2.0 + pier_w + span / 2.0 + a * (span + pier_w)
        for i in range(7):
            ang = math.radians(180.0 - (i + 0.5) * 180.0 / 7.0)
            bx = acx + math.cos(ang) * span / 2.0
            by = spring_y + math.sin(ang) * span * 0.22
            _box(out, bx, by, z, 0.56, 0.56, thickness, color)
    return arch_top


def _driveway(out, x, z1, z2, width, color=CONCRETE_LIGHT) -> None:
    _add_ground_plate(out, x, (z1 + z2) / 2.0, width, abs(z2 - z1),
                      color, y=0.11, h=0.06)
    length = abs(z2 - z1)
    n = max(2, int(length / 4.0))
    for i in range(1, n):
        z = min(z1, z2) + length * i / n
        _box(out, x, 0.175, z, width * 0.96, 0.01, 0.07, _shade(color, 0.8))


def _front_walk(out, x, z1, z2, width=2.4) -> None:
    _add_ground_plate(out, x, (z1 + z2) / 2.0, width, abs(z2 - z1),
                      CONCRETE_LIGHT, y=0.11, h=0.06)


def _fence_common(out, x1, z1, x2, z2, height, color,
                  gap=None, post_every=2.6, rails=(0.32, 0.78)) -> None:
    dx, dz = x2 - x1, z2 - z1
    length = math.hypot(dx, dz)
    if length <= 0.01:
        return
    yaw = -math.degrees(math.atan2(dz, dx))

    def inside(t: float) -> bool:
        return gap is not None and gap[0] <= t <= gap[1]

    parts = [(0.0, 1.0)] if not gap else [(0.0, gap[0]), (gap[1], 1.0)]
    for t0, t1 in parts:
        if t1 - t0 <= 0.001:
            continue
        sx1, sz1 = x1 + dx * t0, z1 + dz * t0
        sx2, sz2 = x1 + dx * t1, z1 + dz * t1
        seg = math.hypot(sx2 - sx1, sz2 - sz1)
        if seg <= 0.01:
            continue
        for ratio in rails:
            _box(out, (sx1 + sx2) / 2.0, height * ratio,
                 (sz1 + sz2) / 2.0, seg, 0.09, 0.09, color, rot=(0, yaw, 0))
        _box(out, (sx1 + sx2) / 2.0, height * 0.96,
             (sz1 + sz2) / 2.0, seg, 0.10, 0.11, color, rot=(0, yaw, 0))
    n = max(2, int(length / post_every) + 1)
    for i in range(n):
        t = i / (n - 1)
        if inside(t):
            continue
        _box(out, x1 + dx * t, height / 2.0, z1 + dz * t,
             0.16, height, 0.16, color, rot=(0, yaw, 0))


def _chain_fence(out, x1, z1, x2, z2, height=1.9, gap=None) -> None:
    _fence_common(out, x1, z1, x2, z2, height, CHAIN,
                  gap=gap, post_every=2.8, rails=(0.20, 0.80))


def _picket_fence(out, x1, z1, x2, z2, height=1.3,
                  color=FENCE_WOOD, gap=None, spacing=0.62) -> None:
    _fence_common(out, x1, z1, x2, z2, height, color,
                  gap=gap, post_every=2.4, rails=(0.28, 0.70))
    dx, dz = x2 - x1, z2 - z1
    length = math.hypot(dx, dz)
    if length <= 0.01:
        return
    yaw = -math.degrees(math.atan2(dz, dx))
    n = max(2, int(length / spacing))
    for i in range(n):
        t = (i + 0.5) / n
        if gap is not None and gap[0] <= t <= gap[1]:
            continue
        _box(out, x1 + dx * t, height / 2.0, z1 + dz * t,
             0.11, height, 0.055, color, rot=(0, yaw, 0))


def _yard(out, x1, x2, z1, z2, color=LAWN_LIGHT) -> None:
    _add_ground_plate(out, (x1 + x2) / 2.0, (z1 + z2) / 2.0,
                      x2 - x1, z2 - z1, color, y=0.09, h=0.05)


def _mailbox(out, x, z, color="3D4A3A") -> None:
    _cyl(out, x, z, 0.09, 1.05, "5B5B5B")
    _box(out, x, 1.12, z, 0.62, 0.42, 0.42, color)


def _trash_bin(out, x, z, color="2F4A34") -> None:
    _box(out, x, 0.55, z, 0.65, 1.1, 0.72, color)
    _box(out, x, 1.16, z, 0.72, 0.12, 0.80, _shade(color, 1.25))


def _ac_unit(out, x, z) -> None:
    _box(out, x, 0.65, z, 1.3, 0.95, 0.85, "C8C6BC")
    _box(out, x, 0.65, z + 0.47, 0.95, 0.55, 0.06, "8E8C84")
    _cyl(out, x, z, 0.30, 0.05, "5B5B5B", bottom=1.15, rot=(90, 0, 0))


def _bush(out, x, z, scale=1.0, color="4F7A3A") -> None:
    _sphere(out, x, 0.60 * scale, z, 0.72 * scale, color)
    _sphere(out, x + 0.55 * scale, 0.48 * scale, z - 0.18 * scale,
            0.50 * scale, _shade(color, 1.10))
    _sphere(out, x - 0.52 * scale, 0.46 * scale, z + 0.16 * scale,
            0.46 * scale, _shade(color, 0.9))


def _yucca(out, x, z, height=2.4) -> None:
    _cyl(out, x, z, 0.13, height * 0.45, "6E5A3A")
    for i in range(9):
        ang = i * 40.0
        _box(out, x, height * 0.58, z, 0.10, height * 0.75, 0.10,
             "5C8A3E", rot=(0, ang, 22))


def _place_house(out, objects, cx, cz, front="south") -> None:
    if isinstance(front, str):
        yaw = {"south": 0.0, "east": 90.0, "north": 180.0, "west": 270.0}[front]
    else:
        yaw = float(front) % 360.0
    c = math.cos(math.radians(yaw))
    s = math.sin(math.radians(yaw))
    for obj in objects:
        dx = float(obj.pos[0])
        dz = float(obj.pos[2])
        obj.pos[0] = cx + dx * c + dz * s
        obj.pos[2] = cz - dx * s + dz * c
        if len(obj.rot) > 1:
            obj.rot[1] = (float(obj.rot[1]) + yaw) % 360.0
    out.extend(objects)


# ---------------------------------------------------------------------------
# Tejados
# ---------------------------------------------------------------------------


def _hip_roof(out, w, d, base_y, roof, *, layers=4, overhang=1.6,
              step=1.0, layer_h=0.55, cx=0.0, cz=0.0,
              tiles=True, fascia="D8D2C4") -> float:
    """Tejado a cuatro aguas escalonado.

    `cx`/`cz` permiten colocar el tejado sobre un porche desplazado.
    """
    cw, cd = w + overhang * 2.0, d + overhang * 2.0
    if fascia:
        # Alfarje/albardilla clara bajo el alero, como en las casas del juego.
        _box(out, cx, base_y + 0.09, cz + cd / 2.0 - 0.08,
             cw + 0.10, 0.18, 0.20, fascia)
        _box(out, cx, base_y + 0.09, cz - cd / 2.0 + 0.08,
             cw + 0.10, 0.18, 0.20, fascia)
        _box(out, cx + cw / 2.0 - 0.08, base_y + 0.09, cz,
             0.20, 0.18, cd - 0.10, fascia)
        _box(out, cx - cw / 2.0 + 0.08, base_y + 0.09, cz,
             0.20, 0.18, cd - 0.10, fascia)
    y = base_y
    for i in range(layers):
        h = layer_h * (1.0 - i * 0.07)
        y += h / 2.0
        _box(out, cx, y, cz, cw, h, cd,
             roof if i % 2 == 0 else _shade(roof, 0.87))
        if tiles:
            # Fila de tejas en los cuatro bordes de cada faldón.
            tile = _shade(roof, 1.25)
            by = y - h / 2.0 + 0.045
            _box(out, cx, by, cz + cd / 2.0 - 0.24, cw - 0.45, 0.07, 0.18, tile)
            _box(out, cx, by, cz - cd / 2.0 + 0.24, cw - 0.45, 0.07, 0.18, tile)
            _box(out, cx + cw / 2.0 - 0.24, by, cz, 0.18, 0.07, cd - 0.45, tile)
            _box(out, cx - cw / 2.0 + 0.24, by, cz, 0.18, 0.07, cd - 0.45, tile)
        y += h / 2.0
        cw = max(1.2, cw - step)
        cd = max(1.2, cd - step)
    _box(out, cx, y + 0.14, cz, max(2.0, cw * 0.55), 0.24, 0.72,
         _shade(roof, 1.16))
    _box(out, cx, y + 0.02, cz, max(2.0, cw * 0.60), 0.08, 0.90,
         _shade(roof, 0.78))
    return y


def _flat_roof(out, w, d, base_y, roof) -> None:
    _box(out, 0, base_y + 0.20, 0, w + 2.8, 0.42, d + 2.8, _shade(roof, 0.86))
    _box(out, 0, base_y + 0.44, 0, w + 2.2, 0.34, d + 2.2, roof)
    _box(out, 0, base_y + 0.68, 0, w + 0.9, 0.26, d + 0.9, _shade(roof, 1.12))


# ---------------------------------------------------------------------------
# Casa de CJ (Johnson House): dos plantas, madera, porche y balcón
# ---------------------------------------------------------------------------


def _house_johnson() -> list:
    out: list = []
    w, d, h = 26.0, 17.0, 6.8
    front = d / 2.0
    _yard(out, -24.0, 18.0, -14.0, 20.0)

    # Cuerpo y zócalo.
    _box(out, 0, 0.40, 0, w + 0.5, 0.80, d + 0.5, CONCRETE)
    _box(out, 0, 2.15, 0, w, 2.9, d, JOHNSON_LOWER)
    _box(out, 0, 3.65, 0, w + 0.18, 0.22, d + 0.18, JOHNSON_TRIM)
    _box(out, 0, 5.30, 0, w, 3.3, d, JOHNSON_WALL)
    for yy in (4.35, 4.95, 5.55, 6.15):
        _box(out, 0, yy, front + 0.02, w - 0.3, 0.05, 0.04,
             _shade(JOHNSON_WALL, 0.88))
    for sx in (-1, 1):
        for sz in (-1, 1):
            _box(out, sx * (w / 2.0 - 0.16), h / 2.0,
                 sz * (d / 2.0 - 0.16), 0.32, h, 0.32, JOHNSON_TRIM)
    _box(out, 0, 6.92, 0, w + 0.22, 0.24, d + 0.22, JOHNSON_TRIM)

    # Tejado a cuatro aguas y chimenea.
    _hip_roof(out, w, d, 6.8, JOHNSON_ROOF, layers=4,
              overhang=1.8, step=1.15, layer_h=0.55, fascia=JOHNSON_TRIM)
    _box(out, 7.5, 8.5, -2.0, 1.1, 2.2, 1.1, BRICK)
    _box(out, 7.5, 9.65, -2.0, 1.32, 0.26, 1.32, _shade(BRICK, 0.78))
    # Buhardilla (dormer) en el faldón delantero del tejado.
    _box(out, 0, 7.55, front + 1.15, 2.7, 1.25, 1.5, JOHNSON_WALL)
    _box(out, 0, 7.55, front + 1.92, 1.35, 0.80, 0.08, JOHNSON_TRIM)
    _box(out, 0, 7.55, front + 1.97, 1.02, 0.55, 0.06, WINDOW)
    _box(out, 0, 8.28, front + 1.15, 3.1, 0.22, 1.9, JOHNSON_ROOF)

    # Porche inferior (ocupa 2/3 del frente, como en la casa real).
    pcx, pw = -2.0, 16.0
    _box(out, pcx, 0.45, 10.60, pw, 0.30, 4.20, WOOD_DECK)
    _box(out, pcx, 0.20, 12.65, pw, 0.40, 0.25, JOHNSON_LOWER)
    for px in (-9.8, -5.9, -2.0, 1.9, 5.8):
        _box(out, px, 2.05, 12.45, 0.32, 3.0, 0.32, JOHNSON_WOOD)
        _box(out, px, 0.72, 12.45, 0.55, 0.24, 0.55, JOHNSON_WOOD)
    _box(out, pcx, 3.58, 12.45, pw + 0.4, 0.38, 0.45, JOHNSON_WOOD)
    _railing(out, -9.8, 12.55, -2.2, 12.55, 0.60, 1.02, JOHNSON_WOOD)
    _railing(out, 2.2, 12.55, 5.8, 12.55, 0.60, 1.02, JOHNSON_WOOD)
    _railing(out, -9.8, 8.65, -9.8, 12.55, 0.60, 1.02, JOHNSON_WOOD)
    _railing(out, 5.8, 8.65, 5.8, 12.55, 0.60, 1.02, JOHNSON_WOOD)

    # Balcón superior.
    _box(out, pcx, 3.82, 10.60, pw, 0.28, 4.20, WOOD_DECK)
    _railing(out, -9.8, 12.55, 5.8, 12.55, 3.96, 1.05, JOHNSON_WOOD)
    _railing(out, -9.8, 8.65, -9.8, 12.55, 3.96, 1.05, JOHNSON_WOOD)
    _railing(out, 5.8, 8.65, 5.8, 12.55, 3.96, 1.05, JOHNSON_WOOD)
    _door(out, -1.0, front + 0.04, 3.96, w=1.35, h=2.35,
          color=DOOR, frame=JOHNSON_WOOD)
    _box(out, -1.0, 6.45, 8.48, 1.9, 0.30, 0.55, JOHNSON_WOOD)
    _light(out, -2.0, 3.05, 9.3, "FFE2A8", rng=10.0, intensity=1.3)

    # Puerta, ventanas y escalera.
    _door(out, 0.0, front + 0.06, 0.45, w=1.5, h=2.5,
          color=DOOR, frame=JOHNSON_TRIM)
    for wx in (-8.7, -4.6, 4.6, 8.7):
        _window(out, wx, 2.15, front + 0.06, 1.8, 1.5, JOHNSON_TRIM)
    for wx in (-7.7, -4.3, 2.6, 7.2):
        _window(out, wx, 5.30, front + 0.06, 1.8, 1.45, JOHNSON_TRIM)
    for side in (-1, 1):
        for wz in (-3.5, 2.5):
            _window_side(out, side * w / 2.0, 2.35, wz,
                         1.6, 1.3, JOHNSON_TRIM, side=side)
    _steps(out, 0.0, 12.78, 3.8, steps=4, rise=0.15, run=0.50)

    # Garaje oeste al ras de la fachada, con puerta metálica clara.
    gx, gw, gd, gh = -17.7, 9.4, 11.0, 4.0
    gz = 3.0
    _box(out, gx, gh / 2.0, gz, gw, gh, gd, _shade(JOHNSON_WALL, 0.95))
    _box(out, gx, 0.35, gz, gw + 0.15, 0.70, gd + 0.15,
         _shade(JOHNSON_WALL, 0.74))
    _box(out, gx, gh + 0.20, gz, gw + 1.2, 0.40, gd + 1.2, JOHNSON_ROOF)
    # Pretil del garaje: solo bordes, no una losa crema.
    _box(out, gx, gh + 0.50, gz + gd / 2.0 - 0.30, gw + 0.6, 0.26, 0.22,
         JOHNSON_TRIM)
    _box(out, gx, gh + 0.50, gz - gd / 2.0 + 0.30, gw + 0.6, 0.26, 0.22,
         JOHNSON_TRIM)
    for sxg in (-1, 1):
        _box(out, gx + sxg * (gw / 2.0 - 0.30), gh + 0.50, gz,
             0.22, 0.26, gd + 0.6, JOHNSON_TRIM)
    _box(out, gx, 1.55, gz + gd / 2.0 + 0.08, gw * 0.82, 3.0, 0.16, "C9C7BE")
    for i in range(5):
        _box(out, gx, 0.35 + i * 0.60, gz + gd / 2.0 + 0.18,
             gw * 0.78, 0.06, 0.05, "8E8C84")
    _window(out, gx, 3.55, gz + gd / 2.0 + 0.04, 2.2, 0.62, JOHNSON_TRIM)

    # Entrada de coche, caminito y valla de madera.
    _driveway(out, -17.7, gz + gd / 2.0, 24.0, 8.4)
    _front_walk(out, 0.0, 14.9, 24.0, 2.5)
    _picket_fence(out, -13.3, 18.7, -1.6, 18.7, 1.25, FENCE_WOOD)
    _picket_fence(out, 1.6, 18.7, 17.5, 18.7, 1.25, FENCE_WOOD)
    _chain_fence(out, -23.5, 18.7, -23.5, 8.5, 1.6)
    _chain_fence(out, 17.5, 18.7, 17.5, 8.5, 1.6)
    _mailbox(out, -12.9, 20.1)
    _trash_bin(out, -22.5, 16.8)
    _ac_unit(out, 14.2, 12.2)
    for bx, bz, bs in ((-9.5, 16.7, 0.9), (3.4, 16.8, 0.8), (13.4, 16.6, 0.85)):
        _bush(out, bx, bz, bs)
    return out


# ---------------------------------------------------------------------------
# Casa de Ryder: bungalow crema, porche de dos arcos, garaje y Picador
# ---------------------------------------------------------------------------


def _house_ryder() -> list:
    out: list = []
    w, d, h = 22.0, 15.0, 3.7
    front = d / 2.0
    _yard(out, -20.0, 20.0, -12.0, 19.0)

    _box(out, 0, h / 2.0, 0, w, h, d, RYDER_WALL)
    _box(out, 0, 0.30, 0, w + 0.25, 0.60, d + 0.25,
         _shade(RYDER_WALL, 0.82))
    for sx in (-1, 1):
        for sz in (-1, 1):
            _box(out, sx * (w / 2.0 - 0.12), h / 2.0,
                 sz * (d / 2.0 - 0.12), 0.24, h, 0.24, RYDER_TRIM)
    _box(out, 0, h - 0.12, 0, w + 0.22, 0.24, d + 0.22, RYDER_TRIM)
    _hip_roof(out, w, d, h, RYDER_ROOF, layers=3,
              overhang=1.55, step=0.85, layer_h=0.62, fascia=RYDER_TRIM)

    # Porche este con dos arcos de medio punto.
    pcx, pw, pfront = 6.0, 8.6, 11.3
    _box(out, pcx, 0.45, 9.4, pw, 0.30, 3.8, _shade(SIDEWALK, 0.97))
    _box(out, pcx, 0.20, 11.25, pw, 0.40, 0.25, _shade(RYDER_WALL, 0.8))
    arch_top = _arcade_front(out, pcx, 11.15, 0.6, 2.7, pw, 2,
                             RYDER_WALL, thickness=0.50)
    band_h = 3.85 - arch_top
    if band_h > 0.05:
        _box(out, pcx, arch_top + band_h / 2.0, 11.15, pw, band_h, 0.50,
             RYDER_WALL)
    # Tejadillo a cuatro aguas sobre el porche (como la casa real).
    _hip_roof(out, pw + 0.3, 4.4, 3.72, RYDER_ROOF, layers=2,
              overhang=0.30, step=0.42, layer_h=0.34,
              cx=pcx, cz=9.45, tiles=False, fascia=None)
    _door(out, pcx, front + 0.06, 0.6, w=1.45, h=2.4,
          color=DOOR_WHITE, frame=RYDER_TRIM)
    _steps(out, pcx, 11.4, 3.6, steps=4, rise=0.15, run=0.50)

    # Ventanas delanteras y laterales.
    for wx in (-8.0, -4.5):
        _window(out, wx, 2.05, front + 0.06, 1.7, 1.35, RYDER_TRIM)
    _window_side(out, w / 2.0, 2.05, -2.6, 1.6, 1.3, RYDER_TRIM, side=1)
    _window_side(out, -w / 2.0, 2.05, 1.0, 1.5, 1.25, RYDER_TRIM, side=-1)

    # Garaje oeste con puerta clara y entrada de coche.
    gx, gw, gd, gh = -14.9, 7.8, 9.5, 3.25
    gz = -2.0  # garaje retranqueado: el Picador queda delante, no dentro.
    _box(out, gx, gh / 2.0, gz, gw, gh, gd, _shade(RYDER_WALL, 0.97))
    _box(out, gx, 0.30, gz, gw + 0.2, 0.60, gd + 0.2,
         _shade(RYDER_WALL, 0.82))
    _box(out, gx, gh + 0.18, gz, gw + 1.0, 0.36, gd + 1.0,
         _shade(RYDER_ROOF, 0.95))
    _box(out, gx, 1.50, gz + gd / 2.0 + 0.08, gw * 0.80, 2.9, 0.15, "D8D4C8")
    for i in range(4):
        _box(out, gx, 0.55 + i * 0.62, gz + gd / 2.0 + 0.18,
             gw * 0.76, 0.06, 0.05, "9A968C")

    _driveway(out, -14.9, gz + gd / 2.0, 24.0, 7.2)
    _front_walk(out, 6.0, 13.4, 24.0, 2.5)
    _chain_fence(out, -11.2, 17.8, 4.1, 17.8, 1.9)
    _chain_fence(out, 7.9, 17.8, 19.6, 17.8, 1.9)
    _chain_fence(out, -19.6, 17.8, -18.6, 17.8, 1.9)
    _chain_fence(out, -19.6, 17.8, -19.6, 7.5, 1.9)
    _chain_fence(out, 19.6, 17.8, 19.6, 7.5, 1.9)
    _mailbox(out, -10.8, 20.0)
    _trash_bin(out, 18.2, 16.8)
    _yucca(out, -9.5, 15.8, 2.5)
    _yucca(out, 10.6, 16.0, 2.1)
    _bush(out, -5.6, 16.6, 0.9)
    _bush(out, 13.2, 16.0, 0.8)
    _bush(out, -17.0, 14.5, 0.7)
    return out


# ---------------------------------------------------------------------------
# Casa de Sweet: marrón, garaje verde y porche de arcos
# ---------------------------------------------------------------------------


def _house_sweet() -> list:
    out: list = []
    w, d, h = 23.0, 15.0, 4.2
    front = d / 2.0
    _yard(out, -20.0, 20.0, -12.0, 19.0)

    _box(out, 0, h / 2.0, 0, w, h, d, SWEET_WALL)
    _box(out, 0, 0.30, 0, w + 0.25, 0.60, d + 0.25,
         _shade(SWEET_WALL, 0.78))
    for sx in (-1, 1):
        for sz in (-1, 1):
            _box(out, sx * (w / 2.0 - 0.12), h / 2.0,
                 sz * (d / 2.0 - 0.12), 0.24, h, 0.24, SWEET_TRIM)
    # Tejado plano con fascia oscura y pretil bajo (como la casa real).
    _box(out, 0, h + 0.24, 0, w + 1.3, 0.48, d + 1.3, SWEET_ROOF)
    _box(out, 0, h + 0.55, 0, w + 0.7, 0.16, d + 0.7,
         _shade(SWEET_ROOF, 1.18))
    _box(out, 0, h + 0.12, 0, w + 0.2, 0.18, d + 0.2, SWEET_TRIM)

    # Garaje integrado en la fachada, a la izquierda: puerta verde.
    gx, gwdoor = -7.75, 6.7
    _box(out, gx, 1.70, front + 0.10, gwdoor + 0.34, 3.40, 0.16, SWEET_TRIM)
    _box(out, gx, 1.62, front + 0.18, gwdoor, 3.16, 0.10, "55684A")
    for i in range(6):
        _box(out, gx, 0.28 + i * 0.53, front + 0.24,
             gwdoor - 0.18, 0.06, 0.05, "3E4C36")
    _window(out, gx, 3.55, front + 0.06, 1.5, 0.55, SWEET_TRIM, muntins=False)

    # Entrada entre el garaje y el porche.
    _door(out, -0.9, front + 0.06, 0.5, w=1.45, h=2.5,
          color=DOOR_WHITE, frame=SWEET_TRIM)
    _box(out, -0.9, 0.26, front + 0.55, 2.6, 0.32, 1.0, CONCRETE_LIGHT)

    # Porche este con dos arcos, como en la captura del juego.
    pcx, pw = 6.6, 8.8
    _box(out, pcx, 0.50, 9.4, pw, 0.40, 3.8, CONCRETE_LIGHT)
    _box(out, pcx, 0.22, 11.25, pw, 0.44, 0.30, SWEET_WALL)
    arch_top = _arcade_front(out, pcx, 11.15, 0.7, 2.95, pw, 2,
                             SWEET_WALL, thickness=0.55)
    band_h = h - arch_top
    if band_h > 0.05:
        _box(out, pcx, arch_top + band_h / 2.0, 11.15, pw, band_h, 0.55,
             SWEET_WALL)
    _box(out, pcx, h + 0.10, 9.35, pw + 0.9, 0.34, 4.6, SWEET_ROOF)
    _box(out, pcx, h + 0.30, 11.45, pw + 1.0, 0.18, 0.26,
         _shade(SWEET_ROOF, 0.85))
    _steps(out, pcx, 11.42, 3.6, steps=4, rise=0.17, run=0.50)

    _window(out, -3.3, 2.10, front + 0.06, 1.55, 1.30, SWEET_TRIM)
    _window_side(out, -w / 2.0, 2.10, 1.5, 1.5, 1.25, SWEET_TRIM, side=-1)
    _window_side(out, w / 2.0, 2.10, -0.5, 1.4, 1.2, SWEET_TRIM, side=1)

    _driveway(out, gx, front, 24.0, 7.4)
    _front_walk(out, -0.9, front + 1.0, 24.0, 2.5)
    _chain_fence(out, -19.6, 17.8, -11.9, 17.8, 1.9)
    _chain_fence(out, -3.8, 17.8, -2.3, 17.8, 1.9)
    _chain_fence(out, 0.5, 17.8, 19.6, 17.8, 1.9)
    _chain_fence(out, -19.6, 17.8, -19.6, 7.5, 1.9)
    _chain_fence(out, 19.6, 17.8, 19.6, 7.5, 1.9)
    _mailbox(out, -3.0, 20.0)
    _trash_bin(out, 18.0, 16.8)
    _bush(out, -13.5, 16.4, 0.9)
    _bush(out, 13.4, 16.2, 0.9)
    _bush(out, -2.8, 16.9, 0.65)
    _yucca(out, 10.4, 15.9, 2.2)
    return out


# ---------------------------------------------------------------------------
# Casa de OG Loc: dos plantas, balcón y fiesta
# ---------------------------------------------------------------------------


def _house_ogloc() -> list:
    out: list = []
    w, d, h = 22.0, 15.0, 6.4
    front = d / 2.0
    _yard(out, -20.0, 20.0, -12.0, 20.0)

    _box(out, 0, 0.40, 0, w + 0.4, 0.80, d + 0.4, CONCRETE)
    _box(out, 0, h / 2.0 + 0.2, 0, w, h, d, OGLOC_WALL)
    for sx in (-1, 1):
        for sz in (-1, 1):
            _box(out, sx * (w / 2.0 - 0.14), h / 2.0 + 0.2,
                 sz * (d / 2.0 - 0.14), 0.28, h, 0.28, OGLOC_TRIM)
    _box(out, 0, 3.55, 0, w + 0.2, 0.22, d + 0.2, OGLOC_TRIM)
    _hip_roof(out, w, d, h + 0.2, OGLOC_ROOF, layers=4,
              overhang=1.55, step=0.95, layer_h=0.64, fascia=OGLOC_TRIM)

    # Porche y balcón.
    _box(out, 0, 0.45, 10.10, 19.0, 0.30, 3.6, _shade(SIDEWALK, 0.96))
    for px in (-8.8, -4.4, 0.0, 4.4, 8.8):
        _box(out, px, 2.05, 11.65, 0.30, 3.0, 0.30, OGLOC_TRIM)
    _box(out, 0, 3.55, 11.65, 19.4, 0.36, 0.44, OGLOC_TRIM)
    _box(out, 0, 3.80, 10.10, 19.0, 0.26, 3.6, _shade(SIDEWALK, 0.92))
    _railing(out, -9.3, 11.70, 9.3, 11.70, 3.93, 1.02, OGLOC_TRIM)
    _railing(out, -9.3, 8.6, -9.3, 11.70, 3.93, 1.02, OGLOC_TRIM)
    _railing(out, 9.3, 8.6, 9.3, 11.70, 3.93, 1.02, OGLOC_TRIM)

    _door(out, 0.0, front + 0.06, 0.45, w=1.5, h=2.5,
          color=DOOR_WHITE, frame=OGLOC_TRIM)
    _door(out, 0.0, front + 0.04, 3.93, w=1.3, h=2.3,
          color=DOOR, frame=OGLOC_TRIM)
    for wx in (-7.5, -3.8, 3.8, 7.5):
        _window(out, wx, 2.20, front + 0.06, 1.7, 1.45, OGLOC_TRIM)
        _window(out, wx, 5.25, front + 0.06, 1.7, 1.40, OGLOC_TRIM)
    _steps(out, 0.0, 11.75, 3.8, steps=4, rise=0.15, run=0.50)

    _front_walk(out, 0.0, 14.0, 24.0, 2.6)
    _chain_fence(out, -19.6, 18.8, -1.4, 18.8, 1.9)
    _chain_fence(out, 1.4, 18.8, 19.6, 18.8, 1.9)
    _chain_fence(out, -19.6, 18.8, -19.6, 7.5, 1.9)
    _chain_fence(out, 19.6, 18.8, 19.6, 7.5, 1.9)
    _mailbox(out, -1.9, 20.1)
    _trash_bin(out, 17.8, 16.9)
    _bush(out, -10.5, 16.8, 0.8)
    _bush(out, 10.2, 16.8, 0.8)

    # Fiesta: luces de colores y cartel en el porche.
    _light(out, -6.0, 3.15, 10.4, "FF5FA2", rng=11.0, intensity=1.5)
    _light(out, 0.0, 3.15, 10.4, "5FE0FF", rng=11.0, intensity=1.5)
    _light(out, 6.0, 3.15, 10.4, "FFE36E", rng=11.0, intensity=1.5)
    _text(out, 0.0, 3.92, 11.86, "HOUSE PARTY", "FFE36E",
          yaw=0.0, scale=(1.45, 1.45, 1.45))
    return out


# ---------------------------------------------------------------------------
# Casa genérica (relleno del barrio)
# ---------------------------------------------------------------------------


def _house_generic(
    w: float = 20.0, d: float = 14.0, floors: int = 1,
    wall: str = "C8B99C", roof: str = ROOF_GRAY, trim: str = "E9E4D8",
    *, garage: str | None = "west", porch: bool = True,
    arches: bool = False, balcony: bool = False, flat_roof: bool = False,
    windows: int = 3, fence_color: str = CHAIN, fence: bool = True,
    door_x: float = 0.0, plant: bool = True,
) -> list:
    out: list = []
    h = floors * 3.2
    front = d / 2.0
    lot_x1, lot_x2 = -w / 2.0 - 8.0, w / 2.0 + 8.0
    lot_front = front + 10.5
    back = -d / 2.0 - 4.0
    _yard(out, lot_x1, lot_x2, back, lot_front)

    _box(out, 0, 0.35, 0, w + 0.4, 0.70, d + 0.4, CONCRETE)
    _box(out, 0, h / 2.0 + 0.15, 0, w, h, d, wall)
    _box(out, 0, 0.30, 0, w + 0.2, 0.60, d + 0.2, _shade(wall, 0.8))
    for sx in (-1, 1):
        for sz in (-1, 1):
            _box(out, sx * (w / 2.0 - 0.12), h / 2.0 + 0.15,
                 sz * (d / 2.0 - 0.12), 0.24, h, 0.24, trim)
    _box(out, 0, h + 0.05, 0, w + 0.2, 0.22, d + 0.2, trim)
    if floors > 1:
        _box(out, 0, 3.35, 0, w + 0.16, 0.20, d + 0.16, trim)
    if flat_roof:
        _flat_roof(out, w, d, h + 0.15, roof)
    else:
        _hip_roof(out, w, d, h + 0.15, roof, layers=3 if floors == 1 else 4,
                  overhang=1.5, step=0.95, layer_h=0.58, fascia=trim)

    # Ventanas (evitando la puerta).
    positions = []
    if windows > 0:
        span = w - 4.0
        for i in range(windows):
            positions.append(-w / 2.0 + 2.0 + span * i / max(1, windows - 1))
    for wx in positions:
        if abs(wx - door_x) < 1.9:
            continue
        _window(out, wx, 2.10, front + 0.06, 1.65, 1.35, trim)
        if floors > 1:
            _window(out, wx, 5.15, front + 0.06, 1.65, 1.30, trim)
    for side in (-1, 1):
        _window_side(out, side * w / 2.0, 2.10, -1.0, 1.4, 1.2, trim, side=side)

    _door(out, door_x, front + 0.06, 0.45, w=1.45, h=2.45,
          color=DOOR, frame=trim)
    if balcony and floors > 1:
        _door(out, door_x, front + 0.04, 3.45, w=1.3, h=2.2,
              color=DOOR, frame=trim)

    # Porche.
    if porch:
        pw = min(8.4, w * 0.44)
        pcx = door_x
        _box(out, pcx, 0.45, front + 1.8, pw, 0.30, 3.6,
             _shade(SIDEWALK, 0.96))
        if arches:
            arch_top = _arcade_front(out, pcx, front + 3.55, 0.6, 2.7,
                                     pw, 2, wall, thickness=0.50)
            band_h = h - arch_top
            if band_h > 0.05:
                _box(out, pcx, arch_top + band_h / 2.0, front + 3.55,
                     pw, band_h, 0.50, wall)
            _box(out, pcx, h + 0.05, front + 1.7, pw + 0.7, 0.30, 4.0, roof)
        else:
            for px in (pcx - pw * 0.40, pcx, pcx + pw * 0.40):
                _box(out, px, 1.95, front + 3.45, 0.28, 2.8, 0.28, trim)
            _box(out, pcx, 3.38, front + 3.45, pw + 0.3, 0.30, 0.40, trim)
            _box(out, pcx, 3.62, front + 1.7, pw + 0.3, 0.26, 3.9,
                 _shade(SIDEWALK, 0.9))
            if balcony:
                _railing(out, pcx - pw / 2.0, front + 3.5,
                         pcx + pw / 2.0, front + 3.5, 3.45, 1.0, trim)
                _railing(out, pcx - pw / 2.0, front + 0.2,
                         pcx - pw / 2.0, front + 3.5, 3.45, 1.0, trim)
                _railing(out, pcx + pw / 2.0, front + 0.2,
                         pcx + pw / 2.0, front + 3.5, 3.45, 1.0, trim)
        _steps(out, pcx, front + 3.7, 3.2, steps=4, rise=0.15, run=0.48)
    else:
        _steps(out, door_x, front + 0.3, 3.0, steps=2, rise=0.15, run=0.45)

    # Garaje.
    gx = None
    if garage in ("west", "east"):
        sign = -1.0 if garage == "west" else 1.0
        gx = sign * (w / 2.0 + 3.8)
        gw, gd, gh = 7.6, 9.0, 3.2
        _box(out, gx, gh / 2.0, 0, gw, gh, gd, _shade(wall, 0.96))
        _box(out, gx, 0.30, 0, gw + 0.2, 0.60, gd + 0.2, _shade(wall, 0.8))
        _box(out, gx, gh + 0.18, 0, gw + 1.0, 0.36, gd + 1.0, roof)
        _box(out, gx, 1.45, gd / 2.0 + 0.08, gw * 0.80, 2.85, 0.15, "D2CEC2")
        for i in range(4):
            _box(out, gx, 0.50 + i * 0.60, gd / 2.0 + 0.18,
                 gw * 0.76, 0.06, 0.05, "98948A")
        _driveway(out, gx, gd / 2.0, lot_front + 6.5, gw * 0.92)

    if porch:
        _front_walk(out, door_x, front + 5.3, lot_front + 6.5, 2.5)
    else:
        _front_walk(out, door_x, front + 1.2, lot_front + 6.5, 2.5)

    # Valla frontal con huecos para coche y puerta.
    if fence:
        left = lot_x1
        spans: list[tuple[float, float]] = []
        if gx is not None:
            spans.append((left, gx - 3.5))
            left = gx + 3.5
        spans.append((left, door_x - 1.7))
        spans.append((door_x + 1.7, lot_x2))
        for x1, x2 in spans:
            if x2 - x1 < 0.3:
                continue
            if fence_color == CHAIN:
                _chain_fence(out, x1, lot_front, x2, lot_front, 1.8)
            else:
                _picket_fence(out, x1, lot_front, x2, lot_front,
                              1.25, fence_color)
        if fence_color == CHAIN:
            _chain_fence(out, lot_x1, lot_front, lot_x1, front, 1.8)
            _chain_fence(out, lot_x2, lot_front, lot_x2, front, 1.8)
        else:
            _picket_fence(out, lot_x1, lot_front, lot_x1, front,
                          1.25, fence_color)
            _picket_fence(out, lot_x2, lot_front, lot_x2, front,
                          1.25, fence_color)

    _mailbox(out, (gx + 3.4) if gx is not None else door_x + 2.2, lot_front - 0.4)
    _trash_bin(out, lot_x1 + 1.4, front + 7.0)
    if plant:
        _bush(out, door_x - 3.2, front + 6.8, 0.8)
        _bush(out, door_x + 3.4, front + 6.9, 0.75)
    return out


# ---------------------------------------------------------------------------
# Tienda 24/7
# ---------------------------------------------------------------------------


def _house_shop() -> list:
    out: list = []
    w, d, h = 24.0, 14.0, 5.2
    front = d / 2.0
    # Aparcamiento delante (sin invadir la acera de la avenida).
    _add_ground_plate(out, 2.0, front + 8.0, 30.0, 16.0, ASPHALT, y=0.10, h=0.05)
    for i in range(-2, 3):
        _box(out, 2.0 + i * 5.8, 0.16, front + 8.0, 0.12, 0.01, 12.0, LINE_WHITE)

    _box(out, 0, 0.40, 0, w + 0.4, 0.8, d + 0.4, CONCRETE)
    _box(out, 0, h / 2.0, 0, w, h, d, "C2B6A0")
    _flat_roof(out, w, d, h, "6F6C64")
    _box(out, 0, h + 0.40, front - 0.2, w + 0.5, 0.55, 0.45,
         _shade("6F6C64", 0.9))

    # Escaparate y puerta.
    _box(out, 0, 2.05, front + 0.08, w * 0.78, 3.10, 0.15, "1E2A33")
    for i in range(5):
        px = -w * 0.39 + i * (w * 0.78 / 4.0)
        _box(out, px, 2.05, front + 0.18, 0.12, 3.10, 0.10, "C8C6BC")
    _box(out, 0, 3.62, front + 0.20, w * 0.82, 0.34, 0.10, "2E6B3A")
    _box(out, -w * 0.30, 1.18, front + 0.21, 2.2, 2.36, 0.10, "3A4A52")
    _box(out, -w * 0.30, 2.40, front + 0.26, 2.2, 0.12, 0.08, "C8C6BC")

    # Rótulo 24/7 y luces.
    _box(out, 0, 4.55, front + 0.22, 10.0, 1.10, 0.20, GREEN_SIGN)
    _text(out, 0, 4.55, front + 0.36, "24/7", "F3E2A0",
          yaw=0.0, scale=(2.0, 2.0, 2.0))
    _light(out, -6.0, 3.9, front + 1.2, "E8F0C8", rng=12.0, intensity=1.2)
    _light(out, 6.0, 3.9, front + 1.2, "E8F0C8", rng=12.0, intensity=1.2)
    return out


# ---------------------------------------------------------------------------
# Vegetación, mobiliario urbano y vehículos
# ---------------------------------------------------------------------------


def _add_palm(out, x, z, height=12.0, trunk_color=PALM_TRUNK) -> None:
    _cyl(out, x, z, 0.34, height, trunk_color, bottom=0.0)
    _cyl(out, x, z, 0.44, 0.9, _shade(trunk_color, 0.84),
         bottom=height - 0.9)
    top = height
    for i in range(9):
        ang = i * 40.0 + 10.0
        rad = math.radians(ang)
        fx = x + math.cos(rad) * 2.4
        fz = z + math.sin(rad) * 2.4
        _box(out, fx, top + 0.5, fz, 4.6, 0.20, 0.85,
             PALM_LEAF if i % 2 == 0 else PALM_LEAF2,
             rot=(0, -ang, -16))
    _sphere(out, x, top + 0.7, z, 0.80, PALM_LEAF)
    for i in range(3):
        ang = math.radians(i * 120.0)
        _sphere(out, x + math.cos(ang) * 0.75, top - 0.25,
                z + math.sin(ang) * 0.75, 0.22, "6B4A2E")


def _add_tree(out, x, z, height=7.0, radius=3.1, color="3F7134") -> None:
    _cyl(out, x, z, 0.50, height * 0.52, "6E5138", bottom=0.0)
    _sphere(out, x, height * 0.52 + radius * 0.55, z, radius, color)
    _sphere(out, x + radius * 0.48, height * 0.52 + radius * 1.10,
            z - radius * 0.20, radius * 0.74, _shade(color, 1.12))
    _sphere(out, x - radius * 0.50, height * 0.52 + radius * 0.95,
            z + radius * 0.26, radius * 0.70, _shade(color, 0.9))
    _sphere(out, x + radius * 0.10, height * 0.52 + radius * 1.55,
            z + radius * 0.10, radius * 0.58, _shade(color, 1.05))


def _add_streetlight(out, x, z, side=-1, height=9.0,
                     color="6E6E6E") -> None:
    _cyl(out, x, z, 0.15, height, color, bottom=0.0)
    arm_end = z + side * 3.0
    _box(out, x, height - 0.20, (z + arm_end) / 2.0, 0.18, 0.18, 3.2, color)
    _box(out, x, height - 0.55, arm_end, 0.75, 0.30, 1.25, "E8D98A")
    _light(out, x, height - 0.85, arm_end, "FFE7AE", rng=18.0, intensity=1.1)


def _add_power_pole(out, x, z, height=10.0) -> float:
    _cyl(out, x, z, 0.22, height, "5B4A3A", bottom=0.0)
    _box(out, x, height - 0.55, z, 3.2, 0.18, 0.24, "4A3D30")
    for sx in (-1.15, 1.15):
        _box(out, x + sx, height - 0.22, z, 0.16, 0.45, 0.16, "D8D4C8")
    _cyl(out, x + 0.0, z, 0.30, 0.9, "5A5A5A", bottom=height * 0.58)
    return height - 0.15


def _add_wire(out, x1, x2, z, y, sag=0.5) -> None:
    mid_x = (x1 + x2) / 2.0
    _box(out, (x1 + mid_x) / 2.0, y - sag / 2.0, z,
         abs(mid_x - x1), 0.05, 0.05, "2E2E2E")
    _box(out, (mid_x + x2) / 2.0, y - sag / 2.0, z,
         abs(x2 - mid_x), 0.05, 0.05, "2E2E2E")


def _add_car(out, cx, cz, body="2B5A33", *, yaw=0.0, length=5.0,
             width=2.1, kind="sedan") -> None:
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def off(ox, oz):
        return cx + ox * c + oz * s, cz - ox * s + oz * c

    bx, bz = off(0, 0)
    _box(out, bx, 0.68, bz, length, 0.78, width, body, rot=(0, yaw, 0))
    _box(out, bx, 0.32, bz, length * 0.94, 0.32, width * 1.02,
         _shade(body, 0.70), rot=(0, yaw, 0))
    if kind == "pickup":
        tx, tz = off(length * 0.15, 0)
        _box(out, tx, 1.34, tz, length * 0.34, 0.66, width * 0.88,
             body, rot=(0, yaw, 0))
        _box(out, tx, 1.37, tz, length * 0.30, 0.46, width * 0.90,
             WINDOW, rot=(0, yaw, 0))
        _box(out, tx, 1.70, tz, length * 0.28, 0.10, width * 0.86,
             _shade(body, 1.1), rot=(0, yaw, 0))
        bx2, bz2 = off(-length * 0.28, 0)
        _box(out, bx2, 1.02, bz2, length * 0.36, 0.36, width * 0.90,
             _shade(body, 0.9), rot=(0, yaw, 0))
    else:
        tx, tz = off(-0.15, 0)
        _box(out, tx, 1.34, tz, length * 0.46, 0.66, width * 0.88,
             body, rot=(0, yaw, 0))
        _box(out, tx, 1.37, tz, length * 0.42, 0.46, width * 0.90,
             WINDOW, rot=(0, yaw, 0))
        _box(out, tx, 1.70, tz, length * 0.40, 0.10, width * 0.86,
             _shade(body, 1.1), rot=(0, yaw, 0))
    for ox in (-length * 0.31, length * 0.31):
        for oz in (-width / 2.0, width / 2.0):
            wx, wz = off(ox, oz)
            _box(out, wx, 0.36, wz, 0.80, 0.72, 0.30, CAR_TIRE,
                 rot=(0, yaw, 0))
    for oz in (-width * 0.30, width * 0.30):
        fx, fz = off(length / 2.0 + 0.02, oz)
        _box(out, fx, 0.76, fz, 0.08, 0.24, 0.38, "F2E6B0", rot=(0, yaw, 0))
        rx, rz = off(-length / 2.0 - 0.02, oz)
        _box(out, rx, 0.76, rz, 0.08, 0.24, 0.34, "B03030", rot=(0, yaw, 0))
    # Parrilla y matrícula.
    gx, gz = off(length / 2.0 + 0.04, 0)
    _box(out, gx, 0.62, gz, 0.06, 0.22, width * 0.55, "2A2A2A",
         rot=(0, yaw, 0))


def _add_bike(out, x, z, yaw=0.0, color="B03A2E") -> None:
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for ox in (-0.62, 0.62):
        wx, wz = x + ox * c, z - ox * s
        _cyl(out, wx, wz, 0.38, 0.08, "222222", bottom=0.38, rot=(90, 0, 0))
    _box(out, x, 0.64, z, 1.25, 0.09, 0.09, color, rot=(0, yaw, 0))
    _box(out, x, 0.86, z, 0.10, 0.60, 0.10, color, rot=(0, yaw, 0))
    _box(out, x, 1.12, z, 0.62, 0.08, 0.08, "333333", rot=(0, yaw, 0))


def _add_hydrant(out, x, z) -> None:
    _cyl(out, x, z, 0.24, 0.85, "B63B2E")
    _sphere(out, x, 0.90, z, 0.26, "B63B2E")
    _box(out, x, 0.62, z, 0.76, 0.15, 0.15, "8E2A20")


def _add_basketball_court(out, cx, cz, sx=24.0, sz=18.0) -> None:
    _add_ground_plate(out, cx, cz, sx, sz, "3E6E4A", y=0.11, h=0.05)
    # Líneas de perímetro, medio campo y zonas.
    z0, z1 = cz - sz / 2.0 + 0.35, cz + sz / 2.0 - 0.35
    x0, x1 = cx - sx / 2.0 + 0.35, cx + sx / 2.0 - 0.35
    for xx, zz, lx, lz in ((cx, z0, sx, 0.10), (cx, z1, sx, 0.10),
                           (x0, cz, 0.10, sz), (x1, cz, 0.10, sz),
                           (cx, cz, 0.10, sz)):
        _box(out, xx, 0.15, zz, lx, 0.02, lz, LINE_WHITE)
    for sign in (-1, 1):
        hx = cx + sign * (sx / 2.0 - 1.5)
        # Zona pintada.
        _box(out, hx - sign * 1.8, 0.145, cz, 3.6, 0.02, 6.0, "4A7A52")
        _box(out, hx, 0.155, cz, 0.10, 0.02, 6.0, LINE_WHITE)
        # Poste, tablero, aro y red.
        _cyl(out, hx, cz, 0.16, 3.8, "5B5B5B")
        _box(out, hx - sign * 0.42, 3.72, cz, 0.14, 1.25, 2.0, "E6E3D8")
        _box(out, hx - sign * 0.48, 3.72, cz, 0.06, 0.55, 0.75, "B63B2E")
        _cyl(out, hx - sign * 0.95, cz, 0.43, 0.08, BALL, bottom=3.12)
        for dz in (-0.34, 0.0, 0.34):
            _box(out, hx - sign * 0.95, 2.90, cz + dz, 0.05, 0.44, 0.05,
                 "E8E6DC")
    _sphere(out, cx + 2.8, 0.46, cz + 1.5, 0.40, BALL)
    # Banquillo lateral.
    _box(out, cx, 0.55, cz + sz / 2.0 + 1.6, sx * 0.42, 0.12, 0.65,
         "8A6A48")
    for dx in (-sx * 0.16, sx * 0.16):
        _box(out, cx + dx, 0.27, cz + sz / 2.0 + 1.6, 0.14, 0.54, 0.55,
             "5B4A3A")


# ---------------------------------------------------------------------------
# Overpass de ferrocarril
# ---------------------------------------------------------------------------


def _add_overpass(out, x=-132.0, z_span=200.0, deck_y=8.5) -> None:
    deck_w = 24.0
    _box(out, x, deck_y, 0, deck_w, 1.4, z_span, CONCRETE)
    _box(out, x, deck_y + 0.82, 0, deck_w + 1.6, 0.38, z_span + 1.2,
         CONCRETE_DARK)
    # Barandillas.
    for sx in (-1, 1):
        rx = x + sx * (deck_w / 2.0 - 0.45)
        _box(out, rx, deck_y + 1.95, 0, 0.36, 1.45, z_span, "6B6860")
        z = -z_span / 2.0 + 2.0
        while z < z_span / 2.0:
            _box(out, rx, deck_y + 2.62, z, 0.46, 0.24, 0.46, "7C7970")
            z += 5.0
    # Pilares y capiteles.
    for pz in (-100.0, -65.0, -30.0, 30.0, 65.0, 100.0):
        _box(out, x, (deck_y - 0.7) / 2.0, pz, 3.2, deck_y - 0.7, 3.2,
             CONCRETE)
        _box(out, x, deck_y - 1.05, pz, 4.4, 0.72, 4.4, CONCRETE_DARK)
    # Vías y traviesas.
    for sx in (-2.1, 2.1):
        _box(out, x + sx, deck_y + 1.08, 0, 0.26, 0.22, z_span - 2.0,
             "5A5A5A")
    z = -z_span / 2.0 + 3.0
    while z < z_span / 2.0 - 2.0:
        _box(out, x, deck_y + 0.94, z, 5.8, 0.16, 0.45, "6A4A32")
        z += 2.8
    # Grafiti en el frente del puente (visible desde la calle).
    _text(out, x + deck_w / 2.0 + 0.22, 7.35, -6.0, "GROVE STREET",
          GRAFFITI, yaw=90.0, scale=(2.4, 2.4, 2.4))
    _text(out, x + deck_w / 2.0 + 0.22, 7.35, 6.5, "4 LIFE",
          GRAFFITI, yaw=90.0, scale=(1.8, 1.8, 1.8))
    _text(out, x - deck_w / 2.0 - 0.22, 7.35, 0.0, "GANTON",
          GRAFFITI, yaw=270.0, scale=(2.0, 2.0, 2.0))
    # Grafiti en los pilares cercanos a la calle.
    _text(out, x, 3.4, -28.35, "GROVE", GRAFFITI, yaw=0.0,
          scale=(1.5, 1.5, 1.5))
    _text(out, x, 3.4, 28.35, "4 LIFE", GRAFFITI, yaw=180.0,
          scale=(1.4, 1.4, 1.4))


# ---------------------------------------------------------------------------
# Mapa completo
# ---------------------------------------------------------------------------


def build_grove_street(spec: dict) -> list:
    """Construye Grove Street a escala grande y aplica el centro.

    Distribución fiel a GTA San Andreas (cul-de-sac al este, entrada y
    overpass de ferrocarril al oeste):

        oeste -> [avenida] [overpass] Ryder Johnson [cancha] Sweet ... [bulbo]
        lado sur: casas de relleno y OG Loc enfrente de CJ.

    La calle mide 20 m de ancho, el bulbo 52 m de diámetro y las casas
    rondan los 22-26 m de fachada, con los rasgos reales de cada una.
    """
    out: list = []
    center = spec.get("center", (0, 0))
    ox = float(center[0]) if len(center) > 0 else 0.0
    oz = float(center[1]) if len(center) > 1 else 0.0

    bulb_x = 115.0
    bulb_r = 26.0

    # ------------------------------------------------------------------
    # Suelo, calzada, aceras y fondo de saco.
    # ------------------------------------------------------------------
    _add_ground_plate(out, -25.0, 0.0, 500.0, 210.0, "6E7F3F",
                      y=0.012, h=0.03)
    for dx, dz, sx, sz in (
        (-130, -44, 44, 16), (-70, 44, 48, 18), (15, -48, 40, 16),
        (65, 46, 34, 16), (135, -46, 28, 16), (140, 46, 28, 16),
        (172, 0, 22, 34), (-205, -42, 34, 30), (-45, -52, 36, 14),
    ):
        _add_ground_plate(out, dx, dz, sx, sz, "82734A", y=0.021, h=0.012)

    # Calzada principal este-oeste (20 m: dos carriles y aparcamiento).
    _add_road_x(out, -232.0, bulb_x, 0.0, 20.0)
    _add_sidewalk_x(out, -232.0, bulb_x - bulb_r, -12.0, 4.0)
    _add_sidewalk_x(out, -232.0, bulb_x - bulb_r, 12.0, 4.0)
    _add_curb_x(out, -232.0, bulb_x - bulb_r + 1.0, -10.1)
    _add_curb_x(out, -232.0, bulb_x - bulb_r + 1.0, 10.1)
    _add_center_dashes(out, -230.0, bulb_x - bulb_r - 3.0, 0.0, 10.0)
    # Manchas de asfalto, tapas de alcantarilla y sumideros.
    for mx, mz, msx, msz in ((-170.0, 5.2, 8.0, 3.2), (-64.0, -5.0, 6.5, 3.0),
                             (34.0, 4.4, 7.5, 3.4), (76.0, -5.6, 5.5, 2.6)):
        _box(out, mx, 0.135, mz, msx, 0.012, msz, "343538")
    for mx, mz in ((-158.0, 3.4), (-20.0, -2.8), (52.0, 4.2), (108.0, -3.2)):
        _cyl(out, mx, mz, 0.52, 0.02, "2B2C2E", bottom=0.13)
    for gx_ in (-190.0, -120.0, -74.0, -18.0, 40.0, 96.0):
        _box(out, gx_, 0.17, 9.55, 1.5, 0.04, 0.55, "2B2C2E")
        _box(out, gx_ + 14.0, 0.17, -9.55, 1.5, 0.04, 0.55, "2B2C2E")

    # Avenida norte-sur en el extremo oeste.
    _add_road_z(out, -100.0, 100.0, -210.0, 24.0)
    _add_sidewalk_z(out, -96.0, 96.0, -198.0, 4.0)
    _add_sidewalk_z(out, -96.0, 96.0, -222.0, 4.0)
    _add_center_dashes_z(out, -96.0, 96.0, -210.0, 10.0)
    _add_crosswalk(out, -199.0, 0.0, width=20.0, stripes=9)
    _add_crosswalk(out, -221.0, 0.0, width=20.0, stripes=9)
    _add_crosswalk(out, 86.0, 0.0, width=18.0, stripes=8)

    # Fondo de saco (cul-de-sac) al este.
    _add_cul_de_sac(out, bulb_x, 0.0, radius=bulb_r, sidewalk=33.0)

    # Overpass de ferrocarril al oeste, junto a la casa de Ryder.
    _add_overpass(out, x=-132.0, z_span=200.0, deck_y=8.5)

    # ------------------------------------------------------------------
    # Lado norte: Ryder -> Johnson -> cancha -> Sweet (oeste a este).
    # ------------------------------------------------------------------
    _place_house(out, _house_ryder(), -98.0, -33.5, "south")
    _place_house(out, _house_johnson(), -52.0, -34.5, "south")
    _place_house(out, _house_sweet(), 18.0, -33.5, "south")
    _place_house(
        out,
        _house_generic(w=20.0, d=14.0, wall="CBB8A0", roof=ROOF_RED,
                       garage="east", fence_color=CHAIN),
        60.0, -35.5, "south",
    )
    # Casas diagonales alrededor del fondo de saco, mirando al centro.
    _place_house(
        out,
        _house_generic(w=17.0, d=12.0, wall="C8B99C", roof=ROOF_GRAY,
                       garage="west", fence_color=CHAIN, windows=3),
        141.0, -41.0, -45.0,
    )

    # Cancha de baloncesto entre Johnson y Sweet.
    _add_basketball_court(out, -9.5, -25.0, sx=22.0, sz=18.0)
    _chain_fence(out, -20.7, -34.2, 1.7, -34.2, 2.2)
    _chain_fence(out, -20.7, -34.2, -20.7, -16.0, 2.2)
    _chain_fence(out, 1.7, -34.2, 1.7, -16.0, 2.2)
    _chain_fence(out, -20.7, -16.0, -8.8, -16.0, 2.2)
    _chain_fence(out, -4.8, -16.0, 1.7, -16.0, 2.2)

    # ------------------------------------------------------------------
    # Lado sur: OG Loc enfrente de CJ y casas de relleno.
    # ------------------------------------------------------------------
    _place_house(out, _house_ogloc(), -52.0, 34.5, "north")
    _place_house(
        out,
        _house_generic(w=20.0, d=14.0, wall="D8CBB0", roof=ROOF_TILE,
                       garage="east", fence_color=CHAIN),
        -98.0, 34.5, "north",
    )
    _place_house(
        out,
        _house_generic(w=20.0, d=14.0, wall="B8C9BE", roof=ROOF_RED,
                       garage="west", fence_color=FENCE_WOOD),
        -6.0, 34.5, "north",
    )
    _place_house(
        out,
        _house_generic(w=20.0, d=14.0, wall="C2B6A0", roof=ROOF_GRAY,
                       garage="west", fence_color=CHAIN),
        46.0, 34.5, "north",
    )
    _place_house(
        out,
        _house_generic(w=17.0, d=12.0, wall="CBB8A0", roof=ROOF_RED,
                       garage="east", fence_color=CHAIN, windows=3),
        141.0, 41.0, 225.0,
    )

    # Casa del extremo este del cul-de-sac (fachada al oeste).
    _place_house(
        out,
        _house_generic(w=18.0, d=13.0, wall="D8CBB0", roof=ROOF_TILE,
                       garage=None, porch=True, arches=True,
                       fence_color=CHAIN, windows=3),
        173.0, -2.0, "west",
    )

    # Tienda 24/7 en la esquina noroeste (punto de shop).
    _place_house(out, _house_shop(), -178.0, -54.0, "south")
    out.append(S.MapObject("shop", [-178.0, 0.0, -39.0],
                           [0, 0, 0], [1, 1, 1], {}))

    # ------------------------------------------------------------------
    # Vehículos.
    # ------------------------------------------------------------------
    _add_car(out, -98.0 - 14.9, -21.5, body=CAR_BROWN, yaw=90.0,
             length=5.4, width=2.2, kind="pickup")   # Picador de Ryder
    _add_car(out, -52.0 - 17.7, -18.5, body=CAR_GREEN, yaw=90.0,
             length=5.3, width=2.1, kind="pickup")   # coche de CJ
    _add_car(out, 12.0, -8.4, body="A8BCC4", yaw=0.0,
             length=5.2, width=2.1, kind="sedan")    # Greenwood de Sweet
    _add_car(out, -28.0, 8.3, body=CAR_RED, yaw=0.0)
    _add_car(out, -152.0, -8.3, body=CAR_BLUE, yaw=0.0)
    _add_car(out, -150.0, 8.3, body="C9A227", yaw=0.0, kind="sedan")
    _add_car(out, 73.8, -20.0, body="5A5E66", yaw=90.0)
    _add_car(out, 59.8, 20.0, body="7C6A4E", yaw=90.0, kind="pickup")
    _add_car(out, -186.5, -38.0, body="7A7A80", yaw=90.0)
    _add_car(out, -172.0, -38.0, body=CAR_GREEN, yaw=90.0,
             kind="pickup")
    _add_bike(out, -46.0, 18.5, yaw=0.0, color=CAR_RED)

    # ------------------------------------------------------------------
    # Vegetación.
    # ------------------------------------------------------------------
    palms = [
        (-78.0, -21.0, 14.0), (-34.0, -22.0, 12.0), (38.0, -22.0, 13.0),
        (80.0, -21.0, 12.0), (-78.0, 22.0, 12.0), (-34.0, 22.0, 13.0),
        (8.0, 22.0, 12.0), (40.0, 21.0, 12.0), (80.0, 22.0, 13.0),
        (96.0, -30.0, 14.0), (96.0, 30.0, 14.0), (142.0, -24.0, 13.0),
        (142.0, 24.0, 13.0), (150.0, 0.0, 15.0), (83.0, -19.0, 11.0),
        (83.0, 19.0, 11.0), (-150.0, 18.0, 12.0), (-150.0, -18.0, 12.0),
        (118.0, -38.0, 14.0), (118.0, 38.0, 14.0),
    ]
    for px, pz, ph in palms:
        _add_palm(out, px, pz, ph)

    trees = [
        (-120.0, -50.0, 8.5), (-80.0, -51.0, 7.5), (-25.0, -50.0, 8.0),
        (22.0, -50.0, 7.8), (68.0, -51.0, 8.2), (108.0, -57.0, 7.4),
        (155.0, -44.0, 7.8), (-120.0, 50.0, 7.8), (-70.0, 50.0, 8.2),
        (-15.0, 50.0, 7.6), (35.0, 50.0, 8.0), (75.0, 50.0, 7.4),
        (112.0, 56.0, 7.8), (160.0, 44.0, 7.6), (190.0, -12.0, 8.0),
        (-162.0, -42.0, 7.6), (-192.0, 24.0, 8.2),
    ]
    for tx, tz, th in trees:
        _add_tree(out, tx, tz, th, 2.9 + (int(abs(tx)) % 3) * 0.3)

    for bx, bz, bs in (
        (-24.0, -17.4, 0.9), (-12.0, -17.4, 0.7), (10.0, -17.4, 0.8),
        (48.0, -17.4, 0.8), (72.0, -17.4, 0.9), (-24.0, 17.4, 0.8),
        (10.0, 17.4, 0.9), (55.0, 17.4, 0.8), (95.0, -17.5, 0.9),
        (95.0, 17.5, 0.9), (148.0, -12.0, 0.8), (148.0, 12.0, 0.8),
    ):
        _bush(out, bx, bz, bs)

    # ------------------------------------------------------------------
    # Farolas, postes y mobiliario urbano.
    # ------------------------------------------------------------------
    for i, lx in enumerate(
        (-226.0, -192.0, -158.0, -124.0, -90.0, -56.0, -22.0,
         12.0, 46.0, 80.0)
    ):
        side = 1 if i % 2 == 0 else -1
        _add_streetlight(out, lx, side * 13.6, side=side)

    pole_xs = [-220.0, -180.0, -140.0, -100.0, -60.0, -20.0,
               20.0, 60.0, 100.0]
    wire_y = None
    for i, px in enumerate(pole_xs):
        wire_y = _add_power_pole(out, px, 14.8)
        if i > 0:
            _add_wire(out, pole_xs[i - 1], px, 14.8, wire_y)

    _add_hydrant(out, -62.0, -14.6)
    _add_hydrant(out, 26.0, 14.6)
    _add_hydrant(out, 112.0, -14.6)
    _trash_bin(out, -28.0, -15.0)
    _trash_bin(out, 34.0, 15.0)
    _trash_bin(out, 100.0, 15.2)
    _mailbox(out, 68.0, -14.2)

    # Carteles verdes de "GROVE ST".
    for sx, sz in ((-196.0, 14.6), (92.0, 14.6)):
        _cyl(out, sx, sz, 0.12, 5.0, "5B5B5B")
        _box(out, sx, 5.10, sz, 3.4, 0.95, 0.12, GREEN_SIGN)
        _text(out, sx, 5.04, sz + 0.08, "GROVE ST", GREEN_TEXT,
              yaw=0.0, scale=(1.0, 1.0, 1.0))

    # ------------------------------------------------------------------
    # Spawns, custards y objetos de juego.
    # ------------------------------------------------------------------
    out.append(S.make_spawn("spawn_a", 115.0, -4.0, y=0.0, yaw=270.0))
    out.append(S.make_spawn("spawn_b", -196.0, 14.2, y=0.0, yaw=90.0))
    for cx_, cz_, yaw in (
        (bulb_x, 0.0, 90.0),
        (-6.5, -25.0, 0.0),
        (-132.0, 0.0, 0.0),
        (-52.0, -8.0, 180.0),
        (-52.0, 8.0, 0.0),
        (18.0, -8.0, 180.0),
        (-178.0, -34.0, 180.0),
    ):
        out.append(S.MapObject("custard", [cx_, 0.0, cz_],
                               [0, yaw, 0], [1, 1, 1], {}))

    # Aplicar el centro solicitado.
    if ox or oz:
        for obj in out:
            obj.pos[0] = float(obj.pos[0]) + ox
            obj.pos[2] = float(obj.pos[2]) + oz
    return out
