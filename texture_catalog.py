"""Catálogo curado de texturas naturales verificadas en ST3 v0.3.6a.

Los nombres provienen de los objetos ``Texture2D`` de los assets del cliente
0.3.6a. No se incluyen mapas auxiliares (``_N``, ``_nmp``, ``Normal``,
``MetallicSmoothness``, etc.) ni texturas de interfaz/personajes.

Uso rápido::

    import texture_catalog as T
    T.search("wood")
    T.search(category="muro")
    T.is_known("WoodFloor_A")
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_DATA_PATH = Path(__file__).with_name("textures.json")
_CACHE: dict[str, Any] | None = None


def _load() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with _DATA_PATH.open("r", encoding="utf-8") as fh:
            _CACHE = json.load(fh)
    return _CACHE


def version() -> str:
    return str(_load().get("version", "0.3.6a"))


def all_textures() -> list[dict[str, Any]]:
    return list(_load().get("textures", []))


def categories() -> list[str]:
    return list(_load().get("categories", []))


def by_category() -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {cat: [] for cat in categories()}
    for item in all_textures():
        out.setdefault(str(item.get("category", "otros")), []).append(item)
    for items in out.values():
        items.sort(key=lambda it: str(it.get("name", "")).lower())
    return out


def get(name: str) -> dict[str, Any] | None:
    wanted = str(name).strip().lower()
    for item in all_textures():
        if str(item.get("name", "")).lower() == wanted:
            return item
    return None


def is_known(name: str) -> bool:
    return get(name) is not None


def search(query: str = "", category: str = "", limit: int = 80) -> list[dict[str, Any]]:
    """Busca texturas por nombre/nota y, opcionalmente, por categoría."""
    q = str(query or "").strip().lower()
    cat = str(category or "").strip().lower()
    out: list[dict[str, Any]] = []
    for item in all_textures():
        name = str(item.get("name", ""))
        note = str(item.get("note", ""))
        if cat and str(item.get("category", "")).lower() != cat:
            continue
        if q and q not in name.lower() and q not in note.lower():
            continue
        out.append(item)
    out.sort(key=lambda it: (str(it.get("category", "")), str(it.get("name", "")).lower()))
    try:
        n = max(1, min(500, int(limit)))
    except (TypeError, ValueError):
        n = 80
    return out[:n]


# Atajos por uso. No es obligatorio usarlos, pero evitan elegir materiales al azar.
RECOMMENDED: dict[str, list[str]] = {
    "muro_piedra": ["TI_StoneWall_Dif", "Stone2", "Stone3", "wallTile_A_C"],
    "muro_ladrillo": ["Bricks1", "Bricks2", "Bricks3", "Bricks4"],
    "muro_yeso": ["Wall_Simple_AlbedoTransparency", "alternative_wall", "panel_wall_d"],
    "muro_con_hueco": [
        "Wall_Opening_AlbedoTransparency",
        "Wall_Door_AlbedoTransparency",
        "Wall_Simple_AlbedoTransparency",
    ],
    "suelo_madera": ["WoodFloor_A", "Wood1", "Wood2", "T_PlyWood_D"],
    "suelo_piedra": ["stone_tiled1", "stone_tiled2", "StoneTile", "floorTile_A_C"],
    "suelo_tierra": ["Dirt_1A", "Cracked_Earth_1A", "earth", "Ground12"],
    "suelo_arena": ["Sand_01", "Sand_02"],
    "suelo_cemento": ["Concrete_Ground_1A", "Pavement", "T_Concrete_Plates_D"],
    "cesped": ["Grass", "Grass2", "Grass6", "Terrain_Grass_A"],
    "tejado": ["Roof_A", "TI_Wood_Roof", "Metal roof"],
    "madera": ["Wood1", "Wood2", "LogWall_A", "WoodEnds_A", "T_PlyWood_D"],
    "piedra": ["Rock1", "Rock3", "Sandstone", "Cliff (Layered Rock)", "cave_wall"],
    "metal": ["Metal3", "Metal4", "Metal5", "T_Metal_D", "metal_pannels_clean"],
    "metal_oxidado": ["TCom_Rust_Pitted_1K_albedo", "T_Pipes_Metal_D", "T_Barrel_Metal_D"],
    "cristal": ["Glass_A", "Glass1", "Wall_Window_Big_AlbedoTransparency"],
    "tela": ["carpet", "fabric 1", "fabric 11", "Leather0042_2_S"],
    "vegetacion": ["BushA_A", "BushB_A", "FernA_A", "Tree_Tex", "SGrass_01"],
    "agua": ["Water_Deep"],
    "nieve": ["snow01", "snow03", "snow1", "ice02"],
    "remate": ["T_Concrete_Beams_D", "T_Concrete_Plates_D", "WoodEnds_A"],
}

USE_LABELS: dict[str, str] = {
    "muro_piedra": "Muro exterior de piedra",
    "muro_ladrillo": "Muro exterior de ladrillo",
    "muro_yeso": "Muro interior / yeso",
    "muro_con_hueco": "Fachada con hueco, puerta o ventanal",
    "suelo_madera": "Suelo de madera",
    "suelo_piedra": "Suelo de piedra o losa",
    "suelo_tierra": "Suelo de tierra o grava",
    "suelo_arena": "Arena de playa",
    "suelo_cemento": "Hormigón o pavimento",
    "cesped": "Césped",
    "tejado": "Tejado",
    "madera": "Madera estructural",
    "piedra": "Roca y piedra natural",
    "metal": "Metal limpio",
    "metal_oxidado": "Metal oxidado o industrial",
    "cristal": "Cristal",
    "tela": "Tela, alfombra o cuero",
    "vegetacion": "Vegetación",
    "agua": "Agua",
    "nieve": "Nieve o hielo",
    "remate": "Remates, vigas y molduras",
}


def recommended() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for key, names in RECOMMENDED.items():
        out[key] = {
            "label": USE_LABELS.get(key, key),
            "textures": names,
        }
    return out
