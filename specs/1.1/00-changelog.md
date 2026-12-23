# Changelog 1.1

Packs cerrados con precio fijo, dos packs nuevos y configuración desde el backoffice, según las aclaraciones de la clienta de diciembre de 2026.

| Spec | Tema | Depende de | Estado | Commit |
|------|------|------------|--------|--------|
| [01](01-pdf-token.md) | PDF del presupuesto protegido con token y datos de contactos existentes | — | Implementada | — |
| [02](02-pasos-por-pack.md) | Pasos por pack y pantalla «Packs web»; selector en los 3 idiomas | — | Implementada | — |
| [03](03-precio-fijo-conceptos.md) | Precio fijo por conceptos, IVA y validación en el servidor | 02 | Confirmada | — |
| [04](04-opciones-por-pack.md) | Opciones de cada pack configurables desde el backoffice | 02, 03 | Confirmada | — |
| [05](05-packs-premium.md) | Packs Premium y Premium Plus | 03, 04 | Confirmada | — |
| [06](06-textos-web-pdf.md) | Precios en la web, y textos y desglose en el PDF | 03 | Confirmada | — |
| [07](07-integral-premium.md) | Integral Premium: precios de catálogo por medida | 03, 04 | Confirmada | — |
| [08](08-guia-de-uso.md) | Guía de uso del backoffice para la clienta | 03 a 07 | Confirmada | — |

## Decisiones provisionales, pendientes de la clienta

| Tema | Se implementa | Si cambia |
|---|---|---|
| Precio de Basic | 1.718,64 € (IVA 10% y 21%, como su plantilla) | Cambiar el IVA de 2 conceptos: 1.807,74 € |
| IVA de los catálogos de platos y mamparas | Precios sin IVA | Recargar precios (spec 07) |
| Azulejo de Integral Premium | Incluido en los 895 € de materiales | Cambiar el concepto |
| Grifo y sanitario de Integral Premium | Los mismos que en Integral Basic | Cambiar las líneas del pack |
| Instalación de mampara en Integral Premium | Incluida, sin coste añadido | Añadir un concepto |
| Cuenta bancaria del PDF | La acabada en 8881 | Cambiarla en el backoffice |
| Aviso de protección de datos | No se imprime hasta tener un texto actualizado | Añadir el texto |

## Despliegue

Los datos ya cargados en producción no cambian con `-u` (`noupdate="1"`). Todo cambio sobre registros existentes va en `selector_packs/migrations/<versión>/post-migrate.py`. Cada spec con migración sube el último número del manifiesto (`15.0.1.1.0` para la 02, `15.0.1.1.1` para la siguiente...), para poder probarlas una a una. Antes de publicar, se prueba con una copia reciente de producción.
