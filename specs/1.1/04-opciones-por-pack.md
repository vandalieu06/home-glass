# 04 — Opciones de cada pack desde el backoffice

**Estado:** Implementada

## Purpose
Que las opciones de cada pack sean las acordadas y que la clienta pueda crear o cambiar packs sin desarrollo.

## Context
- Colores, vidrios y preselecciones están escritos en `controller/main.py` por XML ID de pack y producto (`PACK_ALLOWED_VALUES`, `PACK_DEFAULT_VALUES`, `_is_product_preselected`).
- Un pack creado o duplicado desde el backoffice no tiene XML ID conocido y **no lleva restricciones**: una copia de Basic ofrece los 6 colores de plato, 3 de mampara y el vidrio decorado.
- Un pack nuevo se publica en la web en cuanto se guarda.
- «Gris Cemento» y «Gris Antracita» se llaman «Gris Perla» y «Grafito» en el catálogo. Desde la spec 02 salen con el nombre del catálogo.

## Proposed change
1. Dentro de cada paso, en **Packs web**, por cada producto (`hg.pack.line`):
   - `allowed_value_ids`: valores que se ofrecen. Si no se marca ninguno de un atributo, se ofrecen todos.
   - `default_value_ids`: valores preseleccionados.
   - `info_text`: aviso que ve el cliente junto al producto.
2. `hg_pack_label` en el valor de atributo: nombre alternativo en packs cerrados (Gris Perla → «Gris Cemento», Grafito → «Gris Antracita»).
3. `is_published` en `hg.pack`, visible en la lista de «Packs web»: los nuevos y los duplicados empiezan sin publicar. La migración publica los 4 actuales.
4. Botón «Ver en la web» en el pack. Los usuarios internos pueden probar un pack sin publicar.
5. Se eliminan las restricciones y preselecciones del código, y la migración las carga como datos.
6. Productos nuevos o ampliados:
   - **«Azulejo a elegir por la propiedad (máx. 25 €/m²)»**: paso informativo. El cliente no elige ni escribe nada; se concreta al contactar con él, como en las plantillas.
   - **KAPPA**, 3 productos con su foto: cuadrada con mango cuadrado (el actual), cuadrada con mango micro y redonda con mango redondo.
   - **STAR**, atributos Duchón (cuadrado, circular) y Mango (cuadrado, circular, micrófono).

**Opciones por pack**

| | Basic | Basic Plus | Integral Basic |
|---|---|---|---|
| Plato Nature | Blanco | Blanco, Gris Cemento, Gris Antracita | Igual que Basic Plus |
| Azulejo | Blanco mate o brillo **30x90** | A elegir por la propiedad (informativo) | Igual que Basic Plus |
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
- `selector_packs/models/product_attribute_value.py` y `product_template.py` (nuevos), `hg_pack.py`, `hg_pack_line.py`
- `selector_packs/controller/main.py`, `static/src/js/selector.js`, `views/hg_pack_views.xml`
- `selector_packs/data/05_productos_simples.xml`, `data/06_pack_reforma.xml`
- `selector_packs/migrations/<versión>/post-migrate.py`

## Tests
1. Cada pack ofrece exactamente las opciones de la tabla, en los 3 idiomas.
2. Duplicar Basic en el backoffice: la copia conserva opciones y conceptos, y no aparece en la web hasta publicarla.
3. Crear un pack desde cero solo con el backoffice, publicarlo y pedir presupuesto.
4. Cambiar un color permitido en el backoffice: la web lo refleja.
5. En Basic Plus e Integral Basic, el azulejo es informativo y sale en el presupuesto como «a elegir por la propiedad».
6. No queda ningún XML ID de pack en `controller/main.py`.

## Acceptance criteria
- Un usuario de Ventas con permiso sobre productos crea un pack completo sin tocar código.
- Las opciones coinciden con las acordadas.

## Notas de implementación
- **Sin campo de texto para el azulejo**, a petición del usuario: se elige al hablar con el cliente. En Basic y Premium sí se elige entre blanco mate y brillo.
- El aviso está en el producto dentro del pack, no en la ficha del producto, para no añadir nada a la vista normal.
- **Duchón y mango de STAR no generan variantes** (`no_variant`): no cambian el precio y así no se toca la variante que ya está en presupuestos. La elección va en el texto de la línea.
- Los nombres de pack («Gris Cemento», «Gris Antracita») se editan en el atributo, columna «Nombre en packs», y solo se usan en packs de precio cerrado.
- «Grifo KAPPA» pasa a «Columna KAPPA cuadrada con mango cuadrado» e «Inodoro Sanitario» a «Inodoro Dessin».
- Datos en `data/09_opciones_pack.xml`; la migración `15.0.1.1.2` lo carga en bases ya instaladas y publica los packs activos.
- Web: las fotos de la rejilla se ven enteras, porque recortadas no se distinguían las tres KAPPA. Un producto sin foto ya no muestra un recuadro gris.
- «Azulejo a elegir» no tiene foto; se puede añadir en el producto.
- En la rejilla, un producto sin nada que elegir ni aviso se queda marcado en ella; la ficha individual solo se abre cuando aporta algo. Se avanza siempre con «Siguiente».
