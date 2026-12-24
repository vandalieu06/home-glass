# 07 — Integral Premium: precios de catálogo por medida

**Estado:** Implementada

## Purpose
Que plato, mampara y mueble se cobren al precio del catálogo según medida, vidrio o conjunto, y que no se ofrezcan combinaciones que no se fabrican.

## Context
- Odoo aplica siempre el precio de la medida más pequeña. Un Nature 160x70 se cobra a 211 € y vale 344 €; una A20 de 180 con vidrio decorado, a 324 € y vale 472 €.
- El precio del plato es una tabla ancho × largo que no se puede expresar sumando suplementos por atributo (`price_extra`).
- Se pueden elegir medidas inexistentes, como Nature 85x70. Pasa también en los packs cerrados.
- Solo se ofrecen 7 de las 28 mamparas.
- En los muebles, el catálogo distingue «Conjunto basic», «completo» y «premium». Odoo no tiene «basic», y hay tarifas con otras presentaciones (con encimera, packs).

## Proposed change
1. **Modelo `hg.catalog.price`:** producto, valores de atributo que fijan el precio e importe sin IVA. Editable en el formulario del producto.
2. **Precio de la selección:** la fila cuyos valores están todos en lo elegido. Si un producto tiene tarifa y ninguna fila coincide, la combinación no existe: no se ofrece ni se acepta. Un producto sin tarifa usa su precio actual.
3. **Carga de tarifas** desde `docs/productos/catalogo`: 5 platos (ancho × largo), 28 mamparas (medida × vidrio) y 31 muebles (modelo × conjunto).
4. **El pack:**

| Concepto | Precio sin IVA |
|---|---|
| Reforma | 2.700,00 € |
| Plato: 5 modelos, todos sus colores | Catálogo |
| Mampara: 28 modelos, todos sus acabados | Catálogo |
| Mueble: 31 modelos, todos sus acabados | Catálogo |
| Grifo: KAPPA, mismos modelos que Integral Basic | 245,90 € |
| Materiales varios, con azulejo a elegir (máx. 25 €/m²) | 895,00 € |
| Iluminación perimetral | 150,00 € |
| Sanitario: inodoro Dessin | 289,00 € |

5. STAR y los 4 azulejos blancos dejan de ofrecerse como productos aparte en este pack.
6. La web actualiza el precio del producto al elegir medida; antes de elegir, «Desde» con el más bajo.
7. En packs cerrados, la tarifa solo sirve para ocultar medidas inexistentes; el precio no cambia.

## Technical decision
- **Tabla propia y no `price_extra` ni tarifas de Odoo:** Nature tiene 864 variantes y solo unas 100 medidas con precio, iguales para todos los colores.
- **Precios sin IVA.** En muebles lo confirma el catálogo de Royo. En platos y mamparas es provisional, con un indicio a favor: con el mismo contenido que Integral Basic (6.659,11 €), este pack da 6.739,58 €; si esos precios llevaran IVA, daría unos 6.556 €, menos que el Basic.
- **Tarifas con `noupdate="1"`**, para no pisar lo que la clienta cambie.
- **Muebles, en dos fases:** primero se comparan los 31 con el catálogo y se entrega la lista de diferencias. «Conjunto basic» se añade como valor nuevo. Un mueble dudoso no se ofrece hasta aclararlo.

## Affected files
- `selector_packs/models/hg_catalog_price.py` (nuevo), `security/ir.model.access.csv`
- `selector_packs/controller/main.py`, `static/src/js/selector.js`, `views/product_views.xml`, `views/hg_pack_views.xml`, `views/res_company_views.xml`
- `selector_packs/data/12_opciones_catalogo.xml`, `13_tarifas_catalogo.xml` y `14_integral_premium.xml` (nuevos), `data/06_pack_reforma.xml`
- `selector_packs/migrations/<versión>/post-migrate.py`

## Tests
1. Comparación automática de todas las tarifas cargadas con las tablas de `docs/productos/catalogo`: mismo número de filas e importes.
2. Nature 160x70 = 344 €, A20 de 180 decorado = 472 €, Sansa Set 80 2C completo = 418 €.
3. Nature 85x70 no se puede elegir en ningún pack, y la API lo rechaza.
4. Pack con Nature 180x70, A40 de 180 transparente y Sansa 80 2C completo: 5.569,90 € de base y 6.739,58 € con IVA.
5. El precio de la web coincide con el del PDF en 5 combinaciones distintas.
6. El paso de muebles carga con fluidez en móvil.

## Notas de implementación
- 911 precios: 217 de platos, 278 de mamparas y 416 de muebles. Si el acabado cambia el precio o la disponibilidad (Bassi, Dai, un modelo de Sansa), también forma parte de la fila.
- Se comparan con el catálogo con un script aparte del que los genera. `docs/` no va en el módulo, así que las pruebas automáticas comprueban una muestra.
- **Muebles:** se ofrecen 28. Las diferencias encontradas y lo que queda por aclarar están en `docs/productos/revision_muebles.md`. En una fila dudosa se retira solo la fila, no el producto: Logika Set 80 2C con lavabo y Nature de 120 de ancho.
- **Sansa en Integral BASIC:** pasa a los 4 acabados que se fabrican; Arena Mate y Gris Mate eran un error de transcripción.
- **Materiales (895 €) e iluminación (150 €)** se cobran al precio de su servicio, porque este pack no es de precio cerrado. En la ventana del concepto se ve ese precio en vez del importe y el descuento, que ahí no se aplican.
- «Incluido en» se aplica también en packs sin precio cerrado: el azulejo va dentro de «Materiales varios».
- Cada opción muestra solo lo compatible con las anteriores. Al cambiar una, se quita lo que deje de existir.
- La tarifa solo actúa en los packs web. Si se añade un plato a mano en un pedido, Odoo sigue proponiendo su precio de venta.
- El pie de página de los PDF se edita ahora junto al aviso legal, en la ficha de la compañía.

- Al revisarla se decidió **no enseñar precios en las tarjetas** de `/reformas/packs`. Se quita también su cálculo («Desde» del pack, spec 06).

## Acceptance criteria
- Ninguna combinación se cobra a un precio distinto del catálogo.
- No se ofrece nada que no se fabrique.
