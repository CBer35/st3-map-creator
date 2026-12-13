"""Catálogo de valores verificados para mapas personalizados de ST3 v0.3.6a.

Fuente: volcado IL2CPP del cliente 0.3.6a (ST3Net.lc, ST3Net.dr,
ST3Net.MapEditorCatalog) y mapas de ejemplo incluidos en este proyecto.

No importar UnityPy ni dependencias externas: este archivo es autónomo.
"""

VERSION = "0.3.6a"

SKIES = ["day", "dusk", "night", "dark"]

GROUNDS = ["none", "grass", "grass2", "sand", "snow"]

GROUND_LABELS = {
    "none": "Sin suelo",
    "grass": "Grass",
    "grass2": "Grass (worn)",
    "sand": "Sand",
    "snow": "Snow",
}

SHAPES = ["block", "cylinder", "sphere", "prism", "wedge"]

SPECIALS = ["spawn_a", "spawn_b", "custard", "shop"]

EXTRAS = ["barrier", "killzone", "text", "light"]

OBJECT_TYPES = SHAPES + SPECIALS + EXTRAS + ["prop:<Categoría>/<Nombre>"]

SETTINGS_BY_TYPE = {
    "shape": ["tex", "col", "tile"],
    "text": ["text", "font", "col"],
    "light": ["col", "range", "int"],
    "none": [],
}

MONSTERS = [
    "tinkywinky",
    "tinkywinkyold",
    "dipsy",
    "laalaa",
    "po",
    "pomutated",
    "cavetubby",
    "mountaintubby",
    "orangetubby",
    "brutetubby",
    "newborn",
    "announcer",
    "ghostgirl",
    "headlessdipsy",
    "shadowtubby",
    "tinkytank",
    # variantes de jugador (usadas por el multijugador)
    "playertinky",
    "playertinkyold",
    "playerdipsy",
    "playerlaalaa",
    "playerpo",
    "playerpomutated",
    "playercavetubby",
    "playermountaintubby",
    "playerorangetubby",
    "playerbrute",
    "playernewborn",
    "playerannouncer",
    "playerghostgirl",
    "playerheadlessdipsy",
    "playershadowtubby",
    "playertank",
]

BOSSES = [
    "bosspo",
    "bossannouncer",
    "bossghostgirl",
    "bosscave",
    "bossbrute",
    "bossbeserker",
    "bossdipsy",
    "bossheadlessdipsy",
    "bosslaalaa",
    "bossmountains",
    "bossorangetubby",
    "bosspomutated",
    "bossrunner",
    "bosssecurity",
    "bossshadow",
    "bosstank",
    "bosstinky",
]

MODES = ["all", "Deathmatch", "COOP", "Survival", "SBX", "VEH"]

AMBIENCES = [
    "none",
    "Main Land (Night): RainSound",
    "Cave: theme",
    "Slendytubbies Classic: teletubbyhousebackground",
]

# Props verificados en los mapas de ejemplo (rutas completas).
PROP_CATALOG = {
    "Custard Facility": [
        "Buidling5_Stairs",
        "Prop_JunkEngine",
    ],
    "Fortress": [
        "tower2_interior",
    ],
    "Main Land": [
        "Box001_2",
        "SandRock_03_Group_01",
        "tree001",
    ],
    "Military Base": [
        "BenzinTank",
        "Building_A",
        "Building_D",
        "Building_F",
        "Building_G",
        "Building_H",
        "Column_A",
        "Column_C",
        "ConcreteShalter",
        "Container",
        "LightTower",
        "Mesh_30",
        "Mesh_31",
        "OilTank",
        "Shelter_B",
        "Tower",
        "WiredFenceLong",
        "WoodCrate_F",
    ],
    "Outskirts": [
        "Cube_9",
        "Dish",
        "Rock6_Clone_",
    ],
    "Reject Facility": [
        "0f6adb3883b53ab1",
        "483c63a47eb57a6b",
        "55e6472823aa8dcd",
        "c536d3ef6db0c09d",
        "ee5263790c4d2ced",
    ],
    "Research Lab": [
        "0299fe69db925ded",
        "1045e457830dd756",
        "1112c792223a5c31",
        "2ac501f5b3bc6387",
        "32e09fd3f101ab48 2",
        "37eca3cbfebe6e83 2",
        "4adff863379b40f1",
        "51a7d45fd50ad5f0",
        "656aa47ed93e9280",
        "9a13fc336b7d16c4",
        "a955c8ab0ef816a9",
    ],
    "Satellite Station": [
        "Cube",
        "corridor_A_entrance _1_",
        "corridor_A_tile _1_",
        "corridor_A_tile2",
        "corridor_A_tile3",
        "hangarWall_A",
        "mothership_segment_C",
        "mothership_segments _1_",
        "mothership_segments _2_",
        "segmentCap_A",
        "segmentCorner_A",
        "segment_B _1_",
    ],
    "Secret Lair": [
        "pipes_2",
        "roof",
    ],
    "Slendytubbies Classic": [
        "Box001_3",
        "Cylinder001_8",
        "Cylinder001_9",
        "PipeA_0",
        "RockMesh",
        "Sphere002_0",
        "dipsy_css_ref_001",
        "hea",
        "laalaa_css_ref_001",
    ],
    "Training Maze": [
        "Plane",
    ],
}

PROP_PATHS = [
    f"{cat}/{name}" for cat, names in PROP_CATALOG.items() for name in names
]

# Paletas pensadas para mapas coloridos y legibles.
PALETTES = {
    "rainbow": [
        "E63946", "F1C40F", "2ECC71", "3498DB", "9B59B6", "E67E22", "1ABC9C",
    ],
    "candy": [
        "FF6B9A", "FFD166", "06D6A0", "118AB2", "9B5DE5", "F15BB5", "FEE440",
    ],
    "royal": [
        "D62828", "F77F00", "FCBF49", "EAE2B7", "003049", "7209B7", "4CC9F0",
    ],
    "forest": [
        "2D6A4F", "40916C", "74C69D", "B7E4C7", "D8F3DC", "E9C46A", "F4A261",
    ],
    "pastel": [
        "FFADAD", "FFD6A5", "FDFFB6", "CAFFBF", "9BF6FF", "A0C4FF", "BDB2FF",
    ],
}

DEFAULT_PALETTE = "rainbow"

DEFAULT_FOG = [0.62, 0.68, 0.74, 0.02]
DEFAULT_GROUND = {"texture": "grass2", "size": 600, "tile": 4}
DEFAULT_MONSTERS = ["tinkywinky"]
DEFAULT_BOSS = "bosscave"
DEFAULT_AMBIENCE = "none"
DEFAULT_SKY = "day"
