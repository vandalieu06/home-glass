# 08 — Guía de uso del backoffice

**Estado:** Confirmada

## Purpose
Que la persona encargada en la empresa gestione los packs sin ayuda técnica.

## Context
- Solo hay documentación técnica (`docs/changes`, `specs/`).
- Las pantallas cambian con las specs 03 a 07, así que la guía se escribe al final.

## Proposed change
`docs/guia-packs.md`, en español, con pasos cortos y capturas:
1. La pantalla «Packs web»: pasos, productos, opciones y conceptos fijos.
2. Cambiar un precio o un texto del presupuesto.
3. Cambiar las opciones de un pack (colores, medidas, acabados).
4. Duplicar un pack, crear uno desde cero, ordenar sus pasos, y publicarlo o retirarlo.
5. Añadir un producto o un tipo de paso: foto, tarifa por medida y traducción.
6. Cambiar las fotos, el logo y la cuenta bancaria.
7. Qué requiere desarrollo y errores frecuentes.

## Technical decision
- **Un solo documento Markdown** en el repo, fácil de mantener y exportable a PDF para la clienta.
- **Capturas con datos ficticios.** La base local contiene clientes reales, que no deben aparecer.

## Affected files
- `docs/guia-packs.md`, `docs/img/guia-packs/` (nuevos)

## Tests
1. Seguir la guía al pie de la letra en local para duplicar, modificar y publicar un pack.
2. Revisar que ninguna captura muestra datos de clientes.

## Acceptance criteria
- Alguien sin conocimientos técnicos crea y publica un pack solo con la guía.
