# PROGRESO — Servidor MCP para mapas personalizados de Slendytubbies 3 (v0.3.6a)

> Documento vivo. Si un agente nuevo retoma el trabajo, debe leer este archivo
> completo antes de tocar código. Actualizar al terminar cada hito.

## 0. Último hito — catálogo de texturas y estilo natural

- Se extrajeron **2 158** nombres de `Texture2D` de los assets 0.3.6a y se
  curaron **131 texturas naturales** (suelo, piedra, ladrillo, madera, tejado,
  metal, tela, cristal, agua, nieve, vegetación, muro, hormigón), todas
  verificadas. Datos en `textures.json`; lector en `texture_catalog.py`.
- Nueva herramienta MCP `list_textures` (con `query`, `category`, `limit` y
  `recommended`) y comando `python3 cli.py textures`.
- `SYSTEM_PROMPT.md` fija el contrato de estilo: **texturas naturales primero**,
  `col=` solo para tintes/luces/textos/adornos. `AGENTS.md` apunta a él.
- Nuevo generador `village.py` → **Caleta del Faro** (729 objetos, solo
  texturas), herramienta `create_faro_village` y ejemplo
  `examples/village_spec.json`.
- `island.py`: el templo ahora se apoya en un **podio de piedra de 37×37** con
  escalinata norte y **cripta interior** (cajas, archivo, cámara acorazada,
  luces frías). La isla pasa a 2 726 objetos.
- Enriquecimiento posterior: **templo iluminado y accesible**, cripta con
  **nicho secreto** (oro + custard), residencia/cabañas/casetas del muelle y
  del helipuerto **entrables**, **helicóptero** en la plataforma, **parque
  infantil** (arenero, columpios, tobogán, balancín), **6 figuras** (Epstein y
  niños), **huevos de pascua** (botella, sandalia, pato de goma, custard,
  roca grabada), **caminos más anchos** y rutas nuevas. La isla pasa a
  **3 060 objetos** y los vehículos quedan activados en la isla de Epstein;
  el resto de mapas no los activa por defecto.
- El visor resuelve `tex=` a un color medio con corrección gamma para que las
  previsualizaciones no salgan ennegrecidas.
- Se empaquetaron portadas/vistas de `Caleta del Faro` y se regeneró la isla.

## 1. Objetivo

Crear un **servidor MCP por línea de comandos** (sin GUI) que permita pedirle a
un agente que **cree y acomode mapas personalizados** de Slendytubbies 3 v0.3.6a
en un solo comando. El resultado debe ser un archivo `.txt` válido dentro de
`User_Data/Custom Maps` del cliente.

Mapas solicitados:

1. Un **castillo pequeño**.
   - **Sin interior**, solo exterior.
   - **Colorido**.
   - Debe generarse, validarse y revisarse automáticamente.
2. Una recreación libre y fiel de **Grove Street** de *GTA San Andreas*
   (cul-de-sac, casas de CJ/Ryder/Sweet/OG Loc, cancha, overpass, etc.).
3. La **isla de Epstein** (Little St. James, USVI), tomando como referencia la
   imagen del templo de rayas azules y blancas: isla con playas, templo,
   residencia principal, piscina, cabañas, muelle, helipuerto y vegetación.

También se pidió un **visor local de terminal** (PNG/ANSI, sin GUI) para que el
agente pueda inspeccionar visualmente los mapas generados.

## 2. Rutas importantes

- Workspace: `/mnt/c/Users/Admin/Desktop/juegos/Slendytubbies3`
- Proyecto MCP: `mcp_st3_map_creator/`
- Ejemplos de mapas (guía): `mcp_st3_map_creator/*.txt`
  - `AmongUs.txt`
  - `Dead_Highway_Day.txt`
  - `FIVE-NIGHTS-AT-TUBBIES.txt`
  - `Pacman.txt`
- Cliente 0.3.6a: `Slendytubbies3_REDACTED_Windows_v0.3.6a/`
- Carpeta de mapas del cliente:
  `Slendytubbies3_REDACTED_Windows_v0.3.6a/User_Data/Custom Maps/`
- Volcado descompilado (IL2CPP/ISIL):
  `_client036_isil/IsilDump/Assembly-CSharp/`
- Metadata/strings del cliente:
  `Slendytubbies3_REDACTED_Windows_v0.3.6a/Slendytubbies 3 REDACTED_Data/il2cpp_data/Metadata/global-metadata.dat`
