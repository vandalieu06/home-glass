# 04 — Opciones de cada pack desde el backoffice

**Estado:** Confirmada

## Purpose
Que las opciones de cada pack sean las acordadas y que la clienta pueda crear o cambiar packs sin desarrollo.

## Context
- Colores, vidrios y preselecciones están escritos en `controller/main.py` por XML ID de pack y producto (`_filter_attributes_by_pack`, `_get_preselected_values`, `_is_product_preselected`).
- Un pack creado o duplicado desde el backoffice no tiene XML ID conocido. Comprobado en local: funciona, pero **pierde las restricciones**. Una copia de Basic ofrece los 6 colores de plato, 3 de mampara y el vidrio decorado.
- Un pack nuevo se publica en la web en cuanto se guarda.
- «Gris Cemento» y «Gris Antracita» no existen en el catálogo (son «Gris Perla» y «Grafito»), así que el plato solo sale en blanco.
- La preselección del mueble busca «Set 80 1C», que Sansa no tiene.

## Proposed change
1. En cada línea del pack (`pack.products`):
   - `hg_allowed_value_ids`: valores que se ofrecen. Si no se marca ninguno de un atributo, se ofrecen todos.
   - `hg_default_value_ids`: valores preseleccionados.
2. `hg_pack_label` en el valor de atributo: nombre alternativo en packs cerrados (Gris Perla → «Gris Cemento», Grafito → «Gris Antracita»).
3. `hg_published` en el pack: los nuevos y los duplicados empiezan sin publicar. La migración publica los 4 actuales.
4. `hg_ask_text` en el producto: muestra un campo de texto cuyo contenido va al lead y al PDF.
5. Se eliminan las restricciones y preselecciones del código, y la migración las carga como datos.
6. Productos nuevos o ampliados:
   - **«Azulejo a elegir (máx. 25 €/m²)»**, con campo de texto opcional.
   - **KAPPA**, 3 productos con su foto: cuadrada con mango cuadrado (el actual), cuadrada con mango micro y redonda con mango redondo.
   - **STAR**, atributos Duchón (cuadrado, circular) y Mango (cuadrado, circular, micrófono).

**Opciones por pack**

| | Basic | Basic Plus | Integral Basic |
|---|---|---|---|
| Plato Nature | Blanco | Blanco, Gris Cemento, Gris Antracita | Igual que Basic Plus |
| Azulejo | Blanco mate o brillo **30x90** | A elegir | A elegir |
| Mampara, vidrio transparente | A20 blanca | A20 blanca, negra, aluminio brillo | A40 blanca, negra, aluminio brillo |
| Grifo | — | STAR | KAPPA, 3 modelos |
| Mueble | — | — | Sansa suspendido, Set 80 2C, Conjunto Completo; Blanco Brillo, Arena Mate, Gris Mate o Nogal Arenado |
| Sanitario | — | — | Inodoro Dessin |

## Technical decision
- **Valores en la línea del pack:** al duplicar un pack se copian con él.
- **KAPPA como 3 productos:** la rejilla con fotos ya existe; con variantes habría que mostrar una imagen por opción.
- **Azulejo en Basic: 30x90**, como dicen el último email y la plantilla. Las notas antiguas decían 30x60.
- Los acabados no permitidos de Sansa se restringen en el pack, no se borran del producto: pueden estar en presupuestos anteriores.

## Affected files
- `selector_packs/models/pack_products.py`, `models/product_attribute_value.py` (nuevos), `models/product_template.py`
- `selector_packs/controller/main.py`, `static/src/js/selector.js`, `views/product_pack_views.xml`
- `selector_packs/data/05_productos_simples.xml`, `data/06_pack_reforma.xml`
- `selector_packs/migrations/15.0.1.1/post-migrate.py`

## Tests
1. Cada pack ofrece exactamente las opciones de la tabla, en los 3 idiomas.
2. Duplicar Basic en el backoffice: la copia conserva opciones y conceptos, y no aparece en la web hasta publicarla.
3. Crear un pack desde cero solo con el backoffice, publicarlo y pedir presupuesto.
4. Cambiar un color permitido en el backoffice: la web lo refleja.
5. El texto del azulejo se ve literal en el lead y en el PDF, también con `<`, `&` y saltos de línea.
6. No queda ningún XML ID de pack en `controller/main.py`.

## Acceptance criteria
- Un usuario de Ventas con permiso sobre productos crea un pack completo sin tocar código.
- Las opciones coinciden con las acordadas.
