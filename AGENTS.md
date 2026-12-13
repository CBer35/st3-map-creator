# AGENTS.md

Este repositorio crea mapas para **Slendytubbies 3 v0.3.6a** mediante un servidor MCP.

## Instrucción principal

Antes de crear o modificar un mapa, lee y sigue **[`SYSTEM_PROMPT.md`](SYSTEM_PROMPT.md)**. Es el contrato de estilo y de flujo de trabajo.

Resumen no negociable:

1. **Texturas naturales primero.** Usa `tex=<nombre>` en paredes, suelos, tejados, rocas, madera, metal, arena, tierra, agua y vegetación.
2. **No uses `col=` para superficies grandes.** Un bloque de color saturado no es un material; produce el efecto “plastilina”.
3. `col` solo para tintes suaves, luces, textos, adornos pequeños o cuando no exista ninguna textura adecuada.
4. Consulta `list_textures` antes de elegir materiales y no inventes nombres.
5. Valida (`validate_map`) y renderiza (`render_map` en `iso` y `first`) antes de entregar.

## Comandos útiles

```bash
python3 cli.py format
python3 cli.py catalog
python3 cli.py textures --category madera
python3 cli.py self-test
```

Servidor MCP:

```bash
python3 server.py
```