- Strings del servidor Linux 0.3.6a usadas para buscar identificadores:
  `_srv036/meta/stringliterals.tsv`

## 3. Estado actual

- [x] Explorar ejemplos de mapas.
- [x] Localizar código de serialización/parseo en el cliente descompilado.
- [x] Reconstruir el formato exacto `ST3MAP` (cabecera + objetos + settings).
- [x] Identificar tipos de objeto, cielos, suelos, monstruos, jefes y ajustes.
- [x] Identificar la regla de nombres de archivo y la carpeta `Custom Maps`.
- [x] Implementar librería núcleo (`st3map.py`).
- [x] Implementar servidor MCP (`server.py`).
- [x] Implementar CLI (`cli.py`).
- [x] Generar el castillo colorido de prueba.
- [x] Validar/round-trip y documentar resultado.
- [x] README final y pruebas.
- [x] Investigar la distribución real de Grove Street (GTA Wiki + mapa).
- [x] Implementar `grove.py` (`build_grove_street`) con primitivas.
- [x] Implementar `viewer.py` (PNG/ANSI sin dependencias) y comandos
  `cli.py grove`, `cli.py render`.
- [x] Añadir herramientas MCP `create_grove_street` y `render_map`.
- [x] Generar, instalar y validar `Grove Street.txt` (1163 objetos, versión
  inicial).
- [x] Reconstruir Grove Street a escala ~2× (calle de 20 m, bulbo de 52 m,
  casas de 22–26 m) con casas específicas (CJ, Ryder, Sweet, OG Loc),
  garajes integrados, porches/arcos, vallas y mobiliario urbano.
- [x] Instalar y validar la versión final de `Grove Street.txt` (2897 objetos).
- [x] Añadir vista en primera persona al visor (`--view first`, `--eye/--yaw/
  --pitch/--fov`, suelo opcional) y un empaquetador `pack_maps.py` que genera
  portada, vista superior y perspectiva de cada mapa.
- [x] Revisar renders PNG isométrico/cenital y corregir la distribución.
- [x] Añadir `island.py` con la isla de Epstein (templo a rayas, terraza con
  laberinto, residencia, piscina, muelle, yate, helipuerto, tenis, playas).
- [x] Añadir el comando `cli.py island` y la herramienta MCP
  `create_epstein_island`.
- [x] Generar, validar, renderizar y empaquetar `Isla de Epstein.txt`
  (2323 objetos, `ok=true`, sin errores ni avisos, round-trip correcto).
- [x] Documentar resultados.

**Estado: COMPLETADO.** `Castillo Colorido.txt` (211 objetos),
`Grove Street.txt` (2897 objetos) e `Isla de Epstein.txt` (2323 objetos) están
instalados, validados y empaquetados. Ver sección 8.

## 4. Hallazgos de ingeniería inversa (resumen)

El formato está implementado en `ST3Net.lc` (mapa) y `ST3Net.lc+la/lb`
(objetos y datos del mapa). Funciones relevantes:

| Método | Rol |
|---|---|
| `ST3Net.lc.xyi(lc+lb)` | Serializa el mapa completo a texto `ST3MAP`. |
| `ST3Net.lc.xyk(string, out string)` | Parsea un archivo de mapa. |
| `ST3Net.lc.xym(string)` | Parsea una línea `obj|...`. |
| `ST3Net.lc.F(float)` | Formatea float con `0.###` e InvariantCulture. |
| `ST3Net.lc.V(Vector3)` | Formatea `x,y,z`. |
| `ST3Net.lc.xyp(string,int)` | `Split(',')` + parseo de N floats; exige N exactos. |
| `ST3Net.lc.xyo(string,float)` | Parseo float con valor por defecto. |
| `ST3Net.lc.xyr(string,int)` | Sanitiza (quita control y `|`) y trunca a N. |
| `ST3Net.lc.xyu(string)` | Sanitiza nombre de archivo y trunca a 40. |
| `ST3Net.lp.ymt()` | Devuelve la carpeta `Custom Maps`. |
| `ST3Net.lp.ymw(string)` | `Path.Combine(Custom Maps, xyu(nombre)+".txt")`. |
| `ST3Net.mz` | Instancia objetos del mapa en el mundo. |

### 4.1 Cabecera

