# 09 — Modelo propio de packs, sin el módulo externo

**Estado:** Implementada

## Purpose
Que los packs de la web tengan su propio modelo, a la medida del selector, y dejar de depender de `product_combo_pack`. Se hace antes de la 03 porque las specs 03, 04, 05 y 07 se construyen encima.

## Context
De `product_combo_pack` solo se usan la casilla `is_pack` y la tabla `pack.products`. A cambio:
- Calcula mal «Pack Price» y no deja editar un pack sin productos.
- Añade a los pedidos el botón «Add Product Pack», que no se usa, y modifica la confirmación de pedidos con código pensado para otro tipo de packs.
- Da permiso de edición sobre las líneas de los packs a cualquier usuario interno.
- Está modificado en este repo (`base_product_id`, `is_labour`), así que no se puede actualizar sin perder esos cambios.

Además, un pack web es hoy un producto de tipo servicio, con campos que no le corresponden (impuestos, compra, variantes) y presente en las búsquedas de productos.

En la copia de producción, el módulo solo lo usan los 4 packs, ninguna línea de pedido contiene un pack y ningún otro módulo depende de él, salvo `selector_packs`.

## Proposed change

**Modelos**

| Modelo | Contenido |
|---|---|
| `hg.pack` (nuevo) | Nombre y descripción traducibles, foto, orden y activo |
| `hg.pack.step` (spec 02) | Paso de un pack; `pack_id` apunta ahora a `hg.pack` |
| `hg.pack.line` (nuevo) | Producto que se muestra en un paso. Sustituye a `pack.products` |
| `hg.pack.concept` (nuevo) | Servicio siempre incluido y su cantidad. Sustituye a la mano de obra; la spec 03 le añade importes y textos |

**Comportamiento**
1. «Packs web» conserva el aspecto y el funcionamiento de la spec 02. Un pack vacío se puede guardar y editar.
2. Las direcciones no cambian: `/reformas/packs/<id>` mantiene los números actuales.
3. Las fotos de packs se sirven en `/homeglass/pack/<id>/image/<campo>`. `/homeglass/image/...` queda solo para productos de packs.
4. Lectura para usuarios internos; edición solo para responsables de Ventas.
5. `selector_packs` pasa a depender directamente de `stock` y `sale_management`, que hoy llegan a través del módulo externo.

**Migración**
1. Crea los 4 packs con el mismo id, y conserva nombre, descripción, traducciones, foto y orden.
2. Coloca los productos en sus pasos y pasa la mano de obra a conceptos.
3. Archiva los 4 productos antiguos, sin borrarlos.
4. Se detiene con un error, sin cambiar nada, si el número de packs, productos o fotos no coincide al terminar.

**Retirada de `product_combo_pack`, en pasos separados**
1. Actualizar `selector_packs` y revisar los packs.
2. Copia de seguridad y desinstalar el módulo desde Aplicaciones. Borra su tabla y no tiene vuelta atrás sin la copia.
3. En una versión posterior, borrar su carpeta del repo. Antes no: Odoo la necesita para desinstalarlo bien.

## Technical decision
- **Modelo propio y no producto:** el presupuesto lleva los productos elegidos y los conceptos, nunca el pack.
- **Se conservan los ids** para no romper enlaces guardados ni necesitar redirecciones.
- **Una sola migración desde la 1.0.** La de la spec 02 no ha salido de local, así que se sustituye en vez de encadenar dos.
- **La desinstalación no va en la migración:** borra datos, y conviene comprobar antes el resultado.

## Efecto en otras specs
- **03:** precio cerrado e importes en `hg.pack`, `hg.pack.step` y `hg.pack.concept`. El pedido guarda de qué pack viene.
- **04:** opciones permitidas y preselección en `hg.pack.line`; publicación en `hg.pack`.
- **05:** Premium y Premium Plus se crean como `hg.pack`.
- **07:** sin cambios de fondo; las tarifas siguen en los productos.

Ya ajustadas en sus documentos. Orden: 09, 03, 04, 05, 06, 07, 08.

## Affected files
- `selector_packs/models/`: `hg_pack.py`, `hg_pack_line.py`, `hg_pack_concept.py` (nuevos), `hg_pack_step.py`; se eliminan `pack_products.py` y `product_template.py`
- `selector_packs/security/ir.model.access.csv`
- `selector_packs/controller/main.py`, `views/product_pack_views.xml` (pasa a `hg_pack_views.xml`), `views/templates.xml`
- `selector_packs/data/06_pack_reforma.xml`, `i18n/*.po`
- `selector_packs/migrations/`, `__manifest__.py`
- `selector_packs/tests/` (nuevo)
- `AGENTS.md`

## Tests
Los marcados con (A) quedan como pruebas automáticas en el repo, las primeras del proyecto.
1. (A) Pack nuevo con sus pasos vacíos; se puede editar sin productos.
2. (A) Duplicar un pack copia pasos, productos y conceptos sin alterar el original. Producto o paso repetido: rechazado.
3. (A) Un comercial no puede editar packs; un responsable sí.
4. (A) Mismos pasos y productos en los 3 idiomas.
5. (A) Acceso al PDF con y sin token (spec 01).
6. Migración desde la copia de producción: mismos ids, textos en 3 idiomas, fotos, pasos y productos.
7. Los 4 packs dan los mismos presupuestos y totales que antes de migrar.
8. Tras desinstalar `product_combo_pack`: web, backoffice y PDF funcionan, y se puede confirmar un pedido.
9. Instalación desde cero sin el módulo externo.
10. Los presupuestos anteriores se abren e imprimen igual.

## Acceptance criteria
- Nada en `selector_packs` hace referencia a `product_combo_pack`, `is_pack` ni `pack.products`, salvo la migración.
- La clienta no nota diferencias en la web, y sus fotos y textos se conservan.

## Notas de implementación
- Pruebas: 12 automáticas, superadas en la copia de producción, sin `product_combo_pack` y en una instalación desde cero. Se lanzan con `./ctl.sh test` desde `server/`.
- Totales, productos, opciones y fotos de los 4 packs, iguales antes y después de migrar, en los 3 idiomas.
- La migración se detiene si no cuadran packs, mano de obra, fotos o productos nuestros. Los productos creados a mano que la web no mostraba, o repetidos en un pack, no se migran y se avisa en el log.
- **Arreglo de la spec 01:** al reutilizar un contacto, el lead toma el email y el teléfono de su ficha. Antes, si el teléfono coincidía pero estaba escrito de otra forma, Odoo podía cambiarlo en la ficha.
- `product_combo_pack` sigue instalado en local y en producción. La desinstalación se ha probado en una copia: no deja restos y se puede confirmar un pedido.
