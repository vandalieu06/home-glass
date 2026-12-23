# 02 — Pasos por pack y pantalla «Packs web»

**Estado:** Implementada (2026-12-23), aceptada

## Purpose
Que cada pack defina sus pasos, su orden y los productos de cada uno en una sola pantalla del backoffice, y que el selector muestre lo mismo en español, catalán e inglés.

## Context
- El paso de un producto se deducía buscando palabras en español en su nombre. Al traducirse, el producto desaparecía: Basic Plus tenía 4 pasos en español, 0 en inglés y 1 en catalán.
- La API no usaba el idioma de la página, sino el del navegador: con la página en español y un navegador en inglés o catalán, los pasos llegaban vacíos.
- Las restricciones y el orden de atributos también comparaban textos en español.
- El orden de los pasos era fijo e igual para todos los packs, y añadir un tipo de paso requería programar.
- El navegador guardaba los pasos y no los actualizaba si cambiaban el pack o el idioma.
- `06_pack_reforma.xml` no tenía `noupdate`: cada `-u` pisaba los cambios hechos en los packs.

## Proposed change
1. **Modelos:**
   - `hg.step`: tipos de paso (nombre traducible y orden). De partida: Plato de Ducha, Azulejos, Mampara, Mueble de Baño, Grifo y Sanitario.
   - `hg.pack.step`: paso de un pack, con su orden y sus productos.
   - `pack.products.hg_pack_step_id`: paso al que pertenece cada producto del pack.
2. **Menú Ventas > Packs web**, para responsables de ventas:
   - *Packs*: lista ordenable. En cada pack, nombre, foto, descripción, pasos que se ordenan arrastrando y mano de obra.
   - *Tipos de paso*: crear, renombrar, traducir o archivar.
3. Un pack nuevo empieza con todos los pasos vacíos. **Un paso vacío no sale en la web.**
4. Duplicar un pack copia sus pasos, productos y mano de obra.
5. La ficha normal del producto no cambia. En los packs web se oculta la pestaña «Product Pack», que no conoce los pasos y muestra un «Pack Price» erróneo.
6. La API responde en el idioma de la página, y la selección se guarda por id de atributo.
7. `selector.js` lee siempre pasos y productos del servidor, y descarta los estados guardados con el formato anterior.
8. `06_pack_reforma.xml` pasa a `noupdate="1"`.

## Technical decision
- **El paso va en el pack y no en el producto:** cada pack tiene su orden, y no hay que tocar la vista de productos.
- **Se amplía `pack.products`** en vez de crear otra tabla de productos: conserva los datos actuales y la compatibilidad con el módulo externo.
- **Un producto no se repite en un mismo pack:** la web guarda las opciones por producto. Sí puede ir en pasos distintos en packs distintos.
- **Restricciones y preselecciones por XML ID de cada valor.** Siguen en el código hasta la spec 04.
- **La página envía su idioma** y el servidor solo acepta idiomas instalados.

## Fuera de alcance
Los textos fijos de `selector.js` («Resumen», «Siguiente», «Contacto»...) están solo en español. Traducirlos sería otra spec.

## Affected files
- `selector_packs/models/` (`hg_step.py`, `hg_pack_step.py`, `pack_products.py`, `product_template.py`), `security/ir.model.access.csv`
- `selector_packs/controller/main.py`, `static/src/js/selector.js`
- `selector_packs/views/product_pack_views.xml`, `views/templates.xml`
- `selector_packs/data/00_pasos.xml`, `data/06_pack_reforma.xml`, `i18n/*.po`
- `selector_packs/migrations/15.0.1.1.0/post-migrate.py`, `__manifest__.py`

## Tests
1. Los 4 packs muestran los mismos pasos, productos y opciones en los 3 idiomas, con el navegador en otro idioma.
2. Cambiar de idioma a mitad del selector conserva lo elegido.
3. Arrastrar un paso en el backoffice cambia el orden en la web, y sobrevive a `-u selector_packs`.
4. Crear un pack: trae los pasos vacíos, y solo salen en la web los que tienen productos.
5. Duplicar un pack no altera el original.
6. Producto o paso repetido en un pack: rechazado.
7. Un comercial sin rol de responsable no puede editar pasos.
8. Migración desde el estado de producción e instalación desde cero.

## Acceptance criteria
- Los pasos y productos de un pack se gestionan en una sola pantalla, sin tocar código.
- Ninguna lógica depende del nombre de un producto, atributo o paso.

## Notas de implementación
- **Verificado en local:** los 8 tests, con recorrido completo en Chromium.
- **Migración:** los 64 productos de los 4 packs quedan en su paso y las 4 manos de obra, aparte. Requiere `-u selector_packs`.
- **Adelantado de la spec 04:** el plato ya ofrece blanco, Gris Perla y Grafito en Basic Plus e Integral Basic, y Sansa entra con Set 80 2C y Conjunto Completo marcados.
- El lead y el presupuesto se generan en el idioma de la página que usa el cliente.
- Los pasos creados por la clienta salen en su idioma original hasta que los traduzca.