El parser acepta tanto `ST3MAP` al inicio como el formato con
`# Slendytubbies 3 custom map` (basta con que se reconozca alguna clave).
La serialización oficial (`xyi`) escribe:

```
# Slendytubbies 3 custom map
name=<texto hasta 40>
author=<texto hasta 40>
modes=<lista separada por comas o "all">
sky=<day|dusk|night|dark>
fog=<r>,<g>,<b>,<densidad>
ground=<none|grass|grass2|sand|snow>,<tamaño>,<tile>
monster=<primer monstruo>
monsters=<lista separada por comas>
boss=<id>
ambience=<texto o "none">
vehicles=<yes|no>
# objects: type | position | rotation | scale | settings
obj|<tipo>|<x,y,z>|<rx,ry,rz>|<sx,sy,sz>|<settings>
```

Notas:
- `rotation` son **ángulos Euler en grados**.
- `position` es el **centro** del objeto.
- `scale` es escala local de Unity.
- `fog` son 4 floats; el 4.º es densidad.
- Límite de objetos: **6000** (`0x1770`).

### 4.2 Tipos de objeto

Primitivas (array estático de `lc`):

- `block` → cubo Unity (1×1×1). `scale` = tamaño real.
- `cylinder` → cilindro Unity (diámetro 1, altura 2). `scale.y = altura/2`.
- `sphere` → esfera Unity (diámetro 1). `scale` = diámetro.
- `prism` → malla personalizada.
- `wedge` → malla personalizada (rampa).

Especiales:

- `spawn_a`, `spawn_b`, `custard`, `shop`, `barrier`, `killzone`, `text`, `light`
- `prop:<Categoría>/<Nombre>` (máx. 120 caracteres).

### 4.3 Settings por tipo

- Primitivas (`block`, `cylinder`, `sphere`, `prism`, `wedge`):
  - `tex=<nombre>` (opcional, URL-escaped)
  - `col=<RRGGBB>` (sin `#`)
  - `tile=<float>`
- `text`:
  - `text=<texto URL-escaped, máx. 200>`
  - `font=<fuente URL-escaped, máx. 40; por defecto Arial>`
  - `col=<RRGGBB>`
- `light`:
  - `col=<RRGGBB>`
  - `range=<float>`
  - `int=<float>`
- Resto (`spawn_*`, `custard`, `shop`, `barrier`, `killzone`, `prop:*`):
  - Sin settings (la línea termina en `|`).

Los settings se separan con `;` y cada uno es `clave=valor`.

### 4.4 Valores válidos

- Cielos: `day`, `dusk`, `night`, `dark`.
- Suelos: `none`, `grass`, `grass2`, `sand`, `snow`.
- Monstruos (ids):
  `tinkywinky`, `tinkywinkyold`, `dipsy`, `laalaa`, `po`, `pomutated`,
  `cavetubby`, `mountaintubby`, `orangetubby`, `brutetubby`, `newborn`,
  `announcer`, `ghostgirl`, `headlessdipsy`, `shadowtubby`, `tinkytank`,
  `player*` (variantes de jugador).
- Jefes:
  `bosspo`, `bossannouncer`, `bossghostgirl`, `bosscave`, `bossbrute`,
  `bossbeserker`, `bossdipsy`, `bossheadlessdipsy`, `bosslaalaa`,
  `bossmountains`, `bossorangetubby`, `bosspomutated`, `bossrunner`,
  `bosssecurity`, `bossshadow`, `bosstank`, `bosstinky`.
- Modos: `all` es aceptado por los ejemplos. Internos: `Deathmatch`,
  `COOP`, `Survival`, `SBX`, `VEH`.

### 4.5 Propiedades ya verificadas en ejemplos

Ver `catalog_data.py` (se generará) o los `.txt` de ejemplo. Categorías vistas:
`Custard Facility`, `Fortress`, `Main Land`, `Military Base`, `Outskirts`,
`Reject Facility`, `Research Lab`, `Satellite Station`, `Secret Lair`,
`Slendytubbies Classic`, `Training Maze`.

### 4.6 Referencia de Grove Street (solo internet, datos ligeros)

Fuente principal consultada por API de Fandom (texto, sin descargar el juego):

- `https://gta.fandom.com/api.php?action=parse&page=Grove_Street_(3D_Universe)`
- `https://gta.fandom.com/api.php?action=parse&page=Johnson_House`
- `https://gta.fandom.com/api.php?action=parse&page=Ryder%27s_House`
- `https://gta.fandom.com/api.php?action=parse&page=Sweet%27s_House`
- Mapa: `File:GroveSteet-GTASA-Map.png` (800×800, descargado una vez).

