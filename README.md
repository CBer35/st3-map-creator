# ST3 Map Creator — Servidor MCP para Slendytubbies 3

[![Python 3](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![Dependencias](https://img.shields.io/badge/dependencias-ninguna-success)](#requisitos)
[![Slendytubbies 3](https://img.shields.io/badge/Slendytubbies%203-v0.3.6a-purple)](#)

Servidor **MCP** (Model Context Protocol) por `stdio`, sin GUI, que crea, valida,
renderiza y organiza mapas personalizados para **Slendytubbies 3 v0.3.6a**.
Escribe los `.txt` directamente en `User_Data/Custom Maps` del cliente.

La idea no es solo generar archivos válidos: es que el resultado **parezca un
lugar real** y no una maqueta de plastilina. Por eso el proyecto incluye un
catálogo de texturas naturales verificadas y un contrato de estilo para agentes
([`SYSTEM_PROMPT.md`](SYSTEM_PROMPT.md)).

- Sin dependencias: solo Python 3 estándar.
- Un comando crea un mapa completo.
- Valida y hace round-trip antes de dar el resultado por bueno.
- Visor propio que exporta **PNG y ANSI** sin Pillow (isométrica, cenital y
  primera persona).
- Catálogo de **131 texturas naturales** verificadas en los assets del juego.
- Generadores incluidos: castillo, Grove Street, isla de Epstein y un pueblo
  costero construido solo con texturas.

---

## Galería de ejemplos

Los mapas ya creados viven en `maps/<Nombre>/` con portada, vista superior,
perspectiva del jugador, el `.txt` listo para instalar y un `LEEME.txt`.

### Caleta del Faro — estilo recomendado (solo texturas)

Pueblo costero con casas de piedra, ladrillo y madera, plaza con fuente, muelle
y faro sobre roca. **Es el ejemplo de referencia del estilo**: ninguna
superficie grande usa color plano.

| Portada | Vista superior | Perspectiva |
|---|---|---|
| ![Caleta del Faro](maps/Caleta%20del%20Faro/portada.png) | ![Vista superior](maps/Caleta%20del%20Faro/mapa_superior.png) | ![Perspectiva](maps/Caleta%20del%20Faro/perspectiva_jugador.png) |

### Isla de Epstein — Little St. James

Recreación libre del Caribe con **terreno texturado y colinas suaves**:
templo de rayas azules y blancas sobre un podio de piedra con **cripta secreta
y cámara de oro**, residencia principal, piscina, cabañas accesibles, muelle,
yate, helipuerto con helicóptero, pista de tenis, playa con zona infantil,
huevos de pascua repartidos y una isla vecina al fondo. La vegetación usa
texturas de árbol, helecho y arbusto, y las casas piedra, ladrillo, madera y
metal en vez de colores planos. Es el único mapa de ejemplo con vehículos
activados; el resto se genera con `vehicles=no` salvo que se pida lo contrario.

| Portada | Vista superior | Perspectiva |
|---|---|---|
| ![Isla de Epstein](maps/Isla%20de%20Epstein/portada.png) | ![Vista superior](maps/Isla%20de%20Epstein/mapa_superior.png) | ![Perspectiva](maps/Isla%20de%20Epstein/perspectiva_jugador.png) |

### Grove Street — GTA San Andreas

Cul-de-sac de 52 m, calle de 20 m, overpass ferroviario, cancha, tienda 24/7 y
las casas de CJ, Ryder, Sweet y OG Loc, cada una con rasgos propios.

| Portada | Vista superior | Perspectiva |
|---|---|---|
| ![Grove Street](maps/Grove%20Street/portada.png) | ![Vista superior](maps/Grove%20Street/mapa_superior.png) | ![Perspectiva](maps/Grove%20Street/perspectiva_jugador.png) |

### Castillo Colorido — ejemplo heredado (color plano)

Castillo exterior con cuatro torres y estandartes. Se conserva como ejemplo de
**estilo antiguo basado en colores planos**: no lo imites para mapas nuevos; usa
`Caleta del Faro` como referencia.

| Portada | Vista superior | Perspectiva |
|---|---|---|
| ![Castillo Colorido](maps/Castillo%20Colorido/portada.png) | ![Vista superior](maps/Castillo%20Colorido/mapa_superior.png) | ![Perspectiva](maps/Castillo%20Colorido/perspectiva_jugador.png) |

---

## Demostración de uso

### 1. Crear un mapa en un comando

```bash
cd mcp_st3_map_creator

# Pueblo costero con texturas naturales (recomendado)
python3 cli.py village --overwrite --render --view iso \
  --png /tmp/opencode/st3_renders/caleta.png

# Isla de Epstein
python3 cli.py island --overwrite --render --view iso \
  --png /tmp/opencode/st3_renders/isla.png

# Grove Street
python3 cli.py grove --overwrite --preview
```

### 2. Descubrir materiales antes de construir

```bash
python3 cli.py textures --recommended
python3 cli.py textures --category madera
python3 cli.py textures --query roof
```

### 3. Crear desde una especificación JSON

`examples/village_spec.json`:

```json
{
  "name": "Caleta del Faro",
  "author": "MCP Map Creator",
  "sky": "day",
  "ground": {"texture": "none", "size": 330, "tile": 4},
  "monsters": ["tinkywinky"],
  "structures": [{"type": "village", "center": [0, 0]}],
  "filename": "Caleta del Faro.txt",
  "overwrite": true
}
```

```bash
python3 cli.py create examples/village_spec.json --preview
```

### 4. Validar y revisar

```bash
python3 cli.py validate "Caleta del Faro.txt"
python3 cli.py render "Caleta del Faro.txt" --view iso --grid \
  --png /tmp/opencode/st3_renders/caleta_iso.png
python3 cli.py render "Caleta del Faro.txt" --view first \
  --eye 58,2.4,34 --yaw 250 --pitch 1 --fov 64 \
  --png /tmp/opencode/st3_renders/caleta_first.png
```

El destino por defecto es:

```
Slendytubbies3_REDACTED_Windows_v0.3.6a/User_Data/Custom Maps/
```

Se puede cambiar con `--out-dir` (CLI) o `out_dir` (MCP).

---

## Estilo: texturas naturales primero

El contrato completo está en **[`SYSTEM_PROMPT.md`](SYSTEM_PROMPT.md)**. En
resumen:

1. **Usa `tex=<nombre>` siempre que exista una textura adecuada.** Paredes,
   suelos, tejados, rocas, madera, metal, arena, tierra, agua y vegetación deben
   llevar textura.
2. **No uses `col=` como color plano en superficies grandes.** Un cubo rojo no
   es un muro de ladrillo; un cubo verde no es césped. Ese es el efecto
   “plastilina”.
3. `col` solo para tintes suaves sobre textura, luces, textos, adornos pequeños
   o materiales para los que no exista textura.
4. **No inventes nombres de textura.** Consulta `list_textures` (o
   `python3 cli.py textures`): los nombres están verificados en los assets del
   cliente 0.3.6a.
5. Ajusta `tile` para que la textura tenga una escala creíble.

### Catálogo de texturas

`docs/texturas-naturales.png` es una hoja de contacto con texturas
representativas, su color medio y su tamaño:

![Catálogo de texturas naturales](docs/texturas-naturales.png)

Cada textura del catálogo vive en `textures.json` y se puede consultar desde
Python:

```python
import texture_catalog as T
T.search("stone")
T.search(category="muro")
T.recommended()   # atajos por uso: muro_piedra, suelo_madera, tejado...
```

> Los sufijos `_N`, `_nmp`, `_Normal`, `_M`, `_AO`, `_Spec` y
> `MetallicSmoothness` son mapas auxiliares, **no** texturas de color.

---

## Uso como servidor MCP

El servidor habla MCP por `stdin`/`stdout`:

```bash
python3 server.py
```

Configuración típica en un cliente MCP (OpenCode / Claude Desktop / similar).
Ajusta la ruta absoluta:

```json
{
  "mcp": {
    "st3-map-creator": {
      "type": "local",
      "command": ["python3", "/ruta/a/mcp_st3_map_creator/server.py"],
      "enabled": true
    }
  }
}
```

### Herramientas expuestas

| Herramienta | Descripción |
|---|---|
| `get_map_format` | Esquema completo del formato, límites y política de estilo. |
| `list_catalog` | Cielos, suelos, tipos, monstruos, jefes, paletas y props. |
| `list_textures` | **Texturas naturales verificadas** (`query`, `category`, `recommended`). |
| `create_map` | Crea un mapa desde una especificación JSON. |
| `create_castle` | Atajo: castillo exterior colorido (estilo heredado). |
| `create_grove_street` | Atajo: Grove Street completo. |
| `create_epstein_island` | Atajo: isla de Epstein / Little St. James. |
| `create_faro_village` | Atajo: Caleta del Faro, pueblo con texturas naturales. |
| `render_map` | Renderiza un mapa a PNG y/o ANSI para inspección visual. |
| `validate_map` | Valida un archivo o una especificación. |
| `read_map` | Devuelve el mapa parseado. |
| `list_maps` | Lista los mapas instalados. |
| `preview_map` | Vista ASCII cenital. |
| `append_objects` | Añade objetos/estructuras a un mapa existente. |
| `delete_map` | Borra un mapa. |

Ejemplo de llamada MCP a `list_textures`:

```json
{
  "name": "list_textures",
  "arguments": {"category": "madera", "limit": 20}
}
```

Ejemplo de llamada MCP a `create_faro_village`:

```json
{
  "name": "create_faro_village",
  "arguments": {
    "name": "Caleta del Faro",
    "sky": "day",
    "filename": "Caleta del Faro.txt",
    "render": true,
    "view": "iso",
    "overwrite": true
  }
}
```

---

## Formato de mapa (resumen)

```
# Slendytubbies 3 custom map
name=<máx 40>
author=<máx 40>
modes=all
sky=day|dusk|night|dark
fog=<r>,<g>,<b>,<densidad>
ground=none|grass|grass2|sand|snow,<tamaño>,<tile>
monster=<id>
monsters=<lista separada por comas>
boss=<id>
ambience=<texto o none>
vehicles=yes|no
# objects: type | position | rotation | scale | settings
obj|<tipo>|<x,y,z>|<rx,ry,rz>|<sx,sy,sz>|<settings>
```

- `position` es el centro del objeto; `y=0` es el suelo.
- `rotation` son ángulos Euler en grados.
- Primitivas: `block`, `cylinder`, `sphere`, `prism`, `wedge`.
- Especiales: `spawn_a`, `spawn_b`, `custard`, `shop`, `barrier`, `killzone`,
  `text`, `light`, `prop:<Categoría>/<Nombre>`.
- Settings:
  - Formas: `tex=<nombre escapado>;col=RRGGBB;tile=<float>`
  - Texto: `text=...;font=...;col=RRGGBB`
  - Luz: `col=RRGGBB;range=...;int=...`
  - Resto: sin settings (la línea acaba en `|`).
- Límites: 6000 objetos, nombre/autor 40, texto 200, fuente 40.

---

## Archivos

| Archivo | Rol |
|---|---|
| `st3map.py` | Núcleo: modelo, parser, serializador, validación, estructuras y preview. |
| `grove.py` | Generador de Grove Street (casas, cul-de-sac, cancha, overpass, coches). |
| `island.py` | Generador de la isla de Epstein (templo, podio, residencia, muelle, playas). |
| `village.py` | Generador de Caleta del Faro (solo texturas naturales). |
| `viewer.py` | Visor local: PNG con `zlib` puro y ANSI truecolor (iso, top, first). |
| `pack_maps.py` | Genera portada, vista superior y perspectiva, y copia el `.txt` en `maps/`. |
| `server.py` | Servidor MCP por stdio (JSON-RPC 2.0 hechas a mano). |
| `cli.py` | CLI directa para probar sin cliente MCP. |
| `catalog_data.py` | Valores verificados (cielos, suelos, monstruos, jefes, paletas, props). |
| `texture_catalog.py` | Lector del catálogo de texturas naturales. |
| `textures.json` | 131 texturas verificadas con categoría, tamaño y color medio. |
| `SYSTEM_PROMPT.md` | Contrato de estilo y flujo de trabajo para agentes. |
| `AGENTS.md` | Puntero corto a `SYSTEM_PROMPT.md` para agentes del repo. |
| `examples/` | Especificaciones JSON de ejemplo (`castle`, `grove`, `island`, `village`). |
| `PROGRESO.md` | Bitácora técnica y hallazgos de ingeniería inversa. |

## Otros comandos

```bash
python3 cli.py format          # esquema del formato
python3 cli.py catalog         # valores verificados
python3 cli.py textures        # catálogo de texturas
python3 cli.py list            # mapas instalados
python3 cli.py delete "X.txt" --yes
python3 cli.py pack            # empaqueta todos los mapas
python3 cli.py self-test       # ejemplos + generadores + round-trip
```

## Requisitos

- Python 3.10 o superior.
- Slendytubbies 3 v0.3.6a instalado para jugar los mapas (el generador no
  necesita el juego).
- Nada de `pip install`: el núcleo, el visor y el empaquetador usan solo la
  biblioteca estándar.

## Verificación realizada

- `cli.py self-test` valida el round-trip de los generadores y, si hay mapas
  `.txt` en la carpeta que se le indique, comprueba que se parsean sin errores.
- `Caleta del Faro`: 729 objetos, `ok=true`, sin avisos; las 34 texturas usadas
  existen en `textures.json`.
- `Isla de Epstein`: 3739 objetos, `ok=true`; templo iluminado sobre podio de
  piedra con cripta y nicho secreto, cabañas y casetas entrables, helicóptero,
  parque infantil, figuras, huevos de pascua y vehículos activados. El terreno,
  los caminos, las casas y la vegetación usan texturas verificadas del juego,
  con colinas suaves, manchas irregulares de tierra y hierba y matas de hierba sueltas.
- `Grove Street`: 2897 objetos, `ok=true`.
- El visor exporta PNG sin Pillow ni dependencias externas (solo `zlib`).

## Limitaciones conocidas

- El **catálogo de props está incompleto**: solo incluye los verificados en los
  mapas de ejemplo. Se puede usar `prop:<Categoría>/<Nombre>` con otros valores,
  pero el juego podría no cargarlos.
- No se ha lanzado el juego para una prueba visual dentro del motor; la
  validación es estática y por round-trip contra el formato reconstruido del
  cliente 0.3.6a.
- El render aproxima las texturas con su color medio corregido por gamma; el
  aspecto final dentro del juego es más rico.
- Los textos usan la fuente `Arial`; otras fuentes deben existir en el juego.

## Licencia

MIT. Herramienta no oficial, sin afiliación con los creadores de
Slendytubbies 3. Las capturas y nombres de texturas pertenecen a sus
respectivos propietarios. Ver [`LICENSE`](LICENSE).
