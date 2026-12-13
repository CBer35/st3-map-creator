#!/usr/bin/env python3
"""Visor local para mapas personalizados de Slendytubbies 3.

Dibuja el mapa sin abrir el juego, con dos vistas:

  * ``iso``   : isométrica con caras sombreadas (útil para ver volumen).
  * ``top``   : cenital / plano (útil para comprobar la distribución).
  * ``first`` : primera persona con cámara libre (--eye, --yaw, --pitch, --fov).

Puede escribir un PNG (sin dependencias externas, usando ``zlib`` de la
biblioteca estándar) y dibujar el resultado en una terminal con color ANSI
de 24 bits. El PNG se puede abrir con cualquier visor o leer directamente
para revisar el mapa de forma visual.

Uso:
    python3 viewer.py "Grove Street.txt" --view iso --png /tmp/opencode/grove.png
    python3 viewer.py "Grove Street.txt" --view top --ansi --cols 100 --rows 42
    python3 viewer.py "Grove Street.txt" --view first --eye 60,3.2,4 --yaw 265 \
        --pitch 4 --fov 62 --ground-plane --png /tmp/opencode/grove_first.png
    python3 viewer.py --spec mapa.json --png /tmp/opencode/mapa.png --grid
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import zlib
from pathlib import Path
from typing import Any, Iterable

try:
    import st3map as S
except ImportError:  # pragma: no cover
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import st3map as S  # type: ignore

TAU = math.pi * 2.0

SKY_BG = {
    "day": ((150, 194, 230), (196, 222, 240)),
    "dusk": ((232, 156, 96), (250, 201, 137)),
    "night": ((18, 26, 40), (36, 48, 70)),
    "dark": ((10, 12, 16), (22, 26, 34)),
}

DEFAULT_COLORS = {
    "block": "C9C4B8",
    "cylinder": "BDB8AC",
    "sphere": "6E9B54",
    "prism": "C6C0B4",
    "wedge": "C6C0B4",
    "barrier": "F2C94C",
    "killzone": "E05252",
    "prop": "B07CC6",
}


# ---------------------------------------------------------------------------
# Color y lienzo
# ---------------------------------------------------------------------------


def hex_rgb(value: Any, default: tuple[int, int, int] = (190, 190, 190)) -> tuple[int, int, int]:
    if not isinstance(value, str):
        return default
    s = value.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) != 6:
        return default
    try:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except ValueError:
        return default


def shade(rgb: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c * factor))) for c in rgb)  # type: ignore[return-value]


def mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


class Canvas:
    """Lienzo RGB de 8 bits con relleno de polígonos y degradados."""

    __slots__ = ("w", "h", "px")

    def __init__(self, w: int, h: int, bg: tuple[int, int, int] = (0, 0, 0)) -> None:
        self.w = max(1, int(w))
        self.h = max(1, int(h))
        self.px = bytearray(bytes(bg) * (self.w * self.h))

    def fill_vgradient(self, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> None:
        for y in range(self.h):
            color = mix(top, bottom, y / max(1, self.h - 1))
            self.px[y * self.w * 3:(y + 1) * self.w * 3] = bytes(color) * self.w

    def _span(self, y: int, x0: int, x1: int, rgb: tuple[int, int, int], alpha: int = 255) -> None:
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(rgb) * n
            return
        a = alpha / 255.0
        r, g, b = rgb
        px = self.px
        for i in range(n):
            j = base + i * 3
            px[j] = int(px[j] + (r - px[j]) * a)
            px[j + 1] = int(px[j + 1] + (g - px[j + 1]) * a)
            px[j + 2] = int(px[j + 2] + (b - px[j + 2]) * a)

    def overlay_vgradient(self, y0: float, y1: float, rgb: tuple[int, int, int],
                          alpha_top: float, alpha_bottom: float) -> None:
        """Superpone un degradado vertical de opacidad sin bandas."""
        ya = max(0, int(y0))
        yb = min(self.h, int(y1))
        span = max(1.0, float(y1) - float(y0))
        r, g, b = rgb
        px = self.px
        for y in range(ya, yb):
            t = (y - float(y0)) / span
            a = (alpha_top + (alpha_bottom - alpha_top) * t) / 255.0
            if a <= 0.0:
                continue
            if a > 1.0:
                a = 1.0
            base = y * self.w * 3
            for j in range(base, base + self.w * 3, 3):
                px[j] = int(px[j] + (r - px[j]) * a)
                px[j + 1] = int(px[j + 1] + (g - px[j + 1]) * a)
                px[j + 2] = int(px[j + 2] + (b - px[j + 2]) * a)

    def fill_poly(self, points: Iterable[tuple[float, float]], rgb: tuple[int, int, int], alpha: int = 255) -> None:
        pts = list(points)
        n = len(pts)
        if n < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs: list[float] = []
            j = n - 1
            for i in range(n):
                yi = pts[i][1]
                yj = pts[j][1]
                if (yi <= yc < yj) or (yj <= yc < yi):
                    xi = pts[i][0]
                    xj = pts[j][0]
                    t = (yc - yi) / (yj - yi)
                    xs.append(xi + t * (xj - xi))
                j = i
            if len(xs) < 2:
                continue
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = int(math.ceil(xs[k] - 0.5))
                xb = int(math.floor(xs[k + 1] - 0.5))
                if xb >= xa:
                    self._span(y, xa, xb, rgb, alpha)

    def fill_rect(self, x0: float, y0: float, x1: float, y1: float, rgb: tuple[int, int, int], alpha: int = 255) -> None:
        xa, xb = sorted((x0, x1))
        ya, yb = sorted((y0, y1))
        for y in range(max(0, int(ya)), min(self.h - 1, int(yb)) + 1):
            self._span(y, int(xa), int(xb), rgb, alpha)

    def fill_circle(
        self,
        cx: float,
        cy: float,
        radius: float,
        rgb: tuple[int, int, int],
        alpha: int = 255,
        highlight: tuple[int, int, int] | None = None,
    ) -> None:
        if radius <= 0.25:
            return
        y0 = max(0, int(math.floor(cy - radius)))
        y1 = min(self.h - 1, int(math.ceil(cy + radius)))
        r2 = radius * radius
        for y in range(y0, y1 + 1):
            dy = (y + 0.5) - cy
            inner = r2 - dy * dy
            if inner <= 0:
                continue
            dx = math.sqrt(inner)
            self._span(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), rgb, alpha)
        if highlight is not None:
            hr = radius * 0.52
            self.fill_circle(cx - radius * 0.28, cy - radius * 0.30, hr, highlight, alpha=170)

    def line(self, x0: float, y0: float, x1: float, y1: float, rgb: tuple[int, int, int], alpha: int = 255, width: float = 1.0) -> None:
        dx = x1 - x0
        dy = y1 - y0
        steps = max(1, int(max(abs(dx), abs(dy))))
        half = max(0.0, width - 1.0) / 2.0
        for i in range(steps + 1):
            t = i / steps
            x = x0 + dx * t
            y = y0 + dy * t
            if half <= 0:
                self._span(int(y), int(x), int(x), rgb, alpha)
            else:
                self.fill_rect(x - half, y - half, x + half, y + half, rgb, alpha)

    def resolved(self) -> "Canvas":
        return self


# ---------------------------------------------------------------------------
# Tipografía 5x7 para etiquetas de depuración
# ---------------------------------------------------------------------------

_FONT_ROWS = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "11111 00100 00100 00100 00100 00100 11111",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
    "-": "00000 00000 00000 11111 00000 00000 00000",
    "'": "00100 00100 00000 00000 00000 00000 00000",
    ".": "00000 00000 00000 00000 00000 00110 00110",
    ",": "00000 00000 00000 00000 00110 00110 00100",
    ":": "00000 00110 00110 00000 00110 00110 00000",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    "/": "00001 00010 00010 00100 01000 01000 10000",
    "&": "01100 10010 10100 01000 10101 10010 01101",
    "(": "00010 00100 01000 01000 01000 00100 00010",
    ")": "01000 00100 00010 00010 00010 00100 01000",
}
_FONT = {ch: [row for row in rows.split()] for ch, rows in _FONT_ROWS.items()}


def draw_text(
    canvas: Canvas,
    text: str,
    x: float,
    y: float,
    scale: int,
    rgb: tuple[int, int, int],
    *,
    outline: tuple[int, int, int] | None = (18, 18, 20),
) -> tuple[int, int]:
    """Dibuja texto con la tipografía 5x7. Devuelve (ancho, alto) en píxeles."""
    scale = max(1, int(scale))
    text = str(text).upper()
    px_w = 6 * scale
    px_h = 7 * scale
    total_w = max(0, len(text) * px_w - scale)
    if outline is not None:
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            _draw_text_raw(canvas, text, x + ox, y + oy, scale, outline, px_w, px_h)
    _draw_text_raw(canvas, text, x, y, scale, rgb, px_w, px_h)
    return total_w, px_h


def _draw_text_raw(
    canvas: Canvas,
    text: str,
    x: float,
    y: float,
    scale: int,
    rgb: tuple[int, int, int],
    px_w: int,
    px_h: int,
) -> None:
    for ci, ch in enumerate(text):
        rows = _FONT.get(ch)
        if rows is None:
            rows = _FONT["?"] if "?" in _FONT else _FONT[" "]
        base_x = x + ci * px_w
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    canvas.fill_rect(
                        base_x + rx * scale,
                        y + ry * scale,
                        base_x + rx * scale + scale - 1,
                        y + ry * scale + scale - 1,
                        rgb,
                    )


# ---------------------------------------------------------------------------
# Cámara / proyección
# ---------------------------------------------------------------------------


class Camera:
    def __init__(
        self,
        view: str,
        width: int,
        height: int,
        bbox: dict[str, list[float]],
        *,
        center: tuple[float, float] | None = None,
        zoom: float = 1.0,
        eye: tuple[float, float, float] | None = None,
        yaw: float = 0.0,
        pitch: float = 0.0,
        fov: float = 72.0,
    ) -> None:
        self.view = view
        self.w = width
        self.h = height
        mn, mx = bbox["min"], bbox["max"]
        minx, maxx = float(mn[0]), float(mx[0])
        minz, maxz = float(mn[2]), float(mx[2])
        maxy = max(1.0, float(mx[1]))
        self.near = 0.12

        if view == "first":
            if eye is None:
                eye = (
                    (minx + maxx) / 2.0,
                    1.7,
                    maxz + 14.0,
                )
            self.eye = (float(eye[0]), float(eye[1]), float(eye[2]))
            yr = math.radians(float(yaw))
            pr = math.radians(float(pitch))
            sy, cy = math.sin(yr), math.cos(yr)
            sp, cp = math.sin(pr), math.cos(pr)
            # forward, right y up de la cámara (yaw 0 mira hacia +Z).
            self.fwd = (sy * cp, -sp, cy * cp)
            self.right = (-cy, 0.0, sy)
            self.up = (sy * sp, cp, cy * sp)
            self.fov = max(20.0, min(120.0, float(fov)))
            self.focal = (height / 2.0) / math.tan(math.radians(self.fov) / 2.0)
            self.scale = self.focal
            return

        if view == "top":
            cx = (minx + maxx) / 2.0 if center is None else center[0]
            cz = (minz + maxz) / 2.0 if center is None else center[1]
            spanx = max(1.0, maxx - minx)
            spanz = max(1.0, maxz - minz)
            scale = min((width * 0.94) / spanx, (height * 0.94) / spanz) * zoom
            self.scale = scale
            self.cx = cx
            self.cz = cz
        else:
            us: list[float] = []
            vs: list[float] = []
            for x in (minx, maxx):
                for y in (0.0, maxy):
                    for z in (minz, maxz):
                        u, v = self._iso_uv(x, y, z)
                        us.append(u)
                        vs.append(v)
            umin, umax = min(us), max(us)
            vmin, vmax = min(vs), max(vs)
            ucx = (umin + umax) / 2.0
            vcy = (vmin + vmax) / 2.0
            spanu = max(1.0, umax - umin)
            spanv = max(1.0, vmax - vmin)
            scale = min((width * 0.92) / spanu, (height * 0.92) / spanv) * zoom
            self.scale = scale
            if center is not None:
                ucx, vcy = self._iso_uv(center[0], 0.0, center[1])
            self.ucx = ucx
            self.vcy = vcy

    @staticmethod
    def _iso_uv(x: float, y: float, z: float) -> tuple[float, float]:
        return (x - z) * 0.8660254037844386, (x + z) * 0.5 - y

    def to_camera(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        dx = x - self.eye[0]
        dy = y - self.eye[1]
        dz = z - self.eye[2]
        rx, ry, rz = self.right
        ux, uy, uz = self.up
        fx, fy, fz = self.fwd
        return (
            dx * rx + dy * ry + dz * rz,
            dx * ux + dy * uy + dz * uz,
            dx * fx + dy * fy + dz * fz,
        )

    def project_cam(self, cx: float, cy: float, cz: float) -> tuple[float, float]:
        z = max(self.near, cz)
        return (
            self.w / 2.0 + self.focal * cx / z,
            self.h / 2.0 - self.focal * cy / z,
        )

    def project(self, x: float, y: float, z: float) -> tuple[float, float]:
        if self.view == "first":
            return self.project_cam(*self.to_camera(x, y, z))
        if self.view == "top":
            sx = (x - self.cx) * self.scale + self.w / 2.0
            sy = (z - self.cz) * self.scale + self.h / 2.0
            return sx, sy
        u, v = self._iso_uv(x, y, z)
        sx = (u - self.ucx) * self.scale + self.w / 2.0
        sy = (v - self.vcy) * self.scale + self.h / 2.0
        return sx, sy

    def depth(self, x: float, y: float, z: float) -> float:
        if self.view == "first":
            dx = x - self.eye[0]
            dy = y - self.eye[1]
            dz = z - self.eye[2]
            return -math.sqrt(dx * dx + dy * dy + dz * dz)
        if self.view == "top":
            return y
        return x + y + z


# ---------------------------------------------------------------------------
# Conversión de objetos a geometría
# ---------------------------------------------------------------------------


def _yaw_of(obj: Any) -> float:
    return math.radians(float(obj.rot[1])) if len(obj.rot) > 1 else 0.0


def _rotate_y(lx: float, lz: float, yaw: float) -> tuple[float, float]:
    c, s = math.cos(yaw), math.sin(yaw)
    return lx * c + lz * s, -lx * s + lz * c


def _box_corners(obj: Any) -> list[tuple[float, float, float]]:
    hx = abs(float(obj.scale[0])) / 2.0
    hy = abs(float(obj.scale[1])) / 2.0
    hz = abs(float(obj.scale[2])) / 2.0
    px, py, pz = (float(v) for v in obj.pos[:3])
    yaw = _yaw_of(obj)
    corners: list[tuple[float, float, float]] = []
    for sy in (-1, 1):
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            lx, lz = _rotate_y(sx * hx, sz * hz, yaw)
            corners.append((px + lx, py + sy * hy, pz + lz))
    # índices: 0..3 abajo (-y), 4..7 arriba (+y), orden (-,-),(+,-),(+,+),(-,+)
    return corners


def _box_faces(obj: Any) -> list[tuple[list[tuple[float, float, float]], tuple[float, float, float]]]:
    c = _box_corners(obj)
    yaw = _yaw_of(obj)

    def rot_n(nx: float, nz: float) -> tuple[float, float, float]:
        rx = nx * math.cos(yaw) + nz * math.sin(yaw)
        rz = -nx * math.sin(yaw) + nz * math.cos(yaw)
        return (rx, 0.0, rz)

    return [
        ([c[4], c[5], c[6], c[7]], (0.0, 1.0, 0.0)),  # arriba
        ([c[3], c[2], c[6], c[7]], rot_n(0.0, 1.0)),   # +Z
        ([c[1], c[0], c[4], c[5]], rot_n(0.0, -1.0)),  # -Z
        ([c[2], c[1], c[5], c[6]], rot_n(1.0, 0.0)),   # +X
        ([c[0], c[3], c[7], c[4]], rot_n(-1.0, 0.0)),  # -X
        ([c[0], c[1], c[2], c[3]], (0.0, -1.0, 0.0)),  # abajo
    ]


def _prism_faces(obj: Any, sides: int = 12) -> list[tuple[list[tuple[float, float, float]], tuple[float, float, float]]]:
    px, py, pz = (float(v) for v in obj.pos[:3])
    rx = abs(float(obj.scale[0])) / 2.0
    rz = abs(float(obj.scale[2])) / 2.0
    hy = abs(float(obj.scale[1])) / 2.0
    yaw = _yaw_of(obj)
    bottom: list[tuple[float, float, float]] = []
    top: list[tuple[float, float, float]] = []
    for i in range(sides):
        ang = TAU * i / sides
        lx, lz = math.cos(ang) * rx, math.sin(ang) * rz
        wx, wz = _rotate_y(lx, lz, yaw)
        bottom.append((px + wx, py - hy, pz + wz))
        top.append((px + wx, py + hy, pz + wz))
    faces: list[tuple[list[tuple[float, float, float]], tuple[float, float, float]]] = [(top, (0.0, 1.0, 0.0))]
    for i in range(sides):
        j = (i + 1) % sides
        ang = TAU * (i + 0.5) / sides
        nx, nz = math.cos(ang), math.sin(ang)
        wx, wz = _rotate_y(nx, nz, yaw)
        faces.append(([bottom[i], bottom[j], top[j], top[i]], (wx, 0.0, wz)))
    return faces


_TEX_COLOR_CACHE: dict[str, tuple[int, int, int] | None] = {}


def _texture_color(name: Any) -> tuple[int, int, int] | None:
    """Color medio de una textura natural, para que el render la insinúe.

    Los assets guardan las texturas en espacio lineal; para la previsualización
    se aplica una corrección gamma aproximada, si no todo se ve ennegrecido.
    """
    key = str(name or "").strip().lower()
    if not key:
        return None
    if key in _TEX_COLOR_CACHE:
        return _TEX_COLOR_CACHE[key]
    rgb: tuple[int, int, int] | None = None
    try:
        import texture_catalog as T  # import perezoso
        item = T.get(key)
        if item and item.get("avg"):
            rgb = hex_rgb(str(item["avg"]))
    except Exception:  # pragma: no cover - el render no debe fallar por esto
        rgb = None
    if rgb is not None:
        # Corrige el brillo (gamma) sin lavar la saturación: la hierba sigue
        # verde y la madera marrón, en vez de gris claro.
        r, g, b = rgb
        lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
        if lum > 0.01:
            target = (lum / 255.0) ** (1.0 / 2.2) * 255.0
            scale = target / lum
            rgb = tuple(  # type: ignore[assignment]
                max(0, min(255, int(round(c * scale)))) for c in (r, g, b)
            )
    _TEX_COLOR_CACHE[key] = rgb
    return rgb


def _color_of(obj: Any) -> tuple[int, int, int]:
    settings = obj.settings or {}
    raw = settings.get("col") or settings.get("color")
    if raw:
        return hex_rgb(raw)
    tex = settings.get("tex") or settings.get("texture") or settings.get("textura")
    if tex:
        rgb = _texture_color(tex)
        if rgb is not None:
            return rgb
    if obj.type.startswith("prop:"):
        return hex_rgb(DEFAULT_COLORS["prop"])
    return hex_rgb(DEFAULT_COLORS.get(obj.type, "C9C4B8"))


def _clip_near_cam(
    points: list[tuple[float, float, float]], near: float
) -> list[tuple[float, float, float]]:
    """Recorta un polígono en espacio de cámara contra el plano z=near."""
    if not points:
        return []
    out: list[tuple[float, float, float]] = []
    n = len(points)
    for i in range(n):
        cur = points[i]
        nxt = points[(i + 1) % n]
        cur_in = cur[2] >= near
        nxt_in = nxt[2] >= near
        if cur_in:
            out.append(cur)
        if cur_in != nxt_in:
            t = (near - cur[2]) / (nxt[2] - cur[2])
            out.append((
                cur[0] + (nxt[0] - cur[0]) * t,
                cur[1] + (nxt[1] - cur[1]) * t,
                near,
            ))
    return out


def _draw_object(
    canvas: Canvas,
    cam: Camera,
    obj: Any,
    *,
    view: str,
    base_alpha: int = 255,
) -> None:
    t = obj.type
    color = _color_of(obj)
    if t in ("sphere",):
        px, py, pz = (float(v) for v in obj.pos[:3])
        radius = abs(float(obj.scale[0])) / 2.0
        if view == "first":
            cx, cy, cz = cam.to_camera(px, py, pz)
            if cz <= cam.near:
                return
            sx, sy = cam.project_cam(cx, cy, cz)
            r = max(0.8, radius * cam.focal / cz)
        else:
            sx, sy = cam.project(px, py, pz)
            r = max(0.6, radius * (cam.scale if view == "top" else cam.scale * 0.92))
        canvas.fill_circle(sx, sy, r, color, base_alpha, highlight=shade(color, 1.35))
        return
    if t in ("cylinder",):
        faces = _prism_faces(obj, sides=14)
    else:
        faces = _box_faces(obj)

    light_dir = (0.38, 0.86, 0.34)
    for points, normal in faces:
        if view == "first":
            # Descarta caras traseras y pinta el resto con recorte de cercanía.
            cxw = sum(p[0] for p in points) / len(points)
            cyw = sum(p[1] for p in points) / len(points)
            czw = sum(p[2] for p in points) / len(points)
            vx = cam.eye[0] - cxw
            vy = cam.eye[1] - cyw
            vz = cam.eye[2] - czw
            if normal[0] * vx + normal[1] * vy + normal[2] * vz <= 0.0:
                continue
            cam_pts = [cam.to_camera(*p) for p in points]
            cam_pts = _clip_near_cam(cam_pts, cam.near)
            if len(cam_pts) < 3:
                continue
            proj = [cam.project_cam(*p) for p in cam_pts]
        else:
            if view == "top":
                if normal[1] < 0.2 and abs(normal[0]) < 0.2 and abs(normal[2]) < 0.2:
                    continue
                if normal[1] < 0.2:
                    continue
            else:
                if normal[0] + normal[1] + normal[2] <= 0.02:
                    continue
            proj = [cam.project(*p) for p in points]
        xs = [p[0] for p in proj]
        ys = [p[1] for p in proj]
        if max(xs) < -2 or min(xs) > canvas.w + 2 or max(ys) < -2 or min(ys) > canvas.h + 2:
            continue
        lum = 0.72 + 0.40 * max(0.0, normal[0] * light_dir[0] + normal[1] * light_dir[1] + normal[2] * light_dir[2])
        canvas.fill_poly(proj, shade(color, lum), base_alpha)


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------


GROUND_COLORS = {
    "grass": (86, 128, 58),
    "grass2": (108, 137, 74),
    "sand": (211, 192, 145),
    "snow": (232, 238, 243),
}


def _ground_color(mapa: Any) -> tuple[int, int, int] | None:
    tex = str((mapa.ground or {}).get("texture", "none")).lower()
    return GROUND_COLORS.get(tex)


def _draw_ground_plane(canvas: Canvas, cam: Camera, mapa: Any, view: str) -> None:
    color = _ground_color(mapa)
    if color is None:
        return
    size = float((mapa.ground or {}).get("size", 600) or 600)
    half = max(220.0, size / 2.0 + 40.0)
    if view == "first":
        half = 1400.0
    corners = [(-half, 0.0, -half), (half, 0.0, -half), (half, 0.0, half), (-half, 0.0, half)]
    if view == "first":
        cam_pts = [cam.to_camera(*c) for c in corners]
        cam_pts = _clip_near_cam(cam_pts, cam.near)
        if len(cam_pts) < 3:
            return
        proj = [cam.project_cam(*p) for p in cam_pts]
    else:
        proj = [cam.project(*c) for c in corners]
    canvas.fill_poly(proj, shade(color, 0.94))


def _map_bbox(mapa: Any) -> dict[str, list[float]]:
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for obj in mapa.objects:
        if obj.type in ("text", "light", "spawn_a", "spawn_b", "custard", "shop"):
            continue
        if obj.type.startswith("prop:"):
            pass
        if not obj.scale or all(abs(float(v)) < 1e-6 for v in obj.scale):
            continue
        xs.append(float(obj.pos[0]))
        ys.append(float(obj.pos[1]))
        zs.append(float(obj.pos[2]))
    if not xs:
        xs, ys, zs = [0.0, 10.0], [0.0, 2.0], [0.0, 10.0]
    # Incluye la extensión de los objetos grandes (suelos, tableros) además del centro.
    minx = min(xs)
    maxx = max(xs)
    minz = min(zs)
    maxz = max(zs)
    for obj in mapa.objects:
        if obj.type in ("text", "light", "spawn_a", "spawn_b", "custard", "shop"):
            continue
        hx = abs(float(obj.scale[0])) / 2.0
        hz = abs(float(obj.scale[2])) / 2.0
        yaw = _yaw_of(obj)
        ex = abs(hx * math.cos(yaw)) + abs(hz * math.sin(yaw))
        ez = abs(hx * math.sin(yaw)) + abs(hz * math.cos(yaw))
        minx = min(minx, float(obj.pos[0]) - ex)
        maxx = max(maxx, float(obj.pos[0]) + ex)
        minz = min(minz, float(obj.pos[2]) - ez)
        maxz = max(maxz, float(obj.pos[2]) + ez)
    maxy = max([0.5] + [float(o.pos[1]) + abs(float(o.scale[1])) / 2.0 for o in mapa.objects if o.type not in ("text", "light")])
    return {"min": [minx, 0.0, minz], "max": [maxx, maxy, maxz]}


def render_map(
    mapa: Any,
    *,
    view: str = "iso",
    width: int = 1200,
    height: int = 800,
    center: tuple[float, float] | None = None,
    zoom: float = 1.0,
    labels: bool = True,
    markers: bool = True,
    grid: bool = False,
    extra_labels: Iterable[tuple[float, float, str]] = (),
    title: bool = True,
    eye: tuple[float, float, float] | None = None,
    yaw: float = 0.0,
    pitch: float = 0.0,
    fov: float = 72.0,
    lights: bool = True,
    ground_plane: bool = False,
) -> Canvas:
    view = view.lower()
    if view not in ("iso", "top", "first"):
        raise ValueError("view debe ser 'iso', 'top' o 'first'")
    width = max(80, min(4096, int(width)))
    height = max(60, min(4096, int(height)))
    bbox = _map_bbox(mapa)
    bg = SKY_BG.get(str(mapa.sky), SKY_BG["day"])
    if view == "top":
        canvas = Canvas(width, height, (234, 230, 220))
        canvas.fill_vgradient((238, 235, 226), (222, 218, 208))
    else:
        canvas = Canvas(width, height, bg[0])
        canvas.fill_vgradient(bg[0], bg[1])
    cam = Camera(view, width, height, bbox, center=center, zoom=zoom,
                 eye=eye, yaw=yaw, pitch=pitch, fov=fov)

    if ground_plane:
        _draw_ground_plane(canvas, cam, mapa, view)

    geometry: list[tuple[tuple[float, float, float], Any]] = []
    flat: list[tuple[tuple[float, float, float], Any]] = []
    markers_list: list[Any] = []
    texts: list[Any] = []

    for obj in mapa.objects:
        t = obj.type
        if t in ("text",):
            texts.append(obj)
            continue
        if t in ("light", "spawn_a", "spawn_b", "custard", "shop", "barrier", "killzone"):
            if t in ("spawn_a", "spawn_b", "custard", "shop"):
                markers_list.append(obj)
            else:
                geometry.append((_depth_key(cam, obj), obj))
            continue
        if t.startswith("prop:"):
            # se dibuja como caja unitaria; el catálogo real no está disponible
            geometry.append((_depth_key(cam, obj), obj))
            continue
        if t not in ("block", "cylinder", "sphere", "prism", "wedge"):
            continue
        top_y = float(obj.pos[1]) + abs(float(obj.scale[1])) / 2.0
        key = _depth_key(cam, obj)
        if top_y <= 1.6:
            flat.append((key, obj))
        else:
            geometry.append((key, obj))

    # Primero el suelo (losas finas), por altura y profundidad.
    flat.sort(key=lambda item: (float(item[1].pos[1]) + abs(float(item[1].scale[1])) / 2.0, item[0]))
    for _, obj in flat:
        _draw_object(canvas, cam, obj, view=view)

    # Después los volúmenes, de atrás hacia delante.
    geometry.sort(key=lambda item: item[0])
    for _, obj in geometry:
        alpha = 170 if obj.type in ("barrier", "killzone") else 255
        _draw_object(canvas, cam, obj, view=view, base_alpha=alpha)

    # Marcadores de juego.
    if markers:
        for obj in markers_list:
            _draw_marker(canvas, cam, obj, view=view)

    # Luces como halos suaves.
    for obj in mapa.objects if lights else ():
        if obj.type != "light":
            continue
        rng = float((obj.settings or {}).get("range", 10.0))
        color = hex_rgb((obj.settings or {}).get("col"), (255, 235, 170))
        sx, sy = cam.project(float(obj.pos[0]), float(obj.pos[1]), float(obj.pos[2]))
        if view == "first":
            dx = float(obj.pos[0]) - cam.eye[0]
            dy = float(obj.pos[1]) - cam.eye[1]
            dz = float(obj.pos[2]) - cam.eye[2]
            dist = max(6.0, math.sqrt(dx * dx + dy * dy + dz * dz))
            r = max(3.0, min(110.0, rng * cam.focal / dist * 0.55))
        else:
            r = max(4.0, min(90.0, rng * cam.scale * 0.9))
        for k in range(3, 0, -1):
            canvas.fill_circle(sx, sy, r * k / 3.0, color, alpha=14)

    # Rejilla de referencia.
    if grid and view != "first":
        _draw_grid(canvas, cam, bbox, view)

    # Etiquetas de texto y etiquetas extra.  Los carteles double-sided se
    # agrupan para no pintar el mismo texto dos veces encima.
    if labels:
        boxes: list[tuple[float, float, float, float]] = []
        for cluster in _text_clusters_from_objects(texts):
            sx, sy = cam.project(cluster["x"], cluster["y"], cluster["z"])
            scale = 2 if cluster["scale"] >= 1.5 and len(cluster["text"]) <= 16 else 1
            _label(canvas, cluster["text"], sx, sy, scale,
                   hex_rgb(cluster.get("color"), (255, 238, 150)), boxes)
        for x, z, text in extra_labels:
            sx, sy = cam.project(float(x), 0.5, float(z))
            _label(canvas, text, sx, sy, 2, (120, 240, 255), boxes)

    if title:
        _draw_title(canvas, mapa, view, bbox)

    return canvas


def _depth_key(cam: Camera, obj: Any) -> float:
    return cam.depth(float(obj.pos[0]), float(obj.pos[1]), float(obj.pos[2]))


def _label(
    canvas: Canvas,
    text: str,
    sx: float,
    sy: float,
    scale: int,
    color: tuple[int, int, int],
    boxes: list[tuple[float, float, float, float]] | None = None,
) -> None:
    """Dibuja una etiqueta evitando solaparse con las ya colocadas."""
    text = text[:28]
    scale = max(1, int(scale))
    tw = max(0, len(text) * 6 * scale - scale)
    th = 7 * scale
    bx0 = sx - 4
    by0 = sy - th - 5
    bx1 = sx + tw + 4
    by1 = sy + 3

    if boxes is not None:
        # Empuja la etiqueta hacia arriba (o abajo) hasta encontrar hueco.
        for _ in range(10):
            hit = None
            for (ax0, ay0, ax1, ay1) in boxes:
                if bx0 < ax1 and bx1 > ax0 and by0 < ay1 and by1 > ay0:
                    hit = (ax0, ay0, ax1, ay1)
                    break
            if hit is None:
                break
            shift = (hit[3] - by0) + 3
            if by0 - shift > 2:
                by0 -= shift
                by1 -= shift
            else:
                by0 = hit[3] + 3
                by1 = by0 + th + 8
        boxes.append((bx0, by0, bx1, by1))

    canvas.fill_rect(bx0, by0, bx1, by1, (20, 20, 24), alpha=165)
    draw_text(canvas, text, sx, by0 + 2, scale, color)


def _text_clusters_from_objects(objects: Iterable[Any], distance: float = 4.0) -> list[dict[str, Any]]:
    """Agrupa textos iguales y cercanos (p. ej. las dos caras de un cartel)."""
    clusters: list[dict[str, Any]] = []
    for obj in objects:
        text = str((obj.settings or {}).get("text", "")).strip()
        if not text:
            continue
        x = float(obj.pos[0])
        z = float(obj.pos[2])
        y = float(obj.pos[1])
        color = (obj.settings or {}).get("col")
        scale = max((abs(float(v)) for v in (obj.scale or [1, 1, 1])), default=1.0)
        found = None
        for cluster in clusters:
            if cluster["text"].lower() != text.lower():
                continue
            if abs(cluster["x"] - x) <= distance and abs(cluster["z"] - z) <= distance:
                found = cluster
                break
        if found is None:
            clusters.append({
                "text": text, "x": x, "y": y, "z": z,
                "sx": x, "sz": z, "n": 1,
                "color": color, "scale": scale,
            })
        else:
            found["n"] += 1
            found["sx"] += x
            found["sz"] += z
            found["x"] = found["sx"] / found["n"]
            found["z"] = found["sz"] / found["n"]
            found["y"] = max(found["y"], y)
            found["scale"] = max(found["scale"], scale)
            if not found.get("color") and color:
                found["color"] = color
    return clusters


def _draw_marker(canvas: Canvas, cam: Camera, obj: Any, *, view: str) -> None:
    x, y, z = (float(v) for v in obj.pos[:3])
    sx, sy = cam.project(x, y, z)
    if obj.type == "spawn_a":
        canvas.fill_circle(sx, sy, 11, (30, 160, 60), 120)
        canvas.fill_circle(sx, sy, 10, (30, 200, 80), 230)
        draw_text(canvas, "A", sx - 5, sy - 7, 2, (255, 255, 255))
    elif obj.type == "spawn_b":
        canvas.fill_circle(sx, sy, 11, (30, 90, 200), 120)
        canvas.fill_circle(sx, sy, 10, (50, 130, 240), 230)
        draw_text(canvas, "B", sx - 5, sy - 7, 2, (255, 255, 255))
    elif obj.type == "custard":
        canvas.fill_circle(sx, sy, 6, (250, 235, 245), 180)
        canvas.fill_circle(sx, sy, 5, (240, 170, 40), 240)
    elif obj.type == "shop":
        canvas.fill_rect(sx - 7, sy - 7, sx + 7, sy + 7, (250, 220, 60), 240)
        canvas.fill_rect(sx - 4, sy - 4, sx + 4, sy + 4, (120, 90, 20), 240)


def _draw_grid(canvas: Canvas, cam: Camera, bbox: dict[str, list[float]], view: str) -> None:
    minx = int(math.floor(bbox["min"][0] / 20.0) * 20)
    maxx = int(math.ceil(bbox["max"][0] / 20.0) * 20)
    minz = int(math.floor(bbox["min"][2] / 20.0) * 20)
    maxz = int(math.ceil(bbox["max"][2] / 20.0) * 20)
    color = (255, 255, 255) if view == "iso" else (90, 90, 90)
    alpha = 46 if view == "iso" else 40
    x = minx
    while x <= maxx:
        p0 = cam.project(x, 0.02, minz)
        p1 = cam.project(x, 0.02, maxz)
        canvas.line(p0[0], p0[1], p1[0], p1[1], color, alpha=alpha, width=1.0)
        x += 20
    z = minz
    while z <= maxz:
        p0 = cam.project(minx, 0.02, z)
        p1 = cam.project(maxx, 0.02, z)
        canvas.line(p0[0], p0[1], p1[0], p1[1], color, alpha=alpha, width=1.0)
        z += 20
    # Brújula y barra de escala.
    canvas.fill_circle(canvas.w - 46, 40, 25, (10, 12, 16), 190)
    draw_text(canvas, "N", canvas.w - 54, 20, 2, (255, 255, 255))
    scale = cam.scale
    length = 10.0 * scale
    x0, y0 = 24, canvas.h - 28
    canvas.fill_rect(x0 - 3, y0 - 3, x0 + length + 3, y0 + 8, (15, 15, 18), 170)
    canvas.fill_rect(x0, y0 + 2, x0 + length, y0 + 3, (255, 255, 255), 230)
    canvas.fill_rect(x0, y0, x0 + 2, y0 + 6, (255, 255, 255), 230)
    canvas.fill_rect(x0 + length - 2, y0, x0 + length, y0 + 6, (255, 255, 255), 230)
    draw_text(canvas, "10M", x0 + length / 2 - 8, y0 - 16, 2, (255, 255, 255))


def _draw_title(canvas: Canvas, mapa: Any, view: str, bbox: dict[str, list[float]]) -> None:
    name = (mapa.name or "MAPA").upper()[:30]
    sub = f"{view.upper()}  SKY:{str(mapa.sky).upper()}  OBJ:{len(mapa.objects)}"
    canvas.fill_rect(14, 12, 14 + max(len(name), len(sub)) * 12 + 22, 12 + 50, (12, 14, 18), alpha=165)
    draw_text(canvas, name, 24, 20, 2, (255, 255, 255))
    draw_text(canvas, sub, 24, 42, 1, (210, 225, 235))


# ---------------------------------------------------------------------------
# PNG (sin dependencias)
# ---------------------------------------------------------------------------


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def save_png(canvas: Canvas, path: str | Path, *, level: int = 6) -> Path:
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = canvas.w, canvas.h
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]
    compressed = zlib.compress(bytes(raw), level)
    data = b"\x89PNG\r\n\x1a\n"
    data += _png_chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    data += _png_chunk(b"IDAT", compressed)
    data += _png_chunk(b"IEND", b"")
    path.write_bytes(data)
    return path


# ---------------------------------------------------------------------------
# Terminal ANSI
# ---------------------------------------------------------------------------


def _downsample(canvas: Canvas, w: int, h: int) -> list[list[tuple[int, int, int]]]:
    w = max(1, int(w))
    h = max(1, int(h))
    out: list[list[tuple[int, int, int]]] = []
    px = canvas.px
    cw, ch = canvas.w, canvas.h
    for y in range(h):
        y0 = y * ch // h
        y1 = max(y0 + 1, (y + 1) * ch // h)
        row: list[tuple[int, int, int]] = []
        for x in range(w):
            x0 = x * cw // w
            x1 = max(x0 + 1, (x + 1) * cw // w)
            r = g = b = n = 0
            for yy in range(y0, y1):
                base = (yy * cw + x0) * 3
                for _ in range(x1 - x0):
                    r += px[base]
                    g += px[base + 1]
                    b += px[base + 2]
                    base += 3
                    n += 1
            row.append((r // n, g // n, b // n))
        out.append(row)
    return out


def to_ansi(canvas: Canvas, cols: int = 100, rows: int = 44, *, truecolor: bool = True) -> str:
    cols = max(20, min(240, int(cols)))
    rows = max(10, min(120, int(rows)))
    grid = _downsample(canvas, cols, rows * 2)
    lines: list[str] = []
    for ry in range(rows):
        top = grid[ry * 2]
        bot = grid[ry * 2 + 1]
        parts: list[str] = []
        for cx in range(cols):
            tr, tg, tb = top[cx]
            br, bg, bb = bot[cx]
            if truecolor:
                parts.append(f"\x1b[38;2;{tr};{tg};{tb}m\x1b[48;2;{br};{bg};{bb}m\u2580")
            else:
                parts.append(_ansi256(tr, tg, tb, True) + _ansi256(br, bg, bb, False) + "\u2580")
        parts.append("\x1b[0m")
        lines.append("".join(parts))
    return "\n".join(lines)


def _ansi256(r: int, g: int, b: int, foreground: bool) -> str:
    # Aproximación a la paleta xterm de 256 colores.
    levels = (0, 95, 135, 175, 215, 255)
    ri = min(range(6), key=lambda i: abs(levels[i] - r))
    gi = min(range(6), key=lambda i: abs(levels[i] - g))
    bi = min(range(6), key=lambda i: abs(levels[i] - b))
    code = 16 + 36 * ri + 6 * gi + bi
    return f"\x1b[{38 if foreground else 48};5;{code}m"


# ---------------------------------------------------------------------------
# Utilidades de alto nivel
# ---------------------------------------------------------------------------


def _dedupe_texts(mapa: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    clusters = _text_clusters_from_objects([o for o in mapa.objects if o.type == "text"])
    for cluster in clusters:
        out.append({
            "text": cluster["text"],
            "pos": [round(cluster["x"], 2), round(cluster["y"], 2), round(cluster["z"], 2)],
            "color": cluster.get("color"),
            "count": cluster["n"],
        })
    return out


def render_to_file(
    mapa: Any,
    path: str | Path,
    *,
    view: str = "iso",
    width: int = 1200,
    height: int = 800,
    center: tuple[float, float] | None = None,
    zoom: float = 1.0,
    labels: bool = True,
    grid: bool = False,
    extra_labels: Iterable[tuple[float, float, str]] = (),
) -> dict[str, Any]:
    canvas = render_map(
        mapa,
        view=view,
        width=width,
        height=height,
        center=center,
        zoom=zoom,
        labels=labels,
        grid=grid,
        extra_labels=extra_labels,
    )
    png = save_png(canvas, path)
    bbox = _map_bbox(mapa)
    return {
        "ok": True,
        "png": str(png),
        "width": canvas.w,
        "height": canvas.h,
        "bytes": png.stat().st_size,
        "view": view,
        "bbox": bbox,
        "texts": _dedupe_texts(mapa),
        "object_count": len(mapa.objects),
    }


def _parse_center(value: str | None) -> tuple[float, float] | None:
    if not value:
        return None
    parts = [p for p in str(value).replace(";", ",").split(",") if p.strip()]
    if len(parts) < 2:
        raise argparse.ArgumentTypeError("--center espera 'x,z'")
    return float(parts[0]), float(parts[1])


def _parse_label(value: str) -> tuple[float, float, str]:
    parts = str(value).split(",", 2)
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("--label espera 'x,z,texto'")
    return float(parts[0]), float(parts[1]), parts[2]


def _parse_eye(value: str) -> tuple[float, float, float]:
    parts = [p for p in str(value).replace(";", ",").split(",") if p.strip()]
    if len(parts) < 3:
        raise argparse.ArgumentTypeError("--eye espera 'x,y,z'")
    return float(parts[0]), float(parts[1]), float(parts[2])


def load_map_from_args(args: argparse.Namespace) -> Any:
    if getattr(args, "spec", None):
        with open(args.spec, "r", encoding="utf-8") as fh:
            spec = json.load(fh)
        return S.build_map_from_spec(spec)
    if not getattr(args, "file", None):
        raise SystemExit("Indica un mapa .txt o usa --spec spec.json")
    path = Path(args.file).expanduser()
    if not path.exists():
        alt = S.default_maps_dir() / (str(args.file) if str(args.file).lower().endswith(".txt") else str(args.file) + ".txt")
        if alt.exists():
            path = alt
        else:
            raise SystemExit(f"No existe el mapa: {path}")
    return S.read_map(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Visor local de mapas de Slendytubbies 3")
    parser.add_argument("file", nargs="?", help="Mapa .txt (o nombre dentro de Custom Maps)")
    parser.add_argument("--spec", help="Especificación JSON en lugar de un mapa")
    parser.add_argument("--view", choices=["iso", "top", "first"], default="iso", help="Vista (por defecto iso)")
    parser.add_argument("--png", help="Ruta del PNG de salida")
    parser.add_argument("--ansi", action="store_true", help="Dibujar también en la terminal con color ANSI")
    parser.add_argument("--cols", type=int, default=100, help="Columnas para la vista ANSI")
    parser.add_argument("--rows", type=int, default=44, help="Filas para la vista ANSI")
    parser.add_argument("--width", type=int, default=1200, help="Ancho del PNG")
    parser.add_argument("--height", type=int, default=800, help="Alto del PNG")
    parser.add_argument("--zoom", type=float, default=1.0, help="Zoom (1 = ajustar al mapa)")
    parser.add_argument("--center", type=_parse_center, help="Centro de cámara 'x,z'")
    parser.add_argument("--eye", type=_parse_eye, help="Cámara en primera persona: 'x,y,z'")
    parser.add_argument("--yaw", type=float, default=0.0, help="Orientación horizontal (grados, 0 = +Z)")
    parser.add_argument("--pitch", type=float, default=0.0, help="Inclinación vertical (grados, + = mirar abajo)")
    parser.add_argument("--fov", type=float, default=72.0, help="Campo de visión vertical (grados)")
    parser.add_argument("--ground-plane", action="store_true", help="Dibuja el terreno del mapa como plano de suelo")
    parser.add_argument("--label", type=_parse_label, action="append", default=[], help="Etiqueta extra 'x,z,texto'")
    parser.add_argument("--grid", action="store_true", help="Dibujar rejilla de 20 m y escala")
    parser.add_argument("--no-labels", action="store_true", help="No dibujar los textos del mapa")
    parser.add_argument("--no-title", action="store_true", help="No dibujar el título")
    parser.add_argument("--json", action="store_true", help="Salida JSON con el resumen")
    args = parser.parse_args(argv)

    mapa = load_map_from_args(args)

    png_path = Path(args.png) if args.png else None
    if png_path is None and not args.ansi:
        safe = "".join(ch if ch.isalnum() or ch in "-_ " else "_" for ch in (mapa.name or "mapa")).strip() or "mapa"
        png_path = Path("/tmp/opencode/st3_renders") / f"{safe}_{args.view}.png"

    info: dict[str, Any] = {
        "name": mapa.name,
        "sky": mapa.sky,
        "objects": len(mapa.objects),
        "view": args.view,
        "bbox": _map_bbox(mapa),
    }
    if png_path is not None:
        canvas = render_map(
            mapa,
            view=args.view,
            width=args.width,
            height=args.height,
            center=args.center,
            zoom=args.zoom,
            labels=not args.no_labels,
            grid=args.grid,
            extra_labels=args.label,
            title=not args.no_title,
            eye=args.eye,
            yaw=args.yaw,
            pitch=args.pitch,
            fov=args.fov,
            ground_plane=args.ground_plane,
        )
        save_png(canvas, png_path)
        info["png"] = str(png_path)
        info["png_bytes"] = png_path.stat().st_size
        info["width"] = canvas.w
        info["height"] = canvas.h
        info["texts"] = _dedupe_texts(mapa)
    if args.ansi:
        cols = args.cols
        rows = args.rows
        canvas = render_map(
            mapa,
            view=args.view,
            width=max(400, cols * 6),
            height=max(240, rows * 6),
            center=args.center,
            zoom=args.zoom,
            labels=False,
            grid=args.grid,
            title=False,
            eye=args.eye,
            yaw=args.yaw,
            pitch=args.pitch,
            fov=args.fov,
            ground_plane=args.ground_plane,
        )
        print(to_ansi(canvas, cols=cols, rows=rows))

    if args.json:
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        print(f"Mapa: {info['name']}  cielo={info['sky']}  objetos={info['objects']}  vista={info['view']}")
        b = info["bbox"]
        print(f"BBox: x {b['min'][0]:.1f}..{b['max'][0]:.1f}   z {b['min'][2]:.1f}..{b['max'][2]:.1f}   altura {b['max'][1]:.1f}")
        if png_path is not None:
            print(f"PNG: {png_path} ({info['png_bytes']} bytes)")
        if info.get("texts"):
            print("Textos del mapa:")
            for t in info["texts"]:
                print(f"  - {t['text']!r} en x={t['pos'][0]} z={t['pos'][2]} (y={t['pos'][1]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
