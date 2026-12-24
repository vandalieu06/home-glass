# Changelog 1.1

Packs cerrados con precio fijo, dos packs nuevos y configuración desde el backoffice, según las aclaraciones de la clienta de diciembre de 2026.

| Spec | Tema | Depende de | Estado | Commit |
|------|------|------------|--------|--------|
| [01](01-pdf-token.md) | PDF del presupuesto protegido con token y datos de contactos existentes | — | Implementada | 7b3aa6e |
| [02](02-pasos-por-pack.md) | Pasos por pack y pantalla «Packs web»; selector en los 3 idiomas | — | Implementada | 13c727d |
| [03](03-precio-fijo-conceptos.md) | Precio fijo por conceptos, IVA y validación en el servidor | 09 | Implementada | 87837e4 |
| [04](04-opciones-por-pack.md) | Opciones de cada pack configurables desde el backoffice | 03, 09 | Implementada | 90d84fc |
| [05](05-packs-premium.md) | Packs Premium y Premium Plus | 03, 04 | Implementada | 114be25 |
| [06](06-textos-web-pdf.md) | Precios en la web, y diseño y textos del presupuesto y la factura | 03 | Implementada | dc4ac18 |
| [07](07-integral-premium.md) | Integral Premium: precios de catálogo por medida | 03, 04 | Implementada | 905299c |
| [08](08-guia-de-uso.md) | Guía de uso del backoffice para la clienta | 03 a 07 | Confirmada | — |
| [09](09-modelo-propio-packs.md) | Modelo propio de packs, sin el módulo externo. **Va antes de la 03** | 02 | Implementada | 09d2fc3 |
| [10](10-privacidad-y-seguridad.md) | Privacidad, eliminación de datos y protección del formulario. **Antes de publicar** | 06 | Implementada | — |

## Decisiones provisionales, pendientes de la clienta

| Tema | Se implementa | Si cambia |
|---|---|---|
| Precio de Basic | 1.718,64 € (IVA 10% y 21%, como su plantilla) | Cambiar el IVA de 2 conceptos: 1.807,74 € |
| IVA de los catálogos de platos y mamparas | Precios sin IVA | Recargar precios (spec 07) |
| Azulejo de Integral Premium | Incluido en los 895 € de materiales | Cambiar el concepto |
| Grifo y sanitario de Integral Premium | Los mismos que en Integral Basic | Cambiar las líneas del pack |
| Instalación de mampara en Integral Premium | Incluida, sin coste añadido | Añadir un concepto |
| Muebles y medidas por aclarar | No se ofrecen (`docs/productos/revision_muebles.md`) | Añadir sus precios y la línea del pack |
| Cuenta bancaria del PDF | La primera de la empresa; las plantillas traen dos | Cambiarla en el backoffice |
| Páginas legales (aviso legal, privacidad, cookies) | Borrador nuestro | Editarlas desde la web |
| Quién recibe las solicitudes de borrado | El email de la empresa | Rellenar «Avisos de privacidad» en la ficha de la empresa |
| Aviso de protección de datos | El de sus plantillas, que cita una ley sustituida (solo en local) | Cambiarlo en la ficha de la empresa |

## Despliegue

Los datos ya cargados en producción no cambian con `-u` (`noupdate="1"`). Todo cambio sobre registros existentes va en `selector_packs/migrations/<versión>/post-migrate.py`. Cada spec con migración sube el último número del manifiesto (`15.0.1.1.0` para la 02, `15.0.1.1.1` para la siguiente...), para poder probarlas una a una. Antes de publicar, se prueba con una copia reciente de producción.

`product_combo_pack` se retira en pasos separados (spec 09): actualizar `selector_packs`, revisar los packs, hacer copia, desinstalarlo y, en una versión posterior, borrar su carpeta.