Datos usados para la distribución:

- Grove Street es un **cul-de-sac** en Ganton; el **bulbo está al este** y la
  entrada/overpass al oeste (el mapa oficial muestra la calle entrando desde la
  vía del tren).
- En el lado norte, de oeste a este: **Ryder → Johnson → cancha → Sweet**.
  Ryder está entre Johnson y el overpass.
- **OG Loc** está al otro lado de la calle, enfrente de Johnson.
- La **cancha de baloncesto** está pegada a Sweet, a su izquierda (oeste).
- Coches: **Picador** marrón de Ryder, **Greenwood** claro de Sweet, **BMX**
  junto a OG Loc.
- Coordenadas interiores reales (referencia relativa): Ryder ≈ (2464,-1698),
  Johnson ≈ (2496,-1694), Sweet ≈ (2525,-1679). El generador usa esas
  distancias relativas, no los valores absolutos.

## 5. Decisiones de diseño

- Implementación en **Python 3 estándar**, sin dependencias en tiempo de
  ejecución (el protocolo MCP se implementa a mano por stdio).
- El servidor expone herramientas MCP para: esquema, catálogo, creación
  genérica, creación rápida de castillo, validación, lectura, listado,
  previsualización ASCII y borrado.
- Un único comando (`create_castle`) debe generar y acomodar el castillo
  completo, validarlo e instalarlo.
- Todas las primitivas usan `col` (sin texturas) para garantizar el colorido
  sin depender de nombres de texturas inciertos.
- El castillo se construye con `block` y `cylinder`, que son primitivas
  garantizadas por Unity, evitando `prism`/`wedge` y props inciertos.
- Grove Street usa solo `block`, `cylinder` y `sphere` (más `text`, `light`,
  spawns, `custard` y `shop`), sin props inciertos. Cada casa tiene su propio
  constructor (`_house_johnson`, `_house_ryder`, `_house_sweet`,
  `_house_ogloc`, `_house_generic`, `_house_shop`) y se coloca con
  `_place_house`, que acepta rotaciones cardinales o un ángulo libre (usado
  por las casas diagonales del fondo de saco).
- El visor es 100 % Python estándar: relleno de polígonos propio, ANSI truecolor
  y PNG con `zlib` + CRC32. No usa Pillow en el servidor MCP; Pillow solo se usó
  en el sandbox para ampliar capturas de referencia.
- Los carteles de doble cara se agrupan a ≤4 m en `viewer.py` para evitar
  etiquetas duplicadas/solapadas; además hay evitación de colisiones de cajas.

## 6. Siguiente paso exacto

Trabajo principal terminado. Pendientes opcionales:

1. Probar ambos mapas dentro del juego para confirmar colisiones, escala de
   coches/casas y orientación de los textos (la validación actual es estática y
   por render del visor).
2. Extraer el catálogo completo de props desde los assets del cliente
   (requiere parsear `MapEditor/Catalog`; se instaló UnityPy en el sandbox de
   pruebas, pero el servidor no lo necesita).
3. Añadir más estructuras de alto nivel si se desean (puentes, arena, etc.).
4. Si se quiere una fidelidad aún mayor, añadir interiores, más casas en el
   extremo oeste (junto a la avenida) y props del catálogo original.

## 7. Historial de hitos

- 2026-12-12: Exploración y reverso del formato completados. Documento creado.
- 2026-12-12: Implementados `catalog_data.py`, `st3map.py`, `server.py`,
  `cli.py`, `examples/castle_spec.json` y `README.md`.
- 2026-12-12: Autotest OK: 4 ejemplos parseados, castillo de 208 objetos con
  round-trip correcto (luego 211 tras pulir cartel y reja).
- 2026-12-12: Corregido el preview ASCII para tener en cuenta la rotación Y
  (los muros este/oeste se pintaban como bandas horizontales).
- 2026-12-12: Generado e instalado `Castillo Colorido.txt` (211 objetos) en
  `User_Data/Custom Maps`. Válido sin errores ni avisos.
- 2026-12-12: Probado el servidor MCP por stdio (`initialize`, `tools/list`,
  `tools/call`) y `append_objects`/`delete_map` desde la CLI.
