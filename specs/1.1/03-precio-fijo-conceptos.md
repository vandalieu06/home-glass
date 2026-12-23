# 03 — Precio fijo por conceptos, IVA y validación

**Estado:** Implementada

## Purpose
Que cada pack cerrado cueste exactamente lo acordado, sin depender de lo que elija el cliente, y que la clienta pueda cambiar importes desde el backoffice.

## Context
- Todos los packs tienen precio 0 € y el total sale de sumar productos. Integral Basic da 5.059,58 € con IVA y debe costar 6.659,11 €.
- Faltan conceptos: «Materiales varios» en todos e «Iluminación perimetral» en los integrales. El azulejo se cobra como un solo m².
- El servidor acepta cualquier producto o valor que envíe el navegador.

## Proposed change
El presupuesto se compone en **Packs web**, sin pantallas aparte:

1. **En cada paso del pack** (`hg.pack.step`): texto y referencia para el PDF, importe sin IVA, descuento, IVA y origen del precio (`fijo` o `catalogo`, spec 07).
2. **Conceptos fijos** (`hg.pack.concept`, creado en la spec 09), que el cliente no elige: reforma, iluminación... Se les añaden los mismos campos.
3. **Casilla «Precio cerrado»** en el pack. Sin ella, se conserva el cálculo actual (suma de productos).
4. Base, IVA y total calculados a la vista en el formulario.

**Reglas**
1. Un pack de precio cerrado genera una línea de pedido por concepto fijo y otra por paso, con su importe. En los pasos, el producto de la línea es la variante elegida, y la elección se añade al texto.
2. `create_lead` rechaza productos que no sean del pack, valores no permitidos, combinaciones inexistentes y pasos sin completar. El precio se calcula siempre en el servidor.
3. Se elimina el respaldo silencioso de `_resolve_variant` a la primera variante.
4. El pedido guarda de qué pack viene (`hg_pack_id`).

**Importes (sin IVA)**

| Concepto | Basic | Basic Plus | Premium | Premium Plus | Integral Basic |
|---|---:|---:|---:|---:|---:|
| Reforma | 750,00 | 865,00 | 1.440,00 | 1.440,00 | 2.700,00 |
| Plato | 285,00 | 360,00 −18% | 285,00 | 360,00 −18% | 325,00 |
| Grifo | — | 182,00 | 182,00 | 182,00 | 245,90 |
| Materiales varios | 60,00 | 110,00 | 120,00 | 110,00 | 895,00 |
| Mampara | 399,00 | 431,00 | 431,00 | 431,00 | 480,50 |
| Iluminación perimetral | — | — | — | — | 150,00 |
| Sanitario | — | — | — | — | 289,00 |
| Mueble | — | — | — | — | 418,00 |
| **Base** | **1.494,00** | **1.883,20** | **2.458,00** | **2.458,20** | **5.503,40** |
| **Total con IVA** | **1.718,64** | **2.278,67** | **2.974,18** | **2.974,42** | **6.659,11** |

IVA del 21% en todo, salvo Reforma y Materiales de **Basic**, al 10% (provisional).

## Technical decision
- **Conceptos y no un único importe:** el PDF necesita el desglose y el total queda respaldado por líneas reales del pedido.
- **Redondeo global en la compañía** (`round_globally`). Comprobado en local con los 5 packs: el redondeo por línea da 6.659,12 € en Integral Basic y el global, 6.659,11 €; los demás no cambian. **Afecta a todas las facturas de esta base de datos**, así que se avisa antes a la clienta.
- **Línea con la variante elegida:** conserva color y medida. El stock se trata como hasta ahora (1 unidad por línea).

## Affected files
- `selector_packs/models/hg_pack.py`, `hg_pack_concept.py`, `hg_pack_step.py` y `sale_order.py` (nuevo)
- `selector_packs/security/ir.model.access.csv`
- `selector_packs/controller/main.py`, `views/hg_pack_views.xml`
- `selector_packs/data/06_pack_reforma.xml`, `data/08_conceptos_pack.xml` (nuevo)
- `selector_packs/migrations/<versión>/post-migrate.py`, `__manifest__.py`

## Tests
1. Presupuesto de Basic, Basic Plus e Integral Basic: base, IVA y total iguales a la tabla, al céntimo.
2. Cambiar la medida del plato no cambia el total.
3. Enviar a la API un producto de otro pack, un color no permitido o un paso vacío: error, y no se crea lead ni pedido.
4. Cambiar un importe en el backoffice: se refleja en la web y en el PDF, y sobrevive a `-u selector_packs`.
5. Un pack sin «Precio cerrado» sigue sumando sus productos.
6. Los presupuestos anteriores no cambian de importe.

## Acceptance criteria
- Web, lead, pedido y PDF dan el mismo total.
- Los importes se editan sin tocar código.

## Notas de implementación
- Los importes iniciales están en `data/08_conceptos_pack.xml`. La migración `15.0.1.1.1` carga ese mismo archivo en las bases ya instaladas, así que no se escriben dos veces.
- **Campo «Incluido en» en cada paso:** lo elegido sale como texto dentro de un concepto fijo («Incluye: Azulejo Blanco Brillo 30x60»), sin línea ni importe propios. Se usa para el azulejo, dentro de «Materiales varios». Ese producto no llega al pedido ni al albarán.
- La descripción de cada concepto admite varios renglones y sale en el presupuesto y en la factura. Un servicio nuevo se puede crear desde el propio concepto.
- **El resumen de la web pide el total al servidor** (`validate_selections`): muestra base, IVA y total. En los packs cerrados desaparecen los precios por producto, previsto en la 06, porque ya no sumaban el total.
- Cada línea del pedido lleva el color y la medida elegidos, y ese texto pasa a la factura.
- El origen del precio «catálogo» se deja para la spec 07, la única que lo usa.
- Un pack duplicado copia también sus importes. Un paso vacío no suma, aunque tenga importe.
- Las líneas usan el IVA del concepto o, si está vacío, el del producto.
