# 02 — Categoría como campo del producto

**Estado:** Confirmada

## Purpose
Que el selector muestre los mismos pasos en español, catalán e inglés, y que la clienta pueda añadir o renombrar productos sin romperlo.

## Context
- `_get_product_category` busca palabras en español en el nombre («plato», «mampara», «grifo»...). Al traducirse el nombre, el producto pasa a «otro» y desaparece. Basic Plus tiene 4 pasos en español, 0 en inglés y 1 en catalán.
- La API no usa el idioma de la página, sino el del navegador: con la página en español y un navegador en inglés o catalán, el paso «Plato» llega vacío (comprobado en local).
- Las restricciones y el orden de atributos también comparan textos en español («color», «vidrio», «Modelo»).
- El navegador guarda los pasos en `localStorage` y no los actualiza si cambian el pack o el idioma.

## Proposed change
1. Campo `hg_category` (selección: plato, azulejo, mampara, mueble, grifo, sanitario) en `product.template`, visible en su formulario.
2. `_get_product_category` devuelve ese campo. Un producto sin categoría no se ofrece, y el formulario del pack avisa de ello.
3. La API responde en el idioma de la página.
4. La selección se identifica por el id del atributo, no por su nombre.
5. `selector.js` lee siempre pasos y productos del servidor, y cambia `STORAGE_KEY` para descartar estados antiguos.
6. La migración rellena `hg_category` en los productos actuales por XML ID. Los datos XML lo incluyen para instalaciones nuevas.

## Technical decision
- **Campo de selección y no `product.category`**: esta última se usa para contabilidad e inventario, y cambiarla tendría efectos ajenos a la web.
- **Los pasos no son ampliables desde el backoffice.** Un paso nuevo (por ejemplo, «Suelo») requiere desarrollo; productos nuevos dentro de los 6 pasos, no.
- **Dependencia y orden de atributos del mueble** (`Modelo` → `Acabado` → `Tipo`): por XML ID del atributo.

## Fuera de alcance
Los textos fijos de `selector.js` («Resumen», «Siguiente», «Contacto»...) están solo en español. Traducirlos sería otra spec.

## Affected files
- `selector_packs/models/product_template.py` (nuevo), `models/__init__.py`, `__init__.py`
- `selector_packs/controller/main.py`, `static/src/js/selector.js`
- `selector_packs/views/product_pack_views.xml`
- `selector_packs/data/02` a `05`, `migrations/15.0.1.1/post-migrate.py`, `__manifest__.py`

## Tests
1. Los 4 packs actuales muestran los mismos pasos y productos en los 3 idiomas.
2. Página en español con navegador en inglés: ningún paso sale vacío.
3. Renombrar un producto: sigue en su paso.
4. Tras la migración, todos los productos usados en packs, salvo la mano de obra, tienen categoría.
5. Cambiar de idioma a mitad del selector: conserva lo elegido y no da error.

## Acceptance criteria
- Mismo número de pasos en los 3 idiomas.
- Ninguna lógica depende del nombre de un producto o atributo.