- 2026-12-12: Consultada la API de GTA Wiki para la distribución de Grove
  Street; descargado una sola vez el mapa de referencia (800×800).
- 2026-12-12: Implementado `grove.py` con la distribución Ryder → Johnson →
  cancha → Sweet, OG Loc enfrente, cul-de-sac al este y overpass al oeste.
- 2026-12-12: Implementado `viewer.py` (iso/top, ANSI truecolor, PNG con zlib)
  y añadidos `cli.py grove`, `cli.py render`, `create_grove_street` y
  `render_map` al servidor MCP.
- 2026-12-12: Generado `Grove Street.txt` (1163 objetos), validado sin errores,
  round-trip OK e inspeccionado visualmente en PNG cenital e isométrico.
- 2026-12-12: Ajustes de fidelidad: cancha entre Johnson y Sweet, casa este
  cerrando el anillo, muro de grafiti junto al overpass, coches correctos y
  etiquetas del visor agrupadas.
- 2026-12-12: Reconstrucción completa de `grove.py` a escala ~2×: calle de
  20 m, aceras de 4 m, bulbo de 52 m de diámetro, overpass de 24 m de ancho y
  casas de 22–26 m. Casas específicas: CJ de dos plantas con porche/balcón de
  madera y garaje al ras; Ryder con tejado de teja, porche de dos arcos y
  garaje retranqueado; Sweet con garaje verde integrado y porche de arcos;
  OG Loc de dos plantas con balcón y luces de fiesta. Añadidas casas
  diagonales mirando al bulbo, jardines, coches en entradas, manchas de
  asfalto, alcantarillas y sumideros.
- 2026-12-12: Versión final instalada: `Grove Street.txt` con 2897 objetos,
  validación `ok=true`, sin errores ni advertencias, round-trip 2897 → 2897.
- 2026-12-12: Visor ampliado con vista en primera persona (recorte de plano
  cercano, descarte de caras traseras, halos de luz por distancia y suelo
  opcional). Añadido `pack_maps.py` + `cli.py pack`: portada, cenital y
  perspectiva por mapa dentro de `maps/<Nombre>/`, junto al `.txt` y un
  `LEEME.txt`.
- 2026-12-12: Implementado `island.py` (isla de Epstein) con mar, arrecife,
  playas, templo de franjas azul/blanco, puerta y ventanas arqueadas, terraza
  de mármol con laberinto rojo, residencia principal con piscina y cuatro
  cabañas, villas, muelle con caseta, yate, velero, helipuerto, pista de
  tenis, reloj de sol, playa rosada, palmeras, isla vecina y objetos de juego.
  Añadidos `cli.py island`, `examples/island_spec.json` y la herramienta MCP
  `create_epstein_island`. Mapa instalado con 2323 objetos, `ok=true`, sin
  avisos y round-trip 2323 → 2323. Renders y paquete revisados.
- 2026-12-13: Isla enriquecida y accesible: templo iluminado, cripta con nicho
  secreto, residencia/cabañas/casetas entrables, helicóptero, parque infantil,
  figuras, huevos de pascua, caminos más anchos y rutas nuevas. Instalada con
  **3060 objetos**, `ok=true`, round-trip 3060 → 3060. Los vehículos se
  activan solo en la isla de Epstein; el resto de mapas no los lleva por
  defecto.
- 2026-12-13: Pasada de naturalización de la isla: el terreno, la arena, los
  caminos, las casas, los tejados y la vegetación usan texturas verificadas del
  juego (`Grass`, `Sand_01`, `Dirt_1A`, `Rock3`, `Wood1`, `bluemetal`,
  `BushA_A`…) en lugar de colores planos. Se añadieron **colinas suaves** con
  lóbulos, roquedos, manchas irregulares de tierra y hierba, y palmeras/árboles
  con copas redondeadas. El templo conserva sus franjas azul/blanco como
  excepción permitida. La isla queda en **3739 objetos**, `ok=true`.

## 8. Resultado final y comandos

### Archivos generados

```
Slendytubbies3_REDACTED_Windows_v0.3.6a/User_Data/Custom Maps/Castillo Colorido.txt
Slendytubbies3_REDACTED_Windows_v0.3.6a/User_Data/Custom Maps/Grove Street.txt
Slendytubbies3_REDACTED_Windows_v0.3.6a/User_Data/Custom Maps/Isla de Epstein.txt
```

