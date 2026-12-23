# 06 — Precios en la web, y textos y desglose en el PDF

**Estado:** Confirmada

## Purpose
Que web y PDF muestren el mismo total con IVA, y que el PDF contenga los textos de las plantillas de la clienta y tenga su imagen de marca.

## Context
- La web muestra el total sin IVA y sin avisar; el PDF, con IVA. Para el mismo Basic: 1.295,57 € y 1.567,64 €.
- El precio de las tarjetas está comentado en `views/templates.xml`.
- El PDF no tiene descripciones, referencias, desglose de IVA ni condiciones, y usa `o.origin` (que incluye el nombre del cliente) como nombre del pack.
- El total del PDF sale con el símbolo repetido («1.567,64 € €») y el comercial aparece como «Public user». Ambos se corrigen.

## Proposed change
**Web**
1. Tarjeta: total con IVA en packs cerrados y «Desde X €» en Integral Premium.
2. Pasos de un pack cerrado: sin precio por producto.
3. Resumen: opciones elegidas y total, con «IVA incluido». En packs cerrados, sin importe por línea.
4. Texto del IVA reducido bajo el total, en el resumen.

**PDF**
1. Datos de la empresa y del cliente, nombre del pack, número y fecha.
2. Por concepto: título, referencia, descripción, opciones elegidas, importe, descuento si lo hay y total.
3. Base e IVA por cada tipo, y total.
4. «En el momento de la emisión de la factura se aplicarán los impuestos vigentes».
5. Condiciones de aceptación, financiación a 12 meses sin intereses y pago del 50% al aceptar, 40% antes de la instalación y 10% al terminar, por transferencia.
6. Texto literal del IVA reducido:

> En caso de tratarse de vivienda habitual, podríamos acogernos al IVA reducido del 10% siempre y cuando se esté empadronado en la vivienda y en el DNI aparezca esa dirección (art. 91.Uno.2 10ª de la Ley 37/1992 del 28 de diciembre del Impuesto del Valor Añadido).

**Diseño del PDF**
1. Logo de Home Glass en la cabecera, con la dirección y los teléfonos, como en los originales.
2. Verdes del logo como colores del documento: cabeceras de tabla y total. Se quitan el naranja y los grises actuales.
3. Misma estructura que los originales (datos, conceptos, impuestos, importes y condiciones), con mejor espaciado, jerarquía y alineación de importes.
4. Pie con los datos de la empresa y «Pág. X de Y».
5. Antes de darlo por bueno, se enseña al usuario un PDF de Basic y otro de Integral Basic.

**Ajustes sobre las plantillas**

| Plantilla | Se imprime |
|---|---|
| «PROMOCION MOD. 120 TRANSPARENTE» | «MAMPARA MOD. A-20 TRANSPARENTE» |
| «Cromo brillo» como color a elegir | «Aluminio brillo» |
| Basic: «Color cromo brillo» | «Color blanco» |
| Integral Basic: «Instalación de la mampara no incluida en el precio» | «Instalación de la mampara incluida en el precio» |
| Integral Basic: «Columna de ducha Redonda STAR con monomando KAPPA» | «Columna de ducha con monomando KAPPA» y el modelo elegido |
| Título del plato con «BLANCO 160X70» o «180 X 70» | Sin color ni medida; se añaden los elegidos |
| Basic Plus titulada «PREMIUM» | Nombre real del pack |
| Erratas («colocaación», «abtes», «seguirdad», «borrada»...) | Corregidas |

## Technical decision
- **Textos tomados de los 5 PDF originales**, no de su conversión a Markdown, que mezcla filas de las tablas.
- **Cuenta bancaria:** se lee de las cuentas de la empresa en Odoo y no se escribe en el código. Sin cuenta configurada, la frase no aparece. Hay que darla de alta en producción.
- **Aviso de protección de datos:** no se copia el de las plantillas, que cita una ley sustituida. Queda preparado el bloque para el texto que envíe la clienta.
- **Basic y el texto del IVA reducido:** este pack ya lleva un 10% parcial. Se imprime igualmente, porque la clienta lo pide en todos.
- **El PDF sigue la marca de los presupuestos originales, no los colores de `DESIGN.md`**, que se mantiene para la web. Se anota esta excepción en `DESIGN.md`.
- El logo sale de la empresa en Odoo, para poder cambiarlo sin desarrollo.

## Affected files
- `selector_packs/views/report_views.xml`, `views/templates.xml`
- `selector_packs/static/src/js/selector.js`, `static/src/css/selector.css`
- `DESIGN.md`
- `selector_packs/controller/main.py`, `data/08_conceptos_pack.xml`, `i18n/*.po`

## Tests
1. En cada pack, tarjeta, resumen, lead y PDF dan el mismo total con IVA.
2. Comparar cada PDF con su plantilla: conceptos, importes, base e IVA. Las únicas diferencias son las de la tabla.
3. Basic muestra dos tipos de IVA: 81,00 € al 10% y 143,64 € al 21%.
4. PDF sin cortes de fila entre páginas en Integral Basic, que es el más largo.
5. Sin cuenta bancaria configurada, el PDF se genera sin esa frase.
6. Los presupuestos anteriores se siguen pudiendo imprimir.

## Acceptance criteria
- El cliente ve el mismo precio en todo el proceso y siempre sabe si lleva IVA.
- El PDF puede sustituir a la plantilla actual y se reconoce como un documento de Home Glass.
