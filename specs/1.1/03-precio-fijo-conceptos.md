# 03 — Precio fijo por conceptos, IVA y validación

**Estado:** Confirmada

## Purpose
Que cada pack cerrado cueste exactamente lo acordado, sin depender de lo que elija el cliente, y que la clienta pueda cambiar importes desde el backoffice.

## Context
- Todos los packs tienen precio 0 € y el total sale de sumar productos. Integral Basic da 5.059,58 € con IVA y debe costar 6.659,11 €.
- Faltan conceptos: «Materiales varios» en todos e «Iluminación perimetral» en los integrales. El azulejo se cobra como un solo m².
- El servidor acepta cualquier producto o valor que envíe el navegador.
- `06_pack_reforma.xml` no tiene `noupdate`: cada `-u` pisa los cambios hechos en los packs desde el backoffice.

## Proposed change
**Modelo `hg.pack.concept`** (concepto del pack), editable en el formulario del pack:

| Campo | Uso |
|---|---|
| `pack_id`, `sequence` | Pack y orden |
| `name`, `description` | Título y texto del PDF, traducibles |
| `reference` | Referencia del PDF |
| `price_unit`, `discount` | Importe sin IVA y descuento |
| `tax_id` | IVA |
| `category` | Paso al que corresponde, si lo hay |
| `product_id` | Producto de la línea cuando no hay paso (reforma, iluminación) |
| `price_source` | `fijo` o `catalogo` (spec 07) |

**Reglas**
1. Un pack con conceptos genera una línea de pedido por concepto, con su importe. Si tiene paso, el producto de la línea es la variante elegida, y la elección se añade al texto.
2. Un pack sin conceptos conserva el cálculo actual (suma de productos).
3. El formulario del pack muestra base, IVA y total calculados.
4. `create_lead` rechaza productos que no sean del pack, valores no permitidos, combinaciones inexistentes y pasos sin completar. El precio se calcula siempre en el servidor.
5. Se elimina el respaldo silencioso de `_resolve_variant` a la primera variante.
6. `06_pack_reforma.xml` pasa a `noupdate="1"`.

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
- `selector_packs/models/hg_pack_concept.py`, `models/product_template.py`
- `selector_packs/security/ir.model.access.csv` (nuevo)
- `selector_packs/controller/main.py`, `views/product_pack_views.xml`
- `selector_packs/data/06_pack_reforma.xml`, `data/08_conceptos_pack.xml` (nuevo)
- `selector_packs/migrations/15.0.1.1/post-migrate.py`, `__manifest__.py`

## Tests
1. Presupuesto de Basic, Basic Plus e Integral Basic: base, IVA y total iguales a la tabla, al céntimo.
2. Cambiar la medida del plato no cambia el total.
3. Enviar a la API un producto de otro pack, un color no permitido o un paso vacío: error, y no se crea lead ni pedido.
4. Cambiar un importe en el backoffice: se refleja en la web y en el PDF, y sobrevive a `-u selector_packs`.
5. Un pack sin conceptos sigue sumando sus productos.
6. Los presupuestos anteriores no cambian de importe.

## Acceptance criteria
- Web, lead, pedido y PDF dan el mismo total.
- Los importes se editan sin tocar código.
