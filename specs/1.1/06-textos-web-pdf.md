# 06 — Precios en la web, y diseño y textos del presupuesto y la factura

**Estado:** Implementada

## Purpose
Que web y PDF muestren el mismo total con IVA, y que el PDF contenga los textos de las plantillas de la clienta y tenga su imagen de marca. La factura comparte ese diseño.

## Context
- Desde la spec 03, el resumen de la web ya muestra base, IVA y total, y los packs cerrados no enseñan precios por producto. Falta el precio en las tarjetas.
- La factura conserva las líneas del presupuesto, pero usa la plantilla estándar de Odoo.
- El precio de las tarjetas está comentado en `views/templates.xml`.
- El PDF no tiene descripciones, referencias, desglose de IVA ni condiciones, y usa `o.origin` (que incluye el nombre del cliente) como nombre del pack.
- El total del PDF sale con el símbolo repetido («1.567,64 € €») y el comercial aparece como «Public user». Ambos se corrigen.

## Proposed change
**Web**
1. Tarjeta: total con IVA en packs cerrados y «Desde X €» en Integral Premium. *Retirado en la spec 07: las tarjetas no enseñan precio.*
2. Texto del IVA reducido bajo el total, en el resumen.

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
5. Antes de darlo por bueno, se enseñan al usuario un presupuesto y una factura de Basic y de Integral Basic.

**Factura**
1. Mismo diseño que el presupuesto: cabecera, colores, tabla de conceptos, IVA por tipo, total y pie. Las piezas comunes se escriben una sola vez.
2. Se aplica a las facturas y abonos de cliente, vengan o no de la web. Las de proveedor no cambian.
3. Conserva lo propio de una factura: número, fecha, vencimiento, NIF del cliente, plazo, forma y referencia de pago, importe pendiente y factura rectificada.
4. No lleva los textos de aceptación ni de financiación, que son del presupuesto.
5. Una factura de anticipo muestra su única línea, y la final, todas las líneas menos lo ya cobrado.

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
| Color, medida y formas «a elegir» en las descripciones | Fuera: el presupuesto lista lo que ha elegido el cliente |
| Basic: azulejo «TRIPOLI... PAMESA» | El azulejo elegido, sin marca ni modelo |
| «(Max. 25€/m2)» en la descripción de los materiales | Fuera, pendiente de la clienta; sigue en el nombre del azulejo |
| Referencias que repiten el título (REFORMA, GRIFOS...) o llevan la medida (PLA160X70) | No se imprimen; las demás van tras el título |
| Erratas («colocaación», «abtes», «seguirdad», «borrada»...) | Corregidas |

## Technical decision
- **Textos tomados de los 5 PDF originales**, no de su conversión a Markdown, que mezcla filas de las tablas.
- **Cuenta bancaria:** se lee de las cuentas de la empresa en Odoo y no se escribe en el código. Sin cuenta configurada, la frase no aparece. Hay que darla de alta en producción.
- **Aviso de protección de datos:** no se copia el de las plantillas, que cita una ley sustituida. Queda preparado el bloque para el texto que envíe la clienta.
- **Basic y el texto del IVA reducido:** este pack ya lleva un 10% parcial. Se imprime igualmente, porque la clienta lo pide en todos.
- **El PDF sigue la marca de los presupuestos originales, no los colores de `DESIGN.md`**, que se mantiene para la web. Se anota esta excepción en `DESIGN.md`.
- **La factura hereda de la plantilla estándar** (`account.report_invoice_document`) en vez de sustituirla: así se conservan los datos legales y lo que añadan otros módulos, como el código QR.
- El logo sale de la empresa en Odoo, para poder cambiarlo sin desarrollo.

## Affected files
- `selector_packs/views/report_layout.xml` (nuevo, piezas comunes), `views/report_views.xml`, `views/report_invoice.xml` (nuevo), `views/templates.xml`
- `selector_packs/static/src/css/report.css` (nuevo), `models/res_company.py` y `views/res_company_views.xml` (nuevos)
- `selector_packs/static/src/js/selector.js`, `static/src/css/selector.css`
- `DESIGN.md`
- `selector_packs/controller/main.py`, `models/hg_pack.py`, `models/hg_pack_line.py`, `data/11_textos_presupuesto.xml` (nuevo), `migrations/15.0.1.1.4/`, `i18n/*.po`

## Tests
1. En cada pack, tarjeta, resumen, lead y PDF dan el mismo total con IVA.
2. Comparar cada PDF con su plantilla: conceptos, importes, base e IVA. Las únicas diferencias son las de la tabla.
3. Basic muestra dos tipos de IVA: 81,00 € al 10% y 143,64 € al 21%.
4. PDF sin cortes de fila entre páginas en Integral Basic, que es el más largo.
5. Sin cuenta bancaria configurada, el PDF se genera sin esa frase.
6. Los presupuestos y facturas anteriores se siguen pudiendo imprimir.
7. Factura de Basic y de Integral Basic: mismas líneas, IVA y total que su presupuesto. También un anticipo del 50%, su factura final, un abono y una factura hecha a mano.
8. Una factura de proveedor no cambia.

## Acceptance criteria
- El cliente ve el mismo precio en todo el proceso y siempre sabe si lleva IVA.
- El PDF puede sustituir a la plantilla actual y se reconoce como un documento de Home Glass.

## Notas de implementación
- **Datos que hay que rellenar en cada base** (Ajustes > Empresas): logo, nombre fiscal, dirección, teléfono, email y NIF; y la cuenta bancaria en el contacto de la empresa. Lo que falte no se imprime.
- **Cuenta bancaria:** se elige en cada presupuesto («Cuenta para el pago») y pasa a sus facturas, donde se puede cambiar en borrador («Banco destinatario»). Vacía, se usa la primera de la empresa. La factura la imprime con texto propio, porque la traducción española de Odoo la omite. Las plantillas traen dos distintas (PRE/25704 lleva otra); falta que la clienta confirme cuál.
- **Aviso legal:** campo «Aviso legal del presupuesto» en la empresa. Vacío, no aparece.
- El precio «Desde» es el total de la combinación más barata que ofrece el pack, con el mismo cálculo que el presupuesto.
- El presupuesto se imprime en el idioma del contacto. Ya no muestra comercial ni «Válido por 30 días», que no estaban en los originales; si el pedido tiene fecha de validez, sale.
- **Anticipos:** en el primero hay que indicar el IVA en el asistente de Odoo; vacío, la factura sale sin IVA. En Integral Basic, dos mitades suman 6.659,12 €, 1 céntimo más, porque cada factura redondea su IVA. Ambas cosas van en la guía (spec 08).
- **Correo, menú Imprimir y portal** usan también este diseño (añadido tras la revisión). Si el pedido está confirmado, el título es «Pedido». Conserva las notas y la firma del portal; los productos opcionales de Odoo no se imprimen. La factura proforma no cambia.
- **Pie de página:** los datos registrales van en el campo estándar «Pie de página» de los documentos y salen en cada página del presupuesto y la factura. El aviso legal largo sale una vez, al final del presupuesto.
- Si los PDF salen sin estilos, el servidor no llega a su propia URL: hay que definir el parámetro `report.url`.