#### Castillo Colorido

- 211 objetos: 139 `block`, 66 `cylinder`, 2 `light`, 2 `text`, 1 `spawn_a`,
  1 `spawn_b`.
- 10 colores distintos (paleta rainbow + tonos de estructura).
- Exterior únicamente: muros, 4 torres esquineras, 2 torres de puerta, puerta
  al sur con reja elevada (paso libre), keep central sólido, cartel a doble
  cara y decoración exterior (banderines y faroles).
- Validación: `ok=true`, sin errores ni advertencias.
- Round-trip serializar → parsear: OK.

#### Grove Street

- 2897 objetos: 2479 `block`, 120 `cylinder`, 263 `sphere`, 16 `light`,
  9 `text`, 7 `custard`, 1 `shop`, 1 `spawn_a`, 1 `spawn_b`.
- Caja envolvente: x ∈ [-230, 181], z ∈ [-100, 100]. Cielo `day`, suelo
  `grass2`, niebla suave, `vehicles=yes`, sin jefe.
- Escala: calle principal de 20 m de ancho y ~280 m de largo; aceras de 4 m;
  fondo de saco de 52 m de diámetro (asfalto 26 m, acera hasta 33 m);
  overpass ferroviario de 24 m de ancho con vías, traviesas y pilares.
- Distribución fiel: cul-de-sac al este; avenida norte-sur y overpass al
  oeste; Ryder → Johnson → cancha → Sweet en el lado norte; OG Loc enfrente
  de Johnson; casas de relleno, casas diagonales mirando al bulbo y casa este
  cerrando el anillo; tienda 24/7 y aparcamiento junto a la avenida.
- Casas específicas: CJ de dos plantas con porche/balcón de madera, buhardilla
  y garaje con puerta metálica; Ryder crema con tejado de teja, porche de dos
  arcos y garaje retranqueado; Sweet marrón con tejado plano, garaje verde
  integrado y porche de dos arcos; OG Loc gris-azul de dos plantas con balcón
  y luces de fiesta.
- Detalles: Picador de Ryder, Greenwood de Sweet, coches en entradas y
  calzada, BMX, vallas de madera y cadena, palmeras, árboles, farolas,
  postes/cables, hidrantes, cubos de basura, buzones, manchas de asfalto,
  alcantarillas, sumideros, grafiti "GROVE STREET / 4 LIFE / GANTON", carteles
  "GROVE ST" y luces de fiesta de OG Loc.
- Validación: `ok=true`, sin errores ni advertencias. Round-trip: 2897 → 2897.
- Renders revisados: `/tmp/opencode/st3_renders/final2_iso.png`,
  `final2_top.png`, `west.png`, `bulb3.png` y primeros planos de cada casa
  (`cj5.png`, `sweet4.png`, `ryder4.png`, `ogloc4.png`).

#### Isla de Epstein

- **3739 objetos**: 1292 bloques, 536 cilindros, 1836 esferas, 54 luces,
  12 custards, 6 textos, 1 shop y los dos spawns del equipo.
- Isla de ~270 × 215 m rodeada de mar profundo, arrecife turquesa y espuma;
  playas de arena texturada y una cala de arena rosada al sur.
- **Terreno natural**: discos de `Grass`, `Sand_01`, `Dirt_1A`, `Old_Grass` y
  `Rock_Ground_1A1`, con manchas irregulares y cinco colinas suaves de lóbulos
  múltiples, roquedos y matas.
- **Vegetación redondeada**: palmeras con tronco `Log_A` y frondas elipsoidales
  (`BushC_A`/`BushA_A`), árboles de copas solapadas (`BushC_A`, `BushB_A`,
  `FernA_A`) y setos texturados.
- Templo al suroeste: cuerpo cuadrado de 18 m con nueve franjas azul/blanco
  (excepción de color permitida), puerta arqueada de madera, ventanas oscuras,
  azotea texturada, terraza de piedra, cripta con nicho secreto y laberinto.
- Residencia principal de piedra, villas de ladrillo/piedra/madera, piscina,
  cabañas y casetas entrables, todas con paredes, suelos y tejados texturados
  (`T_Concrete_Plates_D`, `Bricks2`, `TI_StoneWall_Dif`, `LogWall_A`,
  `WoodFloor_A`, `bluemetal`).
- Muelle de madera con caseta, yate blanco con franja azul y velero.
- Helipuerto con anillo, "H" y helicóptero; pista de tenis, reloj de sol,
  parque infantil, figuras y huevos de pascua.
- Isla vecina (Great St. James) al fondo, barcos, boyas y carteles
  ("LITTLE ST. JAMES", "TEMPLE", "PINK BEACH"). Vehículos activados; es el
  único mapa con vehículos, el resto se genera con `vehicles=no`.
- Validación: `ok=true`, sin errores ni avisos. Round-trip: 3739 → 3739.
- Renders revisados: `/tmp/opencode/st3_renders/isla5_close.png`,
  `isla5_top.png` y la fachada del templo en
  `maps/Isla de Epstein/perspectiva_jugador.png`.

### Paquetes de presentación (`maps/`)

Cada mapa terminado tiene una carpeta con tres imágenes y su `.txt`:

```
maps/
├── INDICE.md
├── Castillo Colorido/
│   ├── portada.png              (1000×1400, carátula vertical)
│   ├── mapa_superior.png        (1400×1000, cenital)
│   ├── perspectiva_jugador.png  (1600×900, primera persona)
│   ├── Castillo Colorido.txt
│   └── LEEME.txt
├── Grove Street/
│   ├── portada.png
│   ├── mapa_superior.png        (1800×820)
│   ├── perspectiva_jugador.png  (1600×900)
│   ├── Grove Street.txt
│   └── LEEME.txt
└── Isla de Epstein/
    ├── portada.png              (1000×1400)
    ├── mapa_superior.png        (1500×1050)
    ├── perspectiva_jugador.png  (1600×900, fachada del templo)
    ├── Isla de Epstein.txt
    └── LEEME.txt
```

- Comando: `python3 cli.py pack` (o `python3 pack_maps.py`).
- La portada se compone con una vista isométrica del propio mapa, degradados
  suaves y texto pixel-art; no hay dependencias ni imágenes externas.
- La perspectiva de Grove está tomada desde la calle mirando al overpass
  (`eye=60,3.2,4`, `yaw=265`, `fov=62`).
- La del castillo mira la fachada sur desde el camino (`eye=0,3,46`).
- El visor dibuja el terreno del mapa (`ground=...`) como plano para que el
  castillo no parezca flotar; Grove y la isla conservan su terreno propio.
- La perspectiva de la isla mira la puerta arqueada del templo desde el camino
  de palmeras (`eye=-84,2.2,26`, `yaw=-13`, `fov=64`).

### Comandos útiles

```bash
cd mcp_st3_map_creator
python3 cli.py self-test

# Castillo
python3 cli.py castle --name "Castillo Colorido" --palette rainbow --preview

# Grove Street (crear + render de verificación)
python3 cli.py grove --overwrite --preview --render --view iso \
  --png /tmp/opencode/st3_renders/grove.png

# Isla de Epstein (crear + render de verificación)
python3 cli.py island --overwrite --render --view iso \
  --png /tmp/opencode/st3_renders/isla.png

# Visor local
python3 cli.py render "Grove Street.txt" --view top --grid \
  --png /tmp/opencode/st3_renders/grove_top.png
python3 cli.py render "Grove Street.txt" --view top --ansi --cols 110 --rows 44

# Validar / leer / previsualizar
python3 cli.py validate "Grove Street.txt"
python3 cli.py preview "Grove Street.txt"
python3 server.py        # servidor MCP por stdio
```

### Arquitectura

- `st3map.py`: `ST3Map`/`MapObject`, `serialize_map`, `parse_map`,
  `validate_map`, `build_castle`, `build_structure`, `create_map`,
  `preview_map`, `list_maps`, `delete_map`, `self_test`.
- `grove.py`: `build_grove_street` y helpers de casas, calles, coches,
  vegetación, cancha y overpass.
- `viewer.py`: `render_map`, `render_to_file`, `save_png`, `to_ansi`,
  proyección iso/top, tipografía 5×7, agrupación de etiquetas.
- `server.py`: transporte JSON-RPC/MCP a mano; 12 herramientas; logs a stderr
  para no contaminar stdout.
- `cli.py`: subcomandos `format`, `catalog`, `castle`, `grove`, `render`,
  `create`, `validate`, `read`, `list`, `preview`, `delete`, `append`,
  `self-test`.
- `catalog_data.py`: datos verificados y paletas; sin dependencias.
